# spec.py 写法

`$P/spec.py` 是一个纯 Python 模块。所有时间都填**原片秒数**（看 `src/segs.tsv` 第 2 列），`build.py` 会用 `tmap.m()` 自动换算成剪后时间。新片从 `templates/spec_template.py` 开始写；完整示例见 `examples/spec_example.py`（虚构内容，演示每种组件的写法）。

富文本标记：`[绿色强调]`、`{红色强调}`。

## 全局表

- `MODES = [(t, "FULL"|"AVATAR"|"PIP_BL"|"PIP_TL"|"PIP_TR"|"PIP_BR"|"GFX"), ...]`。`GFX` 表示不放人，用于标题卡、真实素材和大数字；进出 GFX 一律硬切，不做形变过渡，也不出故障条。：版式时间线，每次切换在 t 时刻开始，过渡 0.62 秒。切点放在句子之间，比对应卡片早约 0.15 秒。
  - **不要用 `SPLIT`**（上下分屏已经弃用）。写了会被当成 `PIP_BL`。
  - **转场可以逐个指定**：`(t, "GFX", "flash")`，可选值有 `"hard"`、`"flash"`、`"dip"`、`"glitch"`、`"clean"`。不指定时，生成器会在故障条、干净形变、硬切之间自动轮换。
  - **人物回镜**：在图解、头像段中间插入 `(t, "FULL"), (t+2.5～4, 原版式)`，选在过渡句或判断句的句首。横跨这段时间的卡片会自动淡出让位，人物回到图解后卡片再回来，不用手动拆卡片。正在搭建的关键图解动画，不要被回镜挡住。
  - 一条 5～6 分钟的片子：
    - 图解段落用 AVATAR，3～5 段。
    - 新闻和大数字用 PIP_BL。
    - 中等卡片用 PIP_TL / PIP_TR。
    - 其余是 FULL。
- `PUNCH = [(t, scale, t_end|None)]`：FULL 版式下的强调推近，用在问句、金句、结尾。
- `CHAPTERS = [(id, t, "01", "标题"[, "English"])]`：每章生成一个子合成 `compositions/<id>.html`，HUD 左上角显示章节名。
- `FIX = [(识别文本, 正确文本)]`：按顺序做子串替换，先长后短。
- `DROPS = [(src_a, src_b, "原因")]`（可选）：要剪掉的口误（说错重来、重复、拖长的语气词），原片秒。改完要重跑 `prep.sh`（会重新切人声、人脸轨迹）和 `bgm_join.py`。`cuts.py` 把边界吸到两字之间最安静处；区间里大部分是静音的会被跳过并提示（那是 Whisper 把停顿算进了字里，不是口误）。被剪掉的词不进字幕。
- `KEYWORDS`：字幕里要标成 lime 色的词，只放真正的核心词（约 20 个以内）。

## CARDS：每张卡一个 dict

公共字段：
- `ch`：所属章节 id
- `kind`：卡片类型
- `t0` / `t1`：卡片在画面上的起止时间

卡片的位置按 `t0` 时刻的版式自动决定。**卡片的 `t0` 到 `t1` 必须完整落在一种版式里**；同一个区域里前后两张卡不能重叠，前一张的 `t1` 要小于等于后一张的 `t0`。

