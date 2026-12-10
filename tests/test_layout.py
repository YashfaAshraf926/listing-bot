"""Every product follows the owner's folder standard (CLAUDE.md, bot/layout.py)."""
import pytest

from bot.generators.products import ARCHETYPES
from bot.layout import LayoutError, ProductFolder, folder_name, product_folder


def test_folder_name_is_the_product_name():
    assert folder_name("Resume & Cover Letter Template") == "Resume & Cover Letter Template"
    assert folder_name("  Printable   Calendar 2027 ") == "Printable Calendar 2027"


@pytest.mark.parametrize("bad", ["", "A/B", "A\\B", "What?", "Name.", "a:b", "x" * 121])
def test_unsafe_folder_names_are_refused(bad):
    with pytest.raises(LayoutError):
        folder_name(bad)


def test_create_makes_the_standard_tree(tmp_path):
    layout = product_folder("Gantt Chart Template", tmp_path).create()
    expected = {"01 Source Files", "02 Listing Images", "03 Video", "04 Hero Images", "05 Buyer Download",
                "06 Notes", "_work"}
    assert {p.name for p in layout.root.iterdir()} == expected
    assert {p.name for p in (layout.root / "01 Source Files").iterdir()} == {"Blank", "Sample"}
    assert layout.video.name == "Listing_Video.mp4"


@pytest.mark.parametrize("archetype", ARCHETYPES, ids=lambda a: a.key)
def test_every_product_puts_files_in_the_right_folders(archetype, tmp_path):
    builder = archetype.create(archetype.key)
    layout = product_folder(builder.name, tmp_path)
    files = builder.expected(layout.root)
    assert files.folder == layout.root
    blanks = [files.blank, *(p for p in files.extras if "Sample" not in p.name)]
    assert all(p.parent == layout.blank_dir for p in blanks)
    assert files.sample.parent == layout.sample_dir
    assert (files.hero, files.hero_full) == (layout.hero, layout.hero_full)
    for preview in files.previews.values():                 # render-only files are not deliverables
        assert preview.is_relative_to(layout.work)


def test_listing_images_lists_only_the_final_images(tmp_path):
    layout = ProductFolder(tmp_path / "P").create()
    for name in ("01_Main_Thumbnail.png", "10_Editable.png", "draft.png", "Etsy_Listing_Image_01_Old.png"):
        (layout.images_dir / name).write_bytes(b"x")
    assert [p.name for p in layout.listing_images()] == ["01_Main_Thumbnail.png", "10_Editable.png"]
