---
name: talking-head-autoedit
description: 把用户本人拍的原始素材（DJI 或手机，单条口播或多段 vlog）自动剪成高质感竖屏成片，质量对标"小Lin说"。先自动判断素材类型（口播科普 / 生活 Vlog / 空镜 / 混合），再选对应打法，不套用单一风格。口播打法包括：去停顿粗剪、人声处理、按内容地图排结构与节拍、全屏口播与"全屏图解 + 角落圆形蒙版头像"的版式切换（不上下分屏）、标题卡、字压人、真实素材蒙太奇、查证后穿插权威新闻截图并高亮关键句、数据图解卡片、逐句字幕、以音乐为主的声音设计、调色，渲染前按评分表自检，最后用 HyperFrames 渲染 MP4。用户说"帮我剪这个视频""自动剪辑口播""按上次的风格剪""配音效、字幕、画面划分、蒙版头像"时使用。不负责封面（封面用 video-cover-design），也不做数字人；AI 生成的画面只作可选的概念插图（第 6.5 步），不用于真实人物、真实事件、新闻或证据。
---

# 口播自动精剪（对标小Lin说）

把一条本人竖屏口播剪成高质量短视频。规则来自多轮实剪中的要求和纠正，以及对小Lin说的逐帧实测。

## 一页总纲（每次开工先读）

标准：高端、自然、稳重说理；真人口播为主体，画面辅助理解；频道外观统一但手法按内容变化；定制来自真实素材。完整的当前规则见 [requirements.md](references/requirements.md)。

0. **频道外观统一（editorial 包，默认）**：近黑底 + 柔光、毛玻璃卡片、明亮金属感标题、唯一强调色金色、细线代替霓虹；衬线标题 + 无衬线字幕；没有左上主题标签和倒计时（v2.7.1）。不用 HUD、REC、取景框、故障条、扫描线、激光条。统一的是外观，不是每个画面都上效果：很多时候干净的真人口播就是最好的画面。

1. **三种画面状态**：本人全屏（FULL）、全屏图解 + 圆形头像（AVATAR / 四角）、无人画面（GFX）。**不上下分屏**。
2. **头像里要有完整的头部和头发**。
3. **本人每 8～15 秒回一次全屏**，每次 2～6 秒；离场最长 15 秒（图解搭建中 25 秒）。
4. **讲解段每 0.7～2 秒有一次画面变化**；节奏曲线是开头快、中段稳、结尾再加速。
5. **真实素材优先，而且要有动态视频**：每条片子的"定制"来自按内容找的真实视频（`mixkit.py`，只收可商用授权）、授权照片（`commons.py`）、权威原文截图 + 荧光笔高亮；自制图解只讲关系和数字，用到就要做到对标质量。不伪造证据，数字都查证。
6. **手法按内容挑，不固定**：同一手法不连用，强处理每片 1～2 次。
7. **口播优先**：配乐是铺底，不是宣传片（说话时比人声低约 20 dB，软的铺底、没有鼓点和升华段，开头 / 中段 / 结尾轻微变化）；音效少而轻，没有转场气流声和重击（requirements 第 19 节）。
8. **字幕干净**：白色单行、柔和阴影，忠于原话。
9. **画质底线**：没有明亮的放大模糊铺底；竖屏和横屏同一标准。
10. **留存与收藏（v2.8）**：第 0 帧就有一个焦点的钩子并点明主题、画面在动、声音就位；讲到"几个"给路线图，讲到做法加方法标签；有可迁移的方法时，结尾用结构化记忆卡（按内容选形式），停留够读、最后静止。都按内容选，不固化。
11. **排版自审（v2.8.1）**：列表编号同列、空隙一致，行与行不拥挤；可测量的排版问题由 `layout_audit.cjs` 全片（含动画过程）一次查全，不靠用户逐个指出。
12. **素材按内容定，频道调性不变（v2.11）**：点名的公司、人物、产品落到本尊（真实素材，或合成真实图标的物件），通用物件只作比喻；近黑底 + 金色每条都一样，品牌色只在品牌自己的标识上，真实照片不染色；能实拍就实拍；讲到具体节目用它本身的画面，原片插在说话间隙、带原声（v2.14）；美术风格每条片子按内容选，炭笔只是选项之一，现成素材优先，真人只画成漫画（v2.14）；照片与实拍之间交叉溶解；素材不叠压、要有跟文意的动作；证据只用真实来源，不生成能当真照片的写实人物（第 6.5 步，requirements 第 18、19 节）。
13. **验收顺序（v2.7）**：清晰度（阅读时间、主次、动态语义准确）→ 丰富度（形式按内容选，不堆动效）→ 统一性（克制、自然、高级）；每个素材回答"必要 / 优质 / 匹配"。
14. **自己当监工**：渲染前按评分表自检，必过项全过、≥ 85 分才渲染。

