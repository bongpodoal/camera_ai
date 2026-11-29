"""깊이 포함 표준 영상 기록기 (신경망 없음): Ctrl+C 를 누를 때까지 RGB + 16비트 깊이(mm) + 싱크용 시간 데이터를 기록한다.

출력 폴더(새로 만든다. 이미 있으면 중단): ~/Desktop/depth_std_<날짜_시각>/
    rgb/<번호>.png          RGB 무가공 (칩에서 요청 크기로 직접 받음. 호스트에서 그리기·리사이즈 없음. BGR 8비트, PNG 무손실)
    depth/<번호>.png        16비트 깊이 값 그대로 (단위 mm, 0 = 무효). 컬러맵 아님. RGB 와 같은 픽셀 격자(RGB 카메라 기준 정렬)
    frames.csv              짝지은 프레임마다 한 줄: RGB·깊이 각각의 장치 시각 2종·시퀀스 번호·호스트 수신 시각(monotonic·벽시계),
                            짝 시각 차이(ms), 직전 짝 이후 빠진 RGB 프레임 수(drop)
    run_info.json           설정·실제 받은 해상도·스테레오 설정·동기 방식·시작/종료 시각·종료 사유·프레임 수
    calibration.json        보정 덤프 1회 (적용한 보정, 저장 보정, 공장 보정, 내부/외부 파라미터, 기선)
    SHA256SUMS              종료 때 생성 (sha256sum -c SHA256SUMS 로 검증)

동기 방식: 칩 위 Sync 노드가 RGB 와 깊이를 시각 차이 --sync-ms 이내인 쌍으로 묶어서 보낸다 (시퀀스 번호는 두 스트림이 독립이라
같지 않을 수 있어 짝 기준으로 쓰지 않는다). Sync 는 짝이 안 맞은 프레임을 조용히 버리므로 RGB 번호의 빈 구간을 drop 으로 센다.

디버깅 창: 기본으로 뜬다 (왼쪽 RGB, 오른쪽 깊이 컬러맵 0~8 m, 검정 = 무효). **창에서 q 를 누르면 기록이 끝난다** (창 닫기·Ctrl+C 도 같음).
창은 보기용일 뿐이고 저장 파일에는 영향이 없다. 화면(DISPLAY)을 못 찾으면 창 없이 기록하고(그땐 Ctrl+C 로 종료) 경고를 낸다.

사용: python depth_record.py [--fps 5] [--rgb-size 672x384] [--no-window] [--dry-run]     (--dry-run: 카메라 없이 가짜 프레임으로 파일 구조만 점검)
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import platform
import queue
import signal
import socket
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

STOP = threading.Event()
STOP_REASON = {"reason": ""}


def _on_signal(signum, _frame):
    if not STOP.is_set():
        STOP_REASON["reason"] = {signal.SIGINT: "Ctrl+C (SIGINT)", signal.SIGTERM: "SIGTERM"}.get(signum, f"signal {signum}")
        STOP.set()
        print(f"\n종료 신호({STOP_REASON['reason']}): 남은 프레임을 저장하고 마무리합니다 ...", flush=True)


WIN = "depth_record  -  press q to stop recording"
DEPTH_VIS_MAX_MM = 8000


def find_display():
    """창을 띄울 X 화면을 찾는다 (로그인할 때마다 번호가 바뀐다: :0, :1 ...). 연결되는 화면이 없으면 None.
    Qt 는 화면에 못 붙으면 예외 없이 프로세스를 죽이므로, 창을 만들기 전에 소켓으로 먼저 확인한다."""
    def ok(d):
        try:
            sk = socket.socket(socket.AF_UNIX)
            sk.settimeout(1)
            sk.connect(f"/tmp/.X11-unix/X{d[1:].split('.')[0]}")
            sk.close()
            return d.startswith(":")
        except Exception:
            return False
    cur = os.environ.get("DISPLAY", "")
    cand = cur if cur and ok(cur) else next((f":{q.name[1:]}" for q in sorted(Path("/tmp/.X11-unix").glob("X*")) if ok(f":{q.name[1:]}")), None)
    if cand:
        os.environ["DISPLAY"] = cand
        xa = Path(f"/run/user/{os.getuid()}/gdm/Xauthority")
        if not os.environ.get("XAUTHORITY") and xa.exists():
            os.environ["XAUTHORITY"] = str(xa)
    return cand


def draw_debug(rimg, dimg, lines):
    """보기용 화면: [RGB | 깊이 컬러맵]. 저장하는 데이터는 건드리지 않는다 (hstack 이 새 배열을 만든다)."""
    d8 = (np.clip(dimg, 0, DEPTH_VIS_MAX_MM).astype(np.float32) * (255.0 / DEPTH_VIS_MAX_MM)).astype(np.uint8)
    dcol = cv2.applyColorMap(d8, cv2.COLORMAP_JET)
    dcol[dimg == 0] = 0
    view = np.hstack([rimg, dcol])
    for i, t in enumerate(lines):
        cv2.putText(view, t, (8, 22 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(view, t, (8, 22 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return view


def poll_window(check_closed):
    """키 입력을 처리한다. q 또는 창 닫기면 종료 사유 문자열을, 아니면 None. (창이 아직 한 번도 안 그려졌으면 닫힘 검사는 건너뜀)"""
    key = cv2.waitKey(1) & 0xFF
    if key in (ord("q"), ord("Q")):
        return "q 키 (디버깅 창)"
    if check_closed and cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
        return "디버깅 창 닫힘"
    return None


def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def iso(t=None):
    return (datetime.datetime.now().astimezone() if t is None else datetime.datetime.fromtimestamp(t).astimezone()).isoformat(timespec="milliseconds")


def sec(td):
    """datetime.timedelta → 초(float). 없으면 빈 값."""
    try:
        return td.total_seconds()
    except Exception:
        return ""


def try_(fn, default=None):
    try:
        return fn()
    except Exception as e:
        return default if default is not None else f"(읽기 실패: {str(e)[:60]})"


def write_json(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


CSV_COLUMNS = ["idx", "host_mono_s", "host_wall_iso",
               "rgb_seq", "rgb_ts_s", "rgb_ts_dev_s", "depth_seq", "depth_ts_s", "depth_ts_dev_s",
               "pair_dt_dev_ms", "pair_dt_ms", "seq_diff_depth_minus_rgb", "rgb_dropped_before", "synced_flag", "rgb_file", "depth_file"]


class Writers:
    """PNG 저장 스레드 (cv2.imwrite 는 GIL 을 놓아서 스레드로 충분). 종료 때 큐를 비운다."""

    def __init__(self, n=3):
        self.q = queue.Queue(maxsize=200)
        self.errors = 0
        self.threads = [threading.Thread(target=self._run, daemon=True) for _ in range(n)]
        for t in self.threads:
            t.start()

    def _run(self):
        while True:
            item = self.q.get()
            if item is None:
                return
            path, img = item
            try:
                if not cv2.imwrite(str(path), img):
                    raise OSError("imwrite 실패")
            except Exception as e:
                self.errors += 1
                print(f"저장 실패 {path}: {e}", flush=True)

    def put(self, path, img):
        self.q.put((path, img))             # 가득 차면 기다린다 (프레임을 버리지 않는다)

    def close(self):
        for _ in self.threads:
            self.q.put(None)
        for t in self.threads:
            t.join()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha256sums(out):
    lines = []
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS",) and not p.name.endswith(".tmp"):
            lines.append(f"{sha256_file(p)}  {p.relative_to(out).as_posix()}")
    (out / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def dump_calibration(device, dai, w, h, applied_note):
    """보정 1회 덤프: 파이프라인이 실제로 쓴 보정(applied), 저장 보정, 공장 보정과 내부/외부 파라미터·기선."""
    out = {"applied_note": applied_note}

    def pack(calib):
        d = {}
        d["eeprom_json"] = try_(calib.eepromToJson)
        d["baseline_cm"] = try_(calib.getBaselineDistance)
        socks = {"CAM_A": dai.CameraBoardSocket.CAM_A, "CAM_B": dai.CameraBoardSocket.CAM_B, "CAM_C": dai.CameraBoardSocket.CAM_C}
        d["intrinsics_at_size"] = {"size": [w, h]}
        d["distortion"] = {}
        for n, s in socks.items():
            d["intrinsics_at_size"][n] = try_(lambda s=s: np.array(calib.getCameraIntrinsics(s, w, h)).tolist())
            d["distortion"][n] = try_(lambda s=s: list(calib.getDistortionCoefficients(s)))
        d["extrinsics_4x4_cm"] = {}
        for a, b in (("CAM_B", "CAM_C"), ("CAM_A", "CAM_B"), ("CAM_A", "CAM_C")):
            d["extrinsics_4x4_cm"][f"{a}->{b}"] = try_(lambda a=a, b=b: np.array(calib.getCameraExtrinsics(socks[a], socks[b])).tolist())
        return d

    out["stored"] = pack(device.readCalibration())
    out["factory"] = try_(lambda: pack(device.readFactoryCalibration()))
    return out


def stereo_settings(st, dai, w, h, align_note):
    """스테레오 설정을 코드로 선언한 값이 아니라 노드에서 읽을 수 있는 값으로 기록한다 (읽기 실패 항목은 그렇게 표시)."""
    ic = st.initialConfig
    d = {
        "stereo_input": "left CAM_B / right CAM_C, 640x400 NV12",
        "preset": "DEFAULT",
        "depth_align": align_note,
        "depth_output_size": [w, h],
        "depth_unit": try_(lambda: str(ic.getDepthUnit())),
        "left_right_check": try_(ic.getLeftRightCheck),
        "left_right_check_threshold": try_(ic.getLeftRightCheckThreshold),
        "subpixel": try_(ic.getSubpixel),
        "subpixel_fractional_bits": try_(ic.getSubpixelFractionalBits),
        "extended_disparity": try_(ic.getExtendedDisparity),
        "median_filter": try_(lambda: str(ic.getMedianFilter())),
        "bilateral_filter_sigma": try_(ic.getBilateralFilterSigma),
        "confidence_threshold": try_(ic.getConfidenceThreshold),
        "max_disparity": try_(ic.getMaxDisparity),
        "threshold_filter_min_mm": try_(lambda: ic.postProcessing.thresholdFilter.minRange),
        "threshold_filter_max_mm": try_(lambda: ic.postProcessing.thresholdFilter.maxRange),
        "speckle_filter_enable": try_(lambda: ic.postProcessing.speckleFilter.enable),
        "temporal_filter_enable": try_(lambda: ic.postProcessing.temporalFilter.enable),
        "spatial_filter_enable": try_(lambda: ic.postProcessing.spatialFilter.enable),
        "invalid_value": "0 (깊이 없음/무효 픽셀은 0)",
    }
    return d


def frames_from_camera(args, out, info, w, h):
    """Sync 노드로 묶인 (rgb, depth) 쌍을 내보내는 생성기."""
    import datetime as _dt
    import depthai as dai
    from a_yolom.a_yolom_source import make_stereo_depth, use_factory_calibration

    device = dai.Device(dai.DeviceInfo(args.ip))
    info["device"] = {"mxid": try_(device.getDeviceId, ""), "product": try_(device.getProductName, ""),
                      "platform": try_(device.getPlatformAsString, ""), "bootloader": try_(device.getBootloaderVersion, ""),
                      "cameras": try_(lambda: [str(c) for c in device.getConnectedCameras()], [])}
    info["depthai_version"] = dai.__version__
    with dai.Pipeline(device) as pipeline:
        note = use_factory_calibration(pipeline, device) if args.calibration == "factory" else "stored_calibration (장치에 저장된 보정)"
        info["calibration_applied"] = note
        write_json(out / "calibration.json", dump_calibration(device, dai, w, h, note))
        cam = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        rgb_out = cam.requestOutput((w, h), dai.ImgFrame.Type.BGR888i, fps=args.fps)
        stereo = make_stereo_depth(pipeline, dai, args.fps, w, h)
        info["stereo"] = stereo_settings(stereo, dai, w, h, "RGB 카메라(CAM_A) 기준 정렬 (setDepthAlign CAM_A)")
        sync = pipeline.create(dai.node.Sync)
        sync.setSyncThreshold(_dt.timedelta(milliseconds=args.sync_ms))
        rgb_out.link(sync.inputs["rgb"])
        stereo.depth.link(sync.inputs["depth"])
        q = sync.out.createOutputQueue(maxSize=16, blocking=False)
        info["sync"] = {"method": "dai.node.Sync (칩 위, 타임스탬프 기준 묶음)", "threshold_ms": args.sync_ms,
                        "sync_attempts": try_(sync.getSyncAttempts), "pairing_criterion": "타임스탬프 차이 (pair_dt_*_ms). 시퀀스 번호 일치는 기준 아님",
                        "drop_detection": "RGB 시퀀스 번호의 빈 구간 (rgb_dropped_before)"}
        pipeline.start()
        info["camera_started_iso"] = iso()
        write_json(out / "run_info.json", info)
        while not STOP.is_set() and pipeline.isRunning():
            grp = q.tryGet()
            if grp is None:
                time.sleep(0.01)
                yield None, None                                # 대기 중에도 창 키 입력을 처리하도록 메인에 제어를 돌려준다
                continue
            yield grp["rgb"], grp["depth"]
        # 종료: 큐에 남은 쌍을 모두 꺼낸다
        time.sleep(0.3)
        for grp in q.tryGetAll():
            yield grp["rgb"], grp["depth"]
        pipeline.stop()


class FakeFrame:
    """--dry-run 용: depthai ImgFrame 흉내 (카메라 없이 파일 구조·CSV·체크섬·Ctrl+C 종료를 점검)."""

    def __init__(self, arr, seq, t_dev):
        self.arr, self.seq, self.t = arr, seq, t_dev

    def getCvFrame(self):
        return self.arr

    def getFrame(self):
        return self.arr

    def getSequenceNum(self):
        return self.seq

    def getTimestamp(self):
        return datetime.timedelta(seconds=self.t + 1000.0)

    def getTimestampDevice(self):
        return datetime.timedelta(seconds=self.t)

    def getWidth(self):
        return self.arr.shape[1]

    def getHeight(self):
        return self.arr.shape[0]

    def getSourceWidth(self):
        return self.arr.shape[1]

    def getSourceHeight(self):
        return self.arr.shape[0]


def frames_fake(args, out, info, w, h):
    info["device"] = {"mxid": "DRY-RUN (카메라 없음)"}
    info["depthai_version"] = "n/a (dry-run)"
    info["calibration_applied"] = "n/a (dry-run)"
    info["stereo"] = {"note": "dry-run: 가짜 데이터"}
    info["sync"] = {"method": "dry-run (Sync 없음)", "threshold_ms": args.sync_ms}
    write_json(out / "calibration.json", {"note": "dry-run: 보정 없음"})
    write_json(out / "run_info.json", info)
    rng = np.random.default_rng(0)
    seq, t0 = 0, time.monotonic()
    period = 1.0 / args.fps
    while not STOP.is_set():
        seq += 1
        if seq % 17 == 0:                                       # 가끔 한 프레임 빠뜨려 drop 표시를 점검
            seq += 1
        t_dev = time.monotonic() - t0
        rgb = rng.integers(0, 255, (h, w, 3), dtype=np.uint8)
        depth = (rng.integers(0, 12000, (h, w))).astype(np.uint16)
        depth[:10, :] = 0
        yield FakeFrame(rgb, seq, t_dev), FakeFrame(depth, max(seq - 1, 0), t_dev + 0.002)
        time.sleep(period)


def main():
    ap = argparse.ArgumentParser(description="깊이 포함 표준 영상 기록기 (신경망 없음, Ctrl+C 로 종료)")
    ap.add_argument("--ip", default="169.254.1.222")
    ap.add_argument("--fps", type=float, default=5.0)
    ap.add_argument("--rgb-size", default="672x384", help="RGB 요청 해상도 (깊이도 같은 크기로 정렬). 기본 672x384 = 신경망 입력 크기")
    ap.add_argument("--sync-ms", type=float, default=20.0, help="Sync 노드가 RGB·깊이를 한 쌍으로 묶는 시각 차이 한계")
    ap.add_argument("--calibration", choices=("factory", "stored"), default="factory", help="factory = 공장 보정 적용(기존 깊이 실행과 같음, 장치 저장값은 안 바꿈)")
    ap.add_argument("--out-root", default="~/Desktop")
    ap.add_argument("--duration", type=float, default=0, help="0 = Ctrl+C 까지. 점검용으로만 초를 지정")
    ap.add_argument("--writers", type=int, default=3)
    ap.add_argument("--no-window", action="store_true", help="디버깅 창을 띄우지 않음 (그러면 Ctrl+C 로만 종료)")
    ap.add_argument("--dry-run", action="store_true", help="카메라 없이 가짜 프레임으로 점검")
    args = ap.parse_args()

    w, h = parse_size(args.rgb_size)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(args.out_root).expanduser() / (f"depth_std_dryrun_{stamp}" if args.dry_run else f"depth_std_{stamp}")
    if out.exists():
        sys.exit(f"출력 폴더가 이미 있어 중단합니다 (덮어쓰지 않음): {out}")
    (out / "rgb").mkdir(parents=True)
    (out / "depth").mkdir()

    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGTERM, _on_signal)

    t_wall0, t_mono0 = time.time(), time.monotonic()
    info = {
        "tool": "depth_record.py (신경망 없음)", "status": "running", "dry_run": args.dry_run,
        "start_time_iso": iso(t_wall0), "argv": sys.argv, "args": vars(args), "host": platform.node(), "python": sys.version.split()[0],
        "requested": {"fps": args.fps, "rgb_size": [w, h], "rgb_format": "BGR888i (8비트 3채널), PNG 무손실", "depth_format": "uint16 PNG16, 단위 mm, 0=무효"},
        "received": "(첫 쌍을 받으면 기록)", "output_dir": str(out),
        "disk_free_gb_at_start": round(os.statvfs(out).f_bavail * os.statvfs(out).f_frsize / 1e9, 1),
        "notes": ["RGB·깊이 모두 호스트에서 가공(그리기·리사이즈·컬러맵) 없이 칩이 낸 값을 그대로 저장",
                  "시각: *_ts_s = getTimestamp (호스트 시계에 동기된 시각, 초), *_ts_dev_s = getTimestampDevice (장치 시계, 초)"],
    }
    use_win, shown = False, False
    if args.no_window:
        info["debug_window"] = {"enabled": False, "reason": "--no-window"}
    else:
        disp = find_display()
        if disp is None:
            info["debug_window"] = {"enabled": False, "reason": "사용할 수 있는 화면(DISPLAY) 없음"}
            print("경고: 사용할 수 있는 화면(DISPLAY)을 못 찾아 디버깅 창 없이 기록합니다. 종료는 Ctrl+C 입니다.", flush=True)
        else:
            use_win = True
            info["debug_window"] = {"enabled": True, "display": disp, "stop_key": "q", "view": f"RGB | 깊이 컬러맵 0~{DEPTH_VIS_MAX_MM / 1000:g} m (검정=무효), 보기용·저장 안 함"}
            cv2.namedWindow(WIN, cv2.WINDOW_AUTOSIZE)
            wait = np.zeros((h, w * 2, 3), np.uint8)
            cv2.putText(wait, "starting camera ...  (q: stop)", (20, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
            cv2.imshow(WIN, wait)
            cv2.waitKey(1)
            print(f"디버깅 창 켬 (DISPLAY={disp}). 창에서 q 를 누르면 기록이 끝납니다.", flush=True)
    gen = (frames_fake if args.dry_run else frames_from_camera)(args, out, info, w, h)

    wr = Writers(args.writers)
    fh = open(out / "frames.csv", "w", newline="", buffering=1, encoding="utf-8")
    csvw = csv.writer(fh)
    csvw.writerow(CSV_COLUMNS)
    n, n_drop, n_unsynced, prev_seq = 0, 0, 0, None
    first = True
    status = "finished"
    try:
        for rgb, depth in gen:
            if rgb is None:                                     # 카메라 프레임 대기 중: 창 키 입력만 처리
                if use_win and not STOP.is_set():
                    why = poll_window(shown)
                    if why:
                        STOP_REASON["reason"] = why
                        print(f"\n종료 요청({why}): 남은 프레임을 저장하고 마무리합니다 ...", flush=True)
                        STOP.set()
                continue
            m0, wall = time.monotonic(), time.time()
            rimg, dimg = rgb.getCvFrame(), depth.getFrame()
            if dimg.dtype != np.uint16:
                dimg = dimg.astype(np.uint16)
            if first:
                info["received"] = {"rgb": {"width": rgb.getWidth(), "height": rgb.getHeight(), "source_width": try_(rgb.getSourceWidth), "source_height": try_(rgb.getSourceHeight),
                                            "array_shape": list(rimg.shape), "dtype": str(rimg.dtype)},
                                    "depth": {"width": depth.getWidth(), "height": depth.getHeight(), "array_shape": list(dimg.shape), "dtype": str(dimg.dtype), "unit": "mm", "invalid": 0}}
                write_json(out / "run_info.json", info)
                first = False
            rs, ds = rgb.getSequenceNum(), depth.getSequenceNum()
            drop = (rs - prev_seq - 1) if prev_seq is not None else 0
            drop = max(drop, 0)
            prev_seq = rs
            n_drop += drop
            dt_dev = (sec(depth.getTimestampDevice()) - sec(rgb.getTimestampDevice())) * 1000
            dt_host = (sec(depth.getTimestamp()) - sec(rgb.getTimestamp())) * 1000
            ok = abs(dt_dev) <= args.sync_ms
            n_unsynced += 0 if ok else 1
            n += 1
            rf, df = f"rgb/{rs:06d}.png", f"depth/{rs:06d}.png"        # 파일 이름은 RGB 시퀀스 번호 (깊이도 같은 이름 = 짝)
            wr.put(out / rf, rimg)
            wr.put(out / df, dimg)
            csvw.writerow([n, f"{m0 - t_mono0:.6f}", iso(wall), rs, f"{sec(rgb.getTimestamp()):.6f}", f"{sec(rgb.getTimestampDevice()):.6f}",
                           ds, f"{sec(depth.getTimestamp()):.6f}", f"{sec(depth.getTimestampDevice()):.6f}",
                           f"{dt_dev:.3f}", f"{dt_host:.3f}", ds - rs, drop, int(ok), rf, df])
            if n % 25 == 0:
                el = time.monotonic() - t_mono0
                print(f"[{el:7.1f}s] 쌍 {n}  평균 {n / el:.2f} fps  drop {n_drop}  시각차>{args.sync_ms:g}ms {n_unsynced}  저장대기 {wr.q.qsize()}", flush=True)
            if use_win:
                el = time.monotonic() - t_mono0
                cv2.imshow(WIN, draw_debug(rimg, dimg, [f"RGB seq {rs}  depth seq {ds}  pairs {n}  {n / max(el, 1e-9):.2f} fps",
                                                        f"drop {n_drop}  pair dt {dt_dev:.2f} ms  rec {el:.0f} s   [q] stop + save"]))
                shown = True
                if not STOP.is_set():
                    why = poll_window(True)
                    if why:
                        STOP_REASON["reason"] = why
                        print(f"\n종료 요청({why}): 남은 프레임을 저장하고 마무리합니다 ...", flush=True)
                        STOP.set()
            if args.duration and time.monotonic() - t_mono0 >= args.duration:
                STOP_REASON["reason"] = f"--duration {args.duration:g} s 경과 (점검용)"
                STOP.set()
    except KeyboardInterrupt:                                   # 시그널 핸들러가 먼저 처리하므로 거의 오지 않음
        STOP_REASON["reason"] = STOP_REASON["reason"] or "Ctrl+C (KeyboardInterrupt)"
    except Exception as e:
        status = "error"
        STOP_REASON["reason"] = f"오류: {type(e).__name__}: {e}"
        print(STOP_REASON["reason"], flush=True)
    finally:
        try:
            gen.close()                                         # 생성기 안의 종료 처리(큐 비우기·pipeline.stop)를 실행
        except Exception as e:
            print(f"종료 중 경고: {e}", flush=True)
        if use_win:
            cv2.destroyAllWindows()
            cv2.waitKey(1)
        wr.close()
        fh.flush()
        os.fsync(fh.fileno())
        fh.close()
        t_end = time.time()
        info.update(status=status, end_time_iso=iso(t_end), duration_s=round(time.monotonic() - t_mono0, 3), exit_reason=STOP_REASON["reason"] or "알 수 없음",
                    pairs_saved=n, rgb_dropped_total=n_drop, pairs_over_sync_threshold=n_unsynced, write_errors=wr.errors,
                    avg_fps=round(n / max(time.monotonic() - t_mono0, 1e-9), 3))
        write_json(out / "run_info.json", info)
        nfiles = write_sha256sums(out)
        print(f"완료: 쌍 {n}개, drop {n_drop}, 저장 오류 {wr.errors}, SHA256SUMS {nfiles}개 파일 → {out}", flush=True)


if __name__ == "__main__":
    main()
