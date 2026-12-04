from __future__ import annotations

import re
import shutil
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
SLIDES_DIR = Path(__file__).resolve().parent
ASSETS = SLIDES_DIR / "assets"
OUTPUT = SLIDES_DIR / "ADS216_Project17.pptx"

PAGE_W = 13.333333
PAGE_H = 7.5
FONT = "Calibri"
GREEN = "007A3D"
NAVY = "1B365D"
GOLD = "D4A017"
INK = "292D32"
MUTED = "59636E"
PALE = "F3F6F4"
RULE = "D9E0E5"
WHITE = "FFFFFF"

NUMBER_RE = re.compile(
    r"(?<![\w])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?(?![\w])"
)
PROMPT_NUMBERS = {
    "911",
    "999",
    "16163",
    "0613",
    "216",
    "251035042",
    "251",
    "2026",
}


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def add_text(
    slide,
    text: str,
    x: float,
    y: float,
    w: float,
    h: float,
    size: float,
    color: str = INK,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.MIDDLE,
    margin: float = 0.02,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.text_frame.clear()
    box.text_frame.word_wrap = True
    box.text_frame.margin_left = Inches(margin)
    box.text_frame.margin_right = Inches(margin)
    box.text_frame.margin_top = Inches(margin)
    box.text_frame.margin_bottom = Inches(margin)
    box.text_frame.vertical_anchor = valign
    paragraph = box.text_frame.paragraphs[0]
    paragraph.alignment = align
    paragraph.space_before = Pt(0)
    paragraph.space_after = Pt(0)
    run = paragraph.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    return box


def add_title(slide, text: str):
    add_text(slide, text, 0.62, 0.28, 11.55, 0.62, 31.5, NAVY, True)


def add_bullet(slide, text: str, y: float, size: float = 18.0):
    dot = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(0.66), Inches(y + 0.14), Inches(0.12), Inches(0.12)
    )
    dot.fill.solid()
    dot.fill.fore_color.rgb = rgb(GOLD)
    dot.line.fill.background()
    return add_text(slide, text, 0.93, y, 11.85, 0.42, size, INK)


def add_header_logo(slide, logo_path: Path):
    slide.shapes.add_picture(str(logo_path), Inches(12.37), Inches(0.26), width=Inches(0.48))


def add_footer(slide, page: int):
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.62), Inches(7.03), Inches(12.08), Inches(0.012)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = rgb(RULE)
    line.line.fill.background()
    add_text(slide, "ADS 0613-216 | Project 17", 0.65, 7.08, 3.8, 0.22, 10.5, MUTED)
    page_box = add_text(slide, str(page), 12.35, 7.07, 0.34, 0.22, 10.5, MUTED, align=PP_ALIGN.RIGHT)
    page_box.name = "Slide index"


def add_content_frame(slide, path: Path, x: float, y: float, w: float, h: float):
    with Image.open(path) as image:
        width, height = image.size
    ratio = width / height
    frame_ratio = w / h
    if ratio > frame_ratio:
        actual_w = w
        actual_h = w / ratio
    else:
        actual_h = h
        actual_w = h * ratio
    left = x + (w - actual_w) / 2
    top = y + (h - actual_h) / 2
    return slide.shapes.add_picture(
        str(path), Inches(left), Inches(top), width=Inches(actual_w), height=Inches(actual_h)
    )


def add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    fill: str,
    text_color: str = INK,
    size: float = 17.0,
    bold: bool = False,
    align=PP_ALIGN.CENTER,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(RULE)
    shape.line.width = Pt(0.75)
    shape.text_frame.clear()
    shape.text_frame.word_wrap = True
    shape.text_frame.margin_left = Inches(0.11)
    shape.text_frame.margin_right = Inches(0.11)
    shape.text_frame.margin_top = Inches(0.05)
    shape.text_frame.margin_bottom = Inches(0.05)
    shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for index, line in enumerate(text.split("\n")):
        paragraph = shape.text_frame.paragraphs[0] if index == 0 else shape.text_frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_before = Pt(0)
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.name = FONT
        run.font.size = Pt(size if index == 0 else size - 1)
        run.font.bold = bold if index == 0 else False
        run.font.color.rgb = rgb(text_color)
    return shape