| kind | 用途 | 字段 |
| --- | --- | --- |
| `hook` | 开头大字（无底板） | `rows=[{t,text} / {t,stamp}]` |
| （所有卡片） | 可选 `enter`：`"rise"`、`"wipe"`、`"pop"`、`"slide"`、`"drop"`，指定入场方式；不指定时自动轮换，相邻两张不重复 | |
| `board` | 通用信息卡 | `label`, `rows`。每行可以是：`{t,text[,strike=t]}` 文本（可带删除线）、`{t,kv=(左,右)}` 左右对照、`{checks=[(t,文字)...]}` 打勾清单（v2.4：默认同一行居中、画出来的勾；一行会小于 34 px 时均衡两行；2～4 项、每项 ≤ 6 字）。`board` 可写 `align="left"|"center"` 覆盖默认对齐（默认：有编号列表左对齐，否则居中）、`{t,stamp}` 印章、`{t,big}` 大字。可选 `art=dict(kind=gap|pile|walker|pair|coins, t=…, …[, style=chalk|solid])`：卡片标题下的小插画（参数见 toolkit.md；不写 `style` 时用 `STYLE["art"]`，默认 `chalk`）。`stamp` 是结论行：浅色正文 + 画出来的箭头，`[词]` 会被手绘圈住，`{词}` 是警示（珊瑚红圈 + ✕）|
| `news` | 新闻截图卡 | `id`（对应 news.json）, `label`, `hl=[t,...]`（第 i 个时间对应第 i 句高亮）；可选 `facts=[(t, 标签, 值)]`：截图下方一行居中的关键事实（2～4 项，值里可用 `[数字]` 标金） |
| `pill` / `pill2` | 旧的数据角标 | **频道外观下不用**（v2.4：漂浮在截图上的小框像临时插进去的）；数字写进 `news` 的 `facts` |
| `stat` | 大数字滚动 + 对比条 | `label,tag,num,suf,t_num,bars={t,label,mult}` |
| `stat2` | 两根竖柱对比（示意，标注"非等比"） | `label, a=(标签,值,t), b=(标签,值,t)`；**`heights=(a%, b%)` 必须和数字的大小方向一致**（默认 (100, 22) 是"b 远小于 a"；b 更大时写如 (12, 100)） |
| `trend` | 折线趋势行 | `label, rows=[{t,name,dir:"up"/"down",note}]` |
| `question` / `question2` | 故障风问句 / 引导语 + 两行问句 | `text` / `lead=(t,s), q=[(t,s)]` |
| `chapter` | 章节卡 | `num,title` |
| `dumbbell` | 两头重、中间细的结构图 | `variant`: `intro`（加 `left_items/right_items/grow_t/thin_t`）、`squeeze`（加 `tags/left_push/right_push`）、`choose`（加 `left_items/right_items/ok_t/mid_t/left_t`） |
| `ledger` | 账本：两种身份 + 两栏落位 | `up_t,down_t,book_t,skill_t,traffic_t`；可选 `label`, `up=(左,右)`, `down=(左,右)`, `title`, `cols=(左栏,右栏)`, `tokens=(落入左栏,落入右栏)` |
| `grid` | 100 格命中示意 | `t_one,t_five,t_ok`；可选 `label`, `texts=(引导语HTML, 命中1, 命中5, 印章)` |
| `swap` | "谁追谁"方向反转 | `rows=[(t,年份,主体,对象,说明)]×2`；可选 `label` |
| `jobs` | 2×2 职业格 + 价格下行线 | `items=[(t,名称)], t_head, t_foot`；可选 `label`, `head`, `unit`, `foot=(左,右富文本)` |
| `versus` | 左右两栏对照（AVATAR 版式下） | `left/right=[(t,s)], right_t, left_foot/right_foot=(t,s)`；可选 `label`, `heads=((左标题,左副标),(右标题,右副标))` |
| `titlecard` | 章节或主题标题卡（放在 GFX 段） | `kicker`, `title`（可以用 [强调]）, `en`；可选 `bg="media:<名字>"` |
| `media` | 真实照片放进媒体窗口；多张照片按词切换时写 `items=[(原片秒, 名字[, 取景])]` 加 `label`/`label_t`（纪录片式字幕，和 `clip` 一样） | `src`（`hf/assets/media` 里的文件名，不带扩展名）；可选 `lower=(中文名,英文名,身份)`, `title`, `en`, `credit`, `push`, `drift`, `band=(top,h)`, `mono`（黑白纪实）, `pos`（取景位置，竖构图照片默认 "50% 22%"） |
| `number` | 大数字滚动 | `value`（如 "78"）, `unit`, `label`, `en`；可选 `prefix`, `t_in` |
| `behind` | 冷开场 / 钩子：巨大关键词压在人物后面（人物抠像缩小放在底部，背景转黑白） | `src`, `words`（列表，可以用 [强调]）；可选 `lower`, `person`（人物宽度占比，默认 0.8）, `pos`, `mono` |
| `montage` | 一句话一个镜头的真实素材蒙太奇 | `t0`, `t1`, `items=[(t, src[, credit[, pos]])]`；可选 `band`, `mono` |
| `cascade` | 资料快速翻阅（真实截图快速叠放） | `t0`, `t1`, `items=[(t, "assets/...png"[, 说明])]` |
| `dip` | 淡入黑场，段落之间的停顿 | `t0`, `t1`（总长 0.6～1 秒） |
| `place` | Vlog 地点标签 | `place`；可选 `en`, `time` |
| `quote` | 原话引用卡 | `text`, `who`；可选 `src`（人物照片，自动转黑白并压暗） |
| `clip` | 真实动态视频放进素材窗口（v2.0） | `src` + `start`，或 `items=[(t, 名字, 起始秒[, 取景])]` 按话切换；可选 `label`（窗口下部的字，可用 [强调]）、`label_t`（标签出现的时间）、`rate`（0.9 稍慢）、`band=(top,h)`、`credit=False` |
| `scene` | 项目自己写的专业图解（极少用） | `fn`（`$P/scenes.py` 里的函数名，签名 `fn(c, cd, api)`），其余字段自定；写 `beats=[(t, "说明"), ...]` 让 pace.py 数到场景里的动作。`api` 提供 `wrap_card`、`rich_kw`、`m`、`sfx` 等 |
| `finale` | 结尾逐句大字 + 结尾卡（v2.4：结尾卡只适合没有插画语言的片子；用了插画的片子结尾用 `scene` 做记忆锚点，见 `examples/scene_ending_callback.py`） （`t1` 写 9999 表示到片尾，build 会截到片长） | `rows=[(t,s)], t_end`；可选 `peak_t`（riser 推到的那一句，默认第 2 句）, `end_lines`, `end_q` |

