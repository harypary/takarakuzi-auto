"""恋の悩み特化（1,980円・常設）の記事

1つの悩み × 12星座。時期に左右されず売れ続ける記事として、今後6か月の流れ（動く月・吉日・新月満月）を
星座ごとに計算し、悩みに合わせた専用の章で深く書く。タイトルには「｜切り口」を付ける（12.uranai の売れ筋に合わせる）。
"""

import calendar
import random
import zlib
from datetime import date, timedelta

from src.astro.love import period_data
from src.astro.moon import moon_events
from src.astro.signs import ZODIAC_SIGNS, compat_comment, compat_score
from src.content.love_article import DISCLAIMER, STARS, Article, _h
from src.content.concern_extra import (CASES, EVENTS_BY_STARS, EXTRA_QA, HABITS, MONTH_ACTION, MONTH_GUIDE, MOON_WORDS, QA,
                                       STAGES, STRENGTH)
from src.content.love_deep import SIGN_DEEP
from src.koyomi import koyomi
from src.utils.dates import md_wd, ymd_ja

# 6か月の中での順位から付ける星の数
STARS_6 = [5, 5, 4, 4, 3, 2]

THEMES = {
    "fukuen": {
        "name": "復縁",
        "title": "【{sign}】あの人ともう一度｜復縁の可能性と、動き出す時期を読む【{brand}】",
        "headline": "復縁の可能性と時期",
        "hook": "別れてから、ふとした瞬間にあの人のことを思い出していませんか。"
                "連絡したい気持ちと、拒まれるのが怖い気持ち。その間で、動けずにいる方へ向けた鑑定です。",
        "contents": ["あの人との今の距離と、復縁の可能性の読み方", "連絡を再開するのに向く月と日（今後6か月）",
                     "最初に送る一言（文例と、なぜそれが効くのか）", "復縁を遠ざけてしまう行動",
                     "復縁しないほうがいいサイン", "相手の星座別・気持ちの戻り方", "6か月のロードマップ"],
    },
    "kataomoi": {
        "name": "片思い",
        "title": "【{sign}】あの人の本心は？｜片思いが動き出す時期と、告白のタイミング【{brand}】",
        "headline": "片思いと告白のタイミング",
        "hook": "あの人の何気ない一言を、何度も思い返していませんか。"
                "期待していいのか、ただの友達なのか。答えが出ないまま時間だけが過ぎている方へ向けた鑑定です。",
        "contents": ["あの人の本心を読むサイン", "距離を縮める3つの段階", "告白に向く月と日（今後6か月）",
                     "告白の言葉（文例と、なぜそれが効くのか）", "脈が薄いときの切り替え方",
                     "相手の星座別・心の開き方", "6か月のロードマップ"],
    },
    "kekkon": {
        "name": "結婚の時期",
        "title": "【{sign}】いつ結婚できる？｜結婚につながる出会いと、動く時期【{brand}】",
        "headline": "結婚の時期と出会い",
        "hook": "まわりの結婚の知らせに、気持ちが揺れていませんか。"
                "焦りたくないけれど、このままでいいのかも分からない。そんな方へ向けた鑑定です。",
        "contents": ["あなたが結婚に向かうときの心のかたち", "結婚につながる出会いが増える月（今後6か月）",
                     "結婚相手として響き合う星座", "交際中の方が結婚の話を切り出す言葉",
                     "入籍・顔合わせに向く吉日", "焦りとの付き合い方", "6か月のロードマップ"],
    },
    "wasurerarenai": {
        "name": "忘れられない人",
        "title": "【{sign}】忘れられないあの人へ｜手放して、次の恋が動き出す時期【{brand}】",
        "headline": "忘れられない人を手放す",
        "hook": "もう終わったと分かっているのに、あの人のことが頭から離れない。"
                "新しい恋に進みたいのに、心が追いつかない。そんな方へ向けた鑑定です。",
        "contents": ["あなたがあの人を忘れられない本当の理由", "手放しの4つの段階", "満月の手放しワーク",
                     "次の恋が動き出す月（今後6か月）", "新しい出会いの場所",
                     "相手の星座別・心の区切り方", "6か月のロードマップ"],
    },
}
THEME_ORDER = ["fukuen", "kekkon", "kataomoi", "wasurerarenai"]

