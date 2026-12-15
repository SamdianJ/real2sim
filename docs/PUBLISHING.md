# GitHub Pages · 发布与复核

[English standard](../CONTRIBUTING.md) · [中文规范](../CONTRIBUTING.zh.md) · [中文站](https://samdianj.github.io/real2sim/) · [English site](https://samdianj.github.io/real2sim/en.html)

## Source / 发布源

GitHub Pages serves the root of `main`. Commit `.nojekyll` and all generated files. The host only serves static files. The Python build runs locally. All site links use relative paths so the same files work under `/real2sim/` and in a local clone. Never commit credentials, private inputs, local environments or run output directories.

GitHub Pages 从 `main` 的根目录发布。保留 `.nojekyll`，提交构建生成的文件。Python 生成步骤在本地完成，托管端只提供静态文件。站内相对路径同时适用于 `/real2sim/` 和本地副本。不要提交凭据、私有输入、本地环境或临时运行目录。

## Build and inspect / 构建与检查

Start in the repository root with Python 3.11 or later. Use the [case scaffold](../tools/new_case.py) and edit both localized records. Add release-safe evidence. Keep the case ID stable. Changes to the template belong in [page.jinja](../web/page.jinja). Generated HTML, reports, catalogs, captions and schemas will be replaced on the next build.

在仓库根目录使用 Python 3.11 或更高版本。用脚手架新增案例，编辑中英文记录并补齐获准发布的证据。保持编号稳定，页面模板改动写入 `web/page.jinja`。下次构建会重新生成网页、报告、目录、字幕和 Schema。

```sh
python -m pip install -r requirements.txt
python tools/build.py
python tools/check.py
python -m unittest discover -s tests
git diff --check
python -m http.server 8000 --bind 127.0.0.1
```

Check `http://127.0.0.1:8000/` and `/en.html`. Verify case search, language switching with a fragment such as `#C03-5`, mobile layout, trial details and media. Links to external sources may need separate access. Test the hosted project URL in a signed-out session after deployment and compare the deployed commit to `main`.

检查本地两个入口、案例搜索、带 `#C03-5` 等片段的语言切换、手机视图、试验详情及媒体。外部来源可能需要单独权限。部署后从未登录环境复核项目网址，并核对部署的提交号与 `main` 一致。

For optional browser checks, use a separate environment with Python Playwright and Google Chrome installed. The first run tests local files. The second exercises HTTP subtitles and verifies the bytes of downloaded reports and records. Use the project URL after release.

可在装有 Google Chrome 的独立环境运行浏览器测试。先测本地文件，再测 HTTP 字幕轨并逐字节检查下载的案例文件。发布后将地址替换为正式项目地址。

```sh
python -m pip install playwright
python tests/browser_smoke.py
python tests/browser_smoke.py --url http://127.0.0.1:8000/
```

## Media / 媒体

Each published MP4 is a simulation reference. Verify the source SHA-256, frame count and FPS before release. Chapter jumps use the archived mapping from frame index to simulation time. Edited playback may slow down, pause or end before a stage boundary. Preserve overlapping and uncovered ranges. [The caption builder](../tools/film.py) uses the same mapping as the viewer. Open [an example](https://samdianj.github.io/real2sim/en.html#C07-video) to inspect concurrent stages.

每段 MP4 都是仿真参考。发布前核对源文件 SHA-256、帧数和帧率。章节按帧号与仿真时间的归档映射跳转。成片可能含慢放、停帧或在阶段结束前截断。保留重叠和空档。字幕与播放页共用同一映射，见 [C07](https://samdianj.github.io/real2sim/#C07-video)。本地文件模式下使用视频下方的阶段提示，HTTP 环境还可启用字幕轨。
