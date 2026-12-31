from __future__ import annotations

import re

from .guardrails import TITLE_MAX, check_banned, check_ymyl, title_length
from .llm import LLMRateLimited, generate, generate_json
from .util import log, read_prompt


# 疲れた人がスマホで読む前提の長さ（空白・記号を除いた目安。プロンプトの指示より少し余裕を持たせる）
_MAX_CHARS = {"cheer": 700}
_MAX_CHARS_DEFAULT = 1000


def body_length(md: str) -> int:
    return len(re.sub(r"[\s#*>`\-|]", "", md))


class YMYLBlocked(Exception):
    def __init__(self, labels: list[str]):
        super().__init__("YMYL hazard: " + ", ".join(labels))
        self.labels = labels


def _shorten_title(title: str) -> str:
    """スマホで2行に収まるまで最大2回短くする。途中で切らず、だめなら短いほうを使って記録に残す。"""
    for _ in range(2):
        if title_length(title) <= TITLE_MAX:
            return title
        log(f"  rewrite: タイトルが長い（{title_length(title):g}字）→ 短縮")
        try:
            out = generate(
                "次の記事タイトルを、スマホで2行に収まるよう全角28字以内に短くしてください。"
                "検索されそうな言葉（悩み・対象・テーマ）は残し、意味は変えず、煽らないこと。"
                "タイトル1行だけを返してください。\n\n" + title
            ).strip()
        except LLMRateLimited:
            raise
        except Exception as e:  # noqa: BLE001
            log(f"  rewrite: タイトルの短縮に失敗（{e}）")
            break
        new = out.splitlines()[0].lstrip("# ").strip() if out else ""
        if new and title_length(new) < title_length(title):
            title = new
    if title_length(title) > TITLE_MAX:
        log(f"  rewrite: タイトルが2行を超える可能性（{title_length(title):g}字）: {title}")
    return title


def concept_rewrite(draft: dict, topic: dict) -> dict:
    """2nd pass: サイトの声に「コンセプトリライト」。

    - 徹底的な共感・肯定のトーンへ
    - 短い構成（結論と責めなくていい理由→楽になる手→根拠と注意→まとめ）へ整える
    - 禁止語を deterministic に除去
    - 医療・安全の危険断定があれば公開を止める（YMYLBlocked）
    """
    prompt = (
        read_prompt("concept_rewrite")
        .replace("{{CONCEPT}}", read_prompt("_concept"))
        .replace("{{TYPE}}", draft.get("articleType", ""))
        .replace("{{TITLE}}", draft.get("title", ""))
        .replace("{{DESCRIPTION}}", draft.get("description", ""))
        .replace("{{BODY}}", draft.get("body_md", ""))
    )
    out = generate_json(prompt, temperature=0.6)
    art = dict(draft)
    for k in ("title", "description", "body_md"):
        if out.get(k):
            art[k] = out[k].strip()

    # 0) 長すぎたら1回だけ短くする（短くできなければ元のまま進む）
    art["body_md"] = _shorten(art["body_md"], _MAX_CHARS.get(art.get("articleType", ""), _MAX_CHARS_DEFAULT))

    art["title"] = _shorten_title(art["title"])

    # 1) 禁止語の除去（最大2回の言い換えパス）
    #    タイトルと本文は別々に直す（本文だけ直してもタイトルの禁止語は消えないため）
    for _ in range(2):
        title_hits = check_banned(art["title"])
        if title_hits:
            log(f"  rewrite: タイトルに禁止語 {title_hits} → 言い換え")
            new_title = generate(
                "次の記事タイトルから、禁止語「" + "」「".join(title_hits) + "」を、"
                "かぎかっこ内の引用も含めて一切使わない表現に書き換えてください"
                "（例：「やるべきこと」→「やること」）。タイトル1行だけを返してください。\n\n"
                + art["title"]
            ).strip()
            if new_title:
                art["title"] = new_title.splitlines()[0].lstrip("# ").strip()

        body_hits = check_banned(art["body_md"])
        if body_hits:
            log(f"  rewrite: 禁止語 {body_hits} → 言い換え")
            art["body_md"] = generate(
                "次の記事本文から、禁止語「" + "」「".join(body_hits) + "」を、"
                "意味を変えずに一切使わない表現へ全て書き換えてください。"
                "マークダウンの見出し・箇条書き構造は保ち、本文だけを返してください。\n\n"
                + art["body_md"]
            ).strip()
    if check_banned(art["title"] + "\n" + art["body_md"]):
        raise RuntimeError("禁止語を除去できませんでした")

    # 2) YMYL ハードストップ
    flags = check_ymyl(art["title"] + "\n" + art.get("description", "") + "\n" + art["body_md"])
    if flags:
        raise YMYLBlocked(flags)

    # 3) レイアウトが自動で付ける締めブロックと重複したら削る
    art["body_md"] = _strip_dupe_closing(art["body_md"])
    return art


def _shorten(md: str, limit: int) -> str:
    before = body_length(md)
    if before <= limit:
        return md
    try:
        out = generate(
            f"次の記事本文を、疲れた親がスマホで読む前提で、{limit - 100}字以内に短くしてください。\n"
            "- くり返し・背景説明・言い換えを削る。新しい情報は足さない\n"
            "- 冒頭の結論と「責めなくていい理由」、最初の見出しの「具体的に楽になる手」は残す\n"
            "- `> 📊` の引用ブロック（出典名を含む）、相談先、安全・体調の注意は、短くしても必ず残す\n"
            "- 1段落は1〜2文。見出しは ## と ### のみ。`## まとめ` は残す\n"
            "- 本文のマークダウンだけを返す（前置き・説明は書かない）\n\n" + md,
            temperature=0.3,
        ).strip()
    except LLMRateLimited:
        raise
    except Exception as e:  # noqa: BLE001
        log(f"  rewrite: 短縮に失敗（{e}）→ 元の長さのまま")
        return md
    out = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", out).strip()
    # 必要なものが消えていたら採用しない（相談先・注意・出典・まとめ）
    kept = all(w in out for w in ("## まとめ", "📊", "相談", "アレルギー", "誤飲") if w in md)
    after = body_length(out)
    if not kept or not limit * 0.4 <= after < before:
        log(f"  rewrite: 短縮結果を不採用（{before}→{after}字）→ 元の長さのまま")
        return md
    log(f"  rewrite: 本文を短縮 {before}→{after}字")
    return out


def _strip_dupe_closing(md: str) -> str:
    md = re.sub(r"\n#{1,4}\s*(最後に、?あなたへ|さいごに、?あなたへ)[\s\S]*$", "\n", md)
    return md.rstrip() + "\n"
