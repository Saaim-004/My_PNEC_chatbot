"""Local form OCR. Images and text never go to a chat model or a disk cache."""

import warnings
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .fields import Field, explain_lines

MAX_BYTES = 10 * 1024**2
MAX_PIXELS = 24_000_000
FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
OCR_LOCK = Lock()


@dataclass(frozen=True)
class Analysis:
    fields: tuple[Field, ...]
    lines: tuple[tuple[str, float], ...]
    angle: float
    rotation: int
    notes: tuple[str, ...]

    def summary(self):
        names = [
            f"{i}. {f.label}{' (check label)' if f.uncertain else ''} — {f.explanation}"
            for i, f in enumerate(self.fields, 1)
        ]
        if not names:
            names = [
                "No familiar printed fields were clear. Review the text or try a closer, evenly lit image."
            ]
        return "\n\n".join(
            [*names, *self.notes, "Check unclear fields and requirements with the relevant office."]
        )


def decode(data, mime=None):
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Choose a non-empty JPEG, PNG or WebP image up to 10 MB.")
    if mime and mime not in FORMATS.values():
        raise ValueError("Only JPEG, PNG and WebP are supported.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=list(FORMATS)) as probe:
                if mime and FORMATS.get(probe.format) != mime:
                    raise ValueError("The file contents and image type do not match.")
                w, h = probe.size
                if (
                    w * h > MAX_PIXELS
                    or max(w, h) > 10000
                    or min(w, h) < 60
                    or max(w, h) > 8 * min(w, h)
                ):
                    raise ValueError(
                        "Use a page photo of 24 megapixels or less, at least 60 pixels per side and no longer than 10,000 pixels."
                    )
                if getattr(probe, "is_animated", False):
                    raise ValueError("Please use a single still image.")
                probe.verify()
            with Image.open(BytesIO(data), formats=list(FORMATS)) as image:
                image = ImageOps.exif_transpose(image)
                image.thumbnail((2000, 2000))
                if "A" in image.getbands() or "transparency" in image.info:
                    rgba = image.convert("RGBA")
                    white = Image.new("RGB", image.size, "white")
                    white.paste(rgba, mask=rgba.getchannel("A"))
                    image = white
                return np.asarray(image.convert("L")).copy()
    except (
        Image.DecompressionBombWarning,
        Image.DecompressionBombError,
        UnidentifiedImageError,
        OSError,
        SyntaxError,
    ) as exc:
        raise ValueError(
            "This image is damaged, oversized or unreadable. Please export a new image."
        ) from exc


def deskew(gray):
    """Median near-horizontal baseline angle from a probabilistic Hough transform."""
    edges = cv2.Canny(gray, 50, 160)
    lines = cv2.HoughLinesP(
        edges,
        1,
        np.pi / 720,
        threshold=40,
        minLineLength=max(30, gray.shape[1] // 14),
        maxLineGap=12,
    )
    if lines is None:
        return gray, 0.0
    angles = [np.degrees(np.arctan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in lines.reshape(-1, 4)]
    group = [angle for angle in angles if abs(angle) <= 13]
    skew = float(np.median(group)) if len(group) >= 3 else 0.0
    if abs(skew) < 0.45:
        return gray, 0.0
    h, w = gray.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), skew, 1)
    c, s = abs(m[0, 0]), abs(m[0, 1])
    nw, nh = int(c * w + s * h), int(s * w + c * h)
    m[:, 2] += [(nw - w) / 2, (nh - h) / 2]
    return cv2.warpAffine(gray, m, (nw, nh), flags=cv2.INTER_CUBIC, borderValue=255), round(skew, 1)


@lru_cache(maxsize=1)
def engine():
    import onnxruntime as ort

    ort.disable_telemetry_events()
    import rapidocr
    from rapidocr import RapidOCR

    root = Path(rapidocr.__file__).parent / "models"
    files = {
        "Det": "PP-OCRv6_det_small.onnx",
        "Rec": "PP-OCRv6_rec_small.onnx",
        "Cls": "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
    }
    if not all((root / v).is_file() for v in files.values()):
        raise RuntimeError(
            "Missing OCR weights. Reinstall the rapidocr version in requirements.txt."
        )
    params = {f"{k}.model_path": str(root / v) for k, v in files.items()}
    params.update(
        {
            "Global.log_level": "error",
            "Global.text_score": 0.4,
            "Det.limit_type": "max",
            "Det.limit_side_len": 1600,
            "Det.max_candidates": 400,
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        }
    )
    return RapidOCR(params=params)


def recognize(gray):
    with OCR_LOCK:
        result = engine()(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
    if not result.txts:
        return ()
    # RapidOCR orders boxes by printed rows, then from left to right.
    return tuple(
        (str(txt).strip(), float(score))
        for txt, score in zip(result.txts, result.scores)
        if txt.strip()
    )


def analyze_document(data, mime=None, rotation=0):
    if rotation not in (0, 90, 180, 270):
        raise ValueError("Rotation must be a multiple of 90 degrees.")
    gray = decode(data, mime)
    if rotation:
        gray = np.ascontiguousarray(np.rot90(gray, -rotation // 90))
    notes = []
    if np.ptp(gray) < 12:
        return Analysis(
            (), (), 0.0, rotation, ("Almost no contrast. Retake the page in even light.",)
        )
    if np.median(gray) < 96:
        gray = 255 - gray
    if max(gray.shape) < 1100:
        factor = min(2.0, 1100 / max(gray.shape))
        gray = cv2.resize(gray, None, fx=factor, fy=factor, interpolation=cv2.INTER_CUBIC)
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 28:
        notes.append("The image may be blurry. Check small labels carefully.")
    gray, angle = deskew(gray)
    enhanced = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    lines = recognize(enhanced)
    fields = explain_lines(lines)
    # A second, high-contrast pass only for weak scans.
    if not fields or np.mean([s for _, s in lines]) < 0.78:
        threshold = cv2.adaptiveThreshold(
            cv2.GaussianBlur(gray, (3, 3), 0),
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            41,
            12,
        )
        extra = recognize(threshold)
        extra_fields = explain_lines(extra)
        if (len(extra_fields), sum(s for _, s in extra)) > (len(fields), sum(s for _, s in lines)):
            lines, fields = extra, extra_fields
    if any(s < 0.8 for _, s in lines):
        notes.append("Some text is uncertain. Compare the flagged lines with your image.")
    return Analysis(fields, lines, angle, rotation, tuple(notes))
