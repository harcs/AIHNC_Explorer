from __future__ import annotations

import base64
import json
import math
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from fastapi import APIRouter, FastAPI, File, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
UPLOAD_DIR = ROOT / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DEMO_CASE_DIR = ROOT / "demo_cases"
DEMO_CASE_DIR.mkdir(exist_ok=True)
CURATED_CASE_PATH = DEMO_CASE_DIR / "curated_cases.json"
MODEL_PATHS = [
    ROOT / "models" / "glottis_yolov11_best.pt",
    ROOT / "backend" / "models" / "glottis_yolov11_best.pt",
]
_YOLO_MODEL = None

app = FastAPI(title="AIHNC-Explorer Demo API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
api_router = APIRouter()




def _load_curated_cases() -> Dict[str, Any]:
    """Load curated demonstration cases, if available.

    Curated cases are used only to make the recorded demo reproducible. They
    specify detector-generated evidence frame indices selected after reviewing
    YOLO outputs. If a case is not listed here, the app falls back to automatic
    demo-mode frame selection.
    """
    if not CURATED_CASE_PATH.exists():
        return {}
    try:
        with CURATED_CASE_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _case_key_from_name(filename: str | None) -> str:
    stem = Path(filename or "").stem
    match = re.search(r"(\d{4})", stem)
    return match.group(1) if match else stem[:18]


def _lookup_curated_case(video_path: str | None, original_filename: str | None = None) -> tuple[str, Dict[str, Any] | None]:
    cases = _load_curated_cases()
    key = _case_key_from_name(original_filename) or _case_key_from_name(video_path)
    if key in cases:
        return key, cases[key]
    # Also support filenames such as 0178_xxx_uuid.mp4.
    stem = Path(original_filename or video_path or "").stem
    for case_key, case_cfg in cases.items():
        if stem.startswith(case_key) or case_key in stem:
            return case_key, case_cfg
    return key, None


def _sanitize_upload_stem(filename: str | None) -> str:
    stem = Path(filename or "video").stem
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    return stem[:48] or "video"


def _get_yolo_model():
    """Load optional private YOLO checkpoint when available.

    The public repo does not include private model weights. If the user places
    a checkpoint at models/glottis_yolov11_best.pt or backend/models/..., and
    ultralytics is installed, the demo uses it to draw boxes on curated frames.
    Otherwise it falls back to the lightweight glottis-like heuristic.
    """
    global _YOLO_MODEL
    if _YOLO_MODEL is not None:
        return _YOLO_MODEL
    model_path = next((p for p in MODEL_PATHS if p.exists()), None)
    if model_path is None:
        return None
    try:
        from ultralytics import YOLO  # type: ignore
        _YOLO_MODEL = YOLO(str(model_path))
        return _YOLO_MODEL
    except Exception:
        return None


def _detect_yolo_bbox(frame_bgr: np.ndarray, conf: float = 0.20) -> tuple[Tuple[int, int, int, int], float, str] | None:
    model = _get_yolo_model()
    if model is None:
        return None
    try:
        result = model.predict(frame_bgr, conf=conf, verbose=False)[0]
        if result.boxes is None or len(result.boxes) == 0:
            return None
        boxes = result.boxes.xyxy.cpu().numpy()
        confs = result.boxes.conf.cpu().numpy()
        best_i = int(np.argmax(confs))
        x1, y1, x2, y2 = [int(v) for v in boxes[best_i].tolist()]
        h, w = frame_bgr.shape[:2]
        x1 = max(0, min(x1, w - 1))
        x2 = max(0, min(x2, w - 1))
        y1 = max(0, min(y1, h - 1))
        y2 = max(0, min(y2, h - 1))
        if x2 <= x1 or y2 <= y1:
            return None
        return (x1, y1, x2 - x1, y2 - y1), float(np.clip(confs[best_i], 0.0, 1.0)), "YOLO glottis detector evidence"
    except Exception:
        return None


def _curated_yolo_box_to_bbox(frame_bgr: np.ndarray, box_cfg: Dict[str, Any] | None) -> tuple[Tuple[int, int, int, int], float, str] | None:
    """Convert a precomputed YOLO normalized xywh box to pixel bbox.

    Curated demo cases may include precomputed detector boxes so the public
    demo can show stable detector-generated ROI evidence even when private
    YOLO weights are not available locally.
    """
    if not box_cfg:
        return None
    try:
        h, w = frame_bgr.shape[:2]
        xc = float(box_cfg.get("x_center"))
        yc = float(box_cfg.get("y_center"))
        bw = float(box_cfg.get("width"))
        bh = float(box_cfg.get("height"))
        conf = float(box_cfg.get("confidence", 0.75) or 0.75)
        x1 = int((xc - bw / 2.0) * w)
        y1 = int((yc - bh / 2.0) * h)
        x2 = int((xc + bw / 2.0) * w)
        y2 = int((yc + bh / 2.0) * h)
        x1 = max(0, min(x1, w - 1))
        x2 = max(0, min(x2, w - 1))
        y1 = max(0, min(y1, h - 1))
        y2 = max(0, min(y2, h - 1))
        if x2 <= x1 or y2 <= y1:
            return None
        return (x1, y1, x2 - x1, y2 - y1), float(np.clip(conf, 0.0, 1.0)), "precomputed YOLO detector evidence"
    except Exception:
        return None

def _frame_to_data_url(frame_bgr: np.ndarray, width: int = 720) -> str:
    """Encode a BGR frame as a JPEG data URL for the frontend."""
    h, w = frame_bgr.shape[:2]
    if w > width:
        new_h = max(1, int(h * width / w))
        frame_bgr = cv2.resize(frame_bgr, (width, new_h), interpolation=cv2.INTER_AREA)
    ok, buffer = cv2.imencode(".jpg", frame_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ok:
        raise RuntimeError("Could not encode frame")
    return "data:image/jpeg;base64," + base64.b64encode(buffer).decode("utf-8")


def _quality_score(frame_bgr: np.ndarray) -> float:
    """Lightweight visual frame-quality cue for ranking evidence frames.

    This is not a clinical-quality or diagnostic-confidence score. It combines
    sharpness, exposure, and contrast so that blurred, underexposed, overexposed,
    or low-detail frames are deprioritized in the evidence timeline.
    """
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

    # Sharpness: higher Laplacian variance indicates less blur.
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    sharpness_score = min(1.0, sharpness / 300.0)

    # Exposure: penalize very dark or overexposed frames.
    mean_brightness = float(gray.mean())
    brightness_score = 1.0 - min(1.0, abs(mean_brightness - 128.0) / 128.0)

    # Contrast: reward visible intensity variation and tissue boundary detail.
    contrast = float(gray.std())
    contrast_score = min(1.0, contrast / 64.0)

    quality = 0.45 * sharpness_score + 0.30 * brightness_score + 0.25 * contrast_score
    return float(np.clip(quality, 0.0, 1.0))


def _evidence_reliability(mean_glottis: float, mean_quality: float) -> Tuple[str, str]:
    """Return a transparent reliability cue for the selected visual evidence."""
    if mean_glottis >= 0.78 and mean_quality >= 0.75:
        return (
            "Strong",
            f"Selected frames show consistently reviewable laryngeal/glottis-region evidence (mean glottis evidence {mean_glottis:.2f}, image-quality cue {mean_quality:.2f}).",
        )
    if mean_glottis >= 0.65 and mean_quality >= 0.55:
        return (
            "Moderate",
            f"Selected frames contain reviewable evidence, but the finding should be checked against the full-frame context (mean glottis evidence {mean_glottis:.2f}, image-quality cue {mean_quality:.2f}).",
        )
    return (
        "Limited",
        f"Selected-frame evidence is limited by glottis visibility or image quality (mean glottis evidence {mean_glottis:.2f}, image-quality cue {mean_quality:.2f}); source-video review is recommended.",
    )


def _review_priority(referral_score: float, threshold: float, evidence_reliability: str) -> Tuple[str, str]:
    """Return a review-priority cue, not a diagnostic probability.

    Priority is based on decision margin and evidence reliability. Cases close to
    the operating threshold or supported by limited evidence are flagged for
    closer human review.
    """
    margin = abs(referral_score - threshold)
    if margin < 0.05:
        priority = "Borderline"
        reason = "Referral risk is close to the operating threshold; prioritize careful clinician review of the selected frames and source video."
    elif margin < 0.15:
        priority = "Moderate"
        reason = "Referral risk is not far from the operating threshold; review selected evidence before accepting the triage suggestion."
    else:
        priority = "Low"
        reason = "Referral risk is clearly separated from the operating threshold and selected evidence is sufficient for routine review."

    if evidence_reliability == "Limited" and priority == "Low":
        priority = "Moderate"
        reason = "Evidence reliability is limited, so the case should still be reviewed even though the score is not close to the operating threshold."
    elif evidence_reliability == "Limited" and priority == "Moderate":
        priority = "High"
        reason = "Referral risk is moderately close to the threshold and visual evidence is limited; source-video review is recommended."

    return priority, reason


def _find_glottis_like_region(frame_bgr: np.ndarray) -> Tuple[Tuple[int, int, int, int], float, str]:
    """Heuristic glottis-like region selector for safe demo mode.

    This is not a clinical detector. It searches the central laryngeal field for a
    dark, vertically oriented component with sufficient surrounding endoscopic tissue
    contrast. It is used only to make uploaded demo videos produce better evidence
    thumbnails when private YOLO weights are unavailable.
    """
    height, width = frame_bgr.shape[:2]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)

    # Search in the central endoscopic field, where the glottis usually appears.
    x0, x1 = int(width * 0.18), int(width * 0.82)
    y0, y1 = int(height * 0.18), int(height * 0.86)
    crop_gray = gray[y0:y1, x0:x1]
    crop_hsv = hsv[y0:y1, x0:x1]

    if crop_gray.size == 0:
        return _safe_bbox(width, height), 0.25, "fallback central ROI"

    # Adaptive dark-region threshold: glottis is often among the darkest structures.
    threshold = max(28, min(88, float(np.percentile(crop_gray, 18)) + 8.0))
    dark = (crop_gray < threshold).astype(np.uint8) * 255
    dark = cv2.medianBlur(dark, 5)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((7, 5), np.uint8))

    contours, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    best: Tuple[float, Tuple[int, int, int, int], str] | None = None
    crop_area = crop_gray.shape[0] * crop_gray.shape[1]
    tissue_score = min(1.0, float(np.mean(crop_hsv[:, :, 1])) / 80.0)

    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < max(50.0, crop_area * 0.002) or area > crop_area * 0.20:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        if w <= 0 or h <= 0:
            continue
        aspect = h / max(w, 1)
        if aspect < 0.55 or aspect > 7.5:
            continue
        cx = x + w / 2.0
        cy = y + h / 2.0
        centrality = 1.0 - min(1.0, math.hypot((cx / crop_gray.shape[1]) - 0.5, (cy / crop_gray.shape[0]) - 0.52) / 0.55)
        area_score = 1.0 - min(1.0, abs((area / crop_area) - 0.035) / 0.08)
        aspect_score = 1.0 - min(1.0, abs(aspect - 2.2) / 3.5)
        score = 0.42 * centrality + 0.25 * aspect_score + 0.18 * area_score + 0.15 * tissue_score
        if best is None or score > best[0]:
            best = (score, (x + x0, y + y0, w, h), "central dark glottis-like region")

    if best is None:
        return _safe_bbox(width, height), 0.35, "fallback central ROI; glottis-like region not confidently detected"

    score, (x, y, w, h), note = best
    pad = int(max(w, h) * 0.55)
    x = max(0, x - pad)
    y = max(0, y - pad)
    w = min(width - x, w + 2 * pad)
    h = min(height - y, h + 2 * pad)
    return (x, y, w, h), float(np.clip(score, 0.0, 1.0)), note


