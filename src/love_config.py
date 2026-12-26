"""恋愛占いアカウントの設定（商品・価格・投稿スケジュール）"""

from dataclasses import dataclass
from datetime import date

BRAND = "恋の星読み"  # 記事タイトル末尾とカバーに入る名前（表示名: 恋の星読み｜12星座の恋愛占い）
NOTE_URLNAME = "koi_hoshiyomi"  # note アカウントの ID（https://note.com/koi_hoshiyomi）


@dataclass(frozen=True)
class Product:
    key: str
    name: str
    price: int
    per_sign: bool          # True = 12星座それぞれ1本、False = 全星座まとめ1本
    period_days: int        # 対象期間の長さ
    builder: str            # src.content.love_article の関数名


PRODUCTS = {
    "daily": Product("daily", "今日の恋愛運", 300, True, 1, "build_daily"),
    "weekly": Product("weekly", "週間恋愛運", 980, True, 7, "build_weekly"),
    "intensive": Product("intensive", "2週間の恋愛集中鑑定", 1980, True, 14, "build_intensive"),
    "summary": Product("summary", "12星座の恋愛運ランキング", 500, False, 3, "build_summary"),
    # 12月の臨時企画（来年1年間）。年は YEAR_READING["target_year"]
    "year_general": Product("year_general", "1年間の運勢", 1980, True, 365, "build_year_general"),
    "year_love": Product("year_love", "1年間の恋愛運", 1980, True, 365, "build_year_love"),
    # 恋の悩み特化（常設・時期に左右されない）。テーマの中身は src/content/concern_article.py
    "concern_fukuen": Product("concern_fukuen", "復縁", 1980, True, 1, "build_concern"),
    "concern_kekkon": Product("concern_kekkon", "結婚の時期", 1980, True, 1, "build_concern"),
    "concern_kataomoi": Product("concern_kataomoi", "片思い", 1980, True, 1, "build_concern"),
    "concern_wasurerarenai": Product("concern_wasurerarenai", "忘れられない人", 1980, True, 1, "build_concern"),
}

# 高単価だけの少量運用（2026-12 に検索から外れたため、量を絞って1,980円だけを出す）
HIGH_PRICE_ONLY = True
HIGH_PRICE_MIN = 1980        # この価格以上の商品だけを出す
LOW_VOLUME_PER_DAY = 3       # 1日（直近24時間）の本数
MAX_PER_RUN = 1              # 1回の実行で出す本数（1時間おきの実行で、1日の中に散らす）
EVERGREEN_START = date(2000, 1, 1)   # 常設記事の記録用の日付（期間を持たない）

# 12月は高単価枠を「来年1年間」の記事に差し替え、2週間集中鑑定は休む（1月から再開）
YEAR_READING = {
    "target_year": 2027,
    "from": date(2026, 12, 1),       # この日から出しはじめる
    "until": date(2027, 1, 10),      # 出しきれなかった分は、この日まで出す
    "deadline": date(2026, 12, 31),
}
INTENSIVE_PAUSE = (date(2026, 12, 1), date(2026, 12, 31))

# 投稿間隔（秒）。12本連続で投稿するときの Bot 検出対策
POST_INTERVAL = 120  # 短い間隔だと5〜6本目あたりから公開が確定しなくなる（note の連続公開の制限とみられる）

# note は短時間の連続公開を制限する。実測では6本までは公開でき、7本目で確定しなくなった。
# 投稿前に「直近1時間に公開した本数」を数え、この本数に達したらその回は止めて次の実行に回す。
MAX_PUBLISH_PER_HOUR = 6

# 1日（直近24時間）の上限。実測では16本までは公開でき、17本目以降で確定しなくなる日が続いた。
MAX_PUBLISH_PER_DAY = 16
