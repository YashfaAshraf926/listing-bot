"""A deck over Google's 10 MB export limit is checked through its text export (owner art on every slide)."""
import pytest
from pptx import Presentation
from pptx.util import Inches

from bot.drive import DriveError
from bot.publish import check_google_slides


def _deck(path, texts):
    deck = Presentation()
    for t in texts:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(Inches(1), Inches(1), Inches(4), Inches(1)).text_frame.text = t
    deck.save(path)
    return path


class TooLarge:
    def __init__(self, text):
        self.text = text

    def export_pdf(self, file_id, name):
        raise DriveError(f"Google Drive could not export '{name}' as PDF (HTTP 403): This file is too large to be exported.")

    def export_text(self, file_id, name):
        return self.text


META = {"id": "x", "name": "Deck"}


def test_too_large_deck_passes_when_every_text_box_survived(tmp_path):
    src = _deck(tmp_path / "Deck.pptx", ["Who Knows Mommy Best?", "Her favorite  food"])
    out = check_google_slides(TooLarge("Who Knows Mommy Best?\n\nHer favorite food\n"), META, 2, tmp_path / "g",
                              source=src)
    assert out.suffix == ".txt" and out.is_file()


def test_too_large_deck_fails_when_a_text_box_is_lost(tmp_path):
    src = _deck(tmp_path / "Deck.pptx", ["Who Knows Mommy Best?", "Pass the Bottle"])
    with pytest.raises(DriveError, match="lost 1 of 2 text boxes"):
        check_google_slides(TooLarge("Who Knows Mommy Best?"), META, 2, tmp_path / "g", source=src)


def test_other_export_errors_still_stop(tmp_path):
    class Broken(TooLarge):
        def export_pdf(self, file_id, name):
            raise DriveError("Google Drive could not export 'Deck' as PDF (HTTP 500): backend error")

    with pytest.raises(DriveError, match="HTTP 500"):
        check_google_slides(Broken(""), META, 2, tmp_path / "g", source=tmp_path / "Deck.pptx")
