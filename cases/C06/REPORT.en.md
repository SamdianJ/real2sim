# C06 · Draping carbon fabric over a curved tool

Technical report v1.0.0 · [中文](REPORT.zh.md) · [JSON Schema](case.en.schema.json) · [Case record](case.en.json) · [Catalog](../../README.md)

## Finding and scope

**Migrate first**　VBD shells with sliding jaws can compare two feed sequences.

**Key evidence**　Held-out grip RMSE falls from 3.00 to 0.075 N, while proximity still differs by about 15 percentage points at peak.

**Current limitation**　Final proximity can reward a dropped sheet. Timing errors remain after improving grip.

**First measurement**　Pull-out, cantilever drape and bias shear

> This batch contains simulation evidence only. Physical validation remains inconclusive. There is no expert sign-off or trained or evaluated RL policy. Verdicts apply to local protocols. A control may be expected to fail.

## 1 Task

Two arms already grip the same dry carbon fabric. Compare synchronized lowering with center-first draping followed by sequential edge feed over a spherical cap. After release and withdrawal, compare local contact times, bridging, slip and wrinkles. Let measurements determine the ranking.

**Initial conditions**　A horizontal 384 × 184 mm sheet starts at 510 mm with grip centers at X=±182 mm. Both paths share the same initial sheet, material coordinates, gravity and final tool targets. Every material point has mass.

**Boundary and actuation**　The cap and base are fixed. End effectors follow analytical commands. First prescribe four jaw faces, then drive only fixture centers and motor targets with four compliant sliding fingers. The released sheet evolves freely. The original omits self-contact. Recheck with self-contact if folds overlap.

![Archived simulation keyframes](../../evidence/video/C06.jpg)

[Video source](../../evidence/video/C06.mp4) · [Frame clock](../../evidence/video/C06-clock.csv) · 10.08 s · 24 fps · Included video

Windows use source simulation seconds. Gaps and overlaps are intentional. Each rig starts a separate clock. Use the frame map for slow motion and edits.

[Chinese stage subtitles](../../evidence/video/C06.zh.vtt) · [English stage subtitles](../../evidence/video/C06.en.vtt)

## 2 Entities and state

| Entity and state | Class | Standardization, drawings, material and unknowns |
| --- | --- | --- |
| **Two FR3 arms and wide clamps**<br>Joint angles and rates, end poses, openings and measured drive and external loads. | Articulated rigid | **Model**　Production arms, custom tooling. FR3 assets or kinematics are available. Calibration extrinsics and assembly tolerances are missing.<br>**Physics**　Rigid links. Check pad materials and coating.<br>**Open**　Wrist compliance, payload, servo bandwidth and pad friction. |
| **Four wide jaw faces**<br>Each measures 128 × 34 × 6 mm. Track aperture, normal load, effective contact length and edge slip. | Rigid | **Model**　Custom jaws. Local offsets, half dimensions and gains are known. No parallelism or pad compression drawings.<br>**Physics**　Use hard plates initially. Real faces may have elastic layers.<br>**Open**　Gap, compliance, imprint, directional friction and wrist tracking. |
| **Single dry carbon-fiber ply**<br>325 material nodes and 576 triangles. Store warp and weft, in-plane strain, shear angle, curvature and rest area. | 2D shell | **Model**　Commercial fabric class, no roll lot or weave certificate. Flat dimensions and mesh are available. The 2/2 twill texture gives no yarn-level mechanics.<br>**Physics**　Areal density 240 g/m², thickness 0.50 mm. Original membrane coefficients 110 and 75 N/m are effectively isotropic.<br>**Open**　Warp and weft stretch, bias shear locking, asymmetric bending, tow slip and humidity. |
| **Spherical cap and flat base**<br>Sphere radius 190 mm, center z=215 mm, base z=260 mm and exposed height 145 mm. | Rigid | **Model**　Analytical tool. Geometry and datum exist. Physical scan, roughness and flatness are missing.<br>**Physics**　Rigid tool with source friction 0.60.<br>**Open**　Coating, chamfers and spatial friction variation. |

## 3 Physics and response

**Action, loads and response**　Double curvature redistributes slack through in-plane shear, bending and slip. Jaw friction controls edge feed. Tool friction and bending energy govern bridging and wrinkles after release.

**Model**　Begin with VBD triangular membranes, dihedral bending and surface contact. Measure jaw reaction, material motion and tool gap by phase. For fabric prediction use warp and weft frames and fit stretch, shear and bending separately. Large folds require self-contact.