可选字段不写时会用旧版默认文案，只是为了让旧 spec 还能原样生成。**新片必须按自己的内容填写**。`dumbbell` 也可以传 `label`、`ok_text`。

卡片位置由分区决定，不写坐标：
- FULL 区：底边对齐到 1226，最高不超过 930。
- PIP_BL / PIP_BR：在 250～1166 之间居中，放大 1.1 倍；新闻截图窗口高 620。
- AVATAR、PIP_TL / PIP_TR：在约 600～1226 之间居中；新闻截图窗口高 400。
- 数据角标（pill / pill2）自动放在当前内容区的右下部分。

内容太高就会越界，要拆卡或用更紧凑的行。

## 节奏经验

- 以 5～6 分钟口播为准：约 35～40 张卡，平均每 8～10 秒一个视觉变化，每 2～4 秒有一次小动作（逐行出现或高亮）。
- 一张卡对应一句话的核心意思；字幕已经有的整句话，卡片只放关键词或数字，不要把字幕再抄一遍。
- 数字卡只用查证过的数字。查不到出处的，只写方向（"大幅下滑 / 快速增长"）。

## 风格与声音开关

v2.0 默认：

```python
STYLE = dict(preset="explainer", captions="clean", sfx="voice-led", cut="hard", package="editorial")
BGM = dict(src="assets/bgm/track.mp3", volume=0.42, start=0, carve=0.8)   # volume 按曲子响度算，见 audio.md
```

- `package`：`"editorial"`（频道外观，默认）或 `"hud"`（旧的数码外观，只为旧片原样重出）。editorial 下强调色默认金色，`THEME` 一般不写。
- `tag`：v2.7.1 起停用（用户 2026-11-07 要求删掉左上主题标签和倒计时），写了也会被忽略。

以下是旧版说明：

