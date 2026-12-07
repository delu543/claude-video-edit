# 把一个频道的剪法做成风格包

风格包是一份开工模板。创建工程时，脚本把模板复制到创作者自己的工程里。之后渲染只读取该工程，其他人的新片也可以继续用同一版模板。要复现作者剪法，选 `original`，完整步骤见[作者原版](../ORIGINAL_WORKFLOW.md)。

## 从一次明确的选择开始

先看这条片的目标和已获准使用的素材。有参考片时，挑三个能看出风格的时刻，例如第一句、解释难点的一段、结尾停留。记录每个时刻如何切镜、观众需要看哪里、人声和环境声谁在前。将这些观察写入 `PROFILE.md`。区分频道的长期选择和这一条片子的例外。

例如，[田野笔记](../profiles/field-notes/PROFILE.md)把手上动作留完整，现场声承担节奏。只有画面表达不了的观察才上信息卡。示例配有实际使用的[起始 spec](../profiles/field-notes/spec_template.py)和[字幕样式](../profiles/field-notes/styles/captions.css)。

## 创建、试剪和复用

以下命令在工具仓库根目录运行，最后一个路径是尚未存在的新工程。

```sh
python3 -I scripts/new_project.py "../原版第一条"
python3 -I scripts/new_project.py "../工作台记录" --profile field-notes

# 建自己的风格包并用它开片
cp -R profiles/field-notes "../我的频道风格"
python3 -I scripts/new_project.py "../我的频道第一条" --profile "../我的频道风格"
```

在自己的风格目录里修改 `PROFILE.md`、`spec_template.py` 和样式。已有成片的时间点、素材名和字幕校正留在单片工程。另一位使用者拿到这份风格目录后，可以用同一条命令开片。`spec_template.py` 和 `scenes.py` 在构建时作为 Python 代码运行，接收他人风格包时先审阅这两项。

| 风格包文件 | 进入工程后 | 用途 |
| --- | --- | --- |
| `PROFILE.md` | `PROFILE.md` | AI 读的频道约定，写清观众、节奏、画面、声音和验收方式 |
| `spec_template.py` | `spec.py` | 起始的 STYLE、THEME、BGM 及时间轴。时间以原片秒数填写 |
| `styles/look.css` | 同路径 | 主画面与卡片的外观。子合成需要透明背景，限定 CSS 选择器的作用域 |
| `styles/captions.css` | 同路径 | 字幕合成中的 `.ct`、`.ct .k`，分别控制整句和关键词 |
| `scenes.py` | 同路径 | 可选。为专属图解写 `fn(c, cd, api)`，通过 `kind="scene"` 使用 |

原版和自定义使用同一套[时间轴与卡片字段](spec-format.md)。`STYLE["opening_push"]` 控制开场推近幅度，原版为 `0.07`，固定机位可设为 `0`。`sfx="none"` 关闭设计音效，现场声仍来自原片。`BGM=None` 可交付纯同期声。字幕的字体、颜色和底衬可单独改。需要彻底换卡片包时，也可以在工程的 `styles/` 覆盖同名 `root.css`、`cards.css` 或 `editorial.css`；后者沿用原有主画面与卡片分界。新增专属卡片优先用 `scenes.py`。精确卡点的项目可以设 `STYLE["auto_read_time"]=False`，自行在时间表和审片中安排阅读时间。

## AI 如何执行自定义方案

1. 在 zsh 中将 `SKILL` 设为工具仓库绝对路径，`P` 设为本片工程绝对路径。先 `source "$SKILL/scripts/env.sh"`，再 `python3 -I "$SKILL/scripts/classify.py" "$RAW"`。按素材和风格决定去停顿力度；观察型 Vlog 可用 `RECIPE=vlog zsh "$SKILL/scripts/prep.sh" "$RAW" "$P"`。初次转录可用 `ASR_LANGUAGE=en` 或 `auto`，普通话默认使用 `zh`。`ASR_PROMPT` 可写本片的语言提示和领域词。没有音轨的空镜会保留全长。只有环境声时，可在新工程首次准备时设置 `ASR_MODE=off` 保留现场音轨和安静段落。准备脚本会复用同工程已有转录。
2. 核对 `src/segs.tsv`，在 `spec.py` 排镜头、字幕和卡片。参考本人录制的素材与可核验来源。若 `src/face.json` 为空，选全屏 `FULL` 或图解 `GFX`。先用能代表风格的一小段试剪，让创作者据此定下哪些选择要复用。
3. 运行 `zsh "$SKILL/scripts/make.sh" "$P"`，在 `$P/hf` 运行 `npx hyperframes check --json`、预览和渲染。用工程内的素材和授权记录检查字幕、同步、遮挡、可读性与响度。存在 `PROFILE.md` 时，`pace.py` 报告事件密度、最长间隔和音轨对齐情况，长镜头按本工程说明评审。`layout_audit.cjs` 标出的具体遮挡和裁切需要看对应画面。
4. 将成片、来源、实际验证和待复核处写入交付说明。把值得在下一条保留的做法更新到该创作者的风格包。工程的 `PROFILE.md` 是开工时的副本，底层工具或其他频道升级后仍可查到当时的约定。
