"""Listing images and video: planning rules, claims and motion maths (fast)."""
import re
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from bot import video
from bot.config import VideoConfig
from bot.generators.products import find_entry
from bot.generators.products import monthly_budget as mb
from bot.generators.products.monthly_budget_listing import DASHBOARD_CHARTS, sheet_names
from bot.generators.sheets import bill_tracker, savings_goals
from bot.images.content import MAX_HEADLINE_WORDS
from bot.images.plan import SLOTS, ListingImageError, plan_images
from bot.images.render import Headline, check_headline
from bot.images.renders import Render
from bot.images.similarity import distance, dhash

CONTENT = find_entry("monthly budget spreadsheet").listing_content(2026)


DETAIL_RENDERS = {shot.render for shot in CONTENT.details}


def _fake_renders(aspect=1.6, detail_aspect=3.5):
    """Renders shaped like the real ones: screens ~16:10, detail crops wide strips."""
    renders = {}
    for target in CONTENT.renders:
        ratio = detail_aspect if target.name in DETAIL_RENDERS else aspect
        anchors = {a: (0.1, 0.1, 0.2, 0.15) for a in target.anchors}
        renders[target.name] = Render(target.name, Path(f"{target.name}.png"), round(1000 * ratio), 1000, anchors)
    return renders


# --- claims are true to the file ---------------------------------------------------

def test_listing_tab_list_matches_the_workbook(sample_wb):
    assert list(sheet_names()) == sample_wb.sheetnames
    assert CONTENT.included_note.startswith(f"{len(sample_wb.sheetnames)} tabs")


def test_listing_numbers_match_the_workbook(sample_wb):
    assert len(sample_wb[mb.DASHBOARD]._charts) == DASHBOARD_CHARTS
    text = " ".join([*CONTENT.highlights, *(s.title + " " + s.caption for s in CONTENT.included),
                     *(f.title for f in CONTENT.features), *CONTENT.editable, *(c.text for c in CONTENT.callouts)])
    assert f"{len(mb.MONTHS)} monthly" in text.lower() or f"{len(mb.MONTHS)} Monthly" in text
    assert f"Up to {savings_goals.GOAL_ROWS} goals" in text
    assert f"Up to {bill_tracker.BILL_ROWS} bills" in text
    assert f"{mb.N_EXPENSE} spending categories" in text
    # every number shown anywhere must be one of the verified counts
    allowed = {str(n) for n in (len(mb.MONTHS), mb.N_EXPENSE, savings_goals.GOAL_ROWS, bill_tracker.BILL_ROWS,
                                DASHBOARD_CHARTS, len(sample_wb.sheetnames))}
    assert set(re.findall(r"\d+", text + CONTENT.included_note)) <= allowed


def test_every_referenced_render_is_defined():
    names = CONTENT.render_names()
    used = {CONTENT.hero_render, CONTENT.zoom_render, CONTENT.sample_render, CONTENT.blank_render,
            CONTENT.features_render, CONTENT.scene_laptop_render,
            CONTENT.edit_render, CONTENT.scene_phone_render, CONTENT.steps_preview_render,
            *CONTENT.device_renders, *(s.render for s in CONTENT.included), *(s.render for s in CONTENT.details)}
    assert used <= names
    for callout in CONTENT.callouts:
        assert callout.anchor in next(t for t in CONTENT.renders if t.name == CONTENT.zoom_render).anchors


# --- plan rules ---------------------------------------------------------------------

def test_plan_follows_prd_order_with_unique_layouts():
    specs = plan_images(CONTENT, _fake_renders(), 10)
    assert [s.file_name for s in specs][0] == "01_Main_Thumbnail.png"
    assert [s.file_name for s in specs][-1] == "10_Editable.png"
    assert len({s.slot.template for s in specs}) == 10
    assert [s.slot.number for s in plan_images(CONTENT, _fake_renders(), 5)] == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("count", [0, 7, 11])
