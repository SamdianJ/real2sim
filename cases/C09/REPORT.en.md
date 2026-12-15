# C09 · Inserting a flexible flat cable and closing the latch

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Targeted checks**　A VBD shell and passive latch permit insertion and closure. Open and closed cases require matched loading.

**Key evidence**　At the same 0.400 mm pull the open–closed retreat difference is about 0.064 mm versus 0.272 mm in the archive.

**Current limitation**　Retraction differs from the archive and electrical continuity is unverified.

**First measurement**　Measure the detent torque loop and matched-load extraction

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

The left hand pinches the reinforced span and feeds the flat cable horizontally into the socket. The right index finger presses the latch and leaves. The left hand performs a light pull, releases and withdraws. Score full insertion, mechanical retention and electrical continuity independently.

**Initial conditions**　A 73 × 28 × 0.30 mm cable rests on a support with a thumb window. The front edge starts 5.50 mm from the entrance. The latch opens to about 55°. Both grip fingertips and the right index use the same station datum.

**Boundary and actuation**　Drive three fingertip centers. Leave the entire leading edge free. The hinged latch has mass and receives bistable torque from actual angle only. Use identical left-hand trajectories for latched and open controls. The full reference couples 14 dynamic degrees of freedom to the sheet. The first rig omits the complete hands.

![Archived simulation keyframes](../../evidence/video/C09.jpg)

