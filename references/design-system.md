# 设计系统

画布 1080×1920，竖屏。**v2.0 起默认是 editorial 包（频道外观），下面第 0 节是它的规格；第 1 节以后的"信号账本"数码风格只在 `package="hud"` 时生效，保留给旧片。**

## 0. editorial 包（频道外观，每条片子都用）

参照：数码产品广告、苹果广告、小Lin说——干净、高级、有材质和景深；稳重、说理。统一的是外观，不是每个画面都上效果。

**色彩**：底色近黑 `#0C0C0E`～`#141416`，左上一团白色柔光、右下一团金色柔光，没有网格；文字 `#F5F5F7`，次要 `#A1A1A6`；唯一强调色金色 `#F0B44C`（亮 `#FFD58A`、暗 `#C98A22`），警示用珊瑚红 `#FF6B4A`／`#E8573F`。不用霓虹、发光条。

**字体**（v2.3）：Noto Sans SC，正文 500～600，不用 800～900（显得方正呆板）。层级：大字 92 px／600；行文 54 px／600、行高 1.3；编号 40 px／300 金色；标签 25 px／500、字距 .22em、60% 白；字幕 56 px／600。重点字是明亮的纯金 `#F7BF5A` + 手写下划线（说到时画出），不用金属渐变和扫光。Noto Serif SC 可用于少量题字（fonts.py 用到才打包）。保留原样的组件：标题卡、数字卡、对比立柱、新闻截图、照片窗口、头像圈、结尾卡。

**材质**：头像在上方（AVATAR / PIP_TL / PIP_TR）的清单卡不再套玻璃，文字直接落在暗底上；全屏时压在人身上的卡片和其他组件仍然是"有光的玻璃板"。插画两种画法：`chalk` 粉笔线描（`chalk.py`，rough.js 生成、固定种子、静态噪点滤镜）和 `solid` 材质小人，按题材选。下面是玻璃卡的规格：卡片是"有光的玻璃板"——左上一道高光、顶边 1 px 亮线、底部内阴影、两层投影（远 90 px、近 34 px）、圆角 28；`backdrop-filter` 模糊。结论板是实心金（或珊瑚红）板，顶部高光、底部压边、金色投影。删除线是毛笔笔触（SVG），不是直尺条。图表：面积渐变 + 终点白点光圈 + 极淡的网格线。立柱：金属渐变 + 顶部高光。

**版面（竖向铺开）**：头像、内容、字幕铺在约 280～1510 的高度，平台底部文字区留空。

| 版式 | 头像圆（中心、半径） | 内容区 / 素材窗口 | 字幕 top |
| --- | --- | --- | --- |
| FULL | — | 胸前 930～1226 | 1240 |
| AVATAR | (540, 470) r186 | 700～1400 | 1440 |
| PIP_TL / PIP_TR | (190 / 890, 420) r140 | 600～1320；素材窗口 620～1300 | 1360 |
| PIP_BL / PIP_BR | (182 / 898, 1430) r140 | 250～1166 | 1182 |
| GFX | — | 300～1300；素材窗口 560～1280 | 1330 |

卡片固定 900 宽（左右 90 px），不放大贴边；没有左上主题标签（v2.7.1 起取消）。

**动效**（减少"AI 感"：动作服务于这句话，而不是每张卡同一个模板）：
- 关键词按口播点亮：`[强调]` 的词先是白色，说到它的那一刻才有一道金色扫过并画出细下划线（build 从转录里找这个词的时间）。
- 清单里的勾是画出来的；对比里的数字跟着柱子一起数上去。
- 素材窗口里的标签是左对齐的纪录片式字幕：左侧一道金色短竖线，文字从遮罩里升上来。
- 全画面一层很淡的胶片颗粒（约 7%），每两三帧跳一次。
- 大字一行放下，过长时自动缩字号，不留单独一个字在第二行。
- 卡片入场：小角度（7°）浮起、侧转或直接淡入放大，在 6 种之间轮换，0.6～0.8 秒；停留时缓慢推近并轻转 2～3°；离场缩小、模糊、淡出。
- 行：淡入上浮 26 px + 去模糊，0.7 秒。标签胶囊：回弹弹入。
- 大字：逐字从下方翻起（rotationX −50°）形成波浪，随后一道光泽扫过。
- 结论行（v2.3）：浅色正文淡入上移（springSoft），金色箭头一笔画出，`[重点词]` 被手绘圈住；不再砸下、震卡、扩散光环，音效改轻点击。
- 删除线：一笔笔迹（主线 + 一道更淡的第二笔）从字中间划过，被划掉的字从左到右退成灰色残影。
- 大字（v2.3）：逐字淡入上移，不再 3D 翻起、不再扫光。
- 切换：人像窗口形变 0.62 秒；进出无人画面硬切；不用故障条和扫描线。

