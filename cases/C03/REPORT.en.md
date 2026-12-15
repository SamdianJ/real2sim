# C03 · Gantry service loop

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Migrate first**　VBD rods support stroke, low-point and clearance screening.

**Key evidence**　Scaling mass and stiffness together leaves nearly the same path while resultant force spans about 0.81 to 3.23 N.

**Current limitation**　A matched path cannot identify absolute stiffness or torsion.

**First measurement**　Weigh the cable and measure cantilever bending and twist

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Drive a gantry through a 580 mm out-and-back stroke with both ends of a preformed U-shaped cable clamped. The loop must unfold, return and stay above the table. Check low-point timing and vibration after reversal as well as the final pose.

**Initial conditions**　Two 245 mm straights join an R190 mm semicircle. The tops are at z=720 mm in the y=−90 mm plane. Initial velocity is zero. Arc length is about 1.087 m. Use the initial curve as the rest shape and settle under gravity for 0.6 s.

**Boundary and actuation**　Fix the left end and translate the right only along X. Lock orientation and twist at both ends over about 30.19 mm each. The free span carries its own weight. The table is a geometric datum. Enable collision for possible contact.

![Archived simulation keyframes](../../evidence/video/C03.jpg)

[Video source](../../evidence/video/C03.mp4) · [Frame clock](../../evidence/video/C03-clock.csv) · 6 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C03.zh.vtt) · [English stage subtitles](../../evidence/video/C03.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Carriage, rail and fixed mount**<br>Track carriage displacement x, velocity, acceleration and both clamp poses. The rail uses a prismatic joint. | Articulated rigid | **Model**　Commercial linear stage, model unknown. Motion law and start pose exist. Physical rail, encoder and mount drawings are missing.<br>**Physics**　Assume rigid metal supports.<br>**Open**　Backlash, tracking error, drive force and mount stiffness. |
| **Preformed jacketed cable**<br>Track centerline, material frames, axial strain, curvature and twist. Diameter is 18 mm. | 1D deformable | **Model**　Section dimensions known, cable part number unknown. The reference script defines the curve, a 36-segment baseline and clamps. Conductor lay is unspecified.<br>**Physics**　A multicore polymer-jacket cable is plausible. Demo priors are 0.16 kg/m, EA=1200 N, EI=0.006 N·m² and GJ=0.003 N·m².<br>**Open**　Pre-bend memory, shear compliance, bending–twist coupling and cyclic hysteresis. |
| **Table and edge obstacles**<br>Use z=45 mm as datum. Record both surface normals and clearance. | Rigid | **Model**　Demonstration geometry. Height and rendering dimensions are known. No site survey.<br>**Physics**　Rigid table. Material has little influence while clear.<br>**Open**　Local protrusions, slots and camera extrinsics. |

## 3 Physics and response

**Action, loads and response**　Gravity loads the preformed span. The moving clamp changes leg spacing and bending energy. Inertia, bending, shear, stretch and damping govern low-point lag and residual vibration at reversal.

**Model**　Use Newton rod capsules and elastic ROD joints for the centerline and material frame, preserving rest curvature. Replay measured boundary poses and test reactions on an instrumented compliant mount. Leave the free span dynamic.

**Omitted effects**　Interstrand friction, plastic set, thermal drift, wear and bend life are outside scope. Geometric clearance alone cannot evaluate impact. A single stroke gives no cable-chain life estimate.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration | ModelBuilder.add_rod and SolverVBD | Enter EA, kGA, EI, GJ and total mass in SI. Apply endpoint poses, preserve pre-bend and avoid an extra division by segment length. | Pass tension and small-deflection checks. Hold the material interval fixed and check low-point convergence. |
| Adapter | Clamp frames, arc resampling and force sensing | Store clamped length, pre-bend and reference twist. Use an instrumented end joint or an independent balance residual. Separate driven mass. | No spurious force at rest in zero gravity. Compare full histories at equal clamped length. |
| Conditional kernel work | ROD energy and residuals in VBD | If hysteresis persists on held-out speeds after numerical dissipation converges, introduce directional bending damping or bounded internal variables. Output axial, shear, bending, torsion and dissipated work. | Preserve static stiffness. Prevent energy creation under pure bending or twist. Explain cycles with shared parameters. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Settle**<br>0–0.6 s | Hold both ends and release the free span. | Distributed weight acts along −Z. End mounts supply shear and bending moments. | Establish gravity preload and capture first undershoot.<br>Record the lowest outer surface every step. Reconcile end wrenches with gravity and inertia. |
| **Extend right**<br>0.6–2.65 s | Translate 580 mm on a smooth quintic profile with fixed end orientation. | The X drive does work through axial force, shear and bending moment. | The U rises with bounded length change and joint gaps.<br>Synchronize encoder and full-length markers. Drive load needs end reaction measurements. |
| **Dwell at full travel**<br>2.65–3.25 s | Stop at maximum displacement. | Static end reactions coexist with residual vibration. | Compare the low-point timing, secondary peak and settled offset.<br>Measure displacement envelope and peak mount forces together. |
| **Return**<br>3.25–5.3 s | Reverse on the same time scale. | Drive force reverses while elastic recovery combines with inertia. | Inspect undershoot, bend radius and local overstretch.<br>Compare height and force at matched carriage positions on both passes. |
| **Hold at home**<br>5.3–6 s | Stop the drive and continue sampling. | Mount reactions balance weight as vibration decays. | Check residual vibration and static return error.<br>Compare 5.5–6 s peak-to-peak motion and the 5.8–6 s offset against initial equilibrium to distinguish transient motion from permanent set. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Linear density and rest curvature**<br>kg/m, 1/m | Weigh a measured length and scan the unloaded centerline. Source values are priors.<br>Initial sag, minimum clearance and return shape. | A scaled side view gives the planar curve. Mass and residual moment remain unknown. | Weigh without clamps, image the free shape and repeat with installation reversed. | Drift persists across settling durations or a single rest curve is forced onto different installation histories. |
| **Effective EI and clamp rotational stiffness**<br>N·m², N·m/rad | Moment–curvature test and rotation markers on the mounts.<br>Sag over several spans, bend width and drive force. | In bending-dominated gravitational sag a silhouette primarily constrains EI divided by linear density. | Use two free lengths under the same moment. Apply a small mount rotation and record loading and unloading. | Stiffness fits only one span, mount rotation is absorbed into bending, or EI and density scale together without changing the fit. |
| **EA, kGA and GJ**<br>N, N, N·m² | Axial, transverse shear and torsion rigs. kGA=EA is an initial guess.<br>Local elongation, end force and rotation of a material stripe. | In-plane footage barely constrains twist and perspective biases apparent length. | Use short-gauge tension and torque–angle tests with asymmetric stripes and a second view. | Node displacement is interpreted as twist or a larger EA hides joint errors. |
| **Bending loss and base compliance**<br>s⁻¹, N/m | Decay envelopes at different speeds and the phase of end force.<br>Modal frequencies, decay and reversal hysteresis. | Adequate frame rate can constrain low modes and damping. 24 fps can miss impacts. | Use two speeds and a small release. Reserve one off-axis round trip for blind testing. | Fitted damping changes markedly with step size or phase and return drift exceed measurement error despite a good peak. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Carriage coordinate<br>`carriage_x_m` | m | 240 | Encoder | Right is positive in the work frame. Record both measured clamp frames. |
| Lowest jacket point<br>`lowest_m` | m | 240 | Synchronized stereo and scale | Minimum centerline z minus outer radius. Keep occlusion flags and sample at camera times. |
| Minimum clearance<br>`clearance_m` | m | 240 | Stereo and surveyed datum | Minimum signed distance from the outer surface to the measured table or obstacles. |
| Vertical resultant at both ends<br>`joint_pair_z_N` | N | 1000 | End plates and high-rate accelerometer | Force from both clamped spans on the free cable. Up is positive. Tare clamp and gripped mass and inertia. In simulation difference free-span momentum. Prefer settled means because quantized poses bias peaks. |
| Moving-end axial force<br>`anchor_x_N` | N | 1000 | Tared mount load cell | Clamp-on-free-cable force along X. Remove inertia between sensor and mount. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Reference stroke 0.58 m. Endpoint and stroke errors must each stay within 10 µm. Low-point excursion must exceed 80 mm, clearance must remain &gt;0 and reconstructed axial strain &lt;2%. These are numerical gates. Set hardware tolerances from calibration and site clearance.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Check dimensions with straight tension ΔL=FL/EA and a small-deflection cantilever. Refine the mesh at fixed clamped length. Inspect endpoint errors, joint jumps, reconstructed strain and substep extrema. Separate interframe errors. |
| Validation | On held-out speeds use the same camera and drive clock to compare full-span outline, end forces, low-point history and reversal phase. With only renders compare matched-time heights and dynamic features. |
| Uncertainty Quantification | Jointly sample clamped length, initial arc, density, EI and camera pose from repeat measurements. Compute the minimum clearance over each run before estimating quantiles, below-limit frequency and numerical bias. Keep adjacent frames correlated. |
| Dynamics | The sum of end forces and free-span weight equals the rate of change of free-span momentum. Compare drive work, gravity, bending energy and ring-down. The ideal clamp rig lacks measured drive load. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Prescribe the U bottom or guide the middle. | Drive endpoints only. Recompute centerline and lag under stops, speed changes and reversal perturbations. |
| Lower the table, shrink diameter or inspect whole frames only. | Verify reference plane and radius hashes. Compute outer clearance at each substep. |
| Let the clamp shrink with mesh size to offset EI error. | Fix clamped material intervals and freeze parameters through mesh and time refinement. |

### 6.4 Calibration basis and expert review

A cable application engineer can check allowable dynamic radius, termination length and rated loads against the actual datasheet. With no part number, compare motion only.

### 6.5 Success and failure mechanisms

**Success**　Available slack and restoring force match the drive, leaving clearance through reversal.

**Failure**　Low stiffness or a wrong rest curve causes sag. Excess stiffness or inadequate slack increases end load. High acceleration can cause a brief strike.

**Counterfactual**　Disable travel. Gravity may settle the cable but the 580 mm task must fail. Change speed to expose artificial phase locking.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Encoder, end forces and visible material points with masks for occlusion.

**Actions**　Command velocity or time scaling within speed, acceleration and stroke bounds.

**Reward and constraints**　Require a complete clear round trip. Penalize maximum curvature, peak drive force, vibration and delay. No completion credit for standing still.

**Evaluation**　Compare fixed quintic and acceleration-limited motion. Hold out length, speed, pre-bend and mount compliance. Report cycle time and worst clearance. Replaying a fixed trajectory supplies no policy evidence.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | Stroke 580 mm, low-point excursion 291.71 mm. Clearance 211.592 mm at full rate and 211.862 mm at 24 Hz. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/gantry-service-loop) · [Source artifact manifest](../../evidence/monolithic/C03.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/gantry-service-loop/media/service-loop.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>Preformed rod with endpoint drives only. Measure clearance and return vibration. | VBD rods support stroke, low-point and clearance screening. | Hold material grip length fixed and resample by arc. Infer resultant by momentum. Measured end loads remain absent. | [Newton trial records](../../evidence/newton/C03.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **MuJoCo** 4.0.1<br>MuJoCo flex 1D | Task archive<br>A 36-segment elastic rod follows the carriage. | Stroke 580.1 mm, low-point excursion 277.5 mm, minimum clearance 208.7 mm. | Edge constraints and bending elasticity control shape. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C03.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 54 records, 52 passed local gates and 2 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C03.json)

### Boundary conditions, discretization and identifiability

| Condition and ID | Hz / iter. | Local | Low-point excursion / mm | Min clearance / mm | Max axial strain / % | Last 0.5 s resultant Z / N |
| --- | --- | --- | --- | --- | --- | --- |
| Initial baseline<br>`rods-v1/03-nominal` | 576 / 20 | Pass | 300.385 | 201.995 | 0.343 | — |
| Stop carriage<br>`rods-v1/03-hold` | 576 / 20 | Fail | 29.005 | 201.995 | 0.126 | — |
| Fixed grip, 36 segments<br>`rod-boundary/03b-nominal` | 2304 / 40 | Pass | 302.969 | 209.016 | 0.252 | 1.617 |
| Fixed grip, 54 segments<br>`rod-boundary/03b-n54-hz2304` | 2304 / 40 | Pass | 302.729 | 209.018 | 0.251 | 1.616 |
| Fixed grip, 72 segments<br>`rod-boundary/03b-n72-hz2304` | 2304 / 40 | Pass | 301.953 | 208.950 | 0.249 | 1.609 |
| Fixed grip, 108 segments<br>`rod-boundary/03b-n108-hz2304` | 2304 / 40 | Pass | 299.575 | 208.375 | 0.271 | 1.612 |
| Fixed grip, 108 segments<br>`rod-boundary/03b-n108-hz4608` | 4608 / 40 | Pass | 300.692 | 208.497 | 0.261 | 1.613 |
| Fixed grip, 144 segments<br>`rod-boundary/03b-n144-hz2304` | 2304 / 40 | Pass | 298.852 | 206.846 | 0.355 | 1.610 |
| Fixed grip, 144 segments<br>`rod-boundary/03b-n144-hz4608` | 4608 / 40 | Pass | 297.165 | 208.277 | 0.324 | 1.610 |
| Half bending stiffness<br>`rod-boundary/03b-EI-0.5` | 2304 / 40 | Pass | 308.236 | 199.372 | 0.257 | 1.613 |
| Double bending stiffness<br>`rod-boundary/03b-EI-2.0` | 2304 / 40 | Pass | 296.546 | 217.161 | 0.338 | 1.608 |
| Double torsional stiffness<br>`rod-boundary/03b-GJ-2.0` | 2304 / 40 | Pass | 302.969 | 209.016 | 0.252 | 1.617 |
| Half mass and stiffness<br>`rod-boundary/03b-similar-0.5` | 2304 / 40 | Pass | 302.969 | 209.016 | 0.252 | 0.809 |
| Double mass and stiffness<br>`rod-boundary/03b-similar-2.0` | 2304 / 40 | Pass | 302.969 | 209.016 | 0.252 | 3.235 |

Infer the resultant from free-span momentum and weight. The two clamp loads cannot be separated this way. Early and fixed-grip boundaries are identified separately.

## Video and projection errors

Main camera. Match the original 37 centerline samples by rest arc, including endpoints. One control disables travel.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　Bottom edge of the orange cable · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| 144 segments<br>`rod-boundary/03b-n144-hz4608` | 2.428 | 3.425 | 0.523 | 2.690 | 144 | [Projection](../../evidence/projection/03-03b-n144-hz4608-rod-boundary.csv) · [Pixels](../../evidence/pixels/03-03b-n144-hz4608-rod-boundary.csv) |
| 36 segments<br>`rod-boundary/03b-nominal` | 2.378 | 3.345 | 0.523 | 3.573 | 144 | [Projection](../../evidence/projection/03-03b-nominal-rod-boundary.csv) · [Pixels](../../evidence/pixels/03-03b-nominal-rod-boundary.csv) |
| Stationary<br>`rod-boundary/03b-off` | 154.093 | 222.077 | 0.523 | 101.563 | 144 | [Projection](../../evidence/projection/03-03b-off-rod-boundary.csv) · [Pixels](../../evidence/pixels/03-03b-off-rod-boundary.csv) |

Compare the 99.9th percentile of image y with the lowest centerline plus nominal radius. Occlusion and radius approximation at bends introduce bias.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C03/run_newton.py --protocol 03-grid --variant n72-hz1152-i40 --out work/C03
python runners/newton/cases/C03/score.py work/C03 --out work/C03/rescore.json
```

`rod-grid/03-n72-hz1152-i40` · Pass → Pass · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `bottom_excursion_m` | 0.2867231 | 0.2867231 |
| `min_clearance_m` | 0.2063013 | 0.2063013 |
| `max_edge_strain` | 0.002334545 | 0.002334545 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[03](../../evidence/protocols/03.json) · [03b](../../evidence/protocols/03b.json) · [03-grid](../../evidence/protocols/03-grid.json) · [03-stage3](../../evidence/protocols/03-stage3.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C03.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/gantry-service-loop) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C03.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C03.json) | Main camera. Match the original 37 centerline samples by rest arc, including endpoints. One control disables travel. |
| [igus cable carrier bend radius guidance](https://www.igus.com/_wpck/pdf/US_en/TechTalk-How-To-Select-The-Bend-Radius-Of-A-Cable-Carrier.pdf#page=2) | Guidance for test design. The actual part awaits physical review. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C03.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/gantry-service-loop/media/service-loop.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