ELEMENT_HEART = {
    "火": "熱しやすく、気持ちがまっすぐ表に出る",
    "地": "時間をかけて信頼を積み、簡単には心を変えない",
    "風": "言葉で距離を測り、軽やかさの奥に本音を隠す",
    "水": "相手の感情を自分のことのように感じ取る",
}
PARTNER_LINES = {
    "fukuen": {
        "火": "感情が冷めるのも早いが、戻るのも早い。時間を置いてから、明るく短く連絡を。",
        "地": "一度決めたことは簡単に覆さない。焦らず、信頼を積み直すところから。",
        "風": "重い話は避けがち。軽い近況のやりとりから、自然に距離を戻して。",
        "水": "傷ついた記憶が残りやすい。謝罪より、相手の気持ちを受け止める言葉を。",
    },
    "kataomoi": {
        "火": "好意ははっきり示すタイプ。反応が速いなら脈あり。こちらもまっすぐに。",
        "地": "慎重に相手を見る。何度も会う約束が続くことが、いちばんのサイン。",
        "風": "会話が弾むかどうかがすべて。質問が返ってくるなら、心が開いています。",
        "水": "弱さを見せてくる相手には好意がある。共感で応えると距離が縮まります。",
    },
    "kekkon": {
        "火": "勢いで決めることも。将来の話は、楽しい時間の中で軽く出して。",
        "地": "生活の安定を重視。具体的な計画を一緒に考えると前に進みます。",
        "風": "自由を大切にする。結婚しても縛らない関係だと伝えると安心します。",
        "水": "安心感を求める。家族や将来の話を、気持ちを添えて話してください。",
    },
    "wasurerarenai": {
        "火": "あなたの記憶ほど、相手は過去を振り返らないタイプ。区切りは自分でつけて大丈夫。",
        "地": "関係を時間ごと大切にする相手。思い出を整理する時間が、あなたにも必要です。",
        "風": "軽やかに次へ進むタイプ。比べるのではなく、自分の時間を取り戻して。",
        "水": "感情の余韻が長い相手。だからこそ、あなたが先に区切りを選んでいい。",
    },
}


def _rng(sign: dict, theme: str, today: date) -> random.Random:
    return random.Random(zlib.crc32(f"{sign['en']}-{theme}-{today.isoformat()}".encode()))


def concern_data(sign: dict, today: date) -> dict:
    """今後6か月の流れ（来月から6か月）と、直近90日の吉日・新月満月"""
    months = []
    year, month = today.year, today.month
    for _ in range(6):
        month += 1
        if month > 12:
            year, month = year + 1, 1
        start = date(year, month, 1)
        end = date(year, month, calendar.monthrange(year, month)[1])
        d = period_data(sign, start, end)
        months.append({"year": year, "month": month, "average": d["average"], "best_day": d["best_days"][0],
                       "high_days": sum(1 for x in d["days"] if x["score"] >= 4)})
    ranked = sorted(months, key=lambda m: (-m["average"], -m["high_days"], m["year"], m["month"]))
    for rank, m in enumerate(ranked):
        m["stars"] = STARS_6[rank]

    lucky = []
    day = today + timedelta(days=1)
    while day <= today + timedelta(days=90):
        ko = koyomi(day)
        if "天赦日" in ko["lucky_days"] or "一粒万倍日" in ko["lucky_days"]:
            lucky.append((day, ko))
        day += timedelta(days=1)
    near = period_data(sign, today + timedelta(days=1), today + timedelta(days=30))
    weeks = []
    for i in range(4):
        w = period_data(sign, today + timedelta(days=1 + 7 * i), today + timedelta(days=7 + 7 * i))
        weeks.append({"start": w["start"], "end": w["end"], "average": w["average"], "best": w["best_days"][0]})
    low_days = sorted(near["days"], key=lambda d: (d["score"], d["date"]))[:3]
    return {
        "sign": sign,
        "today": today,
        "months": months,
        "best": ranked[0],
        "second": ranked[1],
        "low": ranked[-1],
        "lucky": lucky[:8],
        "moons": moon_events(today + timedelta(days=1), today + timedelta(days=60)),
        "near_best": near["best_days"][0],
        "weeks": weeks,
        "low_days": sorted(low_days, key=lambda d: d["date"]),
        "compat": near["compat"],
        "action": near["action"],
        "lucky_word": near["lucky_word"],
        "color": near["color"],
        "place": near["place"],
    }


