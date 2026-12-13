# 踩坑与自检清单

本机如果有 `local/pitfalls-history.md`（不进仓库），里面有每个坑当时的具体情况，可作参考。

## 截帧自检（每次渲染前都过一遍）

- [ ] 用 `scripts/review/safe_preview.py` 看过：App 的顶部栏、右侧按钮列、底部文案区和左右裁切都没有压住脸、字、头像（2026-11-06：标签被返回键压住、左下圆形头像贴边；v2.6 起图形层都在 x 150～930、y 300～1440）。

- [ ] FULL 卡片没有挡住嘴和下巴（卡片顶部 ≥ 约 940，推近时更低）。
- [ ] 没有上下分屏；卡片底边不压字幕（各版式字幕位置见 `design-system.md`）。
- [ ] 角落头像没有被卡片压住、没有贴边；右下角头像会被平台点赞栏挡住，少用。
- [ ] 圆形头像里是完整的头部和头发，人物居中，没有露黑边（看转场后 1 秒的稳态帧）。
- [ ] 卡片左右留白 ≥ 80 px；竖屏上下都用上了，没有只挤在中间。
- [ ] 卡片不空着出现：卡片和第一行同时到；版式切换不早于内容。
- [ ] 头像圆和内容、字幕之间留足空隙（v2.7.1 自动按头像位置算，截帧仍要看）。
- [ ] 对比图的高低和数字方向一致（`stat2` 的 `heights`）。
- [ ] 原文截图的高亮正好落在目标句上，顶部没有大块空白。
- [ ] 两张卡不在同一区域叠在一起；大数字不折行。
- [ ] 字幕没有把词或数字拆成两行。

## 转录与粗剪

- **转录幻觉**：Whisper 偶尔在开头或长静音处重复同一句、漏掉一大段，甚至输出乱码。通读 `segs.tsv` 时看有没有连续重复和时间空洞；用 `asr.py` 把那一段按 5～10 秒小段重识别（可加 `initial_prompt` 写专名），把词级结果拼回 `src/asr.json`（原文件备份为 `asr_orig.json`），再重新生成 `segs.tsv`。
- **句尾判断**：Whisper 的最后一个词时间不准，常常拖进结尾的静音里。`cuts.py` 以"最后一个词开始之后的第一段静音"为人声结束点，句尾停顿不压缩、留约 1 秒；不要用 `words[-1]["end"]` 加固定余量。
- **人声轨和时间轴必须等长**：按浮点秒数裁段会多带帧，累积后字幕越来越早、片尾截字。`scripts/editing/render_talk.py` 按整帧和对应样本数裁；`pace.py` 的 `ending` 行会核对，有 `!!` 就重跑 `prep.sh`。
- **"拖长的字"多半是停顿**：Whisper 常把字后面的静音算进这个字（一个字标出 0.7～1.3 秒）。写 `DROPS` 前先看能量包络（10～20 ms 一格的 dB），中间低于 −40 dB 的是停顿，交给停顿规则；真正的口误要重识别那几秒确认。切点只在 ±0.1 秒内找最近的低谷，搜得太宽会切进下一个字。
- **原片在 SD 卡上**：卡被拔出后路径失效；`prep.sh` 生成的 `src/main.mp4` 是全分辨率代理，后续都用它。

## 素材

