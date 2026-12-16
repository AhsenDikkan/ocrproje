import json
import pytest
from app import create_app

@pytest.fixture
def client(tmp_path):
    config={
      "app":{"secret_key":"test","debug":False,"host":"127.0.0.1","port":5000},
      "database":{"sqlite_path":str(tmp_path/"test.db")},
      "upload":{"max_mb":8,"allowed":["jpg","jpeg","png","webp"],"max_side_px":2000},
      "ocr":{"min_score":0.80},
      "ri":{"energy_kcal":2000,"fat_g":70,"saturated_fat_g":20,"carbohydrate_g":260,"sugars_g":90,"protein_g":50,"salt_g":6},
      "traffic":{"fat_g":[3,17.5],"saturated_fat_g":[1.5,5],"sugars_g":[5,22.5],"salt_g":[0.3,1.5]},
      "energy_tolerance_percent":15,
    }
    app=create_app(config)
    with app.test_client() as client:
        yield client

def product(name="Test Ürün"):
    return {"name":name,"brand":"Deneme","energy_kcal":100,"fat_g":10,"carbohydrate_g":20,"protein_g":5,"sugars_g":4,"salt_g":1,"source":"elle"}

def test_health(client):
    assert client.get("/health").status_code == 200

def test_crud_and_consumption(client):
    response=client.post("/api/products",json=product())
    assert response.status_code == 201
    pid=response.json["id"]
    assert client.get(f"/api/products/{pid}").status_code == 200
    changed=product("Güncellenmiş"); changed["energy_kcal"]=120
    assert client.put(f"/api/products/{pid}",json=changed).status_code == 200
    calc=client.get(f"/api/products/{pid}/calc?amount_g=30")
    assert calc.status_code == 200
    assert calc.json["values"]["energy_kcal"] == 36.0
    log=client.post("/api/consumption",json={"product_id":pid,"amount_g":30,"consumed_on":"2026-12-16"})
    assert log.status_code == 201
    assert client.delete(f"/api/consumption/{log.json['id']}").status_code == 204
    assert client.delete(f"/api/products/{pid}").status_code == 204
