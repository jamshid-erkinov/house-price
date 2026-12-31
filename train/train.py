"""Train the French home price model on public sales records (DVF).

    python train/train.py          # download (380 MB), clean, train, test, write the files the app needs

Data: "Demandes de valeurs foncières" (DVF), French Ministry of Finance, Licence Ouverte 2.0,
read from a Parquet copy on Hugging Face. Needs about 10 GB of RAM and 30-40 minutes on 4 cores.
"""
import gzip
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from catboost import CatBoostRegressor, Pool

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.geo import FEATURES, Grid, features  # noqa: E402

RAW, MODEL = ROOT / "data" / "raw", ROOT / "model"
URL = "https://huggingface.co/datasets/japan-opendata/france-dvf-sirene-open-data/resolve/main/data/dvf_transactions/"
FILES = ["2021_s2", "2022", "2023", "2024", "2025", "2026_s1"]
COLUMNS = ["id_mutation", "numero_disposition", "date_mutation", "nature_mutation", "sale_price_eur", "code_commune",
           "nom_commune", "property_type", "floor_area_sqm", "main_rooms", "land_use", "land_area_sqm", "longitude",
           "latitude"]
TRAIN_END, VAL_END = 54, 60  # months since January 2021: train to June 2025, tune on H2 2025, test on H1 2026
QUANTILES = (0.1, 0.5, 0.9)


def fetch(url, name):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        print("downloading", url, flush=True)
        urllib.request.urlretrieve(url, path)
    return path


def one_home_sales(raw):
    """DVF has one row per land parcel. Return one row per sale of exactly one home."""
    raw = raw[raw.nature_mutation.isin(["Vente", "Vente en l'état futur d'achèvement"])]
    key = ["id_mutation", "numero_disposition"]
    is_home = raw.property_type.isin(["Maison", "Appartement"])
    raw = raw.merge(raw.loc[is_home, key].drop_duplicates(), on=key)

    homes = raw[raw.property_type.isin(["Maison", "Appartement"])].drop_duplicates(
        key + ["property_type", "floor_area_sqm", "main_rooms", "latitude", "longitude"])
    shops = raw.loc[raw.property_type.fillna("").str.startswith("Local"), key].drop_duplicates().assign(shop=1)
    homes = homes[~homes.duplicated(key, keep=False)].merge(shops, on=key, how="left")
    homes = homes[homes["shop"].isna()]

    land = (raw[raw.land_area_sqm > 0].drop_duplicates(key + ["land_use", "land_area_sqm", "latitude", "longitude"])
            .groupby(key).land_area_sqm.sum().rename("land"))
    sheds = (raw[raw.property_type == "Dépendance"].drop_duplicates(key + ["latitude", "longitude"])
             .groupby(key).size().rename("outbuildings"))
    d = homes.join(land, on=key).join(sheds, on=key)
    house = d.property_type == "Maison"
    d = pd.DataFrame({
        "date": pd.to_datetime(d.date_mutation), "price": d.sale_price_eur.astype(float),
        "area": d.floor_area_sqm.astype(float), "rooms": d.main_rooms.fillna(0).astype(float),
        "is_house": house.astype("int8"), "is_new": (d.nature_mutation != "Vente").astype("int8"),
        "land": d.land.fillna(0).where(house, 0).astype(float),
        "outbuildings": d.outbuildings.fillna(0).clip(0, 5).astype(float),
        "lat": d.latitude.astype(float), "lon": d.longitude.astype(float),
        "commune": d.code_commune, "town": d.nom_commune,
    }).dropna(subset=["price", "area", "lat", "lon", "date"])
    return d[d.lat.between(41, 51.6) & d.lon.between(-5.5, 9.8) & d.area.between(9, 400)
             & d.price.between(15_000, 4_000_000) & d.rooms.between(0, 12)
             & (d.price / d.area).between(500, 25_000) & (d.land <= 20_000)]


def load():
    frames = []
    for name in FILES:
        raw = pd.read_parquet(fetch(f"{URL}dvf_{name}.parquet", f"dvf_{name}.parquet"), columns=COLUMNS)
        frames.append(one_home_sales(raw))
        print(name, len(frames[-1]), flush=True)
    d = pd.concat(frames).sort_values("date", kind="stable").reset_index(drop=True)
    d["month"] = (d.date.dt.year - 2021) * 12 + d.date.dt.month - 1
    return d


def history(d, start):
    """Price levels from the 24 months before `start`: never from the sales being priced."""
    past = d[(d.month >= start - 24) & (d.month < start)]
    return Grid.fit(past.lat.to_numpy(), past.lon.to_numpy(), past.is_house.to_numpy(), (past.price / past.area).to_numpy())


def matrix(grid, d):
    return features(grid, d.lat, d.lon, d.area, d.rooms, d.is_house, d.land, d.outbuildings, d.is_new, d.month)


def build(d):
    """Features for every half-year from 2022, each measured against its own past."""
    xs, refs, rows = [], [], []
    for start in range(12, d.month.max() + 1, 6):
        block = d[(d.month >= start) & (d.month < start + 6)]
        x, ref = matrix(history(d, start), block)
        xs.append(x), refs.append(ref), rows.append(block)
    return np.concatenate(xs), np.concatenate(refs), pd.concat(rows, ignore_index=True)


