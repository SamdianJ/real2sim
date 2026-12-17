# real2sim

A bilingual reference library for robotic manipulation simulation and calibration.

[中文](README.zh.md) · **[English case viewer](https://samdianj.github.io/real2sim/en.html)** · **[中文案例展示](https://samdianj.github.io/real2sim/)** · [Case standard](CONTRIBUTING.md)

The first batch contains nine Monolithic reference cases, evaluated using pinned Newton and standalone MuJoCo versions. Reports describe what was exercised, how the solver could be improved, which responses are identifiable and how to test failure mechanisms.

## Ten reference cases

Each row links a full technical report. [Catalog and SHA-256 hashes](schema/catalog.json) · [All English records](schema/records.en.json) · [All Chinese records](schema/records.zh.json).

| ID | Task | Engine evidence |
| --- | --- | --- |
| C01 | [Travel bag zipper and bottle placement](cases/C01/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD and experimental area adapter, MuJoCo 4.0.1 |
| C02 | [Bimanual opening, half pour and recapping](cases/C02/REPORT.en.md) | Newton Monolithic + external Warp PBF, Newton 1.9.0 VBD, MuJoCo CPU backend, MPM and experimental coupling, standalone MuJoCo 4.0.1 + Warp PBF |
| C03 | [Gantry service loop](cases/C03/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD rods, MuJoCo 4.0.1 |
| C04 | [Three-post cable routing](cases/C04/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD rods, MuJoCo 4.0.1 |
| C05 | [Cable insertion into a two-leaf clip](cases/C05/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD rods and articulated clip, MuJoCo 4.0.1 |
| C06 | [Carbon fabric draping](cases/C06/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD shell, MuJoCo 4.0.1 |
| C07 | [O-ring installation in an external groove](cases/C07/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD tets |
| C08 | [Hose installation over two barbs](cases/C08/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD tets |
| C09 | [Flat cable insertion and latch closure](cases/C09/REPORT.en.md) | Newton Monolithic, Newton 1.9.0 VBD shell and articulated latch |
| C10 | [Stone · Opening a folded tray and packing six cartons](cases/C10/REPORT.en.md) | MuJoCo 4.1.0 · Newton / MJWarp, Gymnasium 1.4.0, passive gussets, compliant walls and an opening policy |

Newton 1.9.0 tests are **local rigs and phases**. The source Monolithic tasks and six standalone MuJoCo archives have different constraints and scoring. The C02 Newton MuJoCo CPU backend uses `mujoco-core 4.1.0` and covers the engaged cap only. C02's PBF is external. See each engine entry for scope, local changes and limitations.

## C10 · Stone training environment

[Run and train](runners/stone/README.md) · [Technical report](cases/C10/REPORT.en.md) · [Case schema](cases/C10/case.en.schema.json) · [Full rollout](evidence/video/C10.mp4) · [Corner comparison](evidence/stone/corner.mp4) · [GPU performance and physics checks](runners/stone/GPU.md)

Stone includes CPU and batched CUDA environments, 23 stage starts, two related positive references and three failures. The frozen opening policy succeeds on 59 of 64 paired held-out starts, fixed actions on 40 and random actions on 6. A reference controller completes the six-carton task. Real footage is private and measured forces remain unavailable. The [4.1 checks](evidence/stone/protocol-4.1.json) and [3.17 archive](evidence/stone/protocol.json) retain separate clocks and are counted outside the original Newton ledger.

## Evidence and limitations of the first nine cases

- The source batch is [`09c621d9`](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358). It corresponds to nine of the [ten release items](https://github.com/SamdianJ/monolithic-solver-demos/tree/3662c4b0a13ce13a2f8a90a555c8a4aa67d036ac). **Excluded item 3 is the transparent slider bag with hex nuts.**
- The Monolithic fork is `026f3881` for C01–C02 and `d50ead9b` for C03–C09. Newton release is [`1.9.0 / 56dd2bfd`](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea). Standalone MuJoCo evidence is version 4.0.1 for C01–C06, from a separate archive.
- [597 historical Newton runs](evidence/newton/trials.csv) contain 18,941 readings and 49 protocols. Local verdicts are 264 pass and 333 fail. Controls and repeats are included, so these counts cannot estimate hardware success. [All comparisons](evidence/newton/comparisons.json) contain 21 tables and 230 rows.
- [Nine fresh reruns](evidence/newton/reproduction.json) have matching overall verdicts. C01 and C06 changed individual failing gates. Reproduction checks cover the stated configurations and preserve numerical differences.
- [61 early run headers differ from the presumed loaded hash, and 135 VBD records lack per-body overflow logs](evidence/newton/batch.json). Full raw trajectories for all historical runs are omitted. The [runner](runners/newton/README.md) generates new bound traces for independent scoring.
- There are **zero real-world samples, no expert sign-off and no evaluated RL policy**. All nine videos are archived simulation, reproduced byte for byte with frame clock tables. Visual matching, synthetic calibration and task gates support different claims.
- Upstream source repositories can require separate access. Bundled reports, full videos, keyframes, 29 projection comparisons and Newton runner are usable without those private repositories. Method references guide experiments. They do not certify actual parts.

The study was frozen on 15 December 2026. [Development comparisons](evidence/newton/recent.json) cover only sampled configurations. New engine releases require a new audit.

## Browse and verify

Open `index.html` or `en.html` directly after cloning. Search, engine filtering, trial dialogs and lazy-loaded projections work offline. Native video subtitles work on HTTP(S). Offline playback uses the same bilingual stage display below the video. A local server also works.

```sh
git clone https://github.com/SamdianJ/real2sim.git
cd real2sim
python -m http.server 8000
```

Open `http://localhost:8000/en.html`. Browsing needs no Python packages. To check the data and rebuild the site, use Python 3.11 or later.

```sh
python -m pip install -r requirements.txt
python tools/check.py
python -m unittest discover -s tests
python tools/build.py
```

The check recomputes all 9,017 individual gates, validates both editions and case-specific schemas, checks hashes and local links, and rejects stale generated files. [166 runner tests](runners/newton/tests/test_case_schemas.py) are separate and require the runner environment.

## Contribute

**Every case must include English and Chinese technical reports, JSON Schemas and structured records.** Follow [the case standard](CONTRIBUTING.md). [C03](cases/C03/REPORT.en.md) is a complete example. The site discovers case directories automatically. Engines are explicitly versioned and need evidence for every tested claim.

```sh
python tools/new_case.py C11 --scenario example-process --source-id EX-11
```

Fill both records and add evidence before building. Blank planning forms are never physical data.

## Repository structure

| Directory | Content |
| --- | --- |
| `cases/` | Ten bilingual case packages, reports, schemas and acquisition sheets |
| `schema/` | Shared schemas, full records and catalog |
| `evidence/` | Trial readings, source manifests, comparisons, full videos, keyframes and clocks |
| `runners/newton/` | Pinned executable rigs, scorers, calibration tools and test fixtures |
| [`runners/stone/`](runners/stone/README.md) | C10 Gym environments, scenes, meshes, policy, training data and replay tools |
| `tools/` and `tests/` | Offline build, semantic checks and regression tests |
| `web/`, `index.html` and `en.html` | Static bilingual viewer, derived from the original Newton nine-case page |

See [publishing and verification](docs/PUBLISHING.md). No project-wide license has been chosen. Upstream engines, robot assets and referenced standards retain their own terms.