### v2.6 平台安全区（2026-11-06）

- 画幅 1080×1920 铺满；**图形层**（字、卡片、插画、圆形头像、标签、署名、动效）在 `SAFE = x 150..930, y 300..1440`（build.py 顶部），人物和背景素材照样铺满。任何 App 的铺满裁切只会裁到人物和背景。
- 圆形头像：AVATAR (540, 488, 178)；PIP_TL (272, 476, 118)；PIP_TR (808, 476, 118)；PIP_BL (272, 1336, 106)；PIP_BR (808, 1336, 106)（右侧按钮列附近，少用）。
- 字幕：FULL 1240、AVATAR 1370、PIP_TL/TR 1330、PIP_BL/BR 1158、GFX 1330；超出安全宽度时字号按需略小（下限 44 px），不折行。
- 卡片 `CARD_W = 760`，区域整体左移 10 px；内容区：AVATAR 700..1340、PIP_TL/TR 620..1240、PIP_BL/BR 300..1146。钩子大字和问句用安全区全宽 770；标题卡 780。标签 `#tag` 在 (150, 300)，只在 FULL、PIP_TR 显示。署名、素材标签从 x 150 起。结尾画面整体 0.82 倍。
- 检查：`safe_preview.py` 截帧叠加；必要时按用户截图的 App 尺寸模拟"铺满"裁切再看一遍。

### v2.4 版面规则（2026-11-06）

- **对齐**（默认）：有编号列表的卡左对齐；没有编号列表的卡整卡居中（`ebc`，标题两侧细线）；问句、引导语、结尾字在画面中轴线。长句、新闻式、数据图表可在 spec 写 `align="left"`。
- **材质**：一张卡里只有一种语言。手绘（粉笔线、笔画的箭头 / 圈 / 勾）为主；不再用光泽胶囊、立体角标、金色徽章。
- **大字**：钩子、问句、结尾字由 `fit_text` 默认单行缩字号，可读下限 60 / 64 px；低于下限就在词边界折成均衡两行（每行 ≥ 3 字）。打勾清单默认一行，< 34 px 时均衡两行。正文 `text-wrap:balance`。
- **新闻卡的关键事实**：截图下方一行（标签小字 + 值，竖细线分隔，数字金色），窗口让出 110 px。
- **结尾**：GFX 粉笔画记忆锚点（`templates/scene_ending_callback.py`），字单行居中，问题下方一道画出来的细线。

## 1. hud 包：色彩与字体

- **底色**：#0B0C0F / #101216，60 px 网格线（透明度 3.5%），左上角带一团 lime 微光。
- **强调色**：信号绿 `#D4FF3A`（正向、关键词）；警示红 `#FF5A3C`（下降、成本、否定）；纸白 `#F5F3EE`；灰 `#8D939B`（标签）。
- **中文**：Noto Sans SC 500/600/700/800/900（OFL 授权）。由 `fonts.py` 从 HyperFrames 字体缓存里只打包用到的字。
- **数字**：Inter 900。
- **标签**：JetBrains Mono 大写，字距 .14～.2em。

## 版式（camera window = 对 `#camWin` 的 clip-path，再对 `#cam` 做变换）

**原则：不上下分屏**。要大面积展示素材时，让图解和素材占满整屏，人物缩进一个圆形头像，放在合适的角落。

