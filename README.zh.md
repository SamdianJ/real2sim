# real2sim

机器人操作任务的双语仿真与标定参考案例库。

[English](README.md) · **[中文案例展示](https://samdianj.github.io/real2sim/)** · **[English viewer](https://samdianj.github.io/real2sim/en.html)** · [案例提交规范](CONTRIBUTING.zh.md)

首批九案来自 Monolithic 任务集，同时记录冻结版本的 Newton 与独立 MuJoCo 证据。逐案报告说明已测范围、求解器改造建议、可标定的响应及失败机理。

## 十个参考案例

每行均链接完整技术报告。[目录与 SHA-256](schema/catalog.json) · [中文实例合集](schema/records.zh.json) · [英文实例合集](schema/records.en.json)。

| ID | 案例 | 引擎与组件 |
| --- | --- | --- |
| C01 | [旅行包拉链与放瓶](cases/C01/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 与实验性面积适配、MuJoCo 4.0.1 |
| C02 | [双手开盖倒半瓶与复盖](cases/C02/REPORT.zh.md) | Newton Monolithic + 外部 Warp PBF、Newton 1.9.0 VBD、MuJoCo CPU 后端、MPM 与实验性耦合、独立 MuJoCo 4.0.1 + Warp PBF |
| C03 | [滑台随行电缆](cases/C03/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 杆、MuJoCo 4.0.1 |
| C04 | [双臂绕三柱布线](cases/C04/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 杆、MuJoCo 4.0.1 |
| C05 | [长线缆压入双瓣卡扣](cases/C05/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 杆与刚体铰链、MuJoCo 4.0.1 |
| C06 | [碳纤维布曲面铺放](cases/C06/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 壳、MuJoCo 4.0.1 |
| C07 | [O 形圈装入外槽](cases/C07/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 四面体 |
| C08 | [冷却软管套双倒刺](cases/C08/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 四面体 |
| C09 | [柔性排线插装与合盖](cases/C09/REPORT.zh.md) | Newton Monolithic、Newton 1.9.0 VBD 壳与刚体铰链 |
| C10 | [Stone 双腕撑开折叠纸托并装入六盒](cases/C10/REPORT.zh.md) | MuJoCo 4.1.0 · Newton / MJWarp、Gymnasium 1.4.0、折角与长边柔顺模型、开盘策略 |

正式 Newton 1.9.0 验证的是**局部台架和阶段**。Monolithic 原任务与六项独立 MuJoCo 归档的约束及判据有区别。C02 的 Newton MuJoCo CPU 后端使用 `mujoco-core 4.1.0`，只测啮合期。PBF 是外部组件。详见各案的引擎范围、本地改动和限制。

## C10 · Stone 训练环境

[运行与训练](runners/stone/README.zh.md) · [中文报告](cases/C10/REPORT.zh.md) · [专属 Schema](cases/C10/case.zh.schema.json) · [六盒主片](evidence/video/C10.mp4) · [新旧折角对照](evidence/stone/corner.mp4) · [GPU 性能与物理复核](runners/stone/GPU.zh.md)

Stone 提供 CPU、CUDA 和批量训练入口，含 23 个阶段起点、两条同源成功参考和三种失败。冻结开盘策略在 64 个配对留出起点上成功 59 次，固定动作 40 次，随机动作 6 次。完整六盒任务由参考控制器完成。原始实拍未公开，实物测力仍待补充。[4.1 复核协议](evidence/stone/protocol-4.1.json)和[3.17 原始协议](evidence/stone/protocol.json)保留各自的动作时钟，与首批 Newton 试验分别计数。

## 首批九案的证据与限制

- 来源快照为 [`09c621d9`](https://github.com/SamdianJ/monolithic-solver-demos/tree/09c621d9a5ac47813a9ad2ca3f83d899c3292358)，对应[十项发布页](https://github.com/SamdianJ/monolithic-solver-demos/tree/3662c4b0a13ce13a2f8a90a555c8a4aa67d036ac)中的九项。**排除第 3 项“透明滑扣袋装六角螺母”。**
- C01–C02 使用 `026f3881`，C03–C09 使用 `d50ead9b` 的 Monolithic 分支。正式版基线为 [Newton 1.9.0 / 56dd2bfd](https://github.com/newton-physics/newton/tree/56dd2bfd51de05685693de631222687bfb5676ea)。独立 MuJoCo 4.0.1 仅 C01–C06 有归档。
- [597 条 Newton 历史运行](evidence/newton/trials.csv)含 18,941 项读数与 49 份协议。局部通过 264 次、未过 333 次，含重复试验及预期未过的控制组，不能解释为硬件成功率。[21 张对照表](evidence/newton/comparisons.json)共 230 行。
- [从仓库新跑九次](evidence/newton/reproduction.json)，总判定均一致。C01 与 C06 的个别失败指标发生变化。结论只覆盖所抽查的工况，保留数值差异。
- [61 条早期运行头哈希与推定加载版本不同，135 条 VBD 记录缺少逐体溢出日志](evidence/newton/batch.json)。未打包所有历史逐步轨迹。[运行包](runners/newton/README.md)可生成带绑定信息的新轨迹并独立重判。
- **实物样本为零，尚无专家签核，也未评估 RL 策略。** 九段成片均为历史仿真，按原始字节发布并附帧时钟表。视频接近度、合成标定和局部判据各自支持不同结论。
- 上游任务仓库可能需要单独权限。本站报告、完整视频、关键帧、29 组投影对照和 Newton 运行包可独立使用。方法参考用于设计实测，不能替代实际零件认证。

研究于 2026-12-15 冻结。[开发快照对照](evidence/newton/recent.json)只抽查了部分配置。新引擎版本需要另行审计。

## 浏览与校验

克隆后可直接打开 `index.html` 或 `en.html`。搜索、引擎筛选、试验详情和逐帧投影可离线工作。HTTP(S) 下可使用原生视频字幕。离线播放仍有播放器下方的阶段显示。也可启动本地服务器。

```sh
git clone https://github.com/SamdianJ/real2sim.git
cd real2sim
python -m http.server 8000
```

打开 `http://localhost:8000/`。只浏览不需要安装 Python 依赖。使用 Python 3.11 或更高版本可检查数据与生成物。

```sh
python -m pip install -r requirements.txt
python tools/check.py
python -m unittest discover -s tests
python tools/build.py
```

校验器重算全部 9,017 项局部规则，核对双语实例、专属 Schema、哈希、本地链接与生成物同步。[166 项运行包测试](runners/newton/tests/test_case_schemas.py)单独运行，需要相应环境。

## 新增案例

**每案必须具备中英文技术报告、中英文 JSON Schema 和双语结构化实例。** 详见[案例规范](CONTRIBUTING.zh.md)。[C03](cases/C03/REPORT.zh.md)可作完整模板。新目录自动纳入展示。每条已测引擎适配记录都需要版本和证据。

```sh
python tools/new_case.py C11 --scenario example-process --source-id EX-11
```

补齐双语记录和证据后再生成。空白采集表与计划不能充当实测结果。

## 仓库结构

| 目录 | 内容 |
| --- | --- |
| `cases/` | 十案的双语报告、Schema、实例与采集表 |
| `schema/` | 共用格式、实例合集与目录 |
| `evidence/` | 读数、原始清单、对照、成片、关键帧与时钟 |
| `runners/newton/` | 冻结台架、评分器、标定工具与校验夹具 |
| [`runners/stone/`](runners/stone/README.zh.md) | C10 环境、场景与网格、策略、训练数据和复现工具 |
| `tools/` 和 `tests/` | 离线生成、语义检查与回归测试 |
| `web/`、`index.html` 与 `en.html` | 以原 Newton 九案页为主体的双语静态站点 |

[部署和复核说明](docs/PUBLISHING.md)单列发布方式。项目尚未指定统一许可证。上游引擎、机器人素材及引用标准各自保留适用条款。
