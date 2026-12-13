<a id="claude-video-剪辑"></a>

# <picture><img src="docs/art/cover.svg" width="100%" alt="Claude Video 剪辑"></picture>

**用 Codex、Claude Code 或其他本地 AI，把口播和 Vlog 剪成竖屏短片。**

[安装](#安装)　·　[剪第一条视频](#开始剪第一条)　·　[制作手册](references/README.md)　·　[常见问题](#常见问题)

<details>
<summary><strong>运行平台、工具与画幅</strong></summary>

[![Codex Skill](https://img.shields.io/badge/Codex-Skill-285449)](https://developers.openai.com/codex/skills/) [![Claude Code Skill](https://img.shields.io/badge/Claude_Code-Skill-F0B44C)](https://claude.com/claude-code) [![HyperFrames](https://img.shields.io/badge/render-HyperFrames-555)](https://hyperframes.heygen.com) ![1080×1920](https://img.shields.io/badge/video-1080×1920-555) ![macOS Apple silicon](https://img.shields.io/badge/macOS-Apple_silicon-555)

</details>

`talking-head-autoedit` 提供本地转录、粗剪、人脸跟踪、字幕、信息卡、音频处理和 HyperFrames 渲染。新片默认使用**作者原版**：对标「小Lin说」，以真人讲述为主，配真实资料、近黑金色图解和人声优先的混音，输出 1080×1920 MP4。

| 想做什么 | 从哪里开始 |
| --- | --- |
| 复现作者原版 | [完整工作流](references/ORIGINAL_WORKFLOW.md) · [原版剪辑要求](references/requirements.md) · [原版评分表](references/qa-rubric.md) |
| 用自己的镜头节奏、字幕和声音开片 | [创作者风格指南](references/creator-profiles.md) · [可运行的「田野笔记」风格包](profiles/field-notes/) |
| 接入其他 AI 或继续开发工具 | [AI 入口](SKILL.md) · [维护说明](AGENTS.md) · [MIT 许可证](LICENSE) |

<details>
<summary><strong>展开完整目录</strong></summary>

## 目录

- **概览**：[它会做什么](#它会做什么) · [适用范围](#适用范围)
- **上手**：[安装](#安装) · [开始剪第一条](#开始剪第一条) · [完整流程](#完整流程)
- **设计规格**：[频道外观](#频道外观) · [版面](#版面) · [组件一览](#组件一览) · [spec.py：一条片子的剪辑方案](#specpy一条片子的剪辑方案)
- **素材与质量**：[素材与授权](#素材与授权) · [质量门槛](#质量门槛)
- **参考**：[常见问题](#常见问题) · [目录结构](#目录结构)
- **维护**：[换一台 Mac 复现](#换一台-mac-复现) · [按自己的频道调整](#按自己的频道调整) · [版本与致谢](#版本与致谢)

</details>

---

## 概览

### 它会做什么

下列画面、节奏和声音标准对应作者原版。其他频道可在自己的风格包中选择适用的做法。

**剪辑**

| 环节 | 做法 |
| --- | --- |
| 判断素材类型 | 口播 / Vlog / 空镜 / 混合，各用不同的打法（`classify.py`） |
| 粗剪 | 本地 mlx-whisper 词级转录；按静音表去停顿（不剪坏字），句尾保留一拍；整帧对齐，人声、画面、字幕不漂移；`scripts/editing/trim_suggest.py` 列出重复、口头禅、重说的句子供你决定 |
| 字幕 | 白色单行无衬线、柔和阴影；按词边界断行；错字、专名、口误逐条修正；屏幕上已显示的同一句话自动隐藏 |
| 查证 | 口播里的每个事实和数字都 联网检索 查证；查不到的不放大、不编 |

**画面**

| 环节 | 做法 |
| --- | --- |
| 版式 | 本人全屏 ↔ 圆形头像 + 素材 / 图解 ↔ 无人画面。**不上下分屏**；人脸跟踪保证头像里是完整的头；内容区和字幕线由头像位置自动算出，四个角留同样的空隙 |
| 标题字 | 衬线展示体（和无衬线字幕一眼可分），按句子结构排版（一行带金线 / 小字铺垫 + 大字落点 / 两行夹细线 / 三行沿金色竖线），关键词说到时画手写下划线；每行保证阅读时间 |
| 画面 | 2.5D 舞台场景（`stage.py`）：档案照抠图立在前景、名画挂进画框推进笔触、拍立得；人物和关系用轻细线粉笔画，动作就是文意（一个 → 几个 → 一大批落下；一小一大 → 拿起同一把枪 → 变成一样高）；镜头推拉带景深 |
| 按内容定的素材（可选） | 点名的实体落到本尊（真实素材，或把真实图标合成到生成物件上）；通用物件只作比喻；美术风格每条片子按内容选（炭笔 / 粉笔、照真实截帧画的彩色漫画、暖色插画、网上现成素材抠图），入场像被画出来（`enter="sketch"` / `"build"`）。讲到具体节目时用它本身的画面：原片插在说话间隙（`INSERTS`，带原声），拿不到就用官方 1080p 截帧（`scripts/footage/stitch_quads.py`）；照片与实拍之间交叉溶解；照片做成相框落下、两三张做成拼贴（质感打法见 references/finish-playbook.md）。主体用 OpenAI gpt-image-2，次要物件用 MiniMax image-01（`scripts/footage/art_assets.py`）。频道调性不变（近黑底 + 金色），品牌色只在品牌自己的标识上；真实照片不染色，能实拍就实拍；人工检查、透明提取、拆层后才进片子，按文意运动，素材不叠压。证据只用真实来源，不生成能当真照片的写实人物 |
| 真实素材 | 只在"必要 / 优质 / 匹配"三问都答得上时用：可商用动态视频（Mixkit）、授权照片（Wikimedia Commons）、权威原文截图 + 荧光笔高亮；用了就包装，不生硬贴图 |
| 留存与收藏 | 第 0 帧就有点明主题的钩子、画面在动、声音就位；讲到"几个"给路线图，讲到做法加方法标签；结尾一张结构化记忆卡（名称 = 动作 + 动作 + 升华 + 提问），最后一个字后停留几秒供截图 |

**声音、自检与交付**

| 环节 | 做法 |
| --- | --- |
| 声音 | 人声两遍响度标准化；HeyGen 曲库配乐（按手机外放测量选曲、按结构换曲），说话时比人声低约 20 dB、停顿和关键处抬起；音效少量、落在动作上 |
| 自检 | `pace.py`（节奏、开头 3 秒、素材重复）、HyperFrames 检查、逐卡截帧、阅读时间与字压图检查、排版自审（`layout_audit.cjs`，含动画过程）、50 条必过项、渲染后测响度 |
| 交付 | 渲染 MP4（带版本号，不覆盖旧版）+ `交付说明.md`；交付后按规则清理中间文件（列清单、两次确认） |

### 适用范围

- **素材**：自己拍的竖屏口播（DJI、手机都行），单条或多段；也能剪生活 Vlog、无对白的观察记录和静音空镜。横屏有人物的会按人脸裁成竖屏。
- **电脑**：macOS + Apple 芯片（人脸跟踪用 Vision，转录用 mlx-whisper）。约 10 GB 空闲空间（模型、浏览器、渲染缓存）。
- **工具**：Codex、Claude Code 或可在本机执行命令的 AI；Node.js 22.19+、npm、FFmpeg、Xcode 命令行工具。缺少 FFmpeg 时安装脚本可通过 Homebrew 安装。
- **账号**：HeyGen 账号（免费即可，用来检索配乐曲库）。不登录也能剪，只是没有配乐。
- **不做**：封面、数字人；不用 AI 生成真实人物、真实事件、新闻或证据（AI 图只作可选的概念插图）。

---

## 上手

### 安装

**1. 安装技能。** Codex 的个人技能目录为 `~/.agents/skills`。在 macOS 终端执行：

```sh
SKILL="$HOME/.agents/skills/talking-head-autoedit"
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/delu543/claude-video-edit.git "$SKILL"
```

Claude Code 可将同一仓库克隆到 `~/.claude/skills/talking-head-autoedit`。如果已经在 Claude 安装，可在 Codex 的技能目录中建立指向现有副本的符号链接：

```sh
SKILL="$HOME/.claude/skills/talking-head-autoedit"
mkdir -p "$HOME/.agents/skills"
ln -s "$SKILL" "$HOME/.agents/skills/talking-head-autoedit"
```

同一技能在一个客户端只需一个入口；已有可用链接时直接使用。项目级安装可把仓库放入该项目的 `.agents/skills/talking-head-autoedit`。其他 AI 直接打开仓库根目录的 `SKILL.md`。技能发现规则见 [OpenAI 官方文档](https://developers.openai.com/codex/skills/)。

**2. 安装本地剪辑依赖。** 在同一终端运行：

```sh
zsh "$SKILL/scripts/setup.sh"
```

它会检查并安装：ffmpeg、HyperFrames CLI 和它的几个 skill（`hyperframes`、`hyperframes-cli`、`media-use`，兼容旧版独立音频工具）、mlx-whisper 和 large-v3-turbo 模型（约 1.6 GB）、字体（Noto Sans SC 与 Noto Serif SC 的全部所需字重，SIL OFL）、截图用的 Chromium，并编译人脸 / OCR / 人像抠图 / 主体提取的 Swift 小工具。

**3. 使用 HeyGen 在线曲库时登录。** 使用自己的配乐或纯同期声可以跳到依赖检查。

```bash
NODE_USE_ENV_PROXY=1 npx hyperframes auth login --device
```

终端会打印一个设备码，在浏览器打开 `https://app.heygen.com/oauth/device` 输入并批准。走代理的网络必须带 `NODE_USE_ENV_PROXY=1`。

**4. 确认全部就绪**：

```bash
zsh "$SKILL/scripts/setup.sh" --check
```

> [!TIP]
> `--check` 检查本地依赖，缺项返回非零退出码。看到 `All set.` 表示本地工具已就绪。某台电脑上的工具在特殊位置时，把路径写进 `~/.config/talking-head-autoedit/env.local.sh`（例如 `FFBIN`、`ASR_PY`、`WHISPER_MODEL`）。`THAE_SKILLS_DIR` 可指向 HyperFrames 各技能的上一级目录，`THAE_PYTHON` 可指定创建新虚拟环境的解释器。

### 开始剪第一条

在 Codex 中打开你的工作目录，输入 `$talking-head-autoedit`；如果刚安装后未显示，重新打开会话。也可以在 Claude Code 或其他已加载本技能的 AI 中直接给出素材路径。

> 用 $talking-head-autoedit 按作者原版剪这条口播。原片在 ~/Movies/口播.mov，成片放进一个新工程。

> 用「田野笔记」剪这段工作台记录。保留现场声和完整动作，把我的字幕样式留在这个工程，下次继续用。

手工准备工程时可运行 `python3 -I "$SKILL/scripts/new_project.py" "../我的第一条"`，或追加 `--profile field-notes`。之后 AI 会：

1. 新建一个工程文件夹，跑准备脚本（约 3～5 分钟）；
2. 修字幕、查证、按内容找素材、写剪辑方案 `spec.py`；
3. 生成工程、截帧自检、配乐；
4. 渲染（5 分钟的片子约 20 分钟）并测响度；
5. 交给你成片和 `交付说明.md`。

中途你随时可以看截图提意见；希望长期复用的选择可以写回自己的风格包。想自己预览或微调，可以 `npx hyperframes preview --background` 打开 Studio。

### 完整流程

作者方案的详细步骤见[完整工作流](references/ORIGINAL_WORKFLOW.md)。自定义工程从 [SKILL.md](SKILL.md) 进入自己的方案。

**准备与查证**

| 步 | 做什么 | 命令 / 文件 |
| --- | --- | --- |
| 0 | 判断素材类型 | `scripts/classify.py` |
| 1 | 准备：代理、转录、去停顿、人声处理、人脸跟踪 | `scripts/prep.sh 原片 工程目录` |
| 2 | 修字幕（不确定的截短片段重识别） | `scripts/asr.py`，写进 spec 的 `FIX` |
| 3 | 查证事实和数字 | 联网检索，记进 `plan.md` |

**结构、素材与方案**

| 步 | 做什么 | 命令 / 文件 |
| --- | --- | --- |
| 4 | 内容地图与结构 | [`references/structure.md`](references/structure.md) |
| 5 | 真实素材：视频、照片、原文截图 | `scripts/footage/mixkit.py`、`scripts/footage/commons.py`、`crop.cjs` + `scripts/footage/news_ocr.py` |
| 6 | 写剪辑方案 | `spec.py`（见下文） |
| 6.5 | 概念插图（可选）：清单 → 一次批量生成 → 人工检查 → 透明提取 → 拆层 | `scripts/footage/art_assets.py plan / gen / sheet / cut`，清单见 `examples/art_list_example.json` |

**生成与自检**

| 步 | 做什么 | 命令 / 文件 |
| --- | --- | --- |
| 7 | 节奏自检 | `scripts/pace.py` |
| 8 | 生成工程（含字体打包、调色、配乐让位） | `scripts/make.sh 工程目录` → `npx hyperframes check` |
| 9 | 排版自审（必过）：真实播放器里全片每 0.2 秒、每张卡入场 / 退出 / 舞台动作每 0.05 秒测量遮挡、裁切、列表对齐、字号、孤字、安全区、层级、动画中的重叠；严重 / 一般 / 设计性三类，连续采样合并成事件，附"首次严重事件 / 确认修复 / 未解决"三个数 | `npx hyperframes preview --background` → `node scripts/layout_audit.cjs`（改了规则先跑 `--selftest --at 秒`） |
| 10 | 截帧自检（审美、构图、语义） | `scripts/snap.py cards` / `transitions` / `at 秒,秒` |

**配乐、渲染与交付**

| 步 | 做什么 | 命令 / 文件 |
| --- | --- | --- |
| 11 | 配乐：列候选、测量后选择，必要时主体曲 + 结尾曲拼接 | `scripts/bgm.mjs "情绪词"`、`scripts/bgm_join.py` |
| 12 | 渲染前评分 | [`references/qa-rubric.md`](references/qa-rubric.md) |
| 13 | 渲染 + 测量 | `npx hyperframes render -q delivery`，`scripts/deliver_check.sh` |
| 14 | 交付说明 | `交付说明.md` |
| 15 | 清理：每个版本完成后清中间文件；下载、验收、可归档都确认后才深度归档（列清单、隔离、两次确认） | 见 `references/ORIGINAL_WORKFLOW.md` 第 15 步 |

---

## 设计规格

### 频道外观

默认的 `editorial` 包，每条片子都一样（规格见 [`references/design-system.md`](references/design-system.md)，样式在 [`scripts/editorial.css`](scripts/editorial.css)）：

- **基调**：克制、自然、有认知感。近黑底上缓慢移动的柔光和微尘，不是一块死黑。
- **颜色**：唯一强调色金色 `#F0B44C`，警示用珊瑚红；没有霓虹、网格、扫描线、REC 计时、主题标签。
- **字体**：标题和结论用 Noto Serif SC（衬线），正文、标签、字幕用 Noto Sans SC 500～600；不用粗黑体，不用金属渐变字。
- **插画**：轻细线粉笔画，金色只给主体；人物有比例（头、收腰躯干、分开的四肢），道具长在手上；不用厚重的剪影图标。
- **验收顺序**：清晰度（主次、阅读时间、动作合文意）→ 丰富度（形式按内容选，不堆动效）→ 统一性。

> [!TIP]
> 统一的是外观，不是每个画面都上效果：很多时候，干净的真人口播就是最好的画面。

### 版面

竖屏 1080×1920。所有字、卡片、插画、头像都在安全区 x 150～930、y 300～1440 内，任何 App 的裁切只会裁到人物和背景。内容区和字幕线由头像位置自动计算（头像外圈留 70 px，字幕上方再留 70 px）：

| 版式 | 用在哪 | 头像 | 内容区 | 字幕 |
| --- | --- | --- | --- | --- |
| `FULL` | 开场、判断、金句、回镜 | 本人全屏 | 标题块底边 ≤ 1140 | 1240 |
| `AVATAR` | 列表、图解、舞台场景 | 顶部居中圆 (540, 472, r172) | 726～1300 | 1370 |
| `PIP_TL` / `PIP_TR` | 视频、中等卡片 | 左上 / 右上圆 (272 / 808, 432, r112) | 626～1260 | 1330 |
| `PIP_BL` / `PIP_BR` | 原文截图、大卡 | 左下 / 右下圆 (272 / 808, 1340, r100) | 300～1012 | 1082 |
| `GFX` | 标题卡、照片、舞台、结尾卡 | 无 | 300～1260 | 1330 |

规则：本人每 8～15 秒回一次全屏；版式切换对齐到内容落下的那一刻；同版式的连续卡片用景深交接，长时间不变的画面自动加轻微镜头运动。

### 组件一览

在 `spec.py` 的 `CARDS` 里用 `kind=` 选择。完整字段见 [`references/spec-format.md`](references/spec-format.md)。

<details>
<summary><strong>展开全部组件</strong></summary>

| kind | 是什么 | 适合 |
| --- | --- | --- |
| `clip` | 真实动态视频放进素材窗口，可按话切多段，窗口下部一行标签 | 举例、场景、比喻（游泳、投篮、拉坯……） |
| `media` | 授权照片 + 慢推 + 人名条 | 人物、事件 |
| `news` | 原文就是一张白色纸面（来源日期一行）+ 荧光笔按整词逐句高亮 | 引用数据、原话、定义 |
| `board` | 编号列表卡：文字行（可删除线）、左右对照、勾选胶囊、结论板、大字 | 要点、前提、对比、结论 |
| `trend` | 迷你折线（面积 + 终点光点 + 方向胶囊） | 上升 / 下降的趋势（示意） |
| `stat2` | 两根立柱对比（示意） | 10 vs 1000 这类数量差 |
| `stat` / `number` | 大数字滚动；`number` 可带路线图 `items` 和承诺 `promise` | 查证过的数字、"N 种 / N 个" |
| `hook` | 衬线标题，按句子结构自动排版（punch / setup / pair / rule），可加方法标签 `kicker` | 金句、观点、方法 |
| `titlecard` | 引题 + 金属大标题 + 宽字距英文 | 点题、章节（每片 1～2 次） |
| `chapter` | 章节标签 | 段落切换 |
| `quote` | 人物黑白照 + 大引号 + 原话 | 名人原话 |
| `montage` / `cascade` | 一句一镜的照片蒙太奇 / 资料快速翻阅 | 情绪段、"查了很多资料" |
| `behind` | 抠出人像，巨大关键词压在人身后 | 冷开场（强处理，慎用） |
| `finale` | 结尾逐句大字 + 结尾卡 | 收尾 |
| `scene` | 工程自己写的专业图解（`scenes.py`） | 极少数非画不可的机制 |
| `board` + `art` | 文字卡上方的小插画（`motifs.py`：信息差、越来越多、走进人群、金币散掉；粉笔线描 `chalk` 或材质 `solid` 两种画法） | 文字卡讲的是能画出来的概念；严肃新闻和数据段改用图表、实物 |
| `stage` | 2.5D 舞台：抠图、画框（印相 / 金框 / 拍立得 / 立体卡）、玻璃气泡、细线粉笔人物与批注、圆环、景深和镜头 | 一个值得做成画面的想法 |
| `recap` | 结尾结构化记忆卡：每一步可配片中的手绘（左图右文）+ 名称 = 动作 + 动作 + 升华 + 提问，配合 `END_TAIL` 停留 | 有可迁移方法的片子的结尾 |

</details>

### spec.py：一条片子的剪辑方案

所有时间都写**原片秒数**（`src/segs.tsv` 第 2 列），生成器自动换算到剪后的时间轴。最小示例：

<details>
<summary><strong>最小示例</strong></summary>

```python
STYLE = dict(preset="explainer", captions="clean", sfx="voice-led", package="editorial")
BGM = dict(src="assets/bgm/bed.m4a", volume=1.0, start=0, carve=0)   # bgm_join.py + bgm_mix.py 生成：按手机外放定电平、随人声让位

MODES = [(0.0, "FULL"), (5.0, "PIP_TR"), (14.0, "FULL"), (16.5, "GFX"), (20.0, "FULL"), (31.0, "AVATAR")]
PUNCH = [(14.2, 1.12, 16.5)]                        # 全屏时的强调推近：(开始, 倍数, 结束)
CHAPTERS = [("c0", 0.0, "00", "开场"), ("c1", 31.0, "01", "三个原因")]
FIX = [("存线", "存钱")]                             # 识别错字 -> 原话

CARDS = [
    dict(ch="c0", kind="clip", t0=5.0, t1=14.0,
         items=[(5.0, "shopping", 0.5), (9.2, "phone_pay", 1.0)],
         label="每一次付款 都[很顺手]", label_t=9.4),
    dict(ch="c0", kind="titlecard", t0=16.5, t1=20.0, kicker="一个反常识",
         title="[存钱]比赚钱难", en="Saving is harder than earning"),
    dict(ch="c1", kind="board", t0=31.0, t1=40.0, label="存不下钱的原因", rows=[
        dict(t=31.5, text="收入一涨 [开销跟着涨]"),
        dict(t=34.0, text="以为能记住每一笔", strike=36.5),
        dict(t=37.5, stamp="{靠意志力 一定会输}"),
    ]),
]
```

</details>

`[金色强调]`、`{红色强调}` 是富文本标记。每种组件的完整写法见 [`examples/spec_example.py`](examples/spec_example.py)（虚构示例）；结尾记忆锚点场景见 [`examples/scene_ending_callback.py`](examples/scene_ending_callback.py)；新片从 [`templates/spec_template.py`](templates/spec_template.py) 开始。

---

## 素材与质量

### 素材与授权

| 类型 | 来源 | 规则 |
| --- | --- | --- |
| 动态视频 | Mixkit（`scripts/footage/mixkit.py`） | 只用 **Mixkit Stock Video Free License**（可商用）；Restricted License 仅限个人使用，脚本自动跳过。免费片最大 720p，放在横向窗口里 |
| 照片 | Wikimedia Commons（`scripts/footage/commons.py`） | 只收 PD / CC0 / CC BY / CC BY-SA；署名自动标在画面上并写进 `CREDITS.json` |
| 原文截图 | 权威媒体、百科（`crop.cjs`） | 只截标题、来源、日期和关键段落；去广告弹窗；画面标注来源 |
| 配乐 | HeyGen 曲库（`bgm.mjs`） | 需登录；曲名和描述写进交付说明。不用本地模型生成配乐 |
| 音效 | HyperFrames 自带库、HeyGen 音效库、Freesound CC0（`scripts/audio/sfx_pack.mjs`） | 只收可商用授权 |
| 字体 | Noto Sans SC / Noto Serif SC | SIL Open Font License；只打包用到的字 |

> [!IMPORTANT]
> 不伪造证据：不用 AI 生成"新闻"或"现场"画面，明星照片等版权图不单独使用；数字都查证，查不到只写方向。

### 质量门槛

作者原版在渲染前按 [`references/qa-rubric.md`](references/qa-rubric.md) 自检：先看清晰度、再看丰富度、最后看统一性；50 条必过项全部通过（排版自审没有严重事件）、100 分评分 ≥ 85 才渲染。几条最容易出问题的：

- 每个素材卡回答"必要 / 优质 / 匹配"（spec 里写 `why=`），答不上就替换或删除。
- 动画表达文案里的关系（从少到多、从小到大、从弱到强、从乱到清、两者差距），每个重要动画做完都截帧核对。
- 标题和字幕字体可分、相距 ≥ 100 px；每行说明文字有足够阅读时间；字不压图；没有新的换行。
- 列表编号同列、空隙一致、文字起点同列，行与行不拥挤；只有一行时不编号；插画与文字之间留白。可测量的排版问题由 `layout_audit.cjs` 一次查全（含入场、移动、退出过程），不靠逐个截图碰运气。
- 生成插图只说明概念，不代替真实：一条片子一种语言，只进透明提取后的主体，每张人工检查。
- 第 0 帧就有钩子；有可迁移方法时结尾有结构化记忆卡，开头的承诺在结尾兑现。
- 头像里是完整的头；人物、肖像、实物主体完整、构图正确。
- 配乐在手机外放上说话时比人声低 12～15 dB；渲染后响度 −16～−14 LUFS，峰值 ≤ −1 dB。只说"已测量""已抽帧检查"，不说"已试听"。

---

## 参考

### 常见问题

| 现象 | 原因与处理 |
| --- | --- |
| `hyperframes check` 报几十个音频错误 | 没先 `source scripts/env.sh`，ffprobe 不在 PATH 上 |
| 渲染 / 截帧里人像整片变黑 | 页面级样式（`html, body`、`#bg`）进了章节子合成。`editorial.css` 以 `/* ==== CARDS:` 为界，新样式放对位置 |
| HeyGen 登录失败 "could not reach the authorization server" | 代理网络下要 `NODE_USE_ENV_PROXY=1` |
| HeyGen 搜曲 "token expired" | `npx hyperframes auth refresh` |
| 开头几十秒字幕是乱码 | Whisper 在长静音或开头会"幻听"；用 `asr.py` 截 10 秒左右的小段重识别，拼回 `asr.json` |
| 最后一个字被截掉 / 字幕越往后越早 | `pace.py` 的 `ending` 行有 `!!` 时，重跑 `prep.sh`（人声轨会按整帧重新生成） |
| 截图脚本找不到锚点文字 | 锚点要选在同一个文本节点里（链接会拆句）；手机版维基的折叠章节已自动展开 |
| Mixkit 片子不够长 | build 会警告；用 `rate=0.9` 稍慢，或换一段 `start` |

更多在 [`references/pitfalls.md`](references/pitfalls.md)。

### 目录结构

<details>
<summary><strong>展开目录树</strong></summary>

```
SKILL.md                    Codex、Claude Code 和其他 AI 的任务入口
references/ORIGINAL_WORKFLOW.md        原版总纲、文档地图、步骤和默认值
profiles/field-notes/       创作者风格示例，含工程模板与独立样式
README.md                   本文件
references/
  requirements.md           剪辑原则（当前规则）← 每次开工先读
  benchmark-xiaolin.md      对标实测：节奏、版式、声音、组件观察目录
  structure.md              内容地图、全片骨架、钩子、章内节拍
  toolkit.md                每种手法的用法、禁忌、参数
  design-system.md          频道外观规格、版面坐标、动效参数
  captions.md / audio.md / materials.md / spec-format.md / qa-rubric.md / pitfalls.md
  recipes/explainer.md, recipes/vlog.md    口播与 Vlog 两种打法
scripts/
  setup.sh                  新电脑一键安装 / 检查
  env.sh                    找到本机工具（可用 ~/.config/talking-head-autoedit/env.local.sh 覆盖）
  classify.py prep.sh asr.py cuts.py scripts/editing/render_talk.py tmap.py   素材判断、转录、粗剪
  scripts/footage/mixkit.py scripts/footage/commons.py scripts/footage/commons_video.py scripts/footage/stitch_quads.py scripts/footage/face_crop.py scripts/footage/collage.py crop.cjs scripts/footage/news_ocr.py bgm.mjs bgm_join.py 素材与配乐
  build.py make.sh scripts/editing/fonts.py root.css cards.css editorial.css   生成 HyperFrames 工程
  motifs.py chalk.py chalk.cjs vendor/rough.cjs.js            粉笔线描：文字卡小插画、细线人物（chalk.figure）、道具
  stage.py icons.py scripts/native/lift.swift                               2.5D 舞台场景、结尾记忆卡（recap）、主体抠图（Vision 主体提取）
  scripts/editing/trim_suggest.py                                            列出可删的重复 / 口头禅 / 重说句子（只列不删）
  scripts/footage/art_assets.py                                              可选的概念插图：清单校验、批量生成、人工检查门、透明提取、拆层
  layout_audit.cjs                                           排版自审：遮挡、裁切、对齐、字号、孤字、安全区、层级、动画稳定性（--selftest 验证规则）
  scripts/audio/music_probe.py bgm_join.py bgm_mix.py                      选曲测量（手机频段、单声道兼容）、按结构换曲、整形 + 随人声让位 + 按手机外放定电平
  scripts/audio/sfx_pack.mjs mix_preview.py finish_audio.sh                柔和音效包、离线混音测量 + 试听包、成片响度与真峰值
  scripts/review/safe_preview.py                                            把抖音 / 视频号的界面遮挡区画在截帧上，检查安全区
  pace.py snap.py deliver_check.sh                             检查与交付
  scripts/native/face.swift scripts/native/ocr.swift scripts/native/ocrdump.swift scripts/native/seg.swift scripts/footage/fit_clip.py     人脸、OCR、人像抠图、横屏适配
  benchmark/                重新实测对标视频的脚本
templates/                  新工程的 spec 模板
examples/                   组件、片尾场景和截图配置示例
assets/sfx/                 两条 CC0 音效
local/                      （不进仓库）本机的原话记录、真实片子示例、截图
```

</details>

---

## 维护

<details>
<summary><strong>换机复现与频道定制</strong></summary>

### 换一台 Mac 复现

按[安装](#安装)选择客户端，将 `SKILL` 指向工具仓库。运行 `setup.sh --check` 检查依赖。原版使用随仓库提供的模板与质量标准；自定义频道带上自己的风格包。要复现一条已有的片子，还需要同一版工具、原工程的 `spec.py`、样式、素材及字体。记录所用提交可运行 `git -C "$SKILL" rev-parse HEAD`。

**不在仓库里、按机器或个人不同的东西**：
- `~/.config/talking-head-autoedit/env.local.sh`：本机工具的特殊路径（可选）。
- `local/`（被 `.gitignore` 排除）：当前版本的私人记录、原片工程和截图保存在本机；通用规则整理在 `references/`。
- 第一次使用时自动下载的缓存：字体、图标集（`npm pack @iconify-json/*`，按需）、Whisper 模型、每条片子的素材和配乐。
- 创作者的 `PROFILE.md`、素材和成片放在自己的工程内。可以单独分享风格包。

> [!NOTE]
> 概念插图是可选功能，需要 MiniMax API Key（主体素材可再加 OpenAI Key，放在 `OPENAI_API_KEY` 或 `~/.config/openai/api_key.env`）：放在环境变量 `MINIMAX_API_KEY`，或写进 `MINIMAX_ENV_FILE` 指向的文件（默认 `~/.config/minimax/api_key.env`）。没有 Key 时其余流程不受影响。付费调用，默认每条片子 8～15 张，仅 MiniMax 不超过 $0.15，用到 OpenAI 不超过 $0.60。

> [!IMPORTANT]
> 修改共享工具时同步更新受影响的脚本、文档和测试。增加个人风格时提交自己的风格目录。

### 按自己的频道调整

- **换频道外观**：复制 [field-notes](profiles/field-notes/) 风格包，编辑自己的样式和 `PROFILE.md`。共用引擎从工程里加载这些文件。
- **某一条片子的微调**：写在工程里的 `styles/look.css`（默认留空）。
- **点名的事物配本尊**：说到哪所学校、哪家公司、哪个城市，就找那个具体事物的授权画面，不用泛泛的同类镜头。
- **非画不可的专业图解**：工程里写 `scenes.py`，spec 用 `kind="scene", fn="函数名"`；每片最多一两个，用同一套颜色字体。
- **换对标对象**：用 `scripts/benchmark/` 重新实测，更新 `benchmark-xiaolin.md`。
- **记下新要求**：频道偏好写入自己的 `PROFILE.md`，试剪满意后带入下一条。原版维护者按 [references/ORIGINAL_WORKFLOW.md](references/ORIGINAL_WORKFLOW.md) 更新原版规则。

</details>

### 版本与致谢

- 修改历史见仓库的提交记录。新的要求整理成规则写进 `references/requirements.md`；原话和具体经过只留在本机的 `local/`。
- 手绘线条：[rough.js](https://roughjs.com)（MIT，`scripts/vendor/`，构建时生成、固定种子）。图标（可选）：[game-icons.net](https://game-icons.net)（CC BY 3.0）、Material Symbols（Apache-2.0），按需下载、不进仓库。
- 渲染：[HyperFrames](https://hyperframes.heygen.com)（HeyGen）。转录：[mlx-whisper](https://github.com/ml-explore/mlx-examples)（Whisper large-v3-turbo）。素材：[Mixkit](https://mixkit.co)、[Wikimedia Commons](https://commons.wikimedia.org)。字体：Noto Sans SC / Noto Serif SC（[@fontsource](https://fontsource.org)，SIL OFL）。
- 仓库原创代码和文档采用 [MIT 许可证](LICENSE)。欢迎 fork、修改、再发布和商用，分发时保留版权和许可声明。第三方脚本、音效、字体及下载素材沿用各自许可证，见 [rough.js 声明](scripts/vendor/rough.LICENSE) 和[内置音效来源](assets/sfx/CREDITS.md)。

---

[Jasper Project · 全部公开项目](https://github.com/delu543/jasper-projects#readme)