def test_plan_rejects_unsupported_counts(count):
    with pytest.raises(ListingImageError):
        plan_images(CONTENT, _fake_renders(), count)


def test_plan_rejects_long_headline_and_missing_render():
    too_long = replace(CONTENT, zoom_headline="one two three four five six seven eight nine")
    with pytest.raises(ListingImageError, match="words"):
        plan_images(too_long, _fake_renders(), 10)
    renders = _fake_renders()
    del renders["dashboard"]
    with pytest.raises(ListingImageError, match="missing"):
        plan_images(CONTENT, renders, 10)


def test_plan_rejects_detail_crops_that_cannot_fit():
    with pytest.raises(ListingImageError, match="too tall"):
        plan_images(CONTENT, _fake_renders(detail_aspect=0.9), 10)


def test_callouts_stay_inside_the_zoom_image():
    specs = {s.slot.number: s for s in plan_images(CONTENT, _fake_renders(), 10)}
    for point in specs[6].context["callouts"]:
        assert 0 < point["x"] < 100 and 0 < point["y"] < 100


@pytest.mark.parametrize("headline, problem", [
    (Headline("A B C D E F G H I", 200, (31, 61, 43), (248, 244, 236), (0, 0, 1, 1)), "words"),
    (Headline("Small", 120, (31, 61, 43), (248, 244, 236), (0, 0, 1, 1)), "px"),
    (Headline("Faint", 200, (220, 220, 220), (248, 244, 236), (0, 0, 1, 1)), "contrast"),
])
def test_headline_rules(headline, problem):
    with pytest.raises(ListingImageError, match=problem):
        check_headline(headline, "x.png")
    assert MAX_HEADLINE_WORDS == 8


# --- video: pacing, transitions, framing ------------------------------------------------------

from bot.config import load_config as _load_config

VIDEO = _load_config().video
SOURCES = [video.ShotSource(Path(f"{i}.png"), m, (0.42, 0.62))
           for i, m in enumerate(["card", "pan", "card", "card", "zoom", "card", "card"])]
SIZES = [(1440, 1440), (5000, 2924), (1440, 1440), (1440, 1440), (5000, 2307), (1440, 1440), (1440, 1440)]


def _frames(shots):
    n = round(shots[-1].end * VIDEO.fps)
    return [k / VIDEO.fps for k in range(n)]


def test_configured_video_is_5_images_plus_2_detail_shots_in_8_to_10s():
    images = [s.image for s in VIDEO.shots if s.image]
    details = [s.detail for s in VIDEO.shots if s.detail]
    assert images[0] == 1 and len(images) == 5 and set(images) == {1, 4, 6, 7, 8}
    assert VIDEO.shots[-1].image == 4                        # strongest image closes the video
    assert details == [1, 2]                                 # the product's two close-ups
    assert {d.motion for d in CONTENT.video_details} == {"pan", "zoom"}
    assert 8 <= VIDEO.duration_s <= 10
    assert 1.2 <= VIDEO.duration_s / len(VIDEO.shots) <= 1.45     # about 1.2-1.4 s per shot
    assert (VIDEO.width, VIDEO.height) == (1920, 1440)


def test_no_frame_is_a_double_exposure():
    """Item 6: at most one shot is visibly on screen in every single frame."""
    shots = video.plan_shots(SOURCES, VIDEO)
    for t in _frames(shots):
        visible = [a for _, a in video.visible_layers(shots, t, VIDEO) if a > video.VISIBLE_ALPHA]
        assert len(visible) <= 1, f"two shots overlap at {t:.2f}s"


def test_transitions_are_short():
    shots = video.plan_shots(SOURCES, VIDEO)
    assert 0.25 <= VIDEO.transition_s <= 0.35
    for boundary in (s.end for s in shots[:-1]):
        fading = [t for t in _frames(shots) if abs(t - boundary) <= 0.5
                  and max((a for _, a in video.visible_layers(shots, t, VIDEO)), default=0) < 1]
        assert len(fading) / VIDEO.fps <= VIDEO.transition_s + 1 / VIDEO.fps


