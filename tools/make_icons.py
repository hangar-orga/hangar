"""Generates the Hangar app icons (iPhone home screen, PWA, favicon) into app/static/icons/.
Run once locally: python tools/make_icons.py  (needs Pillow)."""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "icons"
S = 1024  # drawing canvas, scaled down afterwards for clean antialiasing

TOP, BOTTOM = (28, 34, 78), (10, 12, 22)     # background gradient
ARCH = (120, 150, 255)                       # hangar roof
ARCH2 = (180, 120, 255)
RACK = (30, 34, 52)
SLOT = (58, 64, 92)
GREEN = (52, 211, 120)
BLUE = (96, 165, 250)


def gradient():
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        f = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(int(a + (b - a) * f) for a, b in zip(TOP, BOTTOM)))
    return img


def draw(maskable=False):
    img = gradient()
    scale = 0.80 if maskable else 1.0
    c = S / 2

    def P(x, y):  # coordinates on a 1000-grid, centred and scaled
        return (c + (x - 500) * scale * S / 1000, c + (y - 500) * scale * S / 1000)

    # soft glow behind the roof
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    x0, y0 = P(170, 230); x1, y1 = P(830, 890)
    gd.ellipse([x0, y0, x1, y1], fill=(110, 120, 255, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.06))
    img.paste(glow, (0, 0), glow)

    d = ImageDraw.Draw(img)
    # hangar roof: thick arch (half ellipse) with a two-colour stroke
    w = int(64 * scale * S / 1000)
    ax0, ay0 = P(165, 250); ax1, ay1 = P(835, 920)
    steps = 90  # colour gradient along the arch
    for k in range(steps):
        f = k / (steps - 1)
        col = tuple(int(a + (b - a) * f) for a, b in zip(ARCH, ARCH2))
        d.arc([ax0, ay0, ax1, ay1], start=180 + k * 2, end=180 + k * 2 + 3, fill=col, width=w)
    # walls down to the floor
    lx, ly = P(165 + 32, 585); bx, by = P(165 + 32, 800)
    d.line([(lx, ly), (bx, by)], fill=ARCH, width=w)
    rx, ry = P(835 - 32, 585); rbx, rby = P(835 - 32, 800)
    d.line([(rx, ry), (rbx, rby)], fill=ARCH2, width=w)
    # floor
    fx0, fy0 = P(150, 790); fx1, fy1 = P(850, 830)
    d.rounded_rectangle([fx0, fy0, fx1, fy1], radius=int(20 * scale * S / 1000), fill=(70, 80, 140))

    # three servers parked inside
    for i in range(3):
        y = 470 + i * 105
        rx0, ry0 = P(300, y); rx1, ry1 = P(700, y + 80)
        d.rounded_rectangle([rx0, ry0, rx1, ry1], radius=int(18 * scale * S / 1000), fill=RACK)
        cx, cy = P(345, y + 40)
        r = 13 * scale * S / 1000
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BLUE if i == 0 else GREEN)
        for k in range(3):
            sx0, sy0 = P(400 + k * 34, y + 22); sx1, sy1 = P(414 + k * 34, y + 58)
            d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=int(5 * scale * S / 1000), fill=SLOT)
        bx0, by0 = P(530, y + 33); bx1, by1 = P(665, y + 47)
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=int(7 * scale * S / 1000), fill=SLOT)
        frac = (0.7, 0.4, 0.55)[i]
        bx2, _ = P(530 + 135 * frac, y)
        d.rounded_rectangle([bx0, by0, bx2, by1], radius=int(7 * scale * S / 1000), fill=BLUE)
    return img


