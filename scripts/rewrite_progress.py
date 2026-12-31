#!/usr/bin/env python3
"""data/rewrite-progress.yml と記事一覧から docs/rewrite-progress.md を作り直す。"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from gen.guardrails import TITLE_MAX, title_length  # noqa: E402
from gen.rewrite_plan import is_target, load  # noqa: E402
from gen.util import BLOG, ROOT  # noqa: E402

URL = "https://zaiaku-zero-ikuji.pages.dev/blog/{}/"


def main() -> None:
    plan = load()
    posts = {}
    for p in BLOG.glob("*.md*"):
        text = p.read_text(encoding="utf-8")
        if not is_target(text):
            continue
        _, fm, body = text.split("---\n", 2)
        m = yaml.safe_load(fm)
        posts[p.stem] = (str(m["pubDate"])[:10], m["category"], m.get("articleType", ""), m["title"], len(re.sub(r"\s", "", body)))

    done, hold, nxt = plan.get("done") or [], plan.get("hold") or {}, plan.get("next") or {}
    slugs = {d["slug"] for d in done}
    unknown = (slugs | set(hold) | set(nxt)) - set(posts)
    if unknown:
        raise SystemExit(f"記事が見つからない: {sorted(unknown)}")
    rest = sorted((s for s in posts if s not in slugs and s not in hold and s not in nxt),
                  key=lambda s: posts[s][0], reverse=True)
    link = lambda s: f"[{posts[s][3].replace('|', '｜')}]({URL.format(s)})"  # noqa: E731

    out = [
        "# 既存記事のリライト進捗", "",
        "> このファイルは `python scripts/rewrite_progress.py` が作る。手で直すのは `data/rewrite-progress.yml`。", "",
        f"対象 {len(posts)}本 ／ 済み {len(done)}本 ／ 残り {len(posts) - len(done)}本（うち保留 {len(hold)}本）", "",
        "## 済み", "", "| バッチ | 日付 | 記事 | 字数 | 広告 | 広告の判断 |", "|---|---|---|---|---|---|",
    ]
    out += [f"| {d['batch']} | {d['date']} | {link(d['slug'])} | {d['before']}→{d['after']} | {d.get('ad') or 'なし'}"
            f"{'（新規）' if d.get('ad_added') else ''} | {d.get('note', '')} |" for d in done]
    out += ["", "## 次のバッチ候補", "", "| 記事 | 字数 | 広告の候補 |", "|---|---|---|"]
    out += [f"| {link(s)} | {posts[s][4]} | {v} |" for s, v in nxt.items() if s not in slugs]
    if plan.get("later"):
        out += ["", "## 広告の順番待ち（週の本数が空いたら、ここから1本ずつ）", "", "| 記事 | 候補 |", "|---|---|"]
        out += [f"| {link(s)} | {v} |" for s, v in plan["later"].items()]
    out += ["", "## 保留", "", "| 記事 | 理由 |", "|---|---|"] + [f"| {link(s)} | {v} |" for s, v in hold.items()]

    def table(title: str, items: list[str]) -> list[str]:
        return ["", f"## {title}（{len(items)}本）", "", "| 公開日 | カテゴリ | タイプ | 記事 | 字数 |", "|---|---|---|---|---|"] + [
            f"| {posts[s][0]} | {posts[s][1]} | {posts[s][2]} | {link(s)} | {posts[s][4]} |" for s in items]

    first = [s for s in rest if posts[s][1] != "sango" and posts[s][2] in ("service", "basics")]
    last = [s for s in rest if posts[s][1] == "sango"]
    out += table("未済：先に進める（基本・サービス系、新しい順）", first)
    out += table("未済：そのあと", [s for s in rest if s not in first and s not in last])
    out += table("未済：最後に1本ずつ慎重に（産後うつ。広告は入れない）", last)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "rewrite-progress.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(out[4])
    for s, p in posts.items():
        if title_length(p[3]) > TITLE_MAX:
            print(f"タイトルが長い（{title_length(p[3]):g}字、スマホで2行まで）: {s} {p[3]}")


if __name__ == "__main__":
    main()
