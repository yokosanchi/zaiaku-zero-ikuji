"""Threads 投稿に添付する画像だけに、下帯「答えはブログで👇」を付ける。

サイトのアイキャッチ（public/images/thumb/）は一切書き換えず、帯つきの別ファイルを
public/images/threads/ に書き出す。帯は元画像の「下に継ぎ足す」ので、見出しや被写体は隠れない。
"""

from __future__ import annotations

from .thumbnail import _HEAD, _INK, _font
from .util import ROOT, SCRIPTS, log

BANNER_TEXT = "答えはブログで"
# 👇 は環境ごとの絵文字フォントの有無に左右されないよう画像で持つ（Noto Color Emoji / OFL）
_EMOJI = SCRIPTS / "assets" / "point_down.png"
_PUBLIC = ROOT / "public"
_DIR = "/images/threads/"

# 幅1200pxのときの寸法。画像の幅に合わせて拡縮する
_BAND_H, _PILL_W, _PILL_H, _FONT_SIZE, _EMOJI_H, _GAP = 160, 860, 124, 84, 88, 20


def _threads_path(og_image: str) -> str:
    return _DIR + og_image.rsplit("/", 1)[-1]


def render(og_image: str) -> str | None:
    """帯つき画像を書き出してパスを返す。失敗しても記事の公開は止めない（None → 元画像で投稿）。"""
    try:
        from PIL import Image, ImageDraw

        src = Image.open(_PUBLIC / og_image.lstrip("/")).convert("RGB")
        w, h = src.size
        s = w / 1200
        band_h = round(_BAND_H * s)

        out = Image.new("RGB", (w, h + band_h), _INK["coral"])
        out.paste(src, (0, 0))
        d = ImageDraw.Draw(out)

        cx, cy = w / 2, h + band_h / 2
        pw, ph = _PILL_W * s, _PILL_H * s
        d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), radius=ph / 2, fill="#FFFFFF")

        font = _font(round(_FONT_SIZE * s))
        emoji = Image.open(_EMOJI).convert("RGBA")
        eh = round(_EMOJI_H * s)
        emoji = emoji.resize((round(emoji.width * eh / emoji.height), eh), Image.LANCZOS)

        left, top, right, bottom = d.textbbox((0, 0), BANNER_TEXT, font=font)
        text_w, gap = right - left, _GAP * s
        x = cx - (text_w + gap + emoji.width) / 2
        d.text((x - left, cy - (top + bottom) / 2), BANNER_TEXT, font=font, fill=_HEAD)
        out.paste(emoji, (round(x + text_w + gap), round(cy - eh / 2)), emoji)

        path = _threads_path(og_image)
        dest = _PUBLIC / path.lstrip("/")
        dest.parent.mkdir(parents=True, exist_ok=True)
        out.save(dest, quality=90)  # quality は JPEG のみ有効
        log(f"  threads image: public{path}")
        return path
    except Exception as e:  # noqa: BLE001
        log(f"  Threads 用画像の生成に失敗（{e}）→ 元のアイキャッチで投稿")
        return None


def image_for(og_image: str | None) -> str | None:
    """投稿に添付する画像。帯つきがあればそれ、無ければ（過去記事など）元のアイキャッチ。"""
    if not og_image:
        return None
    path = _threads_path(og_image)
    return path if (_PUBLIC / path.lstrip("/")).exists() else og_image
