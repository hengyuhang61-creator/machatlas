"""A09 M205 profile and Cf recomputation from the public SU2/NASA CSV extracts."""
from collections import defaultdict
import math
from statistics import median

import numpy as np

from .io import csv_write, json_write, read_csv

UINF = 532.0
MODELS = ("SA", "SST")
FILES = {
    "PIV": "m205_3mm_z21_piv_profiles.csv",
    **{m: f"{m}_M205_3mm_medium_su2_profiles_z21.csv" for m in MODELS},
}
SIX = (-30, -10, 0, 10, 30, 50)
TEN = tuple(range(-30, 61, 10))

def load(path, model):
    columns = ["target_x_mm", "y_mm", "U_m_s", "V_m_s"]
    if model != "PIV":
        columns.append("su2_x_mm")
    data = defaultdict(dict)
    for row in read_csv(path, columns):
        x, y, u, v = (float(row[column]) for column in columns[:4])
        if not all(map(math.isfinite, (x, y, u, v))) or x not in TEN or not 0 <= y <= 45:
            raise ValueError(f"{path.name}: invalid station, height or velocity {(x, y, u, v)}")
        if model != "PIV" and float(row["su2_x_mm"]) != x:
            raise ValueError(f"{path.name}: SU2-to-PIV station mapping differs from frozen case")
        key = round(y, 4)
        if key in data[x]:
            raise ValueError(f"{path.name}: duplicate position at {(x, key)}")
        data[x][key] = (u, v)
    if tuple(sorted(data)) != TEN:
        raise ValueError(f"{path.name}: incomplete station inventory")
    return data

def errors(residuals):
    n = len(residuals)
    return (sum(abs(value) for value in residuals) / n / UINF,
            math.sqrt(sum(value * value for value in residuals) / n) / UINF,
            sum(residuals) / n / UINF)

def metrics(data):
    rows = []
    paired = []
    for x in TEN:
        piv = data["PIV"][x]
        keys = sorted(set(piv) & set(data["SA"][x]) & set(data["SST"][x]))
        if set(keys) != set(piv):
            raise ValueError(f"x={x} mm: unsupported experimental samples on common SA/SST grid")
        for y in keys:
            paired.append({"x_mm": x, "y_mm": y, **{f"U_{m}_m_s": data[m][x][y][0] for m in FILES}})
        for model in MODELS:
            su2 = data[model][x]
            mae_u, rmse_u, bias_u = errors([su2[y][0] - piv[y][0] for y in keys])
            mae_v, rmse_v, bias_v = errors([su2[y][1] - piv[y][1] for y in keys])
            rows.append(dict(x_mm=x, model=model, n=len(keys), piv_n=len(piv),
                             y_min_mm=min(keys), y_max_mm=max(keys),
                             mae_u=mae_u, rmse_u=rmse_u, bias_u=bias_u,
                             mae_v=mae_v, rmse_v=rmse_v, bias_v=bias_v))
    return rows, paired

def pool(rows, stations):
    result = {}
    for model in MODELS:
        selected = [r for r in rows if r["model"] == model and r["x_mm"] in stations]
        n = sum(r["n"] for r in selected)
        result[model] = dict(
            n=n, mean_station_mae_u=sum(r["mae_u"] for r in selected) / len(selected),
            mae_u=sum(r["mae_u"] * r["n"] for r in selected) / n,
            rmse_u=math.sqrt(sum(r["rmse_u"]**2 * r["n"] for r in selected) / n),
            bias_u=sum(r["bias_u"] * r["n"] for r in selected) / n,
        )
    return result

def crossings(xs, values):
    """A09 linear zero interpolation, with the direction of each crossing."""
    found = []
    for x0, x1, f0, f1 in zip(xs, xs[1:], values, values[1:]):
        if f0 >= 0 > f1 or f0 < 0 <= f1:
            found.append((x0 + (x1 - x0) * (-f0) / (f1 - f0),
                          "positive_to_negative" if f0 >= 0 else "negative_to_positive"))
    return found

