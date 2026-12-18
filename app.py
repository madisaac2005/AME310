# ============================================================
# PNEUMATIC SATELLITE DEPLOYMENT SIMULATOR
# Thermodynamics | Dynamics | Aerospace Engineering
# ============================================================


import streamlit as st
import plotly.graph_objects as go

from plotly.subplots import make_subplots


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

APP_TITLE = "Aero Actuation & TD Lab | AME 310"

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🛰️",
    layout="wide"
)

BLUE = "#38BDF8"
GREEN = "#34D399"
ORANGE = "#F59E0B"
RED = "#EF4444"
GRAY = "#CFDAEA"
NAVY = "#0F172A"

st.markdown("""
<style>
    .block-container {
        padding-top: 3.5rem;
        padding-bottom: 2rem;
        max-width: 2100px;
        padding-inline: clamp(16px, 2.7vw, 64px);
    }
    [data-testid="stVerticalBlock"] {gap:.7rem}
    [data-testid="stSlider"] {padding-bottom:0}
    button:focus-visible {outline:3px solid #8ceaff!important;outline-offset:2px}
    @keyframes qualify {from{opacity:.55;transform:translateY(5px)}to{opacity:1;transform:none}}
    @media(prefers-reduced-motion:no-preference){
        [data-testid="stAlert"]{animation:qualify .34s ease-out}
    }
    @media(max-width:1000px){
        [data-testid="stColumn"]{min-width:0}
    
    }
    [data-testid="stMetric"] {
        background: #162642;
        border: 1px solid #28496C;
        border-top: 2px solid #38BDF8;
        padding: 15px;
        border-radius: 10px;
    }
    [data-testid="stCaptionContainer"] p {
        color: #DDE7F6;
    }
    h1, h2, h3 {
        letter-spacing: -0.5px;
    }
</style>
""", unsafe_allow_html=True)


from physics import BASELINE, GASES, MISSIONS, evaluate_mission, simulate as solve_expansion

simulate = st.cache_data(solve_expansion, show_spinner=False)


# ============================================================
# 6. GRAPH FORMATTING
# ============================================================

def format_figure(fig, height=400):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=NAVY,
        plot_bgcolor=NAVY,
        font=dict(size=12, color="#E2E8F0"),
        height=height,
        margin=dict(l=45, r=25, t=55, b=45),
        hovermode="closest",
        legend=dict(
            orientation="h",
            y=-0.2
        )
    )

    fig.update_xaxes(
        gridcolor="#243247",
        zerolinecolor="#475569"
    )

    fig.update_yaxes(
        gridcolor="#243247",
        zerolinecolor="#475569"
    )

    return fig


def add_curve(fig, x, y, row, col, name,
              xlabel, ylabel, color=BLUE):
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name=name,
            line=dict(color=color, width=2.5),
            showlegend=False
        ),
        row=row,
        col=col
    )

    fig.update_xaxes(
        title_text=xlabel,
        row=row,
        col=col
    )

    fig.update_yaxes(
        title_text=ylabel,
        row=row,
        col=col
    )


def thermodynamic_plots(r):
    fig = make_subplots(
        rows=3, cols=2, vertical_spacing=0.14, horizontal_spacing=0.14,
        subplot_titles=["Pressure vs. time", "Pressure–volume path",
                        "Temperature vs. time", "Temperature vs. travel",
                        "Volume vs. time", "Boundary work vs. travel"],
    )
    time = r["t"]
    pressure = r["P"] / 1000
    volume = r["V"] * 1e6
    travel = r["x"] * 1000
    add_curve(fig, time, pressure, 1, 1, "Pressure", "Time [s]", "Absolute pressure [kPa]")
    add_curve(fig, volume, pressure, 1, 2, "Pressure", "Volume [cm³]", "Absolute pressure [kPa]")
    add_curve(fig, time, r["T"], 2, 1, "Temperature", "Time [s]", "Temperature [K]", ORANGE)
    add_curve(fig, travel, r["T"], 2, 2, "Temperature", "Travel [mm]", "Temperature [K]", ORANGE)
    add_curve(fig, time, volume, 3, 1, "Volume", "Time [s]", "Volume [cm³]", GREEN)
    add_curve(fig, travel, r["Wb"], 3, 2, "Work", "Travel [mm]", "Boundary work [J]", GRAY)
    fig.update_xaxes(matches="x", row=2, col=1)
    fig.update_xaxes(matches="x", row=3, col=1)
    if len(time) == 1:
        fig.update_traces(mode="markers")
    return format_figure(fig, 900)


