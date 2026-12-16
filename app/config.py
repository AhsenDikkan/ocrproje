import json
import os

REQUIRED = [
    ("app", "app"), ("database", "database"), ("upload", "upload"), ("ocr", "ocr"),
    ("ri", "ri"), ("traffic", "traffic"), ("energy_tolerance_percent", "energy_tolerance_percent"),
]

def load_config(path):
    if not os.path.exists(path):
        raise RuntimeError(f"Konfigürasyon dosyası bulunamadı: {path}. config.example.json dosyasını config.json olarak kopyalayın.")
    with open(path, "r", encoding="utf-8") as f:
        config = json.load(f)
    for section, key in REQUIRED:
        if key not in config:
            raise RuntimeError(f"Konfigürasyon eksik: {section}")
    return config
