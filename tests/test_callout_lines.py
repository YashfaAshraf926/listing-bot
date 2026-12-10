"""Permanent layout check: callout lines on signature images never cross (cards follow their targets)."""
import pytest

from bot.images.plan import ListingImageError, check_lines_do_not_cross


def test_notes_in_target_order_pass_and_out_of_order_fail():
    anchors = {"Oct 12": (0.3, 0.2), "Tulip and Peony": (0.7, 0.05), "Tea at four,": (0.3, 0.6)}
    ordered = (("a", "", "Tulip and Peony"), ("b", "", "Oct 12"), ("c", "", "Tea at four,"))
    check_lines_do_not_cross(ordered, anchors)
    with pytest.raises(ListingImageError, match="would cross"):
        check_lines_do_not_cross((ordered[1], ordered[0], ordered[2]), anchors)