def test_opens_on_thumbnail_and_holds_the_last_shot():
    shots = video.plan_shots(SOURCES, VIDEO)
    first = video.visible_layers(shots, 0, VIDEO)
    assert [(s.index, a) for s, a in first] == [(0, 1.0)]
    last = shots[-1]
    hold = [t for t in _frames(shots) if t >= last.end - 1.5]
    placements = {video.place(last, SIZES[-1], (0.5, 0.5), t, VIDEO) for t in hold}
    assert len(placements) == 1                                   # motionless
    assert all(a == 1.0 for t in hold for _, a in video.visible_layers(shots, t, VIDEO))


def test_listing_images_always_fully_in_frame():
    shots = video.plan_shots(SOURCES, VIDEO)
    for shot in (s for s in shots if s.motion == "card"):
        for k in range(21):
            t = shot.start + (shot.end - shot.start) * k / 20
            assert video.place(shot, SIZES[shot.index], (0.5, 0.5), t, VIDEO).inside(VIDEO.width, VIDEO.height)


def test_a_4x3_listing_image_keeps_its_shape_and_fits():
    shots = video.plan_shots(SOURCES, VIDEO)
    card = next(s for s in shots if s.motion == "card")
    for t in (card.start, (card.start + card.end) / 2, card.end):
        placement = video.place(card, (3000, 2250), (0.5, 0.5), t, VIDEO)
        assert placement.width / placement.height == pytest.approx(4 / 3)
        assert placement.inside(VIDEO.width, VIDEO.height)


def test_detail_shots_are_never_upscaled():
    """Renders are only scaled down, so their text stays sharp."""
    shots = video.plan_shots(SOURCES, VIDEO)
    for shot in (s for s in shots if s.motion != "card"):
        for k in range(21):
            t = shot.start + (shot.end - shot.start) * k / 20
            placement = video.place(shot, SIZES[shot.index], (0.42, 0.62), t, VIDEO)
            assert placement.width / SIZES[shot.index][0] <= 1.0


def test_pan_moves_from_left_edge_to_right_edge():
    shots = video.plan_shots(SOURCES, VIDEO)
    pan = shots[1]
    start = video.place(pan, SIZES[1], (0.5, 0.5), pan.start, VIDEO)
    end = video.place(pan, SIZES[1], (0.5, 0.5), pan.end, VIDEO)
    assert start.x > 0 and end.x + end.width < VIDEO.width
    assert end.x < start.x


@pytest.mark.parametrize("change, problem", [
    ({"transition_s": 0.6}, "transition_s"),
    ({"shot_s": 2.5}, "must be 8-10s"),
    ({"shots": [{"image": 2}, {"image": 1}]}, "open on image 1"),
    ({"shots": [{"image": 1}, {"image": 1}]}, "only once"),
    ({"shots": [{"image": 1}, {"image": 3, "detail": 1}]}, "exactly one"),
    ({"shots": [{"image": 1}, {"detail": 1}, {"detail": 1}]}, "only once"),
])
def test_video_config_is_validated(change, problem):
    data = VIDEO.model_dump() | change
    with pytest.raises(ValueError, match=problem):
        VideoConfig(**data)


def test_video_must_open_on_a_listing_image():
    with pytest.raises(video.VideoError, match="thumbnail"):
        video.plan_shots([video.ShotSource(Path("a.png"), "pan"), video.ShotSource(Path("b.png"))], VIDEO)


def test_missing_ffmpeg_is_reported(monkeypatch):
    monkeypatch.setenv("FFMPEG_PATH", "")
    monkeypatch.setattr(video.shutil, "which", lambda name: None)
    with pytest.raises(video.VideoError, match="FFMPEG_PATH"):
        video.find_ffmpeg()


