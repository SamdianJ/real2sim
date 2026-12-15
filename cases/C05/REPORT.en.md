# C05 · Pressing a long cable into a two-leaf clip

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Targeted checks**　VBD rods and hinges can open, pass and reclose the clip.

**Key evidence**　Repositioning the remote cable reduces peak guide force from 74.98 to 1.90 N.

**Current limitation**　Floor gap, support and peak opening depend on the stress-free curve.

**First measurement**　Measure the free cable and unloaded torque loops of both leaves

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Press the arched middle of a full board cable through a two-leaf clip with a forked tool. The jacket must open the leaves by contact. After it passes fully, both leaves return. With the tool removed, the cable stays seated while the plugs and remote route remain constrained.

**Initial conditions**　Join 5 curves into one material line with two plugs and four fixed guides. The static CAD route is 790.08 mm long. Raising the working span gives 796.06 mm. The leaves start almost closed. Reconstruction gives 0.19 mm nearest tool clearance but 5 penetrating pairs at a remote guide. An equal-length control keeps the rest curvature and moves only 15 remote material points at t=0.

**Boundary and actuation**　Fix two material points at each end. Both leaves of CableHolder001_01 turn independently under passive centering drives and soft stops. Gravity loads the cable and is compensated on the leaves. A control disables contact on the visible tool while retaining fixture collisions.

![Archived simulation keyframes](../../evidence/video/C05.jpg)

