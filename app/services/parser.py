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

def _number_tokens(text, start=0):
    tokens = []
    for match in re.finditer(r"\d+(?:[.,]\d+)?", text[start:]):
        end = start + match.end()
        if re.match(r"\s*g\b", text[end:]):
            continue
        tokens.append(float(match.group().replace(",", ".")))
    return tokens

def _column_value(text, pattern, column_index=0):
    marker = re.search(
        r"(?:per\s*100\s*g|100\s*g(?:\s*(?:icin|for))?)\D{0,24}(\d+(?:[.,]\d+)?)",
        text,
    )
    if marker:
        return float(marker.group(1).replace(",", "."))
    label = re.search(pattern, text)
    if not label:
        return None
    numbers = _number_tokens(text, label.end())
    if len(numbers) <= column_index:
        return None
    return numbers[column_index]

def _energy_value(text, column_index=0):
    explicit = re.findall(r"(\d+(?:[.,]\d+)?)\s*kcal\b", text)
    if explicit:
        return float(explicit[min(column_index, len(explicit) - 1)].replace(",", "."))
    return _column_value(text, r"(?:enerji|energy)", column_index)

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
    per_100g_column = 0

    for row in rows:
        text = normalize(str(row))
        if "net:" in text or "net " in text:
            continue

        if ("porsiyon" in text or "portion" in text) and re.search(r"100\s*g", text):
            per_100g_column = 1
        header = re.search(r"(?:porsiyon|portion)[^0-9]{0,20}(\d+(?:[.,]\d+)?)\s*g", text)
        if header:
            portion_g = float(header.group(1).replace(",", "."))
            portion_text = str(row)

        if "doymus" in text or "saturates" in text:
            number = _column_value(text, r"(?:doymus|saturates)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["saturated_fat_g"] = number
                found_scores["saturated_fat_g"] = 1.0
                recognized_text["saturated_fat_g"] = str(row)
            continue
        if "yag" in text or "fat" in text:
            number = _column_value(text, r"(?:yag|fat)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["fat_g"] = number
                found_scores["fat_g"] = 1.0
                recognized_text["fat_g"] = str(row)
            continue
        if "seker" in text or "sugars" in text:
            number = _column_value(text, r"(?:seker|sugars)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["sugars_g"] = number
                found_scores["sugars_g"] = 1.0
                recognized_text["sugars_g"] = str(row)
            continue
        if "karbonhidrat" in text or "carbohydrate" in text:
            number = _column_value(text, r"(?:karbonhidrat|carbohydrate)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["carbohydrate_g"] = number
                found_scores["carbohydrate_g"] = 1.0
                recognized_text["carbohydrate_g"] = str(row)
            continue
        if "lif" in text or "fiber" in text or "fibre" in text:
            number = _column_value(text, r"(?:lif|fiber|fibre)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["fiber_g"] = number
                found_scores["fiber_g"] = 1.0
                recognized_text["fiber_g"] = str(row)
            continue
        if "protein" in text:
            number = _column_value(text, r"protein", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["protein_g"] = number
                found_scores["protein_g"] = 1.0
                recognized_text["protein_g"] = str(row)
            continue
        if "tuz" in text or "salt" in text:
            if "net" in text:
                continue
            number = _column_value(text, r"(?:tuz|salt)", per_100g_column)
            if number is not None and number > 100:
                number = None
            if number is not None:
                values["salt_g"] = number
                found_scores["salt_g"] = 1.0
                recognized_text["salt_g"] = str(row)
            if "<" in text:
                warnings.append("OCR satırında '<' işareti görüldü; değer minimum olarak alındı.")
            continue
        if "sodyum" in text:
            number = _column_value(text, r"sodyum", per_100g_column)
            if number is not None:
                sodium = number
                sodium_text = str(row)
            continue
        if "enerji" in text or "energy" in text:
            kj_match = re.search(r"(\d+(?:[.,]\d+)?)\s*kj", text)
            if kj_match:
                kj = float(kj_match.group(1).replace(",", "."))
                energy_text = str(row)
            kcal = _energy_value(text, per_100g_column)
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