| 版式 | 圆形头像（圆心 x, y, 半径） | 内容区 | 字幕 top | 适合放什么 |
| --- | --- | --- | --- | --- |
| FULL | — 人物满屏，四角取景框，底部渐变压暗 | 底边对齐 1226，最高不超过 930（不挡嘴） | 1240 | 口播、短卡片、金句 |
| AVATAR | 顶部居中 (540, 382, 196) | 622～1226 居中 | 1258 | 图解（哑铃、账本、对照表） |
| PIP_BL | 左下角 (182, 1430, 140) | **250～1166 整带**居中，卡片放大 1.1 倍 | 1182 | 新闻截图、大数字、竖柱对比，首选 |
| PIP_TL / PIP_TR | 左上 (186, 408, 140) / 右上 (894, 408, 140) | 592～1226 居中 | 1258 | 中等高度的卡片（趋势、职业格） |
| PIP_BR | 右下 (898, 1430, 140) | 同 PIP_BL | 1182 | 少用：会被抖音右侧的点赞栏遮住 |
| GFX | 不放人，与前后画面硬切 | 250～1226 居中；媒体窗口 500～1180 | 1258 | 标题卡、真实照片和素材、大数字 |

- **头像取景**：缩放 = 0.42 × 半径 / 196；头部中心取脸中心上移 0.22 个脸高，保证整个头部和头发都在圆内。稳态下做位置钳制，不能露黑边。
- **头像装饰**：亮绿色圆环、旋转虚线环、"LIVE · 讲解中"标签，都跟着圆走；从一个圆切到另一个圆时，整套装饰随镜头窗口滑过去。

- 版式切换用 0.62 秒 power3.inOut，clip-path 和镜头位置一起插值；同时出 6 条 3～14 px 的细 lime 色故障条（difference 混合，不透明度 0.8），加 whoosh 或数字划过声。
- **FULL**：在跳剪点交替使用 1.0 / 1.065 的缩放来掩盖跳剪（两次切换至少间隔 2.4 秒）；每段内部 7 秒缓慢推近 2.2%，让画面不发死。`PUNCH` 用于强调句的推近（1.08～1.2），推近期间同样缓慢推进。
- **蒙版头像**：必须放进整个头部和头发（见用户纠正）。在稳态下对窗口做镜头位置钳制，不能露出黑边。

## 卡片（毛玻璃）

- **外观**：渐变深色底，1 px 白边（透明度 10%），四角 lime 角标，圆角 22。入场时有一条扫描线扫过。
- **入场**：opacity / y 46 / scale .965 / blur 12 → 0，0.7 秒 expo.out。
- **出场**：y −26 / blur 10，0.32 秒。
- **标签**：比卡片晚 0.12 秒从左侧滑入。
- **每行出现**：clip-path 从左向右擦出，0.6 秒 expo.out；大字逐字上浮。
- **尺寸**：
  - FULL 区卡片用紧凑尺寸（`.fz`）：最多 2 行文字，或 1 行清单加 1 个印章。
  - AVATAR 和 PIP_TL / PIP_TR 用 `.az` 紧凑样式；PIP_BL / PIP_BR 用 `.pz`，并整体放大 1.1 倍。
- **静态卡片超过约 8 秒就会显得没生气**：内容要分几步出现；FULL 区的长段落拆成两张卡。

## 新闻卡

- **结构**：卡片里嵌 880 宽的截图窗口（窗口高度：PIP_BL / PIP_BR 为 620，AVATAR / PIP_T* 为 400，FULL 为 300），顶部一条信息栏：来源、日期、绿色"原文截图"标签。
- **动画**：入场时 rotationX 22→0；平移到高亮句；荧光笔动画（scaleX 0→1，multiply 混合，lime 55%）。没有高亮句时只轻微漂移 36 px，不要把标题移出画面。
- 可以叠加数据角标（`pill` / `pill2`），放在卡片右下区域，不能盖住标题。

## 字幕（完整规范见 `captions.md`）

- 每组 ≤ 13 字，在标点处断开。数字里的小数点不能当成断句点。
- 一句太长要拆时，优先在"的/了/是/就…"之后或"那/但/可/所…"之前断开。
- **样式**：Noto Sans SC 800，60 px，白色加多层阴影；关键词用 lime 色。
- **动画**：入场 0.16 秒上浮去模糊；含关键词的字幕组用 0.22 秒 back.out，从 1.06 回弹到 1。出场在内部 `.ct` 上做硬切（不能对 .clip 动 visibility）。