## 文档地图

| 文件 | 内容 | 什么时候读 |
| --- | --- | --- |
| [finish-playbook.md](references/finish-playbook.md) | 质感打法：每类画面用什么处理（相框照片、拼贴、入场与切换、美术风格、声音），按内容类型挑 | 写 spec 之前 |
| [requirements.md](references/requirements.md) | 剪辑原则（当前规则）；本机 `local/requirements-history.md` 有每轮原话和修改记录（不进仓库） | 每次开工 |
| [benchmark-xiaolin.md](references/benchmark-xiaolin.md) | 对标实测数据、细节观察目录（第 6 节）、怎么重新实测 | 排结构、挑手法之前 |
| [structure.md](references/structure.md) | 内容地图、全片骨架、6 种钩子、章内节拍、出镜规则 | 写 spec 之前 |
| [toolkit.md](references/toolkit.md) | 每种手法的用法、禁忌、时长、参数、声音；变化规则；开工选择清单 | 写 spec 时 |
| [design-system.md](references/design-system.md) | 版式坐标、字号阶梯、动效参数、图层、安全区、质感细节 | 写 spec、改样式时 |
| [captions.md](references/captions.md) | 字幕文字、断句、位置、样式 | 写 `FIX` 和检查字幕时 |
| [audio.md](references/audio.md) | 人声、配乐、音效清单与规则 | 配乐和检查声音时 |
| [materials.md](references/materials.md) | 素材四级来源、新闻截图、照片、禁止事项 | 找素材时 |
| [spec-format.md](references/spec-format.md) | spec.py 的字段 | 写 spec 时 |
| [qa-rubric.md](references/qa-rubric.md) | 必过项、100 分评分表、截帧清单、交付说明模板 | 渲染前、交付时 |
| [pitfalls.md](references/pitfalls.md) | 截帧自检清单、已知坑 | 生成和截帧时 |
| `scripts/stage.py` | v2.7 舞台场景：抠图、画框、气泡、圆环、细线粉笔人物与批注、景深与镜头 | 写 stage 卡时 |
| `scripts/art_assets.py` | v2.9 可选的概念插图：清单校验、一次批量生成（有预算上限）、人工检查门、透明提取、拆层 | 第 6.5 步 |
| `scripts/layout_audit.cjs` | v2.8.1 排版自审：真实播放器里测量遮挡、对齐、字号、孤字、安全区、层级、动画中的重叠 | 渲染前（第 9 步） |
| `scripts/trim_suggest.py` | 列出重复、口头禅、重说的句子供用户决定删不删（不改任何东西） | 第 2 步通读转录时 |
| [recipes/explainer.md](references/recipes/explainer.md) / [recipes/vlog.md](references/recipes/vlog.md) | 两种打法 | 第 0 步之后 |

**分工**：
- 脚本负责确定性的事：转录、切点、响度、人脸跟踪、截图、OCR、字体打包、生成工程、节奏统计。
- 判断要你自己做：结构、手法、版式、卡片文案、哪里放新闻、数据能不能用。
- 视觉要靠截帧去看，不能凭想象。

## 依赖

**新电脑先跑一次** `zsh $SKILL/scripts/setup.sh`（装 ffmpeg、HyperFrames skills、mlx-whisper 与模型、字体、Chromium，编译 Swift 小工具），再 `setup.sh --check` 确认 `All set.`。某台电脑的工具路径特殊时写进 `~/.config/talking-head-autoedit/env.local.sh`，不改 `env.sh`。安装说明和整体介绍见仓库的 `README.md`。

