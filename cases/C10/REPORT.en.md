# C10 · Stone · Opening a folded tray and packing six cartons with two grippers

Technical report v1.1.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

The current runner uses MuJoCo 4.1.0. The archived films and sweeps retain the 3.17.0 clock. See the [4.1 migration and Newton / MJWarp GPU report](../../runners/stone/GPU.md).

**Targeted checks**　MuJoCo 4.1.0 and Newton with MJWarp both open the tray and deliver six cartons with passive gussets and simulated contact forces. The CUDA training path includes local contact corrections.

**Key evidence**　Two related successes and three failures were each checked on 4.1 CPU and GPU. The frozen opening policy went from 60/64 on 3.17 to 59/64 on the same 4.1 held-out starts.

**Current limitation**　Die line and measured loads are missing. The final row spreads too little and bridge compression approaches the limit. Single-precision contact near grazing remains uncertain.

**First measurement**　Inspect a flattened tray for diagonals and glue lines, then synchronize fold angles, opening loads and residual deflection.

> Physical validation inconclusive, real samples 0, RL tested.

## 1 Task

Draw the top folded tray from the stack and move it to the work area. Spread the short ends from inside. Observe the corners unfolding, the long sides rising first and the rebound on release. Place five cartons, make a gap, then insert the sixth at an angle. Straighten the row and withdraw both hands. The cartons must stand unsupported by the hands.

**Initial conditions**　The tabletop is z=0. Positive x points right and positive y away from the operator. There are 11 folded trays on the left and two rows of 5 cartons on the right. Time starts after 0.48 s of settling. Five references share seed 0 and one initial pose. The film shows success. The other references are the related timing fit paced and three failure demonstrations. The successful pick order is 0, 5, 1, 6, 2, 7 with zero-based indices.

**Boundary and actuation**　Each wrist has three translations, three rotations and a gap command. Only wrist and gripper increments enter at 25 Hz. Integration determines the actual gap, contact loads, wall angles and carton poses. Proxy geometry checks reach. The white arms in the film are illustrative. Timeout is 200 s. All trays and cartons have free roots. The table is finite and gravity acts along −z.

![Archived simulation keyframes](../../evidence/video/C10.jpg)

[Video source](../../evidence/video/C10.mp4) · [Frame clock](../../evidence/stone/success-clock.csv) · 159.2 s · 12.5 fps · Included video

The success rollout has 1,990 frames at 12.5 fps. Frame i maps to control step min(2i,3977). Time starts after settling. The final frame at 159.12 s shows simulation time 159.08 s.