## 音效

完整的电平、映射表和使用规则见 `audio.md`。要点：默认 `music-led`，卡片入场不出声；同类音效轮换；每个 `<audio>` 都写 data-duration。

## 调色

用 media-treatment 的 Natural Portrait：skin-soft 0.58，高光 −0.14，阴影 +0.07，对比 +0.05，暗角 0.03。适合窗边逆光的场景；换了拍摄环境要先运行 `--analyze` 再调。

## 对标后新增的组件（2026-11）

- **标题卡 `titlecard`**：
  - 版式：深色径向底，80 颗缓慢上浮的光点，正中一团亮绿色光晕（也可以换成 `bg="media:<名字>"` 的真实照片，画面从放大状态慢慢回落）。
  - 文字：小字引题两侧各一道亮绿色短线；大标题 140px，铂银金属渐变，字间距 .12em，关键词可以用亮绿色渐变；下面一行英文，字间距 .34em。
  - 动画：标题逐字从模糊里浮起，间隔 0.06 秒；引题横向收拢；整块文字在画面上停留期间推近 6%。
  - 音效：低频冲击，配一段电影感 whoosh。
- **媒体窗口 `media`**：
  - 真实照片放在当前版式的窗口里，窗口外铺同一张图，模糊处理后亮度压到 0.28。这张铺底图在生成时用 PIL 预先做好，不对媒体用 CSS 滤镜。
  - 照片在画面上停留期间推近 8% 并横向漂移 24px，入场只有 0.18 秒的硬切感。
  - 可选：人名条（英文名 / 中文名 / 身份，左侧一道亮绿色竖线）、窗口中央的大标题、右下角自动生成的来源标注。
- **数字 `number`**：Inter 900，200px，铂银渐变；每一位数字像老虎机一样滚动停住，从右往左依次落定，带运动模糊；单位用亮绿色；背后加暗色晕影托底，叠在亮照片上也看得清。
- **卡片的景深**：退场改为缩小到 0.93、模糊 12px、淡出；卡片在画面上停留超过 2.2 秒时缓慢推近 2.2%。


## 字号阶梯（1080 宽画布）

字号只从这张表里取，不在项目里随手写新的数值。手机上 1080 画布约缩到 390 pt 宽，所以 30 px 以下的字只能当标签用。

| 层级 | 字号 / 字重 | 用在 |
| --- | --- | --- |
| 巨字 | 140～200 px / 900 | 标题卡主标题（140）、数字滚动（200）、`stat` 大数（170） |
| 大字 | 84～104 px / 900 | 钩子大字、结尾逐句大字、`board big`（96） |
| 卡片标题 | 52～76 px / 800～900 | 问句、卡片里的主句、竖柱数值 |
| 正文行 | 40～52 px / 800～900 | 清单、对照、账本 |
| 次要行 | 30～38 px / 500～700 | 说明、副标题、新闻顶栏 |
| 标签 | 19～28 px / 700～800，字距 .08～.2em | 卡片标签、HUD、来源、角标说明 |
| 字幕 | 56 px / 700（clean） | 见 `captions.md` |

- 一屏最多三个层级同时出现。
- 卡片里的字永远比字幕短：卡片标题 ≤ 10 字，正文行 ≤ 14 字。
- 数字一律 Inter 900，带 `white-space:nowrap`；中文数字单位用 Noto Sans SC。

## 动效参数（统一的"手感"）

