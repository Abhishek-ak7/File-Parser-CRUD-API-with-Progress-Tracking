import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

CSV_SAMPLE = b"name,age\nAlice,30\nBob,40\n"

def test_upload_list_progress_and_fetch():

    files = {"file": ("people.csv", io.BytesIO(CSV_SAMPLE), "text/csv")}
    res = client.post("/files", files=files)   
    assert res.status_code == 201, res.text
    file_id = res.json()["id"]

 
    res = client.get(f"/files/{file_id}/progress")
    assert res.status_code == 200

  
    res = client.get(f"/files/{file_id}")
    assert res.status_code in (200, 202)

 
    res = client.get("/files")
    assert res.status_code == 200