[Chinese stage subtitles](../../evidence/video/C10.zh.vtt) · [English stage subtitles](../../evidence/video/C10.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Two wrists and gripper linkages**<br>Wrist pose, rate, driver angle, actual gap and torque | Articulated rigid | **Model**　2F-85 is a candidate standard part Public linkage meshes and reconstructed wrist limits, with an 85 mm maximum gap<br>**Physics**　Rigid links and torque-limited closed chains<br>**Open**　Hardware identity, full arm motion and backlash |
| **Four finger pads**<br>Normal load, slip and contact patch | 3D tet | **Model**　Replaceable parts on the jaws Approximately 37.5 × 22 × 8 mm without measured drawings<br>**Physics**　Presumed compliant grip layer approximated with finite pads and soft contact<br>**Open**　Texture, wear and pressure distribution. No tetrahedral mesh is solved |
| **Target tray and primary creases**<br>Free pose, four fold angles, aperture and deck reactions | 2D shell | **Model**　Custom die-cut tray Assumed crease spacing of 450 × 250 mm, height 52 mm, walls 3 mm and deck 4 mm<br>**Physics**　Printed board with a rigid deck and passive folds<br>**Open**　Die line, grain, moisture and deck warp |
| **Four diagonal gussets**<br>Diagonal angle, seam extension and self-contact | 2D shell | **Model**　Integral corner pieces Corner pieces are visible in wrist views. Triangular flaps are modeled at 1.5 mm thickness<br>**Physics**　Folded board transferring load through compliant seams<br>**Open**　Glue lines, tab layout and peel strength |
| **Two long walls**<br>Local rotations, midpoint bow and residual deflection | 2D shell | **Model**　Part of the tray Per wall the lower 24% is continuous, with 6 upper cells and 13 massive triangular collision facets<br>**Physics**　Elastic root and bending between neighboring facets<br>**Open**　Local buckling and permanent dents |
| **10 reserve trays**<br>Settling, entrainment and relative slip | 2D shell | **Model**　Stack of similar trays Estimated stack count. Each reserve tray uses four hinges<br>**Physics**　Board-to-board frictional contact<br>**Open**　Preload, thickness variation and compaction |
| **10 loaded cartons**<br>Pose, tilt, upper and lower compression and handoff history | 2D shell | **Model**　Unconfirmed product size Assumed envelope of 78.74 × 238.76 × 344.17 mm and mass of 0.84 kg per carton<br>**Physics**　Combined shell and payload inertia with four passive sliding surfaces for compression<br>**Open**　Fill state, center of mass, crushing and bag movement |
| **Bench and near edge**<br>Support loads, moments and edge clearance | Rigid | **Model**　Fixed fixture 1.8 × 0.736 m with the near edge at y=−0.350 m<br>**Physics**　Assumed rigid surface and dry friction<br>**Open**　Flatness, surface coating and friction |

## 3 Physics and response

**Action, loads and response**　Interlayer friction controls whether lower trays follow the draw. Outward pad forces on the ends tension the gussets and raise the long walls. Their midpoints bow under load and rebound. Pad friction carries each carton until its load transfers to the deck. Six nominal widths total 472.44 mm against about 447 mm of clear span. The 25.44 mm difference depends on assumed dimensions. Insertion involves wall bow, rotation of adjacent cartons and side compression. After loss of grip, the remaining supports determine tipping, bridging or a fall.

**Model**　The earlier four panels had springs on differences between adjacent fold angles, favoring synchronous rotation. Trapezoidal ends now transfer force through diagonal flaps and zero-rest-length seams at 1800 N/m and 0.55 N·s/m, with passive restraint near 1.2 mm. For angular offset u about the midpoint of two wells and half-spacing h, V=k(u²−h²)²/(4h²). Add viscous damping, dry friction and overfold resistance. Facets along the upper walls have internal ties with restraint near 0.9 mm. Upper and lower carton travel is 16.5/11 mm with stiffness 2200/1700 N/m and damping 9/12 N·s/m.

**Omitted effects**　Entity classes describe the dominant physical response. The solver uses reduced facets, hinges and contacts. The deck can slide and rotate as a rigid body. Grain, plastic damage, moisture, glue failure, contents shifting, pad aging and arm servo delay are omitted. Damage limits and long-term creep remain unknown.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration · implemented | Gussets, wall bending and pad friction | Use native Newton, elliptic cones and implicitfast. Replace adjacent-angle coupling with internal ties and passive folds. Control at 25 Hz and integrate at 0.5 ms. | Check 38 local conditions, seven step sizes for four traces, opening work and six handoffs. Keep friction fixed across trajectories. |
| External adapter · diagnostic | Rapid contact and peak seam stretch | The hold2 rule samples speed each control interval. If estimated step travel exceeds 1/8 of board thickness, the whole system switches to 0.25 ms. Return after three low-speed intervals with identical wrist targets and gates. | Compare seam errors, impulse, events and extra substeps for identical commands. Published transitions use fixed steps. |
| Kernel · conditional proposal | History-dependent creasing and anisotropy | Use cyclic loading to separate geometry and elastic error. If residual angles persist, try a history-dependent passive law. Consider kernel changes only if existing interfaces cannot integrate it stably. | Check loop area, residual angle, unloading work and mesh refinement on the same coupon, then rerun the three failures and their controls. |
| Adapter · checked | Polynomial stiffness and wrist sensors | Import the layout from an in-memory copy into Newton. Verify the mapping and integrate the original compiled MJCF with all physical geometry. | Check 28 parameter arrays, joint order, four sensors and 78 explicit contact pairs. |
| CUDA kernels · checked | Newton directions and degenerate convex contacts | Rebuild the Jacobian support graph on every forward and refresh numerical values on every iteration. Assess native and corrected contacts separately. | Compare against dense solves, 15 frozen poses and 150 offsets. Audit substep handoff, external force and impulse. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Draw the top tray**<br>0–6.68 s | Engage the lip and pull toward the near edge | Left pad pulls toward −y against friction and support from the stack | Expose the lip with little entrainment<br>97.1 mm loaded draw, nearest reserve moves at most 0.35 mm |
| **Transfer and set down**<br>6.68–18.28 s | Pinch the rim, lift, turn and lower | Tangential pad forces oppose gravity until the table takes the load | Tray clears the stack and lies flat<br>About 0.613 m carried with 2.48 s of continuous airborne support |
| **Spread the ends**<br>18.28–23.24 s | Insert both hands and follow outward arcs | Opposing horizontal loads tension the flaps and rotate the long sides | Long walls rise first, then the ends cross the barrier<br>Audit records 2.512 s of simultaneous loading and a peak 26.37° lead of mean long-wall angle |
| **Bow the sides and release**<br>23.24–39.6 s | Press the middle of both long walls from inside, then back off | Outward pad forces oppose elastic root moments | Centers bow outward and rebound. Empty tray stays open<br>Peak bow 12.40/12.41 mm, longest hands-free open interval 10.8 s |
| **First handoff**<br>39.6–55 s | Lift the first carton and release it onto the deck | Upward friction gives way to deck support while lateral reaction moves the tray | Carton seats while the tray can slide<br>Lift at 44.46 s, handoff at 53.21 s and about 44.5 mm of tray travel |
| **Place four more**<br>55–124.88 s | Alternate stock rows and unload one at a time | Pad support, lateral compression and upward deck reactions | Keep earlier cartons upright through five handoffs<br>Further handoffs at 69.31, 90.26, 103.41 and 123.28 s |
| **Widen the gap**<br>124.88–130.4 s | Push the upper parts of the first two cartons with the left hand | A lateral push creates a moment about the foot, opposed by gravity and friction | Top clearance increases and may close on release<br>Nominal top gap grows from 38.51 to 135.57 mm before local compression corrections |
| **Insert the last carton**<br>130.4–148.24 s | Lift the sixth carton, tilt into the gap and lower | Neighbors and rim compress the sides. Tangential friction opposes insertion | Mouth compresses as weight transfers onto the deck<br>Lift at 135.34 s and sixth handoff at 145.23 s |
| **Straighten and withdraw**<br>148.24–159.08 s | Straighten the row and wait with grippers clear | The table carries gravity loads through the cartons and deck | Stable stock and a compact upright row of six<br>No hand contact for the final 0.8 s. Mean table support is 50.695 N |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Stack friction and preload**<br>1, N | Assume friction 0.48 with unknown preload<br>Draw onset and entrainment | Relative marks show slip. Preload and friction are confounded | Weigh trays, vary preload and reserve a stack height for validation | Slip trend or entrainment direction reverses in the held-out stack |
| **Pad friction and grip force**<br>1, N | Pad coefficient 0.90 with unknown actual normal force<br>Lift, slip and contact loss | Gap and relative motion are visible. Mass and friction are inseparable | Measure unloaded gap and reduce grip under known weights | A shared grip curve fails to predict slip order on independent loads |
| **Crease stiffness and loss**<br>N·m/rad, N·m | Short-end k=0.15, long walls scaled by 0.52, friction loss 0.012<br>Breakover, refolding and self-holding | Rebound is visible. Angular speed alone cannot identify torque | Cycle a coupon at several speeds and measure residual angle | Torque at fixed angle and speed depends systematically on history |
| **Gusset layout and seam stiffness**<br>mm, N/m | Assume 1.5 mm tabs and 1800 N/m seams<br>Lead of the long walls driven by the ends | Blue-band visibility constrains order, with occlusion and camera pose effects | Inspect a flattened tray and glue lines, then track both corners under measured load | No corresponding load path or lead requires interpenetration |
| **Wall bending and residual bow**<br>N, mm | Six-cell discretization with unknown board stiffness<br>Midpoint bow under load | Perspective and bending are mixed in a single view | Clamp the deck and use stereo on centered and offset load cycles | Bow fails to converge on refinement or measured rebound reverses |
| **Table friction and tray mass**<br>1, kg | Assume surface coefficient 0.44 and deck mass 0.085 kg<br>Tray displacement and yaw at first handoff | Known mark spacing gives travel, with unknown impulse | Measure tray drag, carton sliding and first handoff separately | Matching the observations requires switching friction between phases |
| **Carton thickness, weight and compression**<br>mm, kg, N/m | Assume width 78.74 mm, mass 0.84 kg and stiffness 2200/1700 N/m<br>Gap, insertion force and closure | Top gap is visible. Local crush and global tilt are hard to separate | Weigh and compress both sections, holding out an insertion angle | Insertion requires excess travel, deep penetration or hidden support |
| **Drift after withdrawal**<br>mm, s | Score over 0.8 s and observe 30 s more<br>Slow rebound and delayed instability | Clip length limits drift estimates | Extend recording with synchronized deck load | Immediate collapse on withdrawal or sustained loss of deck support |
| **Grip loss and secondary supports**<br>s, N | Simulated contact history and edge geometry<br>Tipping, bridging and free flight | Order is visible. Occlusion hides load paths | Use a low catch fixture with synchronized images, wrist and bench reactions | An integrity violation precedes the event, bridging lacks sustained support or contact remains in free flight |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Draw displacement<br>`draw_y` | mm | 120 | Overhead markers and scale | Top tray displacement toward the near edge relative to the next layer is positive |
| Right jaw gap<br>`gap_r` | mm | 250 | Jaw encoder and gauge blocks | Measured pad separation, positive on opening. Log the target separately |
| Pad normal force<br>`pad_n` | N | 1000 | Thin force transducer | Positive into the object, separate for each finger and wrist |
| Wrist vertical force<br>`wrist_fz` | N | 1000 | Two six-axis wrist transducers | Rotate into world axes, tare tool weight and count upward load on the object positive |
| Wall fold angle<br>`fold_q` | deg | 240 | Stereo fiducials | Zero when folded inward, increasing to 90° upright on each wall |
| Crease torque<br>`fold_m` | N·m | 1000 | Torquemeter and angular encoder | Subtract fixture gravity torque and count opening torque positive |
| Short-strip delay<br>`lag` | s | 60 | Synchronized wrist RGB | First sustained crossing at or below 20% for at least 0.12 s. Subtract long from short and flag censored events |
| Midpoint bow<br>`bow` | mm | 240 | Three-point stereo tracking | Project into the tray frame. Outward distance from the endpoint chord is positive |
| Carton compression<br>`compression` | mm | 500 | Platen displacement gauge | Unloaded minus current width for each upper and lower section |
| Deck support<br>`deck_fz` | N | 1000 | Segmented force plate | Upward reaction is positive. Tare the empty tray and synchronize with pad loads |
| Carton tilt<br>`tilt` | deg | 240 | Synchronized multi-view markers | Unsigned angle between carton axis and world up, zero when upright |
| Edge clearance<br>`edge_y` | mm | 240 | High-speed side view | Near-edge y minus carton-center y, positive beyond the edge |

## 6 Acceptance criteria

### 6.1 Task feasibility

Integrate continuously from the same reset. Require a loaded draw exceeding 50 mm, at least 40 ms of opposing load and at least 160 ms of hands-free opening. Each carton needs grip, lift and carry, with both pads still contacting during at least 8 ms of deck support at 30% of weight or more. Six cartons must fit the deformed lower footprint, with gap below 1.5 mm, support above 45% of weight, tilt below 4° and walls within 8° of upright. Require alignment, compactness, low speeds, upright stock, a flat tray and clear hands for 20 consecutive steps.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | In the 3.17 archive, replay five references from normalized actions and check 15,301 transitions. Reintegrate independently from XML. Four primary traces retain their mechanisms in all 16 runs at 0.25, 0.3125, 0.4 and 0.5 ms. The falling carton center still differs by up to 47.01 mm from nominal. All four violate limits at 1 ms. Of 38 local tests, 5 violate limits. At 0.5 ms, refinement from 6 to 12 cells gives peak bow near 12.38–12.46 mm. On 4.1, independent CPU integration reproduces all 15,302 transitions. GPU checks compare scorers per transition and check degenerate contacts against double-precision geometry. |
| Validation | Video supports part of the response. When the long blue strip reaches 20% of baseline in the template left wrist, remaining short-strip fractions are 75% in the recording, 0% in the older model and 78.3% with gussets. Lags are 0.90, 0 and 1.76 s. Of 97 additional recordings, all 38 with both wrists measurable show the long side first. The final top-to-rim span ratio of 1.025 falls below 1.119–1.276 in 12 held-out examples. Physical validation is inconclusive without bench loads, independent review and public source recordings. |
| Uncertainty Quantification | In the 3.17 archive, the project uses Uncertainty Qualification to bound applicability. Across 16 seeds with paired initial conditions and parameters, assumed ±1% and ±8% spreads give 96 runs, with 73 matches, 2 other valid outcomes and 21 rejections. At ±1% both fixed actions and feedback are tested. At ±8% only feedback is tested. Counts include all rejections and cannot establish production probabilities. On 4.1 CUDA the optimized native-contact path delivered the first carton in 19/20 windows, the corrected path in 20/20. Floating-point reductions may differ with the same seed. |
| Dynamics | In the 3.17 archive, subtract gravity and contact impulses from each free subtree’s momentum change. On the four primary traces, per-interval axis force residuals stay below 0.001 N and critical-window axis moment residuals at or below 0.00311 N·m. Final table load of 50.695 N agrees with the weight of tray and six cartons. The bridge exceeds the 11 mm lower soft stop by 0.287 mm, within the 0.5 mm allowance. This compression needs a bench test. For 4.1 CUDA, linear momentum of 21 free trees was checked over 40 ms intervals. Peak axis-equivalent force residual was 0.01729 N across five drives. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Drive walls by frame or weld a carton to the hand | Verify 14 wrist and gripper drives, 11 free trays and 10 free cartons. Reject external forces, mocap bodies and payload gravity compensation. Recompute state hashes from commands. |
| Prop the tray with cartons or hold a carton at the end | Require empty self-holding first. Audit handoff at substep resolution, exclude hand contacts in the final window and add a 30 s dwell. |
| Exploit penetration, seam separation or excess compression | Limit depth to 1.6 mm, corner seams to 3 mm, facet joins to 2.5 mm and compression to 17/11.5 mm. Preserve the first violation. Reject 9 of 23 command controls. |
| Infer failure from script names or count checkpoint completion as a full run | Reclassify from lift, contact, tilt and edge crossings. The tip and bridge recordings end at demonstration cuts while Gym remains recoverable. Full evaluation starts at reset. |
| Leak privileged state or discard invalid attempts | Supply only sensor observations. Exclude info, seeds, true fold angles and demonstration labels. Compare all three policies on paired held-out starts and count invalid attempts. |
| Skip contact updates, allow missing grip samples or select only fast windows | Match the initial state, action hash and 80 substeps in full timings. Keep rejected trials and check overlapping grip and support per substep. Separate window throughput. |

### 6.4 Calibration basis and expert review

Reviewers should inspect die lines, glue, loading and cyclic fold curves before testing whether one parameter set explains sliding, rebound and insertion loads. There is no formal sign-off. Candidate gripper geometry and aggregate optical measurements guide the model. Strip clearance uses a sustained threshold against the median of five baseline samples. Occlusion, projection and wrist pose affect it. Only verifiable physical bench measurements count as real samples.

### 6.5 Success and failure mechanisms

**Success**　In the 3.17 archive, success and the timing fit paced each complete six handoffs in 3,977 steps over 159.08 s. They share the first 990 steps. Maximum center drift over 30 additional seconds is 0.520 and 0.681 mm respectively. Removing straightening leaves only 4 accepted cartons. Omitting just the final squeeze still succeeds.

**Failure**　In the 3.17 archive, in tip the right grip is lost at 50.12 s and tilt exceeds 62° at 50.36 s, followed by support from a left non-pad link. In bridge right contact loss is sampled at 98.64 s without a lift. The table and rim share load without hands for 2.2 s, ending at 4.224 and 4.016 N. In drop the grip is lost at 139.80 s. After 9 free intervals totaling 0.36 s, off-table termination occurs at 140.16 s. Landing is unobserved. The 4.1 CPU and corrected GPU report tip, bridge and grip loss at 50.32, 98.92 and 139.84 s. Off-table termination is at 140.20 s.

**Counterfactual**　In the 3.17 archive, edit wrist commands only, keeping physical settings fixed. Removing horizontal push limits peak tilt to 40.56°. A vertical lift after the same shallow pinch gives 1.70°. Canceling pitch during the surge at a commanded gap of 71 mm preserves contact through the observation window. These tests ask whether the events disappear. They do not require full recovery. In four 4.1 GPU interventions all three target failures disappeared and omitting straightening reduced accepted cartons from six to four.

### 6.6 RL effectiveness

**Status**　Only two-handed opening has a policy evaluation. The full Gymnasium task provides demonstrations and 23 stage starts. A reference controller achieves six-carton completion. No end-to-end packing policy was trained.

**Observations**　The full task uses 54 proprioceptive values for position, velocity, control targets and two six-axis wrist wrenches, with optional head and wrist RGB. The 835-value state is diagnostic. Opening uses 34 values for stage, prior depth, wrist image features and wrenches. The 4.1 GPU policy receives 54 proprioceptive values. GPU Gym supports separate read-only RGB rendering. The CPU interface provides calibrated three-view observations.

**Actions**　Full actions are 14 normalized increments. For each wrist, left then right, use dx, dy, dz, yaw, pitch, gap and roll. After a scripted approach, opening makes two four-way decisions for finger depth and arc length.

**Reward and constraints**　Full-task reward uses potential differences for draw, opening, grasp, placement and dwell minus action cost. Add 12 for success, subtract 5 on terminal failure and cancel positive progress on integrity rejection. A sparse success reward is optional. Opening scores terminal success, invalid contact or ordinary failure with a peak pad load penalty. CUDA uses potential differences. The device path auto-resets on the terminal step and preserves the last observation for timeout bootstrapping.

**Evaluation**　In the 3.17 archive, training seeds 1200–1263 cover 16 action pairs each for 1,024 records. On the same 64 held-out starts at 7200–7263, fitted Q iteration, the best fixed pair and random actions succeed 60, 40 and 6 times, with 4, 20 and 25 invalid attempts. Full policy testing still needs unseen layouts, materials and complete physical tasks. On the same held-out set the frozen policy and baselines on 4.1 CPU succeeded 59, 40 and 6 times, with 5, 20 and 25 invalid attempts.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **MuJoCo** 3.17.0<br>Newton · elliptic · implicitfast · Gymnasium 1.4.0 | Task archive<br>Full bimanual task and opening training with free trays and cartons, closed-chain grippers and a fixed timestep. | Two related successful references and three failure mechanisms. Policy evaluation covers opening only. Results are sensitive to timestep and materials. | Release build with no kernel changes. Added gussets, faceted walls, rate-limited drives, contact auditing and Gym interfaces. | [Loads and failure events](../../evidence/stone/mechanisms.json) · [Timing fit](../../evidence/stone/paced-summary.json) · [Seven timestep settings](../../evidence/stone/steps.csv) · [Facet refinement and controls](../../evidence/stone/tests.json) · [Opening policy evaluation](../../runners/stone/stone/reports/gusset/opening/metrics.json) |
| **MuJoCo** 3.17.0<br>hold2 · global substepping | Diagnostic<br>External speed-triggered global substeps. The 15 diagnostic combinations include changes to impedance ratio and a gentler bridge command. | Fixed steps exceed facet-join limits at impratio 18 and 22 for bridging. Refinement retains the event within limits in both cases. Nominal bridging refines 15/2532 intervals. | A Python scheduler changes step size, interpolation and audit duration together. The contact kernel is unchanged. Stability under arbitrary policies remains untested. | [Speed-triggered global substeps](../../evidence/stone/adaptive.csv) |
| **MuJoCo** 4.1.0<br>CPU · implicitfast · elliptic · Gymnasium 1.4.0 | Task archive<br>Double-precision 4.1 reference for two positive and three negative demonstrations plus the frozen opening policy. | Observations and rewards agree for 15,302 transitions. Independent XML integration gave zero maximum position and velocity error. Drop requires a 40 ms hold. | Release kernels. Version-specific sensors and 23 new restart states. | [4.1 replay and verification](../../runners/stone/stone/v41.py) · [Full MJCF](../../runners/stone/stone/scenes/gusset/full.xml) · [4.1 independent check](../../runners/stone/stone/reports/gusset41/verified.json) · [4.1 held-out opening results](../../runners/stone/stone/reports/gusset41/opening/metrics.json) |
| **Newton** 1.9.0<br>MuJoCo Warp 4.1.0 · Warp 1.20.1 · baseline | Diagnostic<br>Single-world timing control with native contacts and 0.5 ms steps on the video-paced commands. | Both search8 controls delivered six cartons at a median full-episode RTF of 0.454. The unsuccessful shared-GPU trial is retained separately. | Newton provides the layout and control maps. Dynamics use the original compiled model. SolverMuJoCo runs each substep. | [Newton and MJWarp integration](../../runners/stone/stone/gpu/bridge.py) · [CUDA measurements and rejected trials](../../runners/stone/stone/reports/gusset41/gpu/summary.json) · [CUDA per-cycle samples](../../runners/stone/stone/reports/gusset41/gpu/samples.npz) |
| **Newton** 1.9.0<br>MuJoCo Warp 4.1.0 · Warp 1.20.1 · symbolic · Schur | Diagnostic<br>Native contacts, fixed reset and video-paced actions, including host reward and logging. | Both search8 trials passed. Median RTF 0.815 and paired speedup 1.79×. First handoff succeeded in 19 of 20 repeat windows. | Reschedule collision and constraint work, then eliminate blocks from the live Jacobian, retaining numerical fill. | [CUDA measurements and rejected trials](../../runners/stone/stone/reports/gusset41/gpu/summary.json) · [CUDA per-cycle samples](../../runners/stone/stone/reports/gusset41/gpu/samples.npz) · [Sparse Newton direction](../../runners/stone/stone/gpu/symbolic.py) · [Offline cross-check](../../runners/stone/stone/gpu/evidence.py) |
| **Newton** 1.9.0<br>MuJoCo Warp 4.1.0 · Warp 1.20.1 · resolved · CUDA Graphs | Task archive<br>Host and CUDA scoring checked on the five complete demonstrations. Two successes and three intended failures. | Across 1,224,160 substeps with dual host scoring and impulse checks there were no overflows or zero normals. Two CUDA-scored timings reached median RTF 1.229. In separate order-reversed pairs with identical scoring and logging, median wall time fell from 335.94 s to 128.61 s (2.61×). Policy inference excluded. | Extend symbolic with coincident-witness handling, guarded EPA retry and zero-normal completion. Host and device retain the same handoff gates. | [CUDA measurements and rejected trials](../../runners/stone/stone/reports/gusset41/gpu/summary.json) · [CUDA per-cycle samples](../../runners/stone/stone/reports/gusset41/gpu/samples.npz) · [Newton and MJWarp integration](../../runners/stone/stone/gpu/bridge.py) · [Sparse Newton direction](../../runners/stone/stone/gpu/symbolic.py) · [Degenerate contacts](../../runners/stone/stone/reports/gusset41/ccd/cases.json) · [Degenerate manifold handling](../../runners/stone/stone/gpu/manifold.py) · [CUDA training interface](../../runners/stone/stone/gpu/tensor.py) · [Offline cross-check](../../runners/stone/stone/gpu/evidence.py) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Rollouts, controls and policy evaluation

### 4.1 double precision and CUDA

Each of five command streams ran on CPU and CUDA. Both use 25 Hz actions with 80 collision updates per cycle. All three failures on the corrected GPU path matched CPU event frames. Position differences cover the tray and ten carton origins. The final column gives the maximum axis-equivalent force residual from free-tree linear momentum on CUDA.

| Trace | Steps | Event | Accepted CPU / GPU | RMS / mm | Max / mm | Residual / mN |
| --- | --- | --- | --- | --- | --- | --- |
| `paced` | 3977 | [Six stable](../../runners/stone/stone/reports/gusset41/paced/manifest.json) | 6 / 6 | 0.321 | 4.216 | 17.292 |
| `success` | 3977 | [Six stable](../../runners/stone/stone/reports/gusset41/success/manifest.json) | 6 / 6 | 0.104 | 0.884 | 13.891 |
| `tip` | 1311 | [tip_over_rim · 50.32 s](../../runners/stone/stone/reports/gusset41/tip/manifest.json) | 0 / 0 | 0.075 | 2.605 | 15.453 |
| `bridge` | 2532 | [bridge_from_stock · 98.92 s](../../runners/stone/stone/reports/gusset41/bridge/manifest.json) | 3 / 3 | 0.140 | 3.451 | 13.425 |
| `drop` | 3505 | [lost_over_edge · 139.84 s](../../runners/stone/stone/reports/gusset41/drop/manifest.json) | 3 / 3 | 0.259 | 23.174 | 13.410 |

The drop replay holds the servo targets for one extra cycle and ends off table at 140.20 s. A negative check passes by reproducing the intended event. Tip and bridge keep recovery possible. The frozen opening policy scored 59/64 on 4.1 CPU, versus 40/64 fixed and 6/64 random.

[CUDA scoring, performance and degenerate contacts](../../runners/stone/GPU.md)

### 3.17 reference drives and films

The five references share a model and initial state. The last column shows peak per-axis equivalent force residuals from independent XML integration. Events and residuals link to the records.

| Trace | Steps | Time / s | Accepted | Event | Gym status | Residual / mN |
| --- | --- | --- | --- | --- | --- | --- |
| `success` | 3977 | 159.08 | 6 | [success](../../runners/stone/stone/reports/gusset/success/result.json) | success | [0.117](../../runners/stone/stone/reports/gusset/success/balance.json) |
| `paced` | 3977 | 159.08 | 6 | [success](../../runners/stone/stone/reports/gusset/paced/result.json) | success | [0.120](../../runners/stone/stone/reports/gusset/paced/balance.json) |
| `tip` | 1311 | 52.44 | 0 | [tip_over_rim](../../runners/stone/stone/reports/gusset/tip/result.json) | running · cut | [0.143](../../runners/stone/stone/reports/gusset/tip/balance.json) |
| `bridge` | 2532 | 101.28 | 3 | [bridge_from_stock](../../runners/stone/stone/reports/gusset/bridge/result.json) | running · cut | [0.452](../../runners/stone/stone/reports/gusset/bridge/balance.json) |
| `drop` | 3504 | 140.16 | 3 | [off_table](../../runners/stone/stone/reports/gusset/drop/result.json) | off_table | [0.117](../../runners/stone/stone/reports/gusset/drop/balance.json) |

### How gussets change the opening sequence

At a short-end angle near 40°, the long wall is at 34.9° with four panels and 65.7° with gussets. Wrist commands differ, so compare responses only. The CSV retains both source clocks.

![Corner at matched end angle](../../evidence/stone/corner.jpg)

[MP4](../../evidence/stone/corner.mp4) · [Still](../../evidence/stone/corner.jpg) · [CSV](../../evidence/stone/corner-clock.csv)

### Intervening on wrist commands

The original runs on the left and the control on the right. Each frame advances 40 ms at 10 fps playback. The drop freezes at off-table termination while its control continues for 2 s. Held frames are flagged in the CSV.

| Trace | Command edit | Simulation and readings |
| --- | --- | --- |
| [tip](../../evidence/stone/tip-controls.json) | `without_xy` | [MP4](../../evidence/stone/tip.mp4) · [Still](../../evidence/stone/tip.jpg) · [CSV](../../evidence/stone/tip-clock.csv) |
| [bridge](../../evidence/stone/bridge-controls.json) | `vertical_pick` | [MP4](../../evidence/stone/bridge.mp4) · [Still](../../evidence/stone/bridge.jpg) · [CSV](../../evidence/stone/bridge-clock.csv) |
| [drop](../../evidence/stone/drop-controls.json) | `pitch_0pct` | [MP4](../../evidence/stone/drop.mp4) · [Still](../../evidence/stone/drop.jpg) · [CSV](../../evidence/stone/drop-clock.csv) |

### 3.17 two-handed opening subtask

| Policy | Success | Invalid | Other misses | Mean return |
| --- | --- | --- | --- | --- |
| Fitted Q iteration | 60/64 | 4 | 0 | 0.852 |
| Fixed pair | 40/64 | 20 | 4 | 0.380 |
| Random | 6/64 | 25 | 33 | -0.257 |

After a scripted approach the policy learns depth and arc length. The empty tray must remain open for at least 0.5 s after release. The six-carton film uses a reference controller.

## Reproduce from reset

[Setup, training and replay](../../runners/stone/README.md) · [Five reruns and four interventions](../../evidence/stone/reproduction.json)

Use Python 3.12 for 4.1. From the repository root, verify the archive and run the full video-paced sequence on CUDA.

```shell
cd runners/stone
python -m pip install -r requirements-gpu.txt
python -m stone.gpu.evidence check
python -m stone.gpu.bench run --preset resolved --modes paced --out ./gpu41
```

To reproduce 3.17 use a separate Python 3.14 environment at the repository root. Choose a fresh directory for each replay. Supply only wrist commands during integration.

```shell
cd runners/stone
python -m pip install -r requirements-3.17.txt
python -m stone.paper_quickstart
python -m stone.paper_gym success paced tip bridge drop --workers 5
python -m stone.reproduce success --out ../../work/C10/success --balance
```

All public footage is simulated. The corner comparison matches short-end angle across different wrist paths. Physical footage is summarized only. Image geometry alone cannot identify forces.

## Protocols and evidence

[stone-v1](../../evidence/stone/protocol.json) · [stone-41](../../evidence/stone/protocol-4.1.json)

| Evidence | Scope |
| --- | --- |
| [Independent reruns](../../evidence/stone/reproduction.json) | Five traces and four edits re-integrated from reset with full trajectory hashes. |
| [Reproduction entry point](../../runners/stone/stone/reproduce.py) | Integrate normalized commands and optionally audit momentum using a separate XML load. |
| [Full MJCF](../../runners/stone/stone/scenes/gusset/full.xml) | Gripper meshes use relative paths. See the protocol for model and action digests. |
| [Candidate gripper provenance](../../runners/stone/stone/assets/robotiq_2f85/provenance.json) | ROS-Industrial license and individual hashes are preserved. Hardware identity remains open. |
| [Commands and transitions](../../runners/stone/stone/reports/gusset/dataset/manifest.json) | 11,324 steps in four primary traces with demonstration cut flags. |
| [Timing-fit actions](../../runners/stone/stone/reports/gusset/paced/manifest.json) | 3,977 additional steps under the success array key. |
| [Stage starts](../../runners/stone/stone/reports/gusset/starts/verified.json) | Restore checks on 23 curriculum starts. |
| [Loads and failure events](../../evidence/stone/mechanisms.json) | Interval dynamics, tilt, bridge support and free flight for the primary traces. |
| [Handoffs and bow](../../evidence/stone/handoffs.json) | Six lift and deck transfer times, with peak long-wall bow at 30.92 s. |
| [Timing fit](../../evidence/stone/paced-summary.json) | Grasp timing uses the same demonstration and is excluded from independent holdout counts. |
| [Seven timestep settings](../../evidence/stone/steps.csv) | 28 runs across four traces distinguish event matches, state matches and violations. |
| [Facet refinement and controls](../../evidence/stone/tests.json) | 38 local tests starting with a folded tray. |
| [23 command interventions](../../evidence/stone/interventions.csv) | Edited axes, windows, failed gates and outcomes. |
| [96 perturbation trials](../../evidence/stone/perturbations.csv) | Matched seeds with integrity rejections retained. |
| [Grouped counts](../../evidence/stone/validation.json) | Includes rejected controls and the nominal upper gap at spreading. |
| [Speed-triggered global substeps](../../evidence/stone/adaptive.csv) | Fixed-step and hold2 diagnostics. The light label denotes a gentler bridge command. |
| [Opening energy](../../evidence/stone/energy_0.5ms.json) | Stage work and energy residuals over the first 990 steps. |
| [Static feasibility](../../evidence/stone/statics.json) | Feasible contact loads on frozen geometry only test support plausibility. |
| [Opening tempo](../../evidence/stone/tempo.csv) | Vary stroke duration and record strip clearance and gate failures. |
| [Aggregate image constraints](../../evidence/stone/image-priors.json) | Optical diagnostics for a template, 97 further clips and 12 end poses. No raw footage, measured loads or sign-off. |
| [Simulated films and clocks](../../evidence/stone/media.json) | Hashes, keyframes and clocks for five simulated clips. Only comparison data and digests remain for the older version. |
| [Opening training](../../runners/stone/stone/train_opening.py) | Offline finite-horizon fitted Q iteration and paired evaluation. |
| [Opening policy evaluation](../../runners/stone/stone/reports/gusset/opening/metrics.json) | 64 held-out starts shared with fixed and random baselines. |
| [Opening policy sensitivity](../../evidence/stone/transfer.json) | Frozen policy under timestep refinement and wider material variations. |
| [4.1 independent check](../../runners/stone/stone/reports/gusset41/verified.json) | Checks of 23 curriculum states and command replay. See the 4.1 protocol for per-run data. |
| [4.1 held-out opening results](../../runners/stone/stone/reports/gusset41/opening/metrics.json) | Same policy and 64 held-out seeds. Evaluation covers opening only. |
| [CUDA measurements and rejected trials](../../runners/stone/stone/reports/gusset41/gpu/summary.json) | Separate native searches, mechanism checks, handoff trials and parallel throughput. |
| [CUDA per-cycle samples](../../runners/stone/stone/reports/gusset41/gpu/samples.npz) | Periods, exclusivity samples, position errors, decisions and rewards. |
| [Degenerate contacts](../../runners/stone/stone/reports/gusset41/ccd/cases.json) | Thirteen poses with two additional grazing fixtures. |
| [4.1 replay and verification](../../runners/stone/stone/v41.py) | Integrate commands and check XML replays, reward and terminal state. |
| [Newton and MJWarp integration](../../runners/stone/stone/gpu/bridge.py) | Keep the original MJCF and check mappings and coefficients. |
| [Sparse Newton direction](../../runners/stone/stone/gpu/symbolic.py) | Elimination planning from current constraint rows. |
| [CUDA training interface](../../runners/stone/stone/gpu/tensor.py) | On-device reward, termination and same-step masked resets. |
| [Offline cross-check](../../runners/stone/stone/gpu/evidence.py) | Verify command pairs, timing, contact and scoring evidence. |
| [Degenerate manifold handling](../../runners/stone/stone/gpu/manifold.py) | Reorder coincident first witnesses and retry only under geometric conditions. |

Physical measurements and expert approval require separate records. Method references inform test design.
