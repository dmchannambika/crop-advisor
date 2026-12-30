"""Rule-based crop recommendation engine. No Streamlit imports, so it is testable.

Crop ranges are general guidelines only. Validate them with a local
agriculture officer or Krishi Vigyan Kendra (KVK) before advising farmers.
"""
from datetime import date
from io import BytesIO
from typing import NamedTuple, Optional, TypedDict
from xml.sax.saxutils import escape


class Crop(NamedTuple):
    name: str
    seasons: list[str]
    soils: list[str]
    rain_min: int      # annual mm
    rain_max: int      # annual mm
    water_need: int    # 1 rain-fed ok, 2 limited irrigation, 3 assured irrigation
    low_input: bool    # low cost / drought tolerant
    tip: str


class Recommendation(TypedDict):
    crop: str
    score: int
    reasons: list[str]
    warnings: list[str]
    tip: str
    low_input: bool


SOILS = ["Alluvial", "Black (Regur)", "Red", "Laterite", "Sandy", "Clay"]
SEASONS = ["Kharif", "Rabi", "Zaid"]
WATER = {"Rain-fed only": 1, "Limited irrigation (well/borewell)": 2,
         "Assured irrigation (canal)": 3}
RAIN_GUIDE = {"Low (<600 mm)": 450, "Medium (600-1000 mm)": 800, "High (>1000 mm)": 1200}
# Pairs of similar soils (order does not matter)
RELATED = [{"Alluvial", "Clay"}, {"Black (Regur)", "Clay"}, {"Red", "Laterite"},
           {"Red", "Sandy"}, {"Alluvial", "Sandy"}]
DISCLAIMER = ("Crop ranges are general guidelines. Confirm with your local "
              "agriculture officer or KVK before sowing.")

# ---- Editable crop table: one Crop per line ----
CROPS = [
    Crop("Rice (Paddy)", ["Kharif"], ["Alluvial", "Clay", "Black (Regur)"], 1000, 2000, 3, False, "Needs standing water; avoid on rain-fed land."),
    Crop("Wheat", ["Rabi"], ["Alluvial", "Black (Regur)", "Clay"], 450, 900, 2, False, "Needs 4-5 irrigations; sow Nov-Dec."),
    Crop("Maize", ["Kharif", "Rabi", "Zaid"], ["Alluvial", "Red", "Sandy"], 500, 1000, 2, False, "Avoid waterlogging."),
    Crop("Pearl Millet (Bajra)", ["Kharif"], ["Sandy", "Red", "Alluvial"], 250, 600, 1, True, "Very drought tolerant; low cost."),
    Crop("Sorghum (Jowar)", ["Kharif", "Rabi"], ["Black (Regur)", "Red", "Alluvial"], 300, 800, 1, True, "Hardy; good fodder as well as grain."),
    Crop("Finger Millet (Ragi)", ["Kharif"], ["Red", "Laterite", "Sandy"], 500, 900, 1, True, "Nutritious; grows on poor soils."),
    Crop("Chickpea (Gram)", ["Rabi"], ["Black (Regur)", "Alluvial", "Red"], 300, 700, 1, True, "Legume: adds nitrogen; avoid heavy irrigation."),
    Crop("Pigeon Pea (Tur/Arhar)", ["Kharif"], ["Black (Regur)", "Red", "Alluvial"], 600, 1000, 1, True, "Deep roots; good intercrop with millets."),
    Crop("Green Gram (Moong)", ["Kharif", "Zaid"], ["Alluvial", "Red", "Sandy"], 400, 800, 1, True, "Short duration (60-70 days); fixes nitrogen."),
    Crop("Black Gram (Urad)", ["Kharif", "Rabi"], ["Black (Regur)", "Alluvial", "Clay"], 500, 900, 1, True, "Short duration legume."),
    Crop("Groundnut", ["Kharif", "Rabi"], ["Sandy", "Red", "Laterite"], 500, 1000, 1, False, "Needs loose, well-drained soil."),
    Crop("Mustard", ["Rabi"], ["Alluvial", "Sandy", "Red"], 250, 500, 1, True, "Low water need; good Rabi oilseed."),
    Crop("Sunflower", ["Rabi", "Zaid", "Kharif"], ["Black (Regur)", "Alluvial", "Red"], 400, 800, 2, False, "Tolerates some dryness."),
    Crop("Soybean", ["Kharif"], ["Black (Regur)", "Alluvial"], 600, 1100, 1, False, "Legume; good for black soil."),
    Crop("Cotton", ["Kharif"], ["Black (Regur)", "Alluvial"], 600, 1200, 2, False, "High input cost; needs pest management."),
    Crop("Sugarcane", ["Kharif", "Rabi"], ["Alluvial", "Black (Regur)", "Clay"], 1000, 1800, 3, False, "Long duration, very water-hungry."),
    Crop("Potato", ["Rabi"], ["Alluvial", "Sandy", "Red"], 400, 800, 3, False, "Needs regular light irrigation; cool season."),
    Crop("Onion", ["Rabi", "Kharif"], ["Alluvial", "Red", "Black (Regur)"], 600, 900, 2, False, "Needs good drainage."),
    Crop("Vegetables (Okra/Gourds)", ["Zaid", "Kharif"], ["Alluvial", "Sandy", "Red"], 500, 1000, 2, False, "Quick income; needs regular water."),
    Crop("Watermelon / Muskmelon", ["Zaid"], ["Sandy", "Alluvial"], 300, 600, 2, False, "Summer crop of sandy river beds."),
    Crop("Lentil (Masur)", ["Rabi"], ["Alluvial", "Black (Regur)", "Clay"], 300, 600, 1, True, "Low-input winter legume."),
    Crop("Horse Gram (Kulthi)", ["Kharif", "Rabi"], ["Red", "Laterite", "Sandy"], 300, 700, 1, True, "Among the hardiest pulses for poor soils."),
    Crop("Tea / Cashew / Plantation", ["Kharif"], ["Laterite"], 1500, 3000, 1, False, "Perennial; long-term investment."),
]


