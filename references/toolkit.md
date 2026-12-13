# 手法库：按内容挑选，不固定套用
> **当前做法**：讲解段优先用真实动态视频（`clip`，见 materials.md）；文字卡和图表在 editorial 包下是新的编号行 / 结论板 / 毛笔删除线 / 面积图样式（design-system.md 第 0 节）。整体以真人口播为主，组件是辅助理解的，不要每个画面都上效果。

原则：任何一种处理（比如黑白蒙太奇）都只是一种选择，不固定成配方；同一条片子里要像对标视频一样有变化。

对标视频的风格在同一条片子里也变化很多：同一个手法很少连续出现两次，每一段的处理都服从这一段在讲什么。下面每种手法都只是候选。写 spec 时，每一段先问"这一段要观众感受到什么"（`structure.md` 第 1 节的"作用"列），再从这里挑。`examples/spec_example.py` 只是一条片子的一种解法，不是模板。

## 1. 按作用挑选（速查）

| 这一段在做什么 | 可选手法（挑一个，跟上一段不一样） |
| --- | --- |
| 钩子（开头、换章） | `behind` 字压人 · `titlecard` · `montage` 一句一镜 · `question` · FULL + `hook` 大字 · `number` 数字冲击 |
| 出处、可信度 | `news` 原文截图 + 高亮 · `cascade` 资料翻阅 · `quote` 原话引用 · `media lower=` 人物照片 + 人名条 |
| 数字 | `number` 滚动 · `stat` 大数字 + 对比条 · `stat2` 竖柱对比 · `pill` / `pill2` 角标 · `trend` 趋势 |
| 关系、机制 | `dumbbell` · `ledger` · `versus` · `grid` · `swap` · `jobs` · `board` |
| 对比 | `versus` · `stat2` · `board` 的 `kv` 行 · `swap` |
| 转折、判断、金句 | FULL + `PUNCH` · FULL 区一行大字（`board big`）· 印章 `stamp` · `question2` |
| 情绪、沉重 | `mono=True` 黑白（只在这一段）· `dip` 黑场 · 慢推照片 · 去掉音效、少放字 |
| 轻松、反差 | FULL 区弹出清单 `checks` / 印章 · 白闪 `cut="flash"`（只在揭晓那一下）· 本人表情 + 推近 |
| 总结 | `chapter`（"总结"）· `finale` 逐句大字 · `montage`（彩色或黑白） |
| Vlog 现场 | `place` · 现场空镜 · 自拍说话（见 `recipes/vlog.md`） |

## 2. 每种手法的细则

格式：**用在** / **不要用在** / **时长** / **参数与动效** / **声音** / **版式**。

### 开场与标题

**`hook` 钩子大字**
- 用在：开头 0～6 秒，本人全屏说第一句强观点时。
- 不要用在：中段（中段的大字用 `board big`）。
- 时长：2～6 秒，1～3 行，逐行在说到时出现。
- 参数：行 `{t,text}` 或 `{t,stamp}`；无底板，字在胸口以下（FULL 区）。配 `PUNCH` 推近 1.08～1.12。
- 声音：印章 impact-bass-1；文字行不出声。

**`titlecard` 标题卡**
- 用在：钩子之后第一次点题；大章节开头（全片 1～2 张）。
- 不要用在：每一章都用（会变成 PPT）；连续两张。
- 时长：2～4 秒。
- 参数：`kicker` 引题（两侧短线）、`title` 140 px 铂银金属字（关键词可 `[强调]`）、`en` 英文宽字距 .34em；`bg="media:<名字>"` 换成真实照片底（从 1.14 回落到 1.02）。标题逐字从模糊里浮起（间隔 0.06 秒），整块推近 6%。
- 声音：impact-bass-2 + whoosh-cinematic（全片最重的一下）。
- 版式：GFX，硬切进出。

**`behind` 字压人**
- 用在：冷开场、换章的钩子，而且**有关键人物的授权照片**时。
- 不要用在：没有人物的照片；同一片子第二次以上。
- 时长：3～5 秒。
- 参数：`words` 1～3 个大词；人物抠像宽 0.75～0.85、贴底，字在头顶附近被挡三到五成；背景黑白、压暗、虚化；可加 `lower` 人名条。字从 1.6 倍模糊落下（间隔 0.08 秒），整块缓慢上移 40 px。
- 声音：impact-bass-1。
- 版式：GFX。