[Video source](../../evidence/video/C05.mp4) · [Frame clock](../../evidence/video/C05-clock.csv) · 5.23 s · 30 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C05.zh.vtt) · [English stage subtitles](../../evidence/video/C05.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **FR3 and wrist adapter**<br>Joint angles, rates, tool pose and aperture plus measured drive and external loads. | Articulated rigid | **Model**　Production arm with station-specific tooling. FR3 assets or kinematics exist. Station extrinsics and tolerances are missing.<br>**Physics**　Rigid links. Verify pads and coatings.<br>**Open**　Wrist compliance, payload, bandwidth and pad friction. |
| **Forked pressing tool**<br>Height, speed, force on each tine and lateral offset. | Rigid | **Model**　Custom tool. Two contact boxes and tool center reference with 24 mm center spacing. Machining and centering tolerances are missing.<br>**Physics**　Hard tool with unknown coating and edge radii.<br>**Open**　Load imbalance, pad compression and fixture tilt. |
| **Jacketed cable and fixed ends**<br>Track the 70 nodes, 69 segments and 7.07 mm diameter, route, bending, stretch and joint jumps. | 1D deformable | **Model**　Assembly route known. Jacket part number unspecified. USD supplies the assembled curve and wire_path.py the working span. No conductor section.<br>**Physics**　Demo priors are 0.05 kg/m, EA=100 N and EI=GJ=0.0013 N·m².<br>**Open**　Jacket flattening, pretension, terminal twist and local buckling. |
| **Two returning leaves**<br>Hinge angles, rates, moments and opening. About 5 g per leaf with ±90° stops. | Articulated rigid | **Model**　Genesis task-board asset. Installed part unknown. USD defines geometry, axes and acceleration drives. Missing torque curves and measured inertia.<br>**Physics**　Rigid leaves with torsion springs. Test flexure for integral molded parts.<br>**Open**　Preload, play, bearing friction, impact stops and fatigue. |
| **Base, fixed guides and plugs**<br>Floor gap, fixed exit poses and guide reactions. | Rigid | **Model**　Named digital components with no metrological qualification. USD provides 109 extracted convex pieces in addition to board and press.<br>**Physics**　Rigid fixtures with unknown finish.<br>**Open**　Guide deflection, loose plugs and board warp. |

## 3 Physics and response

**Action, loads and response**　Tool force passes through the cable. Each lip opens as its contact moment exceeds the return torque. The jacket slides through the throat and the leaves close. Released bending energy competes with retention during withdrawal.

**Model**　Solve the entire cable, revolute joints and convex contacts in one VBD system. Prescribe only tool height. Contact generates insertion load. Convert acceleration gains using axis inertia and verify the resulting stiffness and damping in an unloaded test.

**Omitted effects**　Plug extraction, current loops, jacket failure and fatigue are excluded. Baseline cable–clip contact is frictionless and fixture pairs are filtered. Check tool clearance to base and leaves separately. Use a local shell or solid if jacket flattening dominates.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Adapter | Assembly and stress-free reference | Inspect each capsule against every convex part, tool and board. Solve placement only before integration. Keep endpoints, working region and segment lengths fixed. Minimize remote displacement and curvature changes. Save rest geometry separately. | Require nonnegative initial clearance. Compare original, equal-length prestrain, revised rest shape and stopped press. Exclude remote spikes in the first 10 ms from spring fitting. |
| Configuration | Rod and revolute returns | Retain the full route, gravity and two hinges. Convert gains using I_axis=I_cm+m d². Check unloaded sag and leaf return before insertion. | No-press and no-spring controls must fail as expected. Compare angles and tool load without clipping state to 90°. |
| Adapter | Press and stop contacts | Output each tine load, base reaction and opening moment separately. Drive a compliant slide or FR3 from measured motion. Restore tool–fixture collisions. Parameterize stops and axis friction. | Check clearance, full passage, closure and impulse at negative, zero and positive offsets. |
| Conditional kernel work | VBD active limits and rod–convex contact | If overshoot persists after refinement, replace soft stops with unilateral constraints or implicit local limits. Trigger substeps by swept distance for missed crossings. Add cross-section compliance only if supported by compression tests. | Impacts must generate no net energy. Event time, peak angle and floor gap must stabilize under time and geometry refinement without hard angle clipping. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Contact and initial opening**<br>0–0.15 s | Descend from a pre-contact pose and slow down. | Downward normals from both tines produce opposing opening moments through the jacket. | Tool loading should precede significant opening. Compare the gravity-only case.<br>Detect first total force &gt;1 mN and log both angles and material motion. The 1 mN threshold belongs to this rig. |
| **Cross the throat**<br>0.15–0.46 s | Continue to the lowest position. | Tool reaction, both lip normals, return moments, stop impacts and cable forces. | Distinguish center crossing from full passage of the upper jacket surface.<br>Measure lip gap, crossing fraction, top of jacket and minimum floor gap. Retain any early event time. |
| **Dwell and reclose**<br>0.46–1.5 s | Hold the tool height. | Springs and hinge damping close the mouth. The base may support the cable. | Both leaves approach zero with a retention margin.<br>Record angle versus time, force versus travel and clearance to the closed mouth. |
| **Withdraw**<br>1.5–2.22 s | Raise the press about 103 mm. | The tool unloads as guides, terminals and clip take restoring forces. | Prevent adhesion and tool-following. Keep the two remote support points free.<br>Identify the last tool reaction and check geometric separation independently. |
| **Passive retention**<br>2.22–2.85 s | Keep the tool clear. | Only gravity, internal forces, terminal constraints and passive clip remain. | Both leaves close and the jacket stays under the lips for the last 0.25 s.<br>Measure retention, clearance and rebound every step. Additional extraction tests require a defined load. The source covers withdrawal only. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Leaf kθ, cθ, preload and stops**<br>N·m/rad, N·m·s/rad, N·m | Multiply source gains 50 s⁻² and 14.14 s⁻¹ by axis inertia for a prior.<br>Peak opening, free return time and rebound from stops. | Video gives angles and return near zero. It cannot separate inertia and torsional stiffness. | Remove cable. Push a leaf slowly through a known lever and release freely from two angles. Measure inertia independently. | Gains interpreted directly as N·m/rad, or undamped free return masked by excessive contact dissipation under load. |
| **Free cable length, EI and pretension**<br>m, N·m², N | Clamp references and bare cable bending.<br>Sag without the press, opening threshold and insertion force curve. | Arch height and remote movement are visible. Pretension is underdetermined. | Allow settling, then load in steps at varied arch heights and end spacing. Measure force and shape. | Complete seating without the press, or an arch sustained only by locking interior nodes. |
| **Effective diameter, lip clearance and friction**<br>m, 1 | Gauges, imaging and extraction coupons.<br>Crossing time, peak angles, rebound and pull-out load. | Close views estimate width. Use two views or synchronized triggering through occlusion. | Vary diameter and offset. Insert slowly and reverse. Test jacket compression separately. | Passage by penetration, escape through a closed clip or a definite positive gap below measurement resolution. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Press height<br>`tool_z_m` | m | 500 | Encoder or marker | Positive upward in the clip frame. |
| Press reaction<br>`tool_N` | N | 2000 | Instrumented tines | Norm of the two reaction vectors summed. Store axial component and split separately. Start at 2 kHz for process histories. Verify impact bandwidth with faster preliminary recordings. |
| First leaf angle<br>`angle1_deg` | deg | 500 | Hinge encoder or fast close-up | Signed about local X from closed zero. |
| Second leaf angle<br>`angle2_deg` | deg | 500 | Hinge encoder or fast close-up | Same convention, usually opposite in sign. |
| Effective lip spacing<br>`throat_m` | m | 500 | Calibrated close-up and CAD | Minimum true lip-to-lip distance on the working section. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Require loading, opening, center crossing, full jacket passage, separation and continuous retention. Effective width must reach at least 95% of diameter, final angles within ±2°, tool withdrawal &gt;80 mm and retention &gt;0.5 s after separation. Report positive base clearance and soft-stop checks separately.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Test the distance kernel against boxes, oblique edges and convex penetration. Track segment distances, clamp errors, both returns, tool clearance and stop peaks every substep. Halve the step and vary stop stiffness. Preserve strict scores but flag nanometer-scale signs as unresolved. |
| Validation | Hold out arch height or diameter. Compare order, crossing time, peak angles, peak tool load, work, return and pull-out. Video alone supports timing and angle. Base support and tool reaction require measurements. |
| Uncertainty Quantification | Jointly sample diameter, pre-bend, lip gap, both preloads and tool offset. Separate failure to open, one-sided jam, failure to reclose, insufficient floor gap and rebound. Quote an uncertainty interval around zero clearance. |
| Dynamics | Reconcile press work with cable and spring energy, gravity, friction and stop losses. Unloaded angular frequency depends on kθ/I. Remove tool inertia from measured force. Report impulse and sampling bandwidth for spikes. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Prescribe leaf angles or add hidden anchors. | Drive the press only. Removing return torque should spoil reliable closure. Verify motion at both original auxiliary nodes. |
| Count a brief center crossing as success. | Check lip width and crossing location, then full upper jacket passage and the entire passive hold. |
| Pass the tool through leaves or force insertion by deep penetration. | Audit CAD distances for tool, base and leaves. List filtered pairs. Exclude spontaneous opening or seating from active insertion credit. |

### 6.4 Calibration basis and expert review

Clip designers can confirm material, preload, working angle and fatigue. Prefer unloaded torque–angle and return measurements for cθ. Until available, compare events in close-ups and the archived trajectory.

### 6.5 Success and failure mechanisms

**Success**　The press loads the jacket, the jacket opens both leaves and passive reclosure blocks rebound after withdrawal.

**Failure**　High preload blocks seating. Low preload permits gravity opening. Offset causes one-sided jamming and slow return permits escape.

**Counterfactual**　Remove the tool or disable its contacts. Full seating should fail. Remove the spring and check closure loss. Record transient gravity opening and its effect on causal interpretation.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Local cable shape, tool pose, wrist force and visible opening.

**Actions**　Command press position, lateral corrections, speed and force-limited retreat.

**Reward and constraints**　Reward full passage and retention after withdrawal. Reject penetration, locked remote points and high impacts. Require withdrawal for completion.

**Evaluation**　Compare fixed stroke and force-limited baselines. Blind-test diameter, offset, preload and initial arch. Report peak load, recovery, false locks and success.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | Cable length 796.06 mm. Leaf peaks 91.46° and 90.93°. Full passage at about 0.458 s with retention after withdrawal. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-cable-clip) · [Source artifact manifest](../../evidence/monolithic/C05.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-cable-clip/media/franka-cable-clip.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>69 rod segments, 109 convex parts and two independent hinges under prescribed tool height. | VBD rods and hinges can open, pass and reclose the clip. | Reposition equal-length segments at initialization, then vary rest curvature separately. Audit startup spikes and floor gap. | [Newton trial records](../../evidence/newton/C05.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **MuJoCo** 4.0.1<br>MuJoCo flex 1D · hinge | Task archive<br>70-node complete cable and two returning leaves. | Peaks 66.6° and 67.5° with retention. Remote initial overlap is 3.45 mm. | Contact opens both leaves. An independent pull-out control is available. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C05.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 63 records, 16 passed local gates and 47 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C05.json)

### Insertion, end stops and withdrawal

| Condition and ID | Hz / iter. | Local | Jacket through throat / s | Peak angle / ° | Peak tool force / N | Free hold / s | Final bottom gap / µm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original parameters<br>`clip-v1/05-nominal` | 1200 / 32 | Fail | 0.479 | 92.034 | 0.619 | 1.273 | −0.041 |
| Half step<br>`clip-v1/05-half` | 2400 / 32 | Fail | 0.406 | 93.305 | 0.878 | 1.265 | −0.054 |
| Hard stop<br>`clip-v1/05-stiff_stop` | 1200 / 32 | Fail | 0.458 | 91.474 | 0.610 | 1.273 | −0.040 |
| Remove return spring<br>`clip-v1/05-no_spring` | 1200 / 32 | Fail | — | 92.093 | 0.610 | 1.272 | −0.042 |
| Remove tool contact<br>`clip-v1/05-tool_off` | 1200 / 32 | Fail | — | 92.037 | 0.000 | 0.000 | −0.024 |
| Fine step<br>`stage3/05-hz2400-i64` | 2400 / 64 | Fail | 0.398 | 93.344 | 0.989 | 1.256 | −0.074 |
| Halve again<br>`stage3/05-hz4800-i64` | 4800 / 64 | Fail | 0.396 | 94.053 | 1.501 | 1.250 | −0.047 |
| Halve again<br>`stage3/05-hz9600-i64` | 9600 / 64 | Fail | 0.415 | 94.770 | 2.124 | 1.262 | −0.090 |
| Fine step, no tool<br>`stage3/05-hz4800-no-press` | 4800 / 64 | Fail | — | 94.473 | 0.000 | 0.000 | −0.122 |
| Fine step, no spring<br>`stage3/05-hz4800-free` | 4800 / 64 | Fail | — | 94.099 | 1.501 | 1.263 | −0.048 |

The gap is in micrometers to expose its sign. Opening angle, stop overshoot, throat clearance and retention after release are independent checks.

### Equal-length assembly and hinge-stop review

| Condition and ID | Hz / iter. | Local | Initial min gap / mm | Remote peak / N | Peak speed in first 10 ms / (m/s) | Through throat / s | Peak angle / ° | Peak tool force / N |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Recheck published start<br>`clip-placed/05p-original` | 4800 / 32 | Fail | −3.455 | 74.983 | 10.96 | 0.397 | 94.05 | 1.496 |
| Change start<br>`clip-placed/05p-nominal` | 1200 / 32 | Fail | 0.190 | 0.826 | 1.35 | 0.424 | 91.66 | 0.568 |
| Half step<br>`clip-placed/05p-hz2400` | 2400 / 32 | Fail | 0.190 | 1.278 | 1.59 | 0.430 | 92.38 | 0.641 |
| Halve again<br>`clip-placed/05p-hz4800` | 4800 / 32 | Fail | 0.190 | 1.905 | 1.76 | 0.448 | 92.81 | 0.724 |
| Halve again<br>`clip-placed/05p-hz9600` | 9600 / 32 | Fail | 0.190 | 2.673 | 1.90 | 0.439 | 93.13 | 1.101 |
| Stiffen stop<br>`clip-placed/05p-hz2400-strong` | 2400 / 64 | Fail | 0.190 | 1.278 | 1.59 | 0.456 | 90.50 | 0.644 |
| Stiffen stop<br>`clip-placed/05p-hz4800-strong` | 4800 / 64 | Fail | 0.190 | 1.905 | 1.76 | 0.452 | 90.71 | 0.724 |
| Stiffen stop<br>`clip-placed/05p-hz9600-strong` | 9600 / 64 | Fail | 0.190 | 2.673 | 1.90 | 0.524 | 90.92 | 1.101 |
| New start, no press<br>`clip-placed/05p-no-press` | 4800 / 32 | Fail | 0.190 | 1.905 | 1.76 | — | 92.01 | 0.000 |
| New start, no spring<br>`clip-placed/05p-no-spring` | 4800 / 32 | Fail | 0.190 | 1.905 | 1.76 | — | 92.88 | 0.724 |
| New start and rest curvature<br>`clip-placed/05p-reform` | 4800 / 32 | Pass | 0.190 | 0.946 | 0.31 | 0.448 | 91.82 | 0.724 |

Remote force is the peak resultant magnitude over all non-target guides. The initial global check covers all segments, guides, the tool and plate. The strong stop uses 1 N·m/rad and 64 iterations. Initial position and stress-free geometry are independent.

### Different rest shape · effect of initial prestress only

| Condition and ID | Hz / iter. | Local | Jacket through throat / s | Peak angle / ° | Peak tool force / N | Free hold / s | Final bottom gap / mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rerouted rest shape<br>`clip-rest/05p-nominal` | 4800 / 32 | Pass | 0.448 | 91.822 | 0.724 | 1.241 | 1.1757 |
| Half step<br>`clip-rest/05p-half` | 9600 / 32 | Pass | 0.492 | 91.904 | 1.101 | 1.245 | 2.3247 |
| More iterations<br>`clip-rest/05p-it` | 4800 / 64 | Pass | 0.448 | 91.822 | 0.724 | 1.241 | 1.2004 |
| More iterations, half step<br>`clip-rest/05p-it-half` | 9600 / 64 | Pass | 0.451 | 91.904 | 1.101 | 1.230 | 2.4330 |
| Stiffen stop<br>`clip-rest/05p-stop` | 4800 / 32 | Pass | 0.428 | 90.462 | 0.724 | 1.255 | 1.1591 |
| Hard stop, half step<br>`clip-rest/05p-stop-half` | 9600 / 32 | Pass | 0.422 | 90.559 | 1.101 | 1.234 | 1.7534 |
| Hard stop, more iterations<br>`clip-rest/05p-stop-it` | 4800 / 64 | Pass | 0.430 | 90.462 | 0.724 | 1.255 | 1.1764 |
| Hard stop, more iterations, half step<br>`clip-rest/05p-stop-it-half` | 9600 / 64 | Pass | 0.421 | 90.559 | 1.101 | 1.234 | 1.8143 |
| No press<br>`clip-rest/05p-no-press` | 4800 / 32 | Fail | — | 91.764 | 0.000 | 0.000 | 1.6713 |
| Remove tool contact<br>`clip-rest/05p-no-tool` | 4800 / 32 | Fail | — | 91.764 | 0.000 | 0.000 | 1.6655 |
| Remove return spring<br>`clip-rest/05p-no-spring` | 4800 / 32 | Fail | — | 91.905 | 0.724 | 1.227 | 1.5635 |
| Refine step for peak load<br>`clip-band/05p-nominal` | 19200 / 32 | Pass | 0.456 | 91.848 | 1.254 | 1.257 | 1.6449 |
| Refine step again<br>`clip-band/05p-half` | 38400 / 32 | Pass | 0.438 | 91.929 | 1.487 | 1.243 | 1.9574 |
| Fine step, double iterations<br>`clip-band/05p-it` | 19200 / 64 | Pass | 0.457 | 91.836 | 1.254 | 1.256 | 1.6760 |
| Fine step, half contact stiffness<br>`clip-band/05p-low-contact` | 19200 / 32 | Pass | 0.460 | 91.837 | 1.222 | 1.252 | 1.5805 |
| Fine step, double contact stiffness<br>`clip-band/05p-high-contact` | 19200 / 32 | Pass | 0.449 | 91.879 | 1.313 | 1.257 | 1.6329 |

These sensitivity controls were designed after the first rest-curvature run. All original gates are retained. Findings apply only to the specified stress-free curve.

### Isolate the initial tool trajectory

| Condition and ID | Hz / iter. | Local | Jacket through throat / s | Peak angle / ° | Peak tool force / N | Free hold / s | Final bottom gap / mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original start, 9.6 kHz<br>`clip-rise/05v-original` | 9600 / 32 | Pass | 0.454 | 91.904 | 1.101 | 1.230 | 2.2416 |
| Smooth, 4.8 kHz<br>`clip-rise/05v-coarse` | 4800 / 32 | Fail | 0.439 | 91.764 | 0.615 | 1.235 | 2.5736 |
| Smooth, 9.6 kHz<br>`clip-rise/05v-nominal` | 9600 / 32 | Fail | 0.444 | 91.862 | 0.574 | 1.239 | 2.5427 |
| Smooth, 19.2 kHz<br>`clip-rise/05v-half` | 19200 / 32 | Fail | 0.454 | 91.897 | 0.724 | 1.252 | 1.4300 |
| Smooth and slow, 9.6 kHz<br>`clip-rise/05v-slow` | 9600 / 32 | Fail | 0.438 | 91.862 | 0.614 | 1.238 | 2.5324 |
| No press<br>`clip-rise/05v-no-press` | 9600 / 32 | Fail | — | 91.862 | 0.000 | 0.000 | 1.8091 |
| Smooth, no spring<br>`clip-rise/05v-no-spring` | 9600 / 32 | Fail | — | 91.964 | 0.681 | 1.238 | 2.3645 |

The original tool starts at nonzero speed. The smooth start travels 12.8 mm in 105 ms using a quintic, or 150 ms at reduced speed. Subsequent pressing commands match. The rerouted rest curve and throat and reclosure gates stay fixed.

## Video and projection errors

Lower-right close-up. Only in-view centerline points are scored. Check remote placement and stops separately. No local best-fit alignment.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　P95 distance of orange pixels beyond the cable radius · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| New placement and rest shape<br>`clip-rest/05p-nominal` | 10.534 | 3.067 | 0.000 | 12.220 | 145 | [Projection](../../evidence/projection/05-05p-nominal-clip-rest.csv) · [Pixels](../../evidence/pixels/05-05p-nominal-clip-rest.csv) |
| Placement only<br>`clip-placed/05p-hz4800` | 19.638 | 6.524 | 0.000 | 18.482 | 145 | [Projection](../../evidence/projection/05-05p-hz4800-clip-placed.csv) · [Pixels](../../evidence/pixels/05-05p-hz4800-clip-placed.csv) |
| Original<br>`stage3/05-hz4800-i32` | 20.615 | 7.791 | 0.000 | 20.080 | 145 | [Projection](../../evidence/projection/05-05-hz4800-i32-stage3.csv) · [Pixels](../../evidence/pixels/05-05-hz4800-i32-stage3.csv) |
| No press<br>`clip-rest/05p-no-press` | 19.219 | 4.445 | 0.000 | 11.470 | 145 | [Projection](../../evidence/projection/05-05p-no-press-clip-rest.csv) · [Pixels](../../evidence/pixels/05-05p-no-press-clip-rest.csv) |

Clip close-up. Measure one-way excess for visible orange pixels only. The distant end lies outside the image.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C05/run_newton.py --protocol 05p --variant nominal --out work/C05
python runners/newton/cases/C05/score.py work/C05 --out work/C05/rescore.json
```

`clip-placed/05p-nominal` · Fail → Fail · The same individual rules failed in both runs.

| Metric | Archive | Rerun |
| --- | --- | --- |
| `peak_tool_N` | 0.5684659 | 0.5685676 |
| `final_base_gap_m` | -4.511443e-08 | -4.388099e-08 |
| `peak_flap_deg` | 91.66267 | 91.66279 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[05](../../evidence/protocols/05.json) · [05p](../../evidence/protocols/05p.json) · [05v](../../evidence/protocols/05v.json) · [05-stage3](../../evidence/protocols/05-stage3.json) · [05p-band](../../evidence/protocols/05p-band.json) · [05p-rest](../../evidence/protocols/05p-rest.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C05.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-cable-clip) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C05.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C05.json) | Lower-right close-up. Only in-view centerline points are scored. Check remote placement and stops separately. No local best-fit alignment. |
| [Guden spring hinge torque](https://www.guden.com/notes/spring-hinge-torque) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C05.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/franka-cable-clip/media/franka-cable-clip.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
