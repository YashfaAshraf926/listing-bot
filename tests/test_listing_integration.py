"""Listing images and video, rendered for real (LibreOffice + Chromium + ffmpeg)."""
import itertools
import json
import subprocess

import pytest
from PIL import Image

from bot.colours import contrast_ratio
from bot.images.plan import SLOTS
from bot.images.similarity import distance, dhash
from bot.listing_media import image_number
from bot.video import find_ffmpeg, find_ffprobe

pytestmark = pytest.mark.integration

SMALL = 300                      # Etsy search-grid size the headline must survive
MIN_SMALL_TEXT_PX = 14
MIN_SMALL_CONTRAST = 4.5
MIN_LAYOUT_DISTANCE = 40         # of 256 dHash bits: clearly different compositions


def _probe(path):
    ffprobe = find_ffprobe(find_ffmpeg())
    out = subprocess.run([str(ffprobe), "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height:format=duration", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _frame(path, seconds, tmp_path):
    out = tmp_path / f"frame_{seconds}.png"
    subprocess.run([str(find_ffmpeg()), "-v", "error", "-y", "-ss", str(seconds), "-i", str(path),
                    "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


def test_exactly_ten_standalone_3000px_images(media):
    files = sorted(media.images.folder.iterdir())
    assert [f.name for f in files] == [f"{s.number:02d}_{s.name}.png" for s in SLOTS]
    assert {f.parent.name for f in files} == {"02 Listing Images"}
    for path in files:
        with Image.open(path) as image:
            assert image.format == "PNG" and image.mode == "RGB"
            assert image.size == (3000, 3000)


def test_every_image_has_a_different_layout(media):
    templates = [image.template for image in media.images.images]
    assert len(set(templates)) == len(templates)
    hashes = {p.name: dhash(Image.open(p)) for p in media.images.paths}
    for (a, ha), (b, hb) in itertools.combinations(hashes.items(), 2):
        assert distance(ha, hb) >= MIN_LAYOUT_DISTANCE, f"{a} and {b} look alike"


def test_headlines_readable_when_downscaled_to_300px(media):
    for image in media.images.images:
        (headline,) = image.headlines
        assert headline.words <= 8
        scale = SMALL / 3000
        assert headline.font_px * scale >= MIN_SMALL_TEXT_PX, image.path.name
        small = Image.open(image.path).convert("L").resize((SMALL, SMALL), Image.LANCZOS)
        x, y, w, h = (v * scale for v in headline.box)
        values = sorted(small.crop((int(x), int(y), int(x + w) + 1, int(y + h) + 1)).get_flattened_data())
        dark, light = values[len(values) // 20], values[-len(values) // 20 - 1]
        assert contrast_ratio((dark,) * 3, (light,) * 3) >= MIN_SMALL_CONTRAST, image.path.name


def test_manifest_and_renders_saved_for_qa(media):
    manifest = json.loads(media.images.manifest.read_text(encoding="utf-8"))
    assert [m["file"] for m in manifest] == [p.name for p in media.images.paths]
    assert all(m["headlines"][0]["contrast"] >= 4.5 for m in manifest)
    assert (media.images.manifest.parent / "renders" / "renders.json").is_file()


def test_video_format(media, config):
    info = _probe(media.video)
    streams = info["streams"]
    assert [s["codec_type"] for s in streams] == ["video"]          # no audio track
    assert streams[0]["codec_name"] == "h264"
    assert (streams[0]["width"], streams[0]["height"]) == (1920, 1440)
    assert 8 <= float(info["format"]["duration"]) <= 10
    assert media.video.name == "Listing_Video.mp4" and media.video.parent.name == "03 Video"


def _card_distance(frame, image_path, config):
    """dHash distance between the centred card in a frame and a listing image."""
    side = round(config.video.height * 0.92)
    best = 64 * 4
    for size in range(side, config.video.height + 1, 16):
        top, left = (frame.height - size) // 2, (frame.width - size) // 2
        card = frame.crop((left, top, left + size, top + size))
        best = min(best, distance(dhash(card), dhash(Image.open(image_path))))
    return best


def test_video_opens_on_thumbnail_and_ends_on_closing_image(media, config, tmp_path):
    by_number = {image_number(p): p for p in media.images.paths}
    first, last = by_number[config.video.shots[0].image], by_number[config.video.shots[-1].image]
    duration = float(_probe(media.video)["format"]["duration"])
    for seconds, expected in ((0.0, first), (duration - 0.05, last)):
        frame = _frame(media.video, seconds, tmp_path)
        best = _card_distance(frame, expected, config)
        others = [distance(dhash(Image.open(p)), dhash(Image.open(expected))) for p in media.images.paths
                  if p != expected]
        assert best < min(others) / 2, f"frame at {seconds}s does not show {expected.name}"


def test_video_transitions_dip_through_brand_color(media, config, tmp_path):
    """At each shot boundary the frame is the plain brand color, not two images blended."""
    primary = tuple(int(config.brand.primary[i:i + 2], 16) for i in (0, 2, 4))
    for k in range(1, len(config.video.shots)):
        frame = _frame(media.video, round(k * config.video.shot_s, 3), tmp_path)
        mean = frame.resize((48, 36)).getpixel((24, 18))
        assert max(abs(a - b) for a, b in zip(mean, primary)) < 40, f"boundary {k} is not a clean dip"


def test_screens_are_rendered_at_least_2x_their_size(media):
    for image in media.images.images:
        assert image.min_screen_ratio >= 2.0, image.path.name


def test_detail_crops_end_cleanly(media):
    renders = json.loads((media.images.manifest.parent / "renders" / "renders.json").read_text(encoding="utf-8"))
    plan = renders["debt_plan"]
    assert plan["width"] / plan["height"] > 4          # header + 3 debts + 2 empty rows, not 10 rows
    bills = renders["bills_table"]
    assert bills["width"] / bills["height"] < 3.2      # the whole table down to "Still to pay"
