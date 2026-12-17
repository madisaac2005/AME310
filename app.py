# ============================================================
# PNEUMATIC SATELLITE DEPLOYMENT SIMULATOR
# Thermodynamics | Dynamics | Aerospace Engineering
# ============================================================


import streamlit as st
import numpy as np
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


# ============================================================
# 2. WORKING GAS PROPERTIES
# ============================================================

# Approximate constant ideal-gas properties near room temperature.
# R: specific gas constant [J/(kg K)]
# gamma: specific heat ratio

GASES = {
    "Nitrogen (N2)": {
        "R": 296.8,
        "gamma": 1.40,
        "description": "Baseline inert gas for pneumatic actuation."
    },
    "Helium (He)": {
        "R": 2077.0,
        "gamma": 5.0 / 3.0,
        "description": "Low-mass gas used in aerospace pressurization."
    },
    "Air": {
        "R": 287.0,
        "gamma": 1.40,
        "description": "Conventional pneumatic and ground-test working gas."
    }
}


# ============================================================
# 3. MISSION DEFINITIONS
# ============================================================

# All mission requirements are hypothetical educational values.
# They are not actual spacecraft specifications.

MISSIONS = {
    "01 | Communication Antenna": {
        "kind": "antenna",
        "pressure_band_kpa": (110, 130),
        "level": "Introductory",
        "description": (
            "Extend a lightweight communications antenna. "
            "The actuator must overcome deployment resistance "
            "while remaining within its allocated gas volume."
        ),
        "mass": 0.5,
        "stroke": 50,
        "load": 3.0,
        "pmax": 500,
        "vmax": 100,
        "speedmax": 1.0,
        "peakmax": 1.5,
        "timemax": 5.0,
        "reference": {
            "pressure": 180,
            "diameter": 18,
            "volume": 40,
            "damping": 40.0
        }
    },

    "02 | Solar Array": {
        "kind": "solar",
        "pressure_band_kpa": (80, 100),
        "level": "Intermediate",
        "description": (
            "Deploy a delicate solar array. Excessive velocity "
            "may create damaging end-of-stroke loads, so the "
            "energy release must be controlled."
        ),
        "mass": 1.5,
        "stroke": 100,
        "load": 5.0,
        "pmax": 400,
        "vmax": 80,
        "speedmax": 0.5,
        "peakmax": 1.0,
        "timemax": 4.0,
        "reference": {
            "pressure": 200,
            "diameter": 22,
            "volume": 50,
            "damping": 80.0
        }
    },

    "03 | Scientific Instrument Boom": {
        "kind": "boom",
        "pressure_band_kpa": (50, 70),
        "level": "Advanced",
        "description": (
            "Extend a long scientific instrument boom using "
            "limited gas storage. Balance pressure retention, "
            "mechanical resistance, deployment time and velocity."
        ),
        "mass": 2.0,
        "stroke": 180,
        "load": 8.0,
        "pmax": 350,
        "vmax": 60,
        "speedmax": 0.3,
        "peakmax": 0.8,
        "timemax": 3.0,
        "reference": {
            "pressure": 220,
            "diameter": 25,
            "volume": 55,
            "damping": 100.0
        }
    }
}


# ============================================================
# 4. BASELINE DESIGN AND GUIDED EXPERIMENTS
# ============================================================

BASELINE = {
    "pressure": 250,
    "temperature": 300,
    "volume": 40,
    "diameter": 25,
    "stroke": 100,
    "mass": 1.5,
    "friction": 2.0,
    "load": 5.0,
    "damping": 12.0,
    "external": 0.0,
    "gas": "Nitrogen (N2)",
    "process": "Isentropic",
    "poly_fraction": 50
}

def process_exponent(cfg):
    gamma = GASES[cfg["gas"]]["gamma"]

    if cfg["process"] == "Isothermal":
        return 1.0

    if cfg["process"] == "Isentropic":
        return gamma

    fraction = cfg["poly_fraction"] / 100.0

    return 1.0 + fraction * (gamma - 1.0)