**Omitted effects**　Yarn slip, delamination, resin, vacuum, compaction and curing are excluded. Proximity within 2 mm measures geometry only. Pressure, wrinkles and part quality need other tests.

### Proposed solver work

| Layer | Target | Proposed change | Regression check |
| --- | --- | --- | --- |
| Configuration | VBD cloth, full contact and sliding jaws | Separate cloth–jaw and cloth–tool friction. Give fingers mass and motor targets. Allow preload commands while preventing physical overlap. | Compare weakest grip, edge slip, onset for both paths and free equilibrium. Avoid fitting area by increasing penalty stiffness alone. |
| Adapter | Material coordinates, mesh scale and metrology | Store yarn directions, rest area and edge dual height. Convert D to a mesh-dependent edge coefficient. Output shear, stretch, gap maps and wrinkle height. | Refine and flip mesh diagonals. Validate against the same bending and shear coupons. |
| Conditional kernel work | Membrane and bending energies or evaluation of SolverStyle3D | If warp, weft and bias tests show directionality, evaluate native material options and coupling first. Then consider orthotropic VBD membrane energy, nonlinear shear locking and directional bending with consistent derivatives. | Test exchanged axes, pure shear, isometric cylindrical bending, mesh rotation and double folding. Use fixed properties for both paths. |

## 4 Interaction stages and forces

| Stage and source clock | Command | Interaction force | Expected response and readout |
| --- | --- | --- | --- |
| **Pregrip and hold**<br>0–0.35 s | Hold both arms with jaws preclosed. | Four normal loads and in-plane friction support the sheet and prevent pull-through. | Grip and edge offset settle with all material points free.<br>Assign opposite Z signs to top and bottom reactions. Track the weakest face each instant and its minimum and median over 0.15–2.35 s. |
| **Begin lowering**<br>0.35–1.18 s | Direct feed holds spacing. Sequential feed moves each side inward 19 mm and down 76 mm. | Gravity sags the center until the cap supplies normal support. | Resolve center contact timing and bridging.<br>Define zones in material coordinates. Require ≥20% proximity for three consecutive 24 Hz samples and timestamp the first. |
| **Spread to both sides**<br>1.18–2.35 s | In sequential feed lower and extend the left first. Follow with the right after 1.76 s. Continue direct feed synchronously. | Redistribute edge tension, tangential friction, shear and tool support. | Compare first contact and slip on each side. Equal endpoints may leave different wrinkles.<br>Track center, left and right proximity fractions, shear angles and edge points. |
| **Release and withdraw**<br>2.4–3.28 s | Open at 2.40 s. Retreat and lift at 2.78 s. | Pinch decays to zero with possible transient rubbing. | Exclude adhesion, dragging or pickup by jaws.<br>Require both contact resultant and separation to pass on every face. |
| **Free drape**<br>3.28–4.25 s | Park both grippers away. | Gravity, support, bending recovery and friction shape the remaining sheet. | Compare global and regional area, mean positive gap and wrinkles.<br>Use three barycentric samples per triangle weighted by initial area. Subtract half thickness and count absolute gap ≤2 mm. |

## 5 Calibration and rejection

| Parameter and units | Prior and response | Video constraint | Additional excitation | Reject if |
| --- | --- | --- | --- | --- |
| **Areal density, thickness and reference frame**<br>kg/m², m, deg | Weigh the cut ply, measure thickness under low pressure and mark yarn axes.<br>Static sag, initial contact location and total support. | A scale constrains dimensions and directions. Texture may be rendered. | Image the empty tool, weigh the sheet and measure thickness at several points. Use stable fabric markers. | Inferring material law from texture or placing the midsurface directly on the tool with a half-thickness bias. |
| **Warp and weft membrane stiffness and shear curve**<br>N/m, N/m–rad | Strip tests and picture-frame shear or bias tension.<br>Material grid angles, principal stretch and wrinkle onset. | Stereo constrains material points. A single outline cannot separate shear and slip. | Test tension at 0° and 90° plus ±45° bias. Include unloading across locking. | Fitting every parameter to final area or failing after swapping yarn directions with an unchanged curve. |
| **Flexural rigidity D and edge coefficients**<br>N·m, N | Cantilever drape or pure bending. Use old α and β as order-of-magnitude references.<br>Bend radius, sag before contact and final positive gap. | Calibrated side views resolve long waves. Add a back view. | Test both directions, two free lengths and two meshes. Initialize edge stiffness from D divided by dual height, then fit coupons. | Copying a value in N·m directly into an N field or increasing penetration to boost proximity. |
| **Jaw and tool friction and drive gain**<br>1, N/m | Strip pull-out, incline sliding and jaw force versus opening.<br>Weakest jaw load, edge slip and regional feed order. | Pixel paths constrain slip and contact timing. Grip force remains unknown. | Vary clamp force and tool finish separately. Fit on direct feed, freeze and predict sequential feed and another grip level. | Area agrees while grip is wrong, jaws overlap, constraints persist after release or transfer requires refitting. |

