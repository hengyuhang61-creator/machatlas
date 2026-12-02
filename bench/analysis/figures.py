"""Static research figures rendered headlessly on Windows and Linux."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE, GRAY = "#205c93", "#a84a1b", "#34424f"
COLORS = {"SA": BLUE, "SST": ORANGE, "SST-Vm": ORANGE}

def save(fig, path):
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)

def m205(out, summary, rows, walls):
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4), layout="constrained")
    fig.suptitle("Mach 2.05 | 3 mm ramp · Stanford PIV and SU2 exports", weight="bold")
    for model, wall in walls.items():
        color = COLORS[model]
        data = [r for r in rows if r["model"] == model]
        x = [r["x_mm"] for r in data]
        axes[0].plot(x, [r["mae_u"] for r in data], "o-", color=color, label=model + " · MAE")
        axes[0].plot(x, [abs(r["bias_u"]) for r in data], ".--", color=color, label=model + " · |bias|")
        xw, cf, cp = np.asarray(wall).T
        axes[1].plot(xw, cp, color=color, label=model)
        axes[2].plot(xw, 1000 * cf, color=color, label=model)
        for key in ("sep_mm", "reat_mm"):
            axes[2].plot(summary["wall"][model][key], 0, "o", color=color, ms=4)
    for vote in summary["station_preferences"]:
        if vote["mae"] != vote["abs_bias"]:
            axes[0].axvspan(vote["x_mm"]-1.2, vote["x_mm"]+1.2, color="#ece6da", zorder=0)
    axes[0].set(title="Same PIV samples, different rankings", ylabel="U error / 532 m/s", xlabel="Station x [mm]")
    axes[1].set(title="Bottom-wall pressure · RANS", ylabel="Cp", xlim=(20, 65), ylim=(-0.03, 0.50), xlabel="x [mm]")
    axes[2].set(title="Bottom-wall zero crossings · RANS", ylabel="1,000 × Cf,x", xlim=(20, 65), ylim=(-3, 5), xlabel="x [mm]")
    axes[2].axhline(0, color=GRAY, lw=0.8)
    for ax in axes:
        ax.legend(frameon=False, fontsize="small")
        ax.grid(alpha=0.18)
    save(fig, out / "m205.png")

def m25(out, summary, scan, metrics, exp, models):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
    fig.suptitle("Mach 2.5 | 16° axisymmetric cone · measured and computed observables", weight="bold")
    panel = [r for r in scan if r["station"] == 482.60 and r["solver"] == "FUN3D" and r["width"] == 3.0]
    a = np.array([r["y_a"] for r in panel])
    for key, model in (("b_sa", "SA"), ("b_st", "SST-Vm")):
        axes[0].plot(a, [abs(r[key]) for r in panel], color=COLORS[model], label=model)
    axes[0].set(title="FUN3D · x = 482.60 mm", xlabel="Lower edge of 3 mm band [mm]", ylabel="Absolute band-mean U bias / Uref")
    axes[0].legend(frameon=False)
    axes[1].plot(exp[:, 0], exp[:, 1], ".", color=GRAY, label="Pressure taps")
    for (model, solver), rows in models.items():
        x, p, _ = np.asarray(rows).T
        style = {"FUN3D": "-", "Wind-US": "--", "VULCAN": ":"}[solver]
        axes[1].plot(x, p, style, color=COLORS[model], label=model if solver == "FUN3D" else None)
    axes[1].set(title="Wall pressure · three solvers per model", xlim=(451, 523), xlabel="x [mm]", ylabel="p / pref")
    axes[1].legend(frameon=False, fontsize="small")
    for index, solver in enumerate(("FUN3D", "Wind-US", "VULCAN")):
        for row in (m for m in metrics if m["solver"] == solver):
            model = row["model"]
            axes[2].scatter(row["cf_length_mm"], index + (-0.11 if model == "SA" else 0.11),
                            color=COLORS[model], label=model if index == 0 else None)
    axes[2].axvline(summary["reference"]["oil_flow_reported_length_mm"], color=GRAY, ls="--", label="Oil-flow extent")
    axes[2].set(title="Length inferred from Cf,x = 0", xlabel="Separated extent [mm]", xlim=(6, 28),
                yticks=[0, 1, 2], yticklabels=["FUN3D", "Wind-US", "VULCAN"], ylim=(-0.4, 2.5))
    axes[2].legend(frameon=False, fontsize="small", loc="upper left")
    for ax in axes:
        ax.grid(alpha=0.18)
    save(fig, out / "m25.png")

def hmve(out, summary, rows, cases):
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4), layout="constrained")
    fig.suptitle("Mach 3 | HMVE 16° axisymmetric case · PIV only", weight="bold")
    for (lo, hi), color in zip(summary["bands_mm"], (BLUE, ORANGE)):
        part = [r for r in rows if r["y_lo_mm"] == lo]
        axes[0].plot([r["nominal_x_in"] * 25.4 for r in part], [r["low_minus_high"] for r in part],
                     "o-", color=color, ms=4, label=f"y = {lo:g}–{hi:g} mm")
    axes[0].axhline(0, color=GRAY, lw=0.8)
    axes[0].set(title="Band means at matched probe stations", xlabel="Nominal probe x [mm]",
                ylabel="Low minus high Re · mean U / U₁")
    axes[0].legend(frameon=False, fontsize="small")
    example = summary["max_abs_changes"][0]["nominal_x_in"]
    for (re_d, stations), color in zip(cases.items(), (BLUE, ORANGE)):
        _, p = stations[example]
        axes[1].plot(p[:, 2], p[:, 1], color=color, label=f"Reᴅ = {re_d} million (nominal)")
    axes[1].axhspan(1.5, 5, color=BLUE, alpha=0.12)
    axes[1].set(title=f"Probe x = {example*25.4:.1f} mm", xlabel="Published U / U₁", ylabel="Wall-normal y [mm]")
    axes[1].legend(frameon=False, fontsize="small")
    for ax in axes:
        ax.grid(alpha=0.18)
    save(fig, out / "hmve.png")

