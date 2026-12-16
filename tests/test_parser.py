from app.services.parser import parse_label

def test_turkish_decimal_and_less():
    result = parse_label(["Enerji 442 kcal","Yağ 12,5 g","Karbonhidrat 55,2 g","Protein 8,2 g","Şeker 3,5 g","Tuz <0,5 g"])
    assert result["values"]["energy_kcal"] == 442
    assert result["values"]["fat_g"] == 12.5
    assert result["values"]["sugars_g"] == 3.5
    assert result["values"]["salt_g"] == 0.5
    assert result["warnings"]

def test_broken_turkish_kj_sodium_and_portion():
    result = parse_label(["Porsiyon 30 g","Enerji 836 kj","Yag 10 g","Karbonhidrat 20 g","Protein 5 g","Sodyum 0,4 g"])
    assert result["portion_g"] == 30
    assert result["values"]["energy_kcal"] == 199.8
    assert result["values"]["fat_g"] == 10
    assert result["values"]["salt_g"] == 1.0

def test_nutrition_table_first_column():
    result = parse_label([
        "Enerji / Energy 217 543",
        "Yag / Fat 12 31",
        "Doymus yag / of which Saturates 6 15",
        "Karbonhidrat / Carbohydrate 29 73",
        "Sekerler / of which Sugars 10 38",
        "Protein 2.6 6.5",
        "Tuz / Salt 0.2 0.5",
    ])
    assert result["values"]["energy_kcal"] == 217
    assert result["values"]["fat_g"] == 12
    assert result["values"]["saturated_fat_g"] == 6
    assert result["values"]["carbohydrate_g"] == 29
    assert result["recognized_text"]["energy_kcal"] == "Enerji / Energy 217 543"
    assert result["recognized_text"]["fat_g"] == "Yag / Fat 12 31"
