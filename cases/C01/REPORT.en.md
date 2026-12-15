# C01 · Travel bag zipper and bottle placement

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Split and integrate**　VBD retains a seated 13-site coupon. Stock contact did not complete the two-shoulder cycle.

**Key evidence**　The local adapter reaches 51→0→51. Even at half step the intersection is about 12% of a tooth.

**Current limitation**　Hard teeth overlap. The Newton rig omits rim actuation, bottle handling and regrasp.

**First measurement**　Single-tooth insertion and a loaded zipper cycle

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

An FR3 grips the upright pull tab, opens every tooth station around both rounded shoulders and switches to the rim tab. It lifts the bottle from its stand, passes it fully through the mouth and releases it onto the floor. The arm closes the rim, pulls the slider back and withdraws. The teeth must then carry transverse load while the bottle stays inside.

**Initial conditions**　The bag base is fixed. The rim starts closed and the sample bottle stands on its rack. The full scene has 103 teeth, 51 staggered engagement sites and 224.67 mm of travel. The independent 13-site rig has its own dimensions and clock.

**Boundary and actuation**　The full scene uses two R25 mm shoulders, hardware at 0.82 scale and a pivoting rim. The single R25 bend with 20° twist has 13+14 teeth. The two-shoulder rig retains 51+52 teeth and tests both the published and a collision-free assembly with fixed rim, limited pull and passive end stops. Both rigs omit gravity and replace the bag with compliant supports. A seated restart tests retention only.

![Archived simulation keyframes](../../evidence/video/C01.jpg)

