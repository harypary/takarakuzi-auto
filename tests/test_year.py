import re

import pytest

from src.astro.signs import ZODIAC_SIGNS
from src.astro.year import risshun, year_data, year_kanshi, year_kyusei
from src.content.compliance import find_ng
from src.content.year_article import build_year_general, build_year_love

FOREIGN = re.compile(r"[Ѐ-ӿ가-힯؀-ۿ]")


def test_year_kanshi_and_kyusei():
    assert (year_kanshi(2024), year_kyusei(2024)) == ("甲辰", "三碧木星")
    assert (year_kanshi(2026), year_kyusei(2026)) == ("丙午", "一白水星")
    assert (year_kanshi(2027), year_kyusei(2027)) == ("丁未", "九紫火星")
    assert risshun(2027).isoformat() == "2027-02-04"


def test_months_have_spread_and_lucky_days_cover_the_year():
    yd = year_data(ZODIAC_SIGNS[0], 2027)
    stars = [m["stars"] for m in yd["months"]]
    assert stars.count(5) == 3 and stars.count(2) == 2
    assert len({d["date"].month for d in yd["lucky_days"]}) >= 10   # 開運日が1年に散っている


@pytest.mark.parametrize("builder,minimum", [(build_year_general, 8800), (build_year_love, 8800)])
def test_year_articles_are_long_and_clean(builder, minimum):
    for sign in ZODIAC_SIGNS:
        article = builder(year_data(sign, 2027), "恋の星読み")
        whole = article.title + article.teaser + article.paid
        assert len(article.paid) >= minimum, f"{sign['name']}: {len(article.paid)}字"
        assert not FOREIGN.search(whole)
        assert find_ng(whole) == []
        assert "2027" in article.title and sign["name"] in article.title