```python
STYLE = dict(preset="explainer", captions="clean", sfx="music-led", cut="hard")
# preset: "explainer" | "vlog"（vlog 隐藏数据 HUD）；captions: "clean" | "keyword" | "vlog"（关键词黄色并放大）
# cut: "hard" | "flash"（进出 GFX 时白闪一下）
THEME = dict(accent="#D4FF3A")   # 按题材换强调色：战争、风险用红 #FF3B2F，科技用蓝 #3AA8FF，钱用金 #F5C542   # 默认值。captions 可改为 "keyword"（关键词上色）；sfx 可改为 "dense"（每张卡都出声，旧风格）
BGM = dict(src="assets/bgm/track.mp3", volume=0.12, start=0)   # 配乐，必须有；start 用来跳过乐曲开头的弱起部分
```

## 节奏目标（pace.py 检查）

| 指标 | 口播打法 | Vlog |
| --- | --- | --- |
| 死区：全屏口播 | 不超过 6 秒没有新事件（推近、卡片行都算） | 同左 |
| 死区：图解 / 头像 / GFX | 不超过 2.5 秒，最多容忍 8 秒 | 不超过 4 秒 |
| 人物离开全屏的最长时间 | 不超过 15 秒；图解正在搭建时可以放宽到 25 秒 | 不适用 |
| 事件密度 | 每分钟 30 次以上（她的画面变化率实测是每分钟 50～90 次，但那包含素材自身的运动） | — |

pace.py 只统计离散事件，不统计推镜和素材本身的运动，所以数字会比实测帧差偏低，看趋势即可。


## v2.7 additions (2026-11-07)

**`why=("必要: …", "优质: …", "匹配: …")`** on every material card (stage, media, clip, montage, cascade, scene, quote, behind, news) and every board with `art`. The build lists cards without it.

**`kind="hook"`** takes an optional `layout=` (`punch` one line with a drawn gold bar; `setup` quiet sans set-up line + big serif punch line; `pair` two serif lines with a hairline; `rule` three lines left-aligned on a gold rule). By default the layout follows the rows: 1 → punch, 2 with the key word only in the second → setup, 2 otherwise → pair, 3 → rule. Keep headline lines short (2–8 glyphs): the reading-time pass holds each line for 0.9 s + 1 s per 6 glyphs (8.5 per second while it is being said).

**`kind="stage"`**: a 2.5D scene (scripts/stage.py has the full field list):
```python
dict(ch="c1", kind="stage", t0=..., t1=..., why=(...), ground="glow" | "photo:<media>" | "none",
     layers=[dict(id=..., <one of> cut= | photo= | bubble= | coin= | flag= | icon= | ring= | text= | num= | chalk=[ops], x=, y=, z=, w=, t=, ...)],
     cam=[(t, "<layer id>" | dict(x=, y=, z=, zoom=), zoom)], moves=[(t, "<id>", dict(x=, y=, s=, rot=, o=, scaleY=, transformOrigin="'50% 100%'", dur=, ease=))], out=[(t, "<id>")])
```
- `cut="<media>"`: Vision subject lift (scripts/native/lift.swift) of hf/assets/media/<media>.jpg, cached in hf/assets/cutouts; `sticker=True` adds a die-cut edge, `mono=True` for archive.
- `photo=` frames: `print`, `gilt` (artwork: carved frame, picture light, `plaque=(cn, en)`), `polaroid` (`caption=`), `card3d` (turns slowly), `torn`, `plain`; `detail=[(t, x%, y%, zoom)]` pushes into the picture; `shine=t` sweeps light once.
- `icon="game-icons:<name>" | "material-symbols:<name>"` (icons.py fetches the sets once; credits go to hf/assets/icons/CREDITS.json), `tone="light"|"gold"|"dim"`, `flip=True`.
- `ring=<radius>`: a clean circle drawn on; `stall=0.5, start=180` draws only the upper half and fades (something that does not reach); `grow=t` spreads it out from its centre.
- `chalk=[ops]`: hand-drawn notes over the scene (ring, circle, arrow, dbl, line, under, cross, path, text, person, gun, warrior); each op may end with `{"t": …, "col": …, "stall": …}`.
- Text layers stay in screen space (the camera never scales them), never blur with depth of field, are kept 100 px above the caption, and must not overlap other layers (the build reports `overlaps`).