### Proposed acquisition channels

Use the proposed minima for planning. Set the actual sample rate after bandwidth, anti-aliasing and synchronization checks.

| Signal | Unit | Min Hz | Instrument | Sign and definition |
| --- | --- | --- | --- | --- |
| Center proximity<br>`middle` | 1 | 60 | Stereo or structured light | Reconstruct rest area using calibrated material points in the region &#124;X&#124;&lt;45 mm and &#124;Y&#124;&lt;46 mm. |
| Left proximity<br>`left` | 1 | 60 | Stereo or structured light | Rest X from −140 to −76 mm and &#124;Y&#124;&lt;46 mm. |
| Right proximity<br>`right` | 1 | 60 | Stereo or structured light | Rest X from 76 to 140 mm and &#124;Y&#124;&lt;46 mm. |
| Whole-sheet proximity<br>`all` | 1 | 60 | Surveyed tool and fabric point cloud | Use the whole undeformed area as denominator. Include occluded zones and avoid stretched projected areas. |
| Mean positive gap<br>`gap_m` | m | 60 | Two-sided scan or stereo | Positive part of tool distance after subtracting half thickness, weighted by rest area. Record penetration separately. |
| Weakest jaw reaction<br>`opposing_min_N` | N | 1000 | Four thin load cells | Minimum of the four outward normals. The combined force can hide a weak face. |

## 6 Acceptance criteria

### 6.1 Task feasibility

Both paths start held and end released. Confirm contact timing in center, left and right with no face contact after withdrawal. The original compares paths without preferring the sequential endpoint. Probe thresholds for both are proximity ≥55%, release reaction &lt;0.01 N and jaw distance &gt;10 mm.

### 6.2 Physical VVUQ and dynamics

| Dimension | Check |
| --- | --- |
| Verification | Verify sheet area and weight, bending coupons, shear, edge slip, quadrature and signed tool distances. Vary step, iterations, mesh and diagonals separately. Negative projected XY area flags possible folding. Inspect normals, self-intersection and degeneracy in three dimensions. |
| Validation | Check measured grip load and timing first. Compare regional onset, gap maps, three-dimensional material errors and wrinkle spectra. Hold out orientation, curvature or inward feed. With renders compare region events and projected outlines only. |
| Uncertainty Quantification | Jointly sample lot-specific density, thickness, directional stiffness, locking angle and both friction pairs. Pair both paths within each lot. Vary the 2 mm threshold and scan bias. Withhold a ranking if minor changes reverse it. |
| Dynamics | Match pressure on each face to edge slip and require reactions to vanish after release. Balance terminal sheet momentum and support with gravity. Report maximum speed and residual vibration after withdrawal. |

### 6.3 Shortcut detection

| Potential shortcut | Independent check |
| --- | --- |
| Pin sheet edges or attract the fabric to the tool. | Require positive masses and audit loads. Remove jaws or zero jaw friction to detect forced edge motion. |
| Stretch the mesh, omit floating triangles or count visible points only. | Freeze rest areas and triangle inventory. Report positive gaps and penetration together. |
| Score only final area or apply two labels to one command. | Lock material and start state. Check command differences, regional onset and actual grip. |

### 6.4 Calibration basis and expert review

A composites forming specialist can review orientation, locking and wrinkle limits. Shear literature guides test design. Parameters for this roll still require coupons. Only same-source geometry can currently be compared.

### 6.5 Success and failure mechanisms

**Success**　Adequate grip and slack let the center bear weight before the sides release shear and bridging.

**Failure**　Weak grip drops the sheet early. High tension causes bridging. Shear locking or excessive tool friction causes local wrinkles.

**Counterfactual**　Without jaws, gravity can deposit the cloth but the hold and feed gates should fail. Raising bending stiffness should redistribute bridging and contact.

### 6.6 RL effectiveness

**Status**　No policy trained or evaluated.

**Observations**　Bilateral wrist forces, jaw gaps, visible edges and a sparse height map.