[Video source](../../evidence/video/C01.mp4) · [Frame clock](../../evidence/video/C01-clock.csv) · 20.2 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C01.zh.vtt) · [English stage subtitles](../../evidence/video/C01.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **FR3 and gripper**<br>Track joint angles and rates, tool pose, jaw opening and, where instrumented, drive and external loads. | Articulated rigid | **Model**　Production arm with station-specific tooling. FR3 assets or kinematics are available. Station extrinsics and fit tolerances are missing.<br>**Physics**　Rigid links. Pad material and coating need inspection.<br>**Open**　Wrist compliance, payload, servo bandwidth and pad friction. |
| **Slider, upright pull tab and stops**<br>Track seam arc length, pose, tab force, stop error and tooth contacts inside the Y-channel. | Rigid | **Model**　Custom design with no commercial model specified. Five-part slider geometry, analytical track frame and display assets exist. Physical tolerances are missing.<br>**Physics**　Treat as rigid metal or engineering plastic.<br>**Open**　Tab play, channel roughness, cast chamfers and wear. |
| **Two staggered rows of teeth**<br>Record independent poses, undercut overlap, contact reactions and release order. | Rigid | **Model**　Custom tooth form without a public part number. Closed STL mesh. Pitch is 4.6 mm on the coupon and about 3.772 mm on the bag after 41/50 scaling.<br>**Physics**　Hard molded polymer or metal is plausible. Check the actual teeth.<br>**Open**　Elasticity, undercut tolerances, local fracture and permanent set. |
| **Tapes, stitches and tooth roots**<br>Resolve root translation, rotation, tension and end constraints along the seam. | 1D deformable | **Model**　Sewn assembly. Discrete elastic supports and neighbor relations are known. Tape cross-section is missing.<br>**Physics**　Use distributed compliance along the seam.<br>**Open**　Stitch slack, directional stretch, torsion and friction. |
| **Movable rim and lifting tab**<br>Measure opening angle, angular velocity, tab pinch and opening or closing moment. | Articulated rigid | **Model**　Equivalent fixture mechanism. A pivot and target of about 19° are defined. A real bag may bend continuously.<br>**Physics**　Rigid rim with a resisting torque and stops.<br>**Open**　Buckling, zipper resistance and return hysteresis. |
| **Bag body and liner**<br>Track moving surfaces, mouth width, bottle clearance and contact. | 2D shell | **Model**　Custom soft bag. Skin, inspection surfaces and simplified liner are available. Cutting patterns, layup and seam drawings are missing.<br>**Physics**　A fabric shell is a future model. The visual skin carries no independent cloth solution.<br>**Open**　Padding compression, folds, self-contact and floor friction. |
| **Sample bottle, stand and bag floor**<br>Bottle height 26 mm, maximum diameter 10.8 mm, mass 4 g. Track center of mass, tilt, both pad loads and stand and floor reactions. | Rigid | **Model**　Demonstration bottle and fixtures with no confirmed part numbers. The axisymmetric profile, stand and target are defined in fixture.py. No production drawing.<br>**Physics**　Sealed rigid body. The render cannot distinguish glass from plastic.<br>**Open**　Friction, mass distribution, slosh and impact cushioning. |

## 3 Physics and response

**Action, loads and response**　Grip friction and compliant traction move the slider around the shoulders. The Y-channel separates or merges the rows in sequence. Undercuts carry transverse load once the slider clears. The tape loads the rim during regrasp. Finger friction lifts the bottle against gravity before the floor takes its weight.

**Model**　Preserve three-dimensional undercuts, elastic roots and a free slider. Classify each site from geometry and load. The source approximates grip by opposing compression and limited torque, the rim by a revolute joint and the liner by simplified contact. Test feeding, static retention and reverse release separately before adding the instrumented tool and bottle.

**Omitted effects**　The full two-shoulder stroke was tested. The rigs omit the complete FR3, continuous tapes, mouth and liner dynamics and the regrasp sequence. Tooth plasticity, seam and yarn damage need separate coupons. A discrete latch model cannot establish physical undercut strength.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration | Undercut meshes and VBD contact | Check positive hardware clearances and both margins. Keep nonconvex shoulders and Y-channel geometry. Vary distance fields, contact reduction and root compliance independently. Isolate single-tooth, empty guide and seated restarts. | Feed from open, hold after exit, open fully on reverse and lose retention after flattening. |
| Adapter | Pair-resolved forces and local substeps | Separate slider–tooth, tooth–tooth and root forces. Refine on approach speed and available clearance. Trace guide work and shoulder loads to the first jammed pairs. | Change speed and phase on straight and curved tracks. First jam, resultant and work should survive irrelevant sampling changes. |
| Conditional kernel work | Nonconvex narrow phase and contact solve | If contacts disappear, normals jump or loads duplicate, integrate signed gap over area and track local features and friction history. Add continuous sweeps and rejected-step retries for fast crossings. | Refine one tooth until the resultant converges, impulses oppose and undercuts block crossing. Progress from 13 sites to two shoulders with 51 sites and then the bag. |
| Adapter | Full task and training approximation | After explicit verification, fit hysteresis and failure boundaries from coupons. Check liner, rim, regrasp and bottle separately. Keep explicit teeth interchangeable. | Compare approximate and explicit failure boundaries on held-out transverse, oblique and jammed pulls. Validate geometry independently. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Grip and unzip**<br>0–4.32 s | Pinch both sides of the tab and pull along the curve to the far stop. | Pad normals limit tangential traction through friction. The channel separates the teeth against the roots. | Release sites in sequence from 51→0 before opening the rim.<br>Separate the weaker pad normal from track traction. Log each unlock time, loaded travel and slip. |
| **Regrasp and spread the rim**<br>4.32–6.98 s | Release the tab, clear the shoulder, grasp the rim tab and open during 6.172–6.648 s. | Tangential tab load generates an opening moment against damping, tape tension and stops. | Release at about 19° with the rows fully separated.<br>Measure both pad loads, angle, minimum inner tooth clearance and palm clearance. |
| **Pick, lift and transfer**<br>6.98–8.632 s | Approach the stand, grip from 7.684 s and move the bottle above the mouth. | Weight is about 0.03924 N. Pad compression and friction prevent slip as the stand unloads. | Lift clear of the stand and maintain position relative to the fingers.<br>Separate normal grip, vertical transfer and support. Record actual forces. |
| **Insert, release and settle**<br>8.632–9.744 s | Lower the bottle, open the jaws and withdraw. | Possible rim or liner contact precedes weight transfer to the floor. | Both ends cross the open mouth. The bottle finishes upright and free.<br>Check minimum surface clearance at every crossing sample, unloading to zero, floor force and settlement. |
| **Close rim and regrasp**<br>9.744–12.616 s | Regrip the lifting tab, reverse the rim motion and return to the slider. | Grip and closing moment overcome root and liner resistance. | Rows realign without lifting or trapping the bottle.<br>Check grip windows, rim angle, hand and bottle clearances to the bag. |
| **Rezip under load and withdraw**<br>12.616–17.257 s | Reverse around both shoulders. Release after 16.768 s and withdraw. | Tangential pull overcomes channel friction and tooth interference. The undercuts take transverse load after exit. | Engage 0→51 in order. All sites hold after grip vanishes and the floor still supports the bottle.<br>Check 51 sites in the last 0.1 s. Test the separate 13-site coupon under 0.06 N per tooth on its own clock. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Pitch, undercut and channel clearance**<br>m, rad | Microscopy, fit measurements and the STL profile.<br>First jam, feeding order, shoulder pose and retention after release. | Visible slider travel and opening length constrain motion. Submillimeter undercuts are poorly resolved. | Use straight and R25 coupons with 1, 3 and 13 sites. Compare intact and flattened shoulders. | Small mesh or margin changes reorder engagement, teeth pass through one another, or flattened shoulders still hold. |
| **Root translation and rotation stiffness and dissipation**<br>N/m, N·m/rad, N·s/m | Apply known lateral forces and moments with the slider removed.<br>Root deflection, free recovery and normal misalignment. | Root markers give motion. Unknown applied load confounds weak support with low traction. | Stretch tapes and twist or bend roots at several arc positions, then reinstall the slider. | Springs force engagement directly or fail to transfer across pulling speeds. |
| **Channel friction, drive compliance and finger friction**<br>1, N/m | Tab extraction, empty slider cycles and loaded closure curves.<br>Track force, speed drops, pad slip and work per pitch. | A scale establishes travel and stalls. Closure length alone gives no force. | Vary grip normal, direction, speed and transverse preload. Synchronize a load cell, pose and tooth close-ups. | Mean travel matches while peaks or jam locations disagree, or traction persists without pinch. |
| **Rim moment, bottle grip friction and liner stiffness**<br>N·m, 1, N/m | Empty bag cycles, known hanging masses and floor indentation.<br>Opening, drop onset, mouth clearance, final support and residual speed. | Visible outlines constrain opening and bottle pose. Hidden overlap and floor load remain unknown. | Test rim movement, several masses, offset insertion and landing on a scale separately. | The bottle jumps inside, follows the released tool or its weight cannot be reconciled with support. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Slider arc length<br>`slider_m` | m | 500 | Calibrated stereo or seam encoder | Signed projection onto the track centerline. Zero the bag and coupon independently. |
| Tangential traction<br>`pull_N` | N | 2000 | Six-axis load cell with pose | Project tab force onto the local tangent, positive along increasing arc. Exclude stop load and correct for tab inertia when comparing to rig drive. Store total magnitude and pad normals separately. |
| Engaged sites<br>`sites` | count | 500 | Close-up or tomographic inspection | Inspect overlap with both adjacent shoulders at 51 bag sites or 13 coupon sites. Mark hidden sites missing. |
| Mouth angle<br>`opening_deg` | deg | 240 | Rim markers and angular measurement | Equivalent rim angle relative to the bag floor. |
| Bottle base height<br>`vial_bottom_z_m` | m | 240 | Multiview markers | Recover the bottom center from bottle pose. Cap height alone is insufficient. |
| Floor support<br>`floor_N` | N | 1000 | Separate thin force plate | Tare the empty bag. Up is positive. Separate stand loads. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Apply the original 18 full-task checks. Require &gt;98% loaded travel each way, stop error ≤1 mm, ordered 51→0→51, tab pinch &gt;0.08 N, lift &gt;90 mm with weaker pad &gt;0.1 N in transit, and mouth clearance &gt;0.4 mm. Final floor load must be 0.85–1.15 times bottle weight. Check placement, velocity, withdrawal and arm clearance.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Check undercut sections and single-tooth normals before straight, curved, loaded reverse and full-bag tests. A seated restart verifies holding only. Inspect penetration, root jumps, capacity, paired reactions and momentum each step. Vary step, contact density and distance-field resolution separately. |
| Validation | Compare intact and flattened teeth from the same batch for closure, transverse opening and cyclic force versus travel. Then measure bottle placement with synchronized pinch, angle, engagement, pose and scale data. Until then, compare only visible timing and appearance to renders. |
| Uncertainty Quantification | Jointly sample accumulated pitch error, shoulder height, channel width, local friction and tape stiffness. Summarize first jam, completion and weakest-site strength per zipper. Teeth from a shared batch are correlated, so 51 sites do not yield 51 independent trials. |
| Dynamics | Integrate traction over each pitch. Reconcile input work, elastic storage and friction. Measure transverse resistance after the slider clears the teeth. Check vertical bottle impulse and final support separately. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Switch a latch flag by arc length, weld teeth or snap visual teeth onto a rail. | Recompute overlap from poses under the same transverse load after exit. Flattened shoulders or disabled tooth contact should lose retention. |
| Count a pre-engaged restart as a complete cycle. | Score initial state, feeding, exit, loading, reverse and release separately. Exclude static restarts from feeding. |
| Keep the bottle bound after release or hide penetration under a skin. | Check weaker-pad force, continuous crossing, floor reaction and final motion. Inspect palm, links, fingers and bottle against bag geometry. |

### 6.4 Calibration basis and expert review

A zipper engineer can review undercuts, transverse strength and cycling resistance. A luggage specialist can inspect stitching and support. The 0.06 N load is specific to the coupon. Manufacturer protocols inform future tests.

### 6.5 Success and failure mechanisms

**Success**　The slider splits and merges the rows in order, undercuts carry load independently and the open rim gives the bottle a clear passage.

**Failure**　A jam, skipped tooth, overtight tape, flattened shoulder, dropped bottle or liner pinch breaks the sequence.

**Counterfactual**　Remove shoulders or tooth contact at matched load and compare retention. Test feeding from fully open independently.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Wrist force, visible slider and seam, jaw opening and bottle pose. Reserve latent engagement for scoring.

**Actions**　Command seam speed, orientation and grip. Permit a short retreat and realignment after a jam.

**Reward and constraints**　Score opening, grasp, stable placement and closure by phase. Reject skipped teeth, overload, failed crossing or hidden latch dependence.

**Evaluation**　Compare with a force-limited retreat controller. Hold out radii, pitch and transverse loads. Report recovery, drop rate and complete-task success. Retest accelerated policies on explicit teeth and hardware.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** 026f3881<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | 51 sites, 224.67 mm loaded travel each way, 19.01° peak rim angle and 0.03924 N floor support. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/bag-bottle) · [Source artifact manifest](../../evidence/monolithic/C01.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/demos/zipper/bag-bottle.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>A 13-site bend and the 103-tooth two-shoulder mechanism with fixed rim and limited pull. | VBD retains a seated 13-site coupon. Stock contact did not complete the two-shoulder cycle. | Track original and realigned starts separately. Stock contact on the realigned rig gives 51→45→40 and 44.07% peak overlap. | [Newton trial records](../../evidence/newton/C01.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **Newton** 1.9.0<br>SolverVBD · AreaSolver | Diagnostic<br>Two-shoulder 103-tooth rig. Initial realignment removes all 102 intersecting pairs. | At 1 and 0.5 ms both runs give 51→0→51. Peak intersection is still 13.66% and 12.23% of one tooth. Reject physical acceptance. | Local AreaSolver overrides row stiffness with bidirectional three-point quadrature, kᵢ = 0.5 K Aᵢ gᵢ. Search gap changes from 0.12 to 0.20 mm and damping from 0.08 to 0 N·s/m. Effects are confounded. | [Newton trial records](../../evidence/newton/C01.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) · [Initial assembly](../../evidence/newton/seating.json) · [Realigned stock contact](../../evidence/newton/hard-zipper-seated--01c-nominal.json) · [Area adapter](../../evidence/newton/hard-zipper-seated-area--01c-nominal.json) · [Area adapter, half step](../../evidence/newton/hard-zipper-seated-area--01c-half.json) · [VBD contact row adapter](../../runners/newton/bench/area_contact.py) · [Initial assembly fitting](../../runners/newton/scripts/fit_seam.py) |
| **MuJoCo** 4.0.1<br>Rigid contact · friction | Task archive<br>Baseline phase logic plus contact and friction zipper variants and a separate coupon. | The friction variant travels 224.67 mm and relocks 51 sites. Simplified teeth require independent pull-force calibration. | Pad contact and friction pull a tab rigidly attached to the slider. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C01.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 75 records, 23 passed local gates and 52 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C01.json)

### Initial engagement and restart from a locked state

| Condition and ID | Hz / iter. | Local | Most locked | Minimum during hold | Weakest lateral load / N | Peak pull / N | Exit margin / mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Start open<br>`zipper-v1/01-nominal` | 1000 / 32 | Fail | 0 | 0 | −0.0139 | 7.00 | −49.751 |
| Half step<br>`zipper-v1/01-half` | 2000 / 32 | Fail | 0 | 0 | −0.0453 | 7.00 | −49.691 |
| Reduced friction<br>`zipper-v1/01-low_mu` | 1000 / 32 | Fail | 1 | 0 | −0.1163 | 7.00 | −42.550 |
| No tooth contact<br>`zipper-v1/01-no_teeth` | 1000 / 32 | Fail | 4 | 0 | 0.0000 | 6.68 | 18.035 |
| Restart locked<br>`zip-hold/01-nominal` | 2000 / 32 | Pass | 13 | 13 | 0.0653 | 6.7e−6 | 18.035 |
| Restart with flat shoulders<br>`zip-hold/01-plain` | 2000 / 32 | Fail | 13 | 0 | 0.0000 | 6.7e−6 | 18.035 |
| Restart without tooth contact<br>`zip-hold/01-no_teeth` | 2000 / 32 | Fail | 13 | 0 | 0.0000 | 6.7e−6 | 18.035 |

The two initial states have different gates. The peak count after restart includes the specified initial locks. Positive exit margin means the slider clears the locking zone. Signed transverse load cannot establish carrying capacity without engagement.

### Single bend with 13 sites · local area integration

| Condition and ID | Hz / iter. | Local | Most locked | Minimum during hold | Weakest lateral load / N | Tooth motion per step / mm | Overflow report |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Three-point quadrature<br>`area-feed/01a-nominal` | 1000 / 32 | Pass | 13 | 13 | 0.0618 | 0.964 | 0 |
| Half step<br>`area-feed/01a-half` | 2000 / 32 | Pass | 13 | 13 | 0.0617 | 0.244 | 0 |
| Quarter step<br>`area-feed/01a-quarter` | 4000 / 32 | Fail | 7 | 0 | 0.0000 | 0.212 | 0 |
| Double surface stiffness<br>`area-feed/01a-high` | 1000 / 32 | Fail | 2 | 0 | 0.0000 | 0.740 | 0 |
| Flat shoulders<br>`area-feed/01a-plain` | 1000 / 32 | Fail | 3 | 0 | 0.0000 | 0.943 | 0 |
| No tooth contact<br>`area-feed/01a-no_teeth` | 1000 / 32 | Fail | 3 | 0 | 0.0000 | 1.071 | 0 |
| Both sides refined, short buffer<br>`area-feed/01a-tooth-tool-fine` | 1000 / 32 | Fail | 8 | 0 | 0.0000 | 0.306 | 5732 |
| Larger buffer only<br>`area-capacity/01a-nominal` | 1000 / 32 | Fail | 13 | 13 | 0.0619 | 1.067 | 0 |
| Tooth mesh refined, larger buffer<br>`area-capacity/01a-tooth-fine` | 1000 / 32 | Fail | 13 | 13 | 0.0578 | 1.105 | 0 |
| Both sides refined, larger buffer<br>`area-capacity/01a-tooth-tool-fine` | 1000 / 32 | Fail | 7 | 0 | 0.0000 | 0.306 | 0 |
| Both sides refined, half step<br>`area-capacity/01a-fine-half` | 2000 / 32 | Fail | 11 | 3 | 0.0000 | 0.173 | 0 |

The overflow value is the required contact capacity per body when the limit is exceeded. The refined mesh uses 8,192 rows instead of 4,096. Summation order may change near-threshold results after buffer changes alone. The cause remains unresolved.

### Double shoulder with 51 sites · mechanism rig

| Condition and ID | Hz / iter. | Local | Most locked while open | Fewest relocked | Outbound / mm | Return / mm | Weakest lateral load / N | Peak resultant pull / N |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stock VBD<br>`zipper-full/01b-nominal` | 1000 / 32 | Fail | 45 | 35 | 172.66 | 172.66 | −0.07592 | 7.000 |
| Area integration<br>`zipper-full-area/01b-nominal` | 1000 / 32 | Pass | 0 | 51 | 224.67 | 224.67 | 0.03418 | 0.590 |
| Area integration, half step<br>`zipper-full-area/01b-half` | 2000 / 32 | Pass | 0 | 51 | 224.67 | 224.67 | 0.03417 | 0.543 |
| No drive<br>`zipper-full-area/01b-no_pull` | 1000 / 32 | Fail | 51 | 51 | 0.00 | 0.00 | 0.03418 | 0.000 |
| No tooth contact<br>`zipper-full-area/01b-no_teeth` | 1000 / 32 | Fail | 0 | 0 | 224.67 | 224.67 | 0.00000 | 1.737 |
| Flat shoulders<br>`zipper-full-area/01b-plain` | 1000 / 32 | Fail | 0 | 0 | 224.67 | 224.67 | 0.00000 | 1.733 |

Outbound and return strokes cover 0.17–4.32 and 4.65–8.80 s. The 4.44–4.52 s open window requires zero locks. Apply transverse load from 9.05 to 9.25 s. Local rules omit hardware overlap. A negative force points against the required reaction for a row.

### Double shoulder with 51 sites · reseated assembly without initial tooth intersections

| Condition and ID | Hz / iter. | Local | Gap after both margins / µm | Most locked while open | Fewest relocked | Weakest lateral load / N | Peak resultant pull / N |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Stock VBD<br>`zipper-seated/01c-nominal` | 1000 / 32 | Fail | 4.995 | 45 | 40 | −0.10707 | 7.000 |
| Area weighting<br>`zipper-seated-area/01c-nominal` | 1000 / 32 | Pass | 4.995 | 0 | 51 | 0.03419 | 0.603 |
| Area weighting, half step<br>`zipper-seated-area/01c-half` | 2000 / 32 | Pass | 4.995 | 0 | 51 | 0.03417 | 0.543 |
| Surface stiffness ×2<br>`zipper-seated-area/01c-stiffer` | 1000 / 32 | Pass | 4.995 | 0 | 51 | 0.03477 | 1.264 |
| Surface stiffness ×4<br>`zipper-seated-area/01c-high4` | 1000 / 32 | Fail | 4.995 | 0 | 0 | 0.00000 | 6.276 |
| Surface stiffness ×8<br>`zipper-seated-area/01c-high8` | 1000 / 32 | Fail | 4.995 | 0 | 27 | −0.04621 | 5.730 |

The alternative assembly repositions all teeth in their original mounting frames. Support and actuation stay fixed. Geometry is checked independently before the run. Repositioning teeth during integration is forbidden. The first frame cannot rule out later penetration.

## Video and projection errors

Only the 103 tooth centers during opening and closure. Align the return by start time. Slider, rim and bottle are excluded.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　P90 distance from bright brass pixels to the nearest tooth center · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| Both shoulders<br>`zipper-seated-area/01c-nominal` | 0.433 | 0.138 | 12.778 | 12.771 | 216 | [Projection](../../evidence/projection/01-01c-nominal-zipper-seated-area.csv) · [Pixels](../../evidence/pixels/01-01c-nominal-zipper-seated-area.csv) |
| Stock contact<br>`zipper-seated/01c-nominal` | 8.291 | 2.678 | 12.778 | 16.460 | 216 | [Projection](../../evidence/projection/01-01c-nominal-zipper-seated.csv) · [Pixels](../../evidence/pixels/01-01c-nominal-zipper-seated.csv) |
| Area, half step<br>`zipper-seated-area/01c-half` | 0.430 | 0.137 | 12.778 | 12.773 | 216 | [Projection](../../evidence/projection/01-01c-half-zipper-seated-area.csv) · [Pixels](../../evidence/pixels/01-01c-half-zipper-seated-area.csv) |

Hardware, glare, occlusion and finite tooth size affect this mask. Compare trends only. It cannot establish engagement.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C01/run_newton.py --protocol 01c --variant nominal --out work/C01
python runners/newton/cases/C01/score.py work/C01 --out work/C01/rescore.json
```

`zipper-seated/01c-nominal` · Fail → Fail · Rules with a changed verdict　`opening_reach_m`

| Metric | Archive | Rerun |
| --- | --- | --- |
| `unzipped_max` | 45 | 46 |
| `relocked_min` | 40 | 37 |
| `proof_weakest_N` | -0.1070743 | -0.1257368 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[01](../../evidence/protocols/01.json) · [01a](../../evidence/protocols/01a.json) · [01b](../../evidence/protocols/01b.json) · [01c](../../evidence/protocols/01c.json) · [01-grid](../../evidence/protocols/01-grid.json) · [01-hold](../../evidence/protocols/01-hold.json) · [01a-capacity](../../evidence/protocols/01a-capacity.json) · [01a-hold](../../evidence/protocols/01a-hold.json) · [01b-area](../../evidence/protocols/01b-area.json) · [01c-area](../../evidence/protocols/01c-area.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C01.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/bag-bottle) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C01.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C01.json) | Only the 103 tooth centers during opening and closure. Align the return by start time. Slider, rim and bottle are excluded. |
| [YKK product testing methods](https://ykkamericas.com/sustainability/governance/product-testing-methods/) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Initial assembly](../../evidence/newton/seating.json) | Geometric audit of closed hard meshes. |
| [Realigned stock contact](../../evidence/newton/hard-zipper-seated--01c-nominal.json) | Geometric audit of closed hard meshes. |
| [Area adapter](../../evidence/newton/hard-zipper-seated-area--01c-nominal.json) | Geometric audit of closed hard meshes. |
| [Area adapter, half step](../../evidence/newton/hard-zipper-seated-area--01c-half.json) | Geometric audit of closed hard meshes. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C01.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/demos/zipper/bag-bottle.mp4) | Source access is restricted. A byte-identical video is included here. |
| [VBD contact row adapter](../../runners/newton/bench/area_contact.py) | Writes area-weighted contact stiffness for this diagnostic only. |
| [Initial assembly fitting](../../runners/newton/scripts/fit_seam.py) | Fits the initial clearances. This script rewrites inputs. Use the frozen 01c input for reproduction. |

Physical measurements and expert approval require separate records. Method references inform test design.
