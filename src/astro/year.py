"""1年間の運勢データ（年の干支・九星、月ごとの流れ、山と谷の月、年間の開運日）

月ごとの数値は、その月の毎日の運勢スコア（src.astro.love.period_data）の平均から出す。
同じ星座・同じ年なら、何度計算しても同じ結果になる。
"""

import calendar
from datetime import date, timedelta

from src.astro.love import period_data
from src.astro.signs import SUB_THEMES
from src.koyomi import JIKKAN, JUNISHI, koyomi

KYUSEI_NAMES = ["", "一白水星", "二黒土星", "三碧木星", "四緑木星", "五黄土星", "六白金星", "七赤金星", "八白土星", "九紫火星"]


def year_kanshi(year: int) -> str:
    """その年の干支（立春から切り替わる）"""
    index = (year - 4) % 60
    return JIKKAN[index % 10] + JUNISHI[index % 12]


def year_kyusei(year: int) -> str:
    """その年の九星（年盤の中宮。立春から切り替わる）"""
    total = sum(int(c) for c in str(year))
    while total > 9:
        total = sum(int(c) for c in str(total))
    star = 11 - total
    if star > 9:
        star -= 9
    return KYUSEI_NAMES[star]


def month_data(sign: dict, year: int, month: int) -> dict:
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    data = period_data(sign, start, end)
    return {
        "month": month,
        "start": start,
        "end": end,
        "average": data["average"],
        "best_day": data["best_days"][0],
        "second_day": data["best_days"][-1],
        "caution_day": data["caution_day"],
        "moon_events": data["moon_events"],
        "sub_theme": SUB_THEMES[month % len(SUB_THEMES)],
        "keyword": data["keywords"][0],
        "action": data["action"],
        "days": data["days"],
    }


# 12か月の順位から付ける星の数（毎日の点数を平均すると差が均されるため、年の中での相対で表す）
STARS_BY_RANK = [5, 5, 5, 4, 4, 4, 3, 3, 3, 3, 2, 2]


def _month_strength(m: dict) -> tuple:
    high_days = sum(1 for d in m["days"] if d["score"] >= 4)
    return (m["average"], high_days)


def year_data(sign: dict, year: int) -> dict:
    months = [month_data(sign, year, m) for m in range(1, 13)]
    ranked = sorted(months, key=lambda m: (tuple(-v for v in _month_strength(m)), m["month"]))
    for rank, m in enumerate(ranked):
        m["stars"] = STARS_BY_RANK[rank]

    # 年間の開運日：天赦日はすべて。そのほかは各月から1日ずつ（吉日が重なり、星の多い日）
    tensha, lucky = [], []
    for m in months:
        for day in m["days"]:
            if "天赦日" in day["ko"]["lucky_days"]:
                tensha.append(day)
        candidates = [d for d in m["days"] if d["ko"]["lucky_days"] and "天赦日" not in d["ko"]["lucky_days"]]
        if candidates:
            lucky.append(max(candidates, key=lambda d: (d["score"], len(d["ko"]["lucky_days"]), -d["date"].day)))

    whole = period_data(sign, date(year, 1, 1), date(year, 1, 31))  # 相性・行動など星座ごとの固定的な要素
    return {
        "sign": sign,
        "year": year,
        "kanshi": year_kanshi(year),
        "kyusei": year_kyusei(year),
        "months": months,
        "peaks": sorted(ranked[:3], key=lambda m: m["month"]),
        "lows": sorted(ranked[-2:], key=lambda m: m["month"]),
        "average": sum(m["average"] for m in months) / 12,
        "tensha_days": tensha,
        "lucky_days": sorted(lucky, key=lambda d: d["date"]),
        "compat": whole["compat"],
        "color": whole["color"],
        "item": whole["item"],
        "place": whole["place"],
        "lucky_word": whole["lucky_word"],
    }


def risshun(year: int) -> date:
    """立春の日（太陽黄経315度）。年の干支・九星が切り替わる日"""
    d = date(year, 2, 1)
    while koyomi(d)["setsu_month_name"].startswith("丑"):
        d += timedelta(days=1)
    return d
