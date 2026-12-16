import datetime
import re
from flask import Blueprint, current_app, request, jsonify
from app.db import get_db
from app.services.parser import parse_label
from app.services.nutrition import scale, ri_percent, traffic_light, consistency_warnings
from app.services import ocr as ocr_service

bp = Blueprint("api", __name__)

NUTRIENT_FIELDS = ("energy_kcal","energy_kj","fat_g","saturated_fat_g","carbohydrate_g","sugars_g","fiber_g","protein_g","salt_g","portion_g")

def error(message, code=400):
    return jsonify(error=message), code

def utc_now():
    return datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z"

def row_to_dict(row):
    return dict(row) if row else None

@bp.route("/health")
def health():
    return jsonify(status="ok")

@bp.route("/api/ocr", methods=["POST"])
def ocr_endpoint():
    upload = request.files.get("image")
    if not upload:
        return error("Dosya bulunamadı.", 400)
    filename = upload.filename.lower()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    allowed = current_app.config["APP_CONFIG"]["upload"]["allowed"]
    if ext not in allowed:
        return error("Dosya türü geçersiz.", 400)
    data = upload.read()
    max_bytes = current_app.config["APP_CONFIG"]["upload"]["max_mb"] * 1024 * 1024
    if len(data) > max_bytes:
        return error("Dosya boyutu 8 MB sınırını aşıyor.", 400)
    try:
        lines = ocr_service.extract_lines(data)
    except RuntimeError as exc:
        return error(str(exc), 422)
    if not lines:
        return error("Etiket okunamadı, daha net bir fotoğraf deneyin veya değerleri elle girin.", 422)
    rows = ocr_service.group_rows(lines)
    parsed = parse_label(rows)
    values = parsed["values"]
    warnings = consistency_warnings(values, current_app.config["APP_CONFIG"]["energy_tolerance_percent"]) + parsed["warnings"]
    missing = [k for k in ("energy_kcal","fat_g","carbohydrate_g","protein_g") if k not in values]
    threshold = current_app.config["APP_CONFIG"]["ocr"]["min_score"]
    low_confidence = [field for field, score in parsed["found_scores"].items() if score < threshold]
    return jsonify(values=values, missing=missing, low_confidence=low_confidence, recognized_text=parsed["recognized_text"], warnings=warnings, raw_text="\n".join(rows))

def validate_product(data, require_name=True):
    if require_name and (not data.get("name") or not 1 <= len(str(data["name"])) <= 120):
        return "Ürün adı 1–120 karakter olmalıdır."
    if data.get("source") not in (None, "ocr", "elle"):
        return "Kaynak değeri geçersiz."
    for field in ("energy_kcal","fat_g","carbohydrate_g","protein_g"):
        if field not in data or data[field] is None:
            return "Zorunlu besin değeri eksik."
    for field in NUTRIENT_FIELDS:
        value = data.get(field)
        if value is not None:
            try:
                value = float(value)
            except (TypeError, ValueError):
                return "Besin değerleri sayısal olmalıdır."
            if value < 0:
                return "Besin değeri negatif olamaz."
            if field != "energy_kcal" and field != "energy_kj" and field != "portion_g" and value > 100:
                return "100 g başına besin değeri 100 g sınırını aşamaz."
    if float(data["energy_kcal"]) > 900:
        return "Enerji değeri 900 kcal sınırını aşamaz."
    return None

@bp.route("/api/products", methods=["GET","POST"])
def products():
    db = get_db()
    if request.method == "GET":
        rows = db.execute("SELECT * FROM products ORDER BY name").fetchall()
        return jsonify([row_to_dict(row) for row in rows])
    data = request.get_json(silent=True) or {}
    validation_error = validate_product(data)
    if validation_error:
        return error(validation_error)
    now = utc_now()
    columns = ["name","brand","energy_kcal","energy_kj","fat_g","saturated_fat_g","carbohydrate_g","sugars_g","fiber_g","protein_g","salt_g","portion_g","ocr_raw_text","ocr_min_score","source","created_at","updated_at"]
    values = [data.get("name"), data.get("brand"), data.get("energy_kcal"), data.get("energy_kj"), data.get("fat_g"), data.get("saturated_fat_g"), data.get("carbohydrate_g"), data.get("sugars_g"), data.get("fiber_g"), data.get("protein_g"), data.get("salt_g"), data.get("portion_g"), data.get("ocr_raw_text"), data.get("ocr_min_score"), data.get("source","elle"), now, now]
    placeholders = ",".join("?" for _ in columns)
    cursor = db.execute(f"INSERT INTO products ({','.join(columns)}) VALUES ({placeholders})", values)
    db.commit()
    row = db.execute("SELECT * FROM products WHERE id=?", (cursor.lastrowid,))
    return jsonify(row_to_dict(row.fetchone())), 201

