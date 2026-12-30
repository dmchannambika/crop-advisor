"""Streamlit interface for Crop Advisor."""
import streamlit as st

from crop_engine import (DISCLAIMER, RAIN_GUIDE, SEASONS, SOILS, WATER,
                         detect_season, recommend, to_pdf, to_text)

st.set_page_config(page_title="Crop Advisor", page_icon="🌾")
st.title("🌾 Crop Advisor")
st.caption("For extension workers and NGOs advising smallholder farmers")

soil = st.selectbox("Soil type", SOILS)
season = st.selectbox("Season (picked from today's date, change if needed)",
                      SEASONS, index=SEASONS.index(detect_season()))
mode = st.radio("How do you know the rainfall?", ["Low / Medium / High", "mm per year"],
                horizontal=True)
if mode == "mm per year":
    rain = int(st.number_input("Yearly rainfall (mm)", 0, 12000, 800, 50))
    rain_label = f"{rain} mm a year"
else:
    rain_label = st.selectbox("Rainfall level", list(RAIN_GUIDE))
    rain = RAIN_GUIDE[rain_label]
water = st.selectbox("Water available", list(WATER))

# Remember the request, so results stay on screen after a download click
request = (soil, season, rain, rain_label, water)
if st.button("Recommend crops", type="primary", use_container_width=True):
    st.session_state["request"] = request

if st.session_state.get("request") == request:
    recs = recommend(soil, season, rain, water)
    if not recs:
        st.warning("No suitable crop found. Check the season and water choices.")
    for i, r in enumerate(recs, 1):
        st.subheader(f"{i}. {r['crop']}: {r['score']}/100" + (" 🌱 low-cost" if r["low_input"] else ""))
        if r["reasons"]:
            st.write("**Why:** " + "; ".join(r["reasons"]))
        if r["warnings"]:
            st.warning("**Caution:** " + "; ".join(r["warnings"]))
        st.info("**Tip:** " + r["tip"])
    text = to_text(soil, season, rain_label, water, recs)
    st.download_button("Download PDF", to_pdf(text), "crop_advice.pdf", "application/pdf")
    st.download_button("Download text", text, "crop_advice.txt")
    with st.expander("Copy for WhatsApp (tap the copy icon)"):
        st.code(text, language=None, wrap_lines=True)

st.caption(DISCLAIMER)
