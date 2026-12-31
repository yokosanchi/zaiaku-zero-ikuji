"""既存記事のリライト計画（data/rewrite-progress.yml）を読む。

毎日の点検・毎週のSEO改善・広告本数の計算が、手作業のリライトとぶつからないようにするための窓口。
"""
from __future__ import annotations

import datetime
import re

import yaml

from .util import DATA

PLAN = DATA / "rewrite-progress.yml"


def load() -> dict:
    return (yaml.safe_load(PLAN.read_text(encoding="utf-8")) or {}) if PLAN.exists() else {}


def is_target(text: str) -> bool:
    """リライト対象（済み・未済とも）の記事か。対象は自動で本文を書き換えない。"""
    cutoff = str(load().get("cutoff") or "")
    m = re.search(r"^pubDate:\s*['\"]?(\d{4}-\d{2}-\d{2})", text, re.M)
    return bool(cutoff and m and m.group(1) <= cutoff)


def ad_added_dates() -> list[datetime.date]:
    """リライトで新しく PR 枠を入れた日付の一覧。"""
    return [datetime.date.fromisoformat(str(d["date"])) for d in load().get("done") or [] if d.get("ad_added")]