**`question` / `question2` 问句**
- 用在：抛出这一段要回答的问题；反常识的提问。
- 不要用在：连续两段都用问句开头。
- 时长：2～4 秒。
- 参数：`question` 故障风，字号自动适配（≤ 16 字）；`question2` 引导语 + 两行问句，逐行出现。
- 声音：glitch-1（0.22）。
- 版式：FULL 区或头像版式都可以。

### 出处与证据

**`news` 新闻原文截图**
- 用在：说到一个具体事实、事件、数字，并且有权威报道时。
- 不要用在：报道和口播对不上；页面排版脏；同一篇第三次。
- 时长：4～8 秒；每个高亮句之间 ≥ 1.2 秒。
- 参数：`id`、`label`（只在旧包里显示）、`hl=[t,...]`、`facts=[(t, 标签, 值)]`；editorial 包里文章就是一张白色纸面，入场升起、由虚到实（0.9 秒），不翻转（v2.13）；平移到高亮句（0.85 秒）；荧光笔每行 0.38 秒，落在整词上。窗口高度：PIP_BL / PIP_BR 620，AVATAR / PIP_T* 400，FULL 300。
- 声音：shutter 快门（0.45）；高亮 key-press（1.8）。
- 版式：首选 PIP_BL（整带 250～1166，放大 1.1 倍）。

**`pill` / `pill2` 角标**
- 用在：叠在新闻卡上，把截图里的关键数字拎出来。
- 不要用在：单独出现（没有底下的新闻或照片）。
- 时长：跟着下面的卡，2～4 秒。
- 参数：`text, t_in` / `items=[(t,标签,值)]`；放在内容区右下，不压标题；从 1.5 倍砸下，旋转 −4°。
- 声音：impact-bass-1（0.2）；`pill2` 每项 ping。

**`cascade` 资料翻阅**
- 用在：表示"查了很多资料"；在给结论前快速过一遍证据。
- 不要用在：观众需要读清内容的时候（翻得太快看不清）。
- 时长：3～6 秒，4～8 张，每张间隔 0.5～0.8 秒。
- 参数：`items=[(t, "assets/...png", 说明)]`；新的一张从下方 240 px 飞入（0.45 秒），旧的一张变暗缩到 0.94。
- 声音：每张 click-soft（0.4）。
- 版式：GFX。

**`quote` 原话引用**
- 用在：引用某人的原话（采访、公告、发言）。
- 不要用在：原话来源查不到。
- 时长：3～6 秒。
- 参数：`text`、`who`；`src` 人物照片自动转黑白压暗，从 1.08 慢推到 1.0；大引号从 2 倍落下，文字逐字上浮。
- 声音：pop（0.18）或不出声。

**`media` 真实照片**
- 用在：说到具体的人、地方、事件、产品。
- 不要用在：图和这句话说的不是同一件事；低清、带水印。
- 时长：2～5 秒。
- 参数：`src`；可选 `lower`（人名条）、`title`/`en`（窗口中央大标题）、`credit`、`push`/`drift`、`band=(top,h)`、`mono`、`pos`。推镜四种自动轮换：推近 8% 左漂、从 1.12 拉远、推近 6% 右漂、横移 60 px；入场 0.18 秒近硬切。铺底近黑（0.2）、看不出内容。
- 声音：不出声（靠音乐）；`number` 叠在上面时由数字出声。
- 版式：GFX 或头像版式。

### 数字

**`number` 数字滚动**
- 用在：一个查证过的、足够惊人的数字，要观众记住。
- 不要用在：数字查不到出处；同一屏有别的大字。
- 时长：2～4 秒。
- 参数：`value`、`unit`、`label`、`en`、`prefix`；Inter 900 200 px 铂银渐变，每位像老虎机一样滚动，从右往左依次停（每位多 0.12 秒），单位 0.6 秒后滑入；背后暗色晕影托底。
- 声音：ping（落定时）。
- 版式：GFX（可以叠在 `media` 照片上）。

**`stat` 大数字 + 对比条**
- 用在：一个数字加上和别的东西的对比（"相当于三个爱优腾"）。
- 时长：4～8 秒。
- 参数：`num` 从 0 滚到目标（1.3 秒）；对比条依次长出，最后一条高亮。
- 声音：ping + pop。