def _month_label(m: dict) -> str:
    return f"{m['year']}年{m['month']}月"


def _timing_lines(cd: dict, theme: str) -> list:
    verb = {"fukuen": "連絡を再開する", "kataomoi": "距離を縮める", "kekkon": "出会いを広げる",
            "wasurerarenai": "新しい恋に目を向ける"}[theme]
    lines = [f"今後6か月の流れを、{cd['sign']['name']}の暦と月の満ち欠けから読みました。", ""]
    for m in cd["months"]:
        mood = {5: f"{verb}のに、いちばん向く月です。", 4: "穏やかに前へ進める月です。",
                3: "焦らず、準備と整理にあてたい月です。", 2: "立ち止まって、自分を労わる月です。"}[m["stars"]]
        lines.append(f"■ {_month_label(m)}　{STARS[m['stars']]}")
        lines.append(f"　{mood}この月の中では{md_wd(m['best_day']['date'])}（{m['best_day']['ko']['rokuyo']}）が動きやすい日。")
        lines.append(f"　{MONTH_GUIDE[theme][m['stars']]}")
        lines.append(f"　おすすめの行動：{MONTH_ACTION[theme][m['stars']]}")
        lines.append(f"　起こりやすいこと：{EVENTS_BY_STARS[theme][m['stars']]}")
        lines.append(f"　注意：{MONTH_CAUTION[m['stars']]}")
    lines += ["", f"動くなら、まず{_month_label(cd['best'])}。次点は{_month_label(cd['second'])}です。"
              f"反対に{_month_label(cd['low'])}は、大きな決断を避けて整える月にしてください。"]
    return lines


def _lucky_lines(cd: dict, purpose: str) -> list:
    lines = [f"直近90日の中で、{purpose}のに選ばれることの多い吉日です。"]
    for day, ko in cd["lucky"]:
        lines.append(f"・{ymd_ja(day)}　{'・'.join(ko['lucky_days'])}（{ko['rokuyo']}）")
    for event in cd["moons"]:
        lines.append(f"・{ymd_ja(event['date'])}　{event['kind']}　{event['meaning']}")
    return lines


def _partner_lines(cd: dict, theme: str) -> list:
    sign = cd["sign"]
    lines = ["相手の星座が分かっている方は、ここを目安にしてください。"]
    for other in ZODIAC_SIGNS:
        mark = "同じ星座" if other["en"] == sign["en"] else f"相性{STARS[compat_score(sign, other)]}"
        lines.append(f"・{other['name']}（{mark}）　{PARTNER_LINES[theme][other['element']]}")
        if other["en"] != sign["en"]:
            lines.append(f"　あなたとの組み合わせ：{compat_comment(sign, other)}")
    return lines


def _deep_lines(cd: dict, theme_name: str) -> list:
    deep = SIGN_DEEP[cd["sign"]["en"]]
    return [deep["core"], "",
            f"{theme_name}の悩みの中で、{cd['sign']['name']}がつまずきやすいのは、次の形です。",
            deep["pitfall"], "", "■ 抜け方", f"　{deep['escape']}", "",
            "■ 無理をしているサイン", f"　{deep['strain']}", "", deep["desire"]]


def _roadmap(cd: dict, steps: list) -> list:
    lines = []
    for m, step in zip(cd["months"], steps):
        lines.append(f"■ {_month_label(m)}（{STARS[m['stars']]}）　{step}")
    return lines


