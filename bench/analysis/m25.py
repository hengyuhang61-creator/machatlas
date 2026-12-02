"""M25 axisymmetric 16-degree case: radial windows, pressure and Cf."""
from collections import Counter, defaultdict
import math
from statistics import median
from zipfile import ZipFile

import numpy as np

from . import a07_wall as wall
from . import a08_bands as bands
from .io import csv_write, json_write

def models_and_piv(directory):
    models = {
        "SA": bands.read_model_zip(directory / "sa_radial_profiles.zip", "SA"),
        "SST-Vm": bands.read_model_zip(directory / "sstv_m_radial_profiles.zip", "SST-Vm"),
    }
    with ZipFile(directory / "exp_radial_profiles.zip") as archive:
        piv = {x: bands.read_piv(archive, x) for x in bands.STATIONS}
    return models, piv

def prefer(sa, sst):
    if math.isclose(sa, sst, abs_tol=1e-12, rel_tol=0.0):
        return "tie"
    return "SA" if sa < sst else "SST-Vm"

def window_scan(models, piv):
    scan = []
    groups = defaultdict(list)
    votes = defaultdict(dict)
    for x in bands.STATIONS:
        if x == bands.XREF:
            continue
        for solver in bands.SOLVERS:
            sa = models["SA"][(solver, x)]
            sst = models["SST-Vm"][(solver, x)]
            ref_profiles = (piv[bands.XREF], models["SA"][(solver, bands.XREF)],
                            models["SST-Vm"][(solver, bands.XREF)])
            for a in bands.A_GRID:
                for width in bands.WIDTHS:
                    b = a + width
                    if not bands.admissible(a, b, piv[x], sa, sst):
                        continue
                    if any(a < p[0, 0] or b > p[-1, 0] for p in ref_profiles):
                        continue
                    value = bands.cell(solver, x, a, b, models, piv)
                    obs = piv[x][(piv[x][:, 0] >= a) & (piv[x][:, 0] <= b)]
                    dsa = np.interp(obs[:, 0], sa[:, 0], sa[:, 1]) - obs[:, 1]
                    dst = np.interp(obs[:, 0], sst[:, 0], sst[:, 1]) - obs[:, 1]
                    maesa, maest = float(np.mean(np.abs(dsa))), float(np.mean(np.abs(dst)))
                    bias_sa, bias_st = float(np.mean(dsa)), float(np.mean(dst))
                    row = dict(station=x, solver=solver, y_a=a, y_b=b, width=width,
                               n_piv=len(obs), **value,
                               mae_sa=maesa, mae_sstvm=maest,
                               knot_bias_sa=bias_sa, knot_bias_sstvm=bias_st,
                               pref_knot_mae=prefer(maesa, maest),
                               pref_knot_abs_bias=prefer(abs(bias_sa), abs(bias_st)))
                    scan.append(row)
                    groups[(x, solver)].append(row)
                    votes[(x, a, b)][solver] = value["pref_B"]
    per_group = []
    for (x, solver), rows in groups.items():
        c = Counter(r["pref_B"] for r in rows)
        per_group.append(dict(station=x, solver=solver, windows=len(rows),
                              sa=c["SA"], sstvm=c["SST-Vm"],
                              width_3mm_flip=len({r["pref_B"] for r in rows if r["width"] == 3}) > 1))
    agreement = [
        dict(station=x, y_a=a, y_b=b, **prefs, unanimous=len(set(prefs.values())) == 1)
        for (x, a, b), prefs in votes.items() if len(prefs) == len(bands.SOLVERS)
    ]
    return scan, per_group, agreement

