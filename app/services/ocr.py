import io
import statistics
from PIL import Image, ImageOps

_engine = None

def _get_engine():
    global _engine
    if _engine is None:
        try:
            from rapidocr import RapidOCR
            _engine = RapidOCR()
        except Exception as exc:
            raise RuntimeError(f"OCR motoru başlatılamadı: {exc}") from exc
    return _engine

def preprocess(image_bytes, max_side=2000):
    image = Image.open(io.BytesIO(image_bytes))
    image = ImageOps.exif_transpose(image).convert("RGB")
    longest = max(image.size)
    target_longest = max(longest, 1600)
    if longest > max_side:
        ratio = max_side / longest
        image = image.resize((int(image.width * ratio), int(image.height * ratio)), Image.Resampling.LANCZOS)
    elif target_longest != longest:
        ratio = target_longest / longest
        image = image.resize((int(image.width * ratio), int(image.height * ratio)), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    image.save(output, format="JPEG")
    return output.getvalue()

def extract_lines(image_bytes):
    engine = _get_engine()
    processed = preprocess(image_bytes)
    image = Image.open(io.BytesIO(processed)).convert("RGB")
    width, height = image.size
    panel_left, panel_top = int(width * 0.32), int(height * 0.18)
    panel = image.crop((panel_left, panel_top, width, int(height * 0.82)))
    panel = panel.resize((panel.width * 2, panel.height * 2), Image.Resampling.LANCZOS)
    panel_output = io.BytesIO()
    panel.save(panel_output, format="JPEG")
    outputs = [(engine(processed), 0, 0, 1), (engine(panel_output.getvalue()), panel_left, panel_top, 2)]
    lines = []
    for output, offset_x, offset_y, scale in outputs:
        current_boxes = getattr(output, "boxes", None)
        current_txts = getattr(output, "txts", None)
        current_scores = getattr(output, "scores", None)
        if current_boxes is None or current_txts is None:
            continue
        for index, (box, text) in enumerate(zip(current_boxes, current_txts)):
            normalized_box = [
                [float(point[0]) / scale + offset_x, float(point[1]) / scale + offset_y]
                for point in box
            ]
            score = current_scores[index] if current_scores is not None and index < len(current_scores) else 0.0
            try:
                score = float(score)
            except (TypeError, ValueError):
                score = 0.0
            lines.append({"text": str(text), "score": score, "box": normalized_box})
    return lines

def group_rows(lines):
    if not lines:
        return []
    annotated = []
    for line in lines:
        box = line["box"]
        ys = [point[1] for point in box]
        xs = [point[0] for point in box]
        annotated.append((sum(ys) / 4, sum(xs) / 4, max(ys) - min(ys), line))
    typical_height = statistics.median(item[2] for item in annotated)
    max_height = typical_height * 2.5
    annotated = [item for item in annotated if item[2] <= max_height]
    tolerance = typical_height * 0.5
    groups = []
    for center_y, center_x, _, line in sorted(annotated, key=lambda x: x[0]):
        group = next(
            (g for g in groups if abs(statistics.median(g["centers"]) - center_y) <= tolerance),
            None,
        )
        if group is None:
            group = {"centers": [], "items": []}
            groups.append(group)
        group["centers"].append(center_y)
        if not any(
            item["text"] == line["text"] and abs(item["x"] - center_x) <= 20
            for item in group["items"]
        ):
            group["items"].append({"x": center_x, "text": line["text"]})
    return [
        " ".join(item["text"] for item in sorted(group["items"], key=lambda item: item["x"]))
        for group in groups
    ]
