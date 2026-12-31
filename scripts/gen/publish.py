from __future__ import annotations

import re

from .util import (
    BLOG,
    DATA,
    append_log,
    dump_yaml,
    frontmatter,
    load_json,
    load_yaml,
    log,
    save_json,
    slugify,
    today,
    unique_slug,
)


# 専用の PR 枠コンポーネントを持つ提携先（それ以外は AffiliateCTA を使う）
_PR_COMPONENTS = {"aquaclara": "AquaclaraPR"}

# アクアクララ枠を自動で入れてよいテーマ。タイトル・ネタ・タグで判定する
_WATER_THEME = re.compile(
    r"ミルク(?:作り|づくり|育児)|調乳|離乳食|備蓄|防災|災害|断水|ローリングストック|"
    r"(?:夜中|夜間|深夜)の?(?:授乳|ミルク)|家事(?:の)?(?:負担|分担)|買い出し|ネットスーパー"
)
# さらに本文が実際に水・調乳の話に触れていること（テーマ語だけでは入れない）
_WATER_BODY = re.compile(
    r"飲料水|飲み水|ペットボトル|ウォーターサーバー|湯冷まし|調乳|お湯|ミルク(?:作り|づくり|を作)|"
    r"水(?:や|・|、|の)(?:オムツ|おむつ|食料|食品|備蓄|ストック)|重い水"
)
# 体調・安全の話題では、水で良くなるような誤解を招くので入れない
_WATER_NG = re.compile(
    r"アレルギー|発熱|高熱|下痢|嘔吐|吐き戻|脱水|便秘|湿疹|熱中症|けいれん|救急|受診|溺れ|やけど|誤飲|窒息"
)


def fits_aquaclara(article: dict, topic: dict) -> bool:
    """水に自然につながる記事だけ True。迷うものは入れない側に倒す。"""
    # 産後うつ記事には広告を足さない。お試しの対象は未就学児までなので小学生の記事も外す
    if article["category"] == "sango" or article["stage"] == "gakudo":
        return False
    head = " ".join([article["title"], topic.get("title_seed") or "", *article.get("tags", [])])
    body = article["body_md"]
    if "\n## まとめ" not in body or re.search(r"[<{]", body):  # .mdx として壊れうる本文も見送る
        return False
    return bool(_WATER_THEME.search(head) and _WATER_BODY.search(body) and not _WATER_NG.search(head))


def publish(article: dict, topic: dict, og_image: str, *, model_label: str) -> str:
    base = (
        topic.get("slug")
        or slugify(article.get("slug_hint", ""), "")
        or f"{article['articleType']}-{today().replace('-', '')}"
    )
    slug = unique_slug(base)

    affiliate = (topic.get("affiliate") or "").strip()
    if not affiliate and fits_aquaclara(article, topic):  # 指定の広告が優先（1記事1枠）
        affiliate = "aquaclara"

    meta = {
        "title": article["title"],
        "description": article["description"],
        "pubDate": today(),
        "category": article["category"],
        "stage": article["stage"],
        "articleType": article["articleType"],
        "tags": article.get("tags", [])[:5],
        "emoji": article.get("emoji", "") or "",
        "heroImage": article.get("heroImage") or "",
        "thumbHook": article.get("thumbHook") or "",
        "ogImage": og_image,
        "sources": article.get("sources", []),
        "author": "管理人",
        "generatedBy": f"pipeline {model_label} / {today()}",
    }
    if affiliate:
        meta["sponsored"] = True  # BlogPost がファーストビュー付近に PR 表示を出す
    if not meta["sources"]:
        meta.pop("sources")
    if not meta["emoji"]:
        meta.pop("emoji")
    if not meta["heroImage"]:
        meta.pop("heroImage")
    if not meta["thumbHook"]:
        meta.pop("thumbHook")

    body = article["body_md"].strip()
    if affiliate:
        # .mdx で書き出し、CTA コンポーネントを本文へ差し込む（まとめの直前 / 無ければ末尾）
        ext = "mdx"
        comp = _PR_COMPONENTS.get(affiliate)
        cta = f"<{comp} />" if comp else f'<AffiliateCTA name="{affiliate}" />'
        comp = comp or "AffiliateCTA"
        imp = f"import {comp} from '../../components/{comp}.astro';"
        marker = "\n## まとめ"
        if marker in body:
            body = body.replace(marker, f"\n{cta}\n{marker}", 1)
        else:
            body = f"{body}\n\n{cta}"
        body = f"{imp}\n\n{body}"
    else:
        ext = "md"

    md = frontmatter(meta) + "\n" + body + "\n"
    (BLOG / f"{slug}.{ext}").write_text(md, encoding="utf-8")
    log(f"  publish: src/content/blog/{slug}.{ext}" + ("  [PR/affiliate]" if affiliate else ""))

    # topic-bank を published に
    bank = load_yaml(DATA / "topic-bank.yml") or []
    for e in bank:
        same = e is topic or (
            e.get("slug") == topic.get("slug")
            and e.get("title_seed") == topic.get("title_seed")
        )
        if same and e.get("status", "queued") in ("queued", "candidate"):
            e["status"] = "published"
            e["published_slug"] = slug
            e["published"] = today()
            break
    dump_yaml(DATA / "topic-bank.yml", bank)

    # state を更新（ローテーションを1つ進める）
    state = load_json(DATA / "state.json", {})
    state["rotation_index"] = int(state.get("rotation_index", 0)) + 1
    state["last_run"] = today()
    state.setdefault("published", []).append(
        {
            "slug": slug,
            "type": article["articleType"],
            "category": article["category"],
            "date": today(),
        }
    )
    save_json(DATA / "state.json", state)

    append_log(f"➕ 新規 `{slug}` ({article['articleType']} / {article['category']}) — {article['title']}")
    return slug
