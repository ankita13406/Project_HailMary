"""Helpers that create realistic test images (random shapes) and altered copies of them."""
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageEnhance


def make_image(seed: int, size=(320, 240)) -> Image.Image:
    r = random.Random(seed)
    im = Image.new("RGB", size, (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, size[0] - 40), r.randint(0, size[1] - 40)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(8):
        x0, y0 = r.randint(0, size[0] - 80), r.randint(0, size[1] - 80)
        d.ellipse([x0, y0, x0 + r.randint(30, 80), y0 + r.randint(30, 80)], outline=tuple(r.randint(0, 255) for _ in range(3)), width=4)
    return im


def to_bytes(im: Image.Image, fmt="PNG", **kw) -> bytes:
    out = BytesIO()
    im.save(out, fmt, **kw)
    return out.getvalue()


def photo(seed: int) -> bytes:
    return to_bytes(make_image(seed))


def resized(seed: int, factor=0.5) -> bytes:
    im = make_image(seed)
    return to_bytes(im.resize((int(im.width * factor), int(im.height * factor))))


def jpeg(seed: int, quality=60) -> bytes:
    return to_bytes(make_image(seed), "JPEG", quality=quality)


def brighter(seed: int) -> bytes:
    return to_bytes(ImageEnhance.Brightness(make_image(seed)).enhance(1.2))
