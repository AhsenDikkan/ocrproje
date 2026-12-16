def scale(values, amount_g):
    return {key: round(float(value) * amount_g / 100, 1) for key, value in values.items() if value is not None}

def ri_percent(values, ri=None):
    ri = ri or {
        "energy_kcal": 2000, "fat_g": 70, "saturated_fat_g": 20,
        "carbohydrate_g": 260, "sugars_g": 90, "protein_g": 50, "salt_g": 6,
    }
    keys = {
        "energy_kcal": "energy_kcal", "fat_g": "fat_g", "saturated_fat_g": "saturated_fat_g",
        "carbohydrate_g": "carbohydrate_g", "sugars_g": "sugars_g", "protein_g": "protein_g",
        "salt_g": "salt_g",
    }
    result = {}
    for field, ri_field in keys.items():
        value = values.get(field)
        if value is not None:
            result[field] = round(float(value) * 100 / ri[ri_field])
    return result

def traffic_light(values, traffic=None):
    traffic = traffic or {
        "fat_g": [3, 17.5], "saturated_fat_g": [1.5, 5],
        "sugars_g": [5, 22.5], "salt_g": [0.3, 1.5],
    }
    result = {}
    for field, (low, high) in traffic.items():
        value = values.get(field)
        if value is None:
            continue
        if value <= low:
            result[field] = "green"
        elif value > high:
            result[field] = "red"
        else:
            result[field] = "yellow"
    return result

def consistency_warnings(values, tolerance=15):
    warnings = []
    if values.get("saturated_fat_g") is not None and values["saturated_fat_g"] > values.get("fat_g", 0):
        warnings.append("Doymuş yağ toplam yağdan büyük olamaz.")
    if values.get("sugars_g") is not None and values["sugars_g"] > values.get("carbohydrate_g", 0):
        warnings.append("Şeker karbonhidrattan büyük olamaz.")
    parts = sum(values.get(k, 0) or 0 for k in ("fat_g", "carbohydrate_g", "protein_g", "fiber_g", "salt_g"))
    if parts > 100:
        warnings.append("Bileşenlerin toplamı 100 g'ı aşıyor.")
    if values.get("energy_kcal") is not None:
        calculated = 9 * (values.get("fat_g") or 0) + 4 * (values.get("carbohydrate_g") or 0) + 4 * (values.get("protein_g") or 0) + 2 * (values.get("fiber_g") or 0)
        actual = values["energy_kcal"]
        difference = abs(actual - calculated) / actual * 100 if actual else 0
        if difference > tolerance:
            warnings.append("Enerji değeri makro besinlerle uyuşmuyor, değerleri kontrol edin.")
    return warnings