def fit(x, y, valid=None, iterations=1200):
    model = CatBoostRegressor(
        loss_function="MultiQuantile:alpha=" + ",".join(map(str, QUANTILES)), iterations=iterations, depth=8,
        learning_rate=0.12, l2_leaf_reg=3, border_count=128, random_seed=42, thread_count=4,
        allow_writing_files=False)
    return model.fit(Pool(x, y, feature_names=FEATURES), eval_set=valid, use_best_model=False, verbose=100)


def scores(price, guess):
    error = np.abs(guess - price) / price
    return {"median_error": float(np.median(error) * 100), "within_20": float((error <= 0.2).mean() * 100),
            "median_error_eur": float(np.median(np.abs(guess - price)))}


def town_baseline(d, test):
    """What people do by hand: the town's median price per m² times the size."""
    grid = history(d, VAL_END)
    level, _ = grid.lookup(2, test.lat.to_numpy(), test.lon.to_numpy(), test.is_house.to_numpy())
    level = np.where(np.isnan(level), np.array(grid.national)[test.is_house.to_numpy()], level)
    return np.exp(level) * test.area.to_numpy()


def main():
    d = load()
    x, ref, meta = build(d)
    month, area, price = meta.month.to_numpy(), meta.area.to_numpy(), meta.price.to_numpy()
    y = np.log(price / area) - ref  # how far this home is from the local level
    train, val, test = month < TRAIN_END, (month >= TRAIN_END) & (month < VAL_END), month >= VAL_END

    model = fit(x[train], y[train], Pool(x[val], y[val]))
    low, _, high = model.predict(x[val]).T
    widen = float(np.quantile(np.maximum(low - y[val], y[val] - high), 0.8))  # so that 80 % of sales fall inside

    low, mid, high = model.predict(x[test]).T
    guess = np.exp(ref[test] + mid) * area[test]
    held = meta[test].reset_index(drop=True)
    result, baseline = scores(price[test], guess), scores(price[test], town_baseline(d, held))
    error = np.abs(guess - price[test]) / price[test] * 100
    house, near = held.is_house == 1, x[test][:, FEATURES.index("count_near")]
    end = int(d.month.max()) + 1
    facts = {
        "error": result["median_error"], "base_error": baseline["median_error"],
        "error_eur": result["median_error_eur"], "within_20": result["within_20"], "base_within_20": baseline["within_20"],
        "covered": float(((y[test] >= low - widen) & (y[test] <= high + widen)).mean() * 100),
        "error_flat": float(np.median(error[~house])), "error_house": float(np.median(error[house])),
        "error_thin": float(np.median(error[near < 4])), "error_dense": float(np.median(error[near >= 30])),
        "sales": len(d), "train": int(train.sum()), "val": int(val.sum()), "test": int(test.sum()),
        "median_price": float(d.price.median()),
    }
    print(json.dumps(facts, indent=1), flush=True)
    importance = dict(sorted(zip(FEATURES, model.get_feature_importance(Pool(x[test][:50_000], y[test][:50_000]),
                             type="PredictionValuesChange").tolist()), key=lambda t: -t[1]))
    MODEL.mkdir(exist_ok=True)
    model.save_model(str(MODEL / "price.cbm"))
    (MODEL / "report.json").write_text(json.dumps(
        {"facts": facts, "widen": widen, "month": end - 1, "importance": importance}, indent=1))
    app_files(d, end)


def app_files(d, end):
    """Local price levels, recent sales, the map and the list of towns."""
    history(d, end).save(MODEL / "levels.npz")
    recent = d[d.month >= end - 12]
    ppm = recent.price / recent.area

    # recent real sales for "similar homes": position rounded to about 100 m, month only, no address
    keep = recent.sample(min(200_000, len(recent)), random_state=42).sort_values("lat")
    np.savez_compressed(MODEL / "recent.npz", lat=keep.lat.round(3).astype("float32"), lon=keep.lon.round(3).astype("float32"),
                        area=keep.area.astype("int16"), rooms=keep.rooms.astype("int8"), house=keep.is_house,
                        price=keep.price.round(-2).astype("int32"), month=keep.month.astype("int16"))

    step = np.array([0.045, 0.065])
    cells = pd.DataFrame({"a": recent.lat // step[0], "b": recent.lon // step[1], "ppm": ppm})
    cells = cells.groupby(["a", "b"]).ppm.agg(["median", "size"]).reset_index()
    points = [[round((r[0] + 0.5) * step[0], 3), round((r[1] + 0.5) * step[1], 3), int(r[2])]
              for r in cells[cells["size"] >= 5].to_numpy().tolist()]
    towns = (recent.assign(ppm=ppm).groupby("commune")
             .agg(name=("town", "first"), lat=("lat", "median"), lon=("lon", "median"), n=("ppm", "size")))
    towns = towns[towns.n >= 3].sort_values("n", ascending=False)
    rows = [[r.name, code[:2], round(r.lat, 4), round(r.lon, 4)] for code, r in zip(towns.index, towns.itertuples(index=False))]
    for name, value in (("map", points), ("towns", rows)):
        with gzip.open(MODEL / f"{name}.json.gz", "wt") as file:
            json.dump(value, file, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
