"""Quality Gate (owner, PERMANENT): product >= 75% of the frame, no empty area > 15%, key text readable at 300 px."""
import numpy as np
from PIL import Image

from bot.images import render as rd


def _png(tmp_path, draw):
    img = np.full((3000, 3000, 3), 246, np.uint8)
    draw(img)
    path = tmp_path / "01_test.png"
    Image.fromarray(img).save(path)
    return path


def _noise(img, x0, y0, x1, y1):
    rng = np.random.default_rng(0)
    img[y0:y1, x0:x1] = rng.integers(60, 200, (y1 - y0, x1 - x0, 3))


def test_a_full_frame_passes(tmp_path):
    png = _png(tmp_path, lambda im: _noise(im, 150, 640, 2850, 2850))
    layout = {"top": 300, "bottom": 1430, "product": [[75, 320, 1425, 1425]],
              "keys": [{"text": "Cute Desk Calendar 2027", "px": 128}, {"text": "BADGE", "px": 30}]}
    assert rd.quality_gate(png, layout) == []


def test_a_small_product_and_a_big_empty_area_fail(tmp_path):
    png = _png(tmp_path, lambda im: _noise(im, 1000, 1000, 2000, 2000))
    layout = {"top": 300, "bottom": 1430, "product": [[500, 500, 1000, 1000]],
              "keys": [{"text": "tiny", "px": 21}]}
    problems = " ".join(rd.quality_gate(png, layout))
    assert "covers" in problems and "empty area" in problems and "'tiny' is 21 px" in problems


def test_the_gate_runs_on_all_10_images_by_default():
    from bot.images.content import DesignedListing
    assert rd.GATE_IMAGES == 10 and DesignedListing.__dataclass_fields__["gate_images"].default == 10
    assert (rd.MIN_PRODUCT_SHARE, rd.MAX_EMPTY_SHARE, rd.MIN_KEY_TEXT_CSS) == (0.75, 0.15, 28)


def test_richness_fails_a_pale_cream_image_and_passes_a_rich_collage(tmp_path):
    import numpy as np
    from PIL import Image
    from bot.images.render import richness_gate
    pale = tmp_path / "pale.png"
    img = np.full((1500, 1500, 3), (246, 240, 230), np.uint8)              # the cream base, mostly empty
    img[600:1300, 500:1000] = 255
    Image.fromarray(img).save(pale)
    problems = richness_gate(pale, pages=1, bundle=True)
    assert len(problems) == 3 and "plain" in problems[0] and "pale" in problems[1] and "pages" in problems[2]
    rich = tmp_path / "rich.png"
    rng = np.random.default_rng(3)
    img = rng.integers(150, 235, (1500, 1500, 3)).astype(np.uint8)           # busy pages everywhere
    for i in range(0, 1500, 100):                                          # deep blue + gold bands
        img[i:i + 12, :] = (40, 70, 140)
        img[:, i + 50:i + 62] = (200, 160, 40)
    Image.fromarray(img).save(rich)
    assert richness_gate(rich, pages=12, bundle=True) == []