MONTH_CAUTION = {
    5: "勢いがあるぶん、相手の返事を待たずに重ねて連絡しないこと。",
    4: "順調なときほど、相手の小さな変化を見落とさないこと。",
    3: "退屈から衝動的な連絡や決断をしないこと。",
    2: "不安から結論を急がないこと。答えは次の山の月で十分です。",
}
REFLECT = {
    "fukuen": ["わたしは、あの人と「戻りたい」のか、「わかってほしい」のか", "戻れたら、何を変えたいか", "戻れなかったとしても、大切にしたいものは何か"],
    "kataomoi": ["わたしは、あの人のどこに惹かれているのか", "あの人といるときの自分は、好きな自分か", "気持ちを伝えたあと、どんな関係になりたいか"],
    "kekkon": ["わたしは、どんな毎日を誰と送りたいのか", "結婚に求めることのうち、譲れない一つは何か", "焦りがなかったら、今どう動くか"],
    "wasurerarenai": ["わたしが本当に失いたくないのは、あの人か、あのときの自分か", "あの恋で、わたしが一番うれしかったことは何か", "次の恋では、何を大切にしたいか"],
}


def _week_lines(cd: dict, theme: str) -> list:
    verb = {"fukuen": "連絡", "kataomoi": "接点づくり", "kekkon": "出会いや話し合い", "wasurerarenai": "新しい予定"}[theme]
    lines = ["もう少し近い先、これからの4週間の流れです。"]
    for i, w in enumerate(cd["weeks"], 1):
        avg = w["average"]
        tone = "追い風" if avg >= 3.6 else ("向かい風" if avg <= 2.4 else "凪")
        lines.append(f"■ 第{i}週　{md_wd(w['start'])}〜{md_wd(w['end'])}　{tone}")
        lines.append(f"　{verb}をするなら{md_wd(w['best']['date'])}（{w['best']['ko']['rokuyo']}・月は{w['best']['phase']}）が向いています。")
    return lines


def _avoid_lines(cd: dict) -> list:
    lines = ["直近30日のうち、巡りが重く、大事な連絡や決断を避けたい日です。"]
    for d in cd["low_days"]:
        reason = "／".join(d["reasons"]) if d["reasons"] else "暦の巡りが静まる日"
        lines.append(f"・{ymd_ja(d['date'])}　{STARS[d['score']]}　{reason}")
    lines.append("こうした日に届いた返事や出来事は、実際より重く感じやすいものです。判断は翌日以降に持ち越してください。")
    return lines


def _words_lines(cd: dict, theme_name: str) -> list:
    deep = SIGN_DEEP[cd["sign"]["en"]]
    return [deep["words"], "",
            f"{theme_name}の場面では特に、相手を責める言葉より「わたしはこう感じている」という言葉が届きます。"
            "同じ気持ちでも、主語を「あなた」から「わたし」に変えるだけで、相手は身構えずに受け取れます。",
            f"口にすると流れが変わる言葉は「{cd['lucky_word']}」。なんでもない場面で使うと、相手の記憶に残ります。"]


def _reflect_lines(theme: str) -> list:
    lines = ["占いの答えより先に、自分の気持ちを確かめておくと、動く月に迷わずにすみます。次の3つを、紙に書いてみてください。"]
    for i, q in enumerate(REFLECT[theme], 1):
        lines.append(f"{i}. {q}")
    lines.append("きれいな答えでなくて大丈夫です。書いたものは、この記事の「動く時期」と合わせて読み返してください。")
    return lines


def _strength_lines(cd: dict, theme: str) -> list:
    sign = cd["sign"]
    return [STRENGTH[theme][sign["element"]], "",
            f"{sign['name']}の{'・'.join(sign['keywords'][:2])}は、この悩みの中でも必ず力になります。"
            "弱点を直そうとするより、強みを一つ意識して使うほうが、状況は早く動きます。"]


def _moon_word_lines(theme: str) -> list:
    wish, release = MOON_WORDS[theme]
    return ["月の満ち欠けを、気持ちの区切りに使ってみてください。",
            "■ 新月の日（願いを書く）",
            "　「〜しますように」ではなく、すでに叶った形で書くのがコツです。",
            f"　文例：「{wish}」",
            "■ 満月の日（手放す）",
            "　手放したい気持ちを書き出し、最後に感謝の一文を添えます。",
            f"　文例：「{release}」",
            "どちらも、書いた紙は人に見せる必要はありません。書くこと自体が、気持ちを整えてくれます。"]