[Video source](../../evidence/video/C09.mp4) · [Frame clock](../../evidence/video/C09-clock.csv) · 7.25 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C09.zh.vtt) · [English stage subtitles](../../evidence/video/C09.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Allegro hands and wrist mounts**<br>Joint angles and rates, wrist poses, fingertip centers, opening and contacts. | Articulated rigid | **Model**　Commercial hands. Verify left and right versions and pad lots. Hand kinematics or endpoint data exist. Measured pad compliance and fit errors are missing.<br>**Physics**　Rigid links with effective soft pads.<br>**Open**　Profiles, torque limits, backlash and fingertip bias. |
| **Flat cable and stiffener**<br>Track 275 free nodes, 480 triangles and 11 leading-edge points for local depth, skew, curvature and slip. | 2D shell | **Model**　Appearance based on a 28-way FFC at 1 mm pitch. Specification unconfirmed. Flat mesh and stiffener map exist. The first 42.5 mm has increased membrane stiffness while the blue film covers 13 mm. No laminate drawing.<br>**Physics**　Possible dielectric, copper foil, adhesive and stiffener. The demo scales membrane stiffness by 1.65.<br>**Open**　Neutral axis, permanent folds, delamination and trace anisotropy. |
| **Detented latch**<br>Angle, rate, bistable torque and separate finger–latch and latch–cable forces. | Articulated rigid | **Model**　Equivalent mechanism based on FH12 horizontal operation. Axis, boxes, inertia and detent law exist. No torque curve for a matched part.<br>**Physics**　Treat the polymer or composite bar as rigid.<br>**Open**　Detent elasticity, hysteresis, bearing friction and terminal coupling. |
| **Support, connector, guides and stop**<br>Entrance at x=−2.5 mm and effective stop depth 8.60 mm. Track lateral position and base height. | Rigid | **Model**　Demonstration PCB and fixtures. Eight collision boxes, opening and seating position. Assembly tolerances missing.<br>**Physics**　Rigid support. Visible contacts and solder feet are excluded from collision.<br>**Open**　Lead-in, bottom friction, spring force and PCB deflection. |
| **Metal terminal springs for electrical extension**<br>Record deflection, normal load and travel per terminal. Inactive on the baseline rig. | 1D deformable | **Model**　Actual connector terminal data required. Conductors and terminals are visual only. Spring section and coating unknown.<br>**Physics**　Start with a beam fitted to measured force versus travel.<br>**Open**　Resistance, contamination, plating wear and yielding. |

## 3 Physics and response

**Action, loads and response**　Pad compression and static friction drive feed against guides, floor and rear stop. The pressing finger moves the latch past its detent. Bar reaction resists light withdrawal. A shallow or skewed cable may still let the latch close.

**Model**　Use a nonuniform shell, spherical pads, explicit slot geometry and a passive hinge. Approximate bistability with torque from measured angle. Separate rigid finger–latch from soft latch–sheet contacts to detect continued finger pressure masquerading as retention.

**Omitted effects**　Terminal springs, circuit resistance, cycle life and extraction beyond a light pull are excluded. Effective fingertip spheres have radius 12 mm. Full pad compression and 28 copper paths are unresolved.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Adapter | VBD joint commands and observable reactions | Address position targets with joint_target_q_start and velocities by their own layout. Evaluate detent torque at the current angle with damping. Separate finger–bar and bar–sheet forces. | Release near both stable angles and remove press and feed independently. Check position and velocity slot offsets first. |
| Configuration | Sheet, sliding fingers and narrow slots | Measure force versus aperture and retreat. Add pad compliance or free finger joints. Refine the mouth and stiffener edge and track per-step crossings and bar load. | Use shared parameters to predict open and closed force–displacement curves. Require skew, free hold and force balance together. |
| Conditional kernel work | Shell–slot contact and local projection | If residual bias persists after refinement, output endpoint impulses and audit duplicate sampling and static friction. Consider block contact solves or continuous lip collision. Electrical work requires separate terminal springs and a measured circuit model. | Check static grip, calibrated extraction, terminal force–travel and shallow false locks. Prohibit direct angle or depth resets. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Pinch**<br>0–0.34 s | Raise the thumb through the window against the left index. | Opposed compression, support and static friction. | Preserve a plausible gap with no fixed cable nodes.<br>Check weakest opposing normal and pad clearance independently of wrist position. |
| **Feed horizontally**<br>0.34–1.08 s | Advance along +X while holding. | Pad traction, support friction and lateral guide forces. | The full edge crosses the entrance. Record minimum depth before closure.<br>At 1.08 s compute minᵢ(xᵢ+2.5 mm) over 11 front points. Track slip and bow. |
| **Press and remove the right hand**<br>1.09–1.75 s | Press with the right index while maintaining left grip. | Finger normal produces closing torque. The detent switches direction over center and the bar compresses the cable. | Press before closure and retain compression after right withdrawal.<br>Separate angle, index force and sheet-on-bar reaction. Measure maximum full-width skew. |
| **Light left pull**<br>1.86–2.08 s | Give both cases the same pull command. Save actual wrist and fingertip travel. | Tangential pull opposes retention friction at the bar. | Retraction should be substantially smaller with the latch closed.<br>Measure mean depth change across 11 front points. Compare executed travel to avoid attributing different inputs to holding strength. |
| **Hold after release**<br>2.08–2.95 s | Open the left grip and withdraw. Begin free hold at 2.56 s. | Tool load vanishes. Detent and socket maintain static compression. | The closed case stays seated across the width. Open control stays open without bar pressure.<br>Record minimum depth, maximum absolute angle, minimum bar reaction, residual fingertip force and axial drift per point. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Entrance, rear stop, pad offset and cable thickness**<br>m | Microscope, gauge blocks, assembly datums and hand–eye calibration.<br>Preload, entrance timing, minimum depth and skew. | Scaled close-ups give side edges. Top view misses internal height and hidden center points. | Zero the empty slot and grip several gauge thicknesses. Measure opening and force. | Initial pad overlap or offsets comparable to cable thickness are misattributed to high friction. |
| **Membrane, stiffener bending and yield**<br>N/m, N·m, 1/m | Directional tension and short cantilevers from the same sheet.<br>Feed bow, end rotation and residual creases on reinsertion. | Multiview curvature history constrains bending. Printed and mechanical reinforcement may differ. | Test thin and reinforced regions in pure bending, unloading and feed buckling. | Stiffener length must change across poses or permanent creases appear in an elastic-only fit. |
| **Detent torque, damping and bearing friction**<br>N·m, N·m·s/rad | Sweep the empty latch slowly both ways and release freely.<br>Stable angles, over-center angle, peak press load and released angle. | Side view gives angle and timing. Torque requires a known contact location. | Use a calibrated lever with and without cable. Vary touch location and speed. | The latch closes before pressure or is time triggered, or reversal hysteresis is missing. |
| **Finger–cable, cable–seat and cable–latch friction and compliance**<br>1, N/m | Independent grip slip and open and closed extraction.<br>Retraction difference at matched actual pull, grip and pull-out curves. | Video gives displacement differences. Force and electrical contact quality remain unknown. | Match measured stroke across shallow and full insertion, open and closed latch and varied grip. Measure axial force. | Angle alone is checked, the open control has bar pressure or momentum residuals fail despite matching geometry. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Minimum insertion depth<br>`min_depth_m` | m | 240 | Calibrated close-up or multiview transparent fixture | Minimum entrance-relative depth across 11 front points. Negative before entry. |
| Leading-edge skew<br>`skew_m` | m | 240 | Bilateral close-ups | Maximum minus minimum depth at the same instant. |
| Latch angle<br>`lid_angle_deg` | deg | 500 | Angular markers or encoder | Closed zero. Positive toward open. |
| Weaker left pinch<br>`tip_grip_N` | N | 1000 | Two fingertip force sensors | Smaller Z compressive reaction on the two left-hand pads. |
| Right index press<br>`index_lid_N` | N | 2000 | Fingertip and latch-base sensors | Norm of finger–latch resultant only. Exclude cable and table contacts. |
| Bar holding reaction<br>`lid_sheet_z_N` | N | 2000 | Bar load sensor or calibrated base reaction | Cable-on-latch reaction along +Z. Exclude right-hand and hinge forces. |
| Actual left pad coordinate<br>`left_x_m` | m | 500 | Fingertip kinematics and markers | Mean X of both pad centers. Save wrist X separately. |
| Combined axial reaction on left pads<br>`left_pair_x_N` | N | 2000 | Two force sensors resolved along the fixture axis | Signed resultant along +X on both pads across all contacts. Audit pad–socket and pad–latch components separately. |
| Mean leading-edge depth<br>`mean_depth_m` | m | 240 | Calibrated multiview fixture or displacement probe | Average depth of 11 points. Difference from pull onset at matched actual pad travel. Minimum depth is a separate gate. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Before closure require minimum depth &gt;7 mm, maximum press skew &lt;0.40 mm and weakest feed grip &gt;0.02 N. After withdrawal require minimum full-width depth &gt;6.8 mm, absolute latch angle &lt;4°, retention reaction &gt;0.01 N and fingertip residual &lt;0.004 N. Open control &gt;45°. Compare retreat and force at matched actual pull.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Verify detent torque and PD indexing with a free hinge and known angles. Track wall, bar and pad overlap, area ratio, pivot drift and finger penetration. Separate rigid and soft contacts. Refine for depth, skew, reactions and sheet momentum together. |
| Validation | Use an actual part, microscope scale and synchronized light pull. Pair shallow, skewed, open and nominal cases. Test continuity or resistance independently per circuit. Video can confirm visible retreat and order only. |
| Uncertainty Quantification | Propagate board height, effective thickness, clearance, pad calibration, detent position and three frictions. Report probabilities and bounds for shallow closure, loss of hold, reopening and false open classification. Compare camera resolution to the 0.4 mm skew limit. |
| Dynamics | Reconcile latch angular momentum with fingertip, detent, damping, gravity and cable moments. For the gram-scale cable report residual in N and relative to weight. Measure retention and slip independently of commands and wrist travel. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Close the latch by time or index the wrong target to zero. | Require the no-right-finger control to stay open. Check coordinate and velocity offsets and free motion before pressing. |
| Seat one corner, weld the sheet or retain hidden fingertip load after release. | Check full-width minimum, skew, all fingertip loads, open control and light pull together. |
| Pass through the seat or bar and claim connection from a conductor image. | Audit the entire surface and entrance path. Confirm each circuit using electrical instrumentation. |

### 6.4 Calibration basis and expert review

Use manufacturer guidance to review horizontal insertion and latch sequence. Match pitch, contacts, depth marks and thickness before applying limits. Electrical acceptance requires measurements on actual hardware.

### 6.5 Success and failure mechanisms

**Success**　Full-width feeding precedes detent crossing. After fingertip removal passive closure sustains force and reduces retreat relative to open.

**Failure**　Shallow closure, a warped stiffener, offset pressure, inadequate grip or incomplete detent crossing can allow withdrawal.

**Counterfactual**　Without pressing, insertion can still occur but bar load should vanish. Remove feed or friction to prevent full insertion. Compare both paths at matched displacement.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Relative entrance pose, visible depth at both sides, fingertip force and latch angle.

**Actions**　Command feed, alignment, grip, press and pull timing.

**Reward and constraints**　Score correct order, retention after withdrawal and the paired pull. Reject overload, severe bending, skew and false closure.

**Evaluation**　Compare fixed stroke and visual alignment. Hold out socket offset, thickness, stiffener length and detent torque. Report false locks, retries, mechanical retention and hardware electrical pass rates separately.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | After release, closed and open minimum depths are 7.678 and 6.953 mm, angles 0.635° and 55.013° and minimum holding reactions 0.183 and 0 N. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-allegro-ffc-insertion) · [Source artifact manifest](../../evidence/monolithic/C09.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-allegro-ffc-insertion/media/dual-allegro-ffc-insertion.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>275 free vertices and 480 triangles. Three driven tips and a passive bistable latch. | A VBD shell and passive latch permit insertion and closure. Open and closed cases require matched loading. | Use joint_target_q_start for position targets. Separate finger–bar and bar–sheet loads. Pair by actual pad travel. | [Newton trial records](../../evidence/newton/C09.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) · [Matched-displacement pull](../../evidence/newton/09-paired.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 31 records, 4 passed local gates and 27 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C09.json)

### Light pull, latch closure and balance

| Condition and ID | Hz / iter. | Local | Shallowest after release / mm | Skew / mm | Angle / ° | Min latch reaction / N | Resultant error / weight / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Initial baseline<br>`ffc-v1/09-nominal` | 960 / 32 | Fail | 7.193 | 0.147 | 1.403 | 0.141 | 2022.498 |
| No friction<br>`ffc-v1/09-no_grip_mu` | 960 / 32 | Fail | −5.789 | 0.020 | 1.442 | 0.000 | 2201.050 |
| Fine step<br>`stage3/09-hz3840-i64` | 3840 / 64 | Fail | 7.152 | 0.488 | 1.488 | 0.167 | 53.995 |
| More iterations<br>`stage3/09-hz3840-i128` | 3840 / 128 | Fail | 7.151 | 0.488 | 1.491 | 0.167 | 18.723 |
| Very fine step, few iterations<br>`stage3/09-hz7680-i32` | 7680 / 32 | Fail | 7.527 | 0.086 | 1.665 | 0.173 | 20.977 |
| Very fine step<br>`stage3/09-hz7680-i64` | 7680 / 64 | Pass | 7.514 | 0.061 | 1.663 | 0.174 | 4.940 |
| Open control<br>`stage3/09-hz3840-open` | 3840 / 64 | Fail | 6.930 | 0.489 | 55.013 | 0.000 | 53.552 |
| No feed<br>`stage3/09-hz3840-nofeed` | 3840 / 64 | Fail | −5.576 | 0.084 | 1.442 | 0.000 | 64.966 |

Open-latch and no-feed controls use the closed-task verdict. The empty latch can close without feeding, so both shallowest insertion depth and latch support on the cable must be checked.

### Matched finger paths · independent pressure and retreat

| Condition and ID | Hz / iter. | Local | Actual pull / mm | Mean retreat / mm | Peak finger force / N | Min latch reaction / N | Shallowest depth / mm | Resultant error / weight / % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Close latch<br>`ffc-fine/09-nominal` | 7680 / 64 | Pass | 0.449 | 0.253 | 0.405 | 0.175 | 7.513 | 4.943 |
| Open control<br>`ffc-fine/09-open` | 7680 / 64 | Fail | 0.449 | 0.316 | 0.000 | 0.000 | 7.445 | 5.011 |
| No feed<br>`ffc-fine/09-nofeed` | 7680 / 64 | Fail | 0.000 | −0.004 | 0.185 | 0.000 | −5.498 | 6.904 |
| Close, half step<br>`ffc-fine/09-half` | 15360 / 64 | Pass | 0.449 | 0.253 | 0.405 | 0.172 | 7.500 | 0.073 |
| Open, half step<br>`ffc-fine/09-half-open` | 15360 / 64 | Fail | 0.449 | 0.316 | 0.000 | 0.000 | 7.441 | 0.028 |
| Close, more iterations<br>`ffc-fine/09-more` | 7680 / 128 | Pass | 0.449 | 0.253 | 0.405 | 0.175 | 7.509 | 0.603 |
| Remove bistable torque<br>`ffc-fine/09-no-detent` | 7680 / 64 | Fail | 0.449 | 0.303 | 0.407 | 0.034 | 7.447 | 5.262 |
| Remove grip friction<br>`ffc-fine/09-no-grip` | 7680 / 64 | Fail | 0.449 | 0.417 | 0.173 | 0.000 | −1.204 | 6.354 |

The open-latch control should fail the main rule. Peak finger load includes rigid contact only. Retainer reaction uses only the +Z cable load. Average pull over the pads and retreat over 11 leading-edge points.

## Video and projection errors

Upper-right view with changing orthographic width and center. Compare open and no-feed controls against the published closed-latch movie.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　Latch angle in the longitudinal section · °

| Condition | Projection / px | Spatial / mm | Reference feature / ° | Trial feature / ° | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| Closed<br>`ffc-fine/09-nominal` | 0.787 | 0.122 | 0.405 | 1.307 | 72 | [Projection](../../evidence/projection/09-09-nominal-ffc-fine.csv) · [Pixels](../../evidence/pixels/09-09-nominal-ffc-fine.csv) |
| Open control<br>`ffc-fine/09-open` | 1.068 | 0.166 | 0.405 | 40.727 | 72 | [Projection](../../evidence/projection/09-09-open-ffc-fine.csv) · [Pixels](../../evidence/pixels/09-09-open-ffc-fine.csv) |
| No feed<br>`ffc-fine/09-nofeed` | 80.274 | 10.998 | 0.405 | 1.232 | 72 | [Projection](../../evidence/projection/09-09-nofeed-ffc-fine.csv) · [Pixels](../../evidence/pixels/09-09-nofeed-ffc-fine.csv) |
| Finer step<br>`ffc-fine/09-half` | 0.800 | 0.123 | 0.405 | 1.307 | 72 | [Projection](../../evidence/projection/09-09-half-ffc-fine.csv) · [Pixels](../../evidence/pixels/09-09-half-ffc-fine.csv) |

Use the principal axis of the cyan latch in the lower right simulation view and compare its generalized coordinate. This cannot establish retreat or electrical contact.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C09/run_newton.py --protocol 09 --variant nominal --out work/C09
python runners/newton/cases/C09/score.py work/C09 --out work/C09/rescore.json
```

`ffc-v1/09-nominal` · Fail → Fail · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `free_depth_m` | 0.007192908 | 0.007192153 |
| `lid_min_reaction_N` | 0.1413533 | 0.1429774 |
| `hold_force_error_over_weight` | 20.22498 | 20.22825 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[09](../../evidence/protocols/09.json) · [09-fine](../../evidence/protocols/09-fine.json) · [09-stage3](../../evidence/protocols/09-stage3.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C09.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-allegro-ffc-insertion) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C09.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C09.json) | Upper-right view with changing orthographic width and center. Compare open and no-feed controls against the published closed-latch movie. |
| [Hirose FH12 series](https://www.hirose.com/en/product/series/FH12) | Guidance for test design. The actual part awaits physical review. |
| [Matched-displacement pull](../../evidence/newton/09-paired.json) | Open versus closed latch. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-allegro-ffc-insertion/media/dual-allegro-ffc-insertion.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
