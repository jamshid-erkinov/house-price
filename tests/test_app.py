import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.app import app  # noqa: E402

client = TestClient(app)
LYON = {"lat": 45.764, "lon": 4.8357, "is_house": False, "area": 60, "rooms": 3}


def price(**changes):
    reply = client.post("/api/predict", json=LYON | changes)
    assert reply.status_code == 200, reply.text
    return reply.json()


def test_pages():
    assert client.get("/").status_code == 200
    facts = client.get("/api/report").json()["facts"]
    assert facts["error"] < facts["base_error"] - 3
    assert len(client.get("/api/map").json()) > 5000


def test_direction():
    lyon, paris = price(), price(lat=48.8606, lon=2.3376)
    village = price(lat=46.17, lon=1.87)  # Guéret, one of the cheapest towns
    assert village["price"] < lyon["price"] < paris["price"]
    assert price(area=100, rooms=4)["price"] > lyon["price"]
    assert price(is_house=True, area=110, rooms=5, land=1500)["price"] > price(is_house=True, area=110, rooms=5, land=100)["price"]
    for answer in (lyon, paris, village):
        assert answer["low"] < answer["price"] < answer["high"]
    assert "Lyon" in lyon["town"] and len(lyon["similar"]) == 5


def test_search():
    assert client.get("/api/towns", params={"q": "saint etienne"}).json()[0][0].startswith("Saint")
    assert client.get("/api/towns", params={"q": ""}).json() == []


def test_bad_input():
    assert client.post("/api/predict", json=LYON | {"lat": 43.0, "lon": 4.5}).json()["detail"] == "no_sales_here"  # the sea
    assert client.post("/api/predict", json=LYON | {"area": 12, "rooms": 5}).json()["detail"] == "too_many_rooms"
    for wrong in ({"area": 0}, {"rooms": 99}, {"lat": 10}, {"land": -5}):
        assert client.post("/api/predict", json=LYON | wrong).status_code == 422