**`stat2` 竖柱对比**
- 用在：两个量级差很多的数字（标注"非等比"）。
- 时长：3～6 秒。
- 声音：ping + impact-bass-1。

**`trend` 趋势**
- 用在：几个对象各自在涨还是在跌。
- 参数：`rows=[{t,name,dir,note}]`，箭头描线 1.1 秒。
- 声音：上涨 ping、下跌 error（很轻）。

### 关系与机制

**`dumbbell` 哑铃图**：两头重、中间细的结构；`intro` 搭建、`squeeze` 挤压、`choose` 选择三种变体。用在讲"两极分化"。一条片子最多 2～3 次（不同变体），中间要隔开别的手法。

**`ledger` 账本**：两种身份 + 两栏落位，用在"同一件事在两个人账本上是不同的东西"。

**`versus` 左右对照**：两栏逐行对比，用在 AVATAR 版式下；左右各 2～4 行。

**`grid` 百格命中**：100 格里命中几格，讲概率和确定性。

**`swap` 谁追谁**：两行年份的方向反转，讲"以前 A 追 B，现在 B 追 A"。

**`jobs` 职业格**：2×2 职业 + 价格下行线，讲"哪些工作被重新定价"。

**`board` 通用信息卡**：最灵活，也最容易用滥。行可以是文本（可删除线）、`kv` 左右对照、`checks` 清单、`stamp` 印章、`big` 大字。**全片不超过卡片总数的 25%**；能用更具体的组件时就不用 `board`。

**`art` 小插画（`motifs.py`，挂在 editorial `board` 卡上）**：文字卡讲的是一个能画出来的概念时，在卡片标题下加一条约 230～260 px 高的插画，跟着口播动。每种插画有两种画法，按这条片子的题材选（`STYLE["art"]` 定全片默认，单张卡可写 `style=`）：

| 画法 | 样子 | 什么时候用 |
| --- | --- | --- |
| `chalk`（默认） | 粉笔线描：白线 + 一种金、排线填充、略带手作的不完美；线条在说到时一笔笔画出来，小人走路是两帧手绘姿势交替 | 讲观点、认知、社会现象、商业模式、职场 |
| `solid` | 之前的材质小人：金属灰、一种金、毛玻璃、柔和阴影 | 偏产品感、偏正式的题材 |
| 不用插画 | 精确图表（`number` / `stat2` / `trend`）、实物照片、真实视频 | 严肃新闻、科技产品演示、数据密集段落 |

现有插画：
- `gap` 信息差：两边的人中间隔一块磨砂玻璃，两边的视线（光点）撞到玻璃就散掉。参数 `t`, `t_a`, `t_b`, `labels`。
- `pile` 越来越多：问题小方块（? / !）一块块落下，越落越快。`t`, `t_more`。
- `walker` 变熟了：一个金色小人走进人群，金线把他和每个人连起来。`t`, `t_link`。
- `pair`：左边 `pile`、右边 `walker`，用于两行各讲一件事的卡。`t`, `t_more`, `t_walk`, `t_link`。
- `coins` 跟钱没关系：一摞金币落下，说到"没有关系"时化成金粉散掉。`t`, `t_gone`。

**这条片子自己的插画**：口播里有新的字面意象（"扫进垃圾堆""点石成金 / 画蛇添足""全链路"），在项目的 `scenes.py` 里写 `def art_<名字>(c, art, api)`，用 `chalk.py` 的 `Sketch` 画、`draw()` 描线，spec 里照常写 `art=dict(kind="<名字>", ...)`；motifs.py 找不到的名字会去项目里找。时间参数用 `t_` 开头（或放在 art 里），`pace.py` 会把每一笔都算作画面事件。好用的再搬进 motifs.py 并补上 `solid` 画法。

规则：插画只讲这张卡的那一个意思，说到才动；同一条片子 3～6 处（定制多一点的片子可到 9 处，2026-11-06 用户认可：前提是每处都在解释一个具体概念，并和真人画面自然衔接），不连着两张卡都用；人永远是视觉重心（插画在卡片里，不单独占画面）。新片子遇到新的概念，先想能不能用已有的；要新画就在 `motifs.py` 里加一个函数，粉笔版用 `chalk.py` 的 `Sketch`（`person` / `line` / `rect` / `ellipse` / `curve` + `draw()` 描线），两种画法都写上，并在这里登记。自己画不好、或者真实画面更有说服力的（流动的人群、钱币落下、握手），直接用授权清楚的公开素材，按素材窗口的规则放、同样调色，不能像贴上去的。

