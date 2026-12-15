# C08 · Fitting a coolant hose over two barbs

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Targeted checks**　VBD tetrahedra and four sliding fingers distinguish near seating from far failure.

**Key evidence**　The far grip gives a worst gap of 2.99 mm versus 4.89 mm in the archive, with low thrust as well.

**Current limitation**　The two classes agree, but quantitative transfer is rejected.

**First measurement**　Measure three interface pulls and hold out a grip distance

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Two FR3 arms hold a hollow coolant hose already guided 4 mm onto the nose. Apply the same stroke with the front gripper 53 mm or 148 mm from the mouth. Cross both barbs, retract lightly, release and withdraw. Check whether the full rim stays close to the stop.

**Initial conditions**　The hose is 230 mm long with 20 mm bore and 28 mm outer diameter. It starts 4 mm onto the fitting with about 1° of yaw, supported by a plate. Rear grip distance is 192 mm. Change only the front grip.

**Boundary and actuation**　The fitting and support are fixed along an insertion axis of +X. The hose is free. Compare replay of 8 rigid faces with a force-control approximation using 4 sliding fingers. Command 7 N per finger. Measure actual lateral force, fitting reaction and axial thrust separately.

![Archived simulation keyframes](../../evidence/video/C08.jpg)

[Video source](../../evidence/video/C08.mp4) · [Frame clock](../../evidence/video/C08-clock.csv) · 7 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C08.zh.vtt) · [English stage subtitles](../../evidence/video/C08.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Two FR3 arms and wrist mounts**<br>Joint angles and rates, tool poses, aperture and measured drive and external loads. | Articulated rigid | **Model**　Production arms with station-specific tooling. FR3 assets or kinematics exist. Calibration and fit tolerances are missing.<br>**Physics**　Rigid links. Check pads and coatings.<br>**Open**　Wrist compliance, payload, bandwidth and pad friction. |
| **Four fingers and eight inclined faces**<br>One slide per finger. Record opening, lateral force, axial resultant and material slip. | Articulated rigid | **Model**　Commercial hands with custom V faces. Offsets, boxes and grip locations exist. Missing pad and servo characterization.<br>**Physics**　Rigid faces with effective friction.<br>**Open**　Friction, indentation, drive lag and synchronization. |
| **Hollow hose**<br>45 axial rings with 20 points on each wall per ring, 1800 free nodes and 5280 tetrahedra. Track winding at both crests, bulge, flattening, shortening and slip. | 3D tet | **Model**　Standard product category without part or lot ID. Annular section, axial spacing and mesh are known. No braid or tolerance drawings.<br>**Physics**　Homogeneous demo elastomer with E=0.45 MPa, ν=0.39 and ρ=1100 kg/m³. Compound and reinforcement unconfirmed.<br>**Open**　Radial and axial stiffness differences, wetting, residual strain and viscoelasticity. |
| **Twin barbs and stop**<br>Peaks lie 12.5 and 25.5 mm from the nose with diameters 21.9 and 22.9 mm. Stop at 38 mm. Record worst rim gap and both supports. | Rigid | **Model**　Thermal-management fitting shape, no part number. Bored revolved profile. No tip radii, coating or inspection report.<br>**Physics**　Approximate the hard fitting as rigid.<br>**Open**　Finish, friction, radii and actual interference. |
| **Narrow support**<br>Gravity loads the plate. Record normal support, tangential resistance and jaw clearance. | Rigid | **Model**　Station-specific fixture. Box dimensions exist. Flatness is unmeasured.<br>**Physics**　Start with a hard surface.<br>**Open**　Friction, lubrication, compliance and tilt. |

## 3 Physics and response

**Action, loads and response**　V-shaped pads convert pinch into axial friction. The rim expands over the crests. Interference, friction and elastic recovery control passage and retention. With a distant grip the span can consume travel through compression, bowing and slip.

**Model**　Use VBD hollow tetrahedra with both walls and annular ends. Arm paths drive fixture centers. Set each sliding joint PD target to the current opening minus F/k, retaining damping. Separate grip, plate and fitting friction. Intersect the inner-wall triangles with each crest section before computing winding.

**Omitted effects**　Initial alignment, internal fluid, pressure, clamps, leakage, long-term creep and damage are excluded. Reinforced hose needs more than homogeneous rubber for prediction. Light retraction and geometric retention cannot establish rated pull-out strength or sealing.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Adapter | Four prismatic joints and material-pair contact | Separate motor command, lateral reaction, thrust and slip. Blend position into closing force. Set independent fitting, plate and jaw friction. | Check 4 responses and off-axis error during holds. Motor targets cannot overwrite hose pose. Freeze parameters across grips. |
| Configuration | Surface contact, barb profile and inner mesh | Refine both wall orientations, crest tips and roots. Check distances against the analytical profile. Separate geometric gap and collision skin. | Check penetration, peaks, worst gap and volume for one-barb advance and pullback. Reject vertex-only seating with penetration. |
| Conditional kernel work | Directional reinforcement and surface integration | If one fit fails both cases, characterize coupons first. Add hoop and axial fibers and viscoelasticity only with evidence of reinforcement. For discretization-dominated force, use area-weighted inner-wall contact and local substeps. | Validate tension, ring expansion, compression and blind tests at both grips. Recheck radial force, crest positions, slip and front bow. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Grip after lead-in**<br>0–0.32 s | Close around the aligned hose and transition gradually to force control. | Each lateral closing command is 7 N. Inclined faces generate normals and the plate supports weight. | Verify four actual reactions. The rim starts clear of the stop.<br>Measure opening and lateral force individually. Distinguish 7 N per finger from face normal and axial thrust. |
| **Advance together**<br>0.32–1.38 s | Move both centers 38 mm along +X. | Friction from four fingers drives the hose against fitting and plate reactions. The front span compresses. | Cross both crests in order. Separate shortening, bending and jaw slip.<br>Negate the sum of X reactions on the fingers. Zero front marker offset relative to the jaw at stroke start. |
| **Hold against stop**<br>1.38–1.53 s | Maintain pose and grip. | Stop pressure, recovery and static friction redistribute. | The lagging edge must also approach the stop.<br>During 0.32–1.53 s compute g(t)=38 mm−minᵢ xᵢ over both mouth rings. |
| **Light pullback**<br>1.53–1.7 s | Reverse both grippers 1.5 mm. | Reversed shear acts against barb backs and interference. | Separate true mouth retreat from hose extension and jaw slip.<br>Measure actual jaw retreat, mean rim retreat and holding force on a common clock. |
| **Open, retreat and hold**<br>1.82–2.75 s | Open at 1.82 s. Lift away over 2.08–2.38 s, then remain clear. | Finger forces decay, leaving internal stress, weight, support and barb reactions. | Both crests stay enclosed with the maximum stop gap within tolerance throughout.<br>Inspect worst sections over 2.38–2.75 s along with residual grip, penetration and volume ratio. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Hose dimensions, wall thickness, crest diameters and misalignment**<br>m, deg | Gauges, profilometry and a circumferential scan.<br>Travel at crest passage, stop margin and one-sided lip folding. | The outline shows mouth and grips. Hidden walls require sections or a transparent surrogate. | Measure interference and vary initial angle and lead-in. Reimage the entire rim. | Tuning μ to hit an endpoint when alignment or tolerance error exceeds the required gap. |
| **Hoop stiffness, axial compression, bending and hysteresis**<br>Pa, N/m, N·m² | Expansion, shortening, flattening and bending tests on the same hose.<br>Crest thrust, marker shortening, bow and recovery after release. | Markers separate shortening from slip. A single end view cannot separate radial and axial laws. | Test two free lengths and two rates. Hold an unused hose out for external validation. | One E fails to explain expansion and shortening or parameters change with grip location. |
| **Fitting, jaw and plate friction**<br>1 | Start at 0.48 for each. Verify candidates with independent pulls and simplified assembly.<br>Stop gap, peak thrust, slip and maximum front-span bow. | Material markers constrain slip. Loads are needed for resistance. | Drag on plate, pull through jaws and insert over one barb. Fit near, freeze and test far and at half step. | Gap passes but thrust, slip or bow exceed resolution limits, or fitting friction changes between cases. |
| **Drive gain, grip force and synchronization**<br>N/m, N, s | Unloaded steps and an instrumented grip block.<br>Lateral forces, lost travel and phase offset. | Video shows aperture, displacement and phase. Commands alone give no measured load. | Measure finger force and plate deflection at several commands. Retest both locations at 7 N. | Replaying eight face poses as constant force or meeting lateral load while missing axial motion. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Worst stop gap<br>`gap_max_m` | m | 240 | Multiview imaging or profilometer | Stop coordinate minus x of the rearmost rim point along +X. |
| Axial thrust<br>`axial_N` | N | 2000 | Wrist or gripper load cells | Gripper-on-hose resultant along +X corrected for weight and tool inertia. |
| Weakest lateral grip<br>`min_grip_N` | N | 1000 | Four finger load cells | Minimum lateral compressive reaction across four fingers. Store each separately. |
| Front grip slip<br>`slip_m` | m | 240 | Hose markers and jaw encoder | Material x minus front jaw x relative to the difference at stroke start. |
| Maximum front bow<br>`bow_m` | m | 240 | Synchronized stereo | Largest normal distance from the span centerline to the line from mouth to front grip center. |
| Front-span shortening<br>`shortening_m` | m | 240 | Material markers | Initial arc length minus current arc length of the same material interval. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Minimum full-rim stop gap during advance ≤1.5 mm and maximum during the released hold ≤2 mm. Each crest section must have winding one and minimum radial margin &gt;−0.55 mm. Residual grip &lt;0.02 N. With parameters fixed, reproduce near seating and far failure.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Check det(F)&gt;0.2, both wall surfaces and stop geometry every step. Require sampled fitting and plate overlap each &lt;0.6 mm, jaw overlap &lt;1 mm and no jaw–plate contact. Sweep step, surface density, skin and capacity. Missing closed section loops fail. |
| Validation | Hold out grip location and force together. Compare four reactions, two axial peaks and work, pullback, slip, shortening, bow and worst edge. Check penetration and force balance before transfer. The current comparison uses simulation targets only. |
| Uncertainty Quantification | Propagate dimensions, interference, material, grip bias, three frictions and timing together. Report seating probability versus grip distance with uncertainty bands and misclassification under repeats. Two locations cannot establish a single transition. |
| Dynamics | Separate thrust from pinch. Resolve front travel into rim advance, projected shortening and signed slip. Balance gravity, support and contacts with free-hose momentum. Compare peak heights, impulse and displacement at both crests. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Bind hose to the hand or attract the released rim to the stop. | Only grippers are driven. Keep every hose node free. Zero grip friction and low grip controls should impair advance. |
| Inspect only the leading edge or the second crest. | Score the lagging edge, entire free hold, winding at each crest, radial margins and penetration. |
| Present prescribed finger poses as force control or change the material for the far grip. | Record actual loads and gains. Hold material, friction, support, advance and initial state fixed except for the front grip. |

### 6.4 Calibration basis and expert review

Thermal assembly guides can check the intended passage and seating sequence. Tolerances, grip limits, thrust and rated retention require a specific part and rig. The 2 mm gate applies to this demonstration.

### 6.5 Success and failure mechanisms

**Success**　A near grip shortens the compressed span and directs more stroke into advance. Interference and friction retain the hose beyond both crests.

**Failure**　A distant grip may compress and bow the hose while the hands finish their stroke. Excess friction, weak grip or folded lips can give a similar endpoint.

**Counterfactual**　Change only grip location at equal stroke, force and material, then remove jaw friction. If the far case succeeds, inspect stiffness, slip and transfer from near.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Wrist and finger forces, hand poses, visible rim and hose markers.

**Actions**　Choose grip location, relative hand speed, lateral force, pause and regrasp.

**Reward and constraints**　Reward full passage, seating and released retention. Limit load, flattening, lip folding, penetration and retries.

**Evaluation**　Compare fixed 53 mm, 148 mm and axial feedback baselines. Hold out intermediate grips, hose lots and finishes. Track seating, force, false decisions and retry cost.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | Both cover the two crests. Near and far gaps are 0.402 and 4.894 mm with peak forces of 11.46 and 11.21 N. The far grip misses the stop. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-coolant-hose) · [Source artifact manifest](../../evidence/monolithic/C08.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-coolant-hose/media/dual-franka-coolant-hose.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>Hollow tetrahedral hose and four sliding fingers. Fit the near grip and freeze fitting friction at 0.24 for the far grip. | VBD tetrahedra and four sliding fingers distinguish near seating from far failure. | Set slider targets from current position minus F/k. Grip and plate friction are both 0.48. Near and far peaks are 9.47 and 9.36 N at 1,920 Hz. | [Newton trial records](../../evidence/newton/C08.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) · [Near-to-far quantitative transfer](../../evidence/newton/08-transfer.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 40 records, 6 passed local gates and 34 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C08.json)

### Fit at the near grip and freeze for the far grip

| Condition and ID | Hz / iter. | Local | Worst hold gap / mm | Peak push / N | Max slip / mm | Max bow / mm | Resultant error / weight / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Prescribed gap, near<br>`soft-refine/08-hz1920-i48` | 1920 / 48 | Fail | 2.922 | 15.232 | 3.598 | 0.421 | 6.669 |
| Prescribed gap, far<br>`soft-refine/08-hz1920-far` | 1920 / 48 | Fail | 8.059 | 14.427 | 1.255 | 1.756 | 7.107 |
| Force control, original friction, near<br>`hose-drive/08j-nominal` | 1920 / 48 | Fail | 7.588 | 13.982 | 8.704 | 0.374 | 6.849 |
| μ=0.16, near<br>`hose-drive/08j-fit16-near` | 1920 / 48 | Pass | 0.486 | 9.376 | 1.889 | 0.274 | 6.663 |
| μ=0.16, far<br>`hose-drive/08j-fit16-far` | 1920 / 48 | Pass | 0.624 | 7.699 | 0.243 | 1.099 | 6.757 |
| μ=0.24, near<br>`hose-drive/08j-fit24-near` | 1920 / 48 | Pass | 0.494 | 9.472 | 2.146 | 0.296 | 6.844 |
| μ=0.24, far<br>`hose-drive/08j-fit24-far` | 1920 / 48 | Fail | 2.992 | 9.363 | 0.474 | 1.262 | 6.799 |
| μ=0.24, near, half step<br>`hose-transfer/08j-nominal` | 3840 / 48 | Pass | 0.487 | 9.508 | 2.098 | 0.304 | 1.631 |
| μ=0.24, far, half step<br>`hose-transfer/08j-far` | 3840 / 48 | Fail | 2.987 | 9.384 | 0.472 | 1.215 | 1.382 |
| No grip control<br>`hose-drive/08j-gripless` | 1920 / 48 | Fail | 29.665 | 3.184 | 33.418 | 0.494 | 7.937 |

Every row is scored for full seating. Failure at the far grip is an expected control. Both grips seat at μ=0.16, which fails to explain their difference.

## Video and projection errors

Middle cutaway. Match material points on the same visible half of the tube, comparing each grip against its own source.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　Right edge of the cyan hose mouth in cutaway · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| Near<br>`hose-transfer/08j-nominal` | 0.648 | 0.333 | 0.654 | 0.740 | 67 | [Projection](../../evidence/projection/08-08j-nominal-hose-transfer.csv) · [Pixels](../../evidence/pixels/08-08j-nominal-hose-transfer.csv) |
| Far<br>`hose-transfer/08j-far` | 3.760 | 1.512 | 0.611 | 4.780 | 67 | [Projection](../../evidence/projection/08-08j-far-hose-transfer.csv) · [Pixels](../../evidence/pixels/08-08j-far-hose-transfer.csv) |
| No grip<br>`hose-drive/08j-gripless` | 62.722 | 25.126 | 0.654 | 57.818 | 67 | [Projection](../../evidence/projection/08-08j-gripless-hose-drive.csv) · [Pixels](../../evidence/pixels/08-08j-gripless-hose-drive.csv) |

Locate the rightmost valid column between the cyan wall and metal. Barbs and highlights affect the estimate. The internal seal remains unobserved.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C08/run_newton.py --protocol 08-refine --variant nominal --out work/C08
python runners/newton/cases/C08/score.py work/C08 --out work/C08/rescore.json
```

`soft-refine/08-nominal` · Fail → Fail · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `hold_max_gap_m` | 0.007962917 | 0.007921164 |
| `peak_push_N` | 18.14855 | 18.29957 |
| `hold_force_error_over_weight` | 9.971744 | 9.880969 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[08](../../evidence/protocols/08.json) · [08j](../../evidence/protocols/08j.json) · [08-refine](../../evidence/protocols/08-refine.json) · [08j-transfer](../../evidence/protocols/08j-transfer.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C08.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-coolant-hose) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C08.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C08.json) | Middle cutaway. Match material points on the same visible half of the tube, comparing each grip against its own source. |
| [Parker thermal management hose assembly, p. 5](https://www.parker.com/content/dam/Parker-com/Literature/Hose-Products-Division/Websphere-Supporting-Literature/FCG_HPD-Thermal-Management-Hoses-Bulletin.pdf#page=5) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Near-to-far quantitative transfer](../../evidence/newton/08-transfer.json) | A holdout check between simulations. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-coolant-hose/media/dual-franka-coolant-hose.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