- `/hyperframes`：合成与渲染规范。先按它的规则读 `hyperframes-core`；动手写 HTML 或改脚本时还要读它的 `references/captions.md`、`overlays.md`、`sound.md`。
- `/media-use`：音效、配乐、调色；`/hyperframes-audio`：配乐包络、人声压缩。

本 skill 的脚本在 `scripts/`。`env.sh` 会自动找到这些工具：ffmpeg / ffprobe、mlx-whisper 与 large-v3-turbo 模型、fonttools 虚拟环境（`$FT_PY`）、Playwright 的 Chromium，并编译 Vision 小工具（人脸、OCR、人像分割）。缺什么就照它的提示补。

## 流程

工作目录：在用户指定的位置建一个项目文件夹，下文记作 `$P`。源素材在 SD 卡上，不要移动或删除原片（卡随时可能被拔出，`prep.sh` 生成的代理文件要保留好）。

0. **判断素材类型，选打法**：`source $SKILL/scripts/env.sh` 后 `python3 -I $SKILL/scripts/classify.py <文件或文件夹>`（不先 source 会找不到 ffprobe）。
   - `talking_head` → 打法 A（[recipes/explainer.md](references/recipes/explainer.md)）。
   - `vlog` / `broll` → 打法 B（[recipes/vlog.md](references/recipes/vlog.md)）。
   - `mixed` → 打法 A，外景段落借用打法 B。

   置信度低于 0.6 时，把判断依据告诉用户，问一句再继续。用户明确说了类型的，以用户为准。两种打法的节奏、包装、字幕、声音都不一样，不要互相套用。

1. **准备**（约 3 分钟）：`[RECIPE=vlog] [ASR_PROMPT="<专有名词>"] zsh $SKILL/scripts/prep.sh <原片 | 素材文件夹 | 多个文件> $P`
   - 多段素材按文件名（拍摄时间）排序后合并；竖屏铺满；有人物的横屏按人脸裁成 9:16；没有人物的横屏放进中间窗口，四周近黑模糊底（`fit_clip.py`）。
   - 生成代理、48k 音频、词级转录、静音表、切点、响度处理后的 `hf/assets/talk.mp4`、人脸轨迹和 `src/segs.tsv`（原片时间 / 剪后时间 / 文本）。
   - 默认去停顿：0.4 秒以下的换气不剪，更长的按分句 / 整句留 0.26～0.42 秒；口误用 spec 的 `DROPS` 单独剪。

2. **通读转录，修字幕**：按 [captions.md](references/captions.md) 列出错字、专名、口误，写进 spec 的 `FIX`。不确定的用 `asr.py` 截短片段重识别，不要猜。说错重来、拖长的语气词写进 `DROPS`（先看能量包络确认不是停顿），然后重跑 `prep.sh`。

3. **查证**：对口播里的每个事实和数字做 WebSearch，结果记进 `$P/plan.md` 的查证表。有出处的用新闻截图支撑；查不到或矛盾的，字幕照原话、卡片收敛（不放大字、不编数字），交付时逐条说明。

4. **内容地图与结构**（[structure.md](references/structure.md)）：在 `$P/plan.md` 里每句一行，标出作用、画面状态、手法、素材；定下全片骨架、钩子开法，并回答 [toolkit.md](references/toolkit.md) 第 4 节的"开工选择清单"（钩子、标题卡、强调色、强处理放哪、头像位置、收尾方式、这条片子不用哪些组件）。

5. **真实素材**（[materials.md](references/materials.md)）：
   - 照片：`python3 -I $SKILL/scripts/commons.py "<英文关键词>" <名字>`，看预览后 `--pick k`。只收 PD / CC0 / CC BY / CC BY-SA。
   - 新闻截图：写 `news_cfg.json`（参照 `templates/news_cfg_example.json`）→ `source $SKILL/scripts/env.sh; node $SKILL/scripts/crop.cjs news_cfg.json` → `"$FT_PY" -I $SKILL/scripts/news_ocr.py news_cfg.json`（去懒加载留白、OCR 定位高亮句）→ 拼接触表逐张看。

