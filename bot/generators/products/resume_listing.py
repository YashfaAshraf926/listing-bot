"""Listing-image content for the Resume & Cover Letter Template (facts from the generator)."""
from __future__ import annotations

from bot.generators.products import resume as rs
from bot.generators.products.resume_content import ACTION_VERBS, TIPS
from bot.generators.xlsx_gen import Variant
from bot.images.content import PAPER, Callout, Feature, ListingContent, RenderTarget, Shot, VideoDetail

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK
PX = 5000
PAD_PT = 20                      # white space kept around cropped content
SECTION_ONE = "PROFILE"          # first section heading of the 1-page resume (theme bands end below it)
THEME_CAPTIONS = {"Forest Green": "Classic and calm", "Navy": "Crisp and corporate", "Charcoal": "Modern and neutral"}


def _theme_key(theme) -> Variant | str:
    return SAMPLE if theme == rs.DEFAULT_THEME else f"sample_{rs.theme_slug(theme)}"


def _profile_end(text: str) -> str:
    """Last words of the profile paragraph (the bottom edge of a header crop)."""
    return " ".join(text.split()[-3:])


def listing_content(year: int) -> ListingContent:
    s, b = rs.SAMPLE, rs.BLANK
    resume_page = s.profile[:40]
    verbs = sum(len(group) for _, group in ACTION_VERBS)
    themes = ", ".join(t.name.lower() for t in rs.THEMES[:-1]) + f" and {rs.THEMES[-1].name.lower()}"
    bands = tuple(
        RenderTarget(f"band_{rs.theme_slug(t)}", _theme_key(t), resume_page, PX, crop_from=s.name,
                     crop_until=SECTION_ONE, trim=False, clean_edges=True, pad_pt=PAD_PT, pad_bottom_pt=8)
        for t in rs.THEMES)
    renders = (
        RenderTarget("resume", SAMPLE, resume_page, PX, trim=False),
        RenderTarget("resume_two", SAMPLE, s.profile_long[:40], PX, trim=False),
        RenderTarget("ats", SAMPLE, s.summary_ats[:40], PX, trim=False),
        RenderTarget("cover", SAMPLE, s.greeting, PX, trim=False),
        RenderTarget("references", SAMPLE, s.references_intro[:40], PX, trim=False),
        RenderTarget("guide", SAMPLE, TIPS[0][1][:30], PX, trim=False),
        RenderTarget("resume_blank", BLANK, b.profile[:40], PX, trim=False),
        RenderTarget("resume_zoom", SAMPLE, resume_page, 6400, crop_above=s.jobs[1].title, trim=False,
                     clean_edges=True, pad_pt=PAD_PT, pad_bottom_pt=6, anchors=(s.name, "Present", s.skills[0])),
        RenderTarget("blank_header", BLANK, b.profile[:40], 3200, crop_until=_profile_end(b.profile), trim=False,
                     clean_edges=True, pad_pt=PAD_PT),
        *bands,
    )
    return ListingContent(
        title=rs.PRODUCT_NAME,
        format_kicker="Word & Google Docs Template",
        renders=renders,
        mockup=PAPER,
        hero_render="resume",
        highlights=(f"{rs.PAGES} pages, {len(rs.THEMES)} color themes", "1-page, 2-page & ATS resume",
                    "Edit in Word or Google Docs"),
        included=(
            Shot("resume", "1-Page Resume", "Two columns, full-height sidebar"),
            Shot("resume_two", "2-Page Resume", "Room for a longer career"),
            Shot("ats", "ATS Resume", "Single column for job portals"),
            Shot("cover", "Cover Letter", "Proper business-letter spacing"),
            Shot("references", "References", f"{len(s.references)} reference cards"),
            Shot("guide", "Writing Guide", f"{len(TIPS)} tips + {verbs} action verbs"),
        ),
        included_note=f"{rs.PAGES} pages  ·  {len(rs.THEMES)} color themes  ·  US Letter + A4  ·  .docx",
        features_render="resume",
        features=(
            Feature("page", "3 resume versions", "1-page, 2-page and an ATS-friendly single column."),
            Feature("palette", f"{len(rs.THEMES)} color themes", f"{themes.capitalize()}."),
            Feature("edit", "Easy to edit", "Real text and styles: just type over the guidance text."),
            Feature("pages", "Both paper sizes", "US Letter and A4 for every color theme."),
        ),
        scene_headline="Make a Great First Impression",
        scene_laptop_render="resume",
        scene_phone_render="cover",
        steps=(
            Feature("download", "Purchase & Download", "Instant digital download after purchase."),
            Feature("page", "Open Your File", "In Word, or make your own copy in Google Docs."),
            Feature("edit", "Make It Yours", "Type over the guidance text, then save as PDF."),
        ),
        steps_preview_render="resume_blank",
        zoom_headline="Designed to Get Noticed",
        zoom_render="resume_zoom",
        callouts=(
            Callout(s.name, "Elegant name header"),
            Callout("Present", "Dates line up on the right"),
            Callout(s.skills[0], "Full-height skills sidebar"),
        ),
        zoom_kicker="Clean, modern layout",
        compare_headline="Sample + Blank Versions Included",
        sample_render="resume",
        blank_render="resume_blank",
        sample_caption="Filled with an example resume",
        blank_caption="Guidance text you type over",
        details_headline=f"{len(rs.THEMES)} Color Themes Included",
        details_kicker=themes,
        details=tuple(Shot(f"band_{rs.theme_slug(t)}", t.name, THEME_CAPTIONS.get(t.name, ""), color=t.primary)
                      for t in rs.THEMES),
        compat_headline="Works in Word & Google Docs",
        compat_kicker="Edit it your way",
        apps=("Microsoft Word", "Google Docs", "LibreOffice Writer"),
        app_icon="page",
        compat_note=".docx file  ·  US Letter + A4  ·  Save as PDF",
        device_renders=("resume", "cover", "references"),
        edit_headline="Easy to Make It Your Own",
        editable=("Type over every word", f"Pick one of {len(rs.THEMES)} color themes", "Add or remove sections",
                  "Use US Letter or A4", "Save as PDF to send"),
        edit_flow=("Click the link in your PDF", "Make your own copy", "Edit in Google Docs"),
        edit_render="blank_header",
        edit_render_note="Type over the guidance text",
        edit_note_icon="edit",
        video_details=(VideoDetail("resume", "zoom", (0.35, 0.3)), VideoDetail("cover", "zoom", (0.5, 0.42))),
    )