# ---------------------------------------------------------------- Auswahl in den Einstellungen: 3 Formen x 5 Farben
# name: (background top, bottom, stroke left, stroke right, detail colour)
COLORS = {
    "night":  ((28, 34, 78),   (10, 12, 22),    (120, 150, 255), (180, 120, 255), (96, 165, 250)),
    "light":  ((255, 255, 255), (228, 232, 242), (37, 99, 235),   (124, 77, 230),  (37, 125, 224)),
    "black":  ((26, 26, 28),   (0, 0, 0),       (245, 245, 247), (170, 170, 178), (245, 245, 247)),
    "sunset": ((255, 140, 80), (200, 40, 130),  (255, 255, 255), (255, 232, 214), (255, 255, 255)),
    "ocean":  ((40, 200, 190), (18, 80, 170),   (255, 255, 255), (206, 244, 255), (255, 255, 255)),
}
SHAPES = ("hangar", "line", "plane")


def variant(shape, color):
    top, bottom, a, b, detail = COLORS[color]
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        f = y / (S - 1)
        d.line([(0, y), (S, y)], fill=tuple(int(x + (z - x) * f) for x, z in zip(top, bottom)))
    u = S / 1000

    def box(x0, y0, x1, y1, r, fill):
        d.rounded_rectangle([x0 * u, y0 * u, x1 * u, y1 * u], radius=r * u, fill=fill)

    def mix(f):
        return tuple(int(x + (z - x) * f) for x, z in zip(a, b))

    # roof: half ellipse with round caps, colour runs from left to right
    w = {"hangar": 64, "line": 78, "plane": 64}[shape]
    cx, cy, rx, ry = 500, 585, 303, 305
    pts = [(cx - rx, 780 - i * (780 - cy) / 20) for i in range(21)]
    pts += [(cx - rx * math.cos(math.radians(k)), cy - ry * math.sin(math.radians(k))) for k in range(181)]
    pts += [(cx + rx, cy + i * (780 - cy) / 20) for i in range(21)]
    for i, (x, y) in enumerate(pts):
        x_f = (x - (cx - rx)) / (2 * rx)
        d.ellipse([(x - w / 2) * u, (y - w / 2) * u, (x + w / 2) * u, (y + w / 2) * u], fill=mix(x_f))
        if i:
            d.line([(pts[i - 1][0] * u, pts[i - 1][1] * u), (x * u, y * u)], fill=mix(x_f), width=int(w * u))
    box(150, 780 - w / 2, 850, 780 + w / 2, w / 2, mix(.5))

    if shape == "hangar":          # three servers parked inside
        plate = tuple(int(x * .55 + z * .45) for x, z in zip(bottom, mix(.5)))
        for i in range(3):
            y = 465 + i * 92
            box(300, y, 700, y + 68, 18, plate)
            d.ellipse([333 * u, (y + 22) * u, 357 * u, (y + 46) * u], fill=detail if color != "night" or i == 0 else GREEN)
            box(400, y + 27, 400 + (230, 140, 190)[i], y + 41, 7, detail)
    elif shape == "line":          # two calm lines, like the logo in the app
        box(370, 500, 630, 560, 30, detail)
        box(370, 625, 630, 685, 30, detail)
    else:                          # a paper plane ready for take-off
        d.polygon([(x * u, y * u) for x, y in ((300, 590), (710, 420), (555, 720), (495, 620))], fill=detail)
        d.line([(495 * u, 620 * u), (710 * u, 420 * u)], fill=bottom, width=int(12 * u))
    return img


def variants():
    out = OUT / "choice"
    out.mkdir(parents=True, exist_ok=True)
    for shape in SHAPES:
        for color in COLORS:
            variant(shape, color).resize((180, 180), Image.LANCZOS).save(out / f"{shape}-{color}.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    std, mask = draw(), draw(maskable=True)
    for size, name in ((180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png"),
                       (32, "favicon-32.png")):
        std.resize((size, size), Image.LANCZOS).save(OUT / name, optimize=True)
    mask.resize((512, 512), Image.LANCZOS).save(OUT / "icon-maskable-512.png", optimize=True)
    std.resize((1024, 1024)).save(OUT.parent.parent.parent / "docs" / "logo.png", optimize=True)
    variants()
    print("Icons written to", OUT)


if __name__ == "__main__":
    main()
