"""Small SocketCAN transport with an in-memory dry-run implementation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import select
import socket
import struct
from typing import Deque, Iterable, List, Optional

from .protocol import FORBIDDEN_CAN_IDS


CAN_EFF_FLAG = 0x80000000
CAN_RTR_FLAG = 0x40000000
CAN_ERR_FLAG = 0x20000000
CAN_SFF_MASK = 0x000007FF
CANFD_BRS = 0x01

# Linux UAPI constants are not exposed by every Python build.
SOL_CAN_RAW = getattr(socket, "SOL_CAN_RAW", 101)
CAN_RAW_FILTER = 1
CAN_RAW_FD_FRAMES = 5
CAN_RAW_PROTOCOL = getattr(socket, "CAN_RAW", 1)

_CAN_FRAME = struct.Struct("=IB3x8s")
_CANFD_FRAME = struct.Struct("=IBBBB64s")
_CAN_FILTER = struct.Struct("=II")


class TransportError(RuntimeError):
    """SocketCAN or dry-run transport failure."""


@dataclass(frozen=True)
class CanFrame:
    """One standard-ID CAN/CAN-FD frame."""

    can_id: int
    data: bytes
    is_fd: bool = False
    bitrate_switch: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.can_id, int) or not 0 <= self.can_id <= CAN_SFF_MASK:
            raise ValueError("CanFrame requires an 11-bit standard identifier")
        if self.can_id in FORBIDDEN_CAN_IDS:
            raise ValueError("retired collision CAN ID is forbidden by active AURIX")
        object.__setattr__(self, "data", bytes(self.data))
        limit = 64 if self.is_fd else 8
        if len(self.data) > limit:
            raise ValueError(f"frame payload exceeds {limit} bytes")
        if self.bitrate_switch and not self.is_fd:
            raise ValueError("bitrate_switch is valid only for CAN-FD frames")


class DryRunTransport:
    """Record outgoing frames without opening a CAN device."""

    def __init__(self, history_limit: int = 4096) -> None:
        if history_limit <= 0:
            raise ValueError("history_limit must be positive")
        self._sent: Deque[CanFrame] = deque(maxlen=history_limit)
        self._receive_queue: Deque[CanFrame] = deque()
        self.closed = False

    @property
    def sent_frames(self) -> List[CanFrame]:
        return list(self._sent)

    def send(self, frame: CanFrame) -> None:
        if self.closed:
            raise TransportError("dry-run transport is closed")
        self._sent.append(frame)

    def receive(self, timeout: float = 0.0) -> Optional[CanFrame]:
        del timeout
        if self.closed:
            return None
        return self._receive_queue.popleft() if self._receive_queue else None

    def inject_received(self, frame: CanFrame) -> None:
        if self.closed:
            raise TransportError("dry-run transport is closed")
        self._receive_queue.append(frame)

    def close(self) -> None:
        self.closed = True


class SocketCanTransport:
    """Linux raw SocketCAN transport supporting classic CAN and FD+BRS."""

    def __init__(
        self,
        interface: str,
        *,
        receive_ids: Optional[Iterable[int]] = None,
    ) -> None:
        if not interface or not isinstance(interface, str):
            raise ValueError("SocketCAN interface name is required")
        if not hasattr(socket, "PF_CAN"):
            raise TransportError("SocketCAN is available only on Linux")
        try:
            self._socket = socket.socket(socket.PF_CAN, socket.SOCK_RAW, CAN_RAW_PROTOCOL)
            self._socket.setsockopt(SOL_CAN_RAW, CAN_RAW_FD_FRAMES, 1)
            if receive_ids is not None:
                filters = bytearray()
                for can_id in receive_ids:
                    if not isinstance(can_id, int) or not 0 <= can_id <= CAN_SFF_MASK:
                        raise ValueError("receive filter must use 11-bit standard IDs")
                    filters.extend(_CAN_FILTER.pack(can_id, CAN_SFF_MASK | CAN_EFF_FLAG))
                if filters:
                    self._socket.setsockopt(SOL_CAN_RAW, CAN_RAW_FILTER, bytes(filters))
            self._socket.bind((interface,))
        except (OSError, ValueError) as exc:
            try:
                self._socket.close()
            except (AttributeError, OSError):
                pass
            raise TransportError(f"failed to open SocketCAN {interface}: {exc}") from exc
        self.interface = interface
        self.closed = False

    def send(self, frame: CanFrame) -> None:
        if self.closed:
            raise TransportError("SocketCAN transport is closed")
        if frame.is_fd:
            flags = CANFD_BRS if frame.bitrate_switch else 0
            packet = _CANFD_FRAME.pack(
                frame.can_id,
                len(frame.data),
                flags,
                0,
                0,
                frame.data.ljust(64, b"\x00"),
            )
        else:
            packet = _CAN_FRAME.pack(
                frame.can_id,
                len(frame.data),
                frame.data.ljust(8, b"\x00"),
            )
        try:
            written = self._socket.send(packet)
        except OSError as exc:
            raise TransportError(f"SocketCAN send failed: {exc}") from exc
        if written != len(packet):
            raise TransportError(f"short SocketCAN write: {written}/{len(packet)}")

    def receive(self, timeout: float = 0.0) -> Optional[CanFrame]:
        if self.closed:
            return None
        try:
            readable, _, _ = select.select(
                (self._socket,), (), (), max(0.0, float(timeout))
            )
            if not readable:
                return None
            packet = self._socket.recv(_CANFD_FRAME.size)
        except (BlockingIOError, socket.timeout):
            return None
        except OSError as exc:
            raise TransportError(f"SocketCAN receive failed: {exc}") from exc

        if len(packet) == _CAN_FRAME.size:
            raw_id, length, data = _CAN_FRAME.unpack(packet)
            is_fd = False
            brs = False
        elif len(packet) == _CANFD_FRAME.size:
            raw_id, length, flags, _res0, _res1, data = _CANFD_FRAME.unpack(packet)
            is_fd = True
            brs = bool(flags & CANFD_BRS)
        else:
            raise TransportError(f"unexpected SocketCAN frame size {len(packet)}")

        if raw_id & (CAN_EFF_FLAG | CAN_RTR_FLAG | CAN_ERR_FLAG):
            return None
        can_id = raw_id & CAN_SFF_MASK
        limit = 64 if is_fd else 8
        if length > limit:
            raise TransportError(f"invalid SocketCAN payload length {length}")
        return CanFrame(can_id, data[:length], is_fd=is_fd, bitrate_switch=brs)

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            try:
                self._socket.close()
            except OSError:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        del exc_type, exc_value, traceback
        self.close()