| 动作 | 时长 | 缓动 | 说明 |
| --- | --- | --- | --- |
| 版式切换（形变） | 0.62 秒 | power3.inOut | clip-path 与镜头位置一起插值 |
| 卡片入场 | 0.7～0.9 秒 | editorial：`springSoft`（弹簧，阻尼比 0.75，约 3% 过冲）；`settle` 用 `springFirm`（临界阻尼） | 轮换，见 toolkit.md |
| 卡片退场 | 0.4 秒 | power2.in | 缩到 0.93、模糊 12 px、淡出 |
| 卡片停留 | 全程 | sine.inOut | 停留 > 2.2 秒时缓慢推近 2.2% |
| 行出现 | 0.5～0.6 秒 | expo.out | clip-path 从左擦出；大字逐字上浮，间隔 0.028～0.06 秒 |
| 印章 / 角标 | 0.32～0.35 秒 | power4.out | 从 1.5～1.7 倍砸下，旋转 −4～−6° |
| 结论条落下 | 0.6 秒 | `springPunch`（阻尼比 0.5，一次真实过冲） | 从 1.32 倍落下 + 光圈扩散 + 卡片轻震 |
| 关键词点亮 | 0.55 秒擦出 + 0.9 秒扫光 | power3.out / power1.inOut | 羽化边缘的金色擦过（说到这个词时），随后一道亮光扫过，下划线 0.6 秒 expo.out 画出 |
| 删除（擦掉） | 0.5 秒 | power2.inOut | 笔刷从中线穿过，原字同步从左到右退成灰色残影 |
| 数字滚动 | 1.1～1.3 秒 | expo.out | 逐位落定，每位多 0.12 秒 |
| 照片推镜 | 整段 | none（线性） | 推近 6～12% 或横移 24～60 px |
| 硬切 | 0 | — | 进出 GFX、蒙太奇张与张之间 |
| 白闪 | 0.22 秒 | power2.out | 从 85% 白淡出；只在进出 GFX 的揭晓点 |
| 黑场 | 转场 0.5 秒（0.18 进 + 0.32 出）；`dip` 卡 0.6～1 秒 | power2.in / out | 前半淡入、后半淡出 |

- 弹簧缓动（Remotion 的 `spring()` 做法）：`springSoft` / `springFirm` / `springPunch` 由 build.py 在每个合成里注册，是预先采样的查表函数，可逐帧定位。新组件优先用它们，不用 `back.out` 的卡通回弹。
- 渐变字（`background-clip:text`）不能继承 `text-shadow`（阴影会盖在渐变上面，字发灰发暗），阴影改用 `filter: drop-shadow()`。
- 入场快（≤ 0.9 秒），退场更快（≤ 0.4 秒）；停留期间一直有缓慢运动。
- 运动模糊用 `filter: blur()` 在入场的头 0.1～0.3 秒模拟，不对排版属性（letterSpacing、width）做补间。
- 同一时刻最多两个元素在做大幅运动，其他元素保持静止或只做缓推。

## 图层顺序（轨道）

主合成 `index.html`：

| 轨道 | 内容 |
| --- | --- |
| 1 | 口播画面 `#talk` |
| 10+ | 各章节子合成（卡片），每章一条 |
| 20 | 字幕子合成（内部字幕在 0 号轨） |
| 30～41 | 音效（按时间分配到 12 条轨，避免重叠） |
| 40 | 配乐 |

章节子合成内部：卡片和 GFX 整屏组件在 6 号轨，叠在新闻上的角标 `pill` 在 5 号轨，黑场 `dip` 在 7 号轨。

视觉上从下到上：底色网格 → 头像装饰 → 口播窗口 → 卡片 / GFX 组件 → 转场闪光层 `#flash` → HUD → 字幕。

## 安全区

- 顶部 0～168 px：平台状态栏和搜索栏，不放内容。
- 底部 1330～1920 px：平台标题、按钮和评论入口，只放头像（PIP_BL 的圆在 1290～1570，下半部分会被标题压住一点，可以接受）和装饰，不放文字信息。
- 右侧 x > 940：抖音点赞栏，不放关键信息；PIP_BR 少用。
- 左右各留 90 px 边距：卡片宽 900，居中。

## 质感细节

- 底色不是纯黑：#0B0C0F / #101216 + 60 px 网格（3.5%）+ 左上 lime 微光。
- 卡片的边是 1 px 白色 10% 透明，不是粗描边；四角 lime 角标只在卡片上用，不用在照片上。
- 照片窗口外的铺底近黑、看不出内容；不用明亮的模糊铺底。
- 金属字（铂银渐变）只给标题卡和大数字；正文永远是纯色。
- 强调色在一屏里只出现在 1～2 处；整屏都是 lime 就没有强调了。


## v2.7 (2026-11-07): two voices, a living ground, scenes in depth

