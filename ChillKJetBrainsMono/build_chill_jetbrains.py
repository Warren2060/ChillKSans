from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

from fontTools.misc.timeTools import timestampNow
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable


ROOT = Path(__file__).resolve().parent
JETBRAINS_PATH = ROOT / "JetBrainsMonoNerdFont-Regular.ttf"
CHILL_PATH = ROOT / "Chill-K-Sans.otf"
OUTPUT_PATH = ROOT / "ChillKJetbrainsMono-Regular.ttf"

FAMILY_EN = "Chill K Jetbrains Mono"
FAMILY_ZH = "寒蝉宽黑 混 JetBrains Mono"
POSTSCRIPT_NAME = "ChillKJetbrainsMono-Regular"
VERSION = "1.0"

CJK_RANGES = (
    (0x2E80, 0x33FF),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xF900, 0xFAFF),
    (0xFE10, 0xFE4F),
    (0xFF00, 0xFFEF),
)

EMPTY_CJK_PLACEHOLDERS = {
    0x20CD0,
    0x25ED7,
    0x2C27C,
    0x2F8D2,
}

OPENING_PAIRS = {
    0x3008,
    0x300A,
    0x300C,
    0x300E,
    0x3010,
    0x3014,
    0x3016,
    0x3018,
    0x301A,
    0x301D,
    0xFF08,
    0xFF3B,
    0xFF5B,
    0xFF5F,
    0xFF62,
}

CLOSING_PAIRS = {
    0x3009,
    0x300B,
    0x300D,
    0x300F,
    0x3011,
    0x3015,
    0x3017,
    0x3019,
    0x301B,
    0x301E,
    0x301F,
    0xFF09,
    0xFF3D,
    0xFF5D,
    0xFF60,
    0xFF63,
}

PAIR_SPACING_INCREMENT = 50


def in_cjk_scope(codepoint: int) -> bool:
    return any(start <= codepoint <= end for start, end in CJK_RANGES)


def adjusted_metrics(codepoint: int, source_advance: int, bounds):
    category = unicodedata.category(chr(codepoint))
    is_punctuation = category.startswith("P")
    advance = 1200 if is_punctuation and source_advance < 1200 else source_advance
    transform = (1, 0, 0, 1, 0, 0)

    if codepoint == 0xFF62 and bounds is not None:
        old_right_gap = source_advance - bounds[2]
        shift_x = round(advance - old_right_gap - bounds[2])
        transform = (1, 0, 0, 1, shift_x, 0)
    elif codepoint == 0xFF65 and bounds is not None:
        ink_width = bounds[2] - bounds[0]
        target_ink_width = ink_width + (ink_width % 2)
        scale_x = target_ink_width / ink_width
        target_x_min = (advance - target_ink_width) / 2
        translate_x = target_x_min - bounds[0] * scale_x
        transform = (scale_x, 0, 0, 1, translate_x, 0)

    if codepoint in OPENING_PAIRS:
        scale_x, skew_x, skew_y, scale_y, translate_x, translate_y = transform
        transform = (
            scale_x,
            skew_x,
            skew_y,
            scale_y,
            translate_x - PAIR_SPACING_INCREMENT,
            translate_y,
        )
    elif codepoint in CLOSING_PAIRS:
        scale_x, skew_x, skew_y, scale_y, translate_x, translate_y = transform
        transform = (
            scale_x,
            skew_x,
            skew_y,
            scale_y,
            translate_x + PAIR_SPACING_INCREMENT,
            translate_y,
        )

    return advance, transform


def add_name(name_table, value, name_id, language_id):
    name_table.setName(value, name_id, 3, 1, language_id)


def build_name_table(jb_font, chill_font):
    name_table = newTable("name")
    name_table.names = []

    copyright_text = (
        "JetBrains Mono: "
        + jb_font["name"].getDebugName(0)
        + "\nChill K Sans: "
        + chill_font["name"].getDebugName(0)
    )
    trademark = jb_font["name"].getDebugName(7) or ""
    designers = "; ".join(
        value
        for value in (
            jb_font["name"].getDebugName(9),
            chill_font["name"].getDebugName(9),
        )
        if value
    )
    license_text = (
        "JetBrains Mono: "
        + jb_font["name"].getDebugName(13)
        + "\nChill K Sans: "
        + chill_font["name"].getDebugName(13)
    )
    license_url = "https://scripts.sil.org/OFL"
    manufacturer = "JetBrains; Project Welai (Glow Sans); derivative merge"
    vendor_url = jb_font["name"].getDebugName(11) or "https://www.jetbrains.com"
    unique_id = f"{VERSION};CLKJ;{FAMILY_EN} Regular"
    description_en = (
        "Chill K Sans CJK outlines merged with JetBrains Mono Latin, "
        "ligatures, and Nerd Font icons."
    )
    description_zh = (
        "寒蝉宽黑 CJK 字形与 JetBrains Mono 拉丁字形、连字及 Nerd Font 图标合并。"
    )

    english = {
        0: copyright_text,
        1: FAMILY_EN,
        2: "Regular",
        3: unique_id,
        4: FAMILY_EN + " Regular",
        5: "Version " + VERSION,
        6: POSTSCRIPT_NAME,
        7: trademark,
        8: manufacturer,
        9: designers,
        10: description_en,
        11: vendor_url,
        12: vendor_url,
        13: license_text,
        14: license_url,
        16: FAMILY_EN,
        17: "Regular",
        18: FAMILY_EN + " Regular",
        21: FAMILY_EN,
        22: "Regular",
    }
    for name_id, value in english.items():
        add_name(name_table, value, name_id, 0x0409)

    chinese = {
        1: FAMILY_ZH,
        2: "Regular",
        3: unique_id,
        4: FAMILY_ZH + " Regular",
        5: "Version " + VERSION,
        6: POSTSCRIPT_NAME,
        7: trademark,
        8: manufacturer,
        9: designers,
        10: description_zh,
        11: vendor_url,
        12: vendor_url,
        13: license_text,
        14: license_url,
        16: FAMILY_ZH,
        17: "Regular",
        18: FAMILY_ZH + " Regular",
        21: FAMILY_ZH,
        22: "Regular",
    }
    for name_id, value in chinese.items():
        add_name(name_table, value, name_id, 0x0804)

    return name_table