def test_dhash_separates_different_layouts():
    a = Image.new("RGB", (300, 300), "white")
    a.paste(Image.new("RGB", (150, 300), "black"), (0, 0))
    b = Image.new("RGB", (300, 300), "white")
    b.paste(Image.new("RGB", (300, 150), "black"), (0, 0))
    assert distance(dhash(a), dhash(a.resize((200, 200)))) <= 8
    assert distance(dhash(a), dhash(b)) > 8


def test_media_stage_needs_existing_source_files(config, tmp_path):
    from bot.generators.xlsx_gen import GeneratorError
    from bot.listing_media import existing_source_files
    with pytest.raises(GeneratorError, match="Run without --stage media"):
        existing_source_files("monthly budget spreadsheet", config, output_root=tmp_path)


# --- crisp tilted devices -----------------------------------------------------------------

def test_tilt_projection_matches_css_perspective():
    from bot.images.mockup import project_corners
    (tl, tr, br, bl) = project_corners(600, 450, "tilt-left")       # rotateY(14deg): right side recedes
    assert (br[1] - tr[1]) < (bl[1] - tl[1])                         # far (right) edge is shorter
    (tl, tr, br, bl) = project_corners(600, 450, "tilt-right")
    assert (br[1] - tr[1]) > (bl[1] - tl[1])
    with pytest.raises(ValueError):
        project_corners(600, 450, "spin")


def test_perspective_coefficients_map_corners_exactly():
    from bot.images.mockup import perspective_coefficients
    dest = [(10, 5), (210, 25), (200, 160), (5, 150)]
    src = [(0, 0), (400, 0), (400, 300), (0, 300)]
    a, b, c, d, e, f, g, h = perspective_coefficients(dest, src)
    for (x, y), (u, v) in zip(dest, src):
        w = g * x + h * y + 1
        assert (a * x + b * y + c) / w == pytest.approx(u, abs=1e-6)
        assert (d * x + e * y + f) / w == pytest.approx(v, abs=1e-6)


def test_warp_returns_final_density_sprite():
    from bot.images.mockup import FINAL_DPR, warp
    flat = Image.new("RGBA", (2400, 1800), (30, 30, 30, 255))      # 600x450 CSS at 4x
    sprite, left, top = warp(flat, 600, 450, "tilt-left")
    assert sprite.mode == "RGBA"
    assert 500 * FINAL_DPR < sprite.width < 700 * FINAL_DPR
    assert sprite.getpixel((0, 0))[3] == 0                          # transparent outside the device


def test_dashboard_only_on_thumbnail_zoom_and_its_card():
    screens = {"03": CONTENT.features_render, "04": CONTENT.scene_laptop_render, "04p": CONTENT.scene_phone_render,
               "05": CONTENT.steps_preview_render, **{f"09-{i}": r for i, r in enumerate(CONTENT.device_renders)}}
    assert not [k for k, r in screens.items() if r.startswith("dashboard")]
    assert CONTENT.hero_render == "dashboard" and CONTENT.zoom_render.startswith("dashboard")
    assert len(set(CONTENT.device_renders)) == 3


def test_phone_screens_leave_room_for_the_notch():
    css = (Path(__file__).parents[1] / "bot/images/templates/mockups/devices.css").read_text(encoding="utf-8")
    assert re.search(r"\.phone \.screen \{[^}]*padding-top", css)


def test_video_background_follows_the_product_identity():
    from types import SimpleNamespace

    from bot.listing_media import video_background
    config = SimpleNamespace(brand=SimpleNamespace(primary="1F3A2E"))
    own = SimpleNamespace(identity=SimpleNamespace(video_background="F6DFE2"))
    unset = SimpleNamespace(identity=SimpleNamespace(video_background=None))
    assert video_background(own, config) == "F6DFE2"
    assert video_background(unset, config) == "1F3A2E"
    assert video_background(SimpleNamespace(), config) == "1F3A2E"          # classic products: brand color
