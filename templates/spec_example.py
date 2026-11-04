# Edit spec in SOURCE seconds (raw camera file). build.py maps to the cut timeline.

# Camera window modes. FULL = full-bleed speaker, SPLIT = data panel on top /
# speaker below, AVATAR = full graphic board with a circular speaker mask.
MODES = [
    (0.0, "FULL"),
    (10.75, "PIP_BL"), (22.95, "FULL"), (30.25, "GFX"),
    (32.45, "PIP_TR"), (38.85, "GFX"), (42.45, "PIP_TR"), (53.95, "FULL"),
    (77.55, "AVATAR"), (103.25, "FULL"), (107.45, "PIP_BL"), (118.95, "FULL"), (121.0, "PIP_BL"), (133.1, "GFX"), (136.55, "FULL"), (148.85, "GFX"),
    (153.85, "PIP_TL"), (171.35, "FULL"), (174.65, "AVATAR"), (189.25, "FULL"),
    (221.25, "AVATAR"), (237.25, "PIP_BL"), (246.45, "FULL"),
    (265.35, "PIP_TR"), (276.55, "FULL"), (281.85, "AVATAR"), (290.2, "FULL"), (292.3, "AVATAR"),
    (305.45, "FULL"), (312.55, "PIP_BL"), (326.2, "FULL"), (329.85, "PIP_BL"), (331.55, "FULL"), (354.2, "GFX"), (357.6, "FULL"),
]

# Punch-ins in FULL mode: (src start, scale, src end or None = until next punch/mode)
PUNCH = [
    (2.0, 1.0, None),
    (28.40, 1.16, 30.30),
    (63.10, 1.10, 64.95),
    (207.30, 1.12, 209.85),
    (259.20, 1.10, 265.0),
    (278.40, 1.14, 281.7),
    (340.70, 1.08, 345.4),
    (348.60, 1.18, 353.15),
    (140.90, 1.10, 143.60), (146.90, 1.08, 148.30), (192.55, 1.08, 194.60),
    (361.55, 1.20, 364),
]

CHAPTERS = [
    ("ch1", 0.0, "01", "一个现象"),
    ("ch2", 77.55, "02", "哑铃结构"),
    ("ch3", 103.25, "03", "出钱人的账本"),
    ("ch4", 189.25, "04", "确定性"),
    ("ch5", 264.0, "05", "你的行业"),
]

# Caption text corrections: ASR text -> what was said / proper names.
FIX = [
    ("你每天刷短剧的那两个小时和一个拿过奖的演员,那没有戏拍,其实说的是同一件事。",
     "你每天刷短剧的那两个小时，和一个拿过奖的演员没有戏拍，其实说的是同一件事。"),
    ("八千多亿分钟", "8000多亿分钟"), ("爱忧藤", "爱优腾"),
    ("董子健刚刚拿了这个年度优秀艺人", "董子健刚刚拿了年度优秀影人"),
    ("刘浩然", "刘昊然"), ("陈骁很多的演员都都说", "程潇，很多演员都说"),
    ("我自己的当情很空", "我自己的档期很空"),
    ("就是头部演员的一篇", "就是头部演员"),
    ("一部AI做一部短剧", "用AI做一部短剧"), ("50分之一", "五十分之一"),
    ("切什么", "而且"), ("日行", "日薪"), ("五万十万", "5万、10万"),
    ("他是在升职的", "他是在升值的"), ("被记载了", "被记在了"), ("演技被记载了什么", "演技被记在了哪"),
    ("我能报一部", "我能爆一部"), ("报五部", "爆五部"),
    ("你都回答一个问题", "你都要回答一个问题"),
    ("残屎", "蚕食"), ("没钱可败", "没戏可拍"), ("没戏可赚", "没钱可赚"),
    ("站在了成本那里来", "站在了成本那一栏"), ("下城市场", "下沉市场"),
    ("档口", "当口"), ("而是在中间", "而不是在中间"), ("找不到背了", "找不到北了"),
    ("那钱去了哪呢", "那钱去了哪呢？"), ("所以最先被挤出去的是什么", "所以最先被挤出去的是什么？"),
]