def _case_lines(theme: str) -> list:
    lines = ["同じ悩みでも、置かれている状況によって動き方は変わります。"]
    for case, advice in CASES[theme]:
        lines += [f"■ {case}", f"　{advice}"]
    return lines


def _stage_lines(theme: str) -> list:
    lines = ["相手の気持ちは、時間とともに段階を追って変わっていきます。今どの段階にいるかを考えてみてください。"]
    for i, stage in enumerate(STAGES[theme], 1):
        lines.append(f"{i}. {stage}")
    lines.append("段階を飛ばそうとすると、相手は身構えます。今の段階に合った接し方を選ぶことが、いちばんの近道です。")
    return lines


def _habit_lines(theme: str) -> list:
    lines = ["気持ちを整えるために、1日1つずつ試してみてください。全部できなくても大丈夫です。"]
    for i, habit in enumerate(HABITS[theme], 1):
        lines.append(f"・{i}日目：{habit}")
    return lines


def _qa_lines(theme: str) -> list:
    lines = []
    for question, answer in QA[theme] + EXTRA_QA[theme]:
        lines += [f"■ {question}", f"　{answer}"]
    return lines


# ───────────────────────── テーマ別の章 ─────────────────────────

def _fukuen_sections(cd: dict) -> list:
    sign, best = cd["sign"], cd["best"]
    return [
        _h("あの人との今の距離と、復縁の可能性"),
        f"{sign['name']}のあなたは、{ELEMENT_HEART[sign['element']]}人です。だからこそ、別れたあとも気持ちが簡単には切り替わりません。",
        "",
        "復縁の可能性は、別れ方で大きく変わります。",
        "■ 気持ちが冷めて自然に離れた場合：時間がたつほど、良い記憶が残りやすく、可能性は思っているより残っています。",
        "■ けんかや誤解で別れた場合：感情が落ち着く2〜3か月後が、話し合いに戻れる時期です。",
        "■ どちらかに新しい相手がいる場合：今は待つ時期。無理に動くと、関係そのものが壊れます。",
        "■ 何度も別れと復縁を繰り返している場合：戻ることより、同じことを繰り返さない形を先に考えてください。",
        "",
        f"どの場合でも、{sign['name']}の流れとして動きやすいのは{_month_label(best)}です。",
        "",
        _h("最初に送る一言"),
        "久しぶりの連絡は、相手が「返事をしやすいかどうか」がすべてです。",
        "■ 文例1：「急にごめんね。ふと思い出して連絡してみた。元気にしてる？」",
        "　→ 理由を詰めすぎず、返事を求めない形。相手は気軽に返せます。",
        "■ 文例2：「あのとき、ちゃんと話を聞けなくてごめん。それだけ伝えたくて」",
        "　→ 謝罪は一度だけ、短く。言い訳を添えると重くなります。",
        "■ 文例3：「〇〇の近く通ったら、前に一緒に行ったこと思い出した」",
        "　→ 共通の思い出から入ると、相手の心の中の良い記憶が開きます。",
        "",
        f"送るなら{ymd_ja(cd['near_best']['date'])}のように流れの整った日を選んでください。",
        "",
        _h("復縁を遠ざけてしまう行動"),
        "・別れた理由を何度も蒸し返す",
        "・相手のSNSを毎日確認し、変化に一喜一憂する",
        "・共通の友人に、相手の様子を探らせる",
        "・返事が来ないのに、続けて何通も送る",
        "どれも「まだ自分を責めている」「まだ相手に答えを求めている」状態から出る行動です。気づいたら、いったん手を止めて大丈夫です。",
        "",
        _h("復縁しないほうがいいサイン"),
        "復縁を望む気持ちは大切です。それでも、次のような場合は、戻ることが幸せにつながらないかもしれません。",
        "・相手といると、自分を否定される感覚が強かった",
        "・別れの原因が、話し合っても変わらない価値観の違いだった",
        "・寂しさを埋めたいだけで、あの人でなくてもいいと気づいた",
        "当てはまるなら、この6か月は「戻る」ではなく「自分を取り戻す」期間にしてください。",
    ]


