"""HMVE Mach 3, 16 degrees, experiment-only two-Reynolds-number comparison."""
from io import StringIO
from pathlib import PurePosixPath
import re
from statistics import median
from zipfile import ZipFile

import numpy as np

from .a08_bands import band_mean
from .io import csv_write, json_write

CONDITIONS = {
    "1": {"mach": 3.003, "re_d": 1.008e6, "xi_table2_mm": 476.2},
    "2.25": {"mach": 2.994, "re_d": 2.253e6, "xi_table2_mm": 476.0},
}
BANDS = ((1.5, 5.0), (8.0, 14.0))
SAMPLE_COLUMNS = ("x_minus_xi_mm", "y_mm", "u_over_u1", "v_over_u1", "w_over_u1",
                  "uu_over_u1_sq", "vv_over_u1_sq", "ww_over_u1_sq", "uv_over_u1_sq")
ZONE = re.compile(r'^ZONE T = "Probe Station (?P<station>[\d.]+), x - x_i = [-\d.]+ mm, Nominally x = (?P<x>[\d.]+) in"$')

def profiles(archive, re_d):
    path = PurePosixPath(f"HMVE2_PIVprofiles/axi/PIVprofiles_M3.0_a16_l0_Re{re_d}.dat")
    text = archive.read(str(path)).decode("utf-8-sig")
    header, *sections = text.split("\nZONE")
    variables = re.findall('"([^"]+)"', header)
    if len(variables) != len(SAMPLE_COLUMNS) or variables[:2] != ["(x - x<sub>i</sub>)", "y"]:
        raise ValueError(f"{path}: unexpected coordinate/field schema")
    out = {}
    for section in sections:
        headline, body = section.strip().split("\n", 1)
        match = ZONE.fullmatch("ZONE" + " " + headline)
        if not match:
            raise ValueError(f"{path}: unrecognized probe station")
        x_in = float(match["x"])
        lines = body.splitlines()
        if lines[-1].startswith("VARIABLES"):
            if lines.pop() != header.strip():
                raise ValueError(f"{path}: repeated VARIABLES header differs")
        data = np.loadtxt(StringIO("\n".join(lines)))
        if (x_in in out or data.ndim != 2 or data.shape[1] != len(SAMPLE_COLUMNS)
                or not np.isfinite(data).all() or not np.all(np.diff(data[:, 1]) > 0)
                or not np.all(data[:, 0] == data[0, 0])):
            raise ValueError(f"{path}: invalid or repeated profile at x={x_in} in")
        out[x_in] = (float(match["station"]), data)
    if len(out) != 21:
        raise ValueError(f"{path}: expected 21 matched nominal stations")
    return out

def run(directory, out):
    with ZipFile(directory / "HMVE2_PIVprofiles.zip") as archive:
        cases = {re_d: profiles(archive, re_d) for re_d in CONDITIONS}
    a, b = cases.values()
    if a.keys() != b.keys():
        raise ValueError("HMVE station sets differ")
    rows, support = [], []
    for x in sorted(a):
        station, low = a[x]
        station_high, high = b[x]
        if station != station_high:
            raise ValueError(f"HMVE probe identity mismatch at {x} in")
        support.append(dict(nominal_x_in=x, probe_station=station,
                            low_x_minus_xi_mm=float(low[0, 0]), high_x_minus_xi_mm=float(high[0, 0]),
                            low_n=len(low), high_n=len(high),
                            low_first_y_mm=float(low[0, 1]), high_first_y_mm=float(high[0, 1]),
                            low_last_y_mm=float(low[-1, 1]), high_last_y_mm=float(high[-1, 1]),
                            low_median_spacing_mm=float(median(np.diff(low[:, 1]))),
                            high_median_spacing_mm=float(median(np.diff(high[:, 1])))))
        for lo, hi in BANDS:
            for label, data in (("low", low), ("high", high)):
                n = np.count_nonzero((data[:, 1] >= lo) & (data[:, 1] <= hi))
                if not (data[0, 1] <= lo < hi <= data[-1, 1] and n >= 3):
                    raise ValueError(f"HMVE {label} x={x} in lacks support for [{lo}, {hi}] mm")
            low_mean = band_mean(low[:, 1:3], lo, hi)
            high_mean = band_mean(high[:, 1:3], lo, hi)
            rows.append(dict(nominal_x_in=x, probe_station=station, y_lo_mm=lo, y_hi_mm=hi,
                             low_re_band_mean=low_mean, high_re_band_mean=high_mean,
                             low_minus_high=low_mean-high_mean))
    sample_count = {r: sum(len(p) for _, p in stations.values()) for r, stations in cases.items()}
    summary = dict(mach_nominal=3.0, cone_angle_deg=16, conditions_from_tm_table1_and_2=CONDITIONS,
                   probe_stations=len(support), sample_counts=sample_count, bands_mm=BANDS,
                   same_archived_x_minus_xi_at_all_stations=all(
                       r["low_x_minus_xi_mm"] == r["high_x_minus_xi_mm"] for r in support),
                   max_abs_changes=[max((r for r in rows if (r["y_lo_mm"], r["y_hi_mm"]) == band),
                                        key=lambda r: abs(r["low_minus_high"])) for band in BANDS],
                   matching_rans=None, experiment_cf_curve=None)
    csv_write(out / "band_means.csv", rows)
    csv_write(out / "probe_support.csv", support)
    json_write(out / "summary.json", summary)
    return summary, rows, cases

