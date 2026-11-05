# 示例 spec：一条虚构的 3 分钟口播《为什么存钱比赚钱难》，演示每种组件的写法。
# 时间都是"原片秒数"（src/segs.tsv 第 2 列）。内容和时间是编的，只看写法；新片从 spec_template.py 开始。

STYLE = dict(preset="explainer", captions="clean", sfx="music-led", cut="hard", package="editorial", tag=("存钱", "为什么比赚钱难"))
BGM = dict(src="assets/bgm/track.mp3", volume=0.42, start=0, carve=0.8)   # volume 按曲子响度算（audio.md）

MODES = [
    (0.0, "FULL"),             # 开场：本人抛问题
    (5.0, "PIP_TR"),           # 真实视频：消费场景
    (14.0, "FULL"),
    (16.5, "GFX"),             # 标题卡
    (20.0, "FULL"),
    (31.0, "AVATAR"),          # 列表卡：三个原因
    (38.0, "FULL"), (41.0, "AVATAR"),   # 回镜 3 秒，卡片自动让位
    (52.0, "PIP_BL"),          # 原文截图
    (60.0, "PIP_TR"),          # 真实视频 + 对比柱
    (75.0, "FULL"),
    (82.0, "AVATAR"),          # 趋势图
    (95.0, "FULL"),
    (101.0, "GFX"),            # 人物照片
    (105.0, "FULL"),
]

PUNCH = [(14.2, 1.12, 16.5), (95.3, 1.14, 101.0)]       # 全屏时的强调推近：(开始, 倍数, 结束)

CHAPTERS = [
    ("c0", 0.0, "00", "开场"),
    ("c1", 31.0, "01", "三个原因"),
    ("c2", 75.0, "02", "怎么办"),
]

FIX = [("存线", "存钱"), ("复力", "复利")]                 # 识别错字 -> 原话（先长后短）
KEYWORDS = []

CARDS = [
    # 真实动态视频：items 按话切换，label 落在对应的话上
    dict(ch="c0", kind="clip", t0=5.0, t1=14.0,
         items=[(5.0, "shopping", 0.5), (9.2, "phone_pay", 1.0)],
         label="每一次付款 都[很顺手]", label_t=9.4),
    dict(ch="c0", kind="titlecard", t0=16.5, t1=20.0, kicker="一个反常识", title="[存钱]比赚钱难", en="Saving is harder than earning"),
    dict(ch="c0", kind="hook", t0=24.0, t1=30.0, rows=[dict(t=24.3, text="难的不是[算术]"), dict(t=27.0, text="是{习惯}")]),

    # 列表卡：编号行（可删除线）、勾选胶囊、左右对照、结论板、大字
    dict(ch="c1", kind="board", t0=31.0, t1=52.0, label="存不下钱的三个原因", rows=[
        dict(t=31.5, text="收入一涨 [开销跟着涨]"),
        dict(t=34.0, text="把存钱放在[最后]"),
        dict(t=36.5, text="以为能记住每一笔", strike=44.0),
        dict(t=46.0, stamp="{靠意志力 一定会输}"),
        dict(t=49.0, big="先存 [再花]"),
    ]),
    dict(ch="c1", kind="news", id="src1", t0=52.0, t1=60.0, label="原文截图", hl=[54.0]),   # 先跑 crop.cjs + news_ocr.py
    dict(ch="c1", kind="clip", t0=60.0, t1=66.0, src="coins", start=0.0, label="每月[自动]转走 20%", label_t=60.5),
    # 对比柱：heights 必须和数字方向一致（b 大于 a 时 b 写 100）
    dict(ch="c1", kind="stat2", t0=66.0, t1=75.0, label="十年后（示意）", heights=(35, 100),
         a=("每月想起来再存", "约 4 万", 67.0), b=("每月自动存 20%", "约 12 万", 70.0)),

    dict(ch="c2", kind="trend", t0=82.0, t1=95.0, label="坚持之后", rows=[
        dict(t=83.0, name="冲动消费", dir="down", note="越来越少"),
        dict(t=88.0, name="账户余额", dir="up", note="越来越稳"),
    ]),
    dict(ch="c2", kind="media", t0=101.0, t1=105.0, src="person", lower=("人物中文名", "English Name", "身份 · 年份")),
    dict(ch="c2", kind="board", t0=106.0, t1=112.0, label="从今天开始", rows=[
        dict(checks=[(106.5, "开一个只进不出的账户"), (108.0, "工资日自动转账"), (109.5, "每月看一次")]),
    ]),
    dict(ch="c2", kind="finale", t0=170.0, t1=9999, rows=[(170.0, "存钱靠的不是意志力"), (173.0, "是一套[自动]的流程")],
         t_end=176.0, peak_t=173.0, end_lines=["先存", "再花"], end_q="你从哪个月开始？"),
]
