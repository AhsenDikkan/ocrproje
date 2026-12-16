from app.services.nutrition import scale, ri_percent, traffic_light, consistency_warnings

def test_scale_ri_and_thresholds():
    values={"energy_kcal":100,"fat_g":3,"saturated_fat_g":1.5,"carbohydrate_g":20,"sugars_g":5,"protein_g":10,"salt_g":0.3}
    assert scale(values,30)["energy_kcal"] == 30.0
    assert ri_percent(values)["energy_kcal"] == 5
    assert traffic_light(values)=={"fat_g":"green","saturated_fat_g":"green","sugars_g":"green","salt_g":"green"}

def test_consistency_warnings():
    values={"energy_kcal":400,"fat_g":20,"saturated_fat_g":25,"carbohydrate_g":10,"sugars_g":15,"protein_g":60,"fiber_g":10,"salt_g":30}
    warnings=consistency_warnings(values)
    assert len(warnings) == 4