6. **写 spec**：复制 `templates/spec_template.py` 为 `$P/spec.py`，按 plan.md 和 [spec-format.md](references/spec-format.md) 写 `MODES`、`PUNCH`、`CHAPTERS`、`FIX`、`KEYWORDS`、`CARDS`、`STYLE`、`THEME`、`BGM`。所有时间用**原片秒数**。`spec_example.py` 只是一条片子的一种解法，不要照抄。

6.5. **插图资产（可选，v2.9，规则见 [requirements.md](references/requirements.md) 第 17 节）**：spec 写完、生成之前。先判断这条片子有没有适合的内容，没有就跳过。
   - 从 spec 抽出需要说明的句子，写 `$P/art_list.json`（`templates/art_list_example.json`）：每个资产对应哪句话、说明什么、属于哪种语言（`style`）、用哪个模型（`provider`，主体用 openai）、要不要拆层、要不要合成真实图标（`from` + `marks`）。默认 8～15 张，仅 MiniMax 不超过 $0.15，用 OpenAI 不超过 $0.60。
   - `python3 -I $SKILL/scripts/art_assets.py plan` 校验；`... gen` 一次批量生成。生成整个物体，不要求模型只画局部，拆层自己做。
   - `"$FT_PY" -I ... sheet` 出检查图，每张人工看一次，结论写进 `art/review.json`；只对明确错误（假字、符号、签名、错物体、语义不对）`gen --only` 重生成，不为风格微差反复烧 API。
   - `"$FT_PY" -I ... cut` 透明提取和拆层，看 `art/_cut_review.jpg`，每项写 `"名字:cut": "ok"`，`cut --approve` 后才能进片子。线稿 / 粉笔用 `luma`；炭笔或实心、深色主体用 `lift`（Vision 抠主体），局部丢失就换方法。
   - 用 stage 的 `art=` 图层放进卡片（spec-format.md）。之后照常走节奏、生成、layout audit、安全区检查。

7. **节奏自检**：`python3 -I $SKILL/scripts/pace.py`。看每分钟变化数、死区（并列出那段说的话）、人物最长离场（给出可回镜的句首）、三段节奏曲线、变化度（重复手法、占比、强处理次数、`board` 占比、推近间隔、头像位置）。改到没有超过 8 秒的死区、人物最长离场 ≤ 20 秒、变化度没有警告。Vlog 只看死区。最后的 `ending` 行（句尾停顿、人声轨与时间轴是否一致）两种打法都要没有 `!!`；有就重跑 `prep.sh`，不要在 spec 里补。

8. **生成**：`zsh $SKILL/scripts/make.sh $P`（生成工程、打包字体、调色、给配乐做人声让位），然后在 `source env.sh` 之后 `npx hyperframes check --json`，error 必须清零（没 source 时 ffprobe 不在 PATH 上，会报一堆假的音频错误）。再跑一次 `npx hyperframes check --at $(cat check_at.txt)`：在每张卡落定的时刻查对比度和遮挡（金底金字这类问题默认采样抓不到）。

9. **排版自审**（v2.8.1，必过）：`npx hyperframes preview --background` 后在 `$P` 里跑 `node $SKILL/scripts/layout_audit.cjs`（source env.sh 之后）：全片每 0.2 秒、每张卡入场 / 退出 / 舞台动作时段每 0.05 秒，测量文字遮挡与裁切、列表对齐、字号与孤字、安全区、层级、动画中的重叠和跳动。严重项（`!!`）清零才往下走，一般项（`..`）逐条复核并在 plan.md 写下判断，设计性重叠由组件语义识别、只计数。同一问题的连续采样合并成一个事件（首次时间、持续、涉及元素）；报告附三个数（首次严重事件 / 确认修复 / 未解决，见 `audit_ledger.json`）。改了样式或 spec 就重跑；改了审计规则先跑 `--selftest --at <秒>`，植入的问题必须全部被抓到。

10. **截帧自检**（含平台安全区：`"$FT_PY" -I $SKILL/scripts/safe_preview.py <截帧…> --out 安全区.jpg`，把 App 的遮挡区画在截帧上）：`source $SKILL/scripts/env.sh` 后在 `$P` 里跑 `python3 -I $SKILL/scripts/snap.py cards` 和 `snap.py transitions`。打开每一张接触表，按 [qa-rubric.md](references/qa-rubric.md) 第 C 节和 [pitfalls.md](references/pitfalls.md) 检查；有问题就改 spec 或样式，重新 `make.sh` 再截。