**Trimming an improvised talk**: `python3 -I scripts/editing/trim_suggest.py` lists repeated, filler-only and restarted sentences (source seconds). It changes nothing; cuts the user approves go into `DROPS`.

**Chalk figures in a stage**: `("figure", x, y, s, {"t":…, "kind": "adult"|"child"|"strong", "dir": 1|-1, "col": …, "fill": bool, "gun_t": t, "gun_s": k, "drop": True, "fall": px})` -- feet at (x, y); `gun_t` raises the front arm and draws a pistol in the hand; `drop` makes it fall in and land (use for "few → many" waves). Moves can target a part: `"kid:0-gun"`.

## v2.8 additions: retention and saves

- `END_TAIL = 5.5` (seconds): the film holds after the last word with music only (bgm_join covers it; re-run bgm_join + bgm_mix after setting it).
- First hook at `t0=0.0` with a row at `t=0.0` is drawn at frame 0 with no entrance (build marks it `_instant`); give it a small topic line (`rows=[dict(t=0, text="AI 时代"), dict(t=0, text="答案 [最不稀缺]")]`).
- `kind="hook", kicker="缺口发现力 · 练法 1"`: a small label above the headline that marks a method / takeaway.
- `kind="number", items=["…", "…"], items_t=…, promise="文末 · 一张能力清单"`: a roadmap of what is coming, and the payoff the viewer gets for staying.
- `kind="recap"` (stage.py `build_recap`): `kicker`, optional `art=[chalk ops]` + `art_h`, `items=[dict(t, key, name, art="name" | ["a", "b"], parts=[(t, text), …])]` (v2.13: an item `art` puts the film's own approved drawing(s) left of the step, drawn in as the step lands), `lines=[(t, text), …]`, `q=(t, text)`, `t1=9999` = to the end of the film incl. END_TAIL, `top=` to move the block.

## v2.8.1 additions: layout

- `kind="number", items=[...]`: the roadmap stays one row when it fits the 760 px safe width, otherwise it stacks into one centred column (markers in one column); `promise` appears under it once all names are in.
- `kind="board"`: rows are numbered (01, 02 …) only when the card has two or more text rows.
- `kind="recap"`: the items are one centred block with a shared left edge (numbers / = / + in fixed columns); `key` is the marker shown (use the same numbering as the method labels, e.g. "1", "2", "3"). Keep the whole card between y 300 and 1440 (`top=`, `art_h=`); `layout_audit.cjs` reports it when it is not.
- Stage `text` layers are screen-space: a stage `cam` push or a `moves` entry on the drawing a label belongs to pulls them apart. Move drawings without labels, or keep labelled drawings still.
- After building, run `node scripts/layout_audit.cjs` with the preview server up (SKILL step 9): no 严重 events before rendering.


## v2.9: generated art in a stage

Assets come from `scripts/footage/art_assets.py` (`hf/assets/art/<name>.png`, parts `<name>__<part>.png`) and must have passed `cut --approve`.

`dict(id="beam", art="scale__beam", x=541, y=942, w=409, z=0, t=130.1, enter="fade")`: `x, y` are the centre in frame px; give `w` or `h` (both = drawn at that size, e.g. a coin lying flat); `o=.5` dims it; `enter` also takes `settle` (a short landing that does not reach the words above).

Moving parts are ordinary `moves`: `(131.3, "beam", dict(rot=-7, transformOrigin="'204.6px 32.5px'", dur=.8, ease="power2.out"))`. Things that rest on a moving part get the same `y` move. A layer added while its parent is displaced is placed at the displaced position and moved back with it. List layers back to front (the beam before the stand).

The first `art` layer must land at least 0.6 s after a layout change, and a headline keeps 36 px from an art layer (the build reports both).


## v2.11: assets follow the subject, the channel look stays

The channel look (near-black ground, gold accent) is the same in every film; do not recolour a film. A brand colour appears only on that brand's own mark.

`art_list.json`: per asset `"style": "studio_3d" | "comic" | "ivory_chalk" | "light_chalk"`, `"provider": "openai" | "minimax"`, `"person": "<name>"` (only allowed with `comic`), list-level `"palette"` (words, for comic only). A real logo goes on a generated object without paying again: `"box_brand": {"from": "box", "line": ..., "why": ..., "cut": "lift", "marks": [{"src": "art/marks/logo.png", "quad": [[x,y] TL, TR, BR, BL]}]}` (source pixels). A real mark used as it is: `"brand": {"logo": "art/marks/brand.png", "line": ..., "why": ...}`, then `art="brand"` in a stage.

Stage `art` layers enter with `enter="sketch"` (a soft reveal sweeping across, the way it is drawn) or `enter="build"` (revealed from the bottom up), both with a chalk sound when the soft pack is installed. Stage `art` layers float gently by default (`float=False` for parts of one object and things resting on them). `on="<layer id>"` marks a designed contact, otherwise overlapping pictures are reported. Layer ids `w` and `dr` are reserved.

`STYLE["sfx"] = "voice-led"` (default for new films): no air moves or low booms; only small touches tied to something being drawn or marked.

`BGM_NODES = [src_t, ...]`: at each joint of the argument the music takes a short breath just before and comes back a touch forward, with one soft note (4-6 per film). `BGM_DROPS = [(src_a, src_b), ...]`: the music steps back under a key line. Both are read by `bgm_mix.py` (re-run it after changing them) and by `build.py`.

## v2.14 additions

- `INSERTS = [dict(at=src_s, dur=s, src="clip", start=0, vol=0.9, sound=True, fit="cover"|"window", pos="50% 50%", label="…", credit="…", bed=-10, why=(必要, 优质, 匹配))]` -- a real clip (the show itself, with its own sound) plays in a pause after the keep that ends nearest to `at`. `cuts.py` writes the gap into `src/keeps.json` (`inserts`), `scripts/editing/render_talk.py` holds the voice track silent for `dur`, `tmap.m()` moves everything after it later, the bed steps back by `bed` dB under it. **After editing INSERTS, re-run `prep.sh`** (it reuses the transcript; only cuts, voice and face tracking are redone). The clip lives in `hf/assets/clips/<src>.mp4` (with audio: `scripts/footage/commons_video.py get`, or a file the user supplied).
- `art_list.json` assets may set `"ref": "hf/assets/media/x.jpg"` (or a list): OpenAI draws from that photo (images/edits) -- a comic likeness of a real person drawn from a real still the film already uses (`"style": "comic"`, `"person": "…"`). Per-asset `"style"` mixes languages in one film; the list-level `"palette"` ties them together.
- Back-to-back `media` / `clip` cards (next one starts within 0.2 s) dissolve into each other over 0.45 s automatically; nothing to set.
- `quote` breaks its `text` at its own punctuation into whole lines sized to fit; keep each clause short. Do not give a quote `src` (it turns the photo black and white).
- `media` with `items` may set `frame="print"`: each photo becomes a framed print (off-white border, long shadow) sized above the label, dropping in tilted and settling; later items land on top of earlier ones, which dim and step aside.
- Helpers for stills: `scripts/footage/face_crop.py in out [--zoom 0.8] [--eye 0.42]` (frame a person, full resolution), `scripts/footage/collage.py out a b [c] [--tilt 3]` (2-3 prints as one 1600x900 frame), `scripts/footage/stitch_quads.py` (four browser captures -> one still). Record each in `hf/assets/media/CREDITS.json`; set `"source"` when it is not Commons (the credit line names it).