**Actions**　Command inward motion, left–right phase, feed rate, grip and release time.

**Reward and constraints**　Require valid holding and full release. Score gap, wrinkles, yarn angle and cycle time. Reject severe penetration, overstretch and drops.

**Evaluation**　Compare synchronized, sequential and equal-tension controls. Hold out curvature, orientation and friction. Compare proximity, wrinkles and grip loss using paired lots.

## Engine coverage and implemented changes

| Engine and components | Evidence and scope | Outcome | Local changes and limits | Sources |
| --- | --- | --- | --- | --- |
| **Newton Monolithic** d50ead9b<br>Monolithic | Source task<br>Published reference process and its original scoring conventions. | Area within 2 mm of the tool is 69.97% direct and 69.04% center first. Median weak grip is 1.048 and 1.057 N. | Dedicated Monolithic fork of Newton. | [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-cloth-drape) · [Source artifact manifest](../../evidence/monolithic/C06.json) · [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-cloth-drape/media/dual-franka-cloth-drape.mp4) |
| **Newton** 1.9.0<br>SolverVBD | Subtask trial<br>325 free nodes and 576 triangles. Compare prescribed jaw motion to four compliant sliders. | VBD shells with sliding jaws can compare two feed sequences. | Add four massive, target-driven sliders. Measure the weakest grip and release. Absolute proximity remains unconfirmed. | [Newton trial records](../../evidence/newton/C06.json) · [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) |
| **MuJoCo** 4.0.1<br>MuJoCo flex 2D | Task archive<br>Elastic shell with 325 vertices and 576 triangles across two paths. | Proximity 75.23% and 73.73%, then 79.92% and 77.60% at half step. Step sensitivity exceeds the path difference. | Frictional jaw hold with rest-area weighting. | [Independent MuJoCo runs and controls](../../evidence/mujoco/C06.json) |

Actuation, degrees of freedom, controls and gates differ across engines. Compare within a protocol.

## Newton comparisons

Of 40 records, 25 passed local gates and 15 failed. Selected comparisons follow. A dash means unavailable or no event. Counts include controls and repeats, so they do not estimate task success.

[All case trials and rules](../../evidence/newton/C06.json)

### From commanded gap to compliant finger motion

| Condition and ID | Hz / iter. | Local | Area within 2 mm / % | Weak-side median / N | Weak-side minimum / N | Center onset / s | Resultant error / weight / % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Prescribed gap, direct<br>`soft-refine/06-direct-hz2304-k0.0013` | 2304 / 32 | Pass | 68.92 | — | 3.665 | 1.375 | 0.015 |
| Prescribed gap, partitioned<br>`soft-refine/06-progressive-hz2304-k0.0013` | 2304 / 32 | Pass | 68.46 | — | 3.666 | 0.833 | 0.003 |
| Sliding fingers, direct<br>`cloth-drive/06j-nominal` | 1152 / 32 | Pass | 68.11 | 1.121 | 0.875 | 1.333 | 0.455 |
| Sliding fingers, partitioned<br>`cloth-drive/06j-progressive` | 1152 / 32 | Pass | 68.17 | 1.126 | 0.451 | 0.875 | 0.472 |
| Direct, half step<br>`cloth-drive/06j-half` | 2304 / 32 | Pass | 68.34 | 1.116 | 0.877 | 1.333 | 0.007 |
| Partitioned, half step<br>`cloth-drive/06j-prog-half` | 2304 / 32 | Pass | 68.52 | 1.121 | 0.357 | 0.833 | 0.017 |
| Frictionless pads<br>`cloth-drive/06j-mu0` | 1152 / 32 | Fail | 68.87 | 0.000 | −0.003 | 0.167 | 0.462 |
| Zero position gain<br>`cloth-drive/06j-zero-kp` | 1152 / 32 | Fail | 61.28 | 0.000 | −0.004 | 0.167 | 0.340 |
| Fine mesh, fixed edge parameter<br>`cloth-drive/06j-mesh-fixed` | 2304 / 32 | Pass | 74.13 | 1.138 | 0.247 | 1.333 | 0.809 |
| Fine mesh, doubled edge coefficient<br>`cloth-drive/06j-mesh-scaled` | 2304 / 32 | Pass | 67.58 | 1.138 | 0.369 | 1.333 | 0.614 |
| Fine mesh, doubled, partitioned<br>`cloth-drive/06j-mesh-scaled-prog` | 2304 / 32 | Pass | 67.94 | 1.153 | 0.159 | 0.875 | 0.576 |

