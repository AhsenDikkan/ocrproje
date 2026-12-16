from app.services.ocr import group_rows

def test_group_rows():
    lines=[
        {"text":"Protein","score":0.9,"box":[[10,10],[50,10],[50,20],[10,20]]},
        {"text":"8,2 g","score":0.9,"box":[[60,11],[100,11],[100,21],[60,21]]},
        {"text":"Yağ","score":0.9,"box":[[10,30],[50,30],[50,40],[10,40]]},
        {"text":"12 g","score":0.9,"box":[[60,31],[100,31],[100,41],[60,41]]},
    ]
    assert group_rows(lines)==["Protein 8,2 g","Yağ 12 g"]
