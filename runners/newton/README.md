# Newton 1.9.0 · Local experiments / 局部试验

[English reports](../../README.md) · [中文报告](../../README.zh.md) · [Runtime / 运行环境](evidence/audit/runtime.json) · [Reproduction / 复跑](../../evidence/newton/reproduction.json)

This directory preserves the original Chinese experiment package. It contains nine case launchers, 49 protocols, the model inputs needed for the local experiments, and trace-based scoring. The bilingual reports and case schemas live in the top-level `cases/`. The Monolithic films, external PBF and standalone MuJoCo 4.0.1 archives have different scopes. Running these probes does not reproduce those entire demos.

此目录保存首批中文研究附件，包含九个案例入口、49 份协议、局部试验所需的模型输入和原始轨迹评分工具。仓库顶层 `cases/` 提供双语报告及案例 Schema。这里的每次判定仅针对指定的局部协议。原 Monolithic 成片、外置 PBF 和独立 MuJoCo 4.0.1 归档有各自的实验范围。

## Setup / 环境

Run from `runners/newton/` in a dedicated Python 3.12 environment. The reference machine ran Windows 11, Python 3.12.14, Newton 1.9.0 and Warp 1.20.1. The `02s` cap thread protocols require CPU and the Newton SolverMuJoCo backend with `mujoco-core` 4.1.0. The other launchers default to `cuda:0`. Driver, device and solver differences can affect results. See [the recorded versions](requirements-lock.txt).

在独立的 Python 3.12 环境中进入 `runners/newton/`。参考环境为 Windows 11、Python 3.12.14、Newton 1.9.0 和 Warp 1.20.1。`02s` 螺纹试验使用 CPU 和 Newton 的 SolverMuJoCo 后端，依赖 `mujoco-core` 4.1.0。其余默认使用 `cuda:0`。驱动、设备及求解器差异都可能影响数值。

```sh
python -m pip install -r requirements-lock.txt
python -m pytest -q tests cases --tb=short
python cases/C02/run_newton.py --list
```

## CPU example / CPU 复现

Use an unused output path each time. Keep the generated input binding, run record, score and binary traces together. The second command recomputes the decision from the saved run. It refuses changed inputs and existing output files.

每次使用新的输出目录。同一轮的输入绑定、运行记录、原评分和二进制轨迹须一起保存。第二条命令从轨迹重算判定，拒绝被修改的输入或已存在的输出文件。

```sh
python cases/C02/run_newton.py --protocol 02s-stop --variant nominal --out work/C02
python cases/C02/score.py work/C02 --out work/C02/rescore.json
```

| Exit / 返回码 | Scope / 含义 |
| --- | --- |
| 0 | Local pass / 局部通过 |
| 1 | Local fail / 局部未过 |
| 2 | Inconclusive or crashed / 证据不足或崩溃 |
| 3 | Unsupported / 不支持 |

Inspect the `rules`, `verified_origin` and `full_scenario` fields. A local pass leaves whole-task feasibility open. The [historical ledger](../../evidence/newton/trials.csv) and [readings](../../evidence/newton/metrics.csv) retain 597 runs. The complete historical trajectories are omitted. A new run generates its own traces and hashes.

检查 `rules`、`verified_origin` 和 `full_scenario` 字段。局部通过仍不能确认整项任务可行。保留了 597 次历史试验的索引及读数，未打包全部历史原始轨迹。复跑会生成新的轨迹和哈希。

## Calibration / 标定

```sh
python -m calibration.compare evaluate --plan evidence/calibration/02s-synthetic/plan.json --data evidence/calibration/02s-synthetic/holdout.csv --lock evidence/calibration/02s-synthetic/fit-lock.json --out work/holdout.json
```

The C02 synthetic holdout should produce `within_limits`. The C06 servo mesh example uses historical simulation and demonstrates a rejection. Neither is physical validation. Record the actual hardware and excitation before fitting any new measurements.

C02 合成留出集预期为 `within_limits`。C06 伺服网格示例使用历史仿真，展示拒绝判据。两者都没有实物确认。采集新实测数据时，先记录硬件及激励条件，再拟合参数。

## Local changes / 本地改动

- [C01 VBD contact adapter / 拉链接触适配器](bench/area_contact.py) and [seam fitting / 初始齿列重排](scripts/fit_seam.py). See [C01 English](../../cases/C01/REPORT.en.md) or [C01 中文](../../cases/C01/REPORT.zh.md) for residual overlap and contact changes.
- [Protocol binding and offline verdict / 协议绑定及离线判定](bench/case_io.py). Preserve the original bytes of frozen inputs. Register a new protocol for any changed condition.
- [Original Chinese lab notebook / 中文试验附件](lab.html). Use the [English release viewer](../../en.html#lab) or [中文发布页](../../index.html#lab) for the bilingual experiment summary.
