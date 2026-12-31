"""新規記事に PR 枠を入れるか決める（方針は CLAUDE.md §7「PR 枠のルール」）。

毎日は入れない。テーマが自然に合う記事だけ、直近7日で3本・1日1本まで、1記事1枠。
迷うものは入れない側に倒す。公開済みの記事には触らない（リライトで入れた枠は本数に数える）。
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass

from .rewrite_plan import ad_added_dates
from .util import BLOG, log, today

WEEKLY_MAX = 3
DAILY_MAX = 1

# どの広告も入れないカテゴリ：産後うつ／発育・健康
_NG_CATEGORIES = {"sango", "hatsuiku"}
# 健康が主題の記事（タイトル・ネタ・タグで判定）
_NG_HEALTH = re.compile(
    r"アレルギー|発熱|高熱|下痢|嘔吐|吐き戻|脱水|便秘|湿疹|熱中症|けいれん|救急|受診|溺れ|やけど|誤飲|窒息|"
    r"病気|感染|予防接種|ワクチン|発達障害|産後うつ"
)
# 安全が主題の記事（「防犯」等はタグに添えられやすいので、タイトルとネタだけで判定）
_NG_SAFETY = re.compile(
    r"事故|けが|ケガ|怪我|転落|防犯|不審者|誘拐|連れ去り|迷子|いじめ|虐待"
)


@dataclass(frozen=True)
class Ad:
    key: str
    component: str
    stages: frozenset[str]
    theme: re.Pattern[str]  # タイトル・ネタ・タグに必要な語
    body: re.Pattern[str]  # さらに本文が実際に触れていること
    weekly_max: int = WEEKLY_MAX  # 直近7日の広告本数がこれ未満のときだけ入れる
    skip_categories: frozenset[str] = frozenset()


# 上から順に判定し、最初に合った1つだけを使う
ADS = [
    Ad(
        "aquaclara",
        "AquaclaraPR",
        frozenset({"ninshin", "age0", "age1_2", "age3_pre"}),  # 対象は未就学児まで
        re.compile(
            r"ミルク(?:作り|づくり|育児)|調乳|離乳食|備蓄|防災|災害|断水|ローリングストック|"
            r"(?:夜中|夜間|深夜)の?(?:授乳|ミルク)|家事(?:の)?(?:負担|分担)|買い出し|ネットスーパー"
        ),
        re.compile(
            r"飲料水|飲み水|ペットボトル|ウォーターサーバー|湯冷まし|調乳|お湯|ミルク(?:作り|づくり|を作)|"
            r"水(?:や|・|、|の)(?:オムツ|おむつ|食料|食品|備蓄|ストック)|重い水"
        ),
    ),
    Ad(
        "myfirst",
        "MyFirstPR",
        frozenset({"age3_pre", "gakudo"}),
        re.compile(
            r"(?:スマホ|携帯|ケータイ)(?:を|は|、)?(?:いつから|まだ早|持たせ|デビュー)|"
            r"(?:キッズ|子ども用?|子供用?)(?:スマホ|携帯|ケータイ)|スマートウォッチ|GPS|見守り|"
            r"(?:一人|ひとり|1人)(?:で|歩き|行動|登校|下校|登下校)|登下校|留守番|共働き|放課後|習い事|外遊び"
        ),
        re.compile(
            r"連絡手段|連絡(?:が|を)?(?:取れ|とれ|取り合|つく|つか)|居場所|GPS|スマートウォッチ|"
            r"(?:キッズ|子ども用?|子供用?)(?:スマホ|携帯|ケータイ)|スマホを持たせ"
        ),
    ),
    Ad(
        "chachacha",
        "ChaChaChaPR",
        frozenset({"age0", "age1_2", "age3_pre"}),  # 対象は0歳〜5歳11ヶ月
        re.compile(r"おもちゃ|玩具|散らか|片(?:づ|付)け|飽き"),
        # おもちゃの「選び方・飽き・散らかり・もったいなさ」に同じ文で触れていること
        re.compile(
            r"(?:おもちゃ|玩具)[^。！？\n]{0,40}(?:飽き|散らか|増え|買い足|買って|買う|選び|選ぶ|もったいな|レンタル|サブスク)|"
            r"(?:飽き|散らか|増え|買い足|買って|買う|選び|選ぶ|もったいな)[^。！？\n]{0,40}(?:おもちゃ|玩具)"
        ),
        skip_categories=frozenset({"saino"}),  # 早期教育の煽りを検証するカテゴリなので知育玩具は合わない
    ),
    Ad(  # 優先度低：ほかの広告の余地を残し、週の1本目・2本目のときだけ
        "elmo",
        "ElmoPR",
        frozenset({"age0", "age1_2", "age3_pre", "gakudo"}),
        re.compile(
            r"サイズアウト|衣替え|お下がり|おさがり|(?:保育園|幼稚園|園)(?:用)?の?(?:服|洋服)|"
            r"(?:子ども|子供|こども|ベビー)服|季節の?(?:替え|変わり目|替わり目)の?(?:服|洋服)"
        ),
        re.compile(r"サイズアウト|買い足|買い替え|衣替え|お下がり|おさがり|(?:子ども|子供|こども|ベビー)服"),
        weekly_max=2,
    ),
]

_COMPONENTS = {ad.key: ad.component for ad in ADS}
_AD_TAG = re.compile(r"^<(?:\w+PR|AffiliateCTA)\b", re.M)


def _head(article: dict, topic: dict) -> str:
    return " ".join([article["title"], topic.get("title_seed") or "", *article.get("tags", [])])


def excluded(article: dict, topic: dict) -> bool:
    """どの広告も入れない記事か（産後うつ・健康・安全が主題）。"""
    title = f"{article['title']} {topic.get('title_seed') or ''}"
    return bool(
        article["category"] in _NG_CATEGORIES
        or _NG_HEALTH.search(_head(article, topic))
        or _NG_SAFETY.search(title)
    )


def _recent_counts() -> tuple[int, int]:
    """(直近7日, 今日) の PR 枠の本数。新規記事と、リライトで新しく入れた枠の合計。"""
    now = datetime.date.fromisoformat(today())
    ages = [(now - d).days for d in ad_added_dates()]
    for p in BLOG.glob("*.mdx"):  # PR 枠つきは必ず .mdx
        text = p.read_text(encoding="utf-8")
        m = re.search(r"^pubDate:\s*['\"]?(\d{4}-\d{2}-\d{2})", text, re.M)
        if not m or not _AD_TAG.search(text):
            continue
        ages.append((now - datetime.date.fromisoformat(m.group(1))).days)
    return sum(0 <= a < 7 for a in ages), ages.count(0)


def match(article: dict, topic: dict) -> Ad | None:
    """テーマだけを見て、自然に合う広告を1つ返す（本数の上限は見ない）。"""
    body = article["body_md"]
    if "\n## まとめ" not in body or re.search(r"[<{]", body):  # .mdx として壊れうる本文は見送る
        return None
    head = _head(article, topic)
    for ad in ADS:
        if article["category"] in ad.skip_categories or article["stage"] not in ad.stages:
            continue
        if ad.theme.search(head) and ad.body.search(body):
            return ad
    return None


def choose(article: dict, topic: dict) -> str:
    """この新規記事に入れる広告の key。入れないときは空文字。"""
    if excluded(article, topic):
        return ""
    key, cap = (topic.get("affiliate") or "").strip(), WEEKLY_MAX  # ネタ帳の指定が優先
    if not key:
        ad = match(article, topic)
        if not ad:
            return ""
        key, cap = ad.key, ad.weekly_max
    week, day = _recent_counts()
    if week >= cap or day >= DAILY_MAX:
        log(f"  PR 枠: {key} は見送り（直近7日 {week} 本・今日 {day} 本）")
        return ""
    return key


def snippet(key: str) -> tuple[str, str]:
    """(import 文, 本文に差し込むタグ)"""
    comp = _COMPONENTS.get(key)
    tag = f"<{comp} />" if comp else f'<AffiliateCTA name="{key}" />'
    comp = comp or "AffiliateCTA"
    return f"import {comp} from '../../components/{comp}.astro';", tag


def insert(body: str, tag: str) -> str:
    """最初の見出し（具体的に楽になる手）の節の直後に枠を置く。

    疲れた読者は最後まで読まないので、まとめまで待たない。見出しが1つならその前、無ければ末尾。
    """
    heads = [m.start() for m in re.finditer(r"^## ", body, re.M)]
    if not heads:
        return f"{body}\n\n{tag}"
    at = heads[1] if len(heads) > 1 else heads[0]
    return f"{body[:at].rstrip()}\n\n{tag}\n\n{body[at:]}"
