# C04 · Dual-arm cable routing around three posts

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Migrate first**　VBD rods reproduce routing order and holding with endpoint inputs only.

**Key evidence**　The middle post holds 7.45 N at 36 segments and 5.47 N at 72, versus 5.09 N in the archive.

**Current limitation**　Segmentation changes reactions and crossing checks. Full-arm grasp dynamics are outside the rig.

**First measurement**　Reverse around one post and measure all three supports independently

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Two FR3 arms start with one end each. The left pays out cable. The right routes it over the first post, under the second and over the third. The left takes up slack. All three posts must stay loaded simultaneously with both arms holding.

**Initial conditions**　A 735 mm length of 12 mm cable lies in front of a vertical board. The board plane is XZ with center plane y=−66 mm. Use the first forward-kinematics sample for the clamped endpoints and distribute interior points uniformly on a straight line.

**Boundary and actuation**　Drive only endpoint positions. Ball joints allow free rotation. Disable self-contact and check crossings independently. Shoulders are fixed and frictionless at baseline. Both ends remain held. Retention after release is untested.

![Archived simulation keyframes](../../evidence/video/C04.jpg)

[Video source](../../evidence/video/C04.mp4) · [Frame clock](../../evidence/video/C04-clock.csv) · 7 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C04.zh.vtt) · [English stage subtitles](../../evidence/video/C04.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Two FR3 arms and terminal clamps**<br>Joint angles and rates, tool pose and aperture, drive and external loads when measured. | Articulated rigid | **Model**　Production arms with station-specific tooling. FR3 assets or kinematics exist. Station extrinsics and fit tolerances are missing.<br>**Physics**　Rigid links. Verify pad material and coating.<br>**Open**　Wrist compliance, payload, bandwidth and pad friction. |
| **Flexible round cable and jacket**<br>Track material centerline, twist, stretch, tension and moving material contact points. | 1D deformable | **Model**　Round section with no part number. Scripts and endpoint records give length, radius and inputs. No conductor or strand drawings.<br>**Physics**　Demo values are 0.085 kg/m, EA=350 N, EI=0.00065 N·m² and GJ=0.0005 N·m². These need measurement.<br>**Open**　Directional bending, core friction, terminal rotation, buckling and plasticity. |
| **Two end adapters**<br>Track tension, orientation and slip relative to jaws. | Rigid | **Model**　Demo fixtures with unspecified terminals. Two 288 Hz endpoint traces exist. Grip length and stiffness drawings are missing.<br>**Physics**　Approximate as rigid with a grip layer to characterize.<br>**Open**　End moment transmission, friction cone and strain relief. |
| **Vertical board and three double-shoulder guides**<br>Contact point, normal and three-axis reaction on each spherical shoulder. | Rigid | **Model**　Custom fixtures. Radius 39 mm. Centers offset ±18 mm in Y from the midplane. Post X locations are −145, 0, 145 mm and Z locations 659, 609, 659 mm. No tolerance drawings.<br>**Physics**　Smooth rigid posts at baseline. Coating or padding unknown.<br>**Open**　Roughness, fillets, eccentricity, friction and bracket compliance. |

## 3 Physics and response

**Action, loads and response**　Feed controls slack and tension. Bending, gravity and shoulder normals shape the route. Groove friction changes tension across a contact with direction. Static friction can make the response path dependent.

**Model**　Use VBD rods, paired spherical shoulders and ball-jointed ends. Allow interior segments to move in three dimensions. At each substep sum the two reaction vectors per post before taking the norm. Record side, plane offset and holding load. Grasp studies require explicit adapters and compliant jaws.

**Omitted effects**　Grasp acquisition, loss, arm dynamics and shape after release are excluded. Disabling self-contact applies only to routes without crossing. Friction, end moments and routing behind the board can redistribute tension.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration | Rods, double shoulders and end ball joints | Retain both shoulder reactions. Fix joint compliance during refinement. Record length error separately from axial stiffness. | Add zero, one and three posts in order. Require event order, force scale and sides to agree at two discretizations. |
| Adapter | Material arc and contact observations | Store each capsule interval &#91;s0,s1&#93;. Apply nonlocal gap tests beyond one diameter of rest separation. Check local folds by curvature, strain and reversal. Record post and terminal resultants. | Straight 36, 72 and 144 segment lines should be clear. A deliberately introduced distant crossing must be detected at all three resolutions. |
| Conditional kernel work | Rod-to-post contact allocation and friction history | If forces still jump at segment boundaries after material and refinement checks, group patches by arc and retain tangential history. Enable distant self-contact before studying crossings. | Drag slowly over a seam. Compare integrated impulse and maximum tension jump. Friction must oppose both directions without double counting. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Preposition and feed**<br>0–1.5 s | Reserve slack on the left and approach post 1 on the right. | End traction, gravity and bending. | A natural arc forms without prescribing the S shape.<br>Record terminal and material paths. Add terminal tension sensors. |
| **Over post 1**<br>1.5–2.8 s | Move the right end over post 1 while paying out on the left. | Normal support from post 1 and terminal traction. | Post 1 loads first.<br>Track the first crossing of 0.05 N by ‖F_A+F_B‖ at every step, using cable-on-post force. |
| **Under post 2**<br>2.8–4 s | Adjust slack to pass below post 2. | Reversed normal support and restoring bending. Measure tangential force if friction is present. | Post 2 loads next without shoulder escape.<br>Measure post 2 load, local arc length, routing sign and out-of-plane drift. |
| **Over post 3**<br>4–5.3 s | Route the right end over post 3 as the left follows. | Reaction at post 3 redistributes tension across spans. | Establish the over–under–over topology.<br>Track paid-out length, all post loads and material correspondence through occlusion. |
| **Take up slack and hold**<br>5.3–7 s | Retract slack and hold both ends. | End tension balances supports and weight. | All posts load together through the final 0.5 s as motion settles.<br>Compute minimum, mean and variation per post plus vector balance with end forces. Windows guide inspection. Loads trigger events. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Effective free length and terminal compliance**<br>m, N/m | Connector clamp datum and tension tests.<br>Three first-load times, final post loads and end forces. | Video resolves endpoints and midspan sag. Hidden clamp length can mimic axial stiffness error. | Zero clamps and retension at two slack settings. Synchronize end and base forces. | Adjusting length fits one post but leaves directional bias on the others. |
| **Axial EA and bending EI**<br>N, N·m² | Straight tension and three-point bending coupons.<br>Tension increments, midspan deflection and local curvature under varied take-up. | Calibrated images constrain arc and event order. Straight axial strain is often below resolution. | Test tension and bending separately, then apply several tension levels at fixed friction. | Load varies strongly with segmentation or a change in slack requires refitting EI. |
| **Groove friction and twist constraint**<br>1, N·m/rad | Single-post pulls and striped cable torsion. Baseline friction is zero.<br>Differential end tension, slip and hysteresis on reversal. | Markers distinguish material slip from shape change. One view cannot infer pressure. | Vary wrap angle, speed and direction while measuring both tensions and base wrench. | Inferring a unique friction coefficient below incipient slip or treating out-of-plane escape as planar sliding. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Left feed<br>`feed_m` | m | 240 | Endpoint encoder and material markers | Reference the physical adapter. Feeding toward the part is positive. |
| Left horizontal coordinate<br>`left_terminal_x_m` | m | 240 | Stereo and center marker | World X of the left adapter ball center. Right is positive. This checks boundary motion. X alone does not measure feed. |
| Post 1 resultant<br>`load_1_N` | N | 1000 | Base load cell | Norm of the vector sum on both shoulders of post 1 after static tare. |
| Post 2 resultant<br>`load_2_N` | N | 1000 | Base load cell | Norm of the vector sum on both shoulders of post 2 after static tare. |
| Post 3 resultant<br>`load_3_N` | N | 1000 | Base load cell | Norm of the vector sum on both shoulders of post 3 after static tare. |
| Maximum plane error<br>`out_of_plane_m` | m | 240 | Synchronized stereo | Maximum absolute centerline distance from y=−66 mm. |

## 6 Acceptance criteria

### 6.1 Task feasibility

First loading must follow 1→2→3. Every post must exceed 0.05 N at every step of 6.5–7 s. Preserve over–under–over with endpoint error &lt;0.1 mm, plane error &lt;2 mm, penetration &lt;3 mm, reconstructed strain &lt;5% and no distant-segment crossings.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Verify straight tensile response and symmetric frictionless single-post reactions. Sum shoulder vectors per post. Compare index-based exclusion to material arc-length exclusion in projected segment spacing. Inspect gaps and local folds independently. |
| Validation | Hold out one slack condition and pulling direction. Align endpoint commands and compare first contacts, holding loads, sides, midspans and lateral escape. Current force references come from historical simulation. |
| Uncertainty Quantification | Jointly vary length, post location, terminal compliance, EA and friction. Report simultaneous holding probability and a lower quantile of minimum load. Track plane and camera uncertainty separately from discretization bias. |
| Dynamics | For low friction, negligible bending and similar tensions, check one support against 2T sin(Δθ/2). In the full case balance endpoint forces, post loads and gravity with momentum. Opposing shoulder forces can cancel. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Pick each post peak at a different time. | Require concurrent thresholds at every substep in the common final window. |
| Pin interior nodes, assign reactions directly or route behind the board. | Drive only endpoints. Removing posts must eliminate their loads. Check offset and route signs. |
| Count opposing shoulder forces or adjacent capsule overlaps as independent evidence. | Sum vectors, then inspect arc-filtered projected segment distances, strain and solid geometry. |

### 6.4 Calibration basis and expert review

Fixture engineers can review groove shape, pitch and tolerances. Wiring specialists set tensile and bend limits. Measure post bases and terminals before interpreting absolute tension.

### 6.5 Success and failure mechanisms

**Success**　Enough feed allows routing. Take-up transfers tension through all deflections during the final hold.

**Failure**　Insufficient feed overloads an end or skips a post. Too much slack unloads the middle. Lateral drift escapes a shoulder. Excess static friction isolates tension.

**Counterfactual**　Remove post geometry to test zero load. Reverse final take-up with ends held and check loss of load after slackening.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Visible end poses, partial cable shape, three post locations and available end forces.

**Actions**　Command end velocities, feed increments and limited take-up force.

**Reward and constraints**　Score ordered routing and require sustained simultaneous loading. Reject overload, penetration and wrong sides. Excess tension earns no bonus.

**Evaluation**　Compare fixed feed and arc-length controllers. Hold out post pitch, friction, spare length and initial offset. Report route accuracy, minimum hold and peak end force.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | First loads at 1.705, 3.101 and 4.351 s. Mean post resultants in the last 0.5 s are 4.554, 5.086 and 4.513 N with both ends held. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-wire-routing) · [Source artifact manifest](../../evidence/monolithic/C04.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-wire-routing/media/dual-franka-routing.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>Elastic rods, paired spherical shoulders and swiveling ends. Frictionless baseline with per-post vector sums. | VBD rods reproduce routing order and holding with endpoint inputs only. | Audit non-neighbor distances by material arc and loads by post. Retain historical index-based scores. | [Newton trial records](../../evidence/newton/C04.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **MuJoCo** 4.0.1<br>MuJoCo flex 1D | Task archive<br>36-segment elastic rod in contact with three posts. | Loading at 1.58, 3.13 and 4.48 s. Audit plane error reaches 15.37 mm against a 2 mm limit. | Ideal terminal holds. Distinguish sums of contact magnitudes from vector resultants. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C04.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 37 records, 20 passed local gates and 17 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C04.json)

### First loading and mean hold forces on three posts

| Condition and ID | Hz / iter. | Local | First load on 1 / 2 / 3 in s | Mean force on 1 / 2 / 3 in N | Original index clearance / mm | Post penetration / mm |
| --- | --- | --- | --- | --- | --- | --- |
| 36-segment baseline<br>`rods-v1/04-nominal` | 576 / 20 | Pass | 1.707 / 3.123 / 4.382 | 6.583 / 7.390 / 6.519 | 8.363 | 0.021 |
| Half step<br>`rods-v1/04-half` | 1152 / 20 | Pass | 1.668 / 3.093 / 4.359 | 6.529 / 7.449 / 6.465 | 8.382 | 0.022 |
| 36 segments<br>`rod-grid/04-n36-hz2304-i40` | 2304 / 40 | Pass | 1.667 / 3.093 / 4.362 | 6.526 / 7.452 / 6.462 | 8.381 | 0.022 |
| 54 segments<br>`rod-grid/04-n54-hz2304-i40` | 2304 / 40 | Pass | 1.668 / 3.092 / 4.358 | 5.280 / 5.983 / 5.230 | 1.587 | 0.015 |
| 72 segments<br>`rod-grid/04-n72-hz2304-i40` | 2304 / 40 | Fail | 1.672 / 3.076 / 4.347 | 4.883 / 5.466 / 4.835 | −1.811 | 0.010 |
| 96 segments<br>`stage3/04-n96-hz2304-i40` | 2304 / 40 | Fail | 1.678 / 3.086 / 4.334 | 4.608 / 5.113 / 4.563 | −4.359 | 0.010 |
| 144 segments, fine step<br>`stage3/04-n144-hz4608-i80` | 4608 / 80 | Fail | 1.690 / 3.114 / 4.329 | 4.449 / 4.896 / 4.407 | −6.907 | 0.008 |
| No post contact<br>`rods-v1/04-no_pegs` | 576 / 20 | Fail | — / — / — | 0.000 / 0.000 / 0.000 | 8.363 | 27.000 |

The index-based clearance retains the initial verdict. Material-arc filtering is a separate diagnostic. The hold runs from 6.5 to 7 s.

## Video and projection errors

Left main view, 37 rest-coordinate samples between terminals. The no-post control keeps the commanded grips.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　P95 distance of orange pixels beyond the cable radius · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| 144 segments<br>`stage3/04-n144-hz4608-i80` | 3.316 | 5.733 | 1.025 | 4.122 | 168 | [Projection](../../evidence/projection/04-04-n144-hz4608-i80-stage3.csv) · [Pixels](../../evidence/pixels/04-04-n144-hz4608-i80-stage3.csv) |
| 36 segments<br>`rods-v1/04-nominal` | 3.056 | 5.285 | 1.025 | 4.557 | 168 | [Projection](../../evidence/projection/04-04-nominal-rods-v1.csv) · [Pixels](../../evidence/pixels/04-04-nominal-rods-v1.csv) |
| No posts<br>`rods-v1/04-no_pegs` | 78.767 | 146.983 | 1.025 | 105.341 | 168 | [Projection](../../evidence/projection/04-04-no_pegs-rods-v1.csv) · [Pixels](../../evidence/pixels/04-04-no_pegs-rods-v1.csv) |

Main camera. For visible pixels, subtract the projected radius from the nearest centerline distance and clip at zero. Hidden and missing points incur no penalty.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C04/run_newton.py --protocol 04-grid --variant n36-hz2304-i40 --out work/C04
python runners/newton/cases/C04/score.py work/C04 --out work/C04/rescore.json
```

`rod-grid/04-n36-hz2304-i40` · Pass → Pass · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `min_hold_N` | 6.453507 | 6.453507 |
| `max_edge_strain` | 0.01359731 | 0.01359731 |
| `peg_penetration_m` | 2.16754e-05 | 2.16754e-05 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[04](../../evidence/protocols/04.json) · [04-grid](../../evidence/protocols/04-grid.json) · [04-stage3](../../evidence/protocols/04-stage3.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C04.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-wire-routing) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C04.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C04.json) | Left main view, 37 rest-coordinate samples between terminals. The no-post control keeps the commanded grips. |
| [igus cable carrier bend radius guidance](https://www.igus.com/_wpck/pdf/US_en/TechTalk-How-To-Select-The-Bend-Radius-Of-A-Cable-Carrier.pdf#page=2) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C04.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-wire-routing/media/dual-franka-routing.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
