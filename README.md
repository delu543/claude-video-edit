# Claude Video 剪辑

**让 Claude Code 把一条真人竖屏口播，自动剪成有质感的短视频。** 质量对标「小Lin说」：本人出镜为主，配真实视频素材、原文截图、信息卡片和图表，统一的频道外观，音乐铺底、人声清楚，最后用 [HyperFrames](https://hyperframes.heygen.com) 渲染成 1080×1920 的 MP4。

这个仓库是一个 **Claude Code Skill**（`talking-head-autoedit`）。装好以后，在 Claude Code 里说一句「帮我剪这个视频 /路径/原片.MOV」，Claude 会按这里写好的流程，从转录一直做到渲染、测量和交付说明。不需要读过任何之前的对话：所有规则、组件、检查和踩过的坑都在仓库里。

---

## 目录

1. [它会做什么](#它会做什么)
2. [适用范围](#适用范围)
3. [安装](#安装)
4. [开始剪第一条](#开始剪第一条)
5. [完整流程](#完整流程)
6. [频道外观](#频道外观)
7. [版面](#版面)
8. [组件一览](#组件一览)
9. [spec.py：一条片子的剪辑方案](#specpy一条片子的剪辑方案)
10. [素材与授权](#素材与授权)
11. [质量门槛](#质量门槛)
12. [常见问题](#常见问题)
13. [目录结构](#目录结构)
14. [按自己的频道调整](#按自己的频道调整)
15. [版本与致谢](#版本与致谢)

---

## 它会做什么

| 环节 | 做法 |
| --- | --- |
| 判断素材类型 | 口播 / Vlog / 空镜 / 混合，各用不同的打法（`classify.py`） |
| 粗剪 | 本地 mlx-whisper 词级转录；按静音表去停顿（不剪坏字），句尾保留一拍；整帧对齐，人声和画面、字幕不漂移 |
| 字幕 | 白色单行、柔和阴影；按词边界断行；错字、专名、口误逐条修正并写进交付说明 |
| 查证 | 口播里的每个事实和数字都 WebSearch 查证；查不到的不放大、不编 |
| 版式 | 本人全屏 ↔ 圆形头像 + 素材 / 图解 ↔ 无人画面（标题卡、照片）。**不上下分屏**；人脸跟踪保证头像里是完整的头 |
| 真实素材 | 可商用的动态视频（Mixkit）、授权照片（Wikimedia Commons）、权威原文截图 + 荧光笔高亮 |
| 设计组件 | 信息卡、编号列表、毛笔删除线、结论板、迷你折线、对比立柱、标题卡、结尾卡……统一的频道外观 |
| 动效 | 卡片小角度浮起入场；关键词在说到时才点亮；清单的勾画出来、对比的数字数上去；结论落下有分量；素材标签像纪录片字幕；全画面淡胶片颗粒 |
| 声音 | 人声两遍响度标准化；HeyGen 曲库配乐（先测量候选的起伏和低频再选，可主体曲 + 结尾曲拼接），比人声低约 10 LU 并在人声处自动让位；少量音效落在切点上 |
| 自检 | 节奏检查（`pace.py`，含素材重复检查）、HyperFrames 检查、逐卡截帧、38 条必过项、渲染后测响度 |
| 交付 | 渲染 MP4（带版本号，不覆盖旧版）+ `交付说明.md`（结构、来源、授权、字幕校正、没做到的地方） |

## 适用范围

- **素材**：自己拍的竖屏口播（DJI、手机都行），单条或多段；也能剪生活 Vlog（另一套打法）。横屏有人物的会按人脸裁成竖屏。
- **电脑**：macOS + Apple 芯片（人脸跟踪用 Vision，转录用 mlx-whisper）。约 10 GB 空闲空间（模型、浏览器、渲染缓存）。
- **工具**：[Claude Code](https://claude.com/claude-code)、Homebrew、Node 18+、Xcode 命令行工具。
- **账号**：HeyGen 账号（免费即可，用来检索配乐曲库）。不登录也能剪，只是没有配乐。
- **不做**：封面、数字人、AI 生成的画面（不伪造新闻和现场）。

## 安装

**1. 把仓库放到 Claude Code 的 skills 目录**（文件夹名必须是 `talking-head-autoedit`）：

```bash
git clone https://github.com/delu543/claude-video-edit.git ~/.claude/skills/talking-head-autoedit
```

仓库目前是私有的；别人要用，需要先在 GitHub 上被加为协作者。

**2. 安装依赖**（可以重复运行，已经装好的会跳过）：

```bash
zsh ~/.claude/skills/talking-head-autoedit/scripts/setup.sh
```

它会检查并安装：ffmpeg、HyperFrames CLI 和它的几个 skill（`/hyperframes`、`/media-use`、`/hyperframes-audio` 等）、mlx-whisper 和 large-v3-turbo 模型（约 1.6 GB）、字体（Noto Sans SC / Noto Serif SC，SIL OFL）、截图用的 Chromium，并编译人脸 / OCR / 抠像的 Swift 小工具。

**3. 登录 HeyGen**（配乐曲库，免费）：

```bash
NODE_USE_ENV_PROXY=1 npx hyperframes auth login --device
```

终端会打印一个设备码，在浏览器打开 `https://app.heygen.com/oauth/device` 输入并批准。走代理的网络必须带 `NODE_USE_ENV_PROXY=1`。

**4. 确认全部就绪**：

```bash
zsh ~/.claude/skills/talking-head-autoedit/scripts/setup.sh --check
```

看到 `All set.` 就可以了。某台电脑上的工具在特殊位置时，把路径写进 `~/.config/talking-head-autoedit/env.local.sh`（`export FFBIN=…`、`export ASR_PY=…`、`export WHISPER_MODEL=…`），不要改仓库里的 `env.sh`。

## 开始剪第一条

在任意文件夹打开 Claude Code，说：

> 用 talking-head-autoedit 把 /Users/you/Downloads/口播.MOV 剪好

或者直接说「帮我剪这个视频」并拖入文件。Claude 会：

1. 新建一个工程文件夹，跑准备脚本（约 3～5 分钟）；
2. 修字幕、查证、按内容找素材、写剪辑方案 `spec.py`；
3. 生成工程、截帧自检、配乐；
4. 渲染（5 分钟的片子约 20 分钟）并测响度；
5. 交给你成片和 `交付说明.md`。

中途你随时可以看截图提意见；提过的要求请让 Claude 整理进 `references/requirements.md`，以后每条片子都会遵守。想自己预览或微调，可以 `npx hyperframes preview --background` 打开 Studio。

## 完整流程

详细步骤在 [`SKILL.md`](SKILL.md)（Claude 实际执行的就是它）。概览：

| 步 | 做什么 | 命令 / 文件 |
| --- | --- | --- |
| 0 | 判断素材类型 | `scripts/classify.py` |
| 1 | 准备：代理、转录、去停顿、人声处理、人脸跟踪 | `scripts/prep.sh 原片 工程目录` |
| 2 | 修字幕（不确定的截短片段重识别） | `scripts/asr.py`，写进 spec 的 `FIX` |
| 3 | 查证事实和数字 | WebSearch，记进 `plan.md` |
| 4 | 内容地图与结构 | [`references/structure.md`](references/structure.md) |
| 5 | 真实素材：视频、照片、原文截图 | `mixkit.py`、`commons.py`、`crop.cjs` + `news_ocr.py` |
| 6 | 写剪辑方案 | `spec.py`（见下文） |
| 7 | 节奏自检 | `scripts/pace.py` |
| 8 | 生成工程（含字体打包、调色、配乐让位） | `scripts/make.sh 工程目录` → `npx hyperframes check` |
| 9 | 截帧自检 | `scripts/snap.py cards` / `transitions` / `at 秒,秒` |
| 10 | 配乐：列候选、测量后选择，必要时主体曲 + 结尾曲拼接 | `scripts/bgm.mjs "情绪词"`、`scripts/bgm_join.py` |
| 11 | 渲染前评分 | [`references/qa-rubric.md`](references/qa-rubric.md) |
| 12 | 渲染 + 测量 | `npx hyperframes render -q delivery`，`scripts/deliver_check.sh` |
| 13 | 交付说明 | `交付说明.md` |

## 频道外观

默认的 `editorial` 包，每条片子都一样（规格见 [`references/design-system.md`](references/design-system.md) 第 0 节，样式在 [`scripts/editorial.css`](scripts/editorial.css)）：

- **基调**：稳重、说理。参照数码产品广告、苹果广告和小Lin说：干净、有材质和景深，不花哨。
- **颜色**：近黑底（左上白色柔光、右下金色柔光）；文字近白；**唯一强调色金色 `#F0B44C`**；警示用珊瑚红。没有霓虹、网格、扫描线、取景框、REC 计时、故障条。
- **字体**：Noto Sans SC 300～900，大字 92 px、正文 54 px、编号 40 px 细体金色、标签 24 px 宽字距。重点字用金属渐变。
- **材质**：卡片是"有光的玻璃板"：左上高光、顶边亮线、底部内阴影、两层投影、背景模糊。结论板是实心金板；删除线是毛笔笔触；图表带面积渐变和终点光点。
- **动效**：卡片后仰浮起入场，停留时缓慢推近并轻转；结论板砸下回弹，卡片随之轻震并扩散一圈光；大字逐字翻起再扫过一道光；人像窗口形变 0.62 秒；进出无人画面硬切。
- **主题标签**：左上「主题 · 副题 · 剩余时间」，只和右上头像同框。

统一的是外观，不是每个画面都上效果：很多时候，干净的真人口播就是最好的画面。

## 版面

竖屏 1080×1920，头像、内容、字幕从上到下铺开，平台底部的文字区留空：

| 版式 | 用在哪 | 头像 | 内容 / 素材窗口 | 字幕 |
| --- | --- | --- | --- | --- |
| `FULL` | 开场、判断、金句、回镜 | 本人全屏 | 胸前小卡 930～1226 | 1240 |
| `PIP_TR` / `PIP_TL` | 真实视频、中等卡片 | 右上 / 左上圆 r140 | 600～1320；视频窗口 620～1300 | 1360 |
| `AVATAR` | 列表、图表、对比 | 顶部居中圆 r186 | 700～1400 | 1440 |
| `PIP_BL` / `PIP_BR` | 原文截图、大卡 | 左下 / 右下圆 r140 | 250～1166 | 1182 |
| `GFX` | 标题卡、照片 | 无 | 照片窗口 560～1280 | 1330 |

规则：本人每 8～15 秒回一次全屏，离开全屏最长约 15 秒；卡片 900 宽（左右留 90 px），不贴边；版式切换对齐到卡片落下的那一刻。

## 组件一览

在 `spec.py` 的 `CARDS` 里用 `kind=` 选择。完整字段见 [`references/spec-format.md`](references/spec-format.md)。

| kind | 是什么 | 适合 |
| --- | --- | --- |
| `clip` | 真实动态视频放进素材窗口，可按话切多段，窗口下部一行标签 | 举例、场景、比喻（游泳、投篮、拉坯……） |
| `media` | 授权照片 + 慢推 + 人名条 | 人物、事件 |
| `news` | 原文截图 + 来源日期栏 + 荧光笔逐句高亮 | 引用数据、原话、定义 |
| `board` | 编号列表卡：文字行（可删除线）、左右对照、勾选胶囊、结论板、大字 | 要点、前提、对比、结论 |
| `trend` | 迷你折线（面积 + 终点光点 + 方向胶囊） | 上升 / 下降的趋势（示意） |
| `stat2` | 两根立柱对比（示意） | 10 vs 1000 这类数量差 |
| `stat` / `number` | 大数字滚动 | 查证过的关键数字 |
| `hook` | 不带底板的大字 | 金句、口号、转折 |
| `titlecard` | 引题 + 金属大标题 + 宽字距英文 | 点题、章节（每片 1～2 次） |
| `chapter` | 章节标签 | 段落切换 |
| `quote` | 人物黑白照 + 大引号 + 原话 | 名人原话 |
| `montage` / `cascade` | 一句一镜的照片蒙太奇 / 资料快速翻阅 | 情绪段、"查了很多资料" |
| `behind` | 抠出人像，巨大关键词压在人身后 | 冷开场（强处理，慎用） |
| `finale` | 结尾逐句大字 + 结尾卡 | 收尾 |
| `scene` | 工程自己写的专业图解（`scenes.py`） | 极少数非画不可的机制 |
| `board` + `art` | 文字卡上方的小插画（`motifs.py`：信息差、越来越多、走进人群、金币散掉；粉笔线描 `chalk` 或材质 `solid` 两种画法） | 文字卡讲的是能画出来的概念；严肃新闻和数据段改用图表、实物 |

## spec.py：一条片子的剪辑方案

所有时间都写**原片秒数**（`src/segs.tsv` 第 2 列），生成器自动换算到剪后的时间轴。最小示例：

```python
STYLE = dict(preset="explainer", captions="clean", sfx="music-led", package="editorial", tag=("存钱", "为什么比赚钱难"))
BGM = dict(src="assets/bgm/track.mp3", volume=0.42, start=0, carve=0.8)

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

`[金色强调]`、`{红色强调}` 是富文本标记。每种组件的完整写法见 [`templates/spec_example.py`](templates/spec_example.py)（虚构示例）；结尾记忆锚点场景见 [`templates/scene_ending_callback.py`](templates/scene_ending_callback.py)；新片从 [`templates/spec_template.py`](templates/spec_template.py) 开始。

## 素材与授权

| 类型 | 来源 | 规则 |
| --- | --- | --- |
| 动态视频 | Mixkit（`mixkit.py`） | 只用 **Mixkit Stock Video Free License**（可商用）；Restricted License 仅限个人使用，脚本自动跳过。免费片最大 720p，放在横向窗口里 |
| 照片 | Wikimedia Commons（`commons.py`） | 只收 PD / CC0 / CC BY / CC BY-SA；署名自动标在画面上并写进 `CREDITS.json` |
| 原文截图 | 权威媒体、百科（`crop.cjs`） | 只截标题、来源、日期和关键段落；去广告弹窗；画面标注来源 |
| 配乐 | HeyGen 曲库（`bgm.mjs`） | 需登录；曲名和描述写进交付说明。不用本地模型生成配乐 |
| 音效 | HyperFrames 自带库 + Openverse CC0 | 只收可商用授权 |
| 字体 | Noto Sans SC / Noto Serif SC | SIL Open Font License；只打包用到的字 |

不伪造证据：不用 AI 生成"新闻"或"现场"画面，明星照片等版权图不单独使用；数字都查证，查不到只写方向。

## 质量门槛

渲染前按 [`references/qa-rubric.md`](references/qa-rubric.md) 自检：38 条必过项全部通过、100 分评分 ≥ 85 才渲染。几条最容易出问题的：

- 头像里是完整的头部和头发；不上下分屏。
- 字幕不把词拆成两行；最后一句完整说完、留一拍再结束。
- 人声轨和时间轴长度一致（`pace.py` 的 `ending` 行没有 `!!`）。
- 讲解段至少 30% 是真实素材，其中一半以上是动态视频；同一段素材只用一次。
- 配乐比人声低 8～10 LU，并做了人声让位。
- 卡片不贴边、不空着出现；主题标签不压头像；图表的高低和数字方向一致。
- 渲染后响度 −16～−14 LUFS，峰值 ≤ −1 dB。只说"已测量""已抽帧检查"，不说"已试听"。

## 常见问题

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

## 目录结构

```
SKILL.md                    Claude 执行的流程（一页总纲、文档地图、步骤、默认值）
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
  classify.py prep.sh asr.py cuts.py render_talk.py tmap.py   素材判断、转录、粗剪
  mixkit.py commons.py crop.cjs news_ocr.py bgm.mjs bgm_join.py 素材与配乐
  build.py make.sh fonts.py root.css cards.css editorial.css   生成 HyperFrames 工程
  motifs.py chalk.py chalk.cjs vendor/rough.cjs.js            文字卡小插画（粉笔线描 / 材质两种画法；项目可在 scenes.py 里写 art_<名字> 自己的插画）
  music_probe.py bgm_join.py bgm_mix.py                      选曲测量（手机频段、单声道兼容）、按结构换曲、整形 + 随人声让位 + 按手机外放定电平
  sfx_pack.mjs mix_preview.py finish_audio.sh                柔和音效包、离线混音测量 + 试听包、成片响度与真峰值
  safe_preview.py                                            把抖音 / 视频号的界面遮挡区画在截帧上，检查安全区
  pace.py snap.py deliver_check.sh                             检查与交付
  face.swift ocr.swift ocrdump.swift seg.swift fit_clip.py     人脸、OCR、抠像、横屏适配
  benchmark/                重新实测对标视频的脚本
templates/                  spec 模板、组件写法示例、截图配置示例
assets/sfx/                 两条 CC0 音效
local/                      （不进仓库）本机的原话记录、真实片子示例、截图
```

## 按自己的频道调整

- **换频道外观**（所有片子）：改 `scripts/editorial.css` 和 `references/design-system.md` 第 0 节。上半部分只作用于根页面（底色、头像圈、标签），`/* ==== CARDS:` 以下作用于卡片和素材窗口。
- **某一条片子的微调**：写在工程里的 `styles/look.css`（默认留空）。
- **点名的事物配本尊**：说到哪所学校、哪家公司、哪个城市，就找那个具体事物的授权画面，不用泛泛的同类镜头。
- **非画不可的专业图解**：工程里写 `scenes.py`，spec 用 `kind="scene", fn="函数名"`；每片最多一两个，用同一套颜色字体。
- **换对标对象**：用 `scripts/benchmark/` 重新实测，更新 `benchmark-xiaolin.md`。
- **记下新要求**：整理成通用规则写进 `references/requirements.md`，违反过的加进 `qa-rubric.md` 必过项，踩过的坑写进 `pitfalls.md`；原话和某条片子的具体经过放本机 `local/`，不进仓库。旧外观需要原样重出时，spec 写 `package="hud"`。

## 版本与致谢

- 修改历史见仓库的提交记录。新的要求整理成规则写进 `references/requirements.md`；原话和具体经过只留在本机的 `local/`。
- 手绘线条：[rough.js](https://roughjs.com)（MIT，`scripts/vendor/`，构建时生成、固定种子）。
- 渲染：[HyperFrames](https://hyperframes.heygen.com)（HeyGen）。转录：[mlx-whisper](https://github.com/ml-explore/mlx-examples)（Whisper large-v3-turbo）。素材：[Mixkit](https://mixkit.co)、[Wikimedia Commons](https://commons.wikimedia.org)。字体：Noto Sans SC / Noto Serif SC（[@fontsource](https://fontsource.org)，SIL OFL）。
- 本仓库未附开源许可证；第三方素材各自遵循其授权。
