"""672×384 레인 모델의 **raw 출력 텐서**를 프레임 건너뜀 없이 짧게(기본 50프레임 ≈ 10초 @5fps) 기록한다.

출력 폴더 (새 폴더, 덮어쓰지 않음):
    lane/<seq>.npy          레인 raw 텐서 (1, 2, 384, 672) float32. 소프트맥스·argmax 등 후처리 전, 칩이 낸 값 그대로 (dequantize 만).
                            채널 0 = 배경, 채널 1 = 차선 (차선 판정 = logit[1] > logit[0], postprocess.py / postprocess_variants3.py 규약)
    rgb/<seq>.png           같은 seq 의 칩 입력 프레임 (NeuralNetwork.passthrough = 신경망에 실제로 들어간 672×384 BGR 프레임), PNG 무손실
    frames.csv              프레임마다 seq, dev_t_s(칩 시계), t_send_s(PC 수신 wall-clock), host_ts_s(호스트 동기 시각), dropped_before, 파일명
    run_info.json           blob 파일명·SHA256, 입력 정규화, 레터박스 여부(resize 모드·ImgTransformation), 카메라 fps, 내부 파라미터, 높이·피치, 속도·헤딩(없음) ...
    calibration.json        보정 덤프 (적용 보정·공장·저장, 672×384 기준 fx fy cx cy, 왜곡 계수)
    SHA256SUMS

실행은 사용자가 "시작" 이라고 한 뒤에만 (run_lane_raw_record.sh 가 GO=시작 을 요구). 카메라 없이 구조 점검은 --dry-run.
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import platform
import signal
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "a_yolom"))
sys.path.insert(0, str(HERE / "model_candidates"))

STOP = threading.Event()
STOP_REASON = {"reason": ""}
DEFAULT_BLOB = "~/models/a_yolom_n_cam01_ft1_L0_lane_relu_only_672x384_openvino_2022.1_6shave.blob"
WIN = "lane_raw_record  (q: stop)"


def _on_signal(signum, _frame):
    if not STOP.is_set():
        STOP_REASON["reason"] = {signal.SIGINT: "Ctrl+C (SIGINT)", signal.SIGTERM: "SIGTERM"}.get(signum, f"signal {signum}")
        STOP.set()
        print(f"\n종료 신호({STOP_REASON['reason']}): 남은 프레임을 저장하고 마무리합니다 ...", flush=True)


def iso(t=None):
    return (datetime.datetime.now().astimezone() if t is None else datetime.datetime.fromtimestamp(t).astimezone()).isoformat(timespec="milliseconds")


def sec(td):
    try:
        return float(td.total_seconds())
    except Exception:
        return float("nan")


def try_(fn, default=None):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        return default if default is not None else f"(읽기 실패: {str(e)[:80]})"


def write_json(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha256sums(out):
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    with open(out / "SHA256SUMS", "w", encoding="utf-8") as f:
        for p in files:
            f.write(f"{sha256_file(p)}  {p.relative_to(out).as_posix()}\n")
    return len(files)


def parse_size(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def find_display():
    """depth_record.find_display 와 같음: 연결되는 X 화면을 찾아 DISPLAY/XAUTHORITY 를 맞춘다. 없으면 None (Qt abort 방지)."""
    import socket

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


def transformation_dump(frame):
    """ImgFrame 의 ImgTransformation (칩이 센서 프레임에 적용한 크롭·스케일) 을 기록용 dict 로."""
    try:
        tr = frame.getTransformation()
    except Exception as e:  # noqa: BLE001
        return {"error": f"getTransformation 실패: {str(e)[:80]}"}
    d = {}
    d["valid"] = try_(tr.isValid)
    d["source_size"] = try_(lambda: list(tr.getSourceSize()))
    d["size"] = try_(lambda: list(tr.getSize()))
    d["matrix_source_to_frame"] = try_(lambda: np.array(tr.getMatrix()).tolist())
    d["src_crops"] = try_(lambda: [[c.x, c.y, c.width, c.height] for c in tr.getSrcCrops()], [])
    d["intrinsic_matrix_at_frame"] = try_(lambda: np.array(tr.getIntrinsicMatrix()).tolist())
    d["source_intrinsic_matrix"] = try_(lambda: np.array(tr.getSourceIntrinsicMatrix()).tolist())
    d["distortion_model"] = try_(lambda: str(tr.getDistortionModel()))
    d["distortion_coefficients"] = try_(lambda: list(tr.getDistortionCoefficients()))
    d["hfov_deg"] = try_(tr.getHFov)
    d["vfov_deg"] = try_(tr.getVFov)
    return d


def dump_calibration(device, dai, w, h):
    """672×384 기준 내부 파라미터 (공장 보정·저장 보정 둘 다) + 왜곡 계수. 주의: getCameraIntrinsics(size) 는 센서 전체 화각을 size 로
    스케일한 값이라, 칩이 CROP 으로 자른 프레임의 실제 주점(cx, cy)과 다를 수 있다. 실제 프레임 기준은 run_info.chip_input.transformation.intrinsic_matrix_at_frame 을 보라."""
    socks = {"CAM_A": dai.CameraBoardSocket.CAM_A, "CAM_B": dai.CameraBoardSocket.CAM_B, "CAM_C": dai.CameraBoardSocket.CAM_C}

    def pack(calib):
        d = {"intrinsics_at_size": {"size": [w, h]}, "distortion": {}, "fx_fy_cx_cy_CAM_A": None}
        for n, s in socks.items():
            d["intrinsics_at_size"][n] = try_(lambda s=s: np.array(calib.getCameraIntrinsics(s, w, h)).tolist())
            d["distortion"][n] = try_(lambda s=s: list(calib.getDistortionCoefficients(s)))
        m = d["intrinsics_at_size"]["CAM_A"]
        if isinstance(m, list):
            d["fx_fy_cx_cy_CAM_A"] = [m[0][0], m[1][1], m[0][2], m[1][2]]
        d["baseline_cm"] = try_(calib.getBaselineDistance)
        d["eeprom_json"] = try_(calib.eepromToJson)
        return d
    return {"note": "이 기록은 깊이를 쓰지 않아 보정을 파이프라인에 적용하지 않음(장치 저장값 그대로). 값은 읽기만 함.",
            "factory": try_(lambda: pack(device.readFactoryCalibration())),
            "stored": try_(lambda: pack(device.readCalibration()))}


def intrinsics_for_runinfo(calib_dump):
    out = {}
    for k in ("factory", "stored"):
        c = calib_dump.get(k)
        v = c.get("fx_fy_cx_cy_CAM_A") if isinstance(c, dict) else None
        out[k] = None if v is None else dict(zip(("fx", "fy", "cx", "cy"), [round(float(x), 3) for x in v]))
        if isinstance(c, dict):
            out[f"{k}_distortion_CAM_A"] = c.get("distortion", {}).get("CAM_A")
    return out


# ----------------------------------------------------------------------------------------------------------------- 카메라
def frames_from_camera(args, out, info, w, h):
    """(seq, dev_t_s, host_ts_s, lane_tensor, rgb_bgr, extra) 를 내보낸다. 신경망 출력과 passthrough 프레임을 seq 로 짝짓는다."""
    import depthai as dai
    from chip_bench import wrap_blob

    blob_path = Path(args.blob).expanduser()
    archive_path, blob = wrap_blob(blob_path, w, h)
    cfg = json.loads(__import__("tarfile").open(archive_path).extractfile("config.json").read())
    info["model"] = {
        "blob_file": blob_path.name, "blob_path": str(blob_path), "blob_sha256": sha256_file(blob_path), "blob_bytes": blob_path.stat().st_size,
        "blob_inputs": {k: list(v.dims) for k, v in blob.networkInputs.items()}, "blob_outputs": {k: list(v.dims) for k, v in blob.networkOutputs.items()},
        "openvino_version": try_(lambda: str(blob.version)), "nn_archive_config": cfg["model"]["inputs"][0],
        "input_normalization": "칩→블롭 입력은 uint8 BGR 0~255 그대로 (NNArchive mean 0 / scale 1, reverse_channels False). "
                               "0~1 정규화(/255)와 BGR→RGB 는 블롭 안에서 수행 (blobconverter 옵션 --scale_values=[255,255,255] --reverse_input_channels, "
                               "~/work/relu672/convert_relu672.py). 즉 저장된 rgb/*.png(BGR) 를 /255·채널 뒤집기 하면 ONNX 입력과 같다.",
        "lane_output": {"name": args.lane_layer, "expected_shape": [1, 2, h, w], "dtype": "float32",
                        "channels": {"0": "background (배경)", "1": "lane (차선)"},
                        "decision_rule": "lane = logit[1] > logit[0] (소프트맥스 전 원시 logit, postprocess_variants3.py L0 규약)"},
    }
    device = dai.Device(dai.DeviceInfo(args.ip))
    info["device"] = {"mxid": try_(device.getDeviceId, ""), "product": try_(device.getProductName, ""),
                      "platform": try_(device.getPlatformAsString, ""), "bootloader": try_(device.getBootloaderVersion, ""),
                      "cameras": try_(lambda: [str(c) for c in device.getConnectedCameras()], [])}
    info["depthai_version"] = dai.__version__
    calib = dump_calibration(device, dai, w, h)
    write_json(out / "calibration.json", calib)
    info["camera_intrinsics_672x384"] = intrinsics_for_runinfo(calib)
    with dai.Pipeline(device) as pipeline:
        archive = dai.NNArchive(str(archive_path))
        camera = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        resize = getattr(dai.ImgResizeMode, args.resize_mode)
        net = pipeline.create(dai.node.NeuralNetwork).build(camera, archive, fps=args.fps, resizeMode=resize)
        if args.nn_threads:
            net.setNumInferenceThreads(args.nn_threads)
        info["nn_inference_threads"] = args.nn_threads or "기본값 (depthai 기본 2)"
        net.input.setBlocking(True)          # 건너뜀 없이 연속 기록이 목적: 최신화 큐(can_demo 의 maxSize 1·비차단) 대신 차단 큐
        net.input.setMaxSize(4)
        info["chip_input"] = {"resize_mode": args.resize_mode, "letterbox": args.resize_mode == "LETTERBOX",
                              "note": "NeuralNetwork.build(camera, archive, fps, resizeMode): 센서 프레임을 칩이 이 방식으로 672×384 로 만든다. "
                                      "호스트 쪽 전처리(레터박스·리사이즈)는 없음. 실제 적용된 크롭·스케일은 아래 transformation 참고",
                              "nn_input_queue": "blocking, maxSize 4 (can_demo 는 maxSize 1 비차단 = 최신 프레임만)"}
        out_q = net.out.createOutputQueue(maxSize=16, blocking=False)
        pt_q = net.passthrough.createOutputQueue(maxSize=16, blocking=False)
        pipeline.start()
        info["camera_started_iso"] = iso()
        write_json(out / "run_info.json", info)
        tensors, frames_by_seq, first = {}, {}, True
        while not STOP.is_set() and pipeline.isRunning():
            got = False
            for msg in out_q.tryGetAll():
                tensors[msg.getSequenceNum()] = msg
                got = True
            for fr in pt_q.tryGetAll():
                frames_by_seq[fr.getSequenceNum()] = fr
                got = True
            if not got:
                time.sleep(0.004)
                yield None
                continue
            for seq in sorted(tensors):
                if seq not in frames_by_seq:
                    if len(tensors) > 8:              # 짝 프레임이 안 오면(이더넷 드롭) 텐서만이라도 기록
                        fr = None
                    else:
                        continue
                else:
                    fr = frames_by_seq.pop(seq)
                msg = tensors.pop(seq)
                t_send = time.time()
                if first:
                    names = list(msg.getAllLayerNames())
                    info["nn_outputs_received"] = {n: {"shape": list(np.asarray(msg.getTensor(n, dequantize=True)).shape),
                                                       "dtype": str(try_(lambda n=n: msg.getTensorDatatype(n), ""))} for n in names}
                    if fr is not None:
                        info["chip_input"]["received_frame"] = {"width": fr.getWidth(), "height": fr.getHeight(), "type": str(try_(fr.getType)),
                                                                "source_width": try_(fr.getSourceWidth), "source_height": try_(fr.getSourceHeight),
                                                                "source_hfov_deg": try_(fr.getSourceHFov), "source_vfov_deg": try_(fr.getSourceVFov)}
                        info["chip_input"]["transformation"] = transformation_dump(fr)
                    write_json(out / "run_info.json", info)
                    first = False
                lane = np.asarray(msg.getTensor(args.lane_layer, dequantize=True), np.float32)
                rgb = fr.getCvFrame() if fr is not None else None
                extra = {"frame_dev_t_s": sec(fr.getTimestampDevice()) if fr is not None else float("nan"),
                         "frame_seq": fr.getSequenceNum() if fr is not None else -1}
                yield seq, sec(msg.getTimestampDevice()), sec(msg.getTimestamp()), t_send, lane, rgb, extra
        time.sleep(0.3)
        pipeline.stop()


def frames_fake(args, out, info, w, h):
    """--dry-run: 카메라 없이 가짜 텐서·프레임으로 파일 구조·CSV·요약을 점검."""
    info["model"] = {"blob_file": Path(args.blob).expanduser().name, "note": "dry-run: 블롭을 열지 않음"}
    info["chip_input"] = {"resize_mode": args.resize_mode, "letterbox": args.resize_mode == "LETTERBOX", "note": "dry-run"}
    write_json(out / "calibration.json", {"note": "dry-run: 보정 없음"})
    info["camera_intrinsics_672x384"] = {"factory": None, "stored": None, "note": "dry-run"}
    write_json(out / "run_info.json", info)
    rng = np.random.default_rng(0)
    t0 = time.monotonic()
    seq = 100
    while not STOP.is_set():
        time.sleep(max(0.0, t0 + (seq - 100) / args.fps - time.monotonic()))
        lane = rng.normal(0, 3, (1, 2, h, w)).astype(np.float32)
        rgb = rng.integers(0, 255, (h, w, 3), dtype=np.uint8)
        if seq == 103:              # 드롭 한 번 흉내
            seq += 1
        yield seq, (seq - 100) / args.fps, time.time(), time.time(), lane, rgb, {"frame_dev_t_s": (seq - 100) / args.fps, "frame_seq": seq}
        seq += 1


CSV_COLUMNS = ["idx", "seq", "dev_t_s", "t_send_s", "t_send_iso", "host_ts_s", "frame_seq", "frame_dev_t_s",
               "dropped_before", "rgb_missing", "lane_min", "lane_max", "lane_pos_pixels", "lane_file", "rgb_file"]


def main():
    ap = argparse.ArgumentParser(description="672×384 레인 모델 raw 텐서 연속 기록 (짧게)")
    ap.add_argument("--ip", default="169.254.1.222")
    ap.add_argument("--fps", type=float, default=5.0, help="카메라 FPS")
    ap.add_argument("--blob", default=DEFAULT_BLOB, help="레인 모델 .blob (기본: ReLU 672x384 6shave)")
    ap.add_argument("--size", default="672x384")
    ap.add_argument("--lane-layer", default="lane", help="레인 출력 레이어 이름")
    ap.add_argument("--resize-mode", choices=("CROP", "STRETCH", "LETTERBOX"), default="CROP", help="칩이 센서 프레임을 신경망 입력 크기로 만드는 방식 (can_demo 와 같은 기본 CROP)")
    ap.add_argument("--nn-threads", type=int, default=0, help="칩 추론 스레드 수 (0 = depthai 기본). 본체 194430107143387E00 은 기본(2)에서 크래시해 1 로 써야 함")
    ap.add_argument("--frames", type=int, default=50, help="기록할 프레임 수 (5fps 50장 ≈ 10초). 0 = 제한 없음")
    ap.add_argument("--max-seconds", type=float, default=30.0, help="안전 한계 (초). 0 = 없음")
    ap.add_argument("--out-root", default="~/Desktop")
    ap.add_argument("--tag", default="lane_raw", help="출력 폴더 이름 앞부분")
    ap.add_argument("--cam-height-m", type=float, help="카메라 장착 높이(m). 기록용. 안 주면 null")
    ap.add_argument("--cam-pitch-deg", type=float, help="카메라 피치(도, 아래 +). 기록용. 안 주면 null")
    ap.add_argument("--window", action="store_true", help="미리보기 창 (RGB + 차선 판정 덧그림, 보기용·저장 안 함). q 로 조기 종료")
    ap.add_argument("--dry-run", action="store_true", help="카메라 없이 가짜 프레임으로 점검")
    args = ap.parse_args()

    w, h = parse_size(args.size)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = Path(args.out_root).expanduser() / f"{args.tag}_{'dryrun_' if args.dry_run else ''}{stamp}_{w}x{h}"
    if out.exists():
        sys.exit(f"출력 폴더가 이미 있어 중단합니다 (덮어쓰지 않음): {out}")
    (out / "lane").mkdir(parents=True)
    (out / "rgb").mkdir()
    signal.signal(signal.SIGINT, _on_signal)
    signal.signal(signal.SIGTERM, _on_signal)

    t_wall0, t_mono0 = time.time(), time.monotonic()
    info = {
        "tool": "lane_raw_record.py", "status": "running", "dry_run": args.dry_run, "start_time_iso": iso(t_wall0),
        "argv": sys.argv, "args": vars(args), "host": platform.node(), "python": sys.version.split()[0], "output_dir": str(out),
        "camera_fps_requested": args.fps, "input_size": [w, h],
        "files": {"lane": "lane/<seq>.npy  (1,2,H,W) float32 raw logits, np.load 로 읽음", "rgb": "rgb/<seq>.png  칩 입력 프레임 (BGR, cv2.imread 그대로)",
                  "frames_csv": "frames.csv  seq 로 lane/rgb 와 대응"},
        "timestamps": {"dev_t_s": "NNData.getTimestampDevice() = 칩 시계 기준 촬영 시각(초). 신경망 출력은 입력 프레임의 시각을 물려받음",
                       "host_ts_s": "NNData.getTimestamp() = 호스트 시계에 동기된 촬영 시각(초, 단조 시계)",
                       "t_send_s": "PC 가 신경망 결과를 큐에서 꺼낸 wall-clock 시각 (time.time(), epoch 초) — 요청서의 'PC 수신 타임스탬프'",
                       "frame_dev_t_s": "passthrough 프레임의 칩 시각 (dev_t_s 와 같아야 함)"},
        "drop_detection": "seq 번호의 빈 구간 (dropped_before = 직전 기록 프레임과의 seq 차 − 1). rgb_missing=1 이면 텐서는 있는데 짝 프레임이 안 온 것",
        "vehicle": {"speed": None, "heading": None,
                    "reason": "이 PC(카메라PC)에는 CAN 하드웨어(Kvaser)가 연결돼 있지 않아 자차 속도·헤딩을 받을 수 없음 (vcan0 가상 버스만 존재). "
                              "별도 CAN 로그가 있으면 t_send_s(epoch) 또는 dev_t_s 로 맞출 것"},
        "camera_mount": {"height_m": args.cam_height_m, "pitch_deg": args.cam_pitch_deg,
                         "note": "실측값 아님 (명령행 인자 그대로). null 이면 미지정" if args.cam_height_m is not None or args.cam_pitch_deg is not None
                         else "미지정 (실측값 없음). 이전 v18 실행에서는 0.9 m / 0° 를 가정값으로 썼음"},
    }
    use_win = False
    if args.window:
        disp = find_display()
        if disp is None:
            print("경고: 사용할 수 있는 화면(DISPLAY)을 못 찾아 창 없이 기록합니다.", flush=True)
        else:
            use_win = True
            cv2.namedWindow(WIN, cv2.WINDOW_AUTOSIZE)
            print(f"미리보기 창 켬 (DISPLAY={disp}). q 로 조기 종료.", flush=True)
    info["preview_window"] = use_win

    gen = (frames_fake if args.dry_run else frames_from_camera)(args, out, info, w, h)
    fh = open(out / "frames.csv", "w", newline="", buffering=1, encoding="utf-8")
    csvw = csv.writer(fh)
    csvw.writerow(CSV_COLUMNS)
    n, n_drop, n_missing_rgb, prev_seq = 0, 0, 0, None
    gmin, gmax, shape, dtype = float("inf"), float("-inf"), None, None
    status, first_shape_warned = "finished", False
    try:
        for item in gen:
            if item is None:
                if use_win and (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
                    STOP_REASON["reason"] = "q 키"
                    STOP.set()
                if args.max_seconds and time.monotonic() - t_mono0 >= args.max_seconds:
                    STOP_REASON["reason"] = f"--max-seconds {args.max_seconds:g} 초과 (프레임 {n}/{args.frames})"
                    STOP.set()
                continue
            seq, dev_t, host_ts, t_send, lane, rgb, extra = item
            if shape is None:
                shape, dtype = list(lane.shape), str(lane.dtype)
                if shape != [1, 2, h, w] and not first_shape_warned:
                    print(f"경고: 레인 텐서 모양 {shape} 이 기대 (1,2,{h},{w}) 와 다름", flush=True)
                    first_shape_warned = True
            drop = max(seq - prev_seq - 1, 0) if prev_seq is not None else 0
            prev_seq = seq
            n_drop += drop
            n += 1
            lf = f"lane/{seq:06d}.npy"
            np.save(out / lf, lane)
            rf = ""
            if rgb is not None:
                rf = f"rgb/{seq:06d}.png"
                cv2.imwrite(str(out / rf), rgb)
            else:
                n_missing_rgb += 1
            lmin, lmax = float(lane.min()), float(lane.max())
            gmin, gmax = min(gmin, lmin), max(gmax, lmax)
            pos = int((lane[0, 1] > lane[0, 0]).sum()) if lane.ndim == 4 and lane.shape[1] == 2 else -1
            csvw.writerow([n, seq, f"{dev_t:.6f}", f"{t_send:.6f}", iso(t_send), f"{host_ts:.6f}", extra["frame_seq"], f"{extra['frame_dev_t_s']:.6f}",
                           drop, int(rgb is None), f"{lmin:.4f}", f"{lmax:.4f}", pos, lf, rf])
            el = time.monotonic() - t_mono0
            print(f"[{el:6.2f}s] #{n} seq {seq} dev_t {dev_t:.3f} drop {drop} lane min/max {lmin:.2f}/{lmax:.2f} pos {pos}", flush=True)
            if use_win and rgb is not None:
                view = rgb.copy()
                if pos >= 0:
                    view[lane[0, 1] > lane[0, 0]] = (0, 255, 0)
                cv2.putText(view, f"seq {seq}  #{n}/{args.frames or '-'}  drop {n_drop}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow(WIN, view)
                if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q")):
                    STOP_REASON["reason"] = "q 키"
                    STOP.set()
            if args.frames and n >= args.frames:
                STOP_REASON["reason"] = f"--frames {args.frames} 도달"
                STOP.set()
            if args.max_seconds and el >= args.max_seconds:
                STOP_REASON["reason"] = STOP_REASON["reason"] or f"--max-seconds {args.max_seconds:g} 초과"
                STOP.set()
    except Exception as e:  # noqa: BLE001
        status = "error"
        STOP_REASON["reason"] = f"오류: {type(e).__name__}: {e}"
        print(STOP_REASON["reason"], flush=True)
    finally:
        try:
            gen.close()
        except Exception as e:  # noqa: BLE001
            print(f"종료 중 경고: {e}", flush=True)
        if use_win:
            cv2.destroyAllWindows()
            cv2.waitKey(1)
        fh.flush()
        os.fsync(fh.fileno())
        fh.close()
        dur = time.monotonic() - t_mono0
        summary = {"frames_saved": n, "dropped_total": n_drop, "rgb_missing": n_missing_rgb, "avg_fps": round(n / max(dur, 1e-9), 3),
                   "lane_tensor": {"shape": shape, "dtype": dtype, "min": None if n == 0 else round(gmin, 4), "max": None if n == 0 else round(gmax, 4)}}
        info.update(status=status, end_time_iso=iso(), duration_s=round(dur, 3), exit_reason=STOP_REASON["reason"] or "알 수 없음", summary=summary)
        write_json(out / "run_info.json", info)
        nfiles = write_sha256sums(out)
        total = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
        print(f"\n완료: 폴더 {out}\n파일 {nfiles + 1}개 (SHA256SUMS 포함), 총 {total / 1e6:.1f} MB\n"
              f"프레임 {n}개, drop {n_drop}, RGB 누락 {n_missing_rgb}, 평균 {summary['avg_fps']} fps, 종료 사유: {info['exit_reason']}\n"
              f"lane 텐서: shape {shape} dtype {dtype} min {summary['lane_tensor']['min']} max {summary['lane_tensor']['max']}", flush=True)


if __name__ == "__main__":
    main()
