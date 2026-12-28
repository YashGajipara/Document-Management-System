import os
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()
url = make_url(os.environ["DATABASE_URL"]).set(database="document_test")
os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)

import pytest
from fastapi.testclient import TestClient
from app.database import Base, engine
from app.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def clean():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    client.post("/login", json={"username": "admin", "password": os.environ["ADMIN_PASSWORD"]})

def upload(url="/documents", name="report.txt", data=b"first"):
    return client.post(url, files={"file": (name, data)})

def test_upload():
    assert upload().status_code == 201
    assert upload(data=b"").status_code == 400
    assert upload(name="photo.png").status_code == 400

def test_search():
    upload()
    assert client.get("/documents?search=rep").json()["total"] == 1
    assert client.get("/documents?search=xyz").json()["total"] == 0

def test_versions_and_download():
    doc_id = upload().json()["id"]
    second = upload(f"/documents/{doc_id}/versions", data=b"second")
    assert second.json()["version_number"] == 2
    assert client.get(f"/documents/{doc_id}/download").content == b"second"
    assert client.get(f"/documents/{doc_id}/versions/1/download").content == b"first"