@bp.route("/api/products/<int:product_id>", methods=["GET","PUT","DELETE"])
def product(product_id):
    db = get_db()
    row = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not row:
        return error("Ürün bulunamadı.", 404)
    if request.method == "GET":
        return jsonify(row_to_dict(row))
    if request.method == "DELETE":
        db.execute("DELETE FROM products WHERE id=?", (product_id,))
        db.commit()
        return "", 204
    data = request.get_json(silent=True) or {}
    validation_error = validate_product(data)
    if validation_error:
        return error(validation_error)
    columns = ["name","brand","energy_kcal","energy_kj","fat_g","saturated_fat_g","carbohydrate_g","sugars_g","fiber_g","protein_g","salt_g","portion_g","ocr_raw_text","ocr_min_score","source","updated_at"]
    values = [data.get("name"), data.get("brand"), data.get("energy_kcal"), data.get("energy_kj"), data.get("fat_g"), data.get("saturated_fat_g"), data.get("carbohydrate_g"), data.get("sugars_g"), data.get("fiber_g"), data.get("protein_g"), data.get("salt_g"), data.get("portion_g"), data.get("ocr_raw_text"), data.get("ocr_min_score"), data.get("source","elle"), utc_now()]
    db.execute(f"UPDATE products SET {','.join(c+'=?' for c in columns)} WHERE id=?", values + [product_id])
    db.commit()
    return jsonify(row_to_dict(db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()))

@bp.route("/api/products/<int:product_id>/calc")
def calculate(product_id):
    db = get_db()
    row = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not row:
        return error("Ürün bulunamadı.", 404)
    try:
        amount = float(request.args.get("amount_g",""))
    except (TypeError, ValueError):
        return error("Miktar geçerli olmalıdır.")
    if amount <= 0 or amount > 5000:
        return error("Miktar 0 ile 5000 g arasında olmalıdır.")
    values = {k: row[k] for k in NUTRIENT_FIELDS if row[k] is not None}
    config = current_app.config["APP_CONFIG"]
    scaled = scale(values, amount)
    return jsonify(values=scaled, ri=ri_percent(scaled, config["ri"]), traffic_light=traffic_light(values, config["traffic"]))

@bp.route("/api/consumption", methods=["GET","POST"])
def consumption():
    db = get_db()
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        try:
            product_id = int(data["product_id"])
            amount = float(data["amount_g"])
        except (KeyError, TypeError, ValueError):
            return error("Ürün ve miktar zorunludur.")
        consumed_on = data.get("consumed_on")
        if amount <= 0 or amount > 5000:
            return error("Miktar 0 ile 5000 g arasında olmalıdır.")
        if not re.match(r"\d{4}-\d{2}-\d{2}$", consumed_on or ""):
            return error("Geçersiz tarih.")
        try:
            datetime.date.fromisoformat(consumed_on)
        except ValueError:
            return error("Geçersiz tarih.")
        if not db.execute("SELECT id FROM products WHERE id=?", (product_id,)).fetchone():
            return error("Ürün bulunamadı.", 404)
        cursor = db.execute("INSERT INTO consumption (product_id,amount_g,consumed_on,created_at) VALUES (?,?,?,?)", (product_id,amount,consumed_on,utc_now()))
        db.commit()
        return jsonify(row_to_dict(db.execute("SELECT * FROM consumption WHERE id=?", (cursor.lastrowid,)).fetchone())), 201
    date = request.args.get("date") or datetime.date.today().isoformat()
    if not re.match(r"\d{4}-\d{2}-\d{2}$", date):
        return error("Geçersiz tarih.")
    rows = db.execute("SELECT c.*, p.name, p.brand FROM consumption c JOIN products p ON p.id=c.product_id WHERE c.consumed_on=? ORDER BY c.id", (date,)).fetchall()
    records = [row_to_dict(row) for row in rows]
    totals = {}
    for record in records:
        product = db.execute("SELECT * FROM products WHERE id=?", (record["product_id"],)).fetchone()
        scaled = scale({k: product[k] for k in NUTRIENT_FIELDS if product[k] is not None}, record["amount_g"])
        for k, v in scaled.items():
            totals[k] = round(totals.get(k, 0) + v, 1)
    ri = ri_percent(totals, current_app.config["APP_CONFIG"]["ri"])
    return jsonify(records=records, totals=totals, ri=ri)

@bp.route("/api/consumption/<int:consumption_id>", methods=["DELETE"])
def delete_consumption(consumption_id):
    db = get_db()
    row = db.execute("SELECT id FROM consumption WHERE id=?", (consumption_id,)).fetchone()
    if not row:
        return error("Tüketim kaydı bulunamadı.", 404)
    db.execute("DELETE FROM consumption WHERE id=?", (consumption_id,))
    db.commit()
    return "", 204
