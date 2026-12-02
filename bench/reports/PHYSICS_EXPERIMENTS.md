# Offline physics experiments

## H1 · Model ranking depends on the evaluation definition

A universal ranking on these archives is falsified. For M205, residuals are computed on common (x, y) nodes after rounding y to 0.0001 mm. Error scales use 532 m/s to match the export analysis. For M25, the signed window bias B is the piecewise-linear radial integral of (model − PIV) divided by the band width. The deficit error ΔD subtracts the local bias from the corresponding reference-station bias at x = 469.90 mm. Each band is supported by both model profiles and both PIV profiles used for that difference. Each local window contains at least three PIV nodes. Area weighting is uniform in radial distance and applies to the published axial-velocity column. Pointwise MAE and absolute pointwise mean bias are also compared at the same PIV nodes, with model interpolation confined to support.

| Case and support | Metric | SA | SST family | Lower error |
|---|---|---:|---:|---|
| M205, x = 10 mm, 57 matching samples | MAE / U∞ | 0.05919 | 0.04819 (SST) | SST |
| Same M205 samples | Absolute mean bias / U∞ | 0.03490 | 0.03816 (SST) | SA |
| M25, FUN3D, x = 482.60 mm, y = 1.5–4.5 mm, 12 knots | Absolute band-mean bias | 0.09633 | 0.05982 (SST-Vm) | SST-Vm |
| Same M25 station, y = 12–15 mm, 12 knots | Absolute band-mean bias | 0.00740 | 0.00796 (SST-Vm) | SA |
| M25, Wind-US, x = 488.95 mm, y = 1.25–5.25 mm, 16 common PIV knots | Pointwise MAE | 0.03486 | 0.04577 (SST-Vm) | SA |
| Same M25 knots | Absolute mean bias | 0.03341 | 0.02577 (SST-Vm) | SST-Vm |

M205 retains the SST lead by pooled U MAE on both selections (six stations 0.107263 / 0.101615, ten stations 0.093952 / 0.087436, SA then SST). At x = 10, 20, 50 and 60 mm, MAE and absolute mean bias yield different rankings. Mean bias can cancel residuals of opposite signs.

M25 regenerates 8,208 windows in 27 station–solver cells. SST-Vm leads by absolute integrated bias in 6,516, SA in 1,692. Within the 3 mm band-width subset, 26/27 cells show a ranking change as the band moves. Across 2,736 station–window combinations, the three solver choices agree in 2,359 (86.2%). The absolute B vs absolute ΔD ranking differs in 4,212 windows. Pointwise MAE vs absolute pointwise bias differs in 447 windows. Windows overlap in space, reuse source profiles and support descriptive counts.

