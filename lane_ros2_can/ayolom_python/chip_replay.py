"""oak_replay.py  저장된 RGB 사진을 OAK-D 칩의 A-YOLOM 차선 모델에 넣고 결과를 받는다 (depthai 3.x).

카메라 센서는 쓰지 않는다. 호스트 -> 칩 입력 큐로 사진을 보내고, 칩이 추론한 원시 출력(lane 로짓)을 받는다.
MATLAB 에서 pyenv(OutOfProcess) 로 부른다 (ayolom_result/ayolom_chip_run.m (AYolom_matlab/python/oak_replay.py 사본)).
파이썬 단독 시험:  ~/venvs/camera_ai/bin/python oak_replay.py <사진.png>

모델(기본): A-YOLOM(n) CAM01 ft1 L0_lane_only 672x384, 6 SHAVE (~/Desktop/ayolom_672x384_blob_onnx). 입력 크기는 블롭에서 읽음 (lane 출력이 원본 ft1 과 완전히 같은 변형)
  입력 images U8 BGR planar 512x288 (블롭 안에서 RGB 변환·/255)
  출력 lane (1,2,288,512) 로짓, ch0 배경·ch1 차선 -> 차선 확률 = sigmoid(ch1 - ch0), 마스크 = ch1 - ch0 > 0 (확률 0.5)
전처리:
  letterbox : 비율 유지 축소 + 회색(114) 채움 (A-YOLOM 공식 전처리, postprocess.letterbox_fixed 와 같음)
  crop      : 원본에서 16:9 띠(가로 전체, 세로 crop_top 부터)를 잘라 512x288 로 축소. 띠 밖은 결과 0
"""
import json
import tarfile
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import depthai as dai

W, H, PAD = 672, 384, 114          # open() 에서 블롭 입력 크기로 다시 맞춤
DEFAULT_BLOB = str(Path.home() / "Desktop/ayolom_672x384_blob_onnx/blob/a_yolom_n_cam01_ft1_L0_lane_only_672x384_openvino_2022.1_6shave.blob")
_S = {}


def _wrap_blob(blob_path):
    """블롭을 최소 NNArchive 로 감싼다 (칩 위 해석기 없이 원시 출력). camera_ai chip_bench.wrap_blob 과 같은 구성."""
    blob = dai.OpenVINO.Blob(str(blob_path))
    name = Path(blob_path).stem
    cfg = {"config_version": "1.0", "model": {
        "metadata": {"name": name, "path": Path(blob_path).name, "precision": "float16"},
        "inputs": [{"name": next(iter(blob.networkInputs)), "dtype": "uint8", "input_type": "image",
                    "shape": [1, 3, H, W], "layout": "NCHW",
                    "preprocessing": {"mean": [0, 0, 0], "scale": [1, 1, 1], "reverse_channels": False,
                                      "interleaved_to_planar": False, "dai_type": "BGR888p"}}],
        "outputs": [{"name": n, "dtype": "float32"} for n in blob.networkOutputs],
        "heads": []}}
    tmp = Path(tempfile.mkdtemp(prefix="ayolom_"))
    (tmp / "config.json").write_text(json.dumps(cfg, indent=2))
    arc = tmp / f"{name}.tar.xz"
    with tarfile.open(arc, "w:xz") as t:
        t.add(tmp / "config.json", arcname="config.json")
        t.add(blob_path, arcname=Path(blob_path).name)
    return arc, blob


def open(blob=DEFAULT_BLOB, ip="169.254.1.222", live=False, fps=10.0):
    global W, H
    if _S:
        close()
    dims = next(iter(dai.OpenVINO.Blob(str(Path(blob).expanduser())).networkInputs.values())).dims   # [W, H, C, N]
    W, H = int(dims[0]), int(dims[1])
    arc, b = _wrap_blob(Path(blob).expanduser())
    device = dai.Device(dai.DeviceInfo(str(ip)))
    pipeline = dai.Pipeline(device)
    net = pipeline.create(dai.node.NeuralNetwork)
    net.setNNArchive(dai.NNArchive(str(arc)))
    in_q = net.input.createInputQueue()
    out_q = net.out.createOutputQueue()
    cam_q = None
    if live:                                                   # 카메라 센서(CAM_A)에서 블롭 입력 크기로 바로 받음 (호스트가 칩 입력 큐로 다시 보냄)
        cam = pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        cam_q = cam.requestOutput((W, H), dai.ImgFrame.Type.BGR888i, fps=float(fps)).createOutputQueue(maxSize=2, blocking=False)
    pipeline.start()
    _S.update(device=device, pipeline=pipeline, in_q=in_q, out_q=out_q, cam_q=cam_q, seq=0)
    return {"blob": Path(blob).name, "shaves": int(b.numShaves), "outputs": list(b.networkOutputs),
            "device_id": device.getDeviceId(), "ip": str(ip), "input": [W, H], "live": bool(live)}


