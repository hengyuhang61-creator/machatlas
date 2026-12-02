"""A08 archive readers, band operator, and comparison, adapted for portable inputs."""
from __future__ import annotations
import io
import re
import zipfile
import numpy as np

# --- frozen inputs -----------------------------------------------------------
STATIONS = [469.90, 476.25, 482.60, 488.95, 495.30, 508.00, 520.70, 533.40, 546.10, 558.80]
XREF = 469.90
SOLVERS = ["FUN3D", "Wind-US", "VULCAN"]
MODELS = ["SA", "SST-Vm"]
# Admissible-band rule (pre-registered before the scan): model+PIV support,
# width >= 2 mm, at least 3 PIV knots inside, both endpoints inside y range.
Y_LO, Y_HI = 0.5, 20.0
MIN_WIDTH = 2.0
MIN_PIV_KNOTS = 3
A_GRID = tuple(float(v) for v in np.arange(1.0, 14.01, 0.25))
WIDTHS = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0)
A05_BANDS = {"near_main": (1.5, 5.0), "outer_main": (12.0, 18.0)}

def zones_of(text):
    out = {}
    for sec in re.split(r"(?im)^\s*zone\s+", text)[1:]:
        title = re.search(r'T\s*=\s*"([^"]+)"', sec.splitlines()[0], re.I).group(1)
        rows = [list(map(float, ln.split())) for ln in sec.splitlines()[1:]
                if re.match(r"^\s*[+-]?\d", ln)]
        arr = np.asarray(rows, float)
        assert arr.ndim == 2 and arr.shape[1] == 3 and np.isfinite(arr).all()
        assert np.all(np.diff(arr[:, 0]) > 0), ("non-monotone y", title)
        out[title] = arr
    return out

def read_model_zip(path, model):
    # The input lock checks archive size and SHA before this reader runs.
    prof = {}
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        dats = [m for m in z.namelist() if m.endswith(".dat")]
        assert len(dats) == 10, len(dats)
        for m in dats:
            tok = re.findall(r"_x_(\d+p\d+)", m)
            assert len(tok) == 1, m
            x = float(tok[0].replace("p", "."))
            assert x in STATIONS, (x, m)
            content = z.read(m).decode("utf-8-sig")
            if not content.startswith('VARIABLES = "y [mm]","u / u<sub>ref</sub>",'):
                raise ValueError(f"{m}: unexpected radial or velocity units")
            zz = zones_of(content)
            if set(zz) != {f"{model}, {s}" for s in SOLVERS}:
                raise ValueError(f"{m}: unexpected model/solver zones {list(zz)}")
            for s in SOLVERS:
                prof[(s, x)] = zz[f"{model}, {s}"]
    for s in SOLVERS:
        assert sorted(x for (ss, x) in prof if ss == s) == STATIONS
    return prof

def piv_name(x):
    return "exp_radial_profiles_x_" + f"{x:.2f}".replace(".", "p") + ".dat"

def read_piv(archive, x):
    member = "exp_radial_profiles/" + piv_name(x)
    content = archive.read(member).decode("utf-8-sig")
    if not content.startswith('VARIABLES = "y [mm]","u / u<sub>ref</sub>",'):
        raise ValueError(f"{member}: unexpected radial or velocity units")
    p = np.loadtxt(io.StringIO(content), skiprows=2)
    assert p.ndim == 2 and p.shape[1] == 3 and np.isfinite(p).all()
    assert np.all(np.diff(p[:, 0]) > 0)
    return p

# --- band operator: piecewise-linear integral with interpolated endpoints ----
def band_mean(prof, a, b, col=1):
    y = prof[:, 0]; v = prof[:, col]
    assert prof[0, 0] <= a and b <= prof[-1, 0], ("band outside support", a, b)
    mid = (y > a) & (y < b)
    yy = np.concatenate(([a], y[mid], [b]))
    vv = np.concatenate(([np.interp(a, y, v)], v[mid], [np.interp(b, y, v)]))
    return float(np.trapezoid(vv, yy) / (b - a))

def admissible(a, b, piv, sa_p, st_p, subsample=1):
    if b - a < MIN_WIDTH - 1e-12 or a < Y_LO - 1e-12 or b > Y_HI + 1e-12:
        return False
    knots = piv[::subsample, 0]
    n = int(np.sum((knots >= a) & (knots <= b)))
    if n < MIN_PIV_KNOTS:
        return False
    for p in (piv, sa_p, st_p):
        if not (p[0, 0] <= a and b <= p[-1, 0]):
            return False
    return True

def cell(solver, x, a, b, prof, piv, subsample=1):
    """All band metrics for one (solver, station, band).

    piv is a dict {station: array}. The reference bias B_ref is taken against
    the PIV profile at XREF, exactly as in A02-A05 (D = u_ref - u(x)).
    """
    pv = piv[x][::subsample]
    pv_ref = piv[XREF][::subsample]
    sa_x = prof["SA"][(solver, x)]; st_x = prof["SST-Vm"][(solver, x)]
    sa_r = prof["SA"][(solver, XREF)]; st_r = prof["SST-Vm"][(solver, XREF)]
    b_sa = band_mean(sa_x, a, b) - band_mean(pv, a, b)
    b_st = band_mean(st_x, a, b) - band_mean(pv, a, b)
    br_sa = band_mean(sa_r, a, b) - band_mean(pv_ref, a, b)  # PIV at reference station
    br_st = band_mean(st_r, a, b) - band_mean(pv_ref, a, b)
    d_sa = br_sa - b_sa; d_st = br_st - b_st
    C_full = d_sa - d_st
    # PIV-free route: pure model difference, evaluated at ref and x
    C_free = (band_mean(sa_r, a, b) - band_mean(st_r, a, b)) - \
             (band_mean(sa_x, a, b) - band_mean(st_x, a, b))
    # exact algebra predicate (attack test): preference by |B| for a band
    dbar = b_sa - b_st           # = <u_SA-u_SST>_x  (PIV cancels)
    gsum = b_st + b_sa           # sum of the two biases in this band
    pref_B = "SST-Vm" if abs(b_st) < abs(b_sa) else "SA"
    pref_B_pred = "SST-Vm" if dbar * gsum > 0 else "SA"
    pref_dD = "SST-Vm" if abs(d_st) < abs(d_sa) else "SA"
    return dict(b_sa=b_sa, b_st=b_st, d_sa=d_sa, d_st=d_st, C_full=C_full,
                C_free=C_free, pref_B=pref_B, pref_dD=pref_dD,
                algebra_exact=(pref_B == pref_B_pred), dbar=dbar, gsum=gsum)

