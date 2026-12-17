# Stone 六盒装盘训练包 · MuJoCo 4.1

本包从同一份归一化腕动作重新积分 4.1 的五条示范。含 23 个可校验的课程起点、原开盘策略和 4.1 留出复测。成功示范由可见真值的控制器生成。开盘策略只学习入指与撑开两个决策。

## 安装与核验

解压后进入含 `stone/` 的目录。参考平台为 Linux x86-64 和 CPython 3.12.3。以下命令使用新建的虚拟环境。只跑 CPU 时安装 `stone/requirements.txt` 即可。GPU 路径要求可用的 NVIDIA CUDA 驱动，首次编译需要额外时间。

```bash
sha256sum -c SHA256SUMS --quiet
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r stone/requirements-gpu.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
python -m stone.paper_quickstart
python -c "from stone.v41 import check_records; print(check_records())"
python -m stone.gpu.evidence check
MUJOCO_GL=egl python -m stone.paper_quickstart --vision
```

`paper_quickstart` 从 23 个阶段起点积分，验证 54 维本体观测、奖励和可继续的恢复步。视觉检查需要 OpenGL。完整 CPU 回放可运行 `python -m stone.paper_gym success paced tip bridge drop --workers 4`。如需从头重建传感器、课程起点和独立 XML 核力结果，使用 `python -m stone.v41 --verify --out ./new-41`。所有输出请用新目录。

## 训练接口

```python
import gymnasium as gym
import numpy as np
import stone
from stone.paper_gym import episode

with gym.make("StonePackingGusset-v0") as env:
    x, _ = env.reset(seed=0)
    _, _, u, _ = episode("paced")
    x, r, terminated, truncated, info = env.step(u[0])

vec = gym.make_vec("StonePackingGussetGPU-v0", num_envs=4, stage="insert",
                   settings="sat_bidir", evaluator="window")
try:
    x, _ = vec.reset(seed=0)
    action = np.zeros((4, 14), dtype=np.float32)
    x, r, terminated, truncated, info = vec.step(action)
    done = terminated | truncated
    if done.any():
        x, _ = vec.reset(options={"reset_mask": done})
finally:
    vec.close()
```

单环境用 `gym.make("StonePackingGussetGPU-v0")`。默认配置为 `sat_bidir`，省略 `stage` 从完整折叠托堆开始。固定初态下各世界独立接收动作。每腕七维依次为 x、y、z、偏航、俯仰、开口、横滚增量，左腕在前，取值 [−1,1]。零增量保持伺服目标。每 40 毫秒执行 80 个 0.5 毫秒子步。训练只用 `x["proprio"]`，`info` 中的真值留作诊断。需要头部及双腕三路图像作为观测时，使用 CPU 的 `images=True`。GPU Gym 可选 `render_mode="rgb_array"`，重置后调用 `env.render()` 得到 RGB 图像。显示时读回位置，用单独的 CPU 运动学和 OpenGL 绘制，不回写物理状态。

CUDA 上由 Newton 组织并行世界和状态。原始 MJCF 经 MJWarp 执行机械积分。Gym 接口在主机上用每个物理子步的接触证据计算奖励、完整性和终止。可用 `evaluator="verify"` 对同一份记录运行两套计分程序。

### 直接在 GPU 上训练

用 `TensorEnv` 让策略和环境直接交换 Warp 数组。可为每个世界指定不同的课程起点。下面跑一个控制周期，末行把错误位读回主机。

```python
import warp as wp
from stone.gpu.tensor import TensorEnv

with TensorEnv(4, stage=[None, "unfold", "insert", "before_drop"]) as env:
    obs = env.reset()
    u = wp.zeros((4, 14), dtype=wp.float32, device=env.device)
    prior = wp.clone(obs)
    obs, reward, terminated, truncated, info = env.step(u)
    final = wp.clone(info["final_observation"])
    assert not info["errors"].numpy().any()
```

批量较大时，可用 `TensorEnv(64, settings="sat_bidir_grouped")` 对比并行吞吐。窄相线程块含 64 个线程，粗筛按最多 32 个世界分组。实际世界数由调用者指定。各阶段的收益和交接复测见 `stone/GPU.zh.md`。

