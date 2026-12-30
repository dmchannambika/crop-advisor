# Crop Advisor

A rule-based tool that helps field workers suggest crops to smallholder farmers
from soil, season, rainfall and water.

**Important:** crop ranges are general guidelines. They need validation by a local
agriculture officer or Krishi Vigyan Kendra (KVK).

## Run locally (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    pytest
    streamlit run app.py

## Scoring
Season and water are hard filters. Soil: 40 (18 for a similar soil). Rainfall: 40,
falling steadily outside the range. Water: 10 if the need equals what is available,
otherwise 6. Low-input bonus: 10 if rainfall is under 600 mm or the field is rain-fed.
Ties: better soil, rainfall nearer the middle of the range, less water, low-input, name.

## Edit the crop table
Edit `CROPS` in `crop_engine.py`. Fields in order: name, seasons, soils, minimum and
maximum annual rainfall (mm), water need (1-3), low-input (True/False), tip.
Spell soils and seasons exactly as in `SOILS` and `SEASONS`, then run `pytest`.

## Deploy free on Streamlit Community Cloud
1. Push these files to a GitHub repository.
2. Sign in at share.streamlit.io with GitHub.
3. Create an app, choose the repository and branch, and set the main file to `app.py`.
4. Deploy. Later pushes update the app.

## Known limits
- Annual rainfall is a rough measure, especially for irrigated and Rabi crops.
- Paddy is always excluded on rain-fed land, although rain-fed paddy is grown in parts of India.

## Roadmap
Crop rotation tips, Hindi plus one regional language (the PDF will need a suitable
font), and region-specific crop data.
