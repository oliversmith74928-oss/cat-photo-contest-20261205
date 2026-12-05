"""Cutest Cat Photo Contest — original illustration entry.

Draws one adorable ginger kitten peeking out of a cardboard box, big
eyes and paws draped over the box edge, in warm morning light.
Pure Python standard library + Pillow. Deterministic: no clock,
no randomness, no network. Writes entry.png only to MAKEFUN_OUTPUT_DIR.
"""
import os

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersample factor; final output is 1024x1024
W = 1024 * S
H = 1024 * S


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def main():
    out_dir = os.environ["MAKEFUN_OUTPUT_DIR"]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")

    # --- warm wall, vertical gradient ---
    top = (250, 226, 190)
    bottom = (238, 200, 158)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / H))

    # --- soft sun glow behind the cat (edge kept off-canvas) ---
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-500, 100, W + 500, 1900], fill=(255, 244, 214, 120))
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    cx = W // 2

    # --- cardboard box (front face + open flaps) ---
    box_top = 1420
    box_left, box_right = 300, W - 300
    # box shadow on the floor
    d.ellipse([box_left - 60, 1960, box_right + 60, 2048], fill=(120, 84, 52, 70))
    # front face
    d.rounded_rectangle([box_left, box_top, box_right, H], radius=18, fill=(196, 141, 84))
    # vertical tape strip
    d.rectangle([cx - 26, box_top, cx + 26, H], fill=(178, 124, 70))
    # box top rim (inner darkness where the cat sits)
    d.rectangle([box_left, box_top - 26, box_right, box_top + 10], fill=(150, 102, 58))
    # open flaps folded flat along the rim, just peeking out at the edges
    d.polygon([(box_left, box_top - 26), (box_left + 220, box_top - 26),
               (box_left + 120, box_top - 110), (box_left - 40, box_top - 90)],
              fill=(214, 164, 104))
    d.polygon([(box_right, box_top - 26), (box_right - 220, box_top - 26),
               (box_right - 120, box_top - 110), (box_right + 40, box_top - 90)],
              fill=(214, 164, 104))

    # --- cat ears (behind head) ---
    ear_l = [(cx - 330, 900), (cx - 470, 560), (cx - 120, 720)]
    ear_r = [(cx + 330, 900), (cx + 470, 560), (cx + 120, 720)]
    d.polygon(ear_l, fill=(232, 138, 66))
    d.polygon(ear_r, fill=(232, 138, 66))
    d.polygon([(cx - 320, 840), (cx - 400, 640), (cx - 170, 730)], fill=(244, 170, 165))
    d.polygon([(cx + 320, 840), (cx + 400, 640), (cx + 170, 730)], fill=(244, 170, 165))

    # --- cat head ---
    d.ellipse([cx - 400, 640, cx + 400, 1440], fill=(240, 158, 82))
    # cheek fluff
    d.ellipse([cx - 430, 1080, cx - 240, 1330], fill=(240, 158, 82))
    d.ellipse([cx + 240, 1080, cx + 430, 1330], fill=(240, 158, 82))
    # forehead stripes
    for x0, x1 in [(-150, -70), (-40, 40), (70, 150)]:
        d.polygon([(cx + x0, 700), (cx + x1, 700), (cx + (x0 + x1) // 2 + 10, 830)],
                  fill=(214, 120, 52))
    # ear stripes
    d.line([cx - 380, 700, cx - 300, 800], fill=(214, 120, 52), width=14)
    d.line([cx + 380, 700, cx + 300, 800], fill=(214, 120, 52), width=14)

    # --- eyes: big, round, amber with highlights ---
    eye_y = 1020
    eye_dx = 205
    eye_r = 118
    for sgn in (-1, 1):
        ex = cx + sgn * eye_dx
        d.ellipse([ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r],
                  fill=(255, 250, 240))
        d.ellipse([ex - 88, eye_y - 88, ex + 88, eye_y + 88], fill=(196, 128, 34))
        d.ellipse([ex - 52, eye_y - 52, ex + 52, eye_y + 52], fill=(30, 22, 16))
        d.ellipse([ex - 58, eye_y - 72, ex - 6, eye_y - 20], fill=(255, 255, 255))
        d.ellipse([ex + 28, eye_y + 34, ex + 56, eye_y + 62], fill=(255, 255, 255, 200))

    # --- nose + mouth ---
    d.polygon([(cx - 62, 1230), (cx + 62, 1230), (cx, 1310)], fill=(232, 120, 130))
    d.arc([cx - 90, 1300, cx, 1400], start=0, end=180, fill=(120, 70, 50), width=12)
    d.arc([cx, 1300, cx + 90, 1400], start=0, end=180, fill=(120, 70, 50), width=12)

    # --- whiskers ---
    for sgn in (-1, 1):
        for dy, tilt in [(1180, -40), (1240, 0), (1300, 40)]:
            x0 = cx + sgn * 250
            x1 = cx + sgn * 480
            d.line([x0, dy, x1, dy + tilt], fill=(255, 244, 225, 220), width=8)

    # --- paws draped over the box edge ---
    for sgn in (-1, 1):
        px = cx + sgn * 300
        d.rounded_rectangle([px - 130, box_top - 60, px + 130, box_top + 130],
                            radius=90, fill=(240, 158, 82))
        for i, toe in enumerate((-70, 0, 70)):
            d.line([px + toe, box_top + 60, px + toe, box_top + 105],
                   fill=(214, 120, 52), width=10)

    # --- red yarn ball on the box rim, with a loose strand to the paw ---
    yx, yy, yr = cx + 470, box_top - 95, 85
    d.ellipse([yx - yr, yy - yr, yx + yr, yy + yr], fill=(196, 62, 62))
    d.arc([yx - yr, yy - yr, yx + yr, yy + yr], start=200, end=340,
          fill=(150, 38, 38), width=10)
    d.arc([yx - yr, yy - yr, yx + yr, yy + yr], start=20, end=160,
          fill=(150, 38, 38), width=10)
    d.arc([yx - yr + 18, yy - yr + 18, yx + yr - 18, yy + yr - 18],
          start=110, end=250, fill=(150, 38, 38), width=8)
    d.arc([yx - yr, yy + 10, yx + 260, yy + 190], start=270, end=30,
          fill=(196, 62, 62), width=10)

    # --- floor line at the very bottom ---
    d.rectangle([0, 1980, W, H], fill=(214, 172, 128))

    img = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(out_dir, exist_ok=True)
    img.save(os.path.join(out_dir, "entry.png"), "PNG")


if __name__ == "__main__":
    main()
