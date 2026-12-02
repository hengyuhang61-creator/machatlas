"""A07 wall-pressure and skin-friction metrics with paper comparison values."""
import re

PAPER_SEP = {
    ("SA", "FUN3D"):   (477.8, 491.9, 14.0),
    ("SA", "Wind-US"): (477.3, 492.1, 14.9),
    ("SA", "VULCAN"):  (478.0, 492.1, 14.0),
    ("SST-Vm", "FUN3D"):   (470.7, 491.8, 21.1),
    ("SST-Vm", "Wind-US"): (468.1, 492.2, 24.2),
    ("SST-Vm", "VULCAN"):  (469.5, 491.7, 22.1),
}
PAPER_EXP_SEP = (479.6, 488.4, 8.9)  # oil-flow visualization, both tables


def parse_zones(path):
    """Parse Tecplot-style ASCII: VARIABLES header, repeated ZONE T= blocks."""
    txt = path.read_text(encoding="utf-8").replace("<sub>", "").replace("</sub>", "")
    zones = []
    cur = None
    for line in txt.splitlines():
        s = line.strip()
        if not s:
            continue
        m = re.match(r'ZONE\s+T\s*=\s*"([^"]+)"', s)
        if m:
            cur = {"name": m.group(1), "rows": []}
            zones.append(cur)
            continue
        if s.upper().startswith("VARIABLES") or cur is None:
            continue
        parts = s.replace(",", " ").split()
        if len(parts) < 3:
            continue
        try:
            x, p, cf = float(parts[0]), float(parts[1]), float(parts[2])
        except ValueError:
            continue
        cur["rows"].append((x, p, cf))
    return zones

def model_of(zone_name):
    return "SA" if zone_name.upper().startswith("SA") else "SST-Vm"

def solver_of(zone_name):
    n = zone_name.upper()
    if "FUN3D" in n: return "FUN3D"
    if "WIND-US" in n or "WIND" in n: return "Wind-US"
    if "VULCAN" in n: return "VULCAN"
    return "UNKNOWN"

def pressure_onset(rows, frac=0.05):
    """First x where p/p_ref exceeds upstream plateau + frac*(peak-plateau).
    Plateau = mean of first 5% of samples; peak = global max p/p_ref.
    """
    if len(rows) < 20:
        return None
    xs = [r[0] for r in rows]; ps = [r[1] for r in rows]
    n0 = max(5, len(rows)//20)
    plateau = sum(ps[:n0]) / n0
    peak = max(ps)
    thr = plateau + frac * (peak - plateau)
    for (x, p, cf) in rows:
        if p >= thr:
            return x, plateau, peak, thr
    return None

def peak_pressure(rows):
    xr, pr, cr = max(rows, key=lambda r: r[1])
    return xr, pr

def sep_from_cf(rows):
    """Separation = first Cf<0 crossing; reattachment = next Cf>=0 crossing.
    Uses linear interpolation between adjacent samples for sub-interval x.
    """
    seq = [(r[0], r[2]) for r in rows]
    sep = None; reat = None
    for i in range(1, len(seq)):
        x0, c0 = seq[i-1]; x1, c1 = seq[i]
        if sep is None and c0 >= 0 and c1 < 0:
            sep = x0 + (x1-x0) * (0 - c0) / (c1 - c0)
        elif sep is not None and reat is None and c0 < 0 and c1 >= 0:
            reat = x0 + (x1-x0) * (0 - c0) / (c1 - c0)
            break
    return sep, reat

