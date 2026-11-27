import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO
from typing import BinaryIO, List, Union
from PIL import Image, ImageOps, ImageEnhance

# Ensure Hugging Face cache uses writable /tmp directory when running on AWS Lambda
if os.environ.get("AWS_LAMBDA_FUNCTION_NAME") and not os.environ.get("HF_HOME"):
    os.environ["HF_HOME"] = "/tmp/huggingface"

# Lazy-loaded globals to optimize memory & cold-start in local environments
_processor = None
_model = None

MODEL_NAME = "microsoft/trocr-small-handwritten"
HF_ROUTER_URL = f"https://router.huggingface.co/hf-inference/models/{MODEL_NAME}"
OCR_SPACE_URL = "https://api.ocr.space/parse/image"


def get_trocr_pipeline():
    """
    Load the TrOCR processor and model on-demand with caching (local mode).
    """
    global _processor, _model
    if _processor is None or _model is None:
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel

        _processor = TrOCRProcessor.from_pretrained(MODEL_NAME)
        _model = VisionEncoderDecoderModel.from_pretrained(MODEL_NAME)
        _model.eval()
        _model.to("cpu")

    return _processor, _model


def _is_dark_background(gray_image: Image.Image) -> bool:
    """Estimate median brightness using Pillow histogram (no numpy needed)."""
    hist = gray_image.histogram()
    total = sum(hist)
    acc = 0
    for val, count in enumerate(hist):
        acc += count
        if acc >= total / 2:
            return val < 110
    return False


def preprocess_image(image: Image.Image) -> Image.Image:
    """
    Standardize the handwritten note image for OCR using pure Pillow:
    - Apply EXIF orientation so phone photos are upright
    - Resize while maintaining aspect ratio if exceedingly large
    - Normalize to high-contrast grayscale (auto-inverting dark backgrounds)
      then convert to RGB to match TrOCR's IAM training distribution
    """
    image = ImageOps.exif_transpose(image)

    max_dimension = 1600
    if max(image.size) > max_dimension:
        image.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

    gray = image.convert("L")
    if _is_dark_background(gray):
        gray = ImageOps.invert(gray)

    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(1.15)
    return gray.convert("RGB")


def segment_text_lines(image: Image.Image) -> List[Image.Image]:
    """
    Segment a multi-line handwritten image into horizontal line crops using
    ink-density projection. Falls back to returning the full image if numpy
    is unavailable or only one line is detected.
    """
    try:
        import numpy as np
    except ImportError:
        return [image]

    gray = np.asarray(image.convert("L"), dtype=np.float32)
    height, width = gray.shape

    paper_bg = float(np.percentile(gray, 85))
    dark_ink = float(np.percentile(gray, 2))
    contrast_span = paper_bg - dark_ink

    if contrast_span < 18.0:
        return [image]

    ink_threshold = paper_bg - max(30.0, contrast_span * 0.42)
    ink_mask = gray < ink_threshold

    row_ink_counts = ink_mask.sum(axis=1)
    min_row_pixels = max(3, int(width * 0.003))
    active_rows = row_ink_counts >= min_row_pixels

    max_gap = max(3, int(height * 0.008))
    min_line_height = max(10, int(height * 0.015))

    bands = []
    in_band = False
    start_y = 0
    gap_count = 0

    for y, is_active in enumerate(active_rows):
        if is_active:
            if not in_band:
                in_band = True
                start_y = y
            gap_count = 0
        elif in_band:
            gap_count += 1
            if gap_count > max_gap:
                end_y = y - gap_count
                if (end_y - start_y + 1) >= min_line_height:
                    bands.append((start_y, end_y))
                in_band = False
                gap_count = 0

    if in_band:
        end_y = height - 1 - gap_count
        if (end_y - start_y + 1) >= min_line_height:
            bands.append((start_y, end_y))

    if len(bands) <= 1:
        return [image]

    crops: List[Image.Image] = []
    for y1, y2 in bands:
        band_height = y2 - y1 + 1
        pad_y = max(6, int(band_height * 0.25))
        top = max(0, y1 - pad_y)
        bottom = min(height, y2 + 1 + pad_y)

        col_ink = ink_mask[y1 : y2 + 1, :].any(axis=0)
        xs = np.where(col_ink)[0]
        if len(xs) > 0:
            pad_x = max(12, int(band_height * 0.4))
            left = max(0, int(xs[0]) - pad_x)
            right = min(width, int(xs[-1]) + 1 + pad_x)
        else:
            left, right = 0, width

        crops.append(image.crop((left, top, right, bottom)))

    return crops if crops else [image]


def _encode_image_under_limit(image: Image.Image, max_bytes: int = 950_000) -> tuple[bytes, str]:
    """Encode image as PNG or compressed JPEG under OCR API size limit."""
    buf = BytesIO()
    image.save(buf, format="PNG")
    if buf.tell() <= max_bytes:
        return buf.getvalue(), "image/png"

    work = image.copy()
    for quality in (88, 75, 60):
        buf = BytesIO()
        work.save(buf, format="JPEG", quality=quality, optimize=True)
        if buf.tell() <= max_bytes:
            return buf.getvalue(), "image/jpeg"

    work.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    buf = BytesIO()
    work.save(buf, format="JPEG", quality=70, optimize=True)
    return buf.getvalue(), "image/jpeg"


