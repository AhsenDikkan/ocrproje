import re

TURKISH = str.maketrans({"ş": "s", "ğ": "g", "ı": "i", "İ": "i", "ö": "o", "ü": "u", "ç": "c"})

def normalize(text):
    return text.lower().translate(TURKISH)

def _number(text):
    match = re.search(r"<\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)", text)
    if not match:
        return None
    raw = match.group(1) or match.group(2)
    return float(raw.replace(",", "."))

def _nutrient_number(text, field):
    number = _number(text)
    if number is None:
        return None
    if field in ("fat_g", "saturated_fat_g", "carbohydrate_g", "sugars_g", "fiber_g", "protein_g", "salt_g") and number > 100:
        return None
    return number

def _numbers(text):
    return [float(item.replace(",", ".")) for item in re.findall(r"\d+(?:[.,]\d+)?", text)]

def _table_first_number(text, field):
    numbers = _numbers(text)
    if not numbers:
        return None
    number = numbers[0]
    if field in ("fat_g", "saturated_fat_g", "carbohydrate_g", "sugars_g", "fiber_g", "protein_g", "salt_g") and number > 100:
        return None
    return number

def parse_label(rows):
    values = {}
    found_scores = {}
    recognized_text = {}
    portion_g = None
    portion_text = None
    warnings = []
    kj = None
    kcal = None
    energy_text = None
    sodium = None
    sodium_text = None

    for row in rows:
        text = normalize(str(row))
        if "net:" in text or "net " in text:
            continue

        header = re.search(r"(?:porsiyon|portion)\s*[:\-]?\s*(\d+(?:[.,]\d+)?)\s*g", text)
        if header:
            portion_g = float(header.group(1).replace(",", "."))
            portion_text = str(row)

        if "doymus" in text or "saturates" in text:
            number = _table_first_number(text, "saturated_fat_g")
            if number is not None:
                values["saturated_fat_g"] = number
                found_scores["saturated_fat_g"] = 1.0
                recognized_text["saturated_fat_g"] = str(row)
            continue
        if "yag" in text or "fat" in text:
            number = _table_first_number(text, "fat_g")
            if number is not None:
                values["fat_g"] = number
                found_scores["fat_g"] = 1.0
                recognized_text["fat_g"] = str(row)
            continue
        if "seker" in text or "sugars" in text:
            number = _nutrient_number(text, "sugars_g")
            if number is not None:
                values["sugars_g"] = number
                found_scores["sugars_g"] = 1.0
                recognized_text["sugars_g"] = str(row)
            continue
        if "karbonhidrat" in text or "carbohydrate" in text:
            number = _nutrient_number(text, "carbohydrate_g")
            if number is not None:
                values["carbohydrate_g"] = number
                found_scores["carbohydrate_g"] = 1.0
                recognized_text["carbohydrate_g"] = str(row)
            continue
        if "lif" in text or "fiber" in text or "fibre" in text:
            number = _nutrient_number(text, "fiber_g")
            if number is not None:
                values["fiber_g"] = number
                found_scores["fiber_g"] = 1.0
                recognized_text["fiber_g"] = str(row)
            continue
        if "protein" in text:
            number = _nutrient_number(text, "protein_g")
            if number is not None:
                values["protein_g"] = number
                found_scores["protein_g"] = 1.0
                recognized_text["protein_g"] = str(row)
            continue
        if "tuz" in text or "salt" in text:
            if "net" in text:
                continue
            number = _nutrient_number(text, "salt_g")
            if number is not None:
                values["salt_g"] = number
                found_scores["salt_g"] = 1.0
                recognized_text["salt_g"] = str(row)
            if "<" in text:
                warnings.append("OCR satırında '<' işareti görüldü; değer minimum olarak alındı.")
            continue
        if "sodyum" in text:
            number = _number(text)
            if number is not None:
                sodium = number
                sodium_text = str(row)
            continue
        if "enerji" in text or "energy" in text:
            kj_match = re.search(r"(\d+(?:[.,]\d+)?)\s*kj", text)
            kcal_match = re.search(r"(\d+(?:[.,]\d+)?)\s*kcal", text)
            if kj_match:
                kj = float(kj_match.group(1).replace(",", "."))
                energy_text = str(row)
            if kcal_match:
                kcal = float(kcal_match.group(1).replace(",", "."))
                energy_text = str(row)
            if kj_match is None and kcal_match is None:
                numbers = _numbers(text)
                if numbers:
                    kcal = numbers[0] if numbers[0] <= 900 else None
                    if kcal is not None:
                        energy_text = str(row)
        if "<" in text:
            warnings.append("OCR satırında '<' işareti görüldü; değer minimum olarak alındı.")

    if kcal is not None:
        values["energy_kcal"] = kcal
        found_scores["energy_kcal"] = 1.0
        recognized_text["energy_kcal"] = energy_text
    elif kj is not None:
        values["energy_kcal"] = round(kj / 4.184, 1)
        found_scores["energy_kcal"] = 1.0
        recognized_text["energy_kcal"] = energy_text
    if kj is not None:
        values["energy_kj"] = kj
        found_scores["energy_kj"] = 1.0
        recognized_text["energy_kj"] = energy_text
    if sodium is not None and "salt_g" not in values:
        values["salt_g"] = round(sodium * 2.5, 1)
        found_scores["salt_g"] = 1.0
        recognized_text["salt_g"] = sodium_text
    if portion_g is not None:
        recognized_text["portion_g"] = portion_text

    return {"values": values, "portion_g": portion_g, "found_scores": found_scores, "recognized_text": recognized_text, "warnings": list(dict.fromkeys(warnings))}
