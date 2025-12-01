
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(layout="wide", page_title="Sales Digital Twin — v6")

st.title("Sales Digital Twin — Incremental Bookings (Segment)")

df = pd.read_csv("data.csv")
segments = sorted(df["segment"].unique())

seg_select = st.sidebar.multiselect(
    "Select Segment(s)",
    ["Select All"] + segments,
    default=segments[:1]
)
selected_segments = segments if "Select All" in seg_select else (seg_select if seg_select else segments[:1])
df_sel = df[df["segment"].isin(selected_segments)].reset_index(drop=True)

baseline_bookings = df_sel["booking_k"].sum()
baseline_marketing = df_sel["marketing"].mean()
baseline_discount = df_sel["discount"].mean()
baseline_deal = df_sel["deal_size"].mean()
baseline_AMs = int(df_sel["has_AM"].sum())
baseline_SEs = 5

# Aggressive discount uplift (Option C)
sens = {
 "ENT":{"AM":0.08,"MKT":0.01,"DISC":0.02},
 "PS":{"AM":0.04,"MKT":0.003,"DISC":0.01},
 "COM":{"AM":0.05,"MKT":0.008,"DISC":0.024},
 "SMB":{"AM":0.02,"MKT":0.015,"DISC":0.02}
}

def eff_s(df_s):
    totals = df_s.groupby("segment")["booking_k"].sum()
    t = totals.sum() or 1
    out = {"AM":0,"MKT":0,"DISC":0}
    for s in df_s["segment"].unique():
        w = totals.get(s,0)/t
        spec = sens.get(s, {"AM":0.04,"MKT":0.005,"DISC":0.01})
        for k in out:
            out[k] += spec[k] * w
    return out

eff = eff_s(df_sel)
AM_sens, MKT_sens, DISC_sens = eff["AM"], eff["MKT"], eff["DISC"]

def helptext(t):
    st.sidebar.markdown(
        f"<span style='font-size:10px; color:#777; margin-top:-10px;'>{t}</span>",
        unsafe_allow_html=True
    )

st.sidebar.header("Scenario Levers")
new_AMs = st.sidebar.number_input("Total AMs", 0, 500, baseline_AMs); helptext("Impact per AM doubled.")
new_marketing = st.sidebar.slider("Avg Marketing ($K)", 0.0, 20000.0, float(baseline_marketing)); helptext("Marketing elasticity uplift.")
new_discount = st.sidebar.slider("Avg Discount (%)", 0.0, 80.0, float(baseline_discount)); helptext("Higher discount increases win rates.")
new_deal = st.sidebar.slider("Avg Deal Size ($K)", 1.0, 5000.0, float(baseline_deal)); helptext("Deal size linear impact.")
new_SEs = st.sidebar.slider("SE Count", 0, 100, baseline_SEs); helptext("Each SE adds ~1% uplift.")

AM_impact = (new_AMs - baseline_AMs) * AM_sens * baseline_bookings
MKT_impact = (((new_marketing / baseline_marketing) - 1) if baseline_marketing > 0 else 0) * MKT_sens * baseline_bookings
DISC_impact = (new_discount - baseline_discount) * DISC_sens * baseline_bookings
deal_impact = (((new_deal / baseline_deal) - 1) if baseline_deal > 0 else 0) * baseline_bookings
SE_impact = (new_SEs - baseline_SEs) * 0.01 * baseline_bookings

scenario = baseline_bookings + AM_impact + MKT_impact + DISC_impact + deal_impact + SE_impact
incremental = scenario - baseline_bookings

c1, c2, c3 = st.columns(3)
c1.metric("Baseline (K USD)", f"{baseline_bookings:,.0f}")
c2.metric("Scenario (K USD)", f"{scenario:,.0f}")
c3.metric("Incremental (K USD)", f"{incremental:,.0f}")

# Smaller chart fonts
plt.rcParams.update({
    "font.size":5,
    "axes.titlesize":5,
    "axes.labelsize":5,
    "xtick.labelsize":4,
    "ytick.labelsize":4
})

fig, ax = plt.subplots(figsize=(3,2))
values = [baseline_bookings, scenario, incremental]
labels = ["Baseline", "Scenario", "Incremental"]

bars = ax.bar(labels, values, color=["#6c757d","#2ca02c","#1f77b4"])
ax.set_ylabel("Bookings (K USD)")
ax.set_title("Impact Chart")

# Value labels above bars
for i, v in enumerate(values):
    ax.text(i, v + max(v*0.01, 50), f"{v:,.0f}", ha='center', fontsize=5)

# Center chart
colA, colB, colC = st.columns([1,2,1])
with colB:
    st.pyplot(fig, use_container_width=False, width=300)

out_df = pd.DataFrame({
    "segments":[", ".join(selected_segments)],
    "baseline_k":[baseline_bookings],
    "scenario_k":[scenario],
    "incremental_k":[incremental]
})
st.download_button("Download CSV", out_df.to_csv(index=False).encode(), file_name="results.csv")