@st.cache_data(show_spinner=False)
def simulate(cfg, refinement=1):
    # Convert all inputs into SI units.

    P0 = cfg["pressure"] * 1000.0
    T0 = float(cfg["temperature"])
    V0 = cfg["volume"] * 1e-6

    D = cfg["diameter"] * 1e-3
    L = cfg["stroke"] * 1e-3

    m = cfg["mass"]
    Ff = cfg["friction"]
    FL = cfg["load"]
    c = cfg["damping"]
    Pext = cfg["external"] * 1000.0

    A = np.pi * D**2 / 4.0

    R = GASES[cfg["gas"]]["R"]
    gamma = GASES[cfg["gas"]]["gamma"]
    cv = R / (gamma - 1.0)

    n = process_exponent(cfg)

    # Ideal gas law.

    mg = P0 * V0 / (R * T0)

    # Thermodynamic state at displacement x.

    def pressure(x):
        V = V0 + A * max(x, 0.0)

        return P0 * (V0 / V)**n

    # State vector:
    # y[0] = displacement
    # y[1] = velocity
    # y[2] = accumulated damping energy

    def derivatives(y):
        x, v, Ed = y

        Fgas = (pressure(x) - Pext) * A

        acceleration = (
            Fgas - FL - Ff - c * v
        ) / m

        return np.array([
            v,
            acceleration,
            c * v**2
        ])

    # Classical fourth-order Runge-Kutta integration.

    def rk4(y, h):
        k1 = derivatives(y)
        k2 = derivatives(y + h * k1 / 2.0)
        k3 = derivatives(y + h * k2 / 2.0)
        k4 = derivatives(y + h * k3)

        return y + h * (
            k1 + 2*k2 + 2*k3 + k4
        ) / 6.0

    # Locate events inside a numerical time step.

    def event_time(y, h, condition):
        lower = 0.0
        upper = h

        for _ in range(30):
            middle = (lower + upper) / 2.0
            trial = rk4(y, middle)

            if condition(trial):
                upper = middle
            else:
                lower = middle

        return upper

    # Smaller step size for strongly damped systems.

    dt = min(
        0.002,
        0.25 * m / max(c, 1e-9)
    ) / refinement

    tmax = 8.0

    y = np.array([0.0, 0.0, 0.0])

    times = [0.0]
    states = [y.copy()]

    initial_force = (P0 - Pext) * A
    initial_margin = initial_force - FL - Ff

    t = 0.0
    status = "Time limit reached"

    # The model assumes forward-only deployment.
    # Static friction threshold equals the specified friction force.

    if initial_margin <= 0:
        status = "Failed to start"

    else:
        while t < tmax:
            h = min(dt, tmax - t)

            trial = rk4(y, h)
            stop = None

            # Detect a zero-velocity event.

            if trial[1] <= 0:
                h = event_time(
                    y, h,
                    lambda z: z[1] <= 0
                )

                trial = rk4(y, h)
                stop = "Stalled"

            # Detect full deployment.

            if trial[0] >= L:
                h = event_time(
                    y, h,
                    lambda z: z[0] >= L
                )

                trial = rk4(y, h)
                trial[0] = L
                stop = "Completed"

            elif stop == "Stalled":
                trial[1] = 0.0

            y = trial
            t += h

            times.append(t)
            states.append(y.copy())

            if stop is not None:
                status = stop
                break

    # Convert simulation results into arrays.

    t = np.array(times)
    states = np.array(states)

    x = states[:, 0]
    v = np.maximum(states[:, 1], 0.0)
    Wd = states[:, 2]

    # Thermodynamic results.

    V = V0 + A*x

    P = P0 * (V0/V)**n

    T = T0 * (V0/V)**(n - 1.0)

    # Analytical boundary work.
    # Separate equation for isothermal expansion.

    if abs(n - 1.0) < 1e-10:
        Wb = P0 * V0 * np.log(V/V0)

    else:
        Wb = (P*V - P0*V0) / (1.0 - n)

    Wb = np.maximum(Wb, 0.0)

    dU = mg * cv * (T - T0)

    # First law: Q - W = delta U

    Q = dU + Wb

    # Mechanical results.

    Fgas = (P - Pext) * A

    Fres = FL + Ff + c*v

    Fnet = Fgas - Fres

    Wext = Pext * A*x

    Wload = FL*x

    Wfriction = Ff*x

    KE = 0.5*m*v**2

    # Mechanical energy conservation.

    accounted = (
        Wext + Wload + Wfriction + Wd + KE
    )

    residual = Wb - accounted

    if Wb[-1] > 1e-9:
        efficiency = 100.0 * Wload[-1] / Wb[-1]

        balance_error = (
            100.0 * abs(residual[-1]) / Wb[-1]
        )

    else:
        efficiency = None
        balance_error = None

    return {
        "t": t,
        "x": x,
        "v": v,
        "V": V,
        "P": P,
        "T": T,
        "Wb": Wb,
        "dU": dU,
        "Q": Q,
        "Fgas": Fgas,
        "Fres": Fres,
        "Fnet": Fnet,
        "Wext": Wext,
        "Wload": Wload,
        "Wfriction": Wfriction,
        "Wd": Wd,
        "KE": KE,
        "residual": residual,
        "efficiency": efficiency,
        "balance_error": balance_error,
        "status": status,
        "gas_mass": mg,
        "area": A,
        "n": n,
        "gamma": gamma,
        "stroke": L,
        "initial_margin": initial_margin,
        "peak_velocity": float(np.max(v)),
        "progress": min(100.0, 100.0*x[-1]/L),
        "dt": dt
    }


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


