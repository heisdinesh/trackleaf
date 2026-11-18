"""out/*.pbm -> out/*.png (looks like the 0.96" white OLED, 4x) + out/all.png contact sheet."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "out"
S, PAD = 4, 14
ON, OFF, BEZEL = (235, 245, 255), (8, 10, 14), (34, 36, 42)


def load(p: Path) -> Image.Image:
    rows = p.read_text().split("\n")[2:66]
    img = Image.new("RGB", (128 * S, 64 * S), OFF)
    d = ImageDraw.Draw(img)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "1":
                d.rectangle([x * S, y * S, x * S + S - 1, y * S + S - 1], fill=ON)
    framed = Image.new("RGB", (img.width + 2 * PAD, img.height + 2 * PAD), BEZEL)
    framed.paste(img, (PAD, PAD))
    return framed


tiles = []
for p in sorted(OUT.glob("*.pbm")):
    im = load(p)
    im.save(p.with_suffix(".png"))
    tiles.append((p.stem, im))

w, h = tiles[0][1].size
cols, label = 2, 30
sheet = Image.new("RGB", (cols * w + (cols + 1) * 20, ((len(tiles) + 1) // 2) * (h + label + 20) + 20), (250, 250, 250))
d = ImageDraw.Draw(sheet)
for i, (name, im) in enumerate(tiles):
    x = 20 + (i % cols) * (w + 20)
    y = 20 + (i // cols) * (h + label + 20)
    d.text((x, y + 4), name.split("_", 1)[1].replace("_", " "), fill=(40, 40, 40))
    sheet.paste(im, (x, y + label))
sheet.save(OUT / "all.png")
print(f"wrote {len(tiles)} screens -> {OUT}/all.png")