- **新闻高亮贴在窗口顶边**：截图在最后一个高亮下面只留 60 px，卡片没法把高亮滚到窗口 42% 处，只能贴顶。`crop.cjs` 现在默认在最后一个高亮下留 220 px（`padBottom` 可调）。
- **截图定位会漂**：fullPage 截图会改变视口、页面重排。高亮位置用 Vision OCR 在截图 PNG 上定位（`scripts/footage/news_ocr.py`）；不要用超高视口。
- **懒加载留白**：`scripts/footage/news_ocr.py` 会裁掉顶部空白带；正文中间的空白要换截取范围。
- **锚点文字**：链接、加粗会把一句话拆成多个文本节点，`title` 和 `hl` 要选在同一个节点里的连续文字。手机版维基百科的折叠章节 `crop.cjs` 会自动展开。部分站点偶尔 `document.body` 为 null，重试即可；被"打开 App"折叠的正文截不到，换一篇。
- **截图和下载走代理**：`crop.cjs` 读 `HTTPS_PROXY`；`scripts/footage/commons.py`、`bgm.mjs` 带重试。
- **Mixkit 授权**：只有 "Mixkit Stock Video Free License" 可商用；"Restricted License" 仅限个人使用，`scripts/footage/mixkit.py` 自动跳过。免费片最大 720p，放进横向素材窗口；片子不够长时 build 会警告，用 `rate=0.9` 稍慢或换一段 `start`。
- **Commons**：只收 PD、CC0、CC BY、CC BY-SA，署名自动标在画面上；新闻图片只做评论性引用。
- **字压人**：特写照片里人物会把字整个挡住，把人物缩小到 0.75～0.85 放在底部，字在头顶附近被挡三到五成最好看。
- **人像分割**：麦克风防风套偶尔被抠穿，换一帧。
- **照片大标题**：标题不压人脸、不超过 8 个字（build 会按字数缩字号）；人物照片用人名条代替大标题。

## 生成与样式

- **页面级样式不能进子合成**：`html, body`、`#bg` 这类背景一旦进了章节子合成，会盖住人像，整片只剩底色和字幕。`editorial.css` 以 `/* ==== CARDS:` 为界，上半只进根页面，下半只进子合成。
- **HyperFrames lint**：
  - 不对 `.clip` 设置 visibility；字幕在内层 `.ct` 上硬切。
  - 每个 `<audio>` 都写 `data-duration`，否则延续到片尾变成叠音。
  - 对同一个全局元素多次 `fromTo` 时加 `immediateRender:false`，否则起始值会提前盖住之前的画面。
  - 不对 letterSpacing、width 这类排版属性做补间，用 transform。
  - 中文字体必须有 `@font-face`（`scripts/editing/fonts.py` 生成，只打包用到的字）。
- **渐变字发灰**：`background-clip:text` 的字会被父元素继承来的 `text-shadow` 盖住（阴影画在渐变上面），金字变成暗土色。渐变字一律 `text-shadow:none`，用 `filter: drop-shadow()`。
- **SVG 笔刷落在基线上**：行内 `<svg>` 会按文字基线排，删除线变成下划线。笔刷 svg 必须 `display:block`，放在绝对定位、按字高居中的盒子里。
- **描线画不完**：`pathLength="1"` 的线（下划线、圈、箭头、粉笔插画）不能再加 `vector-effect:non-scaling-stroke`，两者一起用，`stroke-dashoffset` 到 0 时线只画出一部分（2026-11-06 结论行的圈只剩右半边）。线宽直接按 viewBox 单位写。
- **对比度检查看不见渐变字**：`background-clip:text` 的透明字检查工具不量；改成实色以后，压在人身上的金字（浅色夹克上 1.7:1）才被报出来。全屏大字后面要有柔和的暗底（`.card.bare.fz.hook::before`），不要用负 z-index（会报 `negative_z_index`）。
- **叠字效果要标记**：关键词的金色层是实色叠在白字上，要在两层上都写 `data-layout-allow-overlap`，否则检查报 `content_overlap` error。
- **旧组件没跟上新外观**（2026-11-06）：v2.3 换成手绘语言后，`pill2` 数据框、打勾胶囊、问句的金色徽章还是旧的立体材质，和手画的圈、箭头放在一起很突兀，还出现深色字压在深色框上。换外观时要把**所有**组件过一遍；现在打勾是平面字 + 画出来的勾、关键事实进新闻卡 `facts`、引导语是细线小字。
- **结尾大字折行剩一个字**：`.fin` 没有自动缩字号，"这两个能力 现在就开始练"折成两行、"练"字单独一行。所有大字现在都走 `fit_text`：默认单行缩字号，但不低于可读下限（60 / 64 px），再长就在词边界均衡折两行，两行也放不下才报错。不要为了单行把字缩小到看不清（用户 2026-11-06）。
- **同色强调**：`[强调]` 默认是金色；放进金色结论条、金色药丸里就看不见了。editorial.css 已给这些底色改成深色反白小块；新做的彩色底组件也要加同样的规则，并用 `check --at $(cat check_at.txt)` 查。
- **镜头关键帧**：时间步进必须保证前进，否则事件点太近时会死循环。
- **媒体铺底**：不用 CSS blur，由 build.py 用 PIL 预生成，所以生成要用 `$FT_PY`（make.sh 已如此）。
- **组件写法**：`kv` 左边、`versus` 的 `left_foot` / `right_foot` 不解析 `[强调]`；`versus` 要写 `label`；`question2` 的引导语和问句之间不要空 2 秒以上；`stat2` 必须按数字方向写 `heights`。
- **字幕断在词中间**：渲染前在 `hf` 里列出全部字幕组逐条看：
  `python3 -c "import re,html;t=open('compositions/captions.html').read();print(' | '.join(html.unescape(re.sub(r'<[^>]+>','',m)) for m in re.findall(r'<span class=\"ct\">(.*?)</span></div>',t)))"`
  有问题就在 `FIX` 里给那句加一个逗号，把断点放到词边界。

