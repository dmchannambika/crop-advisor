from datetime import date

import pytest

from crop_engine import (CROPS, SEASONS, SOILS, WATER, Crop, detect_season,
                         rain_score, recommend, soil_score, to_pdf)

RAINFED, LIMITED, CANAL = list(WATER)
WHEAT = next(c for c in CROPS if c.name == "Wheat")


@pytest.mark.parametrize("month,season", [(2, "Rabi"), (3, "Zaid"), (5, "Zaid"),
                                          (6, "Kharif"), (10, "Kharif"), (11, "Rabi")])
def test_detect_season(month, season):
    assert detect_season(date(2026, month, 15)) == season


@pytest.mark.parametrize("season", SEASONS)
def test_season_filter(season):
    allowed = {c.name for c in CROPS if season in c.seasons}
    assert {r["crop"] for r in recommend("Alluvial", season, 800, CANAL, 99)} <= allowed


@pytest.mark.parametrize("soil", SOILS)
@pytest.mark.parametrize("rain", [450, 1200, 2500])
def test_no_paddy_on_rainfed(soil, rain):
    assert "Rice (Paddy)" not in [r["crop"] for r in recommend(soil, "Kharif", rain, RAINFED, 99)]


def test_soil_score():
    assert soil_score("Alluvial", WHEAT) == 40
    assert soil_score("Sandy", WHEAT) == 18   # related to Alluvial
    assert soil_score("Laterite", WHEAT) == 0


def test_rain_score():
    assert rain_score(450, 450, 900) == rain_score(900, 450, 900) == 40
    assert 39 < rain_score(449, 450, 900) < 40
    assert rain_score(360, 450, 900) == pytest.approx(20)
    assert rain_score(100, 450, 900) == 0


def test_low_input_bonus():
    crop = [Crop("A", ["Kharif"], ["Red"], 300, 900, 1, True, "")]
    assert recommend("Red", "Kharif", 800, CANAL, crops=crop)[0]["score"] == 86
    assert recommend("Red", "Kharif", 500, CANAL, crops=crop)[0]["score"] == 96
    assert recommend("Red", "Kharif", 800, RAINFED, crops=crop)[0]["score"] == 100


def test_tie_breaker_prefers_centre_of_range():
    crops = [Crop("A", ["Rabi"], ["Red"], 400, 1400, 1, False, ""),
             Crop("B", ["Rabi"], ["Red"], 400, 800, 1, False, "")]
    result = recommend("Red", "Rabi", 600, RAINFED, crops=crops)
    assert [r["crop"] for r in result] == ["B", "A"]


def test_no_result():
    rice = [c for c in CROPS if c.name == "Rice (Paddy)"]
    assert recommend("Clay", "Kharif", 1200, RAINFED, crops=rice) == []


def test_long_pdf():
    pdf = to_pdf("\n".join(["long line & <text> " * 30] * 80))
    assert pdf.startswith(b"%PDF")