def detect_season(d: Optional[date] = None) -> str:
    m = (d or date.today()).month
    if 6 <= m <= 10:
        return "Kharif"
    return "Rabi" if m in (11, 12, 1, 2) else "Zaid"


def soil_score(soil: str, crop: Crop) -> int:
    if soil in crop.soils:
        return 40
    return 18 if any({soil, s} in RELATED for s in crop.soils) else 0


def rain_score(rain: float, lo: int, hi: int) -> float:
    """40 inside the range, falling steadily to 0 as rainfall moves away."""
    gap = max(lo - rain, rain - hi, 0)
    tolerance = max(0.4 * (hi - lo), 150)
    return max(0.0, 40 * (1 - gap / tolerance))


def recommend(soil: str, season: str, rain_mm: float, water_label: str,
              top_n: int = 3, crops: Optional[list[Crop]] = None) -> list[Recommendation]:
    avail = WATER[water_label]
    ranked: list[tuple[tuple, Recommendation]] = []
    for c in (CROPS if crops is None else crops):
        if season not in c.seasons or c.water_need > avail:  # hard filters
            continue
        reasons: list[str] = []
        warns: list[str] = []
        s = soil_score(soil, c)
        if s == 40:
            reasons.append(f"suits {soil} soil")
        else:
            warns.append(f"{soil} soil is " + ("only a partial match" if s else "not ideal"))
        r = rain_score(rain_mm, c.rain_min, c.rain_max)
        span = f"({c.rain_min}-{c.rain_max} mm)"
        if r == 40:
            reasons.append(f"rainfall in ideal range {span}")
        else:
            level = "low" if rain_mm < c.rain_min else "high"
            warns.append(f"rainfall {'too' if r == 0 else 'slightly'} {level} {span}")
        water = 10 if c.water_need == avail else 6
        if c.water_need < avail:
            reasons.append("needs less water than you have")
        bonus = 10 if c.low_input and (rain_mm < 600 or avail == 1) else 0
        if bonus:
            reasons.append("low-cost, drought-tolerant")
        score = round(s + r + water + bonus)
        if score < 50:
            warns.append("weak match: check with an expert before advising")
        # Tie-breaker: score, soil, rainfall nearest the middle of the range,
        # less water needed, low-input, then name
        off_centre = abs(rain_mm - (c.rain_min + c.rain_max) / 2) / (c.rain_max - c.rain_min)
        key = (-score, -s, off_centre, c.water_need, not c.low_input, c.name)
        ranked.append((key, Recommendation(crop=c.name, score=score, reasons=reasons,
                                           warnings=warns, tip=c.tip, low_input=c.low_input)))
    ranked.sort(key=lambda item: item[0])
    return [rec for _, rec in ranked[:top_n]]


def to_text(soil: str, season: str, rain: str, water: str,
            recs: list[Recommendation]) -> str:
    """WhatsApp-friendly summary (*text* shows as bold)."""
    lines = ["*CROP ADVISOR*", f"Soil: {soil}", f"Season: {season}",
             f"Rainfall: {rain}", f"Water: {water}", ""]
    if not recs:
        lines.append("No suitable crop found for these conditions.")
    for i, rec in enumerate(recs, 1):
        lines.append(f"*{i}. {rec['crop']}* (score {rec['score']}/100)")
        if rec["reasons"]:
            lines.append("Why: " + "; ".join(rec["reasons"]))
        if rec["warnings"]:
            lines.append("Caution: " + "; ".join(rec["warnings"]))
        lines += ["Tip: " + rec["tip"], ""]
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def to_pdf(text: str) -> bytes:
    """Platypus wraps long lines and adds pages automatically."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    story = []
    for line in text.split("\n"):
        if not line:
            story.append(Spacer(1, 10))
            continue
        heading = line.startswith("*")
        clean = line.replace("*", "") if heading else line
        story.append(Paragraph(escape(clean), styles["Heading3" if heading else "BodyText"]))
    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4).build(story)
    return buf.getvalue()