策略输入为 `obs`，形状为 [B,54]。每步返回同一设备上的奖励、终止与超时标记。只有结束的世界在该步自动重置，其 `obs` 为新回合初始观测。超时自举使用 `final`。缓冲区会复用，存入经验回放前复制。错误位非零时剔除相应转移。策略与环境应在同一 CUDA 流上运行，跨流时要显式同步。

### 跑一次策略更新

```bash
python -m stone.gpu.learn --preset sat_bidir_grouped --worlds 32 --updates 25 --seed 205 --out ./learn205
```

在 32 个世界上从折平、撑开、首盒抓取和滑落前四种初态采样，共 12,800 个转移。`trace.npz` 保存观测、动作、噪声、终止前观测、奖励、优势和权重。程序用 NumPy 复算训练更新，设备异常会中止当前轮次。这项检查只验证训练流程。

旧配置 `grouped`、`sat_grouped` 和 `sat_axis_grouped` 曾在更新前拒绝整个批次。第三种配置在种子 206 上低估了两次网格穿透，新增双向检查处理深度高估和低估。前两种配置分别涉及纸盒间的穿透深度误报与反向接触法线。诊断时打开 `--capture-faults`。这会逐步同步，在自动重置前保存 `fault-*.npz` 和 `rejected.json`。发生设备错误时示例会中止更新并以非零状态退出。保留失败记录，避免把求解器异常计入策略失败。

```bash
python -m stone.gpu.learn --preset sat_bidir_grouped --worlds 32 --updates 25 --seed 204 --capture-faults --out ./trace204
python -m stone.gpu.verify_faults --group learn7 --preset sat_bidir_grouped --out ./depth-replay.json
python -m stone.gpu.verify_faults --group learn10 --preset sat_bidir_grouped --out ./normal-replay.json
python -m stone.gpu.verify_sweep --device cuda:0 --full-sat --compare-screen --out ./sweep
```

两组故障重放从已保存的原始姿态开始。并行规约可以让同一个种子走出不同轨迹，故障重放只检验原始姿态和局部响应。几何扰动单独比较旧的两轴初筛和完整分离轴。

### 独立复核

解压包内的 `stone/GPU.zh.md` 详述基线、优化和接触修正。`stone/reports/gusset41/gpu/inspection.html` 可以离线浏览。下列命令分别检查接口、五条轨迹的物理过程和设备计分。最后一行需先完成上文的 CPU 重建。

```bash
STONE_TEST_CUDA=1 python -m unittest stone.tests.test_gpu stone.tests.test_tensor
python -m stone.gpu.bench run --preset sat_bidir --evaluator verify --balance --modes paced success tip bridge drop --out ./gpu-check
python -m stone.gpu.verify_tensor --preset sat_bidir --out ./gpu-score
python -m stone.gpu.verify_kernels --preset sat_bidir_grouped --replay-check --out ./gpu-kernels.json
python -m stone.gpu.replay_grips --groups batch2 --controls --out ./gpu-grip.json
python -m stone.gpu.verify_exploration --out ./gpu-explore.json
python -m stone.gpu.compare --cpu ./new-41/_traces --out ./compare.json ./gpu-check/paced
```

## 参考与边界

五条轨迹合计 15,302 步。优先用与视频时序对齐的 `paced`。它和 `success` 都长 3,977 步，前段动作共享，不能互作独立验证。倾覆 `tip` 与搭桥 `bridge` 在 1,311 和 2,532 步截断演示，保留后继观测，可恢复。跌落 `drop` 在第 3,505 步越桌终止，较 3.17 多一帧零增量。动作由 `stone.paper_gym.episode` 按引擎读取，旧目录的原始 `transitions.npz` 只描述旧引擎。

CPU 4.1 上，冻结开盘策略在相同 64 个留出起点成功 59 次，固定动作 40 次，随机动作 6 次。模型和动作覆盖双腕及简化夹爪。真实纸张刚度、摩擦和盒子质量仍待实物测量。GPU 单精度与并行规约会改变接触顺序和少数交接结果。请检查每次运行的 `passed`、`info.integrity`、`overflow` 和事件，不把失败或无效轨迹当作成功示范。
