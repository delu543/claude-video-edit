# 完整示例（v2.0 频道外观）：《走量 · 成长的排除法》，4:53。真实素材 clip、列表卡、对比柱、标题卡、结尾卡都有。
# 时间是那条原片的秒数，只用来参考写法，不要照抄内容。
# 《走量》（2026-11-04 原片 copy_30076C51…MOV，5:16）。所有时间都是原片秒数。
# 方向（用户 2026-11-04）：真人口播为主；频道统一的 editorial 包；定制来自真实素材（Mixkit 视频、Commons 照片、维基原文）；
# 节奏对标小Lin说：开头快、中段稳、结尾再收。

STYLE = dict(preset="explainer", captions="clean", sfx="music-led", cut="hard", package="editorial", tag=("走量", "成长的排除法"))

MODES = [
    (0.0, "FULL"),
    (4.0, "PIP_TR"),            # 两组：真实陶艺画面
    (13.3, "PIP_TR"),           # 学期结束：最好的陶罐
    (19.0, "FULL"),             # 这是为什么？
    (20.0, "GFX"),              # 标题卡
    (23.5, "FULL"),             # 出处：《艺术与恐惧》
    (29.6, "PIP_TR"),           # 数量组在拉坯
    (36.6, "FULL"),             # 质量组
    (43.1, "PIP_TR"),           # 交上来的黏土
    (49.1, "FULL"),             # 问题出在这
    (54.0, "PIP_TR"),           # 迷恋学习方法
    (60.0, "PIP_TL"),           # 计划表
    (65.0, "FULL"),
    (72.3, "AVATAR"),           # 两个致命前提
    (79.6, "FULL"), (83.3, "AVATAR"),
    (85.0, "FULL"),             # 适合大多数人的方法？
    (90.1, "PIP_TR"),           # 大量做事
    (101.3, "FULL"),
    (104.1, "PIP_TR"),          # 短期高强度
    (111.6, "FULL"),
    (116.0, "PIP_TL"),          # 游戏任务线
    (124.2, "AVATAR"),          # 素材与密度
    (128.0, "FULL"), (129.4, "AVATAR"),
    (133.6, "PIP_TR"),          # 敏感度
    (139.4, "FULL"),
    (145.2, "PIP_BL"),          # 链路跑一遍
    (150.9, "GFX"),             # 走量
    (153.8, "PIP_TR"),          # 游泳
    (158.7, "FULL"),
    (164.0, "PIP_TR"),          # 篮球命中率
    (170.8, "FULL"),
    (173.5, "AVATAR"),          # 10 vs 1000
    (182.1, "PIP_TL"),          # 第 1000 球
    (185.0, "FULL"),
    (187.9, "PIP_TR"),          # 运气
    (195.9, "FULL"),
    (199.0, "FULL"),            # 排除法（章节卡，人在画面里）
    (201.6, "PIP_TR"),
    (207.8, "FULL"),            # 复盘烙在脑子里
    (213.8, "PIP_TR"),          # 划掉错误选项
    (217.6, "GFX"),             # 爱迪生
    (220.5, "PIP_TR"),          # 灯丝
    (224.3, "PIP_TR"),          # 维基原文
    (228.1, "FULL"),
    (233.3, "PIP_BL"),          # 犯错概率往下掉
    (242.5, "FULL"),
    (247.5, "PIP_TR"),          # 肌肉
    (254.0, "PIP_TL"),
    (257.4, "FULL"),
    (268.8, "PIP_TR"),          # 顿悟
    (277.6, "FULL"),
    (284.1, "AVATAR"),          # 黑箱
    (295.3, "FULL"),
    (298.1, "GFX"),             # 一直在做
    (304.0, "FULL"),
]

PUNCH = [
    (2.3, 1.08, 4.0),
    (19.05, 1.14, 20.0),
    (52.2, 1.12, 54.0),
    (68.7, 1.12, 72.3),
    (87.8, 1.14, 90.1),
    (170.9, 1.12, 173.5),
    (210.9, 1.12, 213.8),
    (242.6, 1.12, 247.5),
    (303.9, 1.14, 307.4),
]

