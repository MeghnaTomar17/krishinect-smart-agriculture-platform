"""Generate the original KrishiNect contour monogram and offline brand assets.

No input images, network, or embedded font files. Pillow is only an export-time
dependency; the wordmark uses the existing Georgia/system-serif typography.
"""

from pathlib import Path
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend/public/brand"
EMAIL = ROOT / "backend/app/assets/brand-symbol.png"
FOREST, SPROUT, IVORY, CANOPY = "#142B23", "#B8D86B", "#F3F0E5", "#355744"
PALETTES = {"light": (FOREST, SPROUT, IVORY, FOREST), "dark": (SPROUT, FOREST, CANOPY, IVORY),
            "mono": ("#000000", "#FFFFFF", "#FFFFFF", "#000000")}
# One shared stem, two branching cultivation contours, one inset contour.
CURVES = ((18, 33, 27, 21, 39, 15, 51, 15), (18, 33, 30, 35, 42, 42, 51, 49),
          (31, 29, 37, 26, 44, 26, 51, 26))


def mark(variant):
    tile, primary, secondary, _ = PALETTES[variant]
    paths = [f'<rect width="64" height="64" rx="12" fill="{tile}"/>',
             f'<path d="M18 15V49" stroke="{primary}" stroke-width="6" stroke-linecap="round"/>']
    for i, (x, y, a, b, c, d, e, f) in enumerate(CURVES):
        paths.append(f'<path d="M{x} {y}C{a} {b} {c} {d} {e} {f}" fill="none" stroke="{primary if i < 2 else secondary}" stroke-width="{6 if i < 2 else 4}" stroke-linecap="round"/>')
    return "\n".join(paths)


def svg(name, w, h, body):
    (OUT / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="KrishiNect"><title>KrishiNect</title>\n{body}\n</svg>\n', encoding="utf-8")


def raster_mark(size, variant="light"):
    # Draw the exact SVG geometry at 4x with round endpoints, then downsample.
    scale = size * 4 / 64
    image = Image.new("RGBA", (size * 4, size * 4))
    draw = ImageDraw.Draw(image)
    tile, primary, secondary, _ = PALETTES[variant]
    draw.rounded_rectangle((0, 0, size*4-1, size*4-1), radius=12*scale, fill=tile)

    def stroke(points, width, color):
        xy = [(x * scale, y * scale) for x, y in points]
        draw.line(xy, fill=color, width=max(1, round(width*scale)), joint="curve")
        r = width*scale/2
        # Fill every sampled joint as well as both caps. At large export sizes
        # this prevents subpixel cracks between adjacent cubic curve segments.
        for x, y in xy:
            draw.ellipse((x-r, y-r, x+r, y+r), fill=color)

    stroke([(18, 15), (18, 49)], 6, primary)
    for i, curve in enumerate(CURVES):
        x,y,a,b,c,d,e,f = curve
        points = []
        for step in range(65):
            t, u = step/64, 1-step/64
            points.append((u**3*x+3*u*u*t*a+3*u*t*t*c+t**3*e, u**3*y+3*u*u*t*b+3*u*t*t*d+t**3*f))
        stroke(points, 6 if i < 2 else 4, primary if i < 2 else secondary)
    return image.resize((size, size), Image.Resampling.LANCZOS)


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    EMAIL.parent.mkdir(parents=True, exist_ok=True)
    for variant, palette in PALETTES.items():
        suffix = "" if variant == "light" else f"-{variant}"
        svg(f"symbol{suffix}.svg", 64, 64, mark(variant))
        svg(f"logo-{variant}.svg", 320, 80, f'<g transform="translate(8 8)">{mark(variant)}</g>\n<text x="87" y="54" fill="{palette[3]}" font-family="Georgia, Times New Roman, serif" font-size="40" font-weight="700">KrishiNect</text>')
    svg("favicon.svg", 64, 64, mark("light"))
    for name,size in (("favicon-16.png",16),("favicon-32.png",32),("apple-touch-icon.png",180),("icon-192.png",192),("icon-512.png",512)):
        raster_mark(size).save(OUT/name)
    raster_mark(64,"dark").save(EMAIL)
    social = f'<rect width="1200" height="630" fill="{FOREST}"/><g transform="translate(96 162) scale(2.4)">{mark("dark")}</g><text x="282" y="267" fill="{IVORY}" font-family="Georgia, Times New Roman, serif" font-size="86" font-weight="700">KrishiNect</text><text x="98" y="400" font-family="system-ui, sans-serif" font-size="34" fill="{SPROUT}">Agricultural intelligence &amp; decision support</text>'
    svg("social.svg", 1200, 630, social)
    # Social PNG for clients that do not support SVG previews. Local installed
    # typefaces are rendered to pixels, not bundled or remotely requested.
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    word = ImageFont.truetype(str(fonts / "georgiab.ttf"), 86)
    subtitle = ImageFont.truetype(str(fonts / "segoeui.ttf"), 34)
    image = Image.new("RGB", (1200,630), FOREST)
    icon = raster_mark(154,"dark")
    image.paste(icon,(96,162),icon)
    painter = ImageDraw.Draw(image)
    painter.text((282,267),"KrishiNect",font=word,fill=IVORY,anchor="ls")
    painter.text((98,400),"Agricultural intelligence & decision support",font=subtitle,fill=SPROUT,anchor="ls")
    image.save(OUT/"social.png")


if __name__ == "__main__":
    generate()