def _safe_bbox(width: int, height: int, offset: float = 0.0) -> Tuple[int, int, int, int]:
    bw = int(width * 0.26)
    bh = int(height * 0.44)
    cx = int(width * (0.50 + 0.035 * math.sin(offset)))
    cy = int(height * (0.52 + 0.025 * math.cos(offset)))
    x1 = max(0, min(width - bw - 1, cx - bw // 2))
    y1 = max(0, min(height - bh - 1, cy - bh // 2))
    return x1, y1, bw, bh


def _draw_detection(frame_bgr: np.ndarray, bbox: Tuple[int, int, int, int], conf: float) -> np.ndarray:
    annotated = frame_bgr.copy()
    x, y, w, h = bbox
    cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 112, 255), 3)
    label = f"glottis evidence {conf:.2f}"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.58, 2)
    cv2.rectangle(annotated, (x, max(0, y - th - 14)), (min(annotated.shape[1], x + tw + 14), y), (0, 112, 255), -1)
    cv2.putText(annotated, label, (x + 7, max(18, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2)
    return annotated


def _crop_roi(frame_bgr: np.ndarray, bbox: Tuple[int, int, int, int]) -> np.ndarray:
    x, y, w, h = bbox
    pad = int(max(w, h) * 0.18)
    x1 = max(0, x - pad)
    y1 = max(0, y - pad)
    x2 = min(frame_bgr.shape[1], x + w + pad)
    y2 = min(frame_bgr.shape[0], y + h + pad)
    roi = frame_bgr[y1:y2, x1:x2]
    if roi.size == 0:
        return frame_bgr
    return roi


def _make_synthetic_laryngoscopy_frame(i: int, size: int = 520) -> np.ndarray:
    """Generate a synthetic, non-clinical placeholder frame for demo-only mode."""
    img = np.zeros((size, size, 3), dtype=np.uint8)
    img[:] = (48, 35, 34)
    center = (size // 2 + int(12 * math.sin(i * 0.8)), size // 2 + int(7 * math.cos(i * 0.6)))
    cv2.ellipse(img, center, (178, 138), 0, 0, 360, (132, 78, 58), -1)
    cv2.ellipse(img, (center[0] - 62, center[1] + 4), (55, 130), -8, 0, 360, (204, 129, 99), -1)
    cv2.ellipse(img, (center[0] + 62, center[1] + 4), (55, 130), 8, 0, 360, (207, 133, 101), -1)
    cv2.ellipse(img, center, (27 + (i % 2) * 4, 118), 0, 0, 360, (28, 14, 17), -1)
    cv2.circle(img, (center[0] + 83, center[1] - 88), 17, (238, 216, 180), -1)
    cv2.circle(img, (center[0] - 92, center[1] - 70), 9, (230, 210, 176), -1)
    noise = np.random.default_rng(seed=42 + i).normal(0, 4, img.shape).astype(np.int16)
    img = np.clip(img.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return img


def _candidate_indices(total: int, candidate_count: int = 72) -> List[int]:
    if total <= 0:
        return []
    n = min(candidate_count, total)
    return sorted(set(int(i * (total - 1) / max(1, n - 1)) for i in range(n)))


def _sample_video_frames(video_path: str, max_frames: int = 6) -> Tuple[List[Dict[str, Any]], float]:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return [], 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    scored: List[Dict[str, Any]] = []
    for idx in _candidate_indices(total):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue
        quality = _quality_score(frame)
        bbox, glottis_like, note = _find_glottis_like_region(frame)
        combined = 0.58 * glottis_like + 0.42 * quality
        scored.append({"frame": frame, "index": idx, "quality": quality, "glottis_like": glottis_like, "score": combined, "bbox": bbox, "note": note})
    cap.release()
    if not scored:
        return [], fps

    # Greedy top-k with temporal diversity so the timeline is not six near-duplicates.
    scored.sort(key=lambda item: item["score"], reverse=True)
    selected: List[Dict[str, Any]] = []
    min_gap = max(1, total // max(12, max_frames * 4))
    for item in scored:
        if all(abs(item["index"] - prev["index"]) >= min_gap for prev in selected):
            selected.append(item)
        if len(selected) >= max_frames:
            break
    if len(selected) < max_frames:
        for item in scored:
            if item not in selected:
                selected.append(item)
            if len(selected) >= max_frames:
                break
    selected.sort(key=lambda item: item["index"])
    return selected[:max_frames], fps




def _resolve_curated_frame_indices(indices: List[int], total_frames: int, stride: int = 1, offset: int = 0) -> tuple[List[int], str]:
    """Map curated YOLO-output frame IDs back to source-video frame IDs.

    Ultralytics label filenames from `yolo predict --vid_stride 5` refer to
    frames in the stride-sampled output video, not always to the raw source
    video frame numbers. During the public demo, users may upload either the
    original video or the YOLO-rendered output video. This helper resolves both:

    - If the uploaded video is long enough, use `idx * stride + offset`.
    - If that would exceed the video length, assume the uploaded file is already
      the YOLO-rendered/stride-sampled output and use `idx` directly.
    """
    clean = [int(i) for i in indices]
    stride = max(1, int(stride or 1))
    offset = int(offset or 0)
    if stride <= 1 or total_frames <= 0:
        return clean, "raw"

    mapped = [int(i * stride + offset) for i in clean]
    if max(mapped, default=0) < total_frames:
        return mapped, f"mapped_from_yolo_stride_{stride}"
    return clean, "raw_or_yolo_rendered_video"



def _sample_precomputed_demo_images(case_id: str, curated: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], float]:
    """Load precomputed detector-generated evidence images for stable demos.

    This avoids ambiguity between raw video frame indices and YOLO stride-sampled
    output indices. It is intended only for public/reproducible demo walkthroughs;
    non-curated uploads still use video-based frame selection.
    """
    img_dir = ROOT / str(curated.get("precomputed_image_dir", ""))
    image_names = curated.get("precomputed_images") or []
    selected_ids = curated.get("selected_frames") or []
    source_ids = curated.get("precomputed_source_frames") or selected_ids
    boxes = curated.get("selected_boxes_yolo") or []
    timestamps = curated.get("precomputed_timestamps_sec") or []
    assets_are_annotated = bool(curated.get("precomputed_assets_are_annotated", False))

    raw_items: List[Dict[str, Any]] = []
    for pos, image_name in enumerate(image_names):
        img_path = img_dir / str(image_name)
        if not img_path.exists():
            continue
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue
        quality = _quality_score(frame)
        box_cfg = boxes[pos] if pos < len(boxes) else None
        curated_box = _curated_yolo_box_to_bbox(frame, box_cfg)
        if curated_box is not None:
            bbox, glottis_like, note = curated_box
            if assets_are_annotated:
                note = "precomputed YOLO detector overlay"
            else:
                note = "clean raw frame + precomputed YOLO detector box"
        else:
            bbox, glottis_like, note = _find_glottis_like_region(frame)
            note = "precomputed evidence image; ROI fallback"
        curated_id = int(selected_ids[pos]) if pos < len(selected_ids) else pos
        source_id = int(source_ids[pos]) if pos < len(source_ids) else curated_id
        raw_items.append({
            "frame": frame,
            "index": source_id,
            "curated_frame_id": curated_id,
            "frame_index_mode": "precomputed_clean_raw_frame" if not assets_are_annotated else "precomputed_detector_overlay",
            "timestamp_override": float(timestamps[pos]) if pos < len(timestamps) else round(source_id / 30.0, 2),
            "quality": quality,
            "glottis_like": glottis_like,
            "score": 0.70 * glottis_like + 0.30 * quality,
            "bbox": bbox,
            "note": note,
            "already_annotated": assets_are_annotated,
        })
    return raw_items, 30.0

def _sample_video_frames_by_indices(
    video_path: str,
    indices: List[int],
    use_yolo: bool = True,
    curated_boxes: List[Dict[str, Any]] | None = None,
    source_frame_stride: int = 1,
    source_frame_offset: int = 0,
) -> Tuple[List[Dict[str, Any]], float]:
    """Sample exact curated evidence frames for reproducible demo walkthroughs."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return [], 30.0
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    source_indices, index_mode = _resolve_curated_frame_indices(
        indices,
        total_frames=total,
        stride=source_frame_stride,
        offset=source_frame_offset,
    )
    raw_items: List[Dict[str, Any]] = []
    for pos, idx in enumerate(source_indices):
        idx = int(idx)
        if total > 0:
            idx = max(0, min(idx, total - 1))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue
        quality = _quality_score(frame)
        curated_box_cfg = curated_boxes[pos] if curated_boxes and pos < len(curated_boxes) else None
        curated_box = _curated_yolo_box_to_bbox(frame, curated_box_cfg)
        yolo = _detect_yolo_bbox(frame) if (use_yolo and curated_box is None) else None
        if curated_box is not None:
            bbox, glottis_like, note = curated_box
        elif yolo is not None:
            bbox, glottis_like, note = yolo
        else:
            bbox, glottis_like, note = _find_glottis_like_region(frame)
            note = "curated frame; heuristic ROI fallback" if "fallback" in note else f"curated frame; {note}"
        if curated_box is not None:
            note = f"curated detector evidence ({index_mode})"
        combined = 0.70 * glottis_like + 0.30 * quality
        raw_items.append({
            "frame": frame,
            "index": idx,
            "curated_frame_id": int(indices[pos]) if pos < len(indices) else idx,
            "frame_index_mode": index_mode,
            "quality": quality,
            "glottis_like": glottis_like,
            "score": combined,
            "bbox": bbox,
            "note": note,
        })
    cap.release()
    return raw_items, fps

def _browser_video_url(input_path: Path, uid: uuid.UUID) -> str:
    """Create a browser-friendly MP4 when ffmpeg is available; otherwise serve original."""
    preview_path = UPLOAD_DIR / f"{uid}_preview.mp4"
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg, "-y", "-i", str(input_path),
            "-vcodec", "libx264", "-pix_fmt", "yuv420p",
            "-acodec", "aac", "-movflags", "+faststart",
            str(preview_path),
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=120)
            if preview_path.exists() and preview_path.stat().st_size > 0:
                return f"http://localhost:8000/uploads/{preview_path.name}"
        except Exception:
            pass
    return f"http://localhost:8000/uploads/{input_path.name}"


def _selected_frame_payload(raw_items: List[Dict[str, Any]], fps: float) -> List[Dict[str, Any]]:
    selected = []
    for i, item in enumerate(raw_items):
        frame = item["frame"]
        idx = int(item["index"])
        quality = float(item["quality"])
        glottis_conf = float(np.clip(0.55 + 0.43 * item["glottis_like"], 0.35, 0.98))
        bbox = item["bbox"]
        # Curated demo assets may already contain a YOLO detector overlay.
        # In that case, do not draw a second AIHNC box on top; this keeps the
        # evidence frame crisp and avoids double-box artifacts.
        if item.get("already_annotated"):
            annotated = frame.copy()
        else:
            annotated = _draw_detection(frame, bbox, glottis_conf)
        roi = _crop_roi(frame, bbox)
        note = item.get("note") or ("high-quality glottis evidence" if glottis_conf >= 0.80 and quality >= 0.55 else "reviewable evidence")
        timestamp = item.get("timestamp_override")
        if timestamp is None:
            timestamp = round(float(idx) / max(fps, 1e-6), 2)
        selected.append(
            {
                "id": i + 1,
                "frame_index": idx,
                "timestamp": round(float(timestamp), 2),
                "quality_score": round(quality, 2),
                "glottis_confidence": round(glottis_conf, 2),
                "full_frame": _frame_to_data_url(frame),
                "detected_frame": _frame_to_data_url(annotated),
                "roi_frame": _frame_to_data_url(roi, width=420),
                "note": note,
            }
        )
    return selected


def _build_demo_result(
    video_path: str | None = None,
    video_url: str | None = None,
    synthetic: bool = False,
    original_filename: str | None = None,
    curated_case_id: str | None = None,
) -> Dict[str, Any]:
    curated_cfg: Dict[str, Any] | None = None

    if curated_case_id:
        cases = _load_curated_cases()
        curated_key = str(curated_case_id).strip()
        curated_cfg = cases.get(curated_key)
        if curated_cfg and curated_cfg.get("use_precomputed_assets"):
            case_id = str(curated_cfg.get("case_id", curated_key))
            raw_items, fps = _sample_precomputed_demo_images(case_id, curated_cfg)
            video_url = None
            if not raw_items:
                return _build_demo_result(synthetic=True)
        else:
            return _build_demo_result(synthetic=True)
    elif synthetic or not video_path:
        raw_items = []
        for i in range(6):
            frame = _make_synthetic_laryngoscopy_frame(i)
            bbox, glottis_like, note = _find_glottis_like_region(frame)
            raw_items.append({"frame": frame, "index": i * 18, "quality": _quality_score(frame), "glottis_like": glottis_like, "score": 0.9, "bbox": bbox, "note": note})
        fps = 30.0
        video_url = None
        case_id = "DEMO-HNC-EVIDENCE"
    else:
        case_id, curated_cfg = _lookup_curated_case(video_path, original_filename)
        if curated_cfg and curated_cfg.get("use_precomputed_assets"):
            raw_items, fps = _sample_precomputed_demo_images(case_id, curated_cfg)
        elif curated_cfg and curated_cfg.get("selected_frames"):
            raw_items, fps = _sample_video_frames_by_indices(
                video_path,
                curated_cfg.get("selected_frames", []),
                use_yolo=True,
                curated_boxes=curated_cfg.get("selected_boxes_yolo"),
                source_frame_stride=int(curated_cfg.get("source_frame_stride", 1) or 1),
                source_frame_offset=int(curated_cfg.get("source_frame_offset", 0) or 0),
            )
        else:
            raw_items, fps = _sample_video_frames(video_path, max_frames=6)
        if not raw_items:
            return _build_demo_result(synthetic=True)

    selected = _selected_frame_payload(raw_items, fps)
    mean_glottis = float(np.mean([f["glottis_confidence"] for f in selected])) if selected else 0.0
    mean_quality = float(np.mean([f["quality_score"] for f in selected])) if selected else 0.0

    # Demo-mode triage score: deterministic and interpretable, not a clinical model.
    referral_score = 0.76 if synthetic else round(float(np.clip(0.55 + 0.22 * mean_glottis - 0.06 * (1 - mean_quality), 0.35, 0.88)), 2)
    threshold = 0.72
    if curated_cfg:
        referral_score = float(curated_cfg.get("referral_risk", referral_score))
        threshold = float(curated_cfg.get("threshold", threshold))
    decision = "Further Evaluation / Specialist Referral" if referral_score >= threshold else "Monitor / Discharge"
    if curated_cfg and curated_cfg.get("decision"):
        decision = str(curated_cfg["decision"])
    evidence_reliability, reliability_reason = _evidence_reliability(mean_glottis, mean_quality)
    if curated_cfg and curated_cfg.get("evidence_reliability"):
        evidence_reliability = str(curated_cfg["evidence_reliability"])
        reliability_reason = curated_cfg.get(
            "evidence_reliability_reason",
            reliability_reason,
        )
    review_priority, review_reason = _review_priority(referral_score, threshold, evidence_reliability)
    if curated_cfg and curated_cfg.get("review_priority"):
        review_priority = str(curated_cfg["review_priority"])
        review_reason = curated_cfg.get("review_priority_reason", review_reason)
    margin = round(abs(referral_score - threshold), 2)

    key_frames = selected[:3]
    frame_refs = [f"Frame {f['id']} at {f['timestamp']}s (glottis evidence {f['glottis_confidence']}, quality {f['quality_score']})" for f in key_frames]
    clearest = max(selected, key=lambda f: (f.get("glottis_confidence", 0), f.get("quality_score", 0))) if selected else None
    above_threshold = referral_score >= threshold
    if above_threshold:
        summary = "Referral risk is in the referral range for the demo operating point. Selected frames provide reviewable laryngeal/glottis-region evidence, and the case should be inspected for referral-oriented findings."
        verification_points = [
            "Check whether the highlighted ROI corresponds to the relevant glottic or supraglottic region in the full-frame context.",
            "Review selected frames for persistent mass-like appearance, mucosal irregularity, airway narrowing, secretion, edema, or asymmetry if visually present.",
            "Confirm whether the visible evidence supports specialist referral when combined with clinical context.",
        ]
        suggested = [
            "Compare the full-frame view and ROI crop for the clearest selected frames before accepting the referral suggestion.",
            "Use the source video preview to assess whether the suspicious appearance persists over time.",
            "Escalate to otolaryngology review if the abnormal appearance or poor visualization could affect triage.",
        ]
    else:
        summary = "Referral risk is below the referral range for the demo operating point. Selected frames show reviewable laryngeal/glottis-region evidence without a strong referral cue in this demo output."
        verification_points = [
            "Check whether selected frames show a clear laryngeal view without obvious mass-like abnormality.",
            "Verify that the ROI crop corresponds to the glottic/laryngeal region rather than scope edge, glare, or off-target tissue.",
            "Confirm that low-risk triage is consistent with the complete source video and clinical context.",
        ]
        suggested = [
            "Inspect the selected evidence frames and source video before accepting the low-risk suggestion.",
            "Review temporal motion if vocal-fold mobility or glottic closure is clinically relevant.",
            "Escalate if visualization is limited or if the clinician observes suspicious findings not captured in selected frames.",
        ]

    if curated_cfg:
        summary = str(curated_cfg.get("summary", summary))
        verification_points = curated_cfg.get("verification_points", verification_points)
        suggested = curated_cfg.get("suggested_actions", suggested)

    evidence_grounding = frame_refs or ["No selected evidence frames were available."]
    if clearest:
        evidence_grounding.append(f"Clearest evidence frame: Frame {clearest['id']} at {clearest['timestamp']}s; the orange box indicates the ROI used for the side-by-side crop.")
    evidence_grounding.append("The explanation should be read with the full-frame view, because the ROI crop may omit surrounding anatomical context.")

    why_output = [
        "Selected frames contain visible glottic/laryngeal evidence for clinician review.",
        "ROI crops localize the region used for evidence review while preserving full-frame context.",
        f"Review priority reflects the referral-risk margin ({margin}) and {evidence_reliability.lower()} evidence reliability.",
    ]
    if above_threshold:
        why_output[2] = f"Referral risk is above the demo operating threshold; review priority is {review_priority.lower()} with {evidence_reliability.lower()} evidence reliability."
    else:
        why_output[2] = f"Referral risk is below the demo operating threshold; review priority is {review_priority.lower()} with {evidence_reliability.lower()} evidence reliability."

    concise_limit = "Triage support only: source video, patient history, and clinician judgment remain required before any clinical action."
    if curated_cfg and curated_cfg.get("concise_limitations"):
        concise_limit = str(curated_cfg["concise_limitations"])

    return {
        "demo_mode": True,
        "case_id": case_id,
        "case_display_name": (curated_cfg or {}).get("display_name", case_id),
        "case_type": (curated_cfg or {}).get("case_type", "demo" if synthetic else "uploaded"),
        "video_url": video_url,
        "referral_score": referral_score,
        "threshold": threshold,
        "triage_decision": decision,
        "quality_method": "Image-quality cue combines sharpness, exposure, and contrast; it is used to rank evidence frames, not to estimate clinical confidence.",
        "triage_rationale": "AIHNC-Explorer links referral-risk output to selected visual evidence, ROI crops, review-priority cues, and clinician verification points. Final clinical action requires human review.",
        "review_priority": {
            "label": review_priority,
            "reason": review_reason,
            "decision_margin": margin,
        },
        "evidence_reliability": {
            "label": evidence_reliability,
            "reason": reliability_reason,
            "mean_glottis_evidence": round(mean_glottis, 2),
            "mean_image_quality": round(mean_quality, 2),
        },
        "review_note": {
            "needs_review": review_priority in ["Borderline", "Moderate", "High"],
            "reason": f"Review priority is {review_priority.lower()}. {review_reason} Evidence reliability is {evidence_reliability.lower()}. {reliability_reason}",
        },
        "selected_frames": selected,
        "explanation": {
            "overall_condition": summary,
            "glottis_status": reliability_reason,
            "symmetry": "Symmetry and vocal-fold motion require clinician verification across the source video; static selected frames can only provide partial evidence.",
            "tissue_state": "The interface highlights ROI crops for evidence review, but tissue appearance must be interpreted cautiously because lighting, secretions, and scope angle can alter visual appearance.",
            "evidence_grounding": evidence_grounding,
            "abnormalities": verification_points,
            "suggested_actions": suggested,
            "limitations": [
                "This public demo may use precomputed or detector-generated evidence frames; private clinical data and model weights are not released in the repository.",
                "Static selected frames cannot fully determine vocal-fold mobility, glottic closure, pathology confirmation, or patient-level clinical context.",
                "The system supports triage evidence review and is not intended for autonomous diagnosis.",
            ],
            "summary": summary,
        },
        "concise_explanation": {
            "case_summary": summary,
            "why_output": (curated_cfg or {}).get("why_output", why_output),
            "clinician_verification_points": list(verification_points)[:3],
            "limitations": concise_limit,
        },
        "detailed_grounding": {
            "frame_level": evidence_grounding,
            "suggested_actions": suggested,
            "safety_limits": [
                "This public demo uses precomputed or detector-generated evidence frames; private clinical data and model weights are not released.",
                "Static frames cannot fully determine vocal-fold mobility, glottic closure, pathology confirmation, or patient-level clinical context.",
                "AIHNC-Explorer supports triage evidence review and is not intended for autonomous diagnosis.",
            ],
        },
        "vqa": (curated_cfg or {}).get("vqa") or [
            {"question": "Is the glottis visible?", "answer": "The selected evidence frames show a visible central glottis-region candidate; please verify using the full-frame view.", "evidence_frame_ids": [f["id"] for f in selected[:5]]},
            {"question": "Is vocal cord movement normal?", "answer": "Cannot be determined from static frames alone; review the video sequence for motion.", "evidence_frame_ids": [f["id"] for f in selected[1:4]]},
            {"question": "Should this case be referred?", "answer": "The displayed triage output can support referral review, but final decision requires clinician judgment.", "evidence_frame_ids": [f["id"] for f in selected[1:4]]},
        ],
    }


@app.get("/")
async def root():
    return {"message": "AIHNC-Explorer Demo API", "status": "operational"}


@api_router.get("/demo_case")
async def demo_case(case_id: str = Query("0218", pattern="^(0218|0178)$")):
    result = _build_demo_result(curated_case_id=case_id)
    return JSONResponse(
        content={"success": True, "message": f"Loaded curated demo case {case_id}.", "content": {"analysis_result": result}},
        status_code=status.HTTP_200_OK,
    )


@api_router.post("/process_video/")
async def process_video_endpoint(file: UploadFile = File(...)):
    generated_uuid = uuid.uuid4()
    original_name = file.filename or "video.mp4"
    suffix = Path(original_name).suffix.lower() or ".mp4"
    safe_stem = _sanitize_upload_stem(original_name)
    input_filename = f"{safe_stem}_{generated_uuid}{suffix}"
    input_path = UPLOAD_DIR / input_filename

    with input_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        video_url = _browser_video_url(input_path, generated_uuid)
        result = _build_demo_result(str(input_path), video_url=video_url, original_filename=original_name)
        return JSONResponse(
            content={
                "success": True,
                "message": f"Video {file.filename} processed successfully in evidence-review demo mode.",
                "content": {"analysis_result": result, "output_video_url": video_url},
            },
            status_code=status.HTTP_200_OK,
        )
    except Exception as exc:
        return JSONResponse(
            content={"success": False, "message": f"Error processing video: {exc}", "content": None},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


app.include_router(api_router, prefix="/api")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