## 声音

- **HeyGen 登录**：代理网络下 Node 的 fetch 不读 `HTTPS_PROXY`，要 `NODE_USE_ENV_PROXY=1`（`env.sh` 已设）；agent 用 `--device` 登录。token 过期时 `npx hyperframes auth refresh`。`media-use resolve --doctor` 提示 "heygen not found" 可以忽略，以 `bgm.mjs` 能否列出候选为准。
- **曲子首尾静音**：`bgm.mjs` 在循环前自动裁掉。
- **成片响度偏低**：低于 −16 LUFS 时不必重渲染，只调音频：`ffmpeg -i 成片_raw.mp4 -map 0 -c:v copy -af volume=<差值>dB -c:a aac -b:a 256k 成片.mp4`，再跑 `deliver_check.sh` 确认峰值 ≤ −1 dB。
- 用户没登录曲库也没给曲子时，不配乐并在交付说明写明；不擅自用本地模型生成。
- **全频响度骗人**（2026-11-06）：配乐按全频 LUFS 定在人声下 10 LU，再用 carve 压 160 Hz～2.5 kHz，手机上只剩人声下约 17 dB，音量一调小就没了。电平一律用 `bgm_mix.py` / `mix_preview.py` 在"单声道 + 手机频段"里量。
- **单声道会吃掉宽立体声**：左右反相多的曲子（相关性中位数 < 0）在手机单喇叭上相加会发空、变小（实测一首损失 4 dB）。`scripts/audio/music_probe.py` 的 `corr` 列先筛；`-ac 1` 降混和 L+R 相加不一样，量单声道用 `pan=mono|c0=0.5*c0+0.5*c1`。
- **短音效不能用 EBU 瞬时响度对齐**：瞬时响度窗口 400 ms，0.26 秒的轻敲会被低估约 16 dB，对齐后反而比人声还响。`scripts/audio/sfx_pack.mjs` 用"最响的 100 ms RMS"。
- **渲染没有总线限幅**：标题卡的低频重音叠在一个字上，离线混音到了 0 dBFS。重音在音效包里降 4 dB，成片一律过 `finish_audio.sh`。
- **最后一首曲子不要循环**：结尾的循环接缝最显眼。`bgm_join.py` 允许最后一段比窗口短 5 秒以内，用曲子自己的收尾；更短就换长一点的曲子或把换曲点往后挪。

## 渲染与检查