所有机制图的共同规则：
- 一张图只讲一件事；跟着口播逐步搭建，每 0.7～2 秒加一个元素。
- 一张图最长 25 秒；中间可以插一次本人回镜（卡片自动让位）。
- 版式：AVATAR（内容在下半）或 PIP_TL / PIP_TR（中等高度）。

### 情绪与节奏

**`mono=True` 黑白纪实**：只给情绪段、纪实段或收尾的一段（全片 1～2 处）；之后回到彩色。不是收尾的固定做法——收尾也可以用彩色蒙太奇、逐句大字或本人推近。

**`montage` 一句一镜**：每句话一张真实画面，1～2 秒一张，推近方向交替（1.10 / 1.06，左右漂 30 px），张与张之间硬切。用在钩子后的背景交代，或总结时的情绪收束。至少 3 张；全片 1～2 组。

**`dip` 黑场**：0.6～1 秒，前半淡入、后半淡出。用在钩子和正文之间、沉重的话之后。全片 1～2 次。

**`chapter` 章节卡**：章节号 + 标题，横线展开，字逐个上浮。章节不多时（≤ 3 章）可以只用 HUD 章节名切换，不出章节卡。

**结尾：记忆锚点**（v2.4 硬规则，用户 2026-11-06："结尾需要给观众留下深刻印象……要么多画一点，把规则延展到最后"）：最后 8～10 秒是一张能记住的画，不是总结卡。
- 用这条片子自己出现过的意象拼成一个画面（前面画过的缺口、路、小人……），并让它**完成一个动作**（走进去、填满、点亮）；动作落在最后一句话上。
- 画面下只有一句 ≤ 10 字的话（两种能力 / 一个结论）和一个问题（引评论）；字单行、居中。
- 做法：GFX 版式 + `kind="scene", fn="ending"`，从 `examples/scene_ending_callback.py` 复制到项目的 scenes.py 再改；收尾的 riser 和重音也放在这里。没有插画语言的片子（严肃新闻、产品演示）用真实画面收：最后一张最能代表主题的实物画面 + 一句话。

**`finale` 结尾大字**：逐句大字，`peak_t` 那一句由 riser 推上去，最后是结尾卡（`end_lines`、`end_q` 互动问题）。

**`PUNCH` 推近**：FULL 下的强调，1.08～1.2。问句、金句、转折、结尾。相邻两次推近至少隔 8 秒，不然观众会晕。

## 3. 同一条片子里的变化规则

- **同一种卡片**：不连续用 3 次以上；任何一种卡片不超过全片卡片的 35%（`board` 25%）。
- **同一种版式**：不连续出现太久。图解段在 AVATAR 和几个角落位置之间换，回镜穿插在中间；同一章节内头像位置保持不变。
- **强处理**（黑白、字压人、标题卡、白闪、黑场、资料翻阅）：每种一条片子 1～2 次，只放在真正需要的那一段；用多了就不强了。
- **转场**：版式之间用形变（自动在故障条、干净形变之间轮换）；进出 GFX 硬切；白闪和黑场看情绪选，不要全片一种。
- **卡片入场**：生成器在 `rise` 上浮模糊、`wipe` 横向擦出、`pop` 弹出、`slide` 侧滑翻入、`drop` 落下之间轮换，相邻两张不重复。要强调某一张时写 `enter="pop"`。
- **配色**：全片一个主强调色（`THEME`），某一段可以有自己的气质（情绪段转黑白、风险段用红字），之后回到主色。
- **素材运动**：照片推镜方向和幅度交替，不要每张都一样。
- **节奏的变化**：不是每段都快。判断和情绪段故意放慢（少放字、去音效、本人推近），快慢对比才有力度。

## 4. 每条片子开工前的选择清单

写 spec 前先在 `plan.md` 里定下这几件事（每条片子答案都应该不一样）：

