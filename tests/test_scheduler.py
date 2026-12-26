from datetime import date, datetime

from scripts.run_scheduler import due_tasks, is_intensive_week, plan
from src.love_config import MAX_PUBLISH_PER_DAY, MAX_PUBLISH_PER_HOUR, PRODUCTS


def _count(tasks, product):
    return sum(1 for t in tasks if t.product == product)


def test_daily_today_and_tomorrow_until_evening():
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 14, 0))  # 水曜の昼
    days = sorted({t.start for t in tasks if t.product == "daily"})
    assert days == [date(2026, 11, 18), date(2026, 11, 19)]
    night = due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 22, 0))
    assert sorted({t.start for t in night if t.product == "daily"}) == [date(2026, 11, 19)]


def test_weekly_is_posted_ahead_from_tuesday():
    tuesday = due_tasks(high_price_only=False, now=datetime(2026, 11, 17, 10, 0))
    weekly_starts = {t.start for t in tuesday if t.product == "weekly"}
    assert date(2026, 11, 23) in weekly_starts       # 翌週分を前倒し
    assert date(2026, 11, 16) in weekly_starts       # 今週分も火曜までは遅れて出せる
    wednesday = due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 10, 0))
    assert {t.start for t in wednesday if t.product == "weekly"} == {date(2026, 11, 23)}


def test_summary_on_tuesday_and_friday():
    monday = due_tasks(high_price_only=False, now=datetime(2026, 11, 16, 10, 0))
    assert [t.start for t in monday if t.product == "summary"] == [date(2026, 11, 17)]
    assert _count(due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 10, 0)), "summary") == 0


def test_intensive_only_for_even_iso_weeks():
    assert is_intensive_week(date(2026, 11, 9))       # ISO 46
    assert not is_intensive_week(date(2026, 11, 16))  # ISO 47
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 10, 0))
    assert {t.start for t in tasks if t.product == "intensive"} == {date(2026, 11, 23)}


def test_december_switches_to_year_readings():
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 12, 2, 10, 0))
    assert _count(tasks, "intensive") == 0               # 12月は集中鑑定を休む
    assert _count(tasks, "year_general") == 12
    assert _count(tasks, "year_love") == 12
    assert {t.start for t in tasks if t.product.startswith("year_")} == {date(2027, 1, 1)}


def test_january_resumes_intensive_and_ends_year_readings():
    tasks = due_tasks(high_price_only=False, now=datetime(2027, 1, 12, 10, 0))
    assert _count(tasks, "year_general") == 0
    assert _count(tasks, "intensive") == 12              # 1/11（ISO 2）開始の分


def test_plan_prioritizes_high_price():
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 12, 2, 10, 0))
    chosen = plan(tasks, high_price_only=False, day_used=0, hour_used=0)
    assert len(chosen) == MAX_PUBLISH_PER_HOUR
    assert all(PRODUCTS[t.product].price == 1980 for t in chosen)
    # 同じ星座の総合と恋愛が交互に並ぶ
    assert [t.product for t in chosen[:2]] == ["year_general", "year_love"]


def test_plan_orders_weekly_before_daily():
    tasks = [t for t in due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 10, 0)) if t.product in ("daily", "weekly")]
    chosen = plan(tasks, high_price_only=False, day_used=0, hour_used=0)
    assert all(t.product == "weekly" for t in chosen)


def test_plan_respects_caps():
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 11, 18, 10, 0))
    assert plan(tasks, high_price_only=False, day_used=MAX_PUBLISH_PER_DAY, hour_used=0) == []
    assert plan(tasks, high_price_only=False, day_used=0, hour_used=MAX_PUBLISH_PER_HOUR) == []
    assert len(plan(tasks, high_price_only=False, day_used=MAX_PUBLISH_PER_DAY - 2, hour_used=0)) == 2


def test_intensive_starting_in_december_is_paused_even_in_november():
    tasks = due_tasks(high_price_only=False, now=datetime(2026, 11, 30, 15, 0))   # 12/7（ISO 50）開始の回は11月中でも出さない
    assert _count(tasks, "intensive") == 0


def test_high_price_mode_posts_only_1980_one_per_run():
    # 年間記事（12月の臨時企画）は公開済みなので除く
    tasks = [t for t in due_tasks(datetime(2026, 12, 26, 10, 0)) if not t.product.startswith("year_")]
    assert tasks and all(PRODUCTS[t.product].price >= 1980 for t in tasks)
    assert {t.product for t in tasks} >= {"concern_fukuen", "concern_kekkon"}
    chosen = plan(tasks, day_used=0, hour_used=0)
    assert len(chosen) == 1                                  # 1回1本
    assert chosen[0].product == "concern_fukuen"             # テーマ順の先頭から
    assert plan(tasks, day_used=3, hour_used=0) == []        # 1日3本まで


def test_high_price_mode_puts_intensive_before_evergreen():
    tasks = [t for t in due_tasks(datetime(2027, 1, 6, 10, 0)) if not t.product.startswith("year_")]
    chosen = plan(tasks, day_used=0, hour_used=0)
    assert chosen[0].product == "intensive"