def update_cmap(font, codepoint_to_name):
    for table in font["cmap"].tables:
        if table.format == 4:
            for codepoint, glyph_name in codepoint_to_name.items():
                if codepoint <= 0xFFFF:
                    table.cmap[codepoint] = glyph_name
        elif table.format in (12, 13):
            table.cmap.update(codepoint_to_name)


def main():
    if not JETBRAINS_PATH.exists():
        raise FileNotFoundError(JETBRAINS_PATH)
    if not CHILL_PATH.exists():
        raise FileNotFoundError(CHILL_PATH)

    target = TTFont(str(JETBRAINS_PATH))
    chill = TTFont(str(CHILL_PATH), lazy=True)

    chill_cmap = chill.getBestCmap()
    chill_metrics = chill["hmtx"].metrics
    chill_glyph_set = chill.getGlyphSet()
    target_glyf = target["glyf"]
    target_hmtx = target["hmtx"].metrics

    imports = []
    for codepoint in sorted(chill_cmap):
        if (
            in_cjk_scope(codepoint)
            and codepoint not in EMPTY_CJK_PLACEHOLDERS
        ):
            imports.append((codepoint, chill_cmap[codepoint]))

    existing_order = target.getGlyphOrder()
    new_names = [f"clj.u{codepoint:04X}" for codepoint, _ in imports]
    if set(existing_order).intersection(new_names):
        raise RuntimeError("Generated glyph names collide with JetBrains glyphs")

    target.setGlyphOrder(existing_order + new_names)
    codepoint_to_name = {}
    adjusted = []

    for index, (codepoint, source_name) in enumerate(imports, start=1):
        target_name = f"clj.u{codepoint:04X}"
        source_glyph = chill_glyph_set[source_name]
        bounds_pen = BoundsPen(chill_glyph_set)
        source_glyph.draw(bounds_pen)
        source_advance = chill_metrics[source_name][0]
        advance, transform = adjusted_metrics(
            codepoint, source_advance, bounds_pen.bounds
        )

        tt_pen = TTGlyphPen(None)
        quad_pen = Cu2QuPen(tt_pen, max_err=0.5, reverse_direction=True)
        if transform != (1, 0, 0, 1, 0, 0):
            output_pen = TransformPen(quad_pen, transform)
        else:
            output_pen = quad_pen
        source_glyph.draw(output_pen)
        glyph = tt_pen.glyph()
        target_glyf.glyphs[target_name] = glyph
        glyph.recalcBounds(target_glyf)
        left_side_bearing = getattr(glyph, "xMin", 0)
        target_hmtx[target_name] = (advance, left_side_bearing)
        codepoint_to_name[codepoint] = target_name

        if advance != source_advance or transform != (1, 0, 0, 1, 0, 0):
            adjusted.append(
                (codepoint, source_advance, advance, transform)
            )

        if index % 2000 == 0 or index == len(imports):
            print(f"converted {index}/{len(imports)} CJK glyphs", flush=True)

    update_cmap(target, codepoint_to_name)
    target["name"] = build_name_table(target, chill)
    target["head"].fontRevision = float(VERSION)
    target["head"].modified = timestampNow()
    target["maxp"].numGlyphs = len(target.getGlyphOrder())
    target["maxp"].recalc(target)
    target["hhea"].recalc(target)
    target["OS/2"].recalcAvgCharWidth(target)
    target["OS/2"].recalcUnicodeRanges(target)
    target["OS/2"].updateFirstAndLastCharIndex(target)

    target.save(str(OUTPUT_PATH))
    chill.close()
    target.close()

    print(f"saved {OUTPUT_PATH}")
    print(f"imported glyphs: {len(imports)}")
    print("adjusted punctuation:")
    for codepoint, old_advance, new_advance, transform in adjusted:
        print(
            f"  U+{codepoint:04X} {chr(codepoint)}: "
            f"{old_advance}->{new_advance}, transform={transform}"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        raise
