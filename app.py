import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json

st.set_page_config(
    page_title="Lebanon Rabies Exposure 2023",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #e8eef4;
    color: #1a1a2e;
}
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 2rem 2.5rem; }
.section-header {
    border-left: 4px solid #2c5f8a;
    padding-left: 0.75rem;
    margin: 2rem 0 1rem 0;
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #1a1a2e;
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #d0dce8;
    padding: 1.25rem 1.5rem;
    margin-bottom: 0.5rem;
}
.kpi-label {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6b7280;
    margin-bottom: 0.4rem;
}
.kpi-value {
    font-size: 1.9rem;
    font-weight: 300;
    color: #1a1a2e;
    line-height: 1;
}
.kpi-sub {
    font-size: 0.72rem;
    color: #6b7280;
    margin-top: 0.3rem;
}
.dash-title { font-size: 1.4rem; font-weight: 600; color: #1a1a2e; letter-spacing: -0.01em; }
.dash-subtitle { font-size: 0.82rem; color: #6b7280; margin-top: 0.2rem; }
section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #d0dce8; }
section[data-testid="stSidebar"] .block-container { padding: 1.5rem 1.25rem; }
.divider { border: none; border-top: 1px solid #d0dce8; margin: 1.5rem 0; }
.login-wrap { max-width: 360px; margin: 8rem auto; background: #ffffff; border: 1px solid #d0dce8; padding: 2.5rem; }
.login-title { font-size: 1rem; font-weight: 600; color: #1a1a2e; margin-bottom: 0.3rem; }
.login-sub { font-size: 0.78rem; color: #6b7280; margin-bottom: 1.5rem; }
</style>
""", unsafe_allow_html=True)

# ── Password gate ──────────────────────────────────────────────────────────────
PASSWORD = "rabies2023"
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.markdown("""
    <div class="login-wrap">
        <div class="login-title">Lebanon Rabies Exposure Dashboard</div>
        <div class="login-sub">MSBA382 — Healthcare Analytics &nbsp;|&nbsp; 2023 Data</div>
    </div>
    """, unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        pwd = st.text_input("Password", type="password", label_visibility="collapsed", placeholder="Enter password")
        if st.button("Access Dashboard", use_container_width=True):
            if pwd == PASSWORD:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password.")
    st.stop()

# ── Load data ──────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_excel("lebanon_rabies_2023_master.xlsx")
    df["Incident Date"] = pd.to_datetime(df["Incident Date"], errors="coerce")
    df["Age"] = pd.to_numeric(df["Age"], errors="coerce")
    df.loc[df["Age"] > 100, "Age"] = None
    animal_fixes = {
        'جرز': 'Rat', 'ديب': 'Wolf', 'سعدان': 'Monkey',
        'احتك بمصاب كلب': 'Contact with Rabies Patient',
        'مخالطة شخص مصاب بالكلب': 'Contact with Rabies Patient',
        'Dog (2)': 'Dog',
    }
    df['Animal Type'] = df['Animal Type'].apply(
        lambda x: animal_fixes.get(str(x).strip(), x) if pd.notna(x) else x)
    VALID_WOUND = {'Scratch', 'Bite', 'Bite+Scratch', 'Saliva Contact'}
    df['Wound Type'] = df['Wound Type'].apply(
        lambda x: x if pd.notna(x) and str(x).strip() in VALID_WOUND else None)
    return df

df_raw = load_data()

MONTH_ORDER = ["January","February","March","April","May","June",
               "July","August","September","October","November","December"]
NON_ANIMALS = {"Unknown", "Contact with Rabies Patient"}

# Governorate coordinates (centroids)
GOV_COORDS = {
    "Beirut":         {"lat": 33.8886, "lon": 35.4955, "cases": 0},
    "Mount Lebanon":  {"lat": 33.8100, "lon": 35.6500, "cases": 0},
    "North Lebanon":  {"lat": 34.4000, "lon": 35.8500, "cases": 0},
    "South Lebanon":  {"lat": 33.2700, "lon": 35.2500, "cases": 0},
    "Nabatieh":       {"lat": 33.3800, "lon": 35.4800, "cases": 0},
    "Bekaa":          {"lat": 33.6500, "lon": 36.0000, "cases": 0},
    "Baalbek-Hermel": {"lat": 34.0000, "lon": 36.2000, "cases": 0},
    "Akkar":          {"lat": 34.5600, "lon": 36.1000, "cases": 0},
}

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="font-size:0.7rem;font-weight:600;letter-spacing:0.1em;text-transform:uppercase;color:#6b7280;margin-bottom:1rem;">Filters</div>', unsafe_allow_html=True)
    gov_opts = sorted(df_raw["Governorate"].dropna().unique())
    selected_gov = st.multiselect("Governorate", gov_opts, default=gov_opts)
    animal_opts = sorted([a for a in df_raw["Animal Type"].dropna().unique() if a not in NON_ANIMALS])
    selected_animal = st.multiselect("Animal Type", animal_opts, default=animal_opts)
    gender_opts = sorted(df_raw["Gender"].dropna().unique())
    selected_gender = st.multiselect("Gender", gender_opts, default=gender_opts)
    month_opts = [m for m in MONTH_ORDER if m in df_raw["Month Name"].dropna().unique()]
    selected_months = st.multiselect("Month", month_opts, default=month_opts)
    st.markdown("<hr class='divider'>", unsafe_allow_html=True)
    st.markdown('<div style="font-size:0.68rem;color:#6b7280;">MSBA382 — Healthcare Analytics<br>Lebanon Rabies Exposure 2023</div>', unsafe_allow_html=True)

# ── Apply filters ──────────────────────────────────────────────────────────────
df = df_raw[
    df_raw["Governorate"].isin(selected_gov) &
    (df_raw["Animal Type"].isin(selected_animal) | df_raw["Animal Type"].isin(NON_ANIMALS)) &
    df_raw["Gender"].isin(selected_gender) &
    df_raw["Month Name"].isin(selected_months)
].copy()

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown('<div class="dash-title">Rabies Exposure Surveillance — Lebanon 2023</div>', unsafe_allow_html=True)
st.markdown('<div class="dash-subtitle">Animal bite and rabies post-exposure prophylaxis records across 8 health facilities</div>', unsafe_allow_html=True)
st.markdown("<hr class='divider'>", unsafe_allow_html=True)

# ── KPIs ───────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Overview</div>', unsafe_allow_html=True)
total = len(df)
animal_vc = df[~df["Animal Type"].isin(NON_ANIMALS)]["Animal Type"].value_counts()
top_animal = animal_vc.idxmax() if len(animal_vc) > 0 else "—"
top_animal_pct = round(animal_vc.max() / total * 100, 1) if total > 0 else 0
peak_month = df["Month Name"].value_counts().idxmax() if total > 0 else "—"
peak_month_n = df["Month Name"].value_counts().max() if total > 0 else 0
male_pct = round(df[df["Gender"] == "Male"].shape[0] / total * 100, 1) if total > 0 else 0
female_pct = round(100 - male_pct, 1)

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Total Cases</div><div class="kpi-value">{total:,}</div><div class="kpi-sub">Exposure incidents recorded</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Primary Animal</div><div class="kpi-value">{top_animal}</div><div class="kpi-sub">{top_animal_pct}% of all cases</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Peak Month</div><div class="kpi-value">{peak_month}</div><div class="kpi-sub">{peak_month_n:,} cases recorded</div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-card"><div class="kpi-label">Gender Split</div><div class="kpi-value">{male_pct}% M</div><div class="kpi-sub">{female_pct}% Female</div></div>', unsafe_allow_html=True)

# ── Monthly Trend ──────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Temporal Distribution</div>', unsafe_allow_html=True)
monthly = df.groupby("Month Name").size().reset_index(name="Cases")
monthly["Month Name"] = pd.Categorical(monthly["Month Name"], categories=MONTH_ORDER, ordered=True)
monthly = monthly.sort_values("Month Name")
fig_trend = px.line(monthly, x="Month Name", y="Cases", markers=True, color_discrete_sequence=["#2c5f8a"])
fig_trend.update_traces(line_width=2, marker_size=6)
fig_trend.update_layout(
    plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
    margin=dict(l=20, r=20, t=20, b=20),
    xaxis=dict(title="", gridcolor="#e8eef4", linecolor="#d0dce8"),
    yaxis=dict(title="Cases", gridcolor="#e8eef4", linecolor="#d0dce8"),
    font=dict(family="Inter", size=12, color="#1a1a2e"), height=300,
)
st.plotly_chart(fig_trend, use_container_width=True)

# ── Geographic Map — proper scatter with sized + colored bubbles + labels ──────
st.markdown('<div class="section-header">Geographic Distribution</div>', unsafe_allow_html=True)

geo_counts = df.groupby("Governorate").size().reset_index(name="Cases")
geo_counts["lat"] = geo_counts["Governorate"].map(lambda g: GOV_COORDS.get(g, {}).get("lat"))
geo_counts["lon"] = geo_counts["Governorate"].map(lambda g: GOV_COORDS.get(g, {}).get("lon"))
geo_counts = geo_counts.dropna(subset=["lat", "lon"])
max_cases = geo_counts["Cases"].max()

fig_map = go.Figure()

# Add one trace per governorate for labeled bubbles
for _, row in geo_counts.iterrows():
    intensity = row["Cases"] / max_cases
    # Interpolate between light blue and dark navy
    r = int(222 - intensity * (222 - 13))
    g = int(234 - intensity * (234 - 45))
    b = int(244 - intensity * (244 - 69))
    color = f"rgb({r},{g},{b})"
    fig_map.add_trace(go.Scattermapbox(
        lat=[row["lat"]], lon=[row["lon"]],
        mode="markers+text",
        marker=dict(size=row["Cases"] / max_cases * 55 + 18, color=color, opacity=0.88),
        text=f"{row['Governorate']}<br><b>{row['Cases']:,}</b>",
        textposition="top center",
        textfont=dict(family="Inter", size=11, color="#1a1a2e"),
        hovertemplate=f"<b>{row['Governorate']}</b><br>Cases: {row['Cases']:,}<extra></extra>",
        showlegend=False,
    ))

fig_map.update_layout(
    mapbox=dict(
        style="carto-positron",
        zoom=7.0,
        center={"lat": 33.85, "lon": 35.90},
    ),
    margin=dict(l=0, r=0, t=0, b=0),
    height=460,
    paper_bgcolor="#ffffff",
    font=dict(family="Inter", size=12, color="#1a1a2e"),
)
st.plotly_chart(fig_map, use_container_width=True)

# ── Animal Analysis ────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Animal Profile</div>', unsafe_allow_html=True)
col_a, col_b = st.columns(2)

with col_a:
    animal_counts = df[~df["Animal Type"].isin(NON_ANIMALS)]["Animal Type"].value_counts().reset_index()
    animal_counts.columns = ["Animal Type", "Cases"]
    fig_animal = px.bar(animal_counts, x="Cases", y="Animal Type", orientation="h",
                        color_discrete_sequence=["#2c5f8a"])
    fig_animal.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis=dict(title="Cases", gridcolor="#e8eef4", linecolor="#d0dce8"),
        yaxis=dict(title="", categoryorder="total ascending"),
        font=dict(family="Inter", size=12, color="#1a1a2e"), height=320,
        title=dict(text="Cases by Animal Type", font=dict(size=13), x=0),
    )
    st.plotly_chart(fig_animal, use_container_width=True)

with col_b:
    status_counts = df[~df["Animal Status"].isin(["N/A", "Unknown"])]["Animal Status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Cases"]
    fig_status = px.bar(status_counts, x="Status", y="Cases", color_discrete_sequence=["#5c8a6e"])
    fig_status.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis=dict(title="", gridcolor="#e8eef4", linecolor="#d0dce8"),
        yaxis=dict(title="Cases", gridcolor="#e8eef4", linecolor="#d0dce8"),
        font=dict(family="Inter", size=12, color="#1a1a2e"), height=320,
        title=dict(text="Animal Status", font=dict(size=13), x=0),
    )
    st.plotly_chart(fig_status, use_container_width=True)

# ── Demographics & Clinical ────────────────────────────────────────────────────
st.markdown('<div class="section-header">Patient Demographics & Clinical Profile</div>', unsafe_allow_html=True)
col_c, col_d = st.columns(2)

with col_c:
    age_df = df["Age"].dropna()
    fig_age = px.histogram(age_df, x=age_df, nbins=18, color_discrete_sequence=["#2c5f8a"])
    fig_age.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis=dict(title="Age (years)", gridcolor="#e8eef4", linecolor="#d0dce8"),
        yaxis=dict(title="Cases", gridcolor="#e8eef4", linecolor="#d0dce8"),
        font=dict(family="Inter", size=12, color="#1a1a2e"),
        height=320, showlegend=False, bargap=0.05,
        title=dict(text="Age Distribution", font=dict(size=13), x=0),
    )
    st.plotly_chart(fig_age, use_container_width=True)

with col_d:
    wound_counts = df["Wound Type"].dropna().value_counts().reset_index()
    wound_counts.columns = ["Wound Type", "Cases"]
    fig_wound = px.bar(wound_counts, x="Wound Type", y="Cases", color_discrete_sequence=["#8a5c2c"])
    fig_wound.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis=dict(title="", gridcolor="#e8eef4", linecolor="#d0dce8"),
        yaxis=dict(title="Cases", gridcolor="#e8eef4", linecolor="#d0dce8"),
        font=dict(family="Inter", size=12, color="#1a1a2e"), height=320,
        title=dict(text="Wound Type", font=dict(size=13), x=0),
    )
    st.plotly_chart(fig_wound, use_container_width=True)

# ── Footer ─────────────────────────────────────────────────────────────────────
st.markdown("<hr class='divider'>", unsafe_allow_html=True)
st.markdown("""
<div style="font-size:0.72rem;color:#6b7280;text-align:center;padding-bottom:1rem;">
    MSBA382 — Healthcare Analytics &nbsp;|&nbsp; Lebanon Rabies Exposure Surveillance 2023 &nbsp;|&nbsp;
    Data sourced from 8 government health facilities across Lebanon
</div>
""", unsafe_allow_html=True)
