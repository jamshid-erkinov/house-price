"""Home prices in France: API and page.   uvicorn backend.app:app"""
import gzip
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .geo import Grid, features

ROOT = Path(__file__).resolve().parent.parent
MODEL = ROOT / "model"
# "async def" everywhere: requests run one after another, so a model is never loaded twice at the same time
app = FastAPI(title="Home prices in France")


class Home(BaseModel):
    lat: float = Field(ge=41, le=51.6)
    lon: float = Field(ge=-5.5, le=9.8)
    is_house: bool
    area: float = Field(ge=9, le=400)
    rooms: int = Field(ge=1, le=12)
    land: float = Field(default=0, ge=0, le=20_000)


@lru_cache(maxsize=1)
def report_data():
    return json.loads((MODEL / "report.json").read_text())


@lru_cache(maxsize=1)
def model():
    from catboost import CatBoostRegressor
    return CatBoostRegressor().load_model(str(MODEL / "price.cbm"))


@lru_cache(maxsize=1)
def grid():
    return Grid.load(MODEL / "levels.npz")


@lru_cache(maxsize=1)
def recent():
    with np.load(MODEL / "recent.npz") as file:
        return dict(file)


@lru_cache(maxsize=1)
def towns():
    with gzip.open(MODEL / "towns.json.gz", "rt") as file:
        rows = json.load(file)  # name, department, lat, lon; most sales first
    return rows, [plain(r[0]) for r in rows], np.array([r[2:4] for r in rows])


def plain(text):
    """Saint-Étienne -> saint etienne"""
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join("".join(c if c.isalnum() else " " for c in text if not unicodedata.combining(c)).split())


def km(lat, lon, lats, lons):
    return np.hypot((lons - lon) * np.cos(np.radians(lat)) * 111.3, (lats - lat) * 110.6)


def similar(home, limit=5):
    """Real sales of the last year: same type, close in size, nearest first."""
    r = recent()
    distance = km(home.lat, home.lon, r["lat"], r["lon"])
    fits = np.flatnonzero((r["house"] == home.is_house) & (distance < 25) & (abs(r["area"] / home.area - 1) < 0.25))
    pick = fits[np.argsort(distance[fits])[:limit]]
    return [{"km": round(float(distance[i]), 1), "area": int(r["area"][i]), "rooms": int(r["rooms"][i]), "price": int(r["price"][i])} for i in pick]


@app.get("/api/report")
async def report():
    return report_data()


@app.get("/api/map")
async def price_map():
    return Response((MODEL / "map.json.gz").read_bytes(), media_type="application/json", headers={"Content-Encoding": "gzip"})


@app.get("/api/towns")
async def search(q: str = ""):
    q, (rows, names, _) = plain(q[:60]), towns()
    if not q:
        return []
    found = [i for i, n in enumerate(names) if n.startswith(q)][:6] or [i for i, n in enumerate(names) if q in n][:6]
    return [rows[i] for i in found]


@app.post("/api/predict")
async def predict(home: Home, response: Response):
    response.headers["X-Robots-Tag"] = "noindex"  # DVF rule: real sales must not end up in search engines
    rows, _, places = towns()
    distance = km(home.lat, home.lon, places[:, 0], places[:, 1])
    near = int(np.argmin(distance))
    if distance[near] > 12:
        raise HTTPException(400, "no_sales_here")
    if home.area / home.rooms < 7:
        raise HTTPException(400, "too_many_rooms")
    info = report_data()
    x, level = features(grid(), home.lat, home.lon, home.area, home.rooms, home.is_house, home.land if home.is_house else 0,
                        0, 0, info["month"])
    low, middle, high = np.sort(model().predict(x, thread_count=1)[0])
    price = lambda v: float(np.exp(level[0] + v) * home.area)  # noqa: E731
    return {"price": price(middle), "low": price(low - info["widen"]), "high": price(high + info["widen"]),
            "town": rows[near][0], "department": rows[near][1], "similar": similar(home)}


app.mount("/", StaticFiles(directory=ROOT / "static", html=True))
