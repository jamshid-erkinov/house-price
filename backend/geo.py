"""Local price levels on a grid, and the model's features. Shared by training and serving."""
import numpy as np

# cell sizes in degrees: roughly 400 m, 1.5 km, 6 km and 28 km
RESOLUTIONS = (0.004, 0.015, 0.06, 0.25)
MIN_SALES = (4, 6, 10, 20)
FEATURES = ["lat", "lon", "area", "rooms", "area_per_room", "is_house", "land", "outbuildings", "is_new", "month",
            "local_level", "near_vs_town", "town_vs_region", "count_near", "count_town"]


def cell_keys(lat, lon, is_house, res):
    """One integer per (grid cell, property type)."""
    a = np.floor((np.asarray(lat, float) + 90) / res).astype(np.int64)
    b = np.floor((np.asarray(lon, float) + 180) / res).astype(np.int64)
    return (a * 1_000_000 + b) * 2 + np.asarray(is_house, np.int64)


class Grid:
    """Median price per m² (log) and number of sales for every cell, from a window of past sales."""

    def __init__(self, tables, national):
        self.tables = tables          # [(sorted keys, log median, count)] per resolution
        self.national = national      # log median for [apartment, house]

    @classmethod
    def fit(cls, lat, lon, is_house, ppm):
        logp = np.log(ppm)
        tables = []
        for res, minimum in zip(RESOLUTIONS, MIN_SALES):
            keys = cell_keys(lat, lon, is_house, res)
            order = np.lexsort((logp, keys))
            k, v = keys[order], logp[order]
            unique, start, count = np.unique(k, return_index=True, return_counts=True)
            median = (v[start + (count - 1) // 2] + v[start + count // 2]) / 2
            keep = count >= minimum
            tables.append((unique[keep], median[keep].astype(np.float32), count[keep].astype(np.int32)))
        national = [float(np.median(logp[is_house == h])) for h in (0, 1)]
        return cls(tables, national)

    def lookup(self, level, lat, lon, is_house):
        keys, median, count = self.tables[level]
        q = cell_keys(lat, lon, is_house, RESOLUTIONS[level])
        i = np.clip(np.searchsorted(keys, q), 0, len(keys) - 1)
        hit = keys[i] == q
        return np.where(hit, median[i], np.nan), np.where(hit, count[i], 0)

    def save(self, path):
        arrays = {f"{name}{i}": arr for i, table in enumerate(self.tables) for name, arr in zip("kmc", table)}
        np.savez_compressed(path, national=np.array(self.national), **arrays)

    @classmethod
    def load(cls, path):
        z = np.load(path)
        return cls([(z[f"k{i}"], z[f"m{i}"], z[f"c{i}"]) for i in range(len(RESOLUTIONS))], z["national"].tolist())


def features(grid: Grid, lat, lon, area, rooms, is_house, land, outbuildings, is_new, month):
    """(n, len(FEATURES)) matrix and the local reference level (log €/m²) each row is measured against."""
    lat, lon, area, rooms, is_house, land, outbuildings, is_new, month = (
        np.atleast_1d(np.asarray(v, float)) for v in (lat, lon, area, rooms, is_house, land, outbuildings, is_new, month))
    house = is_house.astype(np.int64)
    levels, counts = zip(*(grid.lookup(i, lat, lon, house) for i in range(len(RESOLUTIONS))))
    region = np.where(np.isnan(levels[3]), np.where(house == 1, grid.national[1], grid.national[0]), levels[3])
    town = np.where(np.isnan(levels[2]), region, levels[2])
    district = np.where(np.isnan(levels[1]), town, levels[1])
    near = np.where(np.isnan(levels[0]), district, levels[0])
    # trust the closest cells in proportion to how many sales they hold
    w0, w1 = counts[0] / (counts[0] + 12), counts[1] / (counts[1] + 12)
    local = w0 * near + (1 - w0) * (w1 * district + (1 - w1) * town)
    x = np.column_stack([lat, lon, area, rooms, area / np.maximum(rooms, 1), is_house, land, outbuildings, is_new, month,
                         local, near - town, town - region, counts[0], counts[2]])
    return x.astype(np.float32), local