Using 46 common experimental pressure taps gives p/pref RMSE of 0.1004–0.1093 (SA) and 0.0637–0.0848 (SST-Vm). SST-Vm also has lower RMSE across the nine taps in x = 473–501 mm for each solver. At a native 5% rise threshold, SA is downstream of the observed onset and SST-Vm upstream. Only 46 of 49 pressure taps are eligible because the SST-Vm/VULCAN export ends at 584.01 mm. SA/VULCAN contains seven byte-identical numerical rows at block joins, consolidated before interpolation. For the separated extent, the six Cf curves instead favor SA against the oil-flow extent. Cf lengths are 14.04–14.98 mm (SA) and 22.72–25.00 mm (SST-Vm), against the paper's 8.9 mm oil-flow extent. FUN3D differs from the paper's tabulated length by +0.98 mm for SA and +3.90 mm for SST-Vm. The archived model fields and published extraction/configuration could differ. [Pressure and Cf figures](../results/m25/m25.png) · [Wall metrics](../results/m25/wall_metrics.csv) · [Friedlander paper, Tables 8–9](https://ntrs.nasa.gov/citations/20240014430).

## H2 · PIV access to the near-wall flow

Finite-height observables survive the support checks. In M205 the selected floor profiles start at y = 0.25 mm with 0.50 mm vector spacing after extraction. At x = 40 mm, PIV/SA/SST U at y = 0.25 mm is +92.03/+75.78/−11.03 m/s. The SST export first returns to positive U by the 0.50 mm model node. At x = 30 mm, PIV U at y = 0.25 mm is 6.75 m/s versus 346.62 (SA) and 311.98 (SST). In the full PIV extract, the lowest valid vector at each distinct rounded x in 20–60 mm, restricted to y ≤ 0.35 mm, crosses U = 0 near 31.01 and 33.91 mm. There are 24 negative distinct x columns in this selection. The profile-dependent sampling height, PIV interrogation footprint, particle response and uncertainty prevent identifying these zero crossings with the wall-shear separation and reattachment points. The computed reversed-layer size is a model diagnostic.

In M25, the ten archived first radial points are 0.646–1.385 mm above the wall and the radial spacing is about 0.246 mm. Reising describes the optical access and near-wall loss of valid vectors, including a nominal 1 mm limitation. Measured velocity gradients require additional wall information to determine Cf. The experimental separation markers for M25 come from surface oil flow. [M205 summary](../results/m205/summary.json) · [M25 archive and support](../results/m25/summary.json) · [Reising measurement comparison](https://ntrs.nasa.gov/citations/20240014435).

## H3 · Model and observable identity

Reynolds and Favre means satisfy Ũ − Ū = overline(ρ′u′)/ρ̄. The signed contrast ΔD_SA − ΔD_SST‑Vm cancels the common PIV term at both stations, agreeing with the model-only contrast to 2.78 × 10⁻¹⁷. Rankings using absolute errors still depend on the experimental velocity column. TMR's SST‑Vm archive designation differs from Friedlander's SST‑V terminology, with the exact run identity unresolved. The M205 SST designation is local to the SU2 export. Pressure taps, Cf zeros, oil-flow endpoints and finite-height PIV U have distinct acquisition and reduction methods. [Case definitions](../cases/README.md) · [TMR model equations](https://tmbwg.github.io/turbmodels/sst.html).

## H4 · A diagnostic repeated across cases

The same mathematical sensitivity recurs. Hold support fixed and substitute the absolute mean signed error for the mean absolute error. At least one model ordering changes in each dataset. The counterexamples above exhibit both directions. This is evidence that the aggregation choice matters in both configurations. The contributing residual profiles, geometry, closure implementation, uncertainty and sampling differ by case. Cases remain individually reported and no pooled closure win rate is defined.

The HMVE observation extends the support diagnostic to Mach 3. At nominal x = 450.85 mm (17.75 in), y = 1.5–5 mm, the low-Re and high-Re band means are 0.60229 and 0.63663. Their difference is −0.03433. The largest absolute difference in the outer 8–14 mm band is 0.01931, at nominal x = 457.2 mm. The 21 matched stations have 1,659 and 1,638 source samples. Compared nozzle conditions differ slightly in Mach and the attached archive's axial registration has limited traceability. The observed differences leave uncertainty intervals, separation changes and attribution to Reynolds number open. [HMVE figure](../results/hmve/hmve.png) · [HMVE report](https://ntrs.nasa.gov/citations/20250008885).

## Failed or unresolved hypotheses

| Hypothesis | Disposition |
|---|---|
| A single radial window represents the M25 model preference | Falsified by the replayed 3 mm band reversal. |
| A common support guarantees a common ranking across error definitions | Falsified on identical data nodes in M205 and M25. |
| Lower nominal velocity bias implies closer separated extent | Falsified for the M25 exports when model Cf lengths are compared to the reported oil-flow marker. |
| A PIV velocity reversal at the first vector directly measures wall separation | Rejected as an inference from the available samples. M205's wall separation length remains unmeasured by the inputs. |
| A minimum candidate reversal width identifies a physical characteristic scale | A09's W* saturated at its allowed lower bound. Historical negative result, carried forward without using W* in the benchmark. |
| One closure ranking or a new scaling law transfers across all three cases | Unresolved. The two RANS archives have distinct closure definitions and HMVE has no matched CFD. |

A11's 13/21 support example is a synthetic unit test. With 13 supported of 21 reference nodes and zero overlap RMSE, end-value clamping gives a spurious zero full-domain score. The strict check returns `FAIL_INCOMPLETE_SUPPORT`. The quantitative examples above use measured and computed data.
