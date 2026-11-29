"""Safety scheduler for the six independent AURIX command channels."""

from __future__ import annotations

from dataclasses import dataclass
import math
import time
from typing import Dict, Mapping, Optional

from .protocol import (
    CAN_ID_AVOIDANCE,
    CAN_ID_CAMERA,
    CAN_ID_MRM,
    CAN_ID_PARKING,
    CAN_ID_TRAFFIC,
    CAN_ID_WAYPOINT,
    COMMAND_CAN_IDS,
    FD_CAN_IDS,
    RollingSequences,
    TrajectoryRequest,
    disabled_request,
    encode_command,
)
from .transport import CanFrame, TransportError


@dataclass(frozen=True)
class ChannelConfig:
    can_id: int
    period_s: float
    stale_s: float

    def __post_init__(self) -> None:
        if self.can_id not in COMMAND_CAN_IDS:
            raise ValueError(f"0x{self.can_id:03X} is not a command channel")
        if not math.isfinite(self.period_s) or self.period_s <= 0.0:
            raise ValueError("period_s must be positive and finite")
        if not math.isfinite(self.stale_s) or self.stale_s <= self.period_s:
            raise ValueError("stale_s must be finite and greater than period_s")


DEFAULT_CHANNELS = (
    ChannelConfig(CAN_ID_MRM, 0.020, 0.040),
    ChannelConfig(CAN_ID_TRAFFIC, 0.050, 0.100),
    ChannelConfig(CAN_ID_CAMERA, 0.050, 0.250),
    ChannelConfig(CAN_ID_WAYPOINT, 0.050, 0.250),
    ChannelConfig(CAN_ID_PARKING, 0.050, 0.100),
    ChannelConfig(CAN_ID_AVOIDANCE, 0.050, 0.100),
)


@dataclass
class _StoredRequest:
    request: object
    received_at: float


@dataclass(frozen=True)
class SendResult:
    can_id: int
    sequence: int
    active_source: bool
    stale: bool
    frame: CanFrame


