# SWBLI Physics Bench

**Moving the same 3 mm evaluation band changes the model ranking.** At the Mach 2.5 cone's FUN3D station at x = 482.60 mm, SST-Vm has the lower absolute band-mean velocity bias over y = 1.5–4.5 mm (0.05982 vs 0.09633). SA leads over y = 12–15 mm (0.00740 vs 0.00796). These are errors in published, normalized velocity columns. The outer-band margin is small and the archive supplies no paired uncertainty estimate for the ranking.

![Mach 2.5 radial-window reversal, wall-pressure comparison, and Cf-derived separated extent](results/m25/m25.png)

SWBLI Physics Bench reproduces the analysis of shock-wave/boundary-layer interaction data at declared coordinates, support and physical definitions. The numerical results describe published measurement and CFD exports. The repository replays post-processing, with native grids, convergence and solver execution outside the replay scope.

| Case | Data and results |
|---|---|
| **M205** | Mach 2.05, 3 mm ceiling ramp, Stanford PIV and SU2 SA/SST exports. Six documented stations yield 202 matched points and ten yield 348 per model. MAE and absolute signed bias give different rankings at four of ten stations. [Figure](results/m205/m205.png) · [Station table](results/m205/station_metrics.csv) |
| **M25** | Mach 2.5, 16° axisymmetric cone, NASA PIV, wall-pressure taps and TMR SA/SST-Vm from FUN3D, Wind-US and VULCAN. Replays 8,208 radial windows, 46 pressure taps on common support, and model Cf zero crossings against reported oil-flow extent. [Window results](results/m25/summary.json) · [Wall metrics](results/m25/wall_metrics.csv) |
| **HMVE** | Mach 3, 16° cone, NASA PIV at two nominal diameter Reynolds numbers, 1.0 and 2.25 million. Compares 21 matched probe stations on fixed radial bands. This case measures sensitivity between two experiments. [Figure](results/hmve/hmve.png) · [Band means](results/hmve/band_means.csv) |

## Reproduce locally

Use **Python 3.13** from the checkout directory. Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m analysis fetch all
.\.venv\Scripts\python -m analysis run m25
.\.venv\Scripts\python -m analysis run all
.\.venv\Scripts\python -m unittest discover -s tests -v
```

Linux shell:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m analysis fetch all
.venv/bin/python -m analysis run all
.venv/bin/python -m unittest discover -s tests -v
```

`fetch` has network access and verifies all downloads against a [pinned input manifest](sources/inputs.json). It retrieves about 13 MB from the original hosts and caches it under `sources/local/inputs/`. Once dependencies and inputs are present, `run` is offline. Run a single case with `run m205`, `run m25` or `run hmve`. Use `--inputs PATH` for an alternate cache and `--out PATH` for the output root. By default, results are written under `results/local/replay/<case>/` with a JSON receipt containing the command, runtime versions and hashes of the code, inputs and outputs. Windows replay was verified in a fresh environment. GitHub Actions runs the replay workflow on Windows and Linux.

- [Case conditions, units and data rights](cases/README.md)
- [Physics experiments and failed hypotheses](reports/PHYSICS_EXPERIMENTS.md)
- [Literature and data audit](reports/LITERATURE_AND_DATA_AUDIT.md) · [Paper index](papers/PAPER_EVIDENCE_INDEX.csv)
- [Related repository audit](reports/GITHUB_COMPARISON.md)

Prerelease `v0.1.0rc1`. Project code is [MIT licensed](LICENSE). Upstream documents and experimental archives are kept outside the source bundle. See the source manifest and case notes for attribution and retrieval.
