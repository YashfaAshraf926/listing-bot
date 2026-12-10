"""Photo mockups: finding a blank card in a photo and printing a design onto it."""
import cv2
import numpy as np
import pytest

from bot.images.photo_mockup import PhotoMockupError, detect, paper_white, place


def _scene(angle: float = 0.0) -> np.ndarray:
    """Beige linen with a tilted cream card (300 x 420 px) and a dark thumb over its lower right corner."""
    rng = np.random.default_rng(1)
    img = np.full((1000, 1000, 3), (205, 192, 172), np.uint8) + rng.integers(0, 6, (1000, 1000, 3), dtype=np.uint8)
    box = cv2.boxPoints(((500, 500), (300, 420), angle)).astype(np.int32)
    cv2.fillPoly(img, [box], (243, 238, 228))
    cv2.circle(img, (610, 690), 45, (190, 140, 120), -1)
    return img


def test_detect_finds_the_card_corners_and_leaves_the_thumb_out():
    img = _scene(8)
    found = detect(img, (500, 480))
    expected = cv2.boxPoints(((500, 500), (300, 420), 8))
    for corner in found.quad:
        assert np.min(np.linalg.norm(expected - corner, axis=1)) < 12
    assert found.mask[690, 610] == 0 and found.mask[480, 500] == 255


def test_detect_refuses_a_point_that_is_not_on_a_card():
    with pytest.raises(PhotoMockupError):
        detect(_scene(), (60, 60))


def test_print_keeps_the_paper_and_only_adds_ink():
    img = _scene()
    found = detect(img, (500, 480))
    design = np.full((700, 500, 3), 255, np.uint8)
    cv2.rectangle(design, (150, 300), (350, 400), (20, 20, 20), -1)
    out = place(img, found, design, "print", 0.04)
    assert out[500, 500].mean() < 80                                  # ink printed in the middle
    assert abs(int(out[320, 380].mean()) - int(img[320, 380].mean())) <= 2   # blank paper unchanged
    assert (out[690, 610] == img[690, 610]).all()                     # the thumb stays on top
    assert (out[50, 50] == img[50, 50]).all()                         # the table is untouched


def test_paper_white_turns_the_card_color_white():
    design = np.full((10, 10, 3), (251, 248, 241), np.uint8)
    assert (paper_white(design, "FBF8F1") == 255).all()


def test_stretch_maps_the_design_corners_onto_the_card():
    from bot.images.photo_mockup import Found
    photo = np.full((200, 200, 3), 255, np.uint8)
    quad = np.float32([[40, 60], [160, 60], [160, 140], [40, 140]])      # a card seen at a steep angle
    mask = np.zeros((200, 200), np.uint8)
    cv2.fillConvexPoly(mask, quad.astype(np.int32), 255)
    design = np.zeros((300, 200, 3), np.uint8)                             # portrait, all ink
    out = place(photo, Found(quad, mask), design, "print", 0.0, stretch=True)
    assert out[65, 45].max() < 40 and out[135, 155].max() < 40             # ink reaches every corner
    kept = place(photo, Found(quad, mask), design, "print", 0.0)
    assert kept[100, 45].min() > 200                                       # without stretch: the sides stay paper


def test_clear_paper_keeps_the_hand_prints_on_its_shadow_and_erases_marker_strokes():
    from bot.images.photo_mockup import clear_paper
    img = np.full((800, 800, 3), 248, np.uint8)                            # RGB: white paper
    quad = np.zeros((800, 800), np.uint8)
    cv2.rectangle(quad, (100, 100), (700, 700), 255, -1)
    cv2.circle(img, (250, 250), 70, (225, 170, 140), -1)                  # the hand (skin: warm, bright)
    cv2.rectangle(img, (230, 330), (290, 380), (140, 115, 100), -1)        # its shadow (warm, darker)
    cv2.line(img, (450, 500), (620, 520), (170, 200, 235), 4)              # a light blue marker stroke
    keep = np.zeros_like(quad)
    cv2.rectangle(keep, (600, 150), (620, 260), 255, -1)                   # the pen, measured
    out, mask = clear_paper(img, quad, keep)
    assert mask[250, 250] == 0 and mask[200, 610] == 0                     # hand and pen stay on top
    assert mask[355, 260] == 255 and (out[355, 260] == img[355, 260]).all()   # the shadow is printed on as is
    assert out[510, 535].min() > 235                                       # the stroke is painted out
    assert mask[600, 600] == 255 and mask[50, 50] == 0                     # paper printed, table not


def test_keep_top_leaves_a_clip_over_the_measured_page(tmp_path):
    from bot.images.photo_mockup import Placement, PhotoScene, compose
    img = np.full((1000, 1000, 3), (205, 192, 172), np.uint8)
    cv2.rectangle(img, (350, 290), (650, 710), (243, 238, 228), -1)
    cv2.rectangle(img, (440, 280), (560, 320), (60, 60, 60), -1)          # the clip over the top of the page
    photo = tmp_path / "photo.png"
    cv2.imwrite(str(photo), img)
    corners = ((0.35, 0.29), (0.65, 0.29), (0.65, 0.71), (0.35, 0.71))
    design = {"page": np.full((420, 300, 3), (40, 160, 60), np.uint8)}
    out = {}
    for keep_top in (0.0, 0.15):
        p = Placement((0.5, 0.5), "page", margin=0.0, stretch=True, corners=corners, occluded=True, keep_top=keep_top)
        path = compose(PhotoScene("t", str(photo), (p,), size=1000), photo, design, tmp_path / f"o{keep_top}.png")
        out[keep_top] = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
    clip = img[300, 500]
    assert np.abs(out[0.15][300, 500].astype(int) - clip).max() <= 4        # kept: the clip stays on top
    assert np.abs(out[0.0][300, 500].astype(int) - clip).max() > 20         # without: the page prints over it
    assert out[0.15][500, 360][1] > out[0.15][500, 360][0] + 40              # the page is printed to its edge