class CommandScheduler:
    """Emit command heartbeats and fail stale/disarmed inputs to disabled.

    Sequence counters are owned here, independently per CAN identifier, and are
    consumed only after a successful transport send.
    """

    def __init__(
        self,
        transport,
        *,
        channels=DEFAULT_CHANNELS,
        neutral_prime_cycles: int = 2,
        clock=time.monotonic,
        allow_subset: bool = False,
    ) -> None:
        self.transport = transport
        self.clock = clock
        self.channels: Dict[int, ChannelConfig] = {item.can_id: item for item in channels}
        # 2026-11-29 카메라PC: allow_subset=True 면 일부 ID 만 송신 (예: 0x321 만, 0x320 은 차선 노드가 보냄)
        if allow_subset:
            extra = set(self.channels) - set(COMMAND_CAN_IDS)
            if not self.channels or extra:
                raise ValueError(f"scheduler channel subset invalid; extra={extra}")
        elif set(self.channels) != set(COMMAND_CAN_IDS):
            missing = COMMAND_CAN_IDS - set(self.channels)
            extra = set(self.channels) - COMMAND_CAN_IDS
            raise ValueError(f"scheduler channel mismatch; missing={missing}, extra={extra}")
        if not isinstance(neutral_prime_cycles, int) or neutral_prime_cycles < 1:
            raise ValueError("neutral_prime_cycles must be at least one")
        self.neutral_prime_cycles = neutral_prime_cycles
        self._prime_remaining: Dict[int, int] = {
            can_id: 0 for can_id in self.channels
        }
        self._armed = False
        self._requests: Dict[int, _StoredRequest] = {}
        self._next_due: Dict[int, Optional[float]] = {
            can_id: None for can_id in self.channels
        }
        self.sequences = RollingSequences()

    @property
    def armed(self) -> bool:
        return self._armed

    @property
    def prime_remaining(self) -> int:
        return max(self._prime_remaining.values())

    def set_armed(self, armed: bool) -> None:
        armed = bool(armed)
        if armed and not self._armed:
            for can_id in self._prime_remaining:
                self._prime_remaining[can_id] = self.neutral_prime_cycles
        if not armed:
            for can_id in self._prime_remaining:
                self._prime_remaining[can_id] = 0
        self._armed = armed

    def update(self, can_id: int, request, *, received_at: Optional[float] = None) -> None:
        if can_id not in self.channels:
            raise ValueError(f"0x{can_id:03X} is not a scheduler channel")
        if received_at is None:
            received_at = self.clock()
        received_at = float(received_at)
        if not math.isfinite(received_at):
            raise ValueError("received_at must be finite")
        # Encoding once at the current sequence performs all semantic checks
        # before the request enters safety state.
        encode_command(can_id, request, self.sequences.peek(can_id))
        self._requests[can_id] = _StoredRequest(request, received_at)

    def _fallback(self, can_id: int):
        segment = 0
        stored = self._requests.get(can_id)
        if stored is not None and isinstance(stored.request, TrajectoryRequest):
            segment = int(stored.request.course_segment)
        return disabled_request(can_id, course_segment=segment)

    def _select(self, can_id: int, now: float, force_neutral: bool):
        stored = self._requests.get(can_id)
        stale = stored is None or now < stored.received_at or (
            now - stored.received_at > self.channels[can_id].stale_s
        )
        if not self._armed or force_neutral or stale:
            return self._fallback(can_id), False, stale
        return stored.request, True, False

    def step(self, now: Optional[float] = None) -> list[SendResult]:
        """Send every due channel once and return a deterministic audit list."""

        if now is None:
            now = self.clock()
        now = float(now)
        if not math.isfinite(now):
            raise ValueError("now must be finite")
        results: list[SendResult] = []
        for can_id, channel in self.channels.items():
            due = self._next_due[can_id]
            if due is not None and now + 1e-12 < due:
                continue
            force_neutral = self._armed and self._prime_remaining[can_id] > 0
            request, active_source, stale = self._select(can_id, now, force_neutral)
            sequence = self.sequences.peek(can_id)
            payload = encode_command(can_id, request, sequence)
            frame = CanFrame(
                can_id,
                payload,
                is_fd=can_id in FD_CAN_IDS,
                bitrate_switch=can_id in FD_CAN_IDS,
            )
            try:
                self.transport.send(frame)
            except Exception as exc:
                self.set_armed(False)
                if isinstance(exc, TransportError):
                    raise
                raise TransportError(f"transport send failed: {exc}") from exc
            self.sequences.commit(can_id)
            self._next_due[can_id] = now + channel.period_s
            results.append(SendResult(can_id, sequence, active_source, stale, frame))
            if force_neutral:
                self._prime_remaining[can_id] -= 1
        return results

    def send_disabled_once(self) -> list[SendResult]:
        """Immediately send one disabled frame on all six IDs (disarm/shutdown)."""

        results: list[SendResult] = []
        for can_id in self.channels:
            request = self._fallback(can_id)
            sequence = self.sequences.peek(can_id)
            payload = encode_command(can_id, request, sequence)
            frame = CanFrame(
                can_id,
                payload,
                is_fd=can_id in FD_CAN_IDS,
                bitrate_switch=can_id in FD_CAN_IDS,
            )
            self.transport.send(frame)
            self.sequences.commit(can_id)
            results.append(SendResult(can_id, sequence, False, False, frame))
        return results

    def channel_state(self, now: Optional[float] = None) -> Dict[int, Mapping[str, object]]:
        if now is None:
            now = self.clock()
        state: Dict[int, Mapping[str, object]] = {}
        for can_id, channel in self.channels.items():
            stored = self._requests.get(can_id)
            age = None if stored is None else max(0.0, float(now) - stored.received_at)
            state[can_id] = {
                "age_s": age,
                "stale": age is None or age > channel.stale_s,
                "next_sequence": self.sequences.peek(can_id),
            }
        return state
