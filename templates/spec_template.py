# 新片的 spec 骨架：复制为 $P/spec.py 后填写。所有时间都是原片秒数（src/segs.tsv 第 2 列）。
# 富文本：[绿色强调]  {红色强调}。每种卡片的字段见 references/spec-format.md。

STYLE = dict(preset="explainer", captions="clean", sfx="music-led", cut="hard", package="editorial")
# PALETTE = dict(accent="#76B900", hi="#A8E63C", light="#DDF7B0", dark="#3F6B00", on_accent="#0A1405", ground_top="#0C1A12", ground_bottom="#050A07")   # v2.10: 这条片子自己的颜色（不写就是频道金色）
BGM = dict(src="assets/bgm/track.mp3", volume=0.42, start=0, carve=0.8)   # bgm.mjs 生成；volume 按曲子响度算（audio.md）

MODES = [            # 版式：FULL 满屏口播 / AVATAR 顶部居中头像 / PIP_BL PIP_TL PIP_TR PIP_BR 角落头像（不用上下分屏）
    (0.0, "FULL"),
    # (12.3, "PIP_BL"), (25.0, "FULL"), (60.0, "AVATAR"), (90.0, "PIP_TR"), ...
]

PUNCH = [            # 强调推近：(开始, 缩放, 结束或 None)
    # (28.4, 1.16, 30.3),
]

CHAPTERS = [         # (id, 开始, 编号, HUD 左上角显示的章节名)；第一章必须从 0.0 开始
    ("ch1", 0.0, "01", "开场"),
]

FIX = [              # 识别文本 -> 实际说的话（专有名词、错字；口误按原意改要写进交付说明）
    # ("爱忧藤", "爱优腾"),
]

KEYWORDS = [         # 字幕里标绿的核心词，20 个以内
]

CARDS = [
    # 开头钩子：第 0 帧就要有人脸加一行大字
    # dict(ch="ch1", kind="hook", t0=2.0, t1=10.5, rows=[
    #     dict(t=2.0, text="一句话 [关键词]"),
    #     dict(t=4.8, text="第二句 {反转}"),
    #     dict(t=8.6, stamp="一句结论"),
    # ]),
    # 新闻卡（先跑 crop.cjs + news_ocr.py；id 对应 news_cfg.json 里的条目）
    # dict(ch="ch1", kind="news", id="src1", t0=11.0, t1=16.0, label="DATA FEED · 01", hl=[12.9]),
    # 通用信息卡
    # dict(ch="ch1", kind="board", t0=23.3, t1=28.3, label="TREND", rows=[
    #     dict(t=23.4, kv=("看剧的人", "[越来越多 ↑]")),
    #     dict(t=25.8, kv=("演员的戏", "{越来越少 ↓}")),
    # ]),
    # 结尾：逐句大字 + 结尾卡（end_lines 与 end_q 要按本片改）
    # dict(ch="ch1", kind="finale", t0=..., t1=..., rows=[(t, "句子"), ...], t_end=..., peak_t=...,
    #      end_lines=["论点 A", "论点 B"], end_q="收尾的问题？"),
]
