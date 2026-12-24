"""Subset Noto Serif TC (SIL OFL) to the characters of src/ui and src/content.

uv run --with fonttools --with brotli scripts-ui/font.py
"""

from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
SOURCE = Path("C:/Windows/Fonts/NotoSerifTC-VF.ttf")
TARGET = ROOT / "assets" / "fonts" / "serif.woff2"
WEIGHTS = (300, 600)
LATIN = "".join(map(chr, range(0x20, 0x7F))) + "·°×−–—‘’“”…½Ø³²àèéìòùÀÈÉÌÒÙ"


def used_characters():
    files = [*ROOT.glob("src/ui/*.js"), *ROOT.glob("src/content/*.js")]
    text = "".join(path.read_text(encoding="utf-8") for path in files)
    return sorted(set(text + LATIN) - {"\n", "\r", "\t"})


def build():
    characters = used_characters()
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern", "liga", "tnum", "lnum", "palt", "halt", "locl"]
    options.name_IDs = [0, 1, 2, 13, 14]
    options.notdef_outline = True
    font = TTFont(SOURCE)
    missing = [c for c in characters if ord(c) not in font.getBestCmap()]
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[ord(c) for c in characters])
    subsetter.subset(font)
    font = instancer.instantiateVariableFont(font, {"wght": WEIGHTS})
    font.flavor = "woff2"
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    font.save(TARGET)
    print(f"{len(characters)} characters, missing {missing}, {TARGET.stat().st_size / 1024:.0f} KB")


build()