def add_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


def copy_asset(source: Path, filename: str) -> Path:
    destination = ASSETS / filename
    shutil.copy2(source, destination)
    return destination


def prepare_assets() -> dict[str, Path]:
    ASSETS.mkdir(parents=True, exist_ok=True)
    assets = {
        "logo": copy_asset(ROOT / "report" / "ads_logo.png", "ads_logo.png"),
        "heatmap": copy_asset(
            ROOT / "figures" / "stage2_01_ward_month_heatmap.png",
            "stage2_ward_month_heatmap.png",
        ),
        "station": copy_asset(
            ROOT / "figures" / "stage2_02_response_time_by_station.png",
            "stage2_station_boxplot.png",
        ),
        "map": copy_asset(ROOT / "figures" / "stage3_map.png", "stage3_map.png"),
        "monthly": copy_asset(
            ROOT / "figures" / "stage3_monthly_calls.png", "stage3_monthly_calls.png"
        ),
        "class": copy_asset(
            ROOT / "figures" / "stage5_mean_response_by_class.png",
            "stage5_class_means.png",
        ),
        "regression": copy_asset(
            ROOT / "figures" / "stage5_regression_distance_response.png",
            "stage5_distance_regression.png",
        ),
    }

    overview = Image.open(ROOT / "report" / "figures" / "dashboard_default_overview.png")
    overview.crop((0, 0, overview.width, min(1160, overview.height))).save(
        ASSETS / "dashboard_overview_crop.png"
    )
    gauges = Image.open(ROOT / "report" / "figures" / "dashboard_gauges.png")
    gauges.save(ASSETS / "dashboard_gauges_crop.png")
    assets["overview"] = ASSETS / "dashboard_overview_crop.png"
    assets["gauges"] = ASSETS / "dashboard_gauges_crop.png"
    return assets