- **收安全区时别把内容挤坏**（2026-11-06）：卡片变窄后，新闻截图仍按旧宽度排会被窗口切掉右侧文字，长来源名会折行压在截图上；钩子大字按卡片宽度算会折成两行。现在截图宽度跟卡片走、来源名按长度缩字号、大字用安全区全宽；还放不下就删字（例："所有行业都有可以改进的地方"→"所有行业 都可以改进"）。
- **检查结果别只看顶层字段**（2026-11-06）：`hyperframes check --json` 的结果按 `lint / runtime / layout / contrast / craft / audio` 分节，每节有 `errorCount`、`warningCount`；顶层没有 `errors` 字段。只读顶层会一直得到"0 个问题"。看 `ok`，并逐节列出 error 和 warning。
- **脚本静默退出**（2026-11-06）：本机的 `env.local.sh` 每行是 `[[ 条件 ]] && export …`，变量已设置时最后一行返回 1；`make.sh`、`deliver_check.sh` 都是 `set -e`，在当前 shell 已 source 过 env.sh 的情况下再调用，就在 source 那一行悄悄退出，什么也不打印（生成没跑、响度没量）。env.sh 现在用 `{ source … || true; }`。看到脚本没有输出，先怀疑这个。
- **先 `source scripts/env.sh`**：否则 ffmpeg / ffprobe 不在 PATH 上，`hyperframes check` 会报几十个假的音频错误，渲染的混音也会失败。
- **CLI 版本**：裸 `npx hyperframes` 会去拉 npm 上的最新版；新版刚发布、安装包还没就位时会 404，渲染直接失败。渲染、检查用工程 `package.json` 里锁定的版本：`npx --yes hyperframes@<锁定版本> render …`（或 `npm run render -- …`）。
- **渲染时长**：5 分钟左右的片子约 20 分钟（截帧占大头），放后台跑；成片约 400～550 MB。
- **对标采样**：YouTube 同时开多个播放页会加载不出播放器，逐条播放；需要验证码的网站不绕过。
- **关键词点亮和遮挡检查**：金色那一层叠在白字上，`hyperframes check` 会报 `text_occluded`；build 已在金色扫完后把白字隐藏。自己写类似的叠字效果时也要这样做。
- **素材不够长**：别重复同一段或大幅慢放，接一段不同的相近镜头（例如两段不同的棋盘镜头）。


## v2.7 (2026-11-07)
- Opacity or filter on a `transform-style: preserve-3d` element flattens the 3D scene mid-fade (sizes jump). Fade the stage's outer clip, never the 3D world.
- Text inside the 3D world is scaled and dragged by camera moves (a headline slid into the rings). Stage text lives in screen space.
- Depth of field must never blur readable text.
- A move's `ease` written into the tween unquoted broke the whole chapter timeline (nothing rendered): moves skip `dur`/`ease` keys.
- A chalk layer's svg was absolutely positioned inside a zero-size box and landed off-screen: chalk svgs are in-flow 1080×1920.
- `npx hyperframes check` run without `source env.sh` reports every audio file unreadable (ffprobe not on PATH) -- not a project error.
- Tweening `letterSpacing` snaps to whole pixels (lint error); reveal with transform (scaleX / y) instead.
- A portrait in a round bubble with a guessed `pos` cut the head off; check the subject is whole and centred in the still, every time.
- Crude stick figures (box bodies) read as amateur, but heavy filled icon silhouettes were worse: dated and stuck-on next to the round portrait. People are drawn with chalk.figure (light line, proper proportions); props belong to the hand; check every scene's stills against the line art bar before moving on.


## v2.8.1 排版自审的坑（2026-11-07）

- 中文字体的字形框（Range rect）包含整个上下伸部，约 1.3 em：直接拿来比上下两行，会把正常行距判成"重叠"。按 em 取墨迹框（中心 ±0.45 em）。
- 舞台文字层在屏幕空间、舞台镜头不缩放它：给舞台加 `cam` 推近，标签会和它标注的画离开位置。舞台里需要动的是画，标签所在的图层就不要 `moves`（或者不加标签）。
- 粉笔人物 `drop` 的下落高度会穿过上方标题：`fall` 不要超过人物脚到标题底的距离。
- 两段文字在同一位置交替（`out` 一个、再出一个）要错开 ≥ 0.4 秒，否则淡入淡出时叠在一起。
- 头像圆是真人层上的 `clip-path: inset(... round ...)`，不是 overflow；量可见区域要读 clip-path。
- 播放器 `renderSeek` 返回后，场景标记还会再换一次；量 DOM 之前要等它连续几帧不变。
- 剪掉口误时切点落在一个字的中间：字幕按字 40% 以上被剪就当作剪掉；一两个字的字幕碎片并进相邻一组。


## v2.9 生成插图的坑（2026-11-08）

