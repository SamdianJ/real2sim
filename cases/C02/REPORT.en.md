# C02 · Bimanual opening, half pour and recapping

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Split and integrate**　VBD compresses the shell, MuJoCo tests the engaged screw and MPM pours roughly half under prescribed rigid motion.

**Key evidence**　At half step, 15 particles escaped radially at rest and 18 under 1 N per side.

**Current limitation**　Free-cap re-entry, regrasp and deformable pouring remain separate.

**First measurement**　Synchronize compression on empty and filled bottles

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

The left hand lifts a thin-walled bottle, squeezes it and relaxes. The right hand regrips twice to unscrew and remove the cap. The left hand uses measured outflow to leave about half the liquid in each vessel. The right hand realigns and tightens the cap. Set down and release. Grip, deformation, torque, flow and collected volume must agree.

**Initial conditions**　The bottle is upright on the table with the equivalent screw engaged. The initial 294.351624 mL is represented by 3973 equal-mass particles at 4.2 mm spacing. The cup center is at x=211 mm with a 55 mm inner radius. The base and neck are fixed relative to the carrier. The sidewall can deform.

**Boundary and actuation**　The source cycle lasts 28 s. In the grip rig 96 neck and base points are fixed in carrier coordinates under four finger motions and hydrostatic pressure. A separate open-bottle rig starts at rest and uses geometric outflow feedback after 0.5 s for up to 12 s of pouring. A coaxial rig tests engaged rotation. Separate 0.4 s and 0.8 s windows test fluid–structure exchange. These runs have independent initial states.

![Archived simulation keyframes](../../evidence/video/C02.jpg)