def _call_hf_inference_api(image: Image.Image, hf_token: str) -> str:
    """Call Hugging Face serverless Inference Router for TrOCR."""
    img_bytes, mime_type = _encode_image_under_limit(image, max_bytes=2_000_000)
    req = urllib.request.Request(
        HF_ROUTER_URL,
        data=img_bytes,
        headers={
            "Authorization": f"Bearer {hf_token}",
            "Content-Type": mime_type,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    if isinstance(result, list) and result and "generated_text" in result[0]:
        return result[0]["generated_text"].strip()
    if isinstance(result, dict) and "generated_text" in result:
        return result["generated_text"].strip()
    raise RuntimeError(f"Unexpected Hugging Face response: {result}")


def _call_ocr_space_api(image: Image.Image) -> str:
    """
    Call OCR.space free REST API using pure stdlib urllib (zero extra Lambda packages).
    Uses OCR_SPACE_API_KEY env var or falls back to the public 'helloworld' demo key.
    """
    api_key = os.getenv("OCR_SPACE_API_KEY", "").strip() or "helloworld"
    preferred_engine = os.getenv("OCR_SPACE_ENGINE", "").strip()

    if preferred_engine:
        engines = [preferred_engine]
    elif api_key == "helloworld":
        # Shared demo key handles Engine 2 reliably; Engine 3 is stricter on demo quota
        engines = ["2", "3"]
    else:
        # Personal free key (25k/mo) supports Engine 3 (handwriting) with Engine 2 fallback
        engines = ["3", "2"]

    img_bytes, mime_type = _encode_image_under_limit(image, max_bytes=950_000)
    b64_payload = f"data:{mime_type};base64,{base64.b64encode(img_bytes).decode('ascii')}"

    last_error = None
    for engine in engines:
        form_data = urllib.parse.urlencode({
            "apikey": api_key,
            "base64Image": b64_payload,
            "OCREngine": engine,
            "scale": "true",
            "detectOrientation": "true",
        }).encode("utf-8")

        req = urllib.request.Request(
            OCR_SPACE_URL,
            data=form_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last_error = f"OCR.space HTTP {e.code} (Engine {engine}): {e.reason}"
            continue
        except Exception as e:
            last_error = f"OCR.space request failed (Engine {engine}): {e}"
            continue

        if data.get("IsErroredOnProcessing"):
            err_msg = data.get("ErrorMessage") or data.get("ErrorDetails") or "Unknown OCR error"
            if isinstance(err_msg, list):
                err_msg = "; ".join(str(m) for m in err_msg)
            last_error = f"OCR.space Engine {engine}: {err_msg}"
            continue

        parsed_results = data.get("ParsedResults") or []
        texts = [
            item.get("ParsedText", "").strip()
            for item in parsed_results
            if item.get("ParsedText", "").strip()
        ]
        if texts:
            return "\n".join(texts).replace("\r\n", "\n").strip()

        last_error = f"OCR.space Engine {engine} returned no text"

    raise RuntimeError(
        f"Cloud OCR failed ({last_error}). "
        "Tip: Set a free OCR_SPACE_API_KEY or HF_TOKEN environment variable on Lambda to avoid shared demo limits."
    )


def _recognize_cloud_ocr(processed_img: Image.Image) -> str:
    """Run OCR via free external API (Hugging Face Router if HF_TOKEN set, else OCR.space)."""
    hf_token = os.getenv("HF_TOKEN", "").strip()
    provider = os.getenv("OCR_PROVIDER", "").strip().lower()

    if hf_token and provider != "ocrspace":
        try:
            text = _call_hf_inference_api(processed_img, hf_token)
            if text:
                return text
        except Exception:
            # Fall back to OCR.space if HF serverless provider is cold/unavailable
            pass

    return _call_ocr_space_api(processed_img)


def _recognize_local_trocr(processed_img: Image.Image) -> str:
    """Run local offline TrOCR inference with multi-line segmentation."""
    import torch

    line_images = segment_text_lines(processed_img)
    processor, model = get_trocr_pipeline()

    recognized_lines: List[str] = []
    batch_size = 8
    for i in range(0, len(line_images), batch_size):
        batch = line_images[i : i + batch_size]
        pixel_values = processor(images=batch, return_tensors="pt").pixel_values

        with torch.no_grad():
            generated_ids = model.generate(pixel_values, max_new_tokens=128)

        decoded = processor.batch_decode(generated_ids, skip_special_tokens=True)
        for line_text in decoded:
            cleaned = line_text.strip()
            if cleaned:
                recognized_lines.append(cleaned)

    return "\n".join(recognized_lines)


def _local_trocr_available() -> bool:
    """Check if local torch + transformers dependencies are installed."""
    try:
        import torch  # noqa: F401
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


def recognize_handwriting(image_input: Union[BinaryIO, bytes, str, Image.Image]) -> str:
    """
    Perform handwriting recognition on an uploaded image.
    - Locally (with torch + transformers installed): runs offline TrOCR pipeline.
    - On slim AWS Lambda (or OCR_MODE=cloud): calls free external OCR API.
    """
    if isinstance(image_input, Image.Image):
        image = image_input
    elif isinstance(image_input, bytes):
        image = Image.open(BytesIO(image_input))
    elif isinstance(image_input, str):
        image = Image.open(image_input)
    else:
        image = Image.open(image_input)

    processed_img = preprocess_image(image)

    ocr_mode = os.getenv("OCR_MODE", "").strip().lower()
    is_lambda = bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME"))

    if ocr_mode == "cloud" or is_lambda or not _local_trocr_available():
        return _recognize_cloud_ocr(processed_img)

    return _recognize_local_trocr(processed_img)