CHAPTERS = [
    ("c0", 0.0, "00", "陶艺课的实验"),
    ("c1", 28.1, "01", "数量组和质量组"),
    ("c2", 54.0, "02", "迷恋规划"),
    ("c3", 90.0, "03", "走量"),
    ("c4", 152.2, "04", "样本量"),
    ("c5", 199.0, "05", "排除法"),
    ("c6", 242.5, "06", "大脑像肌肉"),
    ("c7", 277.6, "07", "黑箱"),
]

FIX = [
    ("按照质量大分只教一件", "按照质量打分，只交一件"),
    ("做的最好的那些陶罐", "做得最好的那些陶罐"),
    ("质量组的同学呢", "数量组的同学呢"),          # 28.8 s：重识别为"数量组"（拉坯、扔掉再来的是数量组）
    ("拉胚", "拉坯"),
    ("完美的讨论", "完美的陶罐"),
    ("很难做掉的", "很难做到的"),
    ("就是力快速的去成长", "就是快速地去成长"),
    ("下口腔几口水", "下去呛几口水"),
    ("爱迪山", "爱迪生"),
    ("去找登丝", "去找灯丝"),
    ("不,其每一次都是", "不，其实每一次都是"),
    ("那肌肉它是管你什么", "那肌肉它只管你练了多少组"),   # 重识别补全
    ("他指认的是什么", "它只认的是什么"),
    ("灵光一线", "灵光一现"),
    ("陶一克", "陶艺课"),
    ("陶冠", "陶罐"),
    ("我对于我们来说", "那对于我们来说"),
]

KEYWORDS = []

BGM = dict(src="assets/bgm/track.mp3", volume=0.42, start=0, carve=0.8)   # HeyGen ec10b549，-17.9 LUFS；抬高后由 carve 在人声处让位