def walls(directory):
    exp_path = directory / "exp_wall_pressure.dat"
    text = exp_path.read_text(encoding="utf-8")
    if not text.startswith('VARIABLES = "x [mm]","p / p<sub>ref</sub>"'):
        raise ValueError("M25 experiment wall pressure units do not match manifest")
    exp = np.loadtxt(exp_path, skiprows=2)
    observed = [(x, pressure, None) for x, pressure in exp]
    model_rows = {}
    raw_counts = {}
    for model, name in (("SA", "sa_wall_pressure.dat"), ("SST-Vm", "sstv_m_wall_pressure.dat")):
        path = directory / name
        if not path.read_text(encoding="utf-8").startswith(
                'VARIABLES = "x [mm]","p / p<sub>ref</sub>","C<sub>f,x</sub>"'):
            raise ValueError(f"{name}: unexpected pressure/Cf schema")
        zones = {zone["name"]: zone["rows"] for zone in wall.parse_zones(path)}
        if set(zones) != {f"{model}, {s}" for s in bands.SOLVERS}:
            raise ValueError(f"{name}: unexpected wall model or solver labels")
        for solver in bands.SOLVERS:
            raw_rows = zones[f"{model}, {solver}"]
            # VULCAN/SA repeats seven identical block-join rows.
            rows = list(dict.fromkeys(raw_rows))
            array = np.asarray(rows)
            if not np.isfinite(array).all() or not np.all(np.diff(array[:, 0]) > 0):
                raise ValueError(f"{name}, {solver}: invalid wall coordinates or fields")
            model_rows[(model, solver)] = rows
            raw_counts[(model, solver)] = len(raw_rows)

    lo = max(r[0][0] for r in model_rows.values())
    hi = min(r[-1][0] for r in model_rows.values())
    common = exp[(exp[:, 0] >= lo) & (exp[:, 0] <= hi)]
    interaction = (common[:, 0] >= 473) & (common[:, 0] <= 501)
    metrics = []
    for (model, solver), rows in model_rows.items():
        x, p, _ = np.asarray(rows).T
        error = np.interp(common[:, 0], x, p) - common[:, 1]
        onset, _, _, _ = wall.pressure_onset(rows)
        peak_x, peak = wall.peak_pressure(rows)
        sep, reat = wall.sep_from_cf(rows)
        paper_l = wall.PAPER_SEP[(model, solver)][2]
        oil_l = wall.PAPER_EXP_SEP[2]
        metrics.append(dict(model=model, solver=solver, n_wall=len(rows), n_wall_raw=raw_counts[(model, solver)], x_min_mm=float(x[0]),
                            x_max_mm=float(x[-1]), n_common_pressure_taps=len(common),
                            pressure_rmse=float(np.sqrt(np.mean(error**2))),
                            pressure_signed_bias=float(np.mean(error)),
                            pressure_interaction_rmse=float(np.sqrt(np.mean(error[interaction]**2))),
                            onset_native_5pct_mm=onset, peak_native_mm=peak_x, peak_native_p_over_pref=peak,
                            cf_sep_mm=sep, cf_reat_mm=reat, cf_length_mm=reat-sep,
                            paper_model_length_mm=paper_l, cf_minus_paper_length_mm=reat-sep-paper_l,
                            cf_minus_oil_length_mm=reat-sep-oil_l))
    onset, _, _, _ = wall.pressure_onset(observed)
    peak_x, peak = wall.peak_pressure(observed)
    reference = dict(pressure_taps=len(exp), n_common_pressure_taps=len(common),
                     pressure_tap_support_mm=[float(common[0, 0]), float(common[-1, 0])],
                     pressure_interaction_range_mm=[473, 501], n_interaction=int(np.count_nonzero(interaction)),
                     pressure_onset_5pct_mm=float(onset),
                     pressure_peak_x_mm=float(peak_x), pressure_peak_p_over_pref=float(peak),
                     oil_flow_sep_mm=wall.PAPER_EXP_SEP[0], oil_flow_reat_mm=wall.PAPER_EXP_SEP[1],
                     oil_flow_reported_length_mm=wall.PAPER_EXP_SEP[2],
                     experiment_cf_curve=None)
    return metrics, reference, exp, model_rows

def choose_examples(models, piv, scan):
    # Published A05 bands, held fixed before comparing them here.
    fixed = []
    for x in (476.25, 482.60, 488.95):
        for solver in bands.SOLVERS:
            for name, (a, b) in bands.A05_BANDS.items():
                fixed.append(dict(station=x, solver=solver, band=name, y_a=a, y_b=b,
                                  **bands.cell(solver, x, a, b, models, piv)))
    reversal = [r for r in scan if r["station"] == 482.60 and r["solver"] == "FUN3D"
                and r["width"] == 3 and r["y_a"] in (1.5, 12.0)]
    return fixed, reversal

def run(directory, out):
    models, piv = models_and_piv(directory)
    scan, groups, agreement = window_scan(models, piv)
    fixed, reversal = choose_examples(models, piv, scan)
    wall_rows, reference, raw_exp, raw_models = walls(directory)
    result = dict(
        windows=len(scan), groups=len(groups), wins_abs_integrated_bias=dict(Counter(r["pref_B"] for r in scan)),
        groups_with_width_3mm_flip=sum(g["width_3mm_flip"] for g in groups),
        matched_three_solver_windows=len(agreement),
        unanimous_three_solver_windows=sum(g["unanimous"] for g in agreement),
        integrated_bias_vs_deficit_disagreements=sum(r["pref_B"] != r["pref_dD"] for r in scan),
        knot_mae_vs_abs_bias_disagreements=sum(r["pref_knot_mae"] != r["pref_knot_abs_bias"] for r in scan),
        max_piv_null_residual=max(abs(r["C_full"] - r["C_free"]) for r in scan),
        example_fixed_width_3mm=reversal, reference=reference,
        piv_support=[dict(station=x, n=len(p), first_y_mm=float(p[0, 0]),
                          last_y_mm=float(p[-1, 0]), median_dy_mm=float(median(np.diff(p[:, 0]))))
                     for x, p in piv.items()],
    )
    for name, rows in (("windows", scan), ("window_preferences", groups),
                       ("solver_agreement", agreement), ("fixed_bands", fixed), ("wall_metrics", wall_rows)):
        csv_write(out / (name + ".csv"), rows)
    json_write(out / "summary.json", result)
    return result, scan, wall_rows, raw_exp, raw_models