def _kataomoi_sections(cd: dict) -> list:
    sign, best = cd["sign"], cd["best"]
    return [
        _h("あの人の本心を読むサイン"),
        "好意は、言葉より先に行動に表れます。次のような変化がないか、思い出してみてください。",
        "・あなたの話を覚えていて、後から話題にしてくる",
        "・予定を聞いてくる、次の約束を自分から出してくる",
        "・返事は短くても、必ず返ってくる",
        "・あなたの前でだけ、少し弱いところを見せる",
        "二つ以上当てはまるなら、あの人の心は少なくとも閉じてはいません。",
        "",
        _h("距離を縮める3つの段階"),
        "■ 第1段階：接点を増やす　会う回数より、やりとりの頻度を少しずつ増やします。",
        "■ 第2段階：特別感をつくる　「あなたにだけ話す」話題を一つ持つと、関係が一段深まります。",
        "■ 第3段階：二人の時間をつくる　グループではなく、二人で会う約束を。理由は小さくて大丈夫です。",
        f"{sign['name']}のあなたは、{ELEMENT_HEART[sign['element']]}人。段階を飛ばしたくなっても、一つずつ進むほうが結果的に早く届きます。",
        "",
        _h("告白の言葉"),
        "■ 文例1：「一緒にいる時間が、いちばん楽しい。だから、もっと近くにいたい」",
        "　→ 相手を評価する言葉より、自分がどう感じているかを伝えるほうが届きます。",
        "■ 文例2：「ずっと気になってた。付き合ってほしい」",
        "　→ 短く、まっすぐに。長い説明は不安の表れに聞こえます。",
        "■ 文例3：「返事は急がなくていい。気持ちだけ知っておいてほしかった」",
        "　→ 相手に逃げ道を残すと、かえって真剣に考えてもらえます。",
        "",
        f"告白するなら{_month_label(best)}、中でも{ymd_ja(best['best_day']['date'])}が候補です。",
        "",
        _h("脈が薄いときの切り替え方"),
        "反応が薄くても、それは「今は」という意味であることが多いのです。",
        "・2週間、自分からの連絡を止めてみる。相手から来るなら、関係は続いています",
        "・自分の予定を充実させる。余裕のある人に、人は惹かれます",
        f"・{_month_label(cd['low'])}は無理に動かず、次の山の月まで待つ",
        "それでも変わらないときは、あなたの魅力を分かる人が別にいる、というサインです。",
    ]


def _kekkon_sections(cd: dict) -> list:
    sign, best = cd["sign"], cd["best"]
    top = sorted(ZODIAC_SIGNS, key=lambda s: (-compat_score(sign, s), s["en"]))
    top = [s for s in top if s["en"] != sign["en"]][:3]
    return [
        _h("あなたが結婚に向かうときの心のかたち"),
        f"{sign['name']}のあなたは、{ELEMENT_HEART[sign['element']]}人です。結婚を考えるときも、その性質がそのまま出ます。",
        f"{sign['love_style']}",
        "結婚は、恋愛の延長というより「一緒に暮らしを続けられるか」の選択です。"
        "ときめきだけでなく、安心して素の自分でいられるかを、相手選びの軸にしてください。",
        "",
        _h("結婚相手として響き合う星座"),
    ] + [f"■ {s['name']}（相性{STARS[compat_score(sign, s)]}）　{PARTNER_LINES['kekkon'][s['element']]}" for s in top] + [
        "",
        _h("交際中の方が結婚の話を切り出す言葉"),
        "■ 文例1：「これから先も、こうやって一緒にいられたらいいなって思ってる」",
        "　→ 結婚という言葉を使わず、気持ちから伝えると相手が身構えません。",
        "■ 文例2：「二人で住むなら、どんな部屋がいい？」",
        "　→ 具体的な未来の話は、結婚への意識を自然に引き出します。",
        "■ 文例3：「私は〇年くらいのうちに結婚したいと思ってる。あなたはどう？」",
        "　→ 期限を責める形ではなく、自分の希望として話すのがコツです。",
        "",
        f"切り出すなら{_month_label(best)}が向いています。",
        "",
        _h("出会いを広げる場所"),
        f"・あなたの縁がつながりやすい場所：{cd['place']}",
        "・友人や同僚の紹介。結婚を見据えた出会いは、信頼できる人を介すると早く進みます",
        "・結婚相談所や婚活の場を使うなら、山の月に始めると流れに乗りやすくなります",
        "",
        _h("焦りとの付き合い方"),
        "まわりと比べる気持ちは、誰にでもあります。",
        "・比べるのは他人ではなく、半年前の自分",
        "・「いつまでに」より「どんな人と」を先に決める",
        f"・{_month_label(cd['low'])}のように流れの重い月は、婚活を休んでも大丈夫",
        "焦りから選んだ相手より、落ち着いて選んだ相手のほうが、結婚は長く続きます。",
    ]