CARDS = [
    # ---- 00 陶艺课的实验
    dict(ch="c0", kind="clip", t0=4.0, t1=9.0, items=[(4.0, "wheel_center", 0.5), (5.72, "two_mold", 1.0), (7.34, "vase_throw", 2.0)], label="一组 · 按[数量]打分", label_t=5.72),
    dict(ch="c0", kind="clip", t0=9.0, t1=13.3, src="hands_shape", start=0.0, label="一组 · 按[质量]打分 · 只交一件", label_t=9.3),
    dict(ch="c0", kind="clip", t0=13.3, t1=19.0, items=[(13.3, "vase_tool", 1.0), (14.48, "pot_hold", 0.0)], label="最好的陶罐 · 全出自[数量组]", label_t=16.82),
    dict(ch="c0", kind="titlecard", t0=20.0, t1=23.5, kicker="一个陶艺课实验", title="[做得多]赢了想得多", en="Quantity beats overthinking"),
    dict(ch="c0", kind="hook", t0=24.6, t1=28.0, rows=[
        dict(t=24.9, text="出自《[艺术与恐惧]》"),
    ]),
    # ---- 01 数量组和质量组
    dict(ch="c1", kind="clip", t0=29.6, t1=36.6, items=[(29.6, "two_mold", 0.5), (31.56, "vase_throw", 0.0), (33.16, "hands_shape", 3.0)],
         label="做坏一个 扔掉 · [再来一个]", label_t=31.56),
    dict(ch="c1", kind="board", t0=37.6, t1=43.0, label="质量组", rows=[
        dict(t=38.18, text="一开始就想：做出[完美]的陶罐"),
        dict(t=41.88, text="想了一个学期"),
    ]),
    dict(ch="c1", kind="clip", t0=43.1, t1=49.1, src="vase_tool", start=0.0, label="一套理论 + 一块{不够完美}的黏土", label_t=45.6),
    # ---- 02 迷恋规划
    dict(ch="c2", kind="clip", t0=54.0, t1=60.0, items=[(54.0, "notes_chart", 0.0), (57.12, "desk_books", 0.0)],
         label="迷恋[学习方法] · 迷恋[长期规划]", label_t=54.4),
    dict(ch="c2", kind="board", t0=59.1, t1=64.9, label="我的计划", rows=[
        dict(checks=[(60.54, "下个月"), (61.3, "下个季度"), (62.18, "每日目标")]),
    ]),
    dict(ch="c2", kind="board", t0=72.4, t1=85.0, label="两个致命前提", rows=[
        dict(t=73.44, text="准确[预判未来]", strike=83.5),
        dict(t=75.76, text="很长时间里 [始终如一]", strike=83.75),
        dict(t=84.0, stamp="大多数人 一条都做不到"),
    ]),
    # ---- 03 走量
    dict(ch="c3", kind="clip", t0=90.1, t1=101.3, items=[(90.1, "wheel_woman", 0.0), (95.0, "two_mold", 3.5), (97.96, "vase_throw", 4.0)],
         label="[一口气] 全部做一遍", label_t=99.5),
    dict(ch="c3", kind="board", t0=104.2, t1=111.6, label="提升认知这件事", rows=[
        dict(t=104.5, text="一口吃不成胖子？", strike=107.6),
        dict(t=107.76, big="[短期高强度]"),
        dict(t=109.7, text="往往最管用"),
    ]),
    dict(ch="c3", kind="clip", t0=116.0, t1=124.2, src="game_hands", start=0.0, rate=0.8, label="做完任务：体力 [+1] 技能 [+1]", label_t=120.18),
    dict(ch="c3", kind="board", t0=123.2, t1=133.6, label="一个领域需要的", rows=[
        dict(checks=[(124.7, "创造力"), (126.76, "判断力"), (127.5, "格局")]),
        dict(t=129.5, text="都是[素材]"),
        dict(t=131.9, text="攒到一定密度 才冒出来"),
    ]),
    dict(ch="c3", kind="hook", t0=133.7, t1=139.4, rows=[
        dict(t=134.0, text="冒出来的东西"),
        dict(t=136.32, text="叫 [敏感度]"),
    ]),
    dict(ch="c3", kind="hook", t0=140.6, t1=144.3, rows=[
        dict(t=141.58, text="只能用[精力]去换"),
    ]),
    dict(ch="c3", kind="board", t0=144.4, t1=150.9, label="比如", rows=[
        dict(t=145.8, kv=("前因", "后果")),
        dict(t=146.6, kv=("上游", "下游")),
        dict(t=147.54, text="整条链路 [彻底跑一遍]"),
    ]),
    dict(ch="c3", kind="titlecard", t0=150.9, t1=153.8, kicker="成长的第一件事", title="[走量]", en="Volume first"),
    # ---- 04 样本量
    dict(ch="c4", kind="clip", t0=153.8, t1=158.7, items=[(153.8, "swim_splash", 0.0), (155.92, "underwater", 0.0)],
         label="100 个教程 < [下水呛几口水]", label_t=155.92),
    dict(ch="c4", kind="hook", t0=161.6, t1=164.0, rows=[
        dict(t=161.82, text="[样本量]的积累"),
    ]),
    dict(ch="c4", kind="clip", t0=164.0, t1=170.8, src="shooter", start=0.0, rate=0.9, label="命中率 · 短期很难改变", label_t=166.58),
    dict(ch="c4", kind="stat2", t0=173.6, t1=179.3, label="能改变的：出手次数", heights=(12, 100), a=("别人 · 一天", "10 个", 173.56), b=("你 · 一天", "1000 个", 175.72)),
    dict(ch="c4", kind="hook", t0=179.4, t1=182.1, rows=[
        dict(t=179.46, text="进的球 [远远超过]"),
    ]),
    dict(ch="c4", kind="clip", t0=182.1, t1=185.0, src="hoop", start=0.0, label="投到第 1000 个 · 手感[已经变了]", label_t=183.62),
    dict(ch="c4", kind="clip", t0=187.9, t1=195.9, src="rain_lake", start=0.0, label="被运气砸中的[面积] 可以放大", label_t=191.08),
    # ---- 05 排除法
    dict(ch="c5", kind="chapter", t0=199.1, t1=201.6, num="进步的本质", title="排除法"),
    dict(ch="c5", kind="hook", t0=201.7, t1=207.8, rows=[
        dict(t=201.9, text="没有两件完全一样的事"),
        dict(t=204.88, text="做成一次 可能只是[运气好]"),
    ]),
    dict(ch="c5", kind="hook", t0=210.6, t1=213.7, rows=[
        dict(t=210.92, text="复盘 烙在[脑子里]"),
    ]),
    dict(ch="c5", kind="board", t0=213.9, t1=217.6, label="错误选项", rows=[
        dict(t=214.0, text="选项 A", strike=214.7),
        dict(t=214.25, text="选项 B", strike=215.3),
        dict(t=214.5, text="选项 C", strike=215.9),
        dict(t=216.3, stamp="永久划掉"),
    ]),
    dict(ch="c5", kind="media", t0=217.6, t1=220.5, src="edison", lower=("托马斯·爱迪生", "Thomas Edison", "发明家 · 1878 年")),
    dict(ch="c5", kind="clip", t0=220.5, t1=224.3, items=[(220.5, "filament", 0.0), (222.78, "filament2", 0.0)],
         label="试了[几千种]材料 → 碳化竹丝", label_t=222.78),
    dict(ch="c5", kind="news", id="edison", t0=224.3, t1=228.1, label="维基百科原文", hl=[224.9, 226.0]),
    dict(ch="c5", kind="trend", t0=231.3, t1=242.5, label="踩过的坑足够多", rows=[
        dict(t=233.94, name="同一个坑", dir="down", note="下一次不再踩"),
        dict(t=237.42, name="犯错概率", dir="down", note="一路往下掉"),
    ]),
    # ---- 06 大脑像肌肉
    dict(ch="c6", kind="clip", t0=247.5, t1=254.0, items=[(247.5, "barbell", 0.0), (250.48, "kettlebell", 0.0)],
         label="大脑的成长 ≈ [肌肉量]", label_t=250.48),
    dict(ch="c6", kind="clip", t0=254.0, t1=257.4, src="ropes", start=0.0, label="肌肉只管你[练了多少组]", label_t=254.3),
    dict(ch="c6", kind="board", t0=257.6, t1=261.0, label="和这个没关系", rows=[
        dict(t=257.7, text="哪天突然想通", strike=259.94),
    ]),
    dict(ch="c6", kind="hook", t0=263.5, t1=268.7, rows=[
        dict(t=263.76, text="大脑只认 多少次"),
        dict(t=265.78, text="[真实、硬核]的刺激"),
    ]),
    dict(ch="c6", kind="clip", t0=268.8, t1=277.6, items=[(268.8, "sparks", 0.0), (272.82, "coal_fire", 0.0)],
         label="顿悟 = 刺激[攒满]后的自然结果", label_t=272.82),
    # ---- 07 黑箱
    dict(ch="c7", kind="hook", t0=277.8, t1=282.0, rows=[
        dict(t=277.9, text="{别}把成长"),
        dict(t=280.0, text="排进长期日历"),
    ]),
    dict(ch="c7", kind="board", t0=282.1, t1=295.3, label="成长、成功都是黑箱", rows=[
        dict(t=284.64, text="没有一条确定的直线"),
        dict(t=288.28, text="足够多的试错"),
        dict(t=291.28, text="排除足够多的错误选项"),
        dict(t=293.46, big="剩下的路 就是[对的]"),
    ]),
    dict(ch="c7", kind="clip", t0=298.1, t1=304.0, items=[(298.1, "wheel_woman", 4.0), (300.28, "vase_tool", 3.0), (301.82, "hands_shape", 5.0), (303.2, "vase_throw", 6.0)],
         label="他们只是 [一直在做]", label_t=301.82),
    dict(ch="c7", kind="finale", t0=307.5, t1=9999, rows=[(307.52, "对于我们来说"), (309.0, "每个人的成长"), (311.84, "都是一样的")],
         t_end=312.84, peak_t=309.0, end_lines=["做得多的人", "赢了想得多的人"], end_q="走量"),
]