def build_intro(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    add_text(
        slide,
        "Urban Fire Emergency Dispatch Visualizer",
        0.8,
        0.66,
        11.73,
        0.72,
        32.0,
        NAVY,
        True,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Project 17: Public Safety | 5-Stage Visual Analytics Pipeline",
        0.9,
        1.47,
        11.53,
        0.42,
        20.0,
        GREEN,
        False,
        PP_ALIGN.CENTER,
    )
    slide.shapes.add_picture(str(assets["logo"]), Inches(5.96), Inches(2.05), width=Inches(1.42))
    add_text(
        slide,
        "Green University of Bangladesh",
        1.0,
        3.55,
        11.33,
        0.48,
        25.0,
        NAVY,
        True,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Department of Artificial Intelligence and Data Science",
        1.0,
        4.08,
        11.33,
        0.36,
        18.0,
        INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Course ADS 0613-216 Data Visualization",
        1.0,
        4.46,
        11.33,
        0.36,
        18.0,
        INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Fall 2026",
        1.0,
        4.84,
        11.33,
        0.34,
        18.0,
        MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Md. Jahidul Hasan Jisan",
        1.0,
        5.34,
        11.33,
        0.38,
        20.0,
        NAVY,
        True,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "ID 251035042 | Section 251 D1",
        1.0,
        5.75,
        11.33,
        0.34,
        17.5,
        INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Course Teacher MD. Maruful Islam Maruf",
        1.0,
        6.10,
        11.33,
        0.34,
        17.5,
        INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "DD/MM/2026",
        1.0,
        6.47,
        11.33,
        0.32,
        16.0,
        MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_notes(
        slide,
        "আজ আমি Urban Fire Emergency Dispatch Visualizer উপস্থাপন করছি। "
        "এটি public safety call-log নিয়ে পাঁচ ধাপের visual analytics pipeline। "
        "প্রশ্ন: এই dataset কি বাস্তব? উত্তর: না, এটি synthetic data।",
    )
    return slide


def build_stage1(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Cleaning leaves 6,766 synthetic calls for analysis")
    add_bullet(slide, "Question: who gets help quickly, and is service fair across wards?", 1.03)
    add_bullet(
        slide,
        "7,004 raw calls across 13 wards, 8 stations, two cities, 36 months.",
        1.47,
    )
    add_bullet(
        slide,
        "Incident-type mode imputation shifts Medium from 2,228 to 2,615 (pre-IQR).",
        1.91,
    )

    steps = [
        ("Raw rows", "7,004", "Synthetic input"),
        ("After duplicates", "7,000", "4 exact duplicates removed"),
        ("Valid timestamps", "6,995", "5 invalid timestamps dropped"),
        ("Final clean rows", "6,766", "229 IQR outliers removed"),
    ]
    x0 = 0.65
    card_w = 2.82
    gap = 0.39
    for index, (label, count, detail) in enumerate(steps):
        x = x0 + index * (card_w + gap)
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(x),
            Inches(2.76),
            Inches(card_w),
            Inches(2.05),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = rgb(PALE if index < 3 else "E8F3EC")
        card.line.color.rgb = rgb(GREEN if index == 3 else RULE)
        card.line.width = Pt(1.3 if index == 3 else 0.8)
        card.text_frame.clear()
        card.text_frame.word_wrap = True
        card.text_frame.margin_left = Inches(0.12)
        card.text_frame.margin_right = Inches(0.12)
        card.text_frame.margin_top = Inches(0.1)
        card.text_frame.margin_bottom = Inches(0.1)
        card.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        for paragraph_text, font_size, color, is_bold in (
            (label, 16.0, NAVY, True),
            (count, 28.0, GREEN if index == 3 else NAVY, True),
            (detail, 14.5, MUTED, False),
        ):
            paragraph = (
                card.text_frame.paragraphs[0]
                if paragraph_text == label
                else card.text_frame.add_paragraph()
            )
            paragraph.alignment = PP_ALIGN.CENTER
            paragraph.space_before = Pt(2)
            paragraph.space_after = Pt(2)
            run = paragraph.add_run()
            run.text = paragraph_text
            run.font.name = FONT
            run.font.size = Pt(font_size)
            run.font.bold = is_bold
            run.font.color.rgb = rgb(color)
        if index < len(steps) - 1:
            arrow_x = x + card_w + 0.07
            arrow = slide.shapes.add_shape(
                MSO_SHAPE.RIGHT_ARROW,
                Inches(arrow_x),
                Inches(3.55),
                Inches(0.27),
                Inches(0.34),
            )
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = rgb(GOLD)
            arrow.line.fill.background()

    add_text(
        slide,
        "Bangladesh emergency line: 999 (Fire Service: 16163). The manual says “911 log”; "
        "this deck uses “emergency fire call log.”",
        0.66,
        6.38,
        11.95,
        0.38,
        11.5,
        MUTED,
    )
    add_footer(slide, 2)
    add_notes(
        slide,
        "প্রথমে ৭,০০৪টি raw row ছিল, তারপর duplicate, invalid timestamp এবং IQR outlier বাদ দিয়েছি। "
        "শেষে ৬,৭৬৬টি cleaned call থাকে। Missing severity incident-type mode দিয়ে পূরণ করেছি, "
        "যাতে Medium category বেড়েছে। প্রশ্ন: এই imputation কি original severity নিশ্চিত করে? "
        "উত্তর: না, এটি একটি অনুমান; তাই bias হিসেবে দেখিয়েছি।",
    )
    return slide


def build_stage2(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Ward counts vary; station response spreads differ")
    add_bullet(
        slide,
        "Heatmap cells count incidents by ward and calendar month (years pooled).",
        1.02,
        18.0,
    )
    add_bullet(
        slide,
        "Station box plots compare median, spread, and observed outliers.",
        1.43,
        18.0,
    )
    add_content_frame(slide, assets["heatmap"], 0.58, 2.05, 6.05, 4.62)
    add_content_frame(slide, assets["station"], 6.76, 2.05, 6.0, 4.62)
    add_footer(slide, 3)
    add_notes(
        slide,
        "Heatmap-এর প্রতিটি cell একটি ward-এর calendar-month call count দেখায়। "
        "সব বছর একসাথে নেওয়ায় এটি seasonal pattern দেখায়, কিন্তু year-to-year বদল নয়। "
        "Box plot-এ median, spread এবং outlier দেখা যায়। "
        "প্রশ্ন: box plot-এর outlier মানেই ভুল data? উত্তর: না, সেগুলো পর্যবেক্ষিত call।",
    )
    return slide


def build_stage3(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "February 2024 was busiest; July 2023 was quietest")
    add_bullet(
        slide,
        "Busiest month: 2024-02 (281); quietest: 2023-07 (123).",
        1.00,
        18.0,
    )
    add_bullet(
        slide,
        "Designed dry-season call weights create a visible February-April peak.",
        1.35,
        18.0,
    )
    add_bullet(
        slide,
        "Monthly totals hide short Eid/Ramadan dips seen only at daily scale.",
        1.70,
        18.0,
    )
    add_bullet(
        slide,
        "Decomposition uses 3 yearly cycles, so the pattern is indicative.",
        2.05,
        18.0,
    )
    add_text(
        slide,
        "Map uses px.scatter_map, the MapLibre successor to Plotly's Mapbox API.",
        0.76,
        2.45,
        11.8,
        0.27,
        14.5,
        MUTED,
        align=PP_ALIGN.CENTER,
    )
    add_content_frame(slide, assets["map"], 0.58, 2.77, 6.08, 3.95)
    add_content_frame(slide, assets["monthly"], 6.78, 2.77, 5.98, 3.95)
    add_footer(slide, 4)
    add_notes(
        slide,
        "Map-এ approximate incident point এবং station location দেখানো হয়েছে। "
        "Plotly-এর px.scatter_map হলো Mapbox API-এর পরের MapLibre mapping API। "
        "Monthly chart-এ February 2024 সবচেয়ে ব্যস্ত, আর July 2023 সবচেয়ে শান্ত। "
        "প্রশ্ন: decomposition কি নিশ্চিত seasonality প্রমাণ করে? উত্তর: না, এখানে মাত্র তিনটি yearly cycle আছে।",
    )
    return slide


def build_stage4(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Filters change the view; gauges use a simulated feed")
    add_bullet(
        slide,
        "Controls: severity, city/ward, dates, station toggles, response target slider.",
        1.00,
        18.0,
    )
    add_bullet(
        slide,
        "Target starts at 23 min, the cleaned-data median rounded to a minute.",
        1.36,
        18.0,
    )
    add_bullet(
        slide,
        "Three gauges refresh every 5 seconds from a simulated call feed.",
        1.72,
        18.0,
    )
    add_bullet(
        slide,
        "Filter changes update the dashboard narrative and views.",
        2.08,
        18.0,
    )
    add_content_frame(slide, assets["overview"], 0.6, 2.62, 6.15, 4.12)
    add_content_frame(slide, assets["gauges"], 6.88, 2.72, 5.86, 3.95)
    add_footer(slide, 5)
    add_notes(
        slide,
        "Dashboard-এ severity, city, ward, date এবং station toggle দিয়ে view বদলায়। "
        "Response target-এর default ২৩ মিনিট, যা cleaned data median-এর কাছাকাছি। "
        "তিনটি gauge প্রতি পাঁচ সেকেন্ডে simulated sample থেকে refresh হয়। "
        "প্রশ্ন: এগুলো কি Fire Service-এর live feed? উত্তর: না, এটি demo simulation।",
    )
    return slide


def add_audit_table(slide):
    x, y = 6.66, 2.56
    widths = [1.47, 1.8, 2.82]
    headers = ["Chart", "Issue", "Fix / reason"]
    row_h = 0.79
    header_h = 0.48
    current_x = x
    for index, (heading, width) in enumerate(zip(headers, widths)):
        shape = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(current_x), Inches(y), Inches(width), Inches(header_h)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb(GREEN if index == 0 else NAVY)
        shape.line.color.rgb = rgb(WHITE)
        shape.text_frame.clear()
        shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        shape.text_frame.margin_left = Inches(0.07)
        shape.text_frame.margin_right = Inches(0.07)
        p = shape.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = heading
        run.font.name = FONT
        run.font.size = Pt(14.5)
        run.font.bold = True
        run.font.color.rgb = rgb(WHITE)
        current_x += width

    rows = [
        ("Severity", "Mode shifts toward Medium", "Show before/after; not ground truth"),
        ("Ward-month", "Three years pooled", "Year-month view adds context"),
        ("Monthly totals", "Short dips hidden", "Do not infer daily timing"),
        ("Map points", "Approximate; overlap", "Locations are illustrative"),
    ]
    for row_index, row in enumerate(rows):
        current_x = x
        top = y + header_h + row_index * row_h
        fill = "F7F9F8" if row_index % 2 == 0 else "EDF2EF"
        for text, width in zip(row, widths):
            cell = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE,
                Inches(current_x),
                Inches(top),
                Inches(width),
                Inches(row_h),
            )
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(fill)
            cell.line.color.rgb = rgb(RULE)
            cell.line.width = Pt(0.5)
            cell.text_frame.clear()
            cell.text_frame.word_wrap = True
            cell.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text_frame.margin_left = Inches(0.07)
            cell.text_frame.margin_right = Inches(0.07)
            cell.text_frame.margin_top = Inches(0.03)
            cell.text_frame.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.add_run()
            run.text = text
            run.font.name = FONT
            run.font.size = Pt(14.0)
            run.font.color.rgb = rgb(INK)
            current_x += width


def build_stage5_equity(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Middle has the lowest mean, but the labels are synthetic")
    add_bullet(
        slide,
        "Means: High 23.39; Middle 21.16; Low 25.37 minutes.",
        1.03,
        18.0,
    )
    add_bullet(
        slide,
        "Middle is fastest, not High; classes reflect designed patterns.",
        1.45,
        18.0,
    )
    add_content_frame(slide, assets["class"], 0.58, 2.28, 5.9, 4.32)
    add_audit_table(slide)
    add_footer(slide, 6)
    add_notes(
        slide,
        "Bar chart-এ High, Middle এবং Low class-এর mean response ও confidence interval আছে। "
        "Middle class-এর mean সবচেয়ে কম, তাই এটিই দ্রুততম synthetic group। "
        "Audit table-এ aggregation, imputation এবং approximate location-এর সীমা দেখানো হয়েছে। "
        "প্রশ্ন: এই class label কি official socioeconomic data? উত্তর: না, এগুলো project-এর synthetic class।",
    )
    return slide


def build_stage5_regression(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Distance predicts response time; class differences persist")
    add_bullet(
        slide,
        "Slope: +2.37 min/km; 95% CI 2.32 to 2.42.",
        1.00,
        18.0,
    )
    add_bullet(
        slide,
        "Fit: R²=0.540; n=6,766; p<0.001.",
        1.36,
        18.0,
    )
    add_bullet(
        slide,
        "Class gap: 4.21 min raw; 2.66 after distance control.",
        1.72,
        18.0,
    )
    add_bullet(
        slide,
        "Eta²=0.038; large n makes p tiny, but the effect is small.",
        2.08,
        18.0,
    )
    add_content_frame(slide, assets["regression"], 0.58, 2.58, 6.15, 4.18)
    add_card(
        slide,
        6.95,
        3.05,
        5.65,
        3.32,
        "What this means\nThe class gap gets smaller after distance control.\n"
        "It remains because class and distance effects were built into the synthetic data.",
        "F3F6F4",
        size=20.0,
        align=PP_ALIGN.LEFT,
    )
    add_footer(slide, 7)
    add_notes(
        slide,
        "Regression line-এর slope প্রতি kilometer-এ প্রায় ২.৩৭ মিনিট response time বাড়া দেখায়। "
        "Confidence interval সরু এবং R-squared প্রায় ০.৫৪। "
        "Distance control করলে class gap কমে, কিন্তু মুছে যায় না; eta-squared ছোট effect বোঝায়। "
        "প্রশ্ন: ছোট p-value কি বড় practical effect বোঝায়? উত্তর: না, sample বড় হওয়ায় p ছোট হতে পারে।",
    )
    return slide


def build_conclusion(prs: Presentation, assets: dict[str, Path]):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header_logo(slide, assets["logo"])
    add_title(slide, "Conclusion")
    cards = [
        ("6,766", "cleaned synthetic calls"),
        ("21.16 min", "Middle class mean is lowest"),
        ("+2.37 min/km", "distance-response slope"),
    ]
    x_positions = [0.66, 4.78, 8.90]
    for index, ((metric, detail), x) in enumerate(zip(cards, x_positions)):
        card = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(x),
            Inches(1.55),
            Inches(3.78),
            Inches(1.42),
        )
        card.fill.solid()
        card.fill.fore_color.rgb = rgb("F3F6F4")
        card.line.color.rgb = rgb(RULE)
        card.text_frame.clear()
        card.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        card.text_frame.margin_left = Inches(0.12)
        card.text_frame.margin_right = Inches(0.12)
        card.text_frame.margin_top = Inches(0.08)
        card.text_frame.margin_bottom = Inches(0.08)
        p1 = card.text_frame.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = metric
        r1.font.name = FONT
        r1.font.size = Pt(25.0)
        r1.font.bold = True
        r1.font.color.rgb = rgb(GREEN if index != 1 else NAVY)
        p2 = card.text_frame.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        p2.space_before = Pt(4)
        r2 = p2.add_run()
        r2.text = detail
        r2.font.name = FONT
        r2.font.size = Pt(16.0)
        r2.font.color.rgb = rgb(INK)

    limits = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.66), Inches(3.45), Inches(12.02), Inches(1.32)
    )
    limits.fill.solid()
    limits.fill.fore_color.rgb = rgb("FFF9E8")
    limits.line.color.rgb = rgb(GOLD)
    limits.line.width = Pt(1.0)
    limits.text_frame.clear()
    limits.text_frame.margin_left = Inches(0.23)
    limits.text_frame.margin_right = Inches(0.23)
    limits.text_frame.margin_top = Inches(0.1)
    limits.text_frame.margin_bottom = Inches(0.1)
    limits.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = limits.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    title_run = p.add_run()
    title_run.text = "Limitations  "
    title_run.font.name = FONT
    title_run.font.size = Pt(17.0)
    title_run.font.bold = True
    title_run.font.color.rgb = rgb(NAVY)
    body_run = p.add_run()
    body_run.text = (
        "Synthetic data; imputed severity; simulated gauges; straight-line distance; "
        "no real Fire Service validation."
    )
    body_run.font.name = FONT
    body_run.font.size = Pt(16.0)
    body_run.font.color.rgb = rgb(INK)
    add_text(
        slide,
        "Thank you",
        1.0,
        5.20,
        11.33,
        0.62,
        29.0,
        GREEN,
        True,
        PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "Questions?",
        1.0,
        5.88,
        11.33,
        0.52,
        23.0,
        NAVY,
        True,
        PP_ALIGN.CENTER,
    )
    add_footer(slide, 8)
    add_notes(
        slide,
        "এই project-এ cleaning, charts, map, dashboard এবং equity analysis একসাথে করেছি। "
        "সব pattern synthetic, তাই real Fire Service performance হিসেবে বলা যাবে না। "
        "প্রশ্ন: কোন limitation সবচেয়ে গুরুত্বপূর্ণ? উত্তর: data synthetic এবং real-service validation নেই।",
    )
    return slide


def read_source_numbers() -> set[str]:
    numbers: set[str] = set()
    for folder in (ROOT / "logs", ROOT / "tables"):
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".log", ".csv", ".md", ".txt"}:
                try:
                    content = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    content = path.read_text(encoding="utf-8-sig", errors="replace")
                numbers.update(token.replace(",", "") for token in NUMBER_RE.findall(content))
    return numbers


def audit_slide_numbers(prs: Presentation):
    source_numbers = read_source_numbers()
    missing: list[tuple[int, str]] = []
    checked: set[str] = set()
    for slide_number, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.name == "Slide index" or not shape.has_text_frame:
                continue
            text = shape.text_frame.text
            for token in NUMBER_RE.findall(text):
                normalised = token.replace(",", "")
                if normalised in PROMPT_NUMBERS:
                    continue
                checked.add(normalised)
                if normalised not in source_numbers:
                    missing.append((slide_number, token))
    if missing:
        detail = ", ".join(f"slide {slide}: {number}" for slide, number in missing)
        raise AssertionError(f"Number audit failed; not found in logs/tables: {detail}")
    print(
        "Number audit: PASS; "
        f"{len(checked)} authored numeric values matched logs/tables. "
        "User-mandated identity, date, emergency-line, and manual-reference numbers were exempted."
    )


def validate_deck(prs: Presentation):
    assert len(prs.slides) == 8, f"Expected exactly 8 slides, got {len(prs.slides)}"
    assert abs(prs.slide_width / Inches(1) - PAGE_W) < 0.01
    assert abs(prs.slide_height / Inches(1) - PAGE_H) < 0.01
    assert prs.slides[0].shapes.title is None
    slide1_text = "\n".join(
        shape.text_frame.text for shape in prs.slides[0].shapes if shape.has_text_frame
    )
    slide8_text = "\n".join(
        shape.text_frame.text for shape in prs.slides[7].shapes if shape.has_text_frame
    )
    assert "Urban Fire Emergency Dispatch Visualizer" in slide1_text
    assert "Conclusion" in slide8_text
    for slide_number, slide in enumerate(prs.slides, start=1):
        assert slide.notes_slide.notes_text_frame.text.strip(), f"Slide {slide_number} has no notes"
        for shape in slide.shapes:
            if shape.left < 0 or shape.top < 0:
                raise AssertionError(f"Slide {slide_number}: shape starts outside slide")
            if shape.left + shape.width > prs.slide_width + Inches(0.02):
                raise AssertionError(f"Slide {slide_number}: shape exceeds right edge")
            if shape.top + shape.height > prs.slide_height + Inches(0.02):
                raise AssertionError(f"Slide {slide_number}: shape exceeds bottom edge")
    print("Deck checks: PASS; 8 slides, 16:9 canvas, speaker notes present, shapes within bounds.")


def main():
    assets = prepare_assets()
    prs = Presentation()
    prs.slide_width = Inches(PAGE_W)
    prs.slide_height = Inches(PAGE_H)
    prs.core_properties.title = "Urban Fire Emergency Dispatch Visualizer"
    prs.core_properties.subject = "ADS 0613-216 Data Visualization, Project 17"
    prs.core_properties.author = "Md. Jahidul Hasan Jisan"

    build_intro(prs, assets)
    build_stage1(prs, assets)
    build_stage2(prs, assets)
    build_stage3(prs, assets)
    build_stage4(prs, assets)
    build_stage5_equity(prs, assets)
    build_stage5_regression(prs, assets)
    build_conclusion(prs, assets)

    validate_deck(prs)
    audit_slide_numbers(prs)
    prs.save(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