def _prep(img, fit, crop_top):
    """BGR 원본 -> (512x288 캔버스, 되돌리기 정보)."""
    oh, ow = img.shape[:2]
    if fit == "crop":
        ch = min(oh, round(ow * H / W))
        top = int(min(max(0, crop_top if crop_top >= 0 else (oh - ch) // 2), oh - ch))
        band = img[top:top + ch]
        canvas = cv2.resize(band, (W, H), interpolation=cv2.INTER_AREA)
        return canvas, ("crop", top, ch, ow, oh)
    r = min(W / ow, H / oh)
    nw, nh = round(ow * r), round(oh * r)
    left, top = (W - nw) // 2, (H - nh) // 2
    canvas = np.full((H, W, 3), PAD, np.uint8)
    canvas[top:top + nh, left:left + nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return canvas, ("letterbox", left, top, nw, nh, ow, oh)


def _back(d, info):
    """512x288 로짓 차이 -> 원본 크기 (선형 보간, postprocess_variants3.lane_mask 와 같은 방식)."""
    if info[0] == "crop":
        _, top, ch, ow, oh = info
        out = np.full((oh, ow), -50.0, np.float32)            # 띠 밖 = 확률 0
        out[top:top + ch] = cv2.resize(d, (ow, ch), interpolation=cv2.INTER_LINEAR)
        return out
    _, left, top, nw, nh, ow, oh = info
    return cv2.resize(d[top:top + nh, left:left + nw], (ow, oh), interpolation=cv2.INTER_LINEAR)


def infer(path, fit="letterbox", crop_top=-1):
    """사진 한 장 -> (차선 확률 uint16 원본 크기 (65535 = 1), 칩 입력 캔버스 RGB uint8 512x288, 칩 왕복 ms)."""
    if not _S:
        raise RuntimeError("칩이 열려 있지 않습니다 (ayolom_replay_open 먼저)")
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(str(path))
    return _run(img, fit, crop_top)


def _run(img, fit, crop_top):
    """BGR 원본 한 장 -> (차선 확률 uint16, 칩 입력 캔버스 RGB, 칩 왕복 ms)."""
    canvas, info = _prep(img, str(fit), int(crop_top))
    f = dai.ImgFrame()
    f.setCvFrame(canvas, dai.ImgFrame.Type.BGR888p)
    f.setSequenceNum(_S["seq"]); _S["seq"] += 1
    t0 = time.perf_counter()
    _S["in_q"].send(f)
    msg = _S["out_q"].get()
    ms = (time.perf_counter() - t0) * 1000
    lane = np.asarray(msg.getTensor("lane", dequantize=True), np.float32)[0]
    d = _back(lane[1] - lane[0], info)
    prob = 1.0 / (1.0 + np.exp(-np.clip(d, -50, 50)))
    return (np.round(prob * 65535).astype(np.uint16), np.ascontiguousarray(canvas[:, :, ::-1]), ms)


def infer_live(timeout_s=3.0, fit="letterbox", crop_top=-1):
    """카메라 센서의 가장 최근 프레임 한 장 -> (차선 확률 uint16, 카메라 프레임 RGB uint8, 칩 왕복 ms, 프레임 시각(장치 시계 초), 프레임 번호).
    밀린 프레임은 버리고 최신 것만 쓴다(처리가 카메라 fps 보다 느려도 지연이 쌓이지 않음). open(live=True) 로 열어야 한다."""
    q = _S.get("cam_q")
    if q is None:
        raise RuntimeError("카메라 입력이 꺼져 있습니다 (open(live=True) 로 열어야 함)")
    t_end = time.monotonic() + float(timeout_s)
    msg = None
    while msg is None:
        msgs = q.tryGetAll()
        if msgs:
            msg = msgs[-1]
        elif time.monotonic() > t_end:
            raise TimeoutError("%.1f 초 동안 카메라 프레임이 오지 않았습니다" % float(timeout_s))
        else:
            time.sleep(0.002)
    img = msg.getCvFrame()
    prob, _, ms = _run(img, fit, crop_top)
    return (prob, np.ascontiguousarray(img[:, :, ::-1]), ms, msg.getTimestamp().total_seconds(), int(msg.getSequenceNum()))


def close():
    if not _S:
        return
    for k in ("pipeline", "device"):
        try:
            getattr(_S[k], "stop" if k == "pipeline" else "close")()
        except Exception:
            pass
    _S.clear()


if __name__ == "__main__":
    import sys
    print(open())
    for fit in ("letterbox", "crop"):
        p, c, ms = infer(sys.argv[1], fit)
        print(fit, p.shape, "칩 왕복 %.1f ms" % ms, "차선 픽셀(>0.5) %.2f %%" % (100 * np.mean(p > 32767)))
    close()
