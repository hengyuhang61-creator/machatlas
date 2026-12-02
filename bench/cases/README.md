# Cases and data qualification

## M205 · Mach 2.05 ramp

The Stanford low-aspect-ratio tunnel has a spanwise 20° ceiling ramp of height 3 mm, with PIV at z = 21 mm near the centreplane. Coordinates are relative to the ramp foot (x) and bottom wall (y). The experimental archive describes a nominal 530 m/s and an incoming boundary-layer thickness of 5.4 mm. The SU2 comparison specifies 532 m/s for error normalization and inlet velocity. Published tables use x and y in millimetres, U and V in m/s, and dimensionless rms stresses in the experimental extract. A SU2 export's Mach column contains NaN values and is unused. The wall CSV supplies x and y in metres and dimensionless Cp and Cfx. The bench checks the common `target_x_mm, y_mm` lattice to 0.0001 mm and requires identical matching at every provided experimental profile point. Upstream Y is measured from the bottom wall even for the ceiling PIV stations. Separate wall units are converted to millimetres.

The `medium` wall and profile exports are used as published. In the pinned tree, `meshes/medium/mesh.su2` has 75,642 cells, x = −10 to 523 mm, y = 0 to 115 mm and a symmetry marker. The case-specific meshes in `meshes/M205_3mm/` lie at x = −40 to 90 mm and y = 0 to 45 mm, with 12,800 and 51,200 cells. SA and SST convergence configs reference a local `mesh.su2` that is absent beside both configs. A10's recorded one-level refinement of the 51,200-cell grid matches the documented 204,800 cells and exported bottom-wall x positions within 3.8 nm. The interior-grid identity and its link to the exports remain unverified. The configs prescribe a uniform inlet at 167.578328 K, 4,006.88 Pa and 532 m/s, zero wall heat flux and a pressure-outlet value. The archived PIV observes an incoming boundary layer and secondary flows in a finite-width duct.

PIV streamwise velocity at finite height and wall Cfx are separate observables. M205 includes no qualified experimental wall Cp or wall Cf series on this case's coordinates. Turbulence model labels are reported as exported and can be checked against the nominal inputs. The precise executed model options and medium-grid checksum are unknown. Sources [NASA/TMR Stanford archive](https://tmbwg.github.io/turbmodels/Other_exp_Data/sbliM2.05_exp.html) · [Pinned SU2 export](https://github.com/ofirnirr/SU2-SWBLI-Mach-2-RANS-Validation/tree/2b2be8c4e982af6e97542237aeaaf9da615707bd).

## M25 · Mach 2.5 axisymmetric cone

NASA TCFDVE, circular test section about 170 mm in diameter, 16° cone half-angle. The Friedlander et al. computation uses diameter Reynolds number 4.0 million, Uref = 589.1 m/s and pref = 15,096.2 Pa. The TMR case declares these reference scales for the archived data. The archive identifiers are ten absolute x stations in mm and radial wall distance y in mm. The third column in the radial archives is normalized shear stress and remains unused for ranking. Wall data provide `x [mm], p/pref` and, for models, `Cf,x`. Three RANS solvers publish six model–solver zones.

The archive supplies the label **SST-Vm**. The paper calls its formulation **SST-V** and specifies vorticity production. TMR differentiates the modified variant by omitting the isotropic (2/3)ρk stress contribution in momentum/energy and taking P = μt Ω². The paper-to-archive variant mapping lacks run-input evidence. PIV supplies Reynolds means. RANS compressible velocity commonly denotes a Favre mean, with the difference given by the density–velocity covariance divided by mean density. The archived columns lack that covariance for a pointwise conversion. Nominal rankings apply to the published columns. Oil-flow endpoints are experimental markers; modeled wall friction gives Cf,x zero crossings. Sources [TMR case](https://tmbwg.github.io/turbmodels/sbli_tcfdve.html) · [TMR model definitions](https://tmbwg.github.io/turbmodels/sst.html) · [Friedlander et al.](https://ntrs.nasa.gov/citations/20240014430) · [Reising et al.](https://ntrs.nasa.gov/citations/20240014435).

## HMVE · Mach 3 axisymmetric cone

Two published 16° centreline cases from NASA/TM–20250008885. Nominal ReD = 1.0 and 2.25 million, actual Mach = 3.003 and 2.994 (Table 1). Files contain x − xi and y in mm and U, V, W and four stress quantities normalized by the published U₁ reference (squared for stresses). The matched comparison uses the nominal probe label and nominal x. Table 2 reports individual xi values of 476.2 and 476.0 mm. The attached profiles carry identical x − xi columns for these two files, so shock-registration provenance remains an open question for sub-millimetre axial comparison. Our analysis keeps the two archived coordinates and uses their nominal station identity. Full matched RANS and profile-specific uncertainty are unavailable in the attachment. Source [NASA TM and attachment](https://ntrs.nasa.gov/citations/20250008885).

## Access, attribution and redistribution

| Material | Access and release treatment |
|---|---|
| M205 original baseline/UQ | NASA/TMR serves Stanford-contributed data. The NASA dataset metadata says “License not specified”. The Campo thesis is hosted with the author's permission. Preserve attribution and fetch from NASA/TMR. |
| M205 public SU2-study exports | The pinned source tree and GitHub metadata supply no repository license. The candidate links to the author's public files and verifies their bytes on download. Third-party scripts, configurations, raw CSVs and pointwise measurement copies are excluded from the shareable bundle. |
| M25 TMR archives and files | TMBWG top-level repository reports CC0-1.0. Underlying experiment and cited works are credited individually. The candidate uses links and hashes for the original data and preserves their scope. |
| HMVE and NASA reports | NASA NTRS serves the report and attachment. Full PDFs and the ZIP remain local. Publisher and third-party rights are preserved. |
| Project code | The project uses the [MIT License](../LICENSE). Third-party materials retain their original terms. A11's vendored test utility carries its upstream MIT notice. |

The URLs and file hashes are in [the input manifest](../sources/inputs.json).