[Video source](../../evidence/video/C02.mp4) · [Frame clock](../../evidence/video/C02-clock.csv) · 28.04 s · 25 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C02.zh.vtt) · [English stage subtitles](../../evidence/video/C02.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Left and right Allegro hands and wrists**<br>Joint angles and rates, wrist poses, fingertip centers, aperture and contacts. | Articulated rigid | **Model**　Commercial hands. Check handed versions and pad batches. Kinematic assets or endpoint records exist. Measured pad compliance and assembly errors are missing.<br>**Physics**　Rigid links with effective soft pads.<br>**Open**　Pad profile, actuator torque limits, backlash and fingertip bias. |
| **Bottle base, neck ring and load-bearing carrier**<br>Six-axis pose, base height, liquid mass and changing combined center of mass. | Rigid | **Model**　Generic beverage bottle with no part number. A radius–height profile and 172 mm mouth height exist. Wall map and measured inertia are missing.<br>**Physics**　Approximate the thicker base and neck as rigid.<br>**Open**　Base flexibility, inertia, eccentricity and floor friction. |
| **Thin sidewall**<br>Track 336 vertices and 624 faces, boundary motion, four dents, recovery, area, orientation and fluid reactions. | 2D shell | **Model**　Demonstration geometry without tooling drawings. Initial mesh and boundary masks exist. Ribs, residual stress and blow-molded thickness are unmeasured.<br>**Physics**　PET-like demo assumptions are E=1.4 GPa, ν=0.36 and thickness 0.7 mm.<br>**Open**　Orientation, buckling, viscoelastic recovery, permanent dents and sealed pressure. |
| **Cap and equivalent screw**<br>Relative rotation, lift, engagement, free cap pose and opposing torque. | Articulated rigid | **Model**　Standard type, unspecified thread profile. The model maps 270° to 4.5 mm, with 6 mm lead per turn. No thread drawing.<br>**Physics**　Rigid cap and equivalent frictional screw.<br>**Open**　Tamper band, seal, cross-threading, thread compliance and release force. |
| **Contained and discharged liquid**<br>Total mass, velocity, free surface, mouth flux and inventory in cup, bottle and elsewhere. | Fluid | **Model**　Single-phase surrogate. Equal-mass initial particles and vessel profile are known. Formulation and rheology are missing.<br>**Physics**　Reference density 1030 kg/m³. Measure viscosity, wetting and surface tension.<br>**Open**　Gas exchange, intermittent flow, bubbles, foam and droplet breakup. |
| **Glass and table**<br>Cup opening, captured mass, table and cup base reactions. | Rigid | **Model**　Illustrative glass. Demo cavity and height are available. Calibration and inner wall drawings are missing.<br>**Physics**　Rigid glass and work surface.<br>**Open**　Film retention, rim bevel and scale filtering. |

## 3 Physics and response

**Action, loads and response**　Pinching causes local shell buckling and dents resisted by internal pressure. The right hand transmits torque to the suspended bottle through the screw. Left-hand friction resists that torque. Gravity, inertia, wall reactions and free surface determine flux and liquid in flight. Flow continues after righting.

**Model**　Separate VBD wall compression, a reversible screw with release and re-entry, and ImplicitMPM for fluid in a moving container. Return liquid impulses to the same wall and free carrier, counting weight once. The source combines a Monolithic shell with external Warp PBF and equivalent grip and cap logic.

**Omitted effects**　Hydrostatic loading omits fluid motion. Rigid pouring omits squeeze-induced volume change and suspended grasp. The rendered surface is reconstructed and cannot measure mass. Sealed pressure, carbonation, tamper band fracture, actual cross-threading and residual dents remain outside scope.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Adapter | Carrier, fingers and equivalent screw | Model engagement, separation and re-entry. While engaged use z=z₀+Lθ/(2π), convert axial force through L/(2π), include relative inertia, friction and end stops. Output paired loads and preserve release velocity. | Check unloaded lead, reversal, limited slip, suspended counter-torque, eccentric rejection and gravity after release before adding explicit threads. |
| Configuration | Separate SolverImplicitMPM and VBD rigs | Verify level, weight and free discharge. Hold the inner cavity fixed while varying outer wall thickness, particle spacing, voxel size, iterations and recovery. Use current outflow feedback and track actual arrival separately. | Discriminate no tilt, cup offset and an open base. Refine particles and grid jointly and compare flux histories and final inventories. |
| Adapter | Experimental SolverCoupledProxy interface | Send consistent wall positions and velocities through the VBD–MPM proxy. Return impulses by actual weights to shell and fixed neck and base. Log angular momentum and one-step lag. Subcycle if needed. | Check static containment, moving wall and squeeze–release separately. Feedback ablation should change motion. Leakage and impulse error must converge with coupling enabled. |
| Conditional kernel work | Two-sided walls and time integration | If thin walls or the neck leak, implement oriented two-sided triangles, conservative opening flux and wall impulse mapping. Try native iterations and relaxation first. Persistent lag or energy gain calls for rollback, interface work and rejection. | Mass, flux, pressure feedback and work must stabilize under spatial and temporal refinement without projection-based refilling. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Grip and lift**<br>0–1.4 s | Place four left pads around the lower half and lift clear of the table. | Pad normals and upward friction support bottle and liquid as the table unloads. | The base separates without hidden support.<br>Track individual pad normals, base height, table load and bottle yaw. |
| **Squeeze and ease**<br>1.4–3.68 s | Increase indentation and return to a lighter grip. | Four pad forces balance membrane, bending and internal pressure. | Dents increase and return near light grip without early leakage.<br>Compare medians of four dents and normals over 1.2–1.4 s, 2.1–2.9 s and 3.66–4.4 s. |
| **Regrip and unscrew**<br>3.68–8.56 s | Grip the cap, apply relative rotation in stages and unload during regrasp. | Pad normal and friction limit right torque. The thread applies opposite moments to cap and neck. The left hand resists. | About 270° relative rotation and 4.5 mm lift with the bottle suspended.<br>Check lift against relative rotation. When absolute thread torque exceeds 0.015 N·m, measure the left opposing fraction. |
| **Remove cap and position bottle**<br>8.56–10.76 s | Lift the released cap clear, hold away from the mouth and move the bottle to the cup. | Right finger friction supports the free cap, thread torque vanishes and the left hand bears the filled bottle. | The free cap remains spatially separated from the neck.<br>Check three-finger contact, cap pose and closest mouth-to-hand distance. |
| **Pour and anticipate residual flow**<br>10.76–18.36 s | Increase tilt and trigger righting from integrated outflow and estimated residual flow. | Liquid weight, wall impulses, free-surface motion, jet impact and wrist reaction moments act together. | Cup arrival lags mouth crossing. Inventory after residual flow stops.<br>Track individual particle crossings of the moving mouth and final geometry. Synchronize bottle, cup and spill tray scales and calibrate their delay. |
| **Return, align and tighten**<br>18.36–25.4 s | Return the bottle, align the free cap and reverse the regrasp sequence after geometric engagement. | Axial preload, tightening resistance, end torque and opposing left torque. | Seat through contact and continuous cap motion.<br>Measure eccentricity, tilt, lead, reverse torque and seat height. Reject deliberately misaligned re-entry. |
| **Release and inventory**<br>25.4–28 s | Release the cap, set down the bottle and withdraw. | The table reloads, finger reactions vanish and the surface settles. | The cap seats, the bottle stands upright and all inventories balance.<br>Include airborne, wall-bound and spilled material. Retain late drops after control triggers. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Thickness, membrane and bending stiffness, pad compliance**<br>m, N/m, N·m | Map wall thickness, then indent and unload an empty bottle at several locations.<br>Four dents, normal force, recovery time and hysteresis. | Outlines and markers resolve shape. Different elastic and contact stiffness values may give similar dents. | Use an instrumented indenter at several locations, depths, two speeds and during holds. Compare empty and known fill levels. | Inferring a unique modulus from dents alone or predicting the wrong force at the same deformation. |
| **Lead, breakaway torque, rotational resistance and pad friction**<br>m/rev, N·m, 1 | Cap phase marks, opening and closing torque rig and pad pull tests.<br>Relative angle and lift, regrasp pauses, opening and reseating peaks. | Mark neck and cap to resolve relative angle. Occlusion hides thread loads. | Measure bidirectional torque versus angle on a fixed bottle, then both hand reactions on a free one. Include shallow preload, offset and weak grip. | The cap opens without counter-torque or re-engages at invalid phase or offset. |
| **Initial mass, density, effective flow parameters and wall retention**<br>kg, kg/m³, Pa·s | Weigh empty and filled bottles and calibrated cup. Measure fluid properties independently.<br>Flow onset and rate, captured volume and late drops versus tilt and level. | A scale reference and inner profile constrain volume. A jet image alone cannot recover the mass or velocity field. | Verify static support and free surface, then hold fixed angles and use two tilt rates. Vary cup offset and measure spill separately. | Surface collapse, transfer without mouth crossing, position resets to hide leaks or reasonable flow at only one resolution. |
| **Righting lead, fluid reaction and control latency**<br>s, N·s | Synchronize mouth view, scales and wrist wrench. Calibrate offsets separately.<br>Trigger, residual stream, wrist torque and pressure response to squeezing. | Video estimates timing and tilt. Matching trigger times cannot establish feedback control. | Hold out fill, neck radius and cup position. Disable liquid feedback and compare shell motion and total momentum. | A timed stop, recovery time presented as viscosity, or matching buffers without momentum balance. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Local indentation<br>`dent_m` | m | 400 | Four synchronized displacement probes or multiple views | Radial dent in the unloaded carrier frame. Keep a separate record per finger. |
| Pad normal<br>`pad_N` | N | 1000 | Four fingertip sensors | Positive in compression. Pair with the same finger’s indentation. |
| Pad radial load<br>`pad_radial_N` | N | 1000 | Four vector sensors and carrier marks | Project the resultant on the horizontal radius from bottle axis to pad center. Outward is positive. Keep magnitude and summed contact normals separate. |
| Maximum shell displacement<br>`wall_max_m` | m | 400 | Synchronized multiview speckle tracking | In the carrier frame find the maximum three-dimensional displacement from rest, excluding fixed boundaries. A fixed probe cannot measure this field. |
| Vertical wall force on liquid<br>`liquid_support_N` | N | 1000 | Container wrench plate and paired empty run | Up is positive. Correct empty-bottle inertia, fixture force and moving walls. The rig divides fluid-side impulse by step. |
| Relative cap angle<br>`cap_deg` | deg | 240 | Phase marks or encoders on cap and neck | Accumulated rotation relative to neck around the bottle axis. Positive for opening. |
| Cap lift<br>`cap_lift_m` | m | 240 | Axial encoder or stereo | Measure relative to neck along the bottle axis during engagement. |
| Thread reaction torque<br>`thread_Nm` | N·m | 2000 | Cap torque and carrier force sensors | About the axis. Cap torque on the bottle during opening is positive. |
| Bottle tilt<br>`tilt_deg` | deg | 240 | Pose markers or IMU | Angle between bottle axis and upward vertical. |
| Captured mass fraction<br>`cup_fraction` | 1 | 100 | Dynamically calibrated cup scale | Net captured mass over initial liquid mass. Store impact loads separately. |
| Remaining mass fraction<br>`retained_fraction` | 1 | 100 | Bottle scale and settled reweigh | Prefer static reweighing. State uncertainty when fusing dynamic sensors. |
| Lost mass fraction<br>`spill_fraction` | 1 | 100 | Catch tray and final reweigh | Separate airborne droplets, film and tray where possible. Reconcile final inventory. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Apply all 29 source gates. Require grip, suspended counter-torque, regrasp, relative lift, free cap separation, righting and recapping. Cup and bottle must each contain 48%–52% of the initial amount, with &lt;1% elsewhere and no early leaks. Independently check hand and object clearances and release.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Progress from empty shell, hydrostatic weight, single-phase volume and level, through rigid pouring and two-way moving-shell coupling to screw work and full integration. At each step check inventories, paired impulses, projection, finite values and boundary error. Refine particles and grid together. |
| Validation | Synchronize mass, torque, four pad loads and level on one physical bottle. Hold out fill, tilt speed and grip. Check flow onset, scale trace, residual stream and recapping. Simulation footage currently constrains phase, shape and source outputs only. |
| Uncertainty Quantification | Separate physical uncertainty in fill, mouth diameter, wetting, pinch and latency from numerical effects of particle spacing, voxel size, wall proxy, recovery time and lag. Sample the three mass fractions jointly and report simultaneous acceptance and overpour tail risk. |
| Dynamics | Check opposing hand torques, lead and zero free-cap thread force. Balance liquid momentum against gravity and wall impulse. Return the opposite impulse to the shell. Count hydrostatic and dynamic loads once and report corrections and supports separately. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Replay a trigger time or allocate particles to a target fraction. | Perturb fill and speed. Require online mouth measurements and rebuild inventories independently in world coordinates. |
| Delete spill, teleport particles or hide wall leakage with a surface mesh. | Audit identities, moving-mouth crossings, corrections, final mass and impulse. A displaced cup must fail even with half the bottle discharged. |
| Attach the cap, hide a counter-torque support or snap back to the thread by time. | Check free-cap forces, base clearance, table load, right-hand unloading, relative rotation and screw reactions. Reject eccentric re-entry. |

### 6.4 Calibration basis and expert review

Packaging engineers can review cap torque and metrology staff can assess gravimetric volume. The source 49.53% and peak torque serve as implementation references. Test the actual bottle and liquid independently.

### 6.5 Success and failure mechanisms

**Success**　Grip supports weight and torque. Relative rotation releases the screw. Timely feedback accommodates liquid in flight and alignment permits recapping.

**Failure**　Weak grip rotates the bottle with the cap. Excess squeeze buckles the wall. Surface collapse, late righting, cup offset or cross-threading cause underfill, spill or failed closure.

**Counterfactual**　Test without extra squeeze, with a displaced cup, no tilt, no fluid feedback or reduced left-hand counter-torque.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Bilateral tactile data, relative cap pose, liquid level or cup scale and available wrist loads. Keep future drops and particle truth hidden.

**Actions**　Control grasp, regrasp, tilt rate, early righting and re-entry.

**Reward and constraints**　Reward genuine opening, net capture and recapping. Penalize crushing, leaks, hand penetration and spill independently. Time elapsed cannot satisfy a gate.

**Evaluation**　Compare timed pouring, flux feedback and staged policies. Hold out mouth, fill, slipperiness and delay. Pass conservation and held-out flow first. Then transfer low-cost training policies to two-way coupling and hardware.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** 026f3881<br>Monolithic · Warp PBF | Source task<br>Published reference process and its original scoring conventions. | Of 3,973 particles, 1,968 entered the cup and 2,005 remained. Collected 145.81 mL (49.53%) with no spill. | Dedicated Monolithic fork of Newton. Also uses external Warp PBF. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/cola-pour-bimanual) · [Source artifact manifest](../../evidence/monolithic/C02.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/demos/pour/cola-pour-glass.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>Four-pad indentation of a 336-node, 624-face bottle with hydrostatic controls. | Indentation is comparable but all four pad reactions are high. | Log dents and radial loads separately. Doubling contact stiffness versus halving modulus differs by just 0.00143 mm in indentation, yet forces differ almost twofold. | [Newton trial records](../../evidence/newton/C02.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **Newton** 1.9.0<br>SolverMuJoCo CPU · mujoco-core 4.1.0 | Subtask trial<br>89 coaxial engaged-thread tests. Free separation and re-entry remain untested. | Relative opening 270.06° and lift about 4.490 mm. Removing left-hand resistance nearly eliminates relative rotation. | Three degrees of freedom, a scalar joint equality and finite stops. | [Newton trial records](../../evidence/newton/C02.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **Newton** 1.9.0<br>SolverImplicitMPM | Subtask trial<br>47 static and rigid-wall liquid trials. | In a 14 s window, a 0.025 s recovery time and disabled recovery yield 50.14% and 50.06% captured, with about 3 s difference in righting. | Mouth flux feedback with a separate geometric inventory. | [Newton trial records](../../evidence/newton/C02.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **Newton** 1.9.0<br>SolverCoupledProxy · SolverVBD · SolverImplicitMPM | Diagnostic<br>54 experimental moving-wall coupling trials. | With a 0.8 s window and 1.25 ms step, 15 particles cross the radial boundary at rest and 18 under 1 N per side. | Separate diagnostics filter grid location and voxel allocation. At 0.625 ms location filtering alone removes crossings but leaves 23.50% regional hydrostatic force error. | [Newton trial records](../../evidence/newton/C02.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) · [52 additional coupling diagnostics](../../evidence/newton/coupling-diagnostics.csv) · [Hydrostatic load audit](../../evidence/newton/hydrostatic.csv) |
| **MuJoCo** 4.0.1<br>MuJoCo CPU · Warp PBF | Task archive<br>Equivalent hold and cap motion. Warp advances the fluid separately. | 1,977 / 3,973 particles reach the cup (146.47 mL). Scale increase is only 0.668 N against 2.974 N expected. | Ideal hand constraints and external particle feedback. The bottle lifts and opens even without pads. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C02.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 201 records, 88 passed local gates and 113 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C02.json)

### Local indentation and reaction

| Condition and ID | Hz / iter. | Local | Four regrip dents / mm | Four regrip forces / N | Recovery error / mm |
| --- | --- | --- | --- | --- | --- |
| Full surface contact<br>`shell-v1/02-nominal` | 800 / 48 | Pass | 4.450 / 6.314 / 3.094 / 6.026 | 17.67 / 83.01 / 41.60 / 99.83 | 0.010 |
| Double contact stiffness<br>`shell-v1/02-high_ke` | 800 / 48 | Pass | 4.581 / 6.715 / 3.388 / 6.546 | 16.40 / 86.46 / 39.30 / 109.98 | 0.010 |
| Half shell modulus<br>`shell-v1/02-low_E` | 800 / 48 | Pass | 4.581 / 6.714 / 3.387 / 6.544 | 8.22 / 43.31 / 19.72 / 55.10 | 0.010 |
| Vertices only<br>`shell-v1/02-vertices` | 800 / 48 | Fail | 3.035 / 3.585 / 1.239 / 3.275 | 18.16 / 48.95 / 22.62 / 46.70 | 0.010 |
| No extra regrip<br>`shell-v1/02-no_extra` | 800 / 48 | Fail | 2.146 / 2.735 / 1.343 / 2.708 | 12.52 / 25.94 / 34.90 / 32.29 | 0.011 |

Finger order follows the archive. Similar dents can hide a nearly twofold difference in load. Prescribed fingertip motion yields simulated reactions. Hardware capacity of the Allegro hand remains unknown.

### Engaged thread · open, unload for a new grip and reverse to tighten

| Condition and ID | Hz / iter. | Local | Relative opening / ° | Lift / mm | Peak bottle yaw / ° | Peak thread torque / mN·m | Left-hand resistance / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stiff stop<br>`screw-v1/02s-coarse` | 1000 / 32 | Pass | 270.10 | 4.491 | 1.29 | 75.18 | 100.0 |
| Stiff stop, half step<br>`screw-v1/02s-nominal` | 2000 / 32 | Pass | 270.06 | 4.490 | 1.30 | 127.80 | 100.0 |
| Stiff stop, quarter step<br>`screw-v1/02s-half` | 4000 / 32 | Pass | 270.03 | 4.490 | 1.30 | 235.15 | 100.0 |
| Finite stop<br>`screw-stop/02s-nominal` | 2000 / 32 | Pass | 270.00 | 4.489 | 1.30 | 41.92 | 100.0 |
| Finite stop, half step<br>`screw-stop/02s-k50-4000Hz` | 4000 / 32 | Pass | 270.00 | 4.489 | 1.30 | 41.53 | 100.0 |
| Finite stop, quarter step<br>`screw-stop/02s-k50-8000Hz` | 8000 / 32 | Pass | 270.00 | 4.489 | 1.30 | 41.54 | 100.0 |
| No left-hand resistance<br>`screw-v1/02s-no-left` | 2000 / 32 | Fail | -1.7e−8 | −0.011 | 274.20 | 13.10 | 0.0 |
| Weaker right grip<br>`screw-v1/02s-weak-right` | 2000 / 32 | Fail | -4.5e−9 | −0.011 | 0.51 | 13.61 | 0.0 |
| No screw pair or axial load<br>`screw-v1/02s-no-screw` | 2000 / 32 | Fail | 270.06 | 0.000 | 1.30 | 124.14 | 100.0 |
| Change lead<br>`screw-v1/02s-wrong-lead` | 2000 / 32 | Fail | 270.06 | 3.365 | 1.30 | 127.75 | 100.0 |
| Lower equality impedance<br>`screw-v1/02s-softer` | 2000 / 32 | Fail | 270.06 | 3.960 | 1.30 | 127.80 | 100.0 |

The right hand tracks angle with limited torque. Thread reaction includes friction and stops. The left-hand resistance fraction uses samples above 15 mN·m in absolute reaction and defaults to zero without eligible samples. An overly stiff stop passes one behavioral check but fails peak stability across time steps.

### Pouring from a rigid bottle

| Condition and ID | Hz / iter. | Local | In cup / % | In bottle / % | Elsewhere / % | Righting trigger / s | In cup without crossing mouth | Static level change / mm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Early short window<br>`mpm-pour/02w-nominal` | 400 / 50 | Fail | 46.14 | 53.51 | 0.35 | −1.000 | — | 5.435 |
| 14 s baseline<br>`mpm-extended/02r-nominal` | 400 / 50 | Pass | 50.14 | 49.81 | 0.05 | 8.200 | 0 | 2.105 |
| Volume recovery off<br>`mpm-extended/02r-no-recovery` | 400 / 50 | Pass | 50.06 | 49.94 | 0.00 | 11.190 | 0 | 5.435 |
| Half step<br>`mpm-extended/02r-half` | 800 / 50 | Pass | 50.77 | 49.23 | 0.00 | 8.930 | 0 | 1.503 |
| 0.7 mm wall<br>`mpm-extended/02r-thin` | 400 / 50 | Pass | 50.42 | 49.51 | 0.08 | 8.550 | 0 | 4.182 |
| Thin wall, half step<br>`mpm-extended/02r-thin-half` | 800 / 50 | Pass | 50.29 | 49.48 | 0.23 | 9.080 | 0 | 3.182 |
| Move cup away<br>`mpm-extended/02r-offset` | 400 / 50 | Fail | 0.00 | 49.28 | 50.72 | 8.430 | 0 | 2.191 |
| Finer fluid grid<br>`mpm-extended/02r-fine` | 400 / 50 | Pass | 50.15 | 49.83 | 0.01 | 7.510 | 0 | 2.758 |
| Finest fluid grid<br>`mpm-extended/02r-finer` | 400 / 50 | Pass | 49.87 | 50.13 | 0.00 | 7.130 | 0 | 2.653 |
| Recovery off, half step<br>`mpm-extended/02r-no-recovery-half` | 800 / 50 | Pass | 49.69 | 50.26 | 0.05 | 10.600 | 0 | 3.909 |
| Finer grid, half step<br>`mpm-extended/02r-fine-half` | 800 / 50 | Pass | 50.09 | 49.80 | 0.10 | 7.640 | 0 | 2.144 |
| Finest grid, half step<br>`mpm-extended/02r-finer-half` | 800 / 50 | Pass | 50.04 | 49.95 | 0.01 | 7.210 | 0 | 1.983 |
| No tilt<br>`mpm-extended/02r-no-tilt` | 400 / 50 | Fail | 0.00 | 100.00 | 0.00 | −1.000 | 0 | 2.156 |
| Independent repeat<br>`mpm-extended/02r-repeat` | 400 / 50 | Pass | 50.47 | 49.51 | 0.03 | 8.240 | 0 | 2.103 |

Initial fluid volume is fixed. The early short window provides less opportunity to stop. In the 14 s runs every particle is checked against the mouth plane and inner radius plus 0.2 mm. No final-frame relocation into the bottle or cup is allowed.

### Two-way force transfer between water and a thin wall

| Condition and ID | Hz / iter. | Local | Late support / N | Most escaped particles | Max wall motion / mm | Fluid impulse error / % | Lagged feedback error / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Static, 0.4 s<br>`proxy-water/02c-nominal` | 400 / 32 | Pass | 2.982 | 0 | 0.397 | 0.0006 | 1.5e−6 |
| Static, half step<br>`proxy-water/02c-half` | 800 / 32 | Fail | 2.973 | 3 | 0.320 | 0.0003 | 8.3e−7 |
| 4 N per side<br>`proxy-water/02c-press` | 400 / 32 | Fail | 3.737 | 0 | 19.087 | 0.0025 | 0.00001 |
| 4 N, half step<br>`proxy-water/02c-press-half` | 800 / 32 | Fail | 3.437 | 3 | 15.932 | 0.0016 | 4.0e−6 |
| Feedback off<br>`proxy-water/02c-one-way` | 400 / 32 | Fail | 2.957 | 1985 | 0.017 | 0.0038 | 217.66723 |
| Remove base<br>`proxy-water/02c-no-base` | 400 / 32 | Fail | 3.002 | 1519 | 0.346 | 0.0017 | 1.1e−6 |
| Extend to 0.8 s<br>`proxy-bench/02d-nominal` | 400 / 32 | Pass | 2.974 | 0 | 0.440 | 0.0004 | 1.5e−6 |
| Extended, half step<br>`proxy-bench/02d-half` | 800 / 32 | Fail | 2.978 | 15 | 0.318 | 0.0003 | 7.7e−7 |
| Extended, 1 N per side<br>`proxy-bench/02d-press` | 400 / 32 | Pass | 2.975 | 0 | 7.615 | 0.0005 | 1.9e−6 |
| Extended, 1 N, half step<br>`proxy-bench/02d-press-half` | 800 / 32 | Fail | 2.976 | 18 | 6.414 | 0.0004 | 1.3e−6 |
| Extended, 4 N per side<br>`proxy-bench/02d-large` | 400 / 32 | Pass | 2.965 | 0 | 19.085 | 0.0015 | 3.4e−6 |
| Extended, recovery off<br>`proxy-bench/02d-no-recovery` | 400 / 32 | Pass | 2.975 | 0 | 0.415 | 0.0004 | 1.4e−6 |
| Staggered<br>`proxy-bench/02d-stg-static` | 400 / 32 | Fail | 2.578 | 2517 | 0.197 | 0.0169 | 7.3e−7 |
| Staggered, feedback off<br>`proxy-bench/02d-stg-static-one-way` | 400 / 32 | Fail | 2.582 | 2529 | 0.017 | 0.0168 | 186.43681 |
| Proxy mass ×5/9<br>`proxy-mass/02d-m055` | 400 / 32 | Pass | 2.974 | 0 | 0.425 | 0.0004 | 1.4e−6 |
| Proxy ×1.8, half step<br>`proxy-mass/02d-m18-half` | 800 / 32 | Fail | 2.982 | 0 | 0.334 | 0.0003 | 8.9e−7 |
| Proxy ×1.8, half step, 1 N<br>`proxy-mass/02d-m18-press-half` | 800 / 32 | Fail | 2.972 | 0 | 6.414 | 0.0004 | 1.3e−6 |
| Proxy ×1.8, quarter step<br>`proxy-mass/02d-m18-quarter` | 1600 / 32 | Fail | 2.976 | 2 | 0.210 | 0.0001 | 4.4e−7 |
| Proxy ×3, quarter step<br>`proxy-mass/02d-m3-quarter` | 1600 / 32 | Pass | 2.976 | 0 | 0.198 | 0.0001 | 4.6e−7 |
| Original ratio, quarter step<br>`proxy-mass/02d-unscaled-quarter` | 1600 / 32 | Fail | 2.975 | 6 | 0.207 | 0.0001 | 4.4e−7 |
| Original ratio, quarter step, 1 N<br>`proxy-mass/02d-unscaled-press-quarter` | 1600 / 32 | Fail | 2.975 | 5 | 4.478 | 0.0002 | 8.3e−7 |

Pointwise feedback error compares the VBD input at step k with the mapped MPM load at k−1, normalized by water weight. The last windows are 0.32–0.40 s for 0.4 s runs and 0.60–0.80 s for 0.8 s runs. Check momentum changes while still moving.

### Repeated exchanges within one moving-wall step · 0.4 s

| Condition and ID | Hz / iter. | Local | Escaped particles | Late support / N | Late level change / mm | Transfer error / % | Late pointwise difference / % | Late resultant difference / % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 exchange<br>`proxy-iteration/02e-once` | 400 / 32 | Fail | 0 | 2.982 | 3.706 | 1.5e−6 | 12.421 | 2.388 |
| 1, half step<br>`proxy-iteration/02e-once-half` | 800 / 32 | Fail | 3 | 2.974 | 7.769 | 8.2e−7 | 7.862 | 2.126 |
| 2 exchanges<br>`proxy-iteration/02e-nominal` | 400 / 32 | Pass | 0 | 2.977 | 2.699 | 1.5e−6 | 2.999 | 0.621 |
| 2, half step<br>`proxy-iteration/02e-half` | 800 / 32 | Fail | 2 | 2.976 | 7.690 | 8.3e−7 | 3.990 | 1.519 |
| 2, 4 N<br>`proxy-iteration/02e-press` | 400 / 32 | Fail | 0 | 3.679 | 17.572 | 4.9e−6 | 15.768 | 2.400 |
| 2, 4 N, half step<br>`proxy-iteration/02e-press-half` | 800 / 32 | Fail | 3 | 3.376 | 6.204 | 4.0e−6 | 7.144 | 1.159 |
| 2, relaxation 0.5<br>`proxy-iteration/02e-relax` | 400 / 32 | Pass | 0 | 2.981 | 3.641 | 0.00001 | 6.159 | 0.473 |
| 2, relaxation 0.5, half step<br>`proxy-iteration/02e-relax-half` | 800 / 32 | Fail | 3 | 2.973 | 7.829 | 0.00001 | 5.407 | 0.795 |
| 3, half step<br>`proxy-iteration/02e-three-half` | 800 / 32 | Fail | 2 | 2.978 | 7.422 | 8.0e−7 | 3.379 | 1.266 |
| 3, relaxation 0.5, half step<br>`proxy-iteration/02e-three-relax-half` | 800 / 32 | Fail | 2 | 2.981 | 7.530 | 0.00001 | 3.686 | 0.581 |
| 2, relaxation 0.5, 4 N, half step<br>`proxy-iteration/02e-press-relax-half` | 800 / 32 | Fail | 3 | 3.409 | 6.370 | 0.00001 | 13.537 | 2.098 |
| Feedback off<br>`proxy-iteration/02e-one-way` | 400 / 32 | Fail | 1985 | 2.976 | 48.577 | 0.00000 | 194.596 | 100.066 |

Record shell input A and mapped fluid load H at each exchange. The next input should equal wH+(1−w)A. Sum pointwise norms before normalization for the local gap. Take the norm after summation for the resultant gap. Both use water weight and the 0.32–0.40 s window. Local residuals may cancel.

## Video and projection errors

Free wall nodes in the 1.32–3.68 s squeeze close-up share the source bottle transform. Only local deformation is compared.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　P95 distance from the bright green middle-finger contour to the predicted section · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| Wall indentation<br>`shell-v1/02-nominal` | 1.116 | 0.235 | 1.618 | 2.280 | 59 | [Projection](../../evidence/projection/02-02-nominal-shell-v1.csv) · [Pixels](../../evidence/pixels/02-02-nominal-shell-v1.csv) |
| Stiffer contact<br>`shell-v1/02-high_ke` | 0.695 | 0.146 | 1.618 | 1.816 | 59 | [Projection](../../evidence/projection/02-02-high_ke-shell-v1.csv) · [Pixels](../../evidence/pixels/02-02-high_ke-shell-v1.csv) |
| Lower modulus<br>`shell-v1/02-low_E` | 0.696 | 0.146 | 1.618 | 1.817 | 59 | [Projection](../../evidence/projection/02-02-low_E-shell-v1.csv) · [Pixels](../../evidence/pixels/02-02-low_E-shell-v1.csv) |

Upper right rendered cross-section at 2.11 px/mm. Line width of three pixels, dashed lines and compression affect the estimate.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C02/run_newton.py --protocol 02s-stop --variant nominal --out work/C02
python runners/newton/cases/C02/score.py work/C02 --out work/C02/rescore.json
```

`screw-stop/02s-nominal` · Pass → Pass · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `open_max_deg` | 270.0001 | 270.0001 |
| `open_lift_m` | 0.004489172 | 0.004489172 |
| `thread_peak_Nm` | 0.0419229 | 0.0419229 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[02](../../evidence/protocols/02.json) · [02c](../../evidence/protocols/02c.json) · [02d](../../evidence/protocols/02d.json) · [02e](../../evidence/protocols/02e.json) · [02r](../../evidence/protocols/02r.json) · [02s](../../evidence/protocols/02s.json) · [02w](../../evidence/protocols/02w.json) · [02d-mass](../../evidence/protocols/02d-mass.json) · [02s-grid](../../evidence/protocols/02s-grid.json) · [02s-stop](../../evidence/protocols/02s-stop.json) · [02w-pack](../../evidence/protocols/02w-pack.json) · [02w-pour](../../evidence/protocols/02w-pour.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C02.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/cola-pour-bimanual) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C02.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C02.json) | Free wall nodes in the 1.32–3.68 s squeeze close-up share the source bottle transform. Only local deformation is compared. |
| [ASTM D2063/D2063M-24](https://store.astm.org/d2063_d2063m-24.html) | Guidance for test design. The actual part awaits physical review. |
| [NISTIR 7383 (2019)](https://doi.org/10.6028/NIST.IR.7383-2019) | Guidance for test design. The actual part awaits physical review. |
| [52 additional coupling diagnostics](../../evidence/newton/coupling-diagnostics.csv) | Separate from the 597 release trials. |
| [Hydrostatic load audit](../../evidence/newton/hydrostatic.csv) | Analytical reference without hardware data. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C02.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/demos/pour/cola-pour-glass.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
