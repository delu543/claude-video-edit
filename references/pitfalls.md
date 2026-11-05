# 踩坑与自检清单

## 截帧自检（每次渲染前都过一遍）

- [ ] FULL 卡片没有挡住嘴和下巴：卡片顶部 ≥ 约 940，punch-in 时还要再低一些。
- [ ] 画面里没有上下分屏。PIP_BL / PIP_BR 的卡片底边 ≤ 1166（字幕 top 1182）；AVATAR 和 PIP_T* 的卡片底边 ≤ 1240。
- [ ] 角落头像没有被卡片压住，也没有贴到画面边缘；右下角头像在抖音里会被点赞栏挡住，尽量不用。
- [ ] 圆形头像里能看到完整的头部和头发，人物在圆里居中，没有露黑边（截转场后 1 秒的稳态帧来看）。
- [ ] 新闻高亮正好落在目标句上，标题没有被平移出画面，顶部没有大块白色留白。
- [ ] 两张卡不在同一区域叠在一起（例如前一张新闻卡还没退场，下一张就进来了）。
- [ ] 卡片刚进来时不是长时间空着：第一项内容 1 秒内出现。
- [ ] 大数字不会折行（`white-space: nowrap`）。
- [ ] HUD 在亮窗帘背景上能看清（有半透明深色底）。
- [ ] 字幕不被拆在数字或词语中间（例如 3.8 不能断成 "3" / "8倍"）。

## 已知坑

- **DOM 量出来的高亮位置会漂**：fullPage 截图会改变视口高度，页面重排，同一句话偏移约 55 px。改成在截图 PNG 上做 Vision OCR 定位（`news_ocr.py`）。不要用超高视口截图，部分站点会渲染成一片空白。
- **懒加载图片**：截图里会出现大块白色。`news_ocr.py` 会自动裁掉顶部的空白带；正文中间的空白要换截取范围。
- **世界日报**等站点偶尔会 `document.body` 为 null，重试或沿用上次的截图。移动端页面被"打开 App"折叠的正文截不到，换一篇或换一段。
- **HyperFrames lint 的要求**：
  - 不能对 `.clip` 设置 visibility，字幕要在内层 `.ct` 上做硬切。
  - 每个 `<audio>` 都要写 `data-duration`，否则会一直延续到片尾，变成叠音。
  - 同一个元素反复 `fromTo` 会警告，基线要用 `gsap.set` 设置，后续动画用 `to`。
  - Noto Sans SC 必须写 `@font-face`（由 `fonts.py` 生成，并带上 unicode-range）。
- **镜头关键帧循环**：时间步进必须保证前进（`t = max(r2(nxt), t+0.01)`），否则事件点贴得太近时会死循环。
- **ffmpeg 不在 PATH 上**：渲染和 `hyperframes audio` 会失败，所以每个命令前都要先 `source env.sh`。
- **人像分割**：麦克风防风毛套有时会被抠穿，换一帧。椅背会被算进人物，可以接受。
- **渲染时长**：5:43 的片子在 M 系列芯片上约 22 分钟（截帧 16 分钟、编码 3 分钟），一定放后台跑；成片约 540 MB。
- **不要对 letterSpacing、width 这类排版属性做补间**：HyperFrames lint 会报 `gsap_non_transform_motion`（逐帧渲染时会抖），改用 scaleX 或 transform。
- **媒体铺底**：不用 CSS 的 blur 滤镜，由 build.py 用 PIL 预先生成 `_fill_*.jpg`，所以生成要用 `$FT_PY` 来跑（make.sh 已经这样做了）。
- **Commons 图片**：只收公有领域、CC0、CC BY、CC BY-SA；署名会自动出现在画面右下角。新闻图片只做评论性引用，并标注来源，不能当成可以随便用的素材。
- **对标采样**：YouTube 不能同时开 3 个页面播放，会加载不出播放器，要逐条播放，每次之间稍作间隔。抖音网页需要验证码，不要绕过。
- **SD 卡被拔出**：原片路径会失效。prep 生成的 `src/main.mp4` 就是全分辨率代理，后续步骤都用它。
- **字压人**：特写照片里，人物会把字整个挡住，所以要把人物缩小到 0.75～0.85 放在底部，字放在头顶附近，被头部挡住约三到五成最好看。
- **转录开头的幻觉**：whisper 偶尔在前 30 秒重复同一句、漏掉一大段（2026-11-03《对自己狠一点》12～30 秒）。通读 segs.tsv 时看有没有连续重复的句子和时间空洞；用 `asr.py` 把那一段按 5～10 秒小段重识别，再把词级结果拼回 `src/asr.json`（原文件备份为 `asr_orig.json`），重新生成 segs.tsv。`prep.sh` 已能跳过没有词的空段。
- **转场闪光层漏出来**：`#flash` 的 `fromTo` 默认立即渲染起始值，白闪的 0.85 白色会盖在它之前的所有画面上（整段发白）。build.py 已改为 `immediateRender:false`；凡是对同一个全局元素做多次 `fromTo`，都要这样写。
- **照片上的大标题超宽**：`.tc-t` 140 px 加 .12em 字距，超过 7 个字就会被裁。build.py 已按字数自动缩字号（`fit_title`）；标题仍要短（≤ 8 字），而且**不要压在人脸上**，人物照片用人名条 + 角标 `pill` 代替标题。
- **`kv` 左边不解析 [强调]**：写了会原样显示方括号。强调只写在右边。`versus` 的 `left_foot` / `right_foot` 同样不解析；`versus` 要写 `label`，不写会显示旧片的默认标签。
- **`question2` 的引导语是小标签**：引导语和第一行问句之间不要空 2 秒以上，否则画面上只有一个小标签。
- **截图脚本走代理**：`crop.cjs` 已读 `HTTPS_PROXY`。维基百科词条里加粗、链接会把文字拆成多个节点，`title` 和 `hl` 要选在同一个节点里的连续文字。截完把顶部工具栏、警示框和底部折叠目录裁掉。
- **Commons 缩略图偶发 SSL 断开**：`commons.py` 已自动重试；仍失败就隔一会再跑。
- **曲库曲子尾部静音**：很多曲子最后有 3～4 秒静音，`bgm.mjs` 已在循环前裁掉首尾静音。
- **字幕把词拆成两行**：自动断句在没有标点的长句里可能断在词中间（"聊一聊普 / 通人""之 / 所以""太在 / 意"）。生成后、渲染前在 `hf` 里列出全部字幕组逐条看：
  `python3 -c "import re,html;t=open('compositions/captions.html').read();print(' | '.join(html.unescape(re.sub(r'<[^>]+>','',m)) for m in re.findall(r'<span class=\"ct\">(.*?)</span></div>',t)))"`
  发现就在 `FIX` 里给那句加一个逗号，把断点放到词边界。
