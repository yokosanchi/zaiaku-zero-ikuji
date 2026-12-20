"""新着記事を Threads（Meta）へ自動投稿する。

必要な環境変数（未設定なら投稿をスキップするだけ）:
    THREADS_USER_ID       … Threads のユーザーID（数値）
    THREADS_ACCESS_TOKEN  … 長期アクセストークン（約60日・要リフレッシュ）

Threads Graph API（https://graph.threads.net/v1.0）を使う。標準ライブラリのみ。
投稿は3段階: メディアコンテナ作成 → 処理完了(status=FINISHED)をポーリングで待つ → publish。
（作成直後は Meta 側で画像取り込み中(IN_PROGRESS)のことが多く、待たずに publish すると
"Media Not Found" エラーになることがあるため。2026-09-27 に実際にこの失敗が発生し追加した）
本文は最大500字。画像URL（記事のOGP）を付けると表示・到達が良くなる。
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

import re

from .guardrails import check_banned, check_governance
from .util import CATEGORY_LABEL, log

SITE = "https://zaiaku-zero-ikuji.pages.dev"
BRAND_TAG = "#罪悪感ゼロ育児"
DEFAULT_TAGS = ["#育児", "#新米ママ", "#新米パパ", "#罪悪感ゼロ育児"]
_BASE = "https://graph.threads.net/v1.0"
_LIMIT = 500
# 公式上限500


def _creds() -> dict | None:
    uid = (os.environ.get("THREADS_USER_ID") or "").strip()
    tok = (os.environ.get("THREADS_ACCESS_TOKEN") or "").strip()
    return {"user_id": uid, "token": tok} if uid and tok else None


def _hashtag_safe(s: str) -> str:
    """ハッシュタグに使えない区切り文字・空白を除去する。"""
    return re.sub(r"[・/／\s#]", "", s or "")


def _build_tags(meta: dict) -> list[str]:
    """カテゴリ＋記事タグから毎回変わるハッシュタグを組み立てる。
    ブランドタグ(#罪悪感ゼロ育児)は毎回固定で入れ、それ以外を記事内容に応じて変える
    （固定4つの繰り返しだと発見されにくく、フォロワーにも同じ投稿の繰り返しに見えるため）。
    Threadsはハッシュタグを大量に付けるほど伸びるわけではなく、むしろ多すぎると
    "いかにも自動投稿"に見えて逆効果になりやすいため、最大3つ（カテゴリ1＋記事タグ1＋ブランド）に絞る。"""
    out: list[str] = []
    cat_label = CATEGORY_LABEL.get(meta.get("category") or "", "")
    cat_tag = _hashtag_safe(cat_label)
    if cat_tag:
        out.append(f"#{cat_tag}")
    for t in meta.get("tags") or []:
        tag = _hashtag_safe(t)
        if tag and f"#{tag}" not in out and len(out) < 2:
            out.append(f"#{tag}")
    out.append(BRAND_TAG)
    return out


def _summary_points(body_md: str) -> list[str]:
    """記事の「## まとめ」にある箇条書きを取り出す（投稿に載せる要点）。"""
    m = re.search(r"^## [^\n]*まとめ[^\n]*\n(.*?)(?=^## |\Z)", body_md or "", re.M | re.S)
    if not m:
        return []
    points: list[str] = []
    for line in m.group(1).splitlines():
        item = re.match(r"^[-*・]\s+(.+)", line)
        if not item:
            continue
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", item.group(1))  # リンクは文字だけ残す
        text = text.replace("**", "").strip().rstrip("。")
        if text:
            points.append(text)
    return points[:3]


def _compose_value_post(meta: dict, hook: str, url: str, tagline: str) -> str | None:
    """投稿だけでも役に立つ形（一文＋まとめの要点＋続きのリンク）。組めなければ None。"""
    # 産後うつの記事は相談窓口の案内と切り離して抜き出さない
    if meta.get("category") == "sango":
        return None
    points = _summary_points(meta.get("body_md") or "")
    while len(points) >= 2:
        parts = [hook] if hook else []
        parts.append("\n".join(f"・{p}" for p in points))
        parts.append(f"続きはこちら\n{url}")
        parts.append(tagline)
        text = "\n\n".join(parts)
        excerpt = "\n".join([hook, *points])
        # 抜き出しで注意書きが落ちる（対で書くルールを満たさない）場合は使わない
        if len(text) <= _LIMIT and not check_banned(excerpt) and not check_governance(excerpt):
            return text
        points = points[:-1]
    return None


def compose_post(meta: dict, slug: str, tags: list[str] | None = None) -> str:
    """記事メタから投稿本文を組み立てる（500字以内、ハッシュタグなし）。

    型: タイトル → description → 箇条書き（本文のH2見出し最大2つ）→
    返信を促す問い → リンク。tags引数は互換のため残すが使わない。
    """
    # Threads経由の流入を GA4 / Cloudflare Web Analytics で追えるようUTMを付与。
    # 末尾スラッシュ付きにして、Cloudflare Pages の /slug → /slug/ リダイレクトを挟まない
    # （リダイレクトを経由しないので UTM が確実にそのまま着地ページに届く）。
    url = f"{SITE}/blog/{slug.strip('/')}/?utm_source=threads&utm_medium=social&utm_campaign=auto_post"
    title = (meta.get("title") or "").strip()
    description = (meta.get("description") or "").strip()
    nl = chr(10)

    # 答えを全部出さないよう、箇条書きは本文のH2見出しを最大2つまでにする。
    headings: list[str] = []
    for line in (meta.get("body_md") or "").splitlines():
        stripped = line.strip()
        if not stripped.startswith("## ") or stripped.startswith("### "):
            continue
        heading = stripped[3:].strip().strip("#").strip()
        heading = heading.replace("**", "").replace("`", "")
        if heading and "まとめ" not in heading:
            headings.append(heading)
        if len(headings) >= 2:
            break

    def build(desc: str, heads: list[str], ttl: str) -> str:
        parts: list[str] = []
        if ttl:
            parts.append(ttl)
        if desc:
            parts.append(desc)
        if heads:
            parts.append("こんなことを書いています👇" + nl + nl.join(f"・{h}" for h in heads))
        parts.append("みなさんは、こういうときどうしていますか？")
        parts.append(f"詳しくはこちら👇{nl}{url}")
        return (nl + nl).join(parts)

    text = build(description, headings, title)
    # 500字を超える場合は、リンクURLが途中で切れないようリンクより前から削る。
    # まず箇条書きを1つずつ減らし、次にdescription、最後にタイトルを詰める。
    while len(text) > _LIMIT and headings:
        headings = headings[:-1]
        text = build(description, headings, title)
    while len(text) > _LIMIT and description:
        overflow = len(text) - _LIMIT
        keep = max(0, len(description) - overflow - 1)
        description = description[:keep].rstrip("、。・ ") + ("…" if keep else "")
        text = build(description, headings, title)
    while len(text) > _LIMIT and title:
        overflow = len(text) - _LIMIT
        keep = max(0, len(title) - overflow - 1)
        title = title[:keep].rstrip("、。・ ") + ("…" if keep else "")
        text = build(description, headings, title)
    return text


def _post_form(url: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"User-Agent": "kzi-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _get(url: str, params: dict) -> dict:
    q = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": "kzi-bot/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def refresh_token() -> str | None:
    """長期トークンを延長する（>24h経過が条件）。新トークンを返す。失敗で None。
    ※GitHub Secrets への書き戻しは自動化されない。戻り値をログに出すだけ。"""
    c = _creds()
    if not c:
        return None
    try:
        res = _get(
            f"{_BASE}/refresh_access_token",
            {"grant_type": "th_refresh_token", "access_token": c["token"]},
        )
        new = res.get("access_token")
        if new and new != c["token"]:
            log("  Threads: トークンをリフレッシュ（新トークンを Secret に反映してください）")
        return new
    except Exception as e:  # noqa: BLE001
        log(f"  Threads: トークンリフレッシュ不可（{e}）")
        return None


def _wait_for_container_ready(container_id: str, token: str, *, timeout: int = 60, interval: int = 3) -> tuple[bool, str]:
    """メディアコンテナの処理完了(status=FINISHED)を待つ。(準備できたか, 状態) を返す。

    作成直後のコンテナは Meta 側で画像の取り込み等を非同期処理中(IN_PROGRESS)であり、
    それを待たずに publish すると「Media Not Found」エラーになることがある
    （公式ドキュメントが status のポーリングを推奨している）。"""
    waited = 0
    while waited < timeout:
        try:
            resp = _get(f"{_BASE}/{container_id}", {"fields": "status,error_message", "access_token": token})
        except Exception as e:  # noqa: BLE001
            return False, f"status確認に失敗: {e}"
        status = resp.get("status")
        if status == "FINISHED":
            return True, status
        if status in ("ERROR", "EXPIRED"):
            return False, f"{status}: {resp.get('error_message', '')}"
        time.sleep(interval)
        waited += interval
    return False, "TIMEOUT"


def post(text: str, image_url: str | None = None) -> str | None:
    """投稿する。成功で投稿ID、キー未設定や失敗で None。"""
    c = _creds()
    if not c:
        log("  Threads: キー未設定 → 投稿スキップ")
        return None

    params = {"access_token": c["token"], "text": text}
    if image_url:
        params["media_type"] = "IMAGE"
        params["image_url"] = image_url if image_url.startswith("http") else SITE + image_url
    else:
        params["media_type"] = "TEXT"

    try:
        created = _post_form(f"{_BASE}/{c['user_id']}/threads", params)
        cid = created.get("id")
        if not cid:
            log(f"  Threads: コンテナ作成に失敗 {json.dumps(created)[:200]}")
            return None

        ready, status = _wait_for_container_ready(cid, c["token"])
        if not ready:
            log(f"  Threads: コンテナの処理待ちに失敗（{status}） → 公開を中止")
            return None

        published = _post_form(
            f"{_BASE}/{c['user_id']}/threads_publish",
            {"access_token": c["token"], "creation_id": cid},
        )
        pid = published.get("id")
        log(f"  Threads: 投稿しました id={pid}")
        return pid
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "ignore")[:400]
        log(f"  Threads: 投稿失敗 HTTP {e.code}: {detail}")
        return None
    except Exception as e:  # noqa: BLE001
        log(f"  Threads: 投稿失敗 {e}")
        return None