def mechanical_plots(r):
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=[
            "Piston displacement",
            "Deployment velocity",
            "Pneumatic and resisting forces",
            "Mechanical energy"
        ],
        vertical_spacing=0.18
    )

    add_curve(
        fig, r["t"], r["x"]*1000,
        1, 1, "Displacement",
        "Time [s]", "Displacement [mm]"
    )

    fig.add_hline(
        y=r["stroke"]*1000,
        line_dash="dash",
        line_color=GREEN,
        row=1,
        col=1
    )

    add_curve(
        fig, r["t"], r["v"],
        1, 2, "Velocity",
        "Time [s]", "Velocity [m/s]",
        ORANGE
    )

    for y, name, color in [
        (r["Fgas"], "Pneumatic force", BLUE),
        (r["Fres"], "Resistance", RED)
    ]:
        fig.add_trace(
            go.Scatter(
                x=r["x"]*1000,
                y=y,
                mode="lines",
                name=name,
                line=dict(color=color, width=2)
            ),
            row=2,
            col=1
        )

    fig.update_xaxes(
        title_text="Displacement [mm]",
        row=2, col=1
    )

    fig.update_yaxes(
        title_text="Force [N]",
        row=2, col=1
    )

    for y, name, color in [
        (r["Wload"], "Useful work", GREEN),
        (r["KE"], "Kinetic energy", BLUE),
        (r["Wd"] + r["Wfriction"], "Dissipation", ORANGE)
    ]:
        fig.add_trace(
            go.Scatter(
                x=r["t"],
                y=y,
                mode="lines",
                name=name,
                line=dict(color=color, width=2)
            ),
            row=2,
            col=2
        )

    fig.update_xaxes(
        title_text="Time [s]",
        row=2, col=2
    )

    fig.update_yaxes(
        title_text="Energy [J]",
        row=2, col=2
    )

    return format_figure(fig, 690)


from home import home, STATIONS

if st.session_state.setdefault("station","Home")=="Home":
    st.session_state.pop("station_nav",None)
    home(APP_TITLE)
    st.stop()

# Refresh older modules retained by a running Streamlit Cloud instance.
from importlib import reload
import mission_control

if "regForm" not in getattr(mission_control, "TEMPLATE", ""):
    # A warm worker can retain the previous interlock signature and SVG adapter.
    import physics, station_view
    reload(physics)
    reload(station_view)
    reload(mission_control)
from mission_control import console

import workstations

if not hasattr(workstations, "free_controls"):
    reload(workstations)
from workstations import laboratory, review

brand, navigation = st.columns([1, 1],vertical_alignment="center")
with brand:
    st.subheader(APP_TITLE)
def change_station():
    st.session_state.station=st.session_state.station_nav

with navigation:
    station = st.segmented_control("Workstation", STATIONS,
                                   label_visibility="collapsed", default=st.session_state.station,
                                   selection_mode="single", required=True, key="station_nav",on_change=change_station)
if station == "Mission Control":
    console(MISSIONS, BASELINE, GASES, simulate, evaluate_mission, thermodynamic_plots)
    st.caption("AME 310   /   Educational simulation   ·   Hypothetical mission limits")
    st.stop()
if station == "Laboratory":
    laboratory(MISSIONS, BASELINE,GASES,simulate,thermodynamic_plots,mechanical_plots)
    st.stop()
else:
    review(MISSIONS,BASELINE,GASES,simulate,evaluate_mission)