- **Type**: statements (hooks, questions, conclusions, finale) in Noto Serif SC 800–900; captions, labels and body in Noto Sans SC 500–600. A headline block over the presenter ends ≥ 100 px above the caption line.
- **Headline layouts**: punch (gold bar draws in above), setup (spaced sans set-up line, serif punch line), pair (two serif lines, gold hairline between), rule (left-aligned on a gold vertical rule that draws down; last line one size up). Key words get a pen underline when spoken.
- **Ground** (root, editorial): two warm light pools drifting (9 s / 11 s cycles), dust at three depths rising slowly (≤ 22 % opacity), a vignette. Never a flat black slab behind graphics.
- **Depth hand-off**: back-to-back cards in the same layout -- the old one shrinks to 84 %, blurs 14 px and sinks while the next comes into focus from 107 %.
- **Camera beats**: a card hold longer than 3.6 s without a new element gets a slow 3.5 % push with a small drift on the zone, near the middle of the hold.
- **Stage material**: cutouts with floor shadow and warm rim light; prints with a 12 px paper border; gilt frames with a picture light; glass bubbles with rim and gloss; silhouettes with a vertical light-to-mid gradient, rim glow and floor shadow; gold only for the subject or the key object.
- **Caption air (all cards, v2.7)**: every content zone ends ≥ 70 px above its caption line (AVATAR zone 700–1300, PIP_TL/TR 620–1240, PIP_BL/BR 300–1080, GFX 300–1240); headlines and stage text keep 100 px.
- **List lines never break**: each list row is sized to fit its line (54 px, 62 px on sparse cards, floor 44 px; past that the build asks for fewer words).
- **People**: chalk.figure in the light line (adult / child / strong; arms hang / hold / flex); props are drawn into the hand; crowds are laid out in even, staggered rows (nothing overlapping), arriving in waves (`drop`).


## v2.7.1 (2026-11-07): portrait geometry, no topic tag

- No top-left topic tag / countdown anywhere (removed at the user's request).
- Portrait circles: AVATAR (540, 472, r172), PIP_TL/TR (272 / 808, 432, r112), PIP_BL/BR (272 / 808, 1340, r100).
- Every content zone and caption line is derived from the portrait in build.py (`RING` 12, `CLEAR` 70, `CAP_H` 72): AVATAR 726–1300 (caption 1370), PIP_TL/TR 626–1260 (caption 1330), PIP_BL/BR 300–1012 (caption 1082, portrait from 1228), GFX 300–1260. Stages, footage bands and the news screenshot use the same zones, so changing a circle moves everything with it.

## v2.8.1 文字排版：对齐、留白、字号（2026-11-07）

- **列表是一个整体居中的块，块内左对齐**：编号 / 符号列宽固定（行动清单的 1/2/3 宽 46 px、右对齐；路线图 ①②③ 宽 1.1 em、居中），编号后空隙固定（18 px / 16 px），文字起点同列；= / + 符号在名称下方的同一列（缩进 64 px）。同类列表全片一致。
- **留白**：标题行与行 26 px（给关键词下划线留位置）；setup 小字到大字 20 px；行动清单项目之间 30 px、名称到说明 22 px、升华句之间 22 px；FULL 上的问句卡和钩子一样离字幕 100 px。
- **字号下限 28 px**（1080 宽）：板卡眉题 28 px、舞台标签 30 px、新闻事实标签 28 px、标题卡英文 30 px。放不下就删字，不缩字。
- **层级**：舞台标题 64–70 px（明显大于字幕的约 57 px）；结论行（stamp）62 px 衬线；竖排路线图名称 64 px、编号 48 px。
- **一行不算列表**：只有一行文字的卡不加 "01"。
- **路线图**：一行放得下（安全宽度 760 px 内）就横排，放不下自动竖排成整体居中的块；"文末 · 一张 xx 清单"放在路线图下面、名称全部出现后再出现。
- **插画与文字留白 ≥ 14 px**；标签贴着的画如果要动，标签所在的图层就不能单独移动（舞台文字在屏幕空间，不跟画走）。
- 这些都由 `layout_audit.cjs` 在真实播放器里测量（见 requirements §16、qa-rubric A42–A45）。