1. 钩子用哪一种开法（`structure.md` 第 3 节）？
2. 标题卡用粒子底还是照片底？要不要第二张？
3. 主强调色：默认 lime，还是按题材换（战争、风险用红 #FF3B2F，科技用蓝 #3AA8FF，钱用金 #F5C542）？
4. 哪一段（如果有）用黑白？哪一段用黑场？哪一处用白闪？
5. 每一章的头像放在哪个位置？
6. 收尾用什么：逐句大字、蒙太奇（彩色还是黑白）、本人推近、引用卡？
7. 哪些组件这条片子不用？（不用全部组件是正常的。）
8. 口播里点名的真实事物（学校、公司、城市、人物、产品）有哪些？每一个都要配**那个具体事物**的真实画面（例："只要清华北大"配清华二校门和北大西门匾额），不用泛泛的"校园""办公室"。
9. 哪几张文字卡讲的是能画出来的概念？配哪个 `art`（或者用什么真实素材）？

## 5. 检查

`pace.py` 的最后一节是"变化度"，会列出：
- 连续重复的手法
- 单一手法的占比
- 强处理的使用次数
- 版式切换的种类

有警告就换手法，再生成一次。人工再看一遍 `plan.md`：相邻两段如果"作用"不同但手法相同，也要换。


## v2.7 stage scenes (2026-11-07)

Use a `stage` when one idea deserves a composed picture instead of a strip inside a list card. Choose the form from the sentence's relation (requirements §13): few→many = figures added one by one; small→large = rings spreading + camera pulling back; weak→strong = size, weight and contrast; chaos→order = elements gathering into a structure; a gap between two = size / distance / result side by side, then the change that closes it. Real objects (archive photos, artworks, places) are cut out or framed and lit only when they pass the three questions; people, generic objects and relations are drawn in the light chalk line (chalk.figure, rings, arrows, brackets) -- never heavy icon silhouettes. One scene, one main motion; the camera moves on the words, not on a timer.

## v2.8 retention and saves (2026-11-07)

Golden 3 s: one focal headline at frame 0 that also names the topic, camera already settling, voice and music from the start. Mid-film: a roadmap when the speaker announces "N things", method kickers when the speaker gives a how-to, the same names everywhere. Ending: a structured takeaway the viewer would screenshot -- recap (name = action + action), or a comparison, a step list, a single line -- chosen by the content, in the channel's light line and serif voice, assembled on the last sentences and held still at the end (END_TAIL). The point is the viewer's takeaway, not the format: skip what the content does not support.


## v2.9 generated concept art (optional layer)

When a sentence names a concept, relation or metaphor that deserves visual weight (a balance, a row of replaceable people, a road, a door, a lever), use an isolated generated subject in the film's single art language, cut out and split into moving parts, as `art=` stage layers. The drawing brings weight; the motion carries the meaning, on the words (the beam tilts on "没给你的", the coin lands on "补给你"). Keep the hand-coded chalk for annotation: arrows, underlines, circles, charts. Real people, events, evidence: real material only (requirements section 17).


## v2.11 assets follow the subject, the channel look stays

Named entity = the real thing, in natural colour, or a real-material object carrying the real logo. Real footage wherever motion or texture carries the point. Generated subjects look like real objects under real light; subjective passages can use a comic character. Brand colours stay on brand marks; the ground and accent are the channel's own.

### v2.14 原片插入与切换

**`INSERTS` 原片插入（带原声）**
- 用在：讲到节目 / 事件里的一句原话、一个动作，而那段画面本身最有说服力时（"你拉黑过别人吗"、拿出马克杯）。
- 不要用在：没有授权的画面；只是氛围（那用无声实拍 `clip`）。
- 时长：2～5 秒一段，全片 3～6 段；放在说话的自然停顿后。
- 版式：`fit="cover"` 竖屏满画面（人物居中的镜头），`fit="window"` 16:9 窗口 + 深色底（宽镜头）；可加说话人标签和出处小字。
- 声音：原声 0.9，配乐自动退后 10 dB。

**照片 / 实拍之间的切换**
- 首尾相接的 `media` / `clip` 自动交叉溶解 0.45 秒，入场由虚到实；一张实拍卡里的几段素材之间溶解 0.3 秒。
- 剧照别连着放超过 3 张；中间夹一段实拍、漫画或本人回镜。

**相框照片与拼贴（v2.14）**：见 [finish-playbook.md](finish-playbook.md) 第 2 节。单张截帧 / 人物照片用 `frame="print"`；"当年 vs 现在"、"他和她"用 `scripts/footage/collage.py`。同一种别连用超过两次。