Near-surface fraction uses reference area and three-point quadrature per triangle. Center onset is the first of three consecutive frames at 24 Hz above the 20% threshold. A dash marks an unrecorded median.

## Video and projection errors

Project all 325 points into the corresponding lower view for each path. Compare the friction-free control to direct feed.

Projection and spatial RMSE compare corresponding points in the two simulations. Both image columns use the default detector on the rendered video and compare the measured feature with each model. Frames count valid candidate samples. These errors have different targets.

**Image feature**　Top fabric edge at the center of the close-up · px

| Condition | Projection / px | Spatial / mm | Reference feature / px | Trial feature / px | Frames | CSV |
| --- | --- | --- | --- | --- | --- | --- |
| Direct<br>`cloth-drive/06j-nominal` | 2.933 | 3.144 | 1.841 | 6.442 | 103 | [Projection](../../evidence/projection/06-06j-nominal-cloth-drive.csv) · [Pixels](../../evidence/pixels/06-06j-nominal-cloth-drive.csv) |
| Center first<br>`cloth-drive/06j-progressive` | 2.405 | 2.558 | 1.806 | 6.090 | 103 | [Projection](../../evidence/projection/06-06j-progressive-cloth-drive.csv) · [Pixels](../../evidence/pixels/06-06j-progressive-cloth-drive.csv) |
| No friction<br>`cloth-drive/06j-mu0` | 58.088 | 61.797 | 1.841 | 40.195 | 103 | [Projection](../../evidence/projection/06-06j-mu0-cloth-drive.csv) · [Pixels](../../evidence/pixels/06-06j-mu0-cloth-drive.csv) |

Use the first dark transition in a narrow center strip. Folds, specular highlights and the tool surface make the boundary ambiguous.

## Rerun and independent rescoring

Run from the repository root in the Newton runner environment. Use a fresh directory each time. Check both output and exit status if a local gate fails.

```shell
python runners/newton/cases/C06/run_newton.py --protocol 06-refine --variant nominal --out work/C06
python runners/newton/cases/C06/score.py work/C06 --out work/C06/rescore.json
```

`soft-refine/06-nominal` · Fail → Fail · Rules with a changed verdict　`min_signed_area_ratio`

| Metric | Archive | Rerun |
| --- | --- | --- |
| `near_end` | 0.8142361 | 0.8217593 |
| `hold_force_error_over_weight` | 0.1051152 | 0.1140798 |
| `min_signed_area_ratio` | -0.05182226 | 0.1416403 |

[Rerun metrics and hashes](../../evidence/newton/reproduction.json) · Reruns are counted separately. Identical verdicts can hide metric differences.

## Protocols and evidence

[06](../../evidence/protocols/06.json) · [06j](../../evidence/protocols/06j.json) · [06-refine](../../evidence/protocols/06-refine.json)

| Evidence | Scope |
| --- | --- |
| [Source artifact manifest](../../evidence/monolithic/C06.json) | Original simulation file names and SHA-256 hashes. |
| [Source task and trajectories](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-cloth-drape) | Access to the source repository is required. |
| [Newton trial records](../../evidence/newton/C06.json) | Includes controls and repeats scored under local rules. |
| [Newton release source](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea) | Pinned upstream baseline. |
| [Frame-by-frame projection](../../evidence/projection/C06.json) | Project all 325 points into the corresponding lower view for each path. Compare the friction-free control to direct feed. |
| [Sharma, Sutcliffe and Chang on dry fabric characterization](https://doi.org/10.1016/j.compositesa.2003.09.001) | Guidance for test design. The actual part awaits physical review. |
| [Franka Research 3 operating manual](https://franka.de/hubfs/Operating%20Manual%20Franka%20Research%203_5.9.0_5.9.1_R02216_1.2.1_EN.pdf?hsLang=en#page=115) | Guidance for test design. The actual part awaits physical review. |
| [Independent MuJoCo runs and controls](../../evidence/mujoco/C06.json) | Archived 4.0.1 results based on 9589fcc. Recorded separately from Newton. |
| [Original video location](https://github.com/SamdianJ/monolithic-solver-demos/blob/09c621d9a5ac47813a9ad2ca3f83d899c3292358/tasks/dual-franka-cloth-drape/media/dual-franka-cloth-drape.mp4) | Source access is restricted. A byte-identical video is included here. |

Physical measurements and expert approval require separate records. Method references inform test design.
