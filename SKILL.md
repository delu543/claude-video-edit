---
name: talking-head-autoedit
description: 把创作者自己的口播或多段 Vlog 剪成竖屏 MP4。适用于按原版精剪、延续已有频道风格，或根据参考片建立自己的剪辑方案。包含本地转录、字幕、真实素材、配乐、排版检查和渲染。
---

# 口播与 Vlog 剪辑

`$SKILL` 是本文件所在目录，`$P` 是本片的工程目录。使用本机 zsh 和仓库脚本。Codex 可用 `$talking-head-autoedit` 调用；其他能读取文件、执行命令的 AI 也可以从这里开始。

## 选择方案

- **按原版剪，或新片未指定风格**。按[作者原版完整流程](references/ORIGINAL_WORKFLOW.md)执行。先读[当前剪辑要求](references/requirements.md)，按素材选口播或 Vlog 打法。原版的结构、镜头、声音和验收条件都在这两份文档里。
- **继续已有工程**。先读工程里的 `PROFILE.md`（如有）、`spec.py`、`styles/` 和 `scenes.py`。沿用已有选择。要比较另一种方案，给它新建一个工程。
- **按其他创作者的风格剪**。读[创作者风格指南](references/creator-profiles.md)和所选方案的 `PROFILE.md`。根据素材或创作者提供的参考片确定节奏、字幕、用色、素材和声音。现成的[田野笔记](profiles/field-notes/PROFILE.md)可用于跟拍手艺和日常观察。个人偏好存入该创作者的方案。

## 开工与交付

1. 先运行 `zsh "$SKILL/scripts/setup.sh" --check` 查看本机依赖。安装方式见 [README](README.md#安装)。
2. 新工程可用 `python3 -I "$SKILL/scripts/new_project.py" "$P"` 创建原版，或追加 `--profile <风格目录>`。在已有工程内直接继续。
3. 原片保留在原处。按素材分类，在工程内运行 `prep.sh`，核对转录和切点，再填 `spec.py`。可将人名、领域词交给 `ASR_PROMPT`。事实和数字用可核验的来源，授权素材记下出处。
4. 构建命令为 `zsh "$SKILL/scripts/make.sh" "$P"`。在 `$P/hf` 做 HyperFrames 检查和渲染，在 `$P` 检查节奏、逐卡排版和字幕。按所选风格审片，输出带版本号的 MP4 和交付说明。外部曲库和付费生成按这条片子实际授权使用。