def _wasurerarenai_sections(cd: dict) -> list:
    sign, best = cd["sign"], cd["best"]
    full = [e for e in cd["moons"] if e["kind"] == "満月"]
    full_text = f"次の満月は{ymd_ja(full[0]['date'])}です。" if full else "次の満月の日に行ってください。"
    return [
        _h("あなたがあの人を忘れられない本当の理由"),
        f"{sign['name']}のあなたは、{ELEMENT_HEART[sign['element']]}人です。",
        "忘れられないのは、あの人そのものより、「あの人といたときの自分」を手放せないからかもしれません。"
        "あのときの安心感、特別扱いされていた感覚、未来を信じていた自分。それを失うのが怖いのです。",
        "",
        _h("手放しの4つの段階"),
        "■ 第1段階：認める　「まだ好き」「まだ苦しい」と、自分の気持ちを否定せずに認める",
        "■ 第2段階：距離を置く　連絡先や写真を、消さなくてもいいので、目に入らない場所へ移す",
        "■ 第3段階：意味づける　あの恋から得たものを、三つ書き出す",
        "■ 第4段階：前を向く　新しい予定を一つ入れる。人と会う、習い事を始める、どんな小さなことでも",
        "一度に全部進まなくて大丈夫です。行きつ戻りつしながら、少しずつ進むのが自然です。",
        "",
        _h("満月の手放しワーク"),
        f"満月は、手放すものを決めるのに向く日とされています。{full_text}",
        "1. 紙に、あの人への気持ちを全部書く（誰にも見せないので、遠慮なく）",
        "2. 最後に「ありがとう。わたしは次へ進みます」と書く",
        "3. その紙を折りたたんで、しまう（捨てなくても大丈夫）",
        "書くことで、頭の中を回り続けていた気持ちが外に出て、少し軽くなります。",
        "",
        _h("新しい出会いの場所"),
        f"・あなたの縁がつながりやすい場所：{cd['place']}",
        "・あの人との思い出がない場所を、一つ見つけること",
        f"・次の恋が動き出すのは{_month_label(best)}。それまでは、自分を満たすことを優先して",
    ]


SECTION_BUILDERS = {"fukuen": _fukuen_sections, "kataomoi": _kataomoi_sections,
                    "kekkon": _kekkon_sections, "wasurerarenai": _wasurerarenai_sections}
ROADMAPS = {
    "fukuen": ["自分を整える。連絡は控えめに", "軽い近況の連絡を一度だけ", "やりとりが続けば、会う約束を",
               "会えたら、過去より今の話を", "関係の形を、二人で話し合う", "新しい関係として歩き出す"],
    "kataomoi": ["接点を増やす", "やりとりの頻度を少しずつ上げる", "二人だけの話題をつくる",
                 "二人で会う約束をする", "気持ちを伝える", "関係を育てる"],
    "kekkon": ["結婚に求めるものを書き出す", "出会いの場に一度足を運ぶ", "気になる人と時間を重ねる",
               "将来の話を少しずつ", "家族や友人に紹介する", "具体的な計画を立てる"],
    "wasurerarenai": ["気持ちを認める", "思い出を目に入らない場所へ", "あの恋から得たものを書く",
                      "新しい予定を一つ入れる", "新しい人と話してみる", "次の恋に心を開く"],
}