# ============================================================
# 7. REQUIREMENT CHECKS
# ============================================================

def evaluate_mission(cfg, r, mission):
    completed = r["status"] == "Completed"
    travel_mm = r["x"][-1] * 1000

    # Positive margin means the design meets the requirement.
    def check(name, actual, limit, unit, *, minimum=False, digits=3):
        target = f"{limit:g} {unit}"
        if actual is None:
            return name, False, "Unavailable", target, "—"

        margin = actual - limit if minimum else limit - actual
        passed = margin >= -1e-9
        if abs(margin) < 1e-9:
            margin = 0.0
        return (
            name, passed, f"{actual:.{digits}f} {unit}", target,
            f"{margin:+.{digits}f} {unit}"
        )

    return [
        check("Minimum travel", travel_mm, mission["stroke"], "mm",
              minimum=True, digits=2),
        check("Minimum moving mass", cfg["mass"], mission["mass"], "kg",
              minimum=True, digits=2),
        check("Minimum load resistance", cfg["load"], mission["load"], "N",
              minimum=True, digits=2),
        check("Maximum initial pressure", cfg["pressure"], mission["pmax"], "kPa",
              digits=0),
        check("Maximum initial gas volume", cfg["volume"], mission["vmax"], "cm³",
              digits=0),
        check("Maximum terminal velocity", r["v"][-1] if completed else None,
              mission["speedmax"], "m/s"),
        check("Maximum peak velocity", r["peak_velocity"], mission["peakmax"], "m/s"),
        check("Maximum deployment time", r["t"][-1] if completed else None,
              mission["timemax"], "s"),
    ]


from home import home, STATIONS

if st.session_state.setdefault("station","Home")=="Home":
    st.session_state.pop("station_nav",None)
    home(APP_TITLE)
    st.stop()

# Cloud may retain the previous imported modules after a branch update.
# Refresh only when the loaded module predates this UI protocol.
from importlib import reload
import mission_control
if getattr(mission_control, "PLAYER_VERSION", 0) < 3:
    reload(mission_control)
from mission_control import console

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
import workstations
if not hasattr(workstations, "pressure_load"):
    reload(workstations)
if station == "Laboratory":
    from workstations import laboratory
    laboratory(BASELINE,GASES,simulate,thermodynamic_plots,mechanical_plots)
    st.stop()
else:
    from workstations import review
    review(MISSIONS,BASELINE,GASES,simulate,evaluate_mission)
