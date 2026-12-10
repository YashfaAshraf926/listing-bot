"""The owner's calendar art: white removed without halos, cropped, faded strips, flattened JPEGs."""
import numpy as np
import pytest
from PIL import Image

from bot.generators.products import calendar_owner_art as oa


def _art(path, size=(400, 200), box=(150, 60, 250, 140), colour=(200, 40, 60)):
    """A white 'JPEG' (saved with a .png.jpg name, like the owner's files) with one coloured block."""
    image = Image.new("RGB", size, "white")
    image.paste(colour, box)
    image.save(path, format="JPEG", quality=95)
    return path


@pytest.fixture
def folder(tmp_path):
    art = tmp_path / "art"
    art.mkdir()
    for m in range(1, 13):
        _art(art / f"{m:02d}.png.jpg")
    _art(art / "Cover.jpg", size=(300, 300), box=(0, 0, 300, 60))
    return art


def test_white_becomes_transparent_and_colour_survives():
    image = Image.new("RGB", (4, 1))
    image.putdata([(255, 255, 255), (250, 250, 250), (200, 40, 60), (230, 150, 160)])
    out = np.asarray(oa.white_to_alpha(image))
    assert out[0, 0, 3] == 0 and out[0, 1, 3] == 0                  # paper and JPEG noise: clear
    assert out[0, 2, 3] == 255 - 40                                  # alpha = distance from white
    # Composited back over white, every pixel is what the owner drew (no halo, no fringe)
    for x, expected in ((2, (200, 40, 60)), (3, (230, 150, 160))):
        r, g, b, a = (int(v) for v in out[0, x])
        over_white = [round(c * a / 255 + 255 * (1 - a / 255)) for c in (r, g, b)]
        assert all(abs(o - e) <= 1 for o, e in zip(over_white, expected))


def test_transparent_art_is_cropped_and_cached(folder, tmp_path):
    owner = oa.OwnerArt(folder, tmp_path / "cache")
    art = owner.month(1)
    assert art.path.suffix == ".png" and art.width < 400 and art.height < 200
    with Image.open(art.path) as image:
        assert image.mode == "RGBA" and image.getpixel((0, 0))[3] == 0          # margin is clear
    stamp = art.path.stat().st_mtime_ns
    assert owner.month(1).path.stat().st_mtime_ns == stamp                     # second call: cache


def test_flattened_art_is_a_jpeg_on_the_page_tint(folder, tmp_path):
    flat = oa.OwnerArt(folder, tmp_path / "cache").flattened("02", "F7EEE9", 80)
    with Image.open(flat.path) as image:
        assert image.format == "JPEG" and image.width == 80
        assert all(abs(c - e) <= 2 for c, e in zip(image.getpixel((1, 1)), (0xF7, 0xEE, 0xE9)))


def test_strip_and_corners_fade_instead_of_cutting(folder, tmp_path):
    owner = oa.OwnerArt(folder, tmp_path / "cache")
    with Image.open(owner.strip().path) as strip:
        alpha = np.asarray(strip.getchannel("A"))
        assert alpha[: alpha.shape[0] // 3].max() > 200 and alpha[-1].max() < 40
    for side in ("left", "right"):
        with Image.open(owner.corner(side).path) as corner:
            assert corner.mode == "RGBA"
    with pytest.raises(ValueError):
        owner.corner("middle")


def test_missing_art_is_reported_clearly(tmp_path):
    assert not oa.has_owner_art(tmp_path)
    with pytest.raises(oa.ArtError, match="01"):
        oa.OwnerArt(tmp_path, tmp_path / "cache").month(1)
    with pytest.raises(ValueError):
        oa.OwnerArt(tmp_path, tmp_path / "cache").month(13)


def test_project_has_all_thirteen_pieces():
    if not oa.has_owner_art():
        pytest.skip("needs your own calendar art in assets/calendar_art/")
    assert oa.has_owner_art()


def test_page_tint_matches_the_art_background_exactly(folder, tmp_path):
    """No faint box around the art: the page uses the color the JPEG's flat background decodes to."""
    image = Image.new("RGB", (400, 400), "white")          # art in two corners, a wide empty middle
    image.paste((40, 120, 60), (0, 0, 20, 20))
    image.paste((200, 40, 60), (380, 380, 400, 400))
    image.save(folder / "05.png.jpg", format="JPEG", quality=95)
    for tint in ("FAE4D3", "FCEFC9", "E2ECF6", "F7EEE9"):
        flat = oa.OwnerArt(folder, tmp_path / "cache").flattened("05", tint)
        with Image.open(flat.path) as decoded:
            middle = "".join(f"{c:02X}" for c in decoded.getpixel((decoded.width // 2, decoded.height // 2)))
        assert middle == oa.jpeg_colour(tint), tint


def test_full_page_frame_is_resized_and_cached(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    Image.new("RGB", (400, 300), (120, 180, 220)).save(frames / "f03.png.jpg", format="JPEG")
    owner = oa.OwnerArt(tmp_path / "art", tmp_path / "cache")
    first = owner.frame(3, width_px=200, folder=frames)
    assert (first.width, first.height) == (200, 150)
    assert first.path.suffix == ".jpg"
    assert owner.frame(3, width_px=200, folder=frames).path == first.path       # cached, not rebuilt


def test_missing_or_invalid_frame_is_reported_clearly(tmp_path):
    owner = oa.OwnerArt(tmp_path, tmp_path / "cache")
    with pytest.raises(oa.ArtError, match="f01"):
        owner.frame(1, folder=tmp_path)
    with pytest.raises(ValueError):
        owner.frame(0, folder=tmp_path)


def test_project_has_all_twelve_frames():
    for month in range(1, 13):
        assert oa._source(f"f{month:02d}", oa.FRAME_DIR).is_file()
