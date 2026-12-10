"""Small line icons for holidays and observances on the Printable Calendar month pages.

One consistent set: 16 x 16 viewBox, round 1.4 stroke, no fill, drawn in the text color
(currentColor), so an icon prints as crisply as the holiday name beside it. Every holiday and
observance the generator produces must have an icon (tests check several years).
"""
from __future__ import annotations


class HolidayIconError(KeyError):
    """A holiday or observance has no icon."""


def _circle(cx: float, cy: float, r: float) -> str:
    return f"M{cx - r} {cy}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0"


GLYPHS: dict[str, str] = {
    "sparkle": "M8 1.5L9.4 6.6L14.5 8L9.4 9.4L8 14.5L6.6 9.4L1.5 8L6.6 6.6Z",
    "speech": "M3 3h10a1.5 1.5 0 0 1 1.5 1.5v5A1.5 1.5 0 0 1 13 11H8l-3.5 3v-3H3A1.5 1.5 0 0 1 1.5 9.5v-5A1.5 1.5 0 0 1 3 3Z",
    "capitol": "M2 6L8 2.5L14 6Z M4 7.5v4.5 M8 7.5v4.5 M12 7.5v4.5 M2 13.5h12",
    "flag": "M3.5 14.5V1.8 M3.5 2.5h9.5l-2.2 3.2 2.2 3.3H3.5",
    "burst": "M8 1.5v3 M8 11.5v3 M1.5 8h3 M11.5 8h3 M3.4 3.4l2.1 2.1 M10.5 10.5l2.1 2.1 M3.4 12.6l2.1-2.1 M10.5 5.5l2.1-2.1",
    "hammer": "M2.5 2.5h8v3.5h-8Z M10.5 4.25h3 M6.5 6v8.5",
    "compass": _circle(8, 8, 6.3) + " M10.8 5.2L9.2 9.2L5.2 10.8L6.8 6.8Z",
    "medal": "M5 1.5L8 6L11 1.5 " + _circle(8, 10.2, 4),
    "leaf": "M2.5 13.5C2.5 6.5 6.5 2.8 13.5 2.5C13.2 9.5 9.5 13.5 2.5 13.5Z M2.5 13.5L9 7",
    "tree": "M8 1.5L11.5 6.5H9.8L13 11.5H3L6.2 6.5H4.5Z M8 11.5v3",
    "gift": "M2 6h12v3H2Z M3 9v5.5h10V9 M8 6v8.5 M8 6C7 3.2 4.2 3 4.8 4.9C5.2 6 8 6 8 6C8 6 10.8 6 11.2 4.9C11.8 3 9 3.2 8 6",
    "sun": _circle(8, 8, 2.8) + " M8 1v2 M8 13v2 M1 8h2 M13 8h2 M3 3l1.4 1.4 M11.6 11.6L13 13 M3 13l1.4-1.4 M11.6 4.4L13 3",
    "heart": "M8 13.8C3.2 10.5 1.5 7.8 1.5 5.6C1.5 3.6 3 2.4 4.6 2.4C6.2 2.4 7.3 3.4 8 4.8C8.7 3.4 9.8 2.4 11.4 2.4C13 2.4 14.5 3.6 14.5 5.6C14.5 7.8 12.8 10.5 8 13.8Z",
    "clock": _circle(8, 8, 6.3) + " M8 4.5V8l2.6 1.6",
    "clover": _circle(8, 4.4, 2.5) + " " + _circle(4.6, 8.4, 2.5) + " " + _circle(11.4, 8.4, 2.5) + " M8 9.5Q8.4 12.8 10.5 14.5",
    "flower": _circle(8, 4.2, 2.3) + " " + _circle(11.8, 8, 2.3) + " " + _circle(8, 11.8, 2.3) + " " + _circle(4.2, 8, 2.3),
    "snowflake": "M8 1.5v13 M2.4 4.75l11.2 6.5 M2.4 11.25l11.2-6.5 M6.4 2.6L8 4l1.6-1.4 M6.4 13.4L8 12l1.6 1.4",
    "egg": "M8 1.5C11 1.5 13 6.5 13 9.5C13 12.5 10.8 14.5 8 14.5C5.2 14.5 3 12.5 3 9.5C3 6.5 5 1.5 8 1.5Z M3.3 8.8l1.6 1.2 1.6-1.2 1.5 1.2 1.6-1.2 1.6 1.2 1.5-1.2",
    "globe": _circle(8, 8, 6.3) + " M1.7 8h12.6 M8 1.7C5.6 4.3 5.6 11.7 8 14.3 M8 1.7C10.4 4.3 10.4 11.7 8 14.3",
    "tie": "M6.3 1.8h3.4l-.8 2.7H7.1Z M7.1 4.5L5.8 11.5L8 14.2L10.2 11.5L8.9 4.5",
    "pumpkin": "M8 4.5C3 4.5 1.8 7 1.8 9.5C1.8 12.5 4.5 14.2 8 14.2C11.5 14.2 14.2 12.5 14.2 9.5C14.2 7 13 4.5 8 4.5Z M8 4.5C6 6.5 6 12.2 8 14.2 M8 4.5C10 6.5 10 12.2 8 14.2 M8 4.5Q8.4 2.4 10.2 1.8",
    "tag": "M2.5 2.5H8L14 8.5L8.5 14L2.5 8Z " + _circle(5.4, 5.4, 1.1),
    "glass": "M5 1.5h6L10.5 6C10.3 7.7 9.2 8.6 8 8.6C6.8 8.6 5.7 7.7 5.5 6Z M8 8.6v5 M5.5 14.2h5",
}

HOLIDAY_ICONS: dict[str, str] = {
    # US federal holidays
    "New Year's Day": "sparkle",
    "Martin Luther King Jr. Day": "speech",
    "Presidents' Day": "capitol",
    "Memorial Day": "flag",
    "Juneteenth": "sparkle",
    "Independence Day": "burst",
    "Labor Day": "hammer",
    "Columbus Day": "compass",
    "Veterans Day": "medal",
    "Thanksgiving": "leaf",
    "Christmas Day": "gift",
    # Observances and seasons
    "Groundhog Day": "sun",
    "Valentine's Day": "heart",
    "Daylight Saving Begins": "clock",
    "St. Patrick's Day": "clover",
    "First Day of Spring": "flower",
    "Easter": "egg",
    "Earth Day": "globe",
    "Mother's Day": "flower",
    "Father's Day": "tie",
    "First Day of Summer": "sun",
    "First Day of Fall": "leaf",
    "Halloween": "pumpkin",
    "Daylight Saving Ends": "clock",
    "Black Friday": "tag",
    "First Day of Winter": "snowflake",
    "Christmas Eve": "tree",
    "New Year's Eve": "glass",
}


def holiday_icon(name: str) -> str:
    """Inline SVG for a holiday or observance (raises HolidayIconError if it has none)."""
    if name not in HOLIDAY_ICONS:
        raise HolidayIconError(f"No calendar icon for '{name}'. Add it to HOLIDAY_ICONS.")
    path = GLYPHS[HOLIDAY_ICONS[name]]
    return ('<svg class="ic" viewBox="0 0 16 16" aria-hidden="true"><path d="' + path + '" fill="none" '
            'stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')
