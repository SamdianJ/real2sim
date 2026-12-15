# C07 · Installing an O-ring in an external groove

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Targeted checks**　VBD tetrahedra seat the entire ring at selected fine steps.

**Key evidence**　Both runs show 48/48, yet halving the step moves the lower margin from 0.023 to 1.389 mm.

**Current limitation**　Section count and lower margin are sensitive. Sealing remains untested.

**First measurement**　Track circumferential marks with sleeve force and displacement

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Start with a free O-ring on the guide. Drive it down the cone with a hollow sleeve, expand it over the shaft shoulder and let it contract into the external groove. Require full-circumference retention after the sleeve clears. Sealing requires a separate test.

**Initial conditions**　The natural-size ring rests on the guide cone under gravity. No node is fixed or tied to the groove. The reference mesh has 48 material sections with 10 boundary points and 1 center each.

**Boundary and actuation**　Fix the piston shaft and apply gravity along −Z. The VBD rig drives only the sleeve pose from 360 Hz forward kinematics. Shaft–sleeve collision is filtered. Audit minimum radial clearance independently throughout the stroke. The original 9-joint robot drive is excluded.

![Archived simulation keyframes](../../evidence/video/C07.jpg)

[Video source](../../evidence/video/C07.mp4) · [Frame clock](../../evidence/video/C07-clock.csv) · 10.6 s · 30 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C07.zh.vtt) · [English stage subtitles](../../evidence/video/C07.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **FR3 and sleeve adapter**<br>Joint angles and rates, tool pose and opening plus drive and external loads where measured. | Articulated rigid | **Model**　Production arm with local tooling. FR3 assets or kinematics exist. Station calibration and assembly tolerances are missing.<br>**Physics**　Rigid links. Verify pads and coatings.<br>**Open**　Wrist compliance, payload, servo bandwidth and pad friction. |
| **Free O-ring**<br>Bore 40 mm, cross-section diameter 8 mm, 528 free points and 1440 tetrahedra. Record sections, circumference, local deformation gradients and rolling. | 3D tet | **Model**　Standard component type with unknown size code and compound. geometry.py supplies dimensions and mesh. Tolerances, hardness certificate and lot are missing.<br>**Physics**　Elastomer with demo E=0.22 MPa, ν=0.40 and ρ=1100 kg/m³. Color cannot identify NBR or EPDM.<br>**Open**　Hyperelasticity, near incompressibility, viscoelasticity, permanent set and wetting. |
| **Guide cone, shaft and external groove**<br>Shoulder diameter 51 mm, groove base diameter 41.6 mm, width 11 mm. Record upper and lower margins per section. | Rigid | **Model**　Custom shaft. Revolved profile and mesh exist. No measured chamfers or finish.<br>**Physics**　Treat the hard shaft as rigid metal.<br>**Open**　Fillets, coatings, finish and lubrication. |
| **Hollow pushing sleeve**<br>Bore radius 26.45 mm. Measure travel, tilt, eccentricity, reaction and withdrawal clearance. | Rigid | **Model**　Dedicated fixture. Complete annular geometry and pose are recorded. Cutaways are visual. Assembly tolerances unknown.<br>**Physics**　Source inertia assumes an aluminum cylinder.<br>**Open**　End chamfer, friction, wrist compliance and eccentricity. |

## 3 Physics and response

**Action, loads and response**　Sleeve contact converts axial load through the cone into hoop stretch and radial support. After shoulder passage, stored energy drives contraction. Rolling, stick–slip and one-sided hanging are possible. Groove geometry and contact retain the ring.

**Model**　Prefer stable hyperelastic tetrahedra with surface contact. Check shaft and sleeve boundaries independently with revolved sections. Store physical section radius separately from collision sampling radius. Use the physical contour for scoring.

**Omitted effects**　A single E and ν cannot describe large-strain rubber, rolling resistance, rate dependence or long-term set. Pressure, leakage and damage are excluded. Inspect the continuous surface between the 48 scored sections.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration | VBD tetrahedra and surface sampling | Preserve solid ring and groove. Separate physical radius, search spacing, contact offset and penalty stiffness. Check the static ring and shaft clearance first. | No seating without drive. Halve collision radius and time step. Keep worst-sector lower margin and load within declared tolerance. |
| Adapter | Axisymmetric profiles and sector observations | Check the entrance using an analytical profile or high-quality signed distance field. Record contact, direction, impulse and rolling markers per sector. Refine locally and retry fast crossings. | Pass a single fillet at constant speed. Compare geometric distance and contact projection. Rotating circular mesh phase should preserve capture class. |
| Conditional kernel work | Tet material, inversion control and contact integration | If sampling radius still dominates at small steps, add area-normalized surface integration and sweeps. For measured near incompressibility and locking, assess mixed displacement–pressure or stabilization. Add viscoelastic state only if unloading demands it. | Check objectivity, uniaxial and confined compression, deformation gradients, ring volume and contact work. Compare expansion and thrust on two volume meshes. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Align and approach**<br>0–0.25 s | Keep axes aligned and approach the free ring. | Gravity and cone support act with nearly zero sleeve force. | No initial attachment or forced seating.<br>Measure initial sections, eccentricity and a lower bound on bore clearance. |
| **Expand on the cone**<br>0.25–1.35 s | Push along −Z. Identify expansion and shoulder crossing by contact events. | Axial sleeve force, hoop tension, cone normals and friction at both interfaces. | Circumference grows first and force varies over travel.<br>Take upward ring-on-sleeve force as positive. Record raw and 10 ms moving-average peaks, travel and impulse. |
| **Clear, contract and dwell**<br>0.25–1.48 s | Within the pressing window use peak circumference and the last unseated section to locate the event, then pause. | Elastic recovery, groove support and lip friction. | Exclude hanging and rebound out of the groove.<br>Save z extrema and inner radius per material section. Sustained seating begins one sample after the final incomplete frame. |
| **Withdraw sleeve**<br>1.48–2.12 s | Return the sleeve upward. | Axial force decays. Adhesion can pull the ring up. | Ring and sleeve separate without following.<br>Measure separation and residual axial force simultaneously. |
| **Free hold**<br>2.12–3 s | Keep the tool away. | Weight, groove reaction and elastic preload remain. | All 48/48 sections stay seated with little drift.<br>Report times and upper and lower margins for the worst section. Preserve borderline samples. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Free bore, section diameter, groove edges and eccentricity**<br>m, rad | Multi-angle profiles and coaxiality of shaft and sleeve.<br>Contact onset, peak expansion, last sector to seat and margins. | A scale constrains visible diameter. One cutaway hides the opposite shoulder. | Scan the free ring at rotated positions, measure shoulder and width, then introduce known small offsets. | Geometry error is comparable to the margin or collision padding compensates for dimensions. |
| **Shear modulus, bulk modulus and loss**<br>Pa, s | Same-lot tension, compression and relaxation. Source E and ν are priors.<br>Force versus stroke, contraction speed, dwell relaxation and volume change. | Timing and outer diameter can be estimated. Friction and bulk stiffness remain confounded. | Start with low-friction expansion. Test radial compression, holds and unloading at several rates. Measure volumetric effects separately near incompressibility. | Fitting one peak by E fails on unloading or a second strain level, or local volume inverts. |
| **Cone and sleeve friction and rolling resistance**<br>1, N·m | Drag the ring against each material separately.<br>Stick–slip onset, peak thrust, stripe rotation and withdrawal drag. | Markers distinguish sliding and rolling. Friction needs loads. | Keep compound fixed, cross speed with finish and synchronize stripe video with axial force. | One coefficient for all interfaces fails reversal, or twist visible in stripes is missed by a diameter-only fit. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Sleeve height<br>`sleeve_height_m` | m | 500 | Calibrated tool center and encoder | Lower sleeve z in the shaft frame. Record tilt as well. |
| Axial reaction<br>`push_N` | N | 2000 | Six-axis load plate | Ring-on-sleeve reaction along +Z after tare and tool weight and inertia correction. |
| Circumferential strain<br>`stretch` | 1 | 240 | Stereo or multiview markers | Connect material section centers. Divide current circumference by initial circumference and subtract one. |
| Seated sections<br>`sections` | count | 240 | Full view or indexed scan | Combine minimum and maximum heights and minimum bore radius per section. Unseen sections remain unknown. |
| Minimum lower margin<br>`lower_margin_m` | m | 240 | Circumferential gauge or 3D scan | Minimum signed height of each section’s lowest point above the lower groove edge. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Peak circumferential extension &gt;5% followed by contraction &gt;3 percentage points. Throughout the free hold every section must remain within z=140.5–151.5 mm with minimum radius &lt;25 mm. Require peak force &gt;0.05 N, separated gap &gt;10 mm, residual force &lt;0.01 N and center drift &lt;0.5 mm. Sealing is untested.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Check det(F)&gt;0.2 each step, sampled penetration &lt;0.55 mm and conservative shaft clearance &gt;0. Benchmark ring stretch, free release and one-sided contact. Refine time, iterations, volume mesh, circular resolution and artificial radius separately. A 48/48 count can hide unconverged geometry and loads. |
| Validation | Use multiview circumference, axial force versus travel, full-circumference gauges after withdrawal and twist marks. Hold out a speed and offset. Renders alone cannot confirm hidden sectors or sealing. |
| Uncertainty Quantification | Sample lot dimensions, friction, compound fit and eccentricity. Report worst-sector margin distributions, hanging frequency and peak thrust. Mark margins as unresolved if numerical skin or sensor error can reverse their signs. |
| Dynamics | Track sleeve work, shaft reactions, strain energy and friction loss. Compare raw peak, 10 ms average and impulse on passage. Balance forces using mass and center velocity after withdrawal. Match sensor bandwidth before comparing peaks. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Tie the ring to the groove or sleeve or reset its radius. | Require positive masses and continuous states every substep. A sleeve-free control should fail. |
| Check only mean diameter, front view or final frame. | Score both lips and radial margins per sector continuously, including hidden surface. |
| Increase contact radius to force seating or filter conflicting contacts. | Check penetration against fixed physical geometry, sweep collision radius and audit real shaft clearance. |

### 6.4 Calibration basis and expert review

Seal engineers can review real compound, groove, tolerances and installation. The Parker handbook provides selection and assembly context. Demo material, load and rated seal performance need separate evidence.

### 6.5 Success and failure mechanisms

**Success**　Expansion stores energy. The last sector clears, the ring contracts and geometry retains the entire circumference during withdrawal.

**Failure**　Friction and offset can leave one side hanging. Soft material rolls, withdrawal adhesion lifts and coarse contact can cause penetration or false seating.

**Counterfactual**　Without pressing, thrust and capture should vanish. Change collision skin at fixed physical dimensions to detect dependence on the numerical boundary.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Sleeve height, wrist force, visible circumferential markers and estimated offset.

**Actions**　Command axial speed, force limit, pause, small realignment and withdrawal for retry.

**Reward and constraints**　Reward full seating after withdrawal. Limit peak force, overlap, impacts and permanent twist. Reserve hidden sections for evaluation.

**Evaluation**　Compare fixed stroke and force-threshold stopping. Hold out compound lot, lubrication and eccentricity. Report false seating, retry success, peak force and overload.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | Circumferential extension peaks at 20.18% and ends at 2.59%. All sections seat at 1.061 s. Peak thrust is 5.075 N. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-oring-install) · [Source artifact manifest](../../evidence/monolithic/C07.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-oring-install/media/franka-oring-install.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>Free tetrahedral ring, fixed shaft and driven sleeve. Inspect capture across 48 material sections. | VBD tetrahedra seat the entire ring at selected fine steps. | Separate groove geometry, numerical skin, volume mesh and section margins. No sealing model. | [Newton trial records](../../evidence/newton/C07.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 56 records, 30 passed local gates and 26 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C07.json)

### Circumferential seating and contact discretization

| Condition and ID | Hz / iter. | Local | Min seated sections | Peak stretch / % | Lower margin / mm | Peak push / N | Resultant error / weight / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Initial baseline<br>`solid-v1/07-nominal` | 720 / 20 | Fail | 0 | 20.93 | −0.210 | 12.706 | 226.438 |
| Refined<br>`soft-refine/07-hz1440-i40` | 1440 / 40 | Fail | 0 | 20.84 | −0.143 | 6.273 | 21.362 |
| 100 µm<br>`soft-refine/07-hz2880-i40` | 2880 / 40 | Pass | 48 | 20.84 | 0.023 | 6.025 | 0.083 |
| 100 µm, half step<br>`soft-refine/07-hz5760-i40` | 5760 / 40 | Pass | 48 | 20.84 | 1.389 | 5.993 | 0.319 |
| 50 µm<br>`soft-refine/07-hz2880-p50` | 2880 / 40 | Fail | 0 | 20.66 | −0.170 | 6.372 | 0.180 |
| 50 µm, half step<br>`stage3/07-hz5760-r50` | 5760 / 40 | Pass | 48 | 20.66 | 0.684 | 6.382 | 0.354 |
| Finer step<br>`stage3/07-hz11520-i40` | 11520 / 40 | Pass | 48 | 20.83 | 1.133 | 6.006 | 0.648 |
| Double iterations<br>`stage3/07-hz11520-i80` | 11520 / 80 | Pass | 48 | 20.83 | 1.200 | 6.010 | 0.981 |
| No push<br>`soft-refine/07-hz2880-nopress` | 2880 / 40 | Fail | 0 | 2.03 | 32.628 | 0.000 | 0.120 |
| 100 µm, 80 iterations<br>`stage3/07-hz2880-i80` | 2880 / 80 | Fail | 32 | 20.84 | −0.022 | 6.047 | 0.621 |
| 100 µm, 80 iterations<br>`stage3/07-hz5760-i80` | 5760 / 80 | Pass | 48 | 20.84 | 1.575 | 5.991 | 0.304 |
| 75 µm<br>`stage3/07-hz5760-r75` | 5760 / 40 | Pass | 48 | 20.75 | 1.617 | 6.553 | 0.237 |
| 125 µm<br>`stage3/07-hz5760-r125` | 5760 / 40 | Pass | 48 | 20.94 | 0.796 | 5.954 | 0.049 |
| 150 µm<br>`stage3/07-hz5760-r150` | 5760 / 40 | Pass | 48 | 21.03 | 0.242 | 5.929 | 0.040 |
| Piston with 48 facets<br>`stage3/07-hz5760-mesh48` | 5760 / 40 | Pass | 48 | 20.67 | 1.597 | 5.643 | 0.442 |
| Piston with 192 facets<br>`stage3/07-hz5760-mesh192` | 5760 / 40 | Fail | 48 | 21.15 | 0.541 | 7.839 | 1.762 |
| Repeat 50 µm<br>`stage3/07-hz2880-r50` | 2880 / 40 | Fail | 0 | 20.66 | −0.150 | 6.375 | 0.003 |
| 75 µm<br>`stage3/07-hz2880-r75` | 2880 / 40 | Fail | 12 | 20.75 | −0.127 | 6.168 | 0.096 |
| 125 µm<br>`stage3/07-hz2880-r125` | 2880 / 40 | Pass | 48 | 20.93 | 0.379 | 5.961 | 0.118 |
| 150 µm<br>`stage3/07-hz2880-r150` | 2880 / 40 | Pass | 48 | 21.03 | 0.416 | 5.912 | 0.090 |
| Stationary sleeve<br>`stage3/07-hz5760-nopress` | 5760 / 40 | Fail | 0 | 2.08 | 32.625 | 0.000 | 0.775 |

Use the worst circumferential value after withdrawal. The first series omitted resultant error in scoring. Later runs added a ≤10% engineering screen. This leaves mesh convergence unproven.

### Tool and ring meshes after increasing contact capacity

| Condition and ID | Hz / iter. | Local | Circumferential sections | Min seated | Lower margin / mm | Peak push / N | 10 ms peak / N | Polyhedral / analytic mass / % | At capacity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 96-facet tool, 48×10 ring<br>`ring-refine/07m-nominal` | 5760 / 40 | Pass | 48 | 48 | 1.318 | 5.992 | 5.432 | 93.28 | 0 |
| 192 facets, capacity 32768<br>`ring-refine/07m-tool192` | 5760 / 40 | Pass | 48 | 48 | 1.585 | 5.885 | 5.403 | 93.28 | 0 |
| 192 facets, capacity 65536<br>`ring-refine/07m-tool192-64k` | 5760 / 40 | Pass | 48 | 48 | 1.585 | 5.886 | 5.402 | 93.28 | 0 |
| 192 facets, coarse step<br>`ring-refine/07m-tool192-lo` | 2880 / 40 | Pass | 48 | 48 | 0.048 | 6.340 | 5.418 | 93.28 | 0 |
| 48 facets<br>`ring-refine/07m-tool48` | 5760 / 40 | Pass | 48 | 48 | 1.596 | 5.643 | 5.240 | 93.28 | 0 |
| Ring offset half a cell<br>`ring-refine/07m-phase` | 5760 / 40 | Pass | 48 | 48 | 1.581 | 5.817 | 5.351 | 93.28 | 0 |
| Offset, coarse step<br>`ring-refine/07m-phase-lo` | 2880 / 40 | Fail | 48 | 40 | −0.010 | 5.853 | 5.396 | 93.28 | 0 |
| 96×10 ring<br>`ring-refine/07m-ring96` | 5760 / 40 | Pass | 96 | 96 | 1.604 | 5.451 | 5.293 | 93.48 | 0 |
| 96×10 ring, coarse step<br>`ring-refine/07m-ring96-lo` | 2880 / 40 | Fail | 96 | 78 | −0.024 | 5.555 | 5.298 | 93.48 | 0 |
| 48×16 ring<br>`ring-refine/07m-cross16` | 5760 / 40 | Pass | 48 | 48 | 1.308 | 5.889 | 5.625 | 97.17 | 0 |
| 96×16 ring<br>`ring-refine/07m-both` | 5760 / 40 | Pass | 96 | 96 | 0.333 | 5.630 | 5.557 | 97.38 | 0 |
| 96×16 ring, coarse step<br>`ring-refine/07m-both-lo` | 2880 / 40 | Fail | 96 | 47 | −0.162 | 5.745 | 5.555 | 97.38 | 0 |
| No push<br>`ring-refine/07m-nopress` | 5760 / 40 | Fail | 48 | 0 | 32.625 | 0.000 | 0.000 | 93.28 | 0 |

Ring resolution is circumferential sections × cross-section edges. Density and analytic diameter stay fixed. Polyhedral mass varies slightly with discretization. All modeled sections are scored. The first 192-facet run exhausted 16,384 contacts and serves as a diagnostic only.

## Video and projection errors

Left assembly view. Use 10 surface samples per section, omitting centers. Full seating requires an independent circumferential score.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　Lower visible edge of the orange ring in close-up · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| 5,760 Hz<br>`soft-refine/07-hz5760-i40` | 3.817 | 0.791 | 0.740 | 4.031 | 91 | [Projection](../../evidence/projection/07-07-hz5760-i40-soft-refine.csv) · [Pixels](../../evidence/pixels/07-07-hz5760-i40-soft-refine.csv) |
| 2,880 Hz<br>`soft-refine/07-hz2880-i40` | 3.313 | 0.686 | 0.740 | 2.080 | 91 | [Projection](../../evidence/projection/07-07-hz2880-i40-soft-refine.csv) · [Pixels](../../evidence/pixels/07-07-hz2880-i40-soft-refine.csv) |
| No sleeve<br>`stage3/07-hz5760-nopress` | 131.141 | 26.094 | 0.740 | 132.614 | 91 | [Projection](../../evidence/projection/07-07-hz5760-nopress-stage3.csv) · [Pixels](../../evidence/pixels/07-07-hz5760-nopress-stage3.csv) |

Compare the 99.9th percentile of image y with the projected surface. The far side can escape the groove undetected.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C07/run_newton.py --protocol 07-refine --variant hz2880-vtx --out work/C07
python runners/newton/cases/C07/score.py work/C07 --out work/C07/rescore.json
```

`soft-refine/07-hz2880-vtx` · Fail → Fail · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `captured_min` | 16 | 16 |
| `overlap_m` | 0.000737493 | 0.000737493 |
| `peak_push_N` | 10.22416 | 10.22416 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[07](../../evidence/protocols/07.json) · [07m](../../evidence/protocols/07m.json) · [07-refine](../../evidence/protocols/07-refine.json) · [07-stage3](../../evidence/protocols/07-stage3.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C07.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-oring-install) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C07.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C07.json) | Left assembly view. Use 10 surface samples per section, omitting centers. Full seating requires an independent circumferential score. |
| [Parker O-Ring Handbook ORD 5700](https://www.parker.com/content/dam/Parker-com/Literature/O-Ring-Division-Literature/ORD-5700.pdf#page=53) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-oring-install/media/franka-oring-install.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