11. **配乐**（[audio.md](references/audio.md) 第 3 节）：
    - `source $SKILL/scripts/env.sh` 后 `npx hyperframes auth status`。未登录时，后台运行 `npx hyperframes auth login --device`，在内置浏览器打开 `https://app.heygen.com/oauth/device`，把命令打印的设备码告诉用户，由用户自己登录并批准；命令退出后再 `auth status` 确认。
    - 在 `$P` 里 `node $SKILL/scripts/bgm.mjs "<英文情绪词>"` 列出曲库候选；按 [audio.md](references/audio.md) 的"选曲方法"下载几首，`music_probe.py` 量手机频段、单声道兼容性、起伏后再选；`bgm_join.py` 按段落拼（在标题卡 `cut`、在故事开头 `dip`），`bgm_mix.py` 整形、随人声让位、按手机外放定电平，写出 `hf/assets/bgm/bed.m4a`。
    - `node $SKILL/scripts/sfx_pack.mjs`：把音效换成柔和的一套（只进项目，不进仓库）。
    - 重新 `make.sh` 后跑 `"$FT_PY" -I $SKILL/scripts/mix_preview.py`：量配乐/人声差、单声道兼容性、音效电平，并生成 `audition/` 试听包。**渲染前把试听包发给用户**，请他用自己的手机外放听（数字不能代替耳朵）。
    - 用户不要配乐就照做，并在交付里写明。不擅自用本地模型生成配乐。

12. **渲染前评分**：按 [qa-rubric.md](references/qa-rubric.md) 打分，必过项全过、总分 ≥ 85 才渲染；分数和扣分项写进 plan.md。

13. **渲染**：先 `npx hyperframes preview --background`，告诉用户可以在 Studio 里继续改；再 `npm run render -- -q delivery -o renders/<标题>_v<N>.mp4`（用工程锁定的 CLI 版本；5～6 分钟约 22 分钟，放后台跑）。渲染前先列出全部字幕组，确认没有把词拆成两行（见 pitfalls.md）。渲染输出 `<标题>_v<N>_raw.mp4`，再 `zsh $SKILL/scripts/finish_audio.sh <raw> <标题>_v<N>.mp4`：两遍 loudnorm 线性增益到 −14.5 LUFS、真峰值 −1.5 dB（视频流复制，不重渲染），它会接着跑 `deliver_check.sh`；打开 8 帧拼图看一遍。

14. **交付**：按 [qa-rubric.md](references/qa-rubric.md) 第 D 节写 `交付说明.md`，连同成片发给用户。只说"已测量""已抽帧检查"，不说"已试听""已上线"。

15. **清理（v2.7，剪辑质量优先）**：项目不能越剪越大。
    - 每个版本成片并检查通过后，列出这一版的纯中间文件，请用户确认后清掉：响度处理前的渲染、`hf/assets/talk.mp4` 生成后的 `src/talk_raw.mov`、`src/music/_mix/`、`_stem_*.wav`、`mix_preview.wav`、`_cand/` 预览图。
    - "已下载"和"可以归档"分开确认：用户只说已下载，只做上面的轻度清理（之后可能还要改字幕、音乐、画面或导出别的平台版本）。用户确认**成片已下载、验收通过、并明确表示项目可以归档**这三件事后，才提出深度清理：项目缩减为成片 + `交付说明.md` + `spec.py` / `scenes.py` / `plan.md`；旧版本、代理文件、素材、截帧、`node_modules` 列为候选。
    - 深度清理会牺牲可复现性。提议前先查原片还能不能重新拿到（SD 卡或用户给的原路径是否还在）。拿不到时，至少保留一份原片的独立备份（`src/main.mp4` + `src/audio48k.wav`），或在请求确认前写明哪些能力会永久失去：重剪、改字幕或配乐、重新渲染、导出其他平台版本。原片还在时，也说明重剪要付出的代价（重新准备、转录、重新取素材和配乐）。
    - 每次都按用户的清理规则走：重新扫描，给出精确路径和大小，用户确认后先移到隔离目录，再跑构建检查，永久删除前第二次确认。以前的确认不能复用。只清这一条片子的项目，不动原片、skill 和别的项目。

