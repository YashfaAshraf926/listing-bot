"""Brand-styled native Excel charts (column, bar, area, doughnut).

Charts are real Excel charts bound to cell ranges, so they update when the
buyer types. Styling is minimal and premium: no chart borders, hairline
gridlines, brand series colours, Arial text.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from openpyxl.chart import AreaChart, BarChart, DoughnutChart, LineChart, Reference, Series
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.legend import Legend
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.drawing.text import CharacterProperties, Font as DrawingFont, Paragraph, ParagraphProperties
from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.xlsx_styles import Theme



@dataclass(frozen=True)
class SeriesSpec:
    title: str
    values: Reference
    colour: str


def _text(theme: Theme, size_pt: float, colour: str, *, bold: bool = False) -> RichText:
    props = CharacterProperties(latin=DrawingFont(typeface=theme.font_name), sz=int(size_pt * 100),
                                b=bold, solidFill=colour)
    return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=props), endParaRPr=props)])


def _no_line() -> GraphicalProperties:
    return GraphicalProperties(ln=LineProperties(noFill=True))


def _base_style(chart, theme: Theme, *, legend: str | None) -> None:
    chart.title = None
    chart.roundedCorners = False
    # Transparent chart area so the cell canvas shows through, no border
    chart.graphical_properties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
    chart.plot_area.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
    if legend:
        chart.legend = Legend()
        chart.legend.position = legend
        chart.legend.overlay = False
        chart.legend.txPr = _text(theme, 9, theme.brand.ink)
    else:
        chart.legend = None


def _style_axes(chart, theme: Theme, *, value_format: str) -> None:
    muted = theme.brand.muted
    category, value = chart.x_axis, chart.y_axis
    for axis in (category, value):
        axis.delete = False
        axis.majorTickMark = "none"
        axis.minorTickMark = "none"
        axis.txPr = _text(theme, 9, muted)
        axis.title = None
    category.spPr = GraphicalProperties(ln=LineProperties(solidFill=theme.brand.border, w=9525))
    category.majorGridlines = None
    value.spPr = _no_line()
    value.numFmt = None
    value.number_format = value_format
    value.majorGridlines = ChartLines(
        spPr=GraphicalProperties(ln=LineProperties(solidFill=theme.brand.border, w=6350)))


def _add_series(chart, specs: Sequence[SeriesSpec], categories: Reference, *, line: bool = False) -> None:
    for spec in specs:
        series = Series(spec.values, title=spec.title)
        if line:
            series.graphicalProperties = GraphicalProperties(
                solidFill=spec.colour, ln=LineProperties(solidFill=spec.colour, w=28575))
        else:
            series.graphicalProperties = GraphicalProperties(solidFill=spec.colour, ln=LineProperties(noFill=True))
        chart.series.append(series)
    chart.set_categories(categories)


def column_chart(theme: Theme, categories: Reference, series: Sequence[SeriesSpec], *,
                 horizontal: bool = False, value_format: str = "#,##0",
                 legend: str | None = "t") -> BarChart:
    """Clustered column chart (or horizontal bar chart with horizontal=True)."""
    chart = BarChart()
    chart.type = "bar" if horizontal else "col"
    chart.grouping = "clustered"
    chart.gapWidth = 70
    chart.overlap = -8
    _base_style(chart, theme, legend=legend if len(series) > 1 else None)
    _add_series(chart, series, categories)
    _style_axes(chart, theme, value_format=value_format)
    if horizontal:
        chart.x_axis.scaling.orientation = "maxMin"   # first category at the top
        chart.y_axis.crosses = "max"                  # keep value labels at the bottom
        chart.x_axis.tickLblSkip = 1                  # label every category, even when tight
        chart.x_axis.txPr = _text(theme, 8, theme.brand.muted)
    return chart


def area_chart(theme: Theme, categories: Reference, series: SeriesSpec, *,
               fill_colour: str, value_format: str = "#,##0") -> AreaChart:
    """Single-series trend: soft filled area with a separate strong line on top.

    The line is its own series so it follows the data only (an area outline
    would also draw down the left and right edges).
    """
    area = AreaChart()
    area.grouping = "standard"
    _base_style(area, theme, legend=None)
    fill = Series(series.values, title=series.title)
    fill.graphicalProperties = GraphicalProperties(solidFill=fill_colour, ln=LineProperties(noFill=True))
    area.series.append(fill)
    area.set_categories(categories)
    _style_axes(area, theme, value_format=value_format)

    line = LineChart()
    trend = Series(series.values, title=series.title)
    trend.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=series.colour, w=31750))
    trend.marker.symbol = "circle"
    trend.marker.size = 6
    trend.marker.graphicalProperties = GraphicalProperties(
        solidFill=theme.brand.surface, ln=LineProperties(solidFill=series.colour, w=19050))
    trend.smooth = False
    line.series.append(trend)
    line.set_categories(categories)
    area += line          # openpyxl combines charts with +=
    return area


def doughnut_chart(theme: Theme, categories: Reference, values: Reference, colours: Sequence[str],
                   *, point_count: int, title: str, legend: str | None = "r") -> DoughnutChart:
    """Doughnut with one brand colour per slice and white slice separators."""
    chart = DoughnutChart(holeSize=58)
    chart.varyColors = True
    chart.firstSliceAng = 0
    _base_style(chart, theme, legend=legend)
    series = Series(values, title=title)
    series.dPt = [
        DataPoint(idx=i, spPr=GraphicalProperties(
            solidFill=colours[i % len(colours)],
            ln=LineProperties(solidFill=theme.brand.surface, w=12700)))
        for i in range(point_count)
    ]
    chart.series.append(series)
    chart.set_categories(categories)
    if legend:
        # Plot on the left 55%, legend on the right
        chart.plot_area.layout = Layout(manualLayout=ManualLayout(
            x=0.02, y=0.05, w=0.52, h=0.9, xMode="edge", yMode="edge"))
    return chart


def place_chart(ws: Worksheet, chart, first_col: int, first_row: int, last_col: int, last_row: int) -> None:
    """Anchor a chart to an exact cell block (1-based, inclusive) so it moves and
    sizes with the cells in Excel, Google Sheets and LibreOffice alike."""
    chart.anchor = TwoCellAnchor(
        editAs="twoCell",
        _from=AnchorMarker(col=first_col - 1, row=first_row - 1),
        to=AnchorMarker(col=last_col, row=last_row),
    )
    ws.add_chart(chart)