- **成片响度偏低**：配乐加人声后成片可能只有 −16.6 LUFS。低于 −16 时，不用重新渲染：`ffmpeg -i 成片_raw.mp4 -map 0 -c:v copy -af volume=<差值>dB -c:a aac -b:a 256k 成片.mp4`，再跑 `deliver_check.sh` 确认峰值 ≤ −1 dB。
- **背景音乐**：HeyGen 曲库要先登录。用户不登录就不配乐，不要擅自用本地 MusicGen 生成。
- **代理网络下 HeyGen 登录失败**（"could not reach the authorization server"）：Node 自带的 fetch 不读 `HTTPS_PROXY`，要设 `NODE_USE_ENV_PROXY=1`（`env.sh` 已设）。agent 跑登录用 `--device`，不要用默认的回环回调方式。
- **`npx hyperframes media-use resolve --doctor`** 会提示"heygen not found"，那是旧的检查项，不影响用 HyperFrames 登录检索曲库；以 `bgm.mjs` 实际能否列出候选为准。
- **成片最后一个字被截掉 / 字幕越到后面越早**（v1.10 修复）：旧版 `render_talk.py` 按浮点秒数裁段，concat 补齐音频，人声轨每段多几毫秒，5 分钟累积约 0.55 秒；成片按 keeps.json 的长度结束，最后的字就没了。旧版 `cuts.py` 还会把最后一个字后面的停顿也压缩掉。现在按整帧裁、句尾留 1 秒。`pace.py` 的 `ending` 行会报：`talk.mp4 is X s but keeps.json adds up to Y s` 或 `the voice is still talking when the film ends`。旧项目只能重跑 `prep.sh`。
- **Whisper 的最后一个词时间不准**：常常比真实声音早结束或晚结束几十到几百毫秒。判断句尾以静音表为准（`cuts.py` 已这样做），不要直接用 `words[-1]["end"]` 加固定余量。
- **整片人像变黑（只剩底色和字幕）**（v2.0）：页面级样式（`html, body`、`#bg` 的背景）被放进了章节子合成，子合成的不透明背景盖住了人像。editorial.css 以 `/* ==== CARDS:` 为界，上半只进根页面、下半只进子合成；新加样式时放对位置。排查办法：同一页面只换子合成，看人像是否出现。
- **`npx hyperframes check` 报几十个音频错误**：多半是没先 `source env.sh`，ffprobe 不在 PATH 上。
- **卡片空着等第一行**：版式先切过去、卡片先落下，第一行一两秒后才出来，画面像占位符。build.py 已让列表卡在第一行前 0.2 秒落下；版式切换也要对齐到卡片，不要提前。
- **主题标签压住头像**：AVATAR、PIP_TL 的头像在顶部居中或左上，和左上的主题标签重叠；build.py 已在这两种版式下自动隐藏标签。
- **卡片贴边、上下大片空白**：为了放大把卡片 zoom 到 1.16，左右只剩十几像素，内容都挤在中间三分之一；改为固定 900 宽 + 竖向铺开的版面（见 design-system / build.py 的 CIRCLES、BAND、CAP_TOP）。
- **Mixkit 的 Restricted License 只能个人使用**：页面写 "for personal use only" 的片子不能用在要变现的账号里；`mixkit.py` 已自动跳过。免费可商用的最大只有 720p，所以放在横向素材窗口里，不要裁成竖屏全屏放大。
- **手机版维基百科找不到锚点文字**：后面的章节默认折叠（`hidden`），`crop.cjs` 已展开；锚点和高亮仍要选在同一个文本节点里（链接会把句子拆开）。
- **Whisper 把最后一句拖进静音**：例如"谢谢大家"标到 315.84 秒，实际 314.82 秒就停了。cuts.py 以"最后一个词开始之后的第一段静音"为准。