def build_concern(theme: str, cd: dict, brand: str) -> Article:
    spec = THEMES[theme]
    sign = cd["sign"]
    rng = _rng(sign, theme, cd["today"])
    title = spec["title"].format(sign=sign["name"], brand=brand)
    best = cd["best"]

    teaser = "\n".join([
        f"{sign['name']}のあなたへ。{spec['hook']}",
        "",
        f"{sign['name']}は{ELEMENT_HEART[sign['element']]}星座。だからこそ、{spec['name']}の悩みは長引きやすいのです。",
        "",
        f"今後6か月の中で、あなたの流れがいちばん動くのは{best['month']}月ごろ。"
        "それがなぜなのか、その月に何をすればいいのかを、この先で詳しくお伝えします。",
        "",
        _h("この鑑定で読めること"),
    ] + [f"・{item}" for item in spec["contents"]] + [
        f"・{sign['name']}が{spec['name']}の悩みでつまずきやすいところと、その抜け方",
        "",
        DISCLAIMER,
    ])

    purpose = {"fukuen": "連絡を再開したり、話し合いをしたりする", "kataomoi": "気持ちを伝える",
               "kekkon": "入籍や顔合わせ、大切な約束をする", "wasurerarenai": "新しいことを始める"}[theme]
    paid = SECTION_BUILDERS[theme](cd) + [
        "", _h(f"{spec['name']}が動く時期（今後6か月）")] + _timing_lines(cd, theme) + [
        "", _h("これからの4週間")] + _week_lines(cd, theme) + [
        "", _h("避けたい日")] + _avoid_lines(cd) + [
        "", _h("吉日と、月の満ち欠け")] + _lucky_lines(cd, purpose) + [
        "", _h("ケース別の動き方")] + _case_lines(theme) + [
        "", _h("相手の気持ちの段階")] + _stage_lines(theme) + [
        "", _h(f"相手の星座別・{spec['name']}の向き合い方")] + _partner_lines(cd, theme) + [
        "", _h(f"{sign['name']}がつまずきやすいところ")] + _deep_lines(cd, spec["name"]) + [
        "", _h("あなたの強みの活かし方")] + _strength_lines(cd, theme) + [
        "", _h("伝え方のコツ")] + _words_lines(cd, spec["name"]) + [
        "", _h("新月・満月の使い方")] + _moon_word_lines(theme) + [
        "", _h("自分に問いかけたいこと")] + _reflect_lines(theme) + [
        "", _h("6か月のロードマップ")] + _roadmap(cd, ROADMAPS[theme]) + [
        "", _h("心を整える7日間")] + _habit_lines(theme) + [
        "", _h("よくいただく質問")] + _qa_lines(theme) + [
        "",
        _h("今日からできること"),
        f"・いちばんの行動：{cd['action']}",
        f"・口にすると流れが変わる言葉：「{cd['lucky_word']}」",
        f"・身につけると心が整う色：{cd['color']}",
        "",
        _h("この鑑定の3つの要点"),
        f"1. 動くなら{_month_label(best)}。次点は{_month_label(cd['second'])}。",
        f"2. {_month_label(cd['low'])}と、直近の{md_wd(cd['low_days'][0]['date'])}のような重い日は、大事な判断を避ける。",
        f"3. {STRENGTH[theme][sign['element']].split('。')[0]}。その強みを一つ意識して使う。",
        "迷ったときは、この3つだけ思い出してください。",
        "",
        _h("あなたへ"),
        rng.choice([
            f"{spec['name']}の悩みは、答えを急ぐほど苦しくなります。動く月と休む月が分かっていれば、"
            "今すぐ答えを出さなくていいと思えるはずです。",
            f"どんな結果になっても、{sign['name']}のあなたが自分を大切にできる選択が、いちばんの正解です。",
        ]),
        f"{_month_label(best)}に向けて、少しずつ整えていきましょう。あなたの恋が、温かい方へ動きますように。",
        "",
        DISCLAIMER,
    ]
    hashtags = [sign["name"], spec["name"], "恋愛", "恋愛占い", "占い", "星座占い", "12星座", "恋愛相談", "恋", "開運"]
    return Article(title, teaser, "\n".join(paid), hashtags)