## 默认值（用户没说就按这个）

- `STYLE = dict(package="editorial")`：频道外观（v2.7.1 起没有左上主题标签和倒计时）。旧片要原样重出用 `package="hud"`。
- 真实动态素材默认放在 PIP_TR（头像右上、素材窗口居中、字幕在下，和对标竖屏一致），偶尔用 PIP_TL；PIP_BL 留给新闻截图和信息卡。
- 配乐由 `bgm_join.py` + `bgm_mix.py` 成床（说话时比人声低约 20 dB，见 requirements 第 19 节）。

- 竖屏 1080×1920、30fps；全程字幕（`captions="clean"`）；`sfx="voice-led"`；强调色：editorial 包是金色 `#F0B44C`（hud 包是 lime `#D4FF3A`），一般不按题材换。
- 开场 0～6 秒本人全屏抛钩子；第一次点题时一张标题卡（GFX）。
- 新闻截图、竖柱用 PIP_BL 或 PIP_TR；图解用 AVATAR；中等卡片用 PIP_TL / PIP_TR；PIP_BR 少用（会被抖音点赞栏挡住）。
- 版式切换放在卡片落下前 0.1～0.3 秒：不要先切过去再空等卡片（列表卡会自动在第一行出现前 0.35 秒落下）。
- spec 里写 `SPLIT` 会被自动当成 `PIP_BL`。
- 配乐淡入 1.2 秒；淡出从最后一个字前 0.5 秒开始（build.py 自动算）。
- 渲染用 `-q delivery`；文件名带版本号，旧版本保留。
- 用户没要求时不重新渲染（渲染一次约 22 分钟）。

## 样式定制

频道外观在 `scripts/editorial.css`，分两半：`/* ==== CARDS:` 以上只进根页面（底色、头像圈），以下只进章节子合成（卡片、素材窗口）。**页面级规则（html/body/#bg）绝不能进子合成**：子合成的不透明背景会盖住人像，整片只剩黑底。
某一条片子的微调写在 `$P/styles/look.css`（默认留空）；要改所有片子的默认风格，直接改 skill 里的文件，并更新 design-system.md。
文字卡讲到能画出来的概念（信息差、越来越多、变熟、钱散掉）时，给 `board` 卡加 `art=dict(kind=…)`，用 `scripts/motifs.py` 里的小插画；可复用的新插画加进 `motifs.py`。插画画法按题材选（`STYLE["art"]`：讲观点默认 `chalk` 粉笔线描；严肃新闻、产品演示、数据段用精确图表或实物，不用卡通），见 toolkit.md。

真正非画不可的专业图解（机制、数据关系）可以写在 `$P/scenes.py`，spec 里用 `kind="scene", fn="函数名"` 调用（函数签名 `fn(c, cd, api)`）；每条片子最多一两个，用频道同一套配色和字体。

## 改这个 skill

- **仓库是完整、可复现的系统**（用户 2026-11-07）：每次改进都同步更新它影响到的全部内容——脚本、`editorial.css`、本文件、`references/`、模板、`setup.sh`（新依赖、字体、编译的小工具）、`README.md`（功能、版面数字、组件、质量门槛、复现步骤）——让别人在另一个 Claude 账号上照着仓库就能达到当前效果。提交前跑 `setup.sh --check`，核对 README 和代码一致。

- 用户会持续迭代这个 skill。新的要求整理成通用规则写进 `references/requirements.md`（只写当前规则，不写某条片子的经过）；原话、时间和具体经过追加到本机的 `local/requirements-history.md`（`local/` 不进仓库）。违反过的要求同时加进 `qa-rubric.md` 的必过项。
- 仓库里的文档保持"最终版"：写规则和做法，不写某条片子里出现过的具体问题、截图或个人素材；这些放 `local/`。
- 新的手法：先在项目里做，验证好再进 build.py，并在 `toolkit.md`、`spec-format.md`、`benchmark-xiaolin.md` 第 6 节同步。
- 踩过的坑写进 `pitfalls.md`。
- 改了脚本就用最近一个项目重跑 `make.sh`、`check` 和 `pace.py`，确认生成结果一致。
