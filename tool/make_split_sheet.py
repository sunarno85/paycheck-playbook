#!/usr/bin/env python3
"""Buat one-page "Paycheck Split Sheet" (PNG) untuk pinned post.

Output: docs/split-sheet.png (1080x1350) — dipakai sebagai link balasan
komentar "SPLIT" dan bisa dikirim langsung lewat DM.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "split-sheet.png"

W, H = 1080, 1350
M = 72  # margin
BOLD = "/system/fonts/DroidSans-Bold.ttf"
REG = "/system/fonts/Roboto-Regular.ttf"

BG_TOP = (15, 61, 62)
BG_BOT = (7, 31, 43)
CARD = (12, 51, 53)
CARD_LINE = (30, 90, 87)
ACCENT = (143, 227, 208)
ACCENT_2 = (87, 197, 176)
INK = (232, 245, 241)
MUTED = (168, 220, 209)
DARK = (6, 42, 42)

assert Path(BOLD).exists(), f"font missing: {BOLD}"
assert Path(REG).exists(), f"font missing: {REG}"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def width(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont) -> float:
    return draw.textlength(text, font=f)


def check(draw, text, f, limit, where):
    got = width(draw, text, f)
    if got > limit:
        raise SystemExit(f"OVERFLOW {where}: {got:.0f}px > {limit}px -> {text!r}")


def tracked(draw, xy, text, f, spacing, fill):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, fill=fill)
        x += width(draw, ch, f) + spacing
    return x - spacing


def gradient() -> Image.Image:
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line(
            [(0, y), (W, y)],
            fill=tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT)),
        )
    return im


def main() -> None:
    im = gradient()
    d = ImageDraw.Draw(im)

    # --- eyebrow -----------------------------------------------------------
    f_eyebrow = font(BOLD, 28)
    end = tracked(d, (M, 66), "PAYCHECK LAB", f_eyebrow, 9, ACCENT)
    d.rectangle([M, 108, end, 112], fill=ACCENT_2)

    # --- title -------------------------------------------------------------
    f_title = font(BOLD, 84)
    t1, t2 = "The 1-Page", "Paycheck Split"
    check(d, t1, f_title, W - 2 * M, "title-1")
    check(d, t2, f_title, W - 2 * M, "title-2")
    d.text((M, 130), t1, font=f_title, fill=INK)
    d.text((M, 232), t2, font=f_title, fill=INK)

    # --- subtitle ----------------------------------------------------------
    f_sub = font(REG, 32)
    sub = "Fill it in on payday. Five minutes, then automate it."
    check(d, sub, f_sub, W - 2 * M, "subtitle")
    d.text((M, 342), sub, font=f_sub, fill=MUTED)

    # --- take-home card ----------------------------------------------------
    top = 404
    d.rounded_rectangle([M, top, W - M, top + 140], radius=20, fill=CARD,
                        outline=CARD_LINE, width=2)
    f_label = font(BOLD, 24)
    d.text((M + 32, top + 24), "TAKE-HOME PAY THIS MONTH", font=f_label,
           fill=ACCENT)
    f_big = font(BOLD, 58)
    d.text((M + 32, top + 64), "$ ______________", font=f_big, fill=INK)
    f_note = font(REG, 22)
    note = "use net pay, not gross"
    d.text((W - M - 32 - width(d, note, f_note), top + 78), note,
           font=f_note, fill=MUTED)

    # --- split rows --------------------------------------------------------
    rows = [
        ("50%", "NEEDS", "rent · groceries · utilities · minimum debt"),
        ("30%", "WANTS", "eating out · subscriptions · fun"),
        ("20%", "FUTURE", "savings · investing · extra debt payoff"),
    ]
    f_pct = font(BOLD, 36)
    f_name = font(BOLD, 40)
    f_desc = font(REG, 25)
    f_amt = font(BOLD, 34)

    y = 570
    for pct, name, desc in rows:
        d.rounded_rectangle([M, y, W - M, y + 136], radius=20, fill=CARD,
                            outline=CARD_LINE, width=2)
        d.rounded_rectangle([M + 24, y + 36, M + 24 + 104, y + 100],
                            radius=14, fill=ACCENT_2)
        pw = width(d, pct, f_pct)
        d.text((M + 24 + (104 - pw) / 2, y + 46), pct, font=f_pct, fill=DARK)

        check(d, name, f_name, 420, f"name-{name}")
        d.text((M + 156, y + 26), name, font=f_name, fill=INK)
        check(d, desc, f_desc, W - M - 24 - (M + 156) - 190, f"desc-{name}")
        d.text((M + 156, y + 78), desc, font=f_desc, fill=MUTED)

        amt = "$ ________"
        d.text((W - M - 24 - width(d, amt, f_amt), y + 52), amt,
               font=f_amt, fill=ACCENT)
        y += 150

    # --- rule --------------------------------------------------------------
    f_rule = font(BOLD, 28)
    rule = "If needs pass 50%, shrink wants first — not your future."
    check(d, rule, f_rule, W - 2 * M, "rule")
    d.text((M, 1030), rule, font=f_rule, fill=INK)

    # --- checklist ---------------------------------------------------------
    f_item = font(REG, 27)
    items = [
        "Write your take-home pay",
        "List the fixed bills",
        "Set auto-transfer on payday",
        "Set one spending cap",
        "Check again on day 3",
    ]
    col_w = (W - 2 * M - 24) // 2
    for i, item in enumerate(items):
        col = i % 2
        row = i // 2
        x = M + col * (col_w + 24)
        yy = 1096 + row * 44
        d.rounded_rectangle([x, yy + 2, x + 26, yy + 28], radius=6,
                            outline=ACCENT, width=2)
        check(d, item, f_item, col_w - 40, f"item-{i}")
        d.text((x + 40, yy), item, font=f_item, fill=INK)

    # --- footer ------------------------------------------------------------
    d.line([M, 1246, W - M, 1246], fill=CARD_LINE, width=2)
    f_foot = font(REG, 21)
    foot = "Educational only — not financial advice. Example numbers; yours will differ."
    check(d, foot, f_foot, W - 2 * M, "footer")
    d.text((M, 1270), foot, font=f_foot, fill=MUTED)
    f_link = font(BOLD, 21)
    link = "facebook.com/paychecklab"
    d.text((W - M - width(d, link, f_link), 1302), link, font=f_link,
           fill=ACCENT)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} {im.size[0]}x{im.size[1]} {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