- 模型常忽略"只画这一部分 / no stand"：生成整个物体，自己按像素框拆层（`parts`）。
- 会冒出奇怪内容：硬币上的比特币符号、假文字、角落签名。`sheet` 把底部两角提亮，逐张看。
- 亮度提取在炭笔图上会吃掉深色区域（裤子、暗部）；从边缘连通的背景去除同样不行（深色衣服和背景一样黑，会连通）。实心、深色主体用 Vision 抠主体（`lift`）。数值判断"丢了多少"不可靠（黑板本身就有亮度），靠 `_cut_review.jpg` 彩色底上看。
- 测试时不要用一块背景盖住已烧录的旧画面：真人还全屏时那块会露出来。要比较就用同一工程重建。
- 放在 `.stg-art` 图层上的东西，入场动画的位移会越过上方标题：用 `settle`。


## v2.10 素材与构图的坑（2026-11-08）

- 舞台图层 id 不能叫 `w` 或 `dr`：它们是舞台自己的外层，动它们整个场景一起跑偏（build 现在直接报错）。
- 英文高亮句换行时，下一行开头的空格让 OCR 接不上，只高亮第一行：`scripts/native/ocr.swift` 现在去掉空格，并要求接续行从行首开始。
- `scripts/footage/commons.py --pick` 必须带原检索词，否则按新词重搜，下错图、署名也错。
- 模型会把具体物件画成抽象光效或相近的别的东西：每张过一次眼，不合格的不用。
- 全部用暗色物件 + 发光描边放在暗底上，看起来粗糙：比喻物件默认用象牙白粉笔手绘（`ivory_chalk`），只点一处金；照片级 `studio_3d` 只在内容需要实物质感时用。
- 用 HSL 或色调把整片或人物染成品牌色，会抢视觉中心、人脸发绿：只有品牌标识本身带品牌色。
- 付费生成失败时不要先打开文件再写：`open(path, "wb")` 会把上一张清空（`scripts/footage/art_assets.py` 已改成先解码）。
- 切掉重说时，切点附近的字可能被算作剪掉（字幕丢"放"）：改完通读字幕，用 `FIX` 补回。
- 用了 `enter="sketch"`/`"build"` 却没跑 `scripts/audio/sfx_pack.mjs`：没有 chalk.mp3，生成时会报 KeyError（v2.13 已改成没有就不配音）。新片先跑 sfx_pack。
- 大字按安全区全宽排会因为内容区左移 10 px 越过左边 2～4 px：钩子和问句的宽度减 64（v2.13 已改）。
- 为了缩短本人离场时间补一处回全屏时，要同时把那段素材卡拆开或收短，否则素材会按原来角落版式的位置横在全屏的脸上（v2.13 生成器会报 `runs across the switch`）。
- YouTube 下载返回 403（要 PO token）：不要轮换客户端去试，那是绕过防护；改用浏览器截帧（`scripts/footage/stitch_quads.py`）或请用户录屏。yt-dlp 新版需要 Python 3.10+，本机只有 3.9。
- 浏览器面板的截图最大 800×450，而且按截图时的缩放保存：截帧要用 scale 1；想要接近 1080p，就把视频放大两倍、分四块截，再用 `scripts/footage/stitch_quads.py` 拼回 1600×900。
- 节目截帧常带台标、节目字幕和贴片广告：裁掉字幕和广告，避免和我们的标签叠在一起；台标可以留作出处。
- B 站和新浪从这台机器连不上（本机代理），节目图片改用 Google 图片和官方 YouTube 频道找。
- MiniMax 返回 `token is unusable`：密钥失效，换 OpenAI 或请用户换新密钥；失败的不扣费，不要反复重试。
- 引用卡不加 `src` 照片：引用卡会把照片转黑白，违反“真实照片不染色”。
- 拼贴图直接放进 `media` 会被慢推裁掉两边的照片：`scripts/footage/collage.py` 的画面四周要留约 10% 的边。
- 相框照片别用 `width:fit-content` 配 `img width:auto`（会塌成一条竖线）：生成器按图片比例算好像素宽高。
- 照片署名：`media_credit` 以前对每张都写"Wikimedia Commons"；现在只有 Commons 来源才写，节目截帧写节目和频道。