def walls(directory):
    summaries = {}
    raw = {}
    for model in MODELS:
        path = directory / f"{model}_M205_3mm_medium_wall.csv"
        points = []
        for row in read_csv(path, ("model", "x", "y", "Cfx", "Cp")):
            x, y, cf, cp = (float(row[key]) for key in ("x", "y", "Cfx", "Cp"))
            if row["model"] != model or not all(map(math.isfinite, (x, y, cf, cp))):
                raise ValueError(f"{path.name}: unexpected model label or nonfinite wall row")
            if not -0.041 <= x <= 0.091 or abs(y) > 1e-8:
                raise ValueError(f"{path.name}: expected bottom-wall coordinates in meters")
            points.append((x * 1000, cf, cp))
        points.sort()
        xs, cfs, cps = zip(*points)
        if any(a >= b for a, b in zip(xs, xs[1:])):
            raise ValueError(f"{path.name}: repeated wall coordinates")
        zeros = [(x, sign) for x, sign in crossings(xs, cfs) if 20 <= x <= 60]
        sep = next(x for x, s in zeros if s == "positive_to_negative")
        rea = next(x for x, s in zeros if s == "negative_to_positive" and x > sep)
        summaries[model] = dict(n=len(points), sep_mm=sep, reat_mm=rea, length_mm=rea-sep,
                                crossings_20_60_mm=zeros, min_cfx=min(cfs),
                                cp_at_station={str(x): float(np.interp(x, xs, cps))
                                               for x in TEN})
        raw[model] = points
    return summaries, raw

def piv_probe(directory, profiles):
    floor = defaultdict(list)
    path = directory / "m205_3mm_z21_piv_full.csv"
    for row in read_csv(path, ("block", "x_mm", "y_mm", "z_mm", "U_m_s")):
        if int(row["block"]) not in (4, 5, 6):
            continue
        x, y, z, u = (float(row[key]) for key in ("x_mm", "y_mm", "z_mm", "U_m_s"))
        if not all(map(math.isfinite, (x, y, z, u))) or abs(z - 21) > 0.01:
            raise ValueError(f"{path.name}: malformed floor PIV row or unexpected z plane")
        floor[round(x, 3)].append((y, u))
    probe = [(x, *min(values)) for x, values in sorted(floor.items())]
    strict = [(x, u) for x, y, u in probe if y <= 0.35 and 20 <= x <= 60]
    xs, us = zip(*strict)
    negative = [x for x, u in strict if u < 0]
    near = []
    for x in (20, 30, 40, 50, 60):
        keys = sorted(profiles["PIV"][x])
        item = {"x_mm": x, "first_y_mm": keys[0],
                "median_delta_y_mm": median(b - a for a, b in zip(keys, keys[1:])),
                "PIV_U_first_m_s": profiles["PIV"][x][keys[0]][0]}
        for model in MODELS:
            profile = profiles[model][x]
            y = keys[0]
            item[f"{model}_U_at_piv_first_m_s"] = profile[y][0]
            item[f"{model}_reverse_layer_upper_node_mm"] = None
            one = sorted((y0, uv[0]) for y0, uv in profile.items() if y0 > 0)
            if one[0][1] < 0:
                item[f"{model}_reverse_layer_upper_node_mm"] = next((h for h, u in one if u >= 0), None)
        near.append(item)
    return {"strict_first_height_max_mm": 0.35, "n_probes_in_20_60_mm": len(strict),
            "first_point_u_zero_crossings_mm": crossings(xs, us),
            "negative_sample_span_mm": [min(negative), max(negative)] if negative else None,
            "negative_sample_count": len(negative),
            "experimental_wall_separation": None,
            "near_wall_station_profiles": near}

def winner(a, b):
    if math.isclose(a, b, rel_tol=0.0, abs_tol=1e-12):
        return "tie"
    return "SA" if a < b else "SST"

def run(directory, out):
    profiles = {m: load(directory / filename, m) for m, filename in FILES.items()}
    rows, paired = metrics(profiles)
    by_station = []
    for sa, sst in zip(rows[::2], rows[1::2]):
        by_station.append(dict(x_mm=sa["x_mm"], n=sa["n"],
                               mae=winner(sa["mae_u"], sst["mae_u"]),
                               rmse=winner(sa["rmse_u"], sst["rmse_u"]),
                               abs_bias=winner(abs(sa["bias_u"]), abs(sst["bias_u"]))))
    wall, raw_walls = walls(directory)
    result = dict(normalization_Uinf_m_s=UINF, six_stations_mm=SIX,
                  six_stations=pool(rows, SIX), ten_stations=pool(rows, TEN),
                  station_preferences=by_station, wall=wall,
                  experiment_pressure_comparison=None, piv_probe=piv_probe(directory, profiles))
    csv_write(out / "station_metrics.csv", rows)
    csv_write(out / "paired_velocity.csv", paired)
    json_write(out / "summary.json", result)
    return result, rows, raw_walls