KEYWORDS = ["演技", "票房", "流量", "成本", "确定性", "AI", "中间", "哑铃", "杠铃", "红果短剧",
            "8000多亿分钟", "3.8倍", "75%", "八成", "500块", "上亿", "2000多万", "升值", "贬值",
            "收入", "打工人", "哪一头", "蚕食", "下沉市场", "手艺"]

L, R = "[", "{"  # rich text: [lime] {red}

# ---- cards -------------------------------------------------------------
# Every time is SOURCE seconds. zone is inferred from the mode at t0.
CARDS = [
  # CH1 -- hook
  dict(ch="ch1", kind="hook", t0=2.0, t1=10.55, rows=[
      dict(t=2.0, text="每天刷短剧的 [2小时]"),
      dict(t=4.78, text="拿过奖的演员 {没戏拍}"),
      dict(t=8.60, stamp="其实是同一件事"),
  ]),
  dict(ch="ch1", kind="news", id="hongguo", t0=10.9, t1=16.0, label="DATA FEED · 01", hl=[12.9]),
  dict(ch="ch1", kind="stat", t0=16.0, t1=22.7, label="红果短剧 · 月使用总时长", tag="据公开报道",
       pre="", num=8000, suf="多亿分钟", t_num=16.05,
       bars=dict(t=19.6, label="≈ 爱奇艺 + 腾讯视频 + 优酷 加起来的", mult="3.8×")),
  dict(ch="ch1", kind="board", t0=23.3, t1=28.35, label="TREND · 2026", rows=[
      dict(t=23.4, kv=("看剧的人", "[越来越多 ↑]")),
      dict(t=25.85, kv=("演员的戏", "{越来越少 ↓}")),
  ]),
  dict(ch="ch1", kind="question", t0=28.45, t1=30.3, text="钱去哪了？"),
  dict(ch="ch1", kind="titlecard", t0=30.3, t1=32.4, kicker="CH.01 · 微博电影之夜", title="演员在[求工作]", en="Actors looking for work"),
  dict(ch="ch1", kind="news", id="dzj", t0=32.6, t1=38.75, label="2026.06.14 · 微博电影之夜", hl=[]),
  dict(ch="ch1", kind="behind", src="dongzijian", t0=38.9, t1=42.4, words=["最近", "[很空]"], pos="50% 18%",
       lower=("董子健", "Dong Zijian", "年度优秀影人")),
  dict(ch="ch1", kind="news", id="dzj", t0=42.55, t1=53.85, label="2026.06.14 · 微博电影之夜", hl=[42.6, 44.0]),
  dict(ch="ch1", kind="pill", t0=48.9, t1=53.8, text="程潇：[档期很空]", t_in=50.7),
  dict(ch="ch1", kind="board", t0=54.1, t1=64.9, label="PROFILE · 头部演员", rows=[
      dict(checks=[(55.1, "有作品"), (57.0, "有奖"), (57.7, "有口碑"), (60.3, "有票房")]),
      dict(t=61.4, stamp="{连他们都在找活干}"),
  ]),
  dict(ch="ch1", kind="question", t0=65.05, t1=68.6, text="影视行业不行了？"),
  dict(ch="ch1", kind="board", t0=70.85, t1=77.4, label="DATA · 看剧时长", rows=[
      dict(t=70.9, kv=("人们花在看剧上的时间", "[一直在涨 ↗]")),
      dict(t=74.15, text="钱和注意力都在 只是 [换了地方]"),
  ]),
  # CH2 -- dumbbell
  dict(ch="ch2", kind="dumbbell", t0=77.7, t1=103.1, variant="intro",
       t_build=78.75, left_t=81.1, left_items=[(83.2, "验证过 · 能百分百赚钱"), (87.8, "爆款 IP"), (89.25, "有号召力的名字"), (91.6, "顶流明星")],
       right_t=93.2, right_items=[(96.0, "低成本短剧"), (97.7, "AI 漫剧")],
       grow_t=99.3, thin_t=100.9, left_label="确定能赚钱", right_label="成本极低", mid_label="中间 · 越来越细"),
  # CH3 -- ledger
  dict(ch="ch3", kind="news", id="pay", t0=107.6, t1=111.1, label="片酬 · 长剧这一端", hl=[109.9]),
  dict(ch="ch3", kind="stat2", t0=111.2, t1=118.9, label="头部演员 · 一部剧报价",
       a=("巅峰期", "上亿", 115.3), b=("现在", "2000多万", 117.1)),
  dict(ch="ch3", kind="news", id="sixth", t0=121.1, t1=127.6, label="短剧这一端 · AI 工厂", hl=[]),
  dict(ch="ch3", kind="pill", t0=125.4, t1=127.6, text="[3天] 出一部", t_in=126.6),
  dict(ch="ch3", kind="news", id="hengdian", t0=127.75, t1=133.05, label="横店 · 2026", hl=[]),
  dict(ch="ch3", kind="pill2", t0=130.9, t1=133.05, items=[(131.2, "真人短剧开机量", "{−75%}")]),
  dict(ch="ch3", kind="media", src="hengdian", t0=133.15, t1=136.5),
  dict(ch="ch3", kind="number", t0=133.9, t1=136.5, t_in=134.4, label="横店影棚空置率", value="78", unit="%", en="Studio vacancy · reported"),
  dict(ch="ch3", kind="swap", t0=136.8, t1=148.6),
  dict(ch="ch3", kind="cascade", t0=148.9, t1=153.75, items=[
      (149.0, "assets/news/hongguo.png"), (149.7, "assets/news/dzj.png"), (150.4, "assets/news/pay.png"),
      (151.1, "assets/news/hengdian.png"), (151.8, "assets/news/face.png"), (152.5, "assets/news/sixth.png")]),
  dict(ch="ch3", kind="trend", t0=154.0, t1=171.2, label="同一批短剧演员", rows=[
      dict(t=154.6, name="拍摄日薪", dir="down", note="{大幅下滑}"),
      dict(t=162.1, name="品牌合作", dir="up", note="[快速增长]"),
      dict(t=168.0, name="商务报价", dir="up", note="[逐年走高]"),
  ]),
  dict(ch="ch3", kind="ledger", t0=174.75, t1=189.1, flow_t=174.8, up_t=175.3, down_t=177.4,
       book_t=180.7, skill_t=183.0, traffic_t=186.4),
  # CH4 -- certainty
  dict(ch="ch4", kind="grid", t0=189.45, t1=201.5, t_grid=195.6, t_one=198.0, t_five=199.3, t_ok=200.7),
  dict(ch="ch4", kind="question2", t0=201.6, t1=209.85, lead=(203.5, "行业收紧后 每一分钱都要回答"),
       q=[(206.1, "[确定性] 的回报？")]),
  dict(ch="ch4", kind="board", t0=209.95, t1=215.25, label="演技 ≠ 赚钱", rows=[
      dict(t=211.3, kv=("演技", "让一部戏 [变得更好]")),
      dict(t=213.4, kv=("但是", "{没法保证赚钱}")),
  ]),
  dict(ch="ch4", kind="board", t0=215.35, t1=221.1, label="WHO GETS PAID", rows=[
      dict(t=215.4, text="谁能给出 [确定性]"),
      dict(t=217.5, text="谁就是 [当下赚钱的人]"),
  ]),
  dict(ch="ch4", kind="dumbbell", t0=221.4, t1=237.1, variant="squeeze",
       t_build=221.5, tags=[(222.45, "有手艺"), (223.5, "有作品"), (224.1, "有演技"), (226.6, "✗ 带不来确定性")],
       left_push=(231.6, "更便宜的短剧演员"), right_push=(234.42, "AI 慢慢蚕食"),
       left_label="确定性", right_label="低成本", mid_label="最先被挤出去的"),
  dict(ch="ch4", kind="news", id="face", t0=237.4, t1=246.35, label="AI 数字人 · 人脸授权", hl=[239.6]),
  dict(ch="ch4", kind="pill", t0=243.2, t1=246.35, text="起步价 [¥500]", t_in=244.6),
  dict(ch="ch4", kind="board", t0=250.45, t1=259.1, label="定价逻辑", rows=[
      dict(t=251.8, text="被当成 [演员] 来定价"),
      dict(t=254.9, kv=("你就站在了", "{成本那一栏}")),
  ]),
  dict(ch="ch4", kind="chapter", t0=259.3, t1=263.9, num="05", title="不止是影视行业"),
  # CH5 -- your industry
  dict(ch="ch5", kind="jobs", t0=265.5, t1=276.4, t_head=265.6,
       items=[(270.0, "写文案"), (270.9, "做设计"), (271.5, "写代码"), (272.1, "剪辑")], t_foot=273.4),
  dict(ch="ch5", kind="question2", t0=276.7, t1=281.7, lead=(276.75, "在你的行业里"),
       q=[(279.7, "什么是 演技？"), (280.85, "什么是 [票房]？")]),
  dict(ch="ch5", kind="versus", t0=282.0, t1=305.3,
       left=[(283.1, "埋头把做事能力练到极致"), (286.3, "成为最好的打工人"), (288.75, "{价格由别人来定}")],
       right_t=292.3, right=[(292.4, "别人直接愿意为你的结果付钱"), (295.75, "客户"), (296.96, "渠道"), (298.1, "名字"), (299.75, "关键环节")],
       left_foot=(301.6, "越来越便宜 ↓"), right_foot=(304.1, "越来越贵 ↑")),
  dict(ch="ch5", kind="board", t0=305.6, t1=312.45, label="SELF CHECK", rows=[
      dict(t=306.0, text="站在这个时代的当口"),
      dict(t=309.0, text="想清楚：你卡在 [哪一个环节]"),
  ]),
  dict(ch="ch5", kind="dumbbell", t0=312.7, t1=331.45, variant="choose",
       t_build=312.75, left_label="往上走", right_label="往下走",
       left_items=[(319.1, "成为流量和赚钱本身的代名词")], right_items=[(321.6, "进入下沉市场")],
       ok_t=325.1, mid_t=329.95, mid_label="最难受：上不去 下不来", left_t=319.0, right_t=321.5),
  dict(ch="ch5", kind="board", t0=331.7, t1=340.75, label="RESTRUCTURE", rows=[
      dict(t=332.0, text="巨变时 可能赚了一波钱"),
      dict(t=336.0, text="行业 [被重新解构] 的时候"),
  ]),
  dict(ch="ch5", kind="board", t0=340.85, t1=345.3, label="NOT JUST FILM", rows=[
      dict(t=340.9, kv=("影视行业", "是这样")),
      dict(t=343.75, kv=("任何一个行业", "[都会是这样]")),
  ]),
  dict(ch="ch5", kind="montage", t0=354.2, t1=357.6, mono=True,
       items=[(354.2, "hengdian"), (355.3, "dongzijian"), (356.4, "hengdian")]),
  dict(ch="ch5", kind="finale", t0=345.6, t1=364.0, rows=[
      (346.6, "你现在就要清楚"), (348.7, "你在 [哪一头]"), (350.6, "往那个方向 具体地走"),
      (353.25, "{而不是在中间}"), (357.0, "等着被 AI 蚕食"),
  ], t_end=361.6),
]
