# ============================================================
# PNEUMATIC SATELLITE DEPLOYMENT SIMULATOR
# Thermodynamics | Dynamics | Aerospace Engineering
# ============================================================

import hashlib
import json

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
        padding-top: 3.7rem;
        padding-bottom: 2rem;
        max-width: 1440px;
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
    .st-key-investigation_picker [role="radiogroup"] {
        gap: .5rem;
        flex-wrap: wrap;
    }
    .st-key-investigation_picker [role="radiogroup"] label {
        margin: 0;
        padding: .55rem .85rem;
        background: #162642;
        border: 1px solid #506783;
        border-radius: .5rem;
    }
    .st-key-investigation_picker [role="radiogroup"] label:has(input:checked) {
        border-color: #56ccff;
        background: #193a54;
    }
    .st-key-investigation_picker [role="radiogroup"] label p {
        font-size: 1.05rem;
        font-weight: 600;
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

EXPERIMENTS = {
    "Free exploration": {
        "question": "How do thermodynamics and mechanics interact?",
        "instructions": (
            "Adjust any design parameter and observe the resulting "
            "thermodynamic and mechanical behavior."
        ),
        "lesson": (
            "A successful engineering design balances available "
            "energy, geometry, resistance and mission constraints."
        ),
        "defaults": {}
    },

    "01 | Initial pressure": {
        "question": "Does higher pressure always improve a design?",
        "instructions": (
            "Compare initial pressures of 100, 250 and 500 kPa "
            "while holding the other parameters constant."
        ),
        "lesson": (
            "Higher pressure increases initial force and available "
            "work. However, it can also increase deployment velocity "
            "and structural loading."
        ),
        "defaults": {}
    },

    "02 | Piston geometry": {
        "question": "Is a larger piston always better?",
        "instructions": (
            "Compare piston diameters of 15, 30 and 50 mm. "
            "Keep initial pressure and gas volume constant."
        ),
        "lesson": (
            "A larger piston initially produces greater force, "
            "but also increases gas volume more rapidly during "
            "extension. Final force does not necessarily increase."
        ),
        "defaults": {
            "pressure": 300,
            "volume": 30,
            "load": 3.0,
            "damping": 5.0
        }
    },

    "03 | Expansion processes": {
        "question": "Why does the gas become colder during expansion?",
        "instructions": (
            "Keep the starting design fixed. Run isothermal and isentropic expansion. "
            "Pause each run at the same chamber volume (or the nearest available frame). "
            "Which gas has the higher pressure? Compare the temperature readouts. "
            "Repeat with polytropic expansion and compare the three paths."
        ),
        "lesson": (
            "Isothermal expansion requires heat input to maintain "
            "constant temperature. Isentropic expansion produces "
            "work through a reduction in internal energy."
        ),
        "defaults": {
            "pressure": 300,
            "volume": 40
        }
    },

    "04 | Friction and stalling": {
        "question": "Can mechanical resistance prevent deployment?",
        "instructions": (
            "Gradually increase friction and useful load resistance. "
            "Determine when the piston fails to start or stalls."
        ),
        "lesson": (
            "Positive initial pneumatic force is not sufficient "
            "to guarantee full deployment. Pressure decreases "
            "during expansion, reducing the available driving force."
        ),
        "defaults": {
            "pressure": 120,
            "diameter": 20,
            "volume": 25,
            "damping": 10.0
        }
    },

    "05 | Damping and control": {
        "question": "Does controlled deployment require an energy trade-off?",
        "instructions": (
            "Compare damping coefficients of 0, 30 and 80 N s/m. "
            "Observe peak velocity, deployment duration and energy "
            "dissipation."
        ),
        "lesson": (
            "Damping reduces velocity by dissipating mechanical "
            "energy. Excessive damping can increase deployment "
            "time and cause timing requirements to be violated."
        ),
        "defaults": {
            "pressure": 200,
            "volume": 50,
            "damping": 0.0
        }
    },

    "06 | Working gas": {
        "question": "How does working gas selection influence performance?",
        "instructions": (
            "Compare nitrogen, helium and air at identical initial "
            "pressure, volume and temperature. Repeat the comparison "
            "under isothermal and isentropic conditions."
        ),
        "lesson": (
            "Gas selection affects the required gas mass and "
            "specific heat ratio. For identical initial pressure "
            "and volume, ideal isothermal work is independent "
            "of gas species."
        ),
        "defaults": {
            "pressure": 300,
            "temperature": 300,
            "volume": 50,
            "process": "Isentropic"
        }
    }
}


# ============================================================
# 5. THERMODYNAMIC AND MECHANICAL MODEL
# ============================================================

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
# 7. INTERACTIVE ENGINEERING VISUALIZATION
# ============================================================

def rectangle(x, y, w, h, fill,
              border=GRAY, width=1.5):
    return go.Scatter(
        x=[x, x+w, x+w, x, x],
        y=[y, y, y+h, y+h, y],
        mode="lines",
        fill="toself",
        fillcolor=fill,
        line=dict(color=border, width=width),
        hoverinfo="skip",
        showlegend=False
    )


def line(x, y, color=GRAY, width=2):
    return go.Scatter(
        x=x,
        y=y,
        mode="lines",
        line=dict(color=color, width=width),
        hoverinfo="skip",
        showlegend=False
    )


def label(x, y, text, color="#E2E8F0", size=12):
    return go.Scatter(
        x=[x],
        y=[y],
        mode="text",
        text=[text],
        textfont=dict(color=color, size=size),
        hoverinfo="skip",
        showlegend=False
    )


def actuator_traces(progress, pressure, temperature, diameter_mm, volume_cm3, travel_mm, gas_force, load):
    # Scale the schematic bore height across the 10–60 mm input range.
    bore_height = 1.2 + 1.8 * (diameter_mm - 10) / 50
    center_y = 2.45
    bore_bottom = center_y - bore_height / 2
    wall = 0.2
    p = 2.0 + 3.8*progress

    gas_color = "rgba(56,189,248,0.28)"

    traces = [

        # Cylinder body
        rectangle(
            0.7, bore_bottom - wall, 5.7, bore_height + 2 * wall,
            "#243247"
        ),

        # Interior
        rectangle(
            0.9, bore_bottom, 5.3, bore_height,
            NAVY
        ),

        # Expanding gas
        rectangle(
            0.9, bore_bottom, p-0.9, bore_height,
            gas_color,
            BLUE,
            0.5
        ),

        # Piston rod
        rectangle(
            p, center_y - 0.2, 4.5, 0.4,
            "#CBD5E1"
        ),

        # Piston head
        rectangle(
            p-0.15, bore_bottom, 0.3, bore_height,
            "#94A3B8"
        )
    ]

    # A fixed number of markers spreads through the expanding gas volume.
    grains = np.arange(18)
    traces.append(go.Scatter(
        x=1.0 + ((grains * 17) % 97) / 100 * max(p - 1.2, 0.1),
        y=bore_bottom + 0.15 + ((grains * 31) % 87) / 100 * (bore_height - 0.3),
        mode="markers", marker=dict(size=4, color=BLUE), hoverinfo="skip", showlegend=False,
    ))
    # End caps, rod gland and piston seals distinguish fixed and moving parts.
    for x in (0.64, 6.17):
        traces.append(rectangle(x, bore_bottom - wall - .08, .24,
                                bore_height + 2 * wall + .16, "#526882", "#ACC0D3"))
    traces.extend([
        rectangle(6.17, center_y - .27, .32, .54, "#64788B", "#C6D7DF"),
        rectangle(6.32, center_y - .16, p + 4.5 - 6.32, .32, "#D6E4EF", "#AABBC9"),
        line([p - .08, p - .08, None, p + .08, p + .08],
             [bore_bottom, bore_bottom + bore_height, None, bore_bottom, bore_bottom + bore_height],
             "#243247", 2),
        line([6.8, 10.6], [.95, .95], GRAY, 1),
        line([6.8, 6.8, None, 10.6, 10.6], [.83, 1.08, None, .83, 1.08], GRAY, 1),
        go.Scatter(x=[p + 4.8], y=[1.02], mode="markers", marker=dict(symbol="triangle-down",
                   color=ORANGE, size=8), showlegend=False, hoverinfo="skip"),
    ])

    traces.extend([

        rectangle(p + 4.5, center_y - 0.4, 0.6, 0.8, ORANGE),
        label(3.5, 4.65, f"Piston Ø {diameter_mm:g} mm", GRAY),
        label(3.5, 4.18, f"Gas {abs(gas_force):.1f} N {'→' if gas_force >= 0 else '←'}", BLUE),

        label(8.7, 1.5, f"Travel {travel_mm:.1f} mm", GRAY),
        label(
            (0.9+p)/2,
            0.55,
            "Closed gas chamber",
            BLUE,
            11
        ),

        label(
            6.1, 0.2,
            f"V = {volume_cm3:.1f} cm³   |   P = {pressure:.1f} kPa   |   T = {temperature:.1f} K",
            "#E2E8F0",
            13
        ),

        label(
            8.6, 3.45,
            f"← Load {load:g} N",
            ORANGE,
            12
        )
    ])

    return traces


def panel_face(points, fill, edge):
    """A closed face in the spacecraft illustration."""
    x, y = zip(*(points + [points[0]]))
    return go.Scatter(x=x, y=y, mode="lines", fill="toself", fillcolor=fill,
                      line=dict(color=edge, width=1.5), showlegend=False, hoverinfo="skip")


def satellite_traces(progress, kind):
    # Perspective faces share one spacecraft bus. Component motion illustrates
    # normalized solver displacement; hinge angles are illustrative.
    traces = [
        panel_face([(1.0,1.48),(3.3,1.48),(3.3,3.4),(1.0,3.4)], "#786341", "#DEC38D"),
        panel_face([(1.0,3.4),(1.53,3.8),(3.83,3.8),(3.3,3.4)], "#AD9568", "#E2D2A6"),
        panel_face([(3.3,1.48),(3.83,1.88),(3.83,3.8),(3.3,3.4)], "#4A443C", "#AD9568"),
        rectangle(1.25,1.72,1.82,1.43,"#173750","#A6B9C9"),
        line([1.38,2.94,None,1.38,2.94,None,2.15,2.15],
             [2.18,2.18,None,2.67,2.67,None,1.8,3.06],"#63839C",1),
        rectangle(3.55,2.28,.34,.42,"#B5C9D4","#D3E0E6"),
    ]
    y = 2.48
    if kind == "solar":
        # An oblique projection keeps folded panels visible at zero stroke.
        width = .32 + 2.43 * progress
        tilt = .68 * (1 - progress)
        for i in range(2):
            x = 3.89 + i * width
            z = tilt if i else 0
            rise = tilt if not i else -tilt
            def point(u, v):
                return (x + width*u + .19*v, y + z + rise*u + 1.85*(v-.5))
            traces.append(panel_face([point(0,0), point(1,0), point(1,1), point(0,1)],
                                     "#1D5691" if i else "#24689D", "#8FD6F6"))
            segments = [(point(j/5,0),point(j/5,1)) for j in range(1,5)]
            segments += [(point(0,j/3),point(1,j/3)) for j in range(1,3)]
            xs, ys = [], []
            for start, end in segments:
                xs.extend([start[0],end[0],None]); ys.extend([start[1],end[1],None])
            traces.append(line(xs,ys,"#84B2D1",1))
        title = "Solar array · unfolding wings"
    else:
        end = 4.4 + 4.25 * progress
        for i in range(3):
            segment = (end - 3.83) / 3
            height = .36 - i*.08
            traces.append(rectangle(3.83+i*segment,y-height/2,segment,height,
                                    ["#627B92","#91A7B8","#BDCDD9"][i],"#CDDDE6"))
        if kind == "antenna":
            v = np.linspace(-1,1,19)
            traces.append(line(end + .68*v*v,y + .96*v,"#BFE8FA",4))
            traces.append(line([end+.68,end+1.02,end+.68],[y+.96,y,y-.96],"#72A8C7",1))
            traces.append(rectangle(end+.94,y-.07,.20,.14,ORANGE,ORANGE))
            title = "Communications antenna · extending reflector"
        else:
            traces.extend([rectangle(end,y-.37,.8,.74,"#AB8952","#EDD397"),
                           rectangle(end+.63,y-.21,.34,.42,"#23567B","#9FE4FA")])
            title = "Instrument boom · translating sensor"
    traces.extend([label(5.55,4.55,title,"#DCEBF7",13),
                   label(5.55,.34,f"Deployment: {100*progress:.1f}%",GREEN,13)])
    return traces


def deployment_animation(r, kind, diameter_mm, peak_limit=None, *, load, pressure_band=None):
    # Animation is based on actual integrated states.
    # Playback is slowed for visual clarity.

    count = min(len(r["t"]), 45)

    indices = np.unique(
        np.linspace(
            0, len(r["t"])-1, count
        ).astype(int)
    )

    volume_cm3 = r["V"] * 1e6
    pressure_kpa = r["P"] / 1000

    def frame_traces(i):
        progress = np.clip(
            r["x"][i]/r["stroke"], 0, 1
        )

        left = actuator_traces(
            progress,
            pressure_kpa[i],
            r["T"][i],
            diameter_mm,
            volume_cm3[i], r["x"][i] * 1000, r["Fgas"][i], load
        )

        right = satellite_traces(
            progress,
            kind
        )

        return left, right

    engineering = peak_limit is not None
    specs = [[{}, {}], [{}, {}]] if engineering else [[{}, {"rowspan": 2}], [{}, None]]
    titles = ["Actuator cross-section", "Gas pressure–volume path", "Spacecraft application"]
    if engineering:
        titles.append("Deployment velocity")
    fig = make_subplots(rows=2, cols=2, specs=specs, subplot_titles=titles,
                        horizontal_spacing=0.12, vertical_spacing=0.22)

    left, right = frame_traces(indices[0])
    for trace in left:
        fig.add_trace(trace, row=1, col=1)
    for trace in right:
        fig.add_trace(trace, row=2, col=1)
    schematic_ids = list(range(len(fig.data)))

    def marker(x, y):
        return go.Scatter(x=[x], y=[y], mode="markers",
                          marker=dict(size=12, color="white",
                                      line=dict(color=BLUE, width=2)),
                          hovertemplate="%{x:.3f}, %{y:.3f}<extra></extra>")

    def add_path(x, y, row, xlabel, ylabel):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=BLUE),
                                 hoverinfo="skip"), row=row, col=2)
        fig.add_trace(marker(x[0], y[0]), row=row, col=2)
        fig.update_xaxes(title_text=xlabel, fixedrange=True, row=row, col=2)
        fig.update_yaxes(title_text=ylabel, fixedrange=True, row=row, col=2)
        return len(fig.data) - 1

    pv_id = add_path(volume_cm3, pressure_kpa, 1, "Chamber volume (cm³)",
                     "Absolute pressure (kPa)")
    if pressure_band is not None:
        low, high = pressure_band
        fig.add_hrect(y0=low, y1=high, fillcolor="rgba(52,211,153,0.20)",
                      line=dict(color=GREEN, width=1, dash="dot"), layer="below",
                      annotation_text=f"Final target {low}–{high} kPa",
                      annotation_position="top right", row=1, col=2)
        fig.add_trace(go.Scatter(
            x=[volume_cm3[-1]], y=[pressure_kpa[-1]], mode="markers",
            marker=dict(symbol="diamond-open", size=15, color=ORANGE, line=dict(width=2)),
            hovertemplate="End of run: %{y:.1f} kPa<extra></extra>",
        ), row=1, col=2)
    if engineering:
        velocity_id = add_path(r["t"], r["v"], 2, "Time (s)", "Velocity (m/s)")
        fig.add_hline(y=peak_limit, line_dash="dash", line_color=ORANGE,
                      annotation_text=f"Peak limit {peak_limit:g} m/s",
                      annotation_position="top right", row=2, col=2)
        fig.update_yaxes(range=[0, 1.25 * max(peak_limit, max(r["v"]))],
                         row=2, col=2)

    frames = []
    steps = []

    for i in indices:
        left, right = frame_traces(i)

        name = str(i)

        moving_traces = left + right + [marker(volume_cm3[i], pressure_kpa[i])]
        trace_ids = schematic_ids + [pv_id]
        if engineering:
            moving_traces.append(marker(r["t"][i], r["v"][i]))
            trace_ids.append(velocity_id)

        frames.append(
            go.Frame(
                name=name,
                data=moving_traces,
                traces=trace_ids
            )
        )

        steps.append({
            "label": f'{r["t"][i]:.3f}',
            "method": "animate",
            "args": [
                [name],
                {
                    "mode": "immediate",
                    "frame": {
                        "duration": 0,
                        "redraw": True
                    },
                    "transition": {"duration": 0}
                }
            ]
        })

    fig.frames = frames

    for row in (1, 2):
        fig.update_xaxes(visible=False, range=[0, 11.2], fixedrange=True, row=row, col=1)
        fig.update_yaxes(visible=False, range=[-0.4, 5], fixedrange=True, row=row, col=1)

    format_figure(fig, 700)
    fig.update_layout(
        showlegend=False,
        hovermode="closest",

        updatemenus=[{
            "type": "buttons",
            "direction": "left",
            "x": 0.0,
            "xanchor": "left",
            "y": -0.13,
            "yanchor": "top",
            "showactive": False,
            "bgcolor": "#162642",
            "bordercolor": "#49759F",
            "buttons": [

                {
                    "label": "Play",
                    "method": "animate",
                    "args": [
                        None,
                        {
                            "mode": "immediate",
                            "fromcurrent": True,
                            "frame": {
                                "duration": 100,
                                "redraw": True
                            },
                            "transition": {"duration": 0}
                        }
                    ]
                },

                {
                    "label": "Pause",
                    "method": "animate",
                    "args": [
                        [None],
                        {
                            "mode": "immediate",
                            "frame": {"duration": 0},
                            "transition": {"duration": 0}
                        }
                    ]
                },

                {
                    "label": "Reset",
                    "method": "animate",
                    "args": [
                        [str(indices[0])],
                        {
                            "mode": "immediate",
                            "frame": {
                                "duration": 0,
                                "redraw": True
                            },
                            "transition": {"duration": 0}
                        }
                    ]
                }
            ]
        }],

        sliders=[{
            "active": 0,
            "steps": steps,
            "x": 0.0,
            "len": 1.0,
            "y": -0.23,
            "pad": {"t": 8},
            "activebgcolor": BLUE,
            "bgcolor": "#243247",
            "currentvalue": {
                "prefix": "Simulation time: ",
                "suffix": " s"
            }
        }],

        margin=dict(l=15, r=25, t=45, b=175)
    )

    return fig


# ============================================================
# 8. ENERGY ANALYSIS
# ============================================================

def energy_analysis(r):
    names = [
        "Useful load work",
        "Kinetic energy",
        "Friction losses",
        "Damping losses",
        "External pressure work"
    ]

    values = [
        r["Wload"][-1],
        r["KE"][-1],
        r["Wfriction"][-1],
        r["Wd"][-1],
        r["Wext"][-1]
    ]

    colors = [GREEN, BLUE, RED, ORANGE, GRAY]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=names,
            orientation="h",
            marker_color=colors,
            text=[f"{v:.3f} J" for v in values],
            textposition="auto"
        )
    )

    fig.update_layout(
        title="Distribution of gas expansion work",
        xaxis_title="Energy [J]"
    )

    return format_figure(fig, 350)


# ============================================================
# 9. MISSION EVALUATION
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


def engineering_feedback(cfg, r, mission=None):
    if r["status"] == "Failed to start":
        st.error(
            "The actuator cannot overcome its initial "
            "mechanical resistance."
        )

        st.latex(
            r"(P_0-P_{ext})A \leq F_L+F_f"
        )

        st.write(
            "Increase the initial driving force or reduce "
            "the opposing load and friction. Increasing "
            "pressure may violate the mission pressure limit."
        )

    elif r["status"] == "Stalled":
        st.error(
            "The piston began moving but stopped before "
            "reaching its required stroke."
        )

        st.write(
            "Gas expansion reduces pressure and available "
            "force. The actuator's remaining kinetic energy "
            "was insufficient to continue against resistance."
        )

        st.write(
            "Try increasing initial gas volume, reducing "
            "resistance or reconsidering piston diameter."
        )

    elif r["status"] == "Time limit reached":
        st.warning(
            "The piston did not complete deployment within "
            "the eight-second simulation window."
        )

        st.write(
            "The actuator may be moving too slowly or "
            "approaching an equilibrium position. Reduce "
            "damping or increase the available driving force."
        )

    else:
        st.success(
            "The piston reached its specified stroke "
            "under the modeled conditions."
        )

        st.write(
            "Physical completion alone does not establish "
            "mission feasibility. Velocity, timing and "
            "packaging requirements must also be satisfied."
        )

    if mission is not None:
        if cfg["pressure"] > mission["pmax"]:
            st.warning(
                "Pressure limit exceeded. Greater pressure "
                "can increase structural loading and pressure "
                "vessel requirements."
            )

        if cfg["volume"] > mission["vmax"]:
            st.warning(
                "Gas volume limit exceeded. Greater storage "
                "volume improves pressure retention but "
                "conflicts with spacecraft packaging."
            )

        if (
            r["peak_velocity"] > mission["peakmax"]
            or (
                r["status"] == "Completed"
                and r["v"][-1] > mission["speedmax"]
            )
        ):
            st.warning(
                "Velocity limit exceeded. Increase damping "
                "or reduce available actuation energy while "
                "maintaining sufficient deployment force."
            )

        if (
            r["status"] == "Completed"
            and r["t"][-1] > mission["timemax"]
        ):
            st.warning(
                "Deployment is too slow. Excessive damping "
                "or insufficient driving force may be "
                "limiting the mechanical response."
            )

    if np.min(r["T"]) < 180:
        st.warning(
            "The predicted gas temperature is very low. "
            "Constant-property ideal-gas assumptions become "
            "less reliable at extreme conditions."
        )


# ============================================================
# 10. APPLICATION HEADER AND ENGINEERING MODES
# ============================================================

def chamber_comparison(r):
    """Draw two constant-area chambers on one volume scale."""
    volumes = r["V"][[0, -1]] * 1e6
    pressures = r["P"][[0, -1]] / 1000
    parts = []
    for index, (volume, pressure) in enumerate(zip(volumes, pressures)):
        x = 25 + 310 * index
        width = 250 * volume / max(volumes)
        dots = "".join(
            f'<circle cx="{x + width * (column + 0.5) / 5:.2f}" '
            f'cy="{62 + row * 13}" r="{min(2.5, width / 16):.2f}" fill="#9ee5ff"/>'
            for column in range(5) for row in range(3)
        )
        state = "Starting chamber" if index == 0 else "Final chamber"
        parts.append(f'''<g><text x="{x}" y="34">{state}</text>
            <rect x="{x}" y="48" width="{width:.2f}" height="55" fill="#18557a" stroke="#87d5ef"/>
            {dots}<rect x="{x+width:.2f}" y="46" width="6" height="59" fill="#dceaf6"/>
            <text x="{x}" y="132">{volume:.1f} cm³ · {pressure:.1f} kPa</text></g>''')
    st.image(f'''<svg xmlns="http://www.w3.org/2000/svg" width="620" height="154" viewBox="0 0 620 154">
        <title>Starting and final gas states on a common volume scale</title>
        <rect width="620" height="154" rx="10" fill="#13233a"/>
        <g fill="#f1f5fb" font-family="Arial,sans-serif" font-size="17">{"".join(parts)}</g></svg>''',
        width="stretch")


def pneumatic_diagram():
    st.image("""<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="230" viewBox="0 0 1050 230" role="img" aria-labelledby="diagram-title diagram-desc">
<title id="diagram-title">Air supply, control valve, and pneumatic actuator</title>
<desc id="diagram-desc">Air enters the compressor, passes through a storage tank, filter and regulator, and a directional valve. Gas pressure extends the cylinder rod to move a load. The modeled chamber is highlighted in cyan.</desc>
<defs>
  <marker id="arrow" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><path d="M0 0 L7 3.5 L0 7 Z" fill="#58ccff"/></marker>
</defs>
<rect x="1" y="1" width="1048" height="228" rx="16" fill="#13233a" stroke="#36516b"/>
<g font-family="Arial,sans-serif" font-size="14" fill="#bbd0e5">
  <text x="23" y="35">Air supply</text><text x="535" y="35">Flow control</text><text x="735" y="35" fill="#79dcff">Modeled actuator</text>
</g>
<g stroke="#58ccff" stroke-width="3" fill="none">
  <path d="M22 106 H82 M162 106 H216 M329 106 H376 M470 106 H530 M645 106 H737"/>
  <path d="M31 106 H64 M178 106 H201 M340 106 H362 M486 106 H516 M665 106 H714" marker-end="url(#arrow)"/>
</g>
<g stroke="#dceaf8" stroke-width="3" fill="#203852" stroke-linejoin="round">
  <circle cx="122" cy="106" r="39"/><path d="M107 88 L144 106 L107 124 Z" fill="#13233a"/>
  <rect x="216" y="80" width="113" height="52" rx="25"/>
  <path d="M242 132 v8 m60 -8 v8 M274 80 v-10"/><circle cx="274" cy="60" r="12"/><path d="M274 60 l6 -5"/>
  <path d="M376 97 h94 v18 h-94z M385 115 v18 q9 18 18 0 v-18 M438 115 v15 q7 13 14 0 v-15"/>
  <path d="M434 97 v-12 h20 v12 M429 84 h30"/>
  <rect x="530" y="84" width="115" height="44" rx="3"/><path d="M587 84 v44 M598 116 l30 -20 m-12 0 h12 v12" fill="none"/>
  <path d="M540 106 h34 m-9 -7 9 7 -9 7" fill="none" stroke="#58ccff"/>
  <rect x="737" y="75" width="144" height="62" rx="4" stroke="#58ccff"/>
  <rect x="741" y="79" width="77" height="54" stroke="none" fill="#18557a"/>
  <rect x="818" y="78" width="10" height="56" fill="#ccd9e4"/>
  <rect x="828" y="101" width="112" height="10" fill="#ccd9e4"/>
  <rect x="940" y="87" width="61" height="38" rx="4" fill="#EFAD44" stroke="#FFCE81"/>
</g>
<path d="M890 70 h41" fill="none" stroke="#58ccff" stroke-width="2.5" marker-end="url(#arrow)"/>
<g fill="#f4f8fc" font-family="Arial,sans-serif" font-size="19" text-anchor="middle">
  <text x="122" y="172">Compressor</text><text x="273" y="172">Storage tank</text>
  <text x="423" y="172">Filter and</text><text x="423" y="194">regulator</text>
  <text x="587" y="172">Directional valve</text><text x="809" y="172">Piston and cylinder</text><text x="970" y="172">Load</text>
</g>
<text x="22" y="91" font-family="Arial,sans-serif" font-size="13" fill="#bbd0e5">Intake</text>
</svg>""", width="stretch")
    st.write("Follow the blue arrows from the compressor to the valve. The cyan chamber "
             "is the part simulated: its trapped gas expands, pushing the piston and the orange load.")


def mechanism_diagram(mechanism, position):
    """Conceptual motion study with a load attached to the output."""
    fraction = position / 100
    if mechanism == "Rotary actuator":
        angle = -90 + 135 * fraction
        drawing = f'''<circle cx="250" cy="104" r="53" fill="#223951" stroke="#94aec3"/>
        <path d="M250 51 A53 53 0 0 1 287 142" fill="none" stroke="#38bdf8" stroke-dasharray="4 5"/>
        <g transform="rotate({angle} 250 104)"><path d="M250 104 h94" stroke="#d9e7f3" stroke-width="10"/>
        <rect x="336" y="92" width="24" height="24" rx="4" fill="#ffbf57"/></g>
        <circle cx="250" cy="104" r="10" fill="#38bdf8"/>'''
        motion = "Shaft turns the load"
    else:
        end = 250 + 90 * fraction
        if mechanism == "Bellows":
            points = " ".join(f"{140 + (end - 140)*i/16:.1f},{74 if i%2 else 89}" for i in range(17))
            lower = " ".join(f"{140 + (end - 140)*i/16:.1f},{134 if i%2 else 119}" for i in reversed(range(17)))
            body = f'<polygon points="{points} {lower}" fill="#204c65" stroke="#58ccff" stroke-width="3"/>'
        else:
            body = f'''<rect x="110" y="74" width="250" height="60" rx="5" fill="#1d334c" stroke="#a2b9cd"/>
            <rect x="113" y="78" width="{end-113}" height="52" fill="#20536c"/>
            <rect x="{end-5}" y="77" width="10" height="54" fill="#dceaf6"/>'''
        drawing = body + f'''<path d="M{end} 104 h115" stroke="#d9e7f3" stroke-width="9"/>
        <rect x="{end+115}" y="90" width="29" height="28" rx="4" fill="#ffbf57"/>'''
        motion = "Load travels in a straight line"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="620" height="205" viewBox="0 0 620 205">
    <title>{mechanism} conceptual load motion</title><rect width="620" height="205" rx="12" fill="#13233a"/>
    <g font-family="Arial,sans-serif" fill="#f1f5fb"><text x="22" y="31" font-size="19">{mechanism}</text>
    <text x="22" y="183" font-size="15">{motion}</text><rect x="514" y="21" width="13" height="13" rx="2" fill="#ffbf57"/>
    <text x="536" y="33" font-size="15">Load</text></g>{drawing}</svg>'''


from mission_control import console

brand, navigation = st.columns([1.4, 1])
with brand:
    st.markdown('<div style="font:600 12px monospace;letter-spacing:2px;color:#55d6ff">◈ &nbsp; SPACECRAFT SYSTEMS &nbsp; / &nbsp; USC</div>', unsafe_allow_html=True)
    st.subheader(APP_TITLE)
with navigation:
    station = st.segmented_control("Workstation", ["Mission Control", "Laboratory", "Design review"],
                                   default="Mission Control", selection_mode="single", required=True)
if station == "Mission Control":
    console(MISSIONS, BASELINE, GASES, simulate, evaluate_mission, thermodynamic_plots)
    st.caption("AME 310   /   Educational simulation   ·   Hypothetical mission limits")
    st.stop()
mode = "Learning Mode" if station == "Laboratory" else "Engineering Mode"
st.sidebar.title("Design Parameters")

spacecraft = {
    "solar": "Solar Array",
    "antenna": "Communication Antenna",
    "boom": "Scientific Instrument Boom",
}
mission = None
defaults = BASELINE.copy()

investigation = None
if mode == "Learning Mode":
    st.subheader("Virtual experimental lab")
    investigation_labels = {
        "Pressure and load": "1 · Pressure and load",
        "Actuator comparison": "2 · Actuator comparison",
        "Aerospace limitations": "3 · Aerospace limitations",
        "Free exploration": "Free exploration",
    }
    with st.container(key="investigation_picker"):
        investigation = st.radio(
            "Choose an investigation", list(investigation_labels),
            format_func=investigation_labels.__getitem__, horizontal=True,
            label_visibility="collapsed",
        )

if investigation:
    st.subheader("Sizing the gas chamber for antenna deployment" if investigation == "Aerospace limitations" else investigation)

if investigation == "Actuator comparison":
    st.markdown("#### Technology selection matrix")
    st.table([
        {"Technology": "Pneumatic", "Supply": "Compressed gas", "Control": "Valves",
         "Motion": "Linear or rotary", "Design limit": "Gas compressibility and stored volume"},
        {"Technology": "Hydraulic", "Supply": "Pump and liquid reservoir", "Control": "Valves",
         "Motion": "Linear or rotary", "Design limit": "Leakage, fluid viscosity and pressure losses"},
        {"Technology": "Electric", "Supply": "Electrical power", "Control": "Electronic drive",
         "Motion": "Linear or rotary", "Design limit": "Winding temperature and duty cycle"},
    ])
    st.markdown("#### Explore the output mechanism")
    mechanism = st.radio("Mechanism", ["Piston-cylinder", "Bellows", "Rotary actuator"], horizontal=True)
    position = st.slider("Illustrated position (%)", 0, 100, 50, step=1)
    st.image(mechanism_diagram(mechanism, position), width="stretch")
    st.caption("Move the slider to compare load motion. Position is illustrative and independent of pressure or time.")
    st.write("For repeated antenna repositioning, which supply and control system would you choose? Use one limitation from the matrix to explain your choice.")
    st.caption("Educational simulation.")
    st.stop()

if investigation == "Aerospace limitations":
    antenna = MISSIONS["01 | Communication Antenna"]
    reference = dict(BASELINE, **antenna["reference"])
    reference.update({field: antenna[field] for field in ("stroke", "mass", "load")})
    low, high = antenna["pressure_band_kpa"]
    st.write(f"Which starting volumes let the antenna reach **{antenna['stroke']} mm** and finish between "
             f"**{low} and {high} kPa absolute**?")
    st.sidebar.subheader("Reference antenna design")
    st.sidebar.write(f"Initial pressure: **{reference['pressure']} kPa**  \n"
                     f"Piston diameter: **{reference['diameter']} mm**  \n"
                     f"Useful load: **{reference['load']:g} N**")
    st.sidebar.caption("These values stay fixed so you can isolate the effect of starting gas volume. Use Engineering Mode to change the complete design.")
    volume = st.slider("Starting gas volume [cm³]", 10, antenna["vmax"],
                       20, 5, key="storage_investigation_volume")
    trial = dict(reference, volume=volume)
    baseline_result = simulate(reference)
    result = simulate(trial)
    plot = go.Figure()
    for history, name, color, dash, width in [
        (result, f"Your design · {volume} cm³", BLUE, "solid", 4),
        (baseline_result, f"Reference · {reference['volume']} cm³", "#F8FAFC", "dash", 2),
    ]:
        plot.add_scatter(x=history["x"]*1000, y=history["P"]/1000,
                         name=name, mode="lines", line=dict(color=color, dash=dash, width=width),
                         hovertemplate="%{x:.1f} mm · %{y:.1f} kPa<extra>%{fullData.name}</extra>")
    plot.add_hrect(y0=low,y1=high,fillcolor="rgba(52,211,153,0.20)",line_width=0,
                   annotation_text="Final pressure target",annotation_position="bottom left")
    plot.add_vline(x=antenna["stroke"],line_dash="dot",line_color=GRAY)
    final_pressure = result["P"][-1]/1000
    final_travel = result["x"][-1]*1000
    plot.add_scatter(x=[final_travel], y=[final_pressure], mode="markers",
                     marker=dict(color=ORANGE,size=12,symbol="diamond"), name="Your endpoint")
    format_figure(plot,410)
    plot.update_layout(margin=dict(l=55,r=25,t=25,b=90),legend=dict(y=-.28))
    plot.update_xaxes(title_text="Piston travel (mm)",range=[0,antenna["stroke"]*1.05])
    plot.update_yaxes(title_text="Absolute chamber pressure (kPa)")
    st.plotly_chart(plot,width="stretch",key="storage_overlay")
    outcome = f"{final_travel:.1f} mm travelled · {final_pressure:.1f} kPa final pressure."
    if result["status"] != "Completed":
        st.warning(f"Required travel incomplete. {outcome}")
    elif low <= final_pressure <= high:
        st.success(f"Target reached. {outcome}")
    else:
        st.warning(f"Pressure outside the target band. {outcome}")
    st.write("Compare the curves at the same travel. Both pistons add the same swept volume. "
             "With a smaller starting chamber, that increase is a larger fraction of the "
             "initial volume, so pressure drops further.")
    with st.expander("View antenna deployment"):
        st.plotly_chart(deployment_animation(result,"antenna",trial["diameter"],
                        antenna["peakmax"],load=trial["load"],pressure_band=(low,high)),
                        width="stretch",key=f"guided_antenna_{volume}")
    st.caption("Educational simulation.")
    st.stop()

if mode == "Engineering Mode":
    mission_name = st.sidebar.selectbox("Mission brief", list(MISSIONS))
    mission = MISSIONS[mission_name]
    namespace = f"{mode}:{mission_name}"
    defaults.update(
        mass=mission["mass"], stroke=mission["stroke"], load=mission["load"]
    )
    defaults.update(mission["reference"])
    default_kind = mission["kind"]
else:
    if investigation == "Pressure and load":
        experiment_name = "Pressure and load"
        st.markdown("**Learning outcome:** Predict whether the piston will start and how far it will travel as pressure and opposing load change.")
        st.write("Increase pressure with the load fixed. Then restore the pressure and increase only the load. Watch the travel readout on the rod.")
    else:
        st.markdown("#### How the pneumatic cylinder works")
        pneumatic_diagram()
        options = list(EXPERIMENTS)
        experiment_name = st.selectbox("Starting point", options)
        experiment = EXPERIMENTS[experiment_name]
        defaults.update(experiment["defaults"])
        if experiment_name != "Free exploration":
            st.write(experiment["instructions"])
            st.caption(experiment["lesson"])
    namespace = f"learning:{experiment_name}"
    default_kind = "solar"

# Each mission and experiment has its own editable widget defaults.
defaults["kind"] = default_kind

def widget_key(field):
    return f"{namespace}:{field}"

def load_defaults():
    st.session_state["playback_reset"] = st.session_state.get("playback_reset", 0) + 1
    for field, value in defaults.items():
        st.session_state[widget_key(field)] = value

st.sidebar.button(
    "Load mission defaults" if mission is not None else "Reset experiment",
    on_click=load_defaults,
)

def design_choice(label, field, options, **kwargs):
    return st.sidebar.selectbox(
        label, options, index=list(options).index(defaults[field]),
        key=widget_key(field), **kwargs
    )

kind = design_choice(
    "Spacecraft visualization", "kind", list(spacecraft),
    format_func=spacecraft.__getitem__,
)

st.sidebar.subheader("Working fluid")
cfg = {"gas": design_choice("Working gas", "gas", list(GASES))}
st.sidebar.caption(GASES[cfg["gas"]]["description"])
cfg["process"] = design_choice(
    "Expansion process", "process", ["Isothermal", "Polytropic", "Isentropic"]
)

def slider(field, label, low, high, step):
    return st.sidebar.slider(
        label, low, high, value=defaults[field], step=step, key=widget_key(field)
    )

cfg["poly_fraction"] = 50
if cfg["process"] == "Polytropic":
    cfg["poly_fraction"] = slider(
        "poly_fraction", "Process position between n = 1 and n = γ [%]",
        0, 100, 5
    )
st.sidebar.caption(f"Process exponent: n = {process_exponent(cfg):.3f}")

input_groups = {
    "Gas supply and environment": [
        ("pressure", "Initial absolute pressure [kPa]", 50, 600, 10),
        ("temperature", "Initial temperature [K]", 250, 350, 5),
        ("volume", "Initial gas volume [cm³]", 10, 150, 5),
        ("external", "External pressure [kPa]", 0.0, 101.3, 0.1),
    ],
    "Configure the pneumatic cylinder": [
        ("diameter", "Piston diameter [mm]", 10, 60, 1),
        ("stroke", "Configured stroke [mm]", 20, 200, 5),
    ],
    "Mechanism and resistance": [
        ("mass", "Effective moving mass [kg]", 0.1, 5.0, 0.1),
        ("load", "Useful load resistance [N]", 0.0, 50.0, 1.0),
        ("friction", "Friction force [N]", 0.0, 30.0, 0.5),
        ("damping", "Damping coefficient [N s/m]", 0.0, 100.0, 1.0),
    ],
}
if investigation == "Pressure and load":
    pressure_control, load_control = st.columns(2)
    cfg["pressure"] = pressure_control.slider("Initial absolute pressure [kPa]", 50, 600,
        value=defaults["pressure"], step=10, key=widget_key("pressure"))
    cfg["load"] = load_control.slider("Useful load resistance [N]", 0.0, 50.0,
        value=defaults["load"], step=1.0, key=widget_key("load"))

for group, fields in input_groups.items():
    st.sidebar.subheader(group)
    for field, *slider_args in fields:
        if field not in cfg:
            cfg[field] = slider(field, *slider_args)

st.sidebar.caption("Input ranges are for simulation. Hardware operating limits require separate verification.")


# ============================================================
# 12. RUN SIMULATION
# ============================================================

with st.spinner("Calculating deployment response..."):
    r = simulate(cfg)

if mission is not None:
    st.subheader(mission_name)
    st.caption(f"Difficulty: {mission['level']}")
    st.write(mission["description"])
    with st.expander("Mission requirements", expanded=True):
        st.write(
            f"Achieve at least **{mission['stroke']:g} mm** of travel against "
            f"at least **{mission['load']:g} N** of useful load resistance "
            f"with a moving mass of at least **{mission['mass']:g} kg**."
        )
        st.write(
            f"Maximum initial pressure **{mission['pmax']:g} kPa** and "
            f"gas volume **{mission['vmax']:g} cm³**. Maximum peak speed "
            f"**{mission['peakmax']:g} m/s**, terminal speed "
            f"**{mission['speedmax']:g} m/s**, and deployment time "
            f"**{mission['timemax']:g} s**."
        )


# ============================================================
# 13. ANIMATED VISUALIZATION
# ============================================================

if investigation != "Pressure and load":
    st.subheader("System response")

# Remount the player when a run changes so the browser drops its old frames.
playback_inputs = (namespace, cfg, kind, st.session_state.get("playback_reset", 0))
playback_id = hashlib.sha256(json.dumps(playback_inputs, sort_keys=True).encode()).hexdigest()
st.plotly_chart(
    deployment_animation(r, kind, cfg["diameter"], mission["peakmax"] if mission else None, load=cfg["load"]),
    width="stretch",
    config={"displayModeBar": False},
    key=f"deployment_animation_{playback_id}"
)

st.caption(
    "Play or pause the slowed simulation, drag the time slider to inspect "
    "a frame, or select Reset to return to the start. The white dots mark "
    "the current simulation sample on the plotted paths. Spacecraft motion illustrates "
    "the fraction of piston stroke completed."
)

if investigation == "Pressure and load":
    drive, resistance, acceleration = st.columns(3)
    drive.metric("Initial pneumatic force", f'{r["Fgas"][0]:.1f} N')
    resistance.metric("Initial resistance", f'{r["Fres"][0]:.1f} N')
    initial_acceleration = max(0.0, r["Fnet"][0]) / cfg["mass"]
    acceleration.metric("Initial forward acceleration", f"{initial_acceleration:.1f} m/s²")
    st.markdown("#### Gas compressibility and available travel")
    chamber_comparison(r)
    travel_mm = r["x"][-1] * 1000
    if r["status"] == "Failed to start":
        st.write("The initial pressure force cannot overcome the load and friction. "
                 "The piston stays at its starting position, so chamber volume and pressure stay constant.")
    else:
        st.write(
            f"The same gas mass fills both chambers. As the piston advances, the gas "
            f"expands and its pressure drops. The piston travels **{travel_mm:.1f} mm "
            f"of {cfg['stroke']:g} mm** during this run."
        )
    st.caption("Each dot represents an equal share of the trapped gas. Chamber width shows relative volume. "
               "At fixed piston area, higher initial pressure increases the starting force. "
               "Greater opposing load can prevent a start or stop the piston short.")
    with st.expander("Trace the air supply to the piston"):
        pneumatic_diagram()

st.progress(
    float(np.clip(r["progress"]/100, 0, 1))
)

st.caption(
    f'Final displacement: {r["x"][-1]*1000:.2f} mm '
    f'of {cfg["stroke"]} mm configured stroke.'
)


# ============================================================
# 14. PERFORMANCE DASHBOARD
# ============================================================

st.divider()

st.subheader("Deployment performance")

a, b, c1, d = st.columns(4)

a.metric(
    "Deployment completion",
    f'{r["progress"]:.1f}%'
)

b.metric(
    "Gas expansion work",
    f'{r["Wb"][-1]:.3f} J'
)

c1.metric(
    "Peak velocity",
    f'{r["peak_velocity"]:.3f} m/s'
)

d.metric(
    "Useful work efficiency",
    (
        f'{r["efficiency"]:.1f}%'
        if r["efficiency"] is not None
        else "N/A"
    )
)

a, b, c1, d = st.columns(4)

a.metric(
    "Final gas pressure",
    f'{r["P"][-1]/1000:.1f} kPa'
)

b.metric(
    "Final gas temperature",
    f'{r["T"][-1]:.1f} K'
)

c1.metric(
    "Terminal velocity",
    (
        f'{r["v"][-1]:.3f} m/s'
        if r["status"] == "Completed"
        else "N/A"
    )
)

d.metric(
    "Deployment duration",
    (
        f'{r["t"][-1]:.3f} s'
        if r["status"] == "Completed"
        else "Incomplete"
    )
)

if r["status"] == "Completed":
    st.success("PHYSICAL RESULT: FULL DEPLOYMENT")

elif r["status"] == "Time limit reached":
    st.warning("PHYSICAL RESULT: INCOMPLETE DEPLOYMENT")

else:
    st.error(
        f'PHYSICAL RESULT: {r["status"].upper()}'
    )


# ============================================================
# 15. ENGINEERING MISSION GAME
# ============================================================

if mission is not None:
    st.divider()

    st.subheader("Mission feasibility assessment")

    checks = evaluate_mission(cfg, r, mission)
    score = sum(check[1] for check in checks)

    if score == len(checks):
        st.success(
            "MISSION SUCCESS — All modeled requirements satisfied."
        )

    else:
        st.error(
            "MISSION FAILED — One or more requirements violated."
        )

    # Normalize by each requirement so unlike units can be ranked together.
    limits = [
        ("Initial pressure", cfg["pressure"], mission["pmax"], "kPa"),
        ("Initial gas volume", cfg["volume"], mission["vmax"], "cm³"),
        ("Peak speed", r["peak_velocity"], mission["peakmax"], "m/s"),
    ]
    if r["status"] == "Completed":
        limits.extend([
            ("Terminal speed", r["v"][-1], mission["speedmax"], "m/s"),
            ("Deployment time", r["t"][-1], mission["timemax"], "s"),
        ])
    unmet_minima = []
    for label, actual, required, unit in [
        ("Travel", r["x"][-1]*1000, mission["stroke"], "mm"),
        ("Moving mass", cfg["mass"], mission["mass"], "kg"),
        ("Useful load", cfg["load"], mission["load"], "N"),
    ]:
        if actual < required - 1e-9:
            unmet_minima.append(((actual-required)/required, label, actual, required, unit, "minimum"))
    margins = [((limit-actual)/limit, label, actual, limit, unit, "maximum")
               for label, actual, limit, unit in limits]
    margin, label, actual, limit, unit, bound = min(margins + unmet_minima, key=lambda row: row[0])
    heading = "Largest requirement violation" if margin < -1e-9 else "Closest operating limit"
    st.markdown(f"**{heading} · {label}**")
    st.write(f"{actual:.3g} {unit} against a {bound} of {limit:g} {unit} "
             f"({abs(margin):.1%} {'outside the requirement' if margin < -1e-9 else 'margin remaining'}).")

    st.metric(
        "Engineering score",
        f"{100*score/len(checks):.0f}/100"
    )

    st.progress(score/len(checks))

    st.table([
        {
            "Requirement": name, "Calculated": actual, "Target": target,
            "Margin": margin, "Result": "PASS" if passed else "FAIL",
        }
        for name, passed, actual, target, margin in checks
    ])
    st.caption(
        "Positive margins meet the target. Terminal speed and deployment time "
        "are evaluated at the end of the configured stroke and are unavailable "
        "if the piston stops short of it."
    )


# ============================================================
# 16. ENGINEERING ANALYSIS TABS
# ============================================================

st.divider()

analysis = st.selectbox("Explore this run", ["Overview", "Thermodynamics", "Dynamics",
    "Energy conservation", "Design comparison", "Theory and verification"])


if analysis == "Overview":
    st.subheader("Run overview")
    travel_mm = r["x"] * 1000
    st.write(f"**{r['status']}** · {travel_mm[-1]:.1f} mm of {cfg['stroke']:g} mm "
             f"travelled in {r['t'][-1]:.3f} s.")
    pressure, temperature, work = st.columns(3)
    pressure.metric("Final gas pressure", f"{r['P'][-1]/1000:.1f} kPa",
                    delta=f"{(r['P'][-1]-r['P'][0])/1000:+.1f} kPa", delta_color="off")
    temperature.metric("Final gas temperature", f"{r['T'][-1]:.1f} K",
                       delta=f"{r['T'][-1]-r['T'][0]:+.1f} K", delta_color="off")
    work.metric("Useful load work", f"{r['Wload'][-1]:.3f} J")
    overview = go.Figure(go.Scatter(
        x=r["t"], y=travel_mm, mode="lines" if len(travel_mm)>1 else "markers",
        line=dict(color=BLUE,width=3), fill="tozeroy", fillcolor="rgba(56,189,248,0.12)",
        hovertemplate="%{x:.3f} s · %{y:.1f} mm<extra></extra>"))
    overview.add_hline(y=cfg["stroke"], line_dash="dot", line_color=GRAY,
                       annotation_text="Configured stroke", annotation_position="top left")
    format_figure(overview, 260)
    overview.update_xaxes(title_text="Simulation time (s)")
    overview.update_yaxes(title_text="Piston travel (mm)", range=[0,cfg["stroke"]*1.17])
    st.plotly_chart(overview, width="stretch", key="overview_travel")
    engineering_feedback(cfg, r, mission)


# ------------------------------------------------------------
# TAB 1: THERMODYNAMICS
# ------------------------------------------------------------

if analysis == "Thermodynamics":
    st.subheader("Thermodynamic state evolution")

    st.plotly_chart(
        thermodynamic_plots(r),
        width="stretch",
        key="thermodynamic_plots"
    )

    a, b, c1 = st.columns(3)

    a.metric(
        "Gas mass",
        f'{r["gas_mass"]*1000:.4f} g'
    )

    b.metric(
        "Final chamber volume",
        f'{r["V"][-1]*1e6:.2f} cm³'
    )

    c1.metric(
        "Expansion ratio",
        f'{r["V"][-1]/r["V"][0]:.3f}'
    )

    st.markdown("#### Physical interpretation")

    st.latex(
        r"P=P_0\left(\frac{V_0}{V}\right)^n"
    )

    st.write(
        "As gas volume increases, pressure decreases. "
        "This directly reduces the pneumatic driving force "
        "available to the actuator."
    )

    st.latex(
        r"T=T_0\left(\frac{V_0}{V}\right)^{n-1}"
    )

    if cfg["process"] == "Isothermal":
        st.write(
            "Temperature remains constant. Heat must enter "
            "the gas to supply the boundary work."
        )

    elif cfg["process"] == "Isentropic":
        st.write(
            "The idealized expansion is reversible and "
            "adiabatic. Internal energy decreases as the "
            "gas performs boundary work."
        )

    else:
        st.write(
            "The prescribed polytropic exponent determines "
            "the pressure-temperature relationship. Heat "
            "transfer is inferred from the first law."
        )

    st.caption(
        "Gas mass is a lightweight-design indicator, not "
        "the total actuator mass. The model does not estimate "
        "pressure vessel wall thickness or structural mass."
    )


# ------------------------------------------------------------
# TAB 2: DYNAMICS
# ------------------------------------------------------------

if analysis == "Dynamics":
    st.subheader("Mechanical response")

    st.plotly_chart(
        mechanical_plots(r),
        width="stretch",
        key="mechanical_plots"
    )

    a, b, c1 = st.columns(3)

    a.metric(
        "Initial pneumatic force",
        f'{r["Fgas"][0]:.2f} N'
    )

    b.metric(
        "Final pneumatic force",
        f'{r["Fgas"][-1]:.2f} N'
    )

    c1.metric(
        "Initial force margin",
        f'{r["initial_margin"]:.2f} N'
    )

    st.latex(
        r"m\ddot{x}=(P-P_{ext})A-F_L-F_f-c\dot{x}"
    )

    st.write(
        "The pressure difference across the piston produces "
        "the driving force. Load resistance, friction and "
        "damping oppose motion."
    )

    st.write(
        "A negative net force does not necessarily imply "
        "immediate failure. The piston may continue moving "
        "using its remaining kinetic energy. Failure occurs "
        "if it stops before reaching the required stroke."
    )

    st.caption(
        "At rest, an implicit static reaction prevents "
        "backward motion. The model terminates at the first "
        "stall or completed stroke."
    )


# ------------------------------------------------------------
# TAB 3: ENERGY CONSERVATION
# ------------------------------------------------------------

if analysis == "Energy conservation":
    st.subheader("First law of thermodynamics")

    st.latex(
        r"Q-W_b=\Delta U"
    )

    a, b, c1 = st.columns(3)

    a.metric(
        "Heat transfer to gas",
        f'{r["Q"][-1]:.4f} J'
    )

    b.metric(
        "Boundary work",
        f'{r["Wb"][-1]:.4f} J'
    )

    c1.metric(
        "Internal energy change",
        f'{r["dU"][-1]:.4f} J'
    )

    st.write(
        "The heat transfer is calculated from the prescribed "
        "expansion path and first law. A detailed heat-transfer "
        "rate or cylinder thermal model is not included."
    )

    st.subheader("Mechanical energy distribution")

    st.plotly_chart(
        energy_analysis(r),
        width="stretch",
        key="energy_analysis"
    )

    st.latex(
        r"W_b=W_{ext}+W_L+W_f+W_d+\Delta KE"
    )

    st.latex(
        r"\eta=\frac{W_L}{W_b}\times100\%"
    )

    a, b, c1 = st.columns(3)

    a.metric(
        "Useful load work",
        f'{r["Wload"][-1]:.4f} J'
    )

    b.metric(
        "Dissipated energy",
        f'{r["Wd"][-1]+r["Wfriction"][-1]:.4f} J'
    )

    c1.metric(
        "Energy balance error",
        (
            f'{r["balance_error"]:.6f}%'
            if r["balance_error"] is not None
            else "N/A"
        )
    )

    st.write(
        "The calculated efficiency measures the fraction "
        "of gas boundary work delivered as useful load work. "
        "Friction, damping, external pressure work and "
        "remaining kinetic energy reduce this fraction."
    )

    st.caption(
        "This is an actuator work-conversion metric, not "
        "overall compressed-gas production or storage efficiency. "
        "End-of-stroke impact and latching are not modeled."
    )


# ------------------------------------------------------------
# TAB 4: DESIGN COMPARISON
# ------------------------------------------------------------

if analysis == "Design comparison":
    st.subheader("Compare engineering configurations")

    st.write(
        "Save one design, change its parameters, and compare "
        "the resulting performance with a second design."
    )

    if "design_a" not in st.session_state:
        st.session_state.design_a = None

    if "design_b" not in st.session_state:
        st.session_state.design_b = None

    a, b, c1 = st.columns(3)

    scenario = (
        mission_name
        if mission is not None
        else experiment_name
    )

    if a.button("Save current as Design A"):
        st.session_state.design_a = {
            "cfg": cfg.copy(),
            "r": r,
            "scenario": scenario
        }

    if b.button("Save current as Design B"):
        st.session_state.design_b = {
            "cfg": cfg.copy(),
            "r": r,
            "scenario": scenario
        }

    if c1.button("Clear comparison"):
        st.session_state.design_a = None
        st.session_state.design_b = None

    da = st.session_state.design_a
    db = st.session_state.design_b

    if da is not None and db is not None:
        st.caption(
            f'Design A: {da["scenario"]} | '
            f'Design B: {db["scenario"]}'
        )

        if da["scenario"] != db["scenario"]:
            st.warning(
                "These designs belong to different scenarios. "
                "Their performance may not be directly comparable."
            )

        metrics = {
            "Parameter": [
                "Working gas",
                "Expansion process",
                "Initial pressure [kPa]",
                "Gas volume [cm³]",
                "Piston diameter [mm]",
                "Damping [N s/m]",
                "Deployment completion [%]",
                "Elapsed simulation time [s]",
                "Peak velocity [m/s]",
                "Boundary work [J]",
                "Useful work [J]",
                "Efficiency [%]",
                "Gas mass [g]"
            ]
        }

        def comparison_values(design):
            q = design["cfg"]
            s = design["r"]

            return [

                q["gas"],
                q["process"],
                str(q["pressure"]),
                str(q["volume"]),
                str(q["diameter"]),
                f'{q["damping"]:.1f}',
                f'{s["progress"]:.2f}',
                f'{s["t"][-1]:.4f}',
                f'{s["peak_velocity"]:.4f}',
                f'{s["Wb"][-1]:.4f}',
                f'{s["Wload"][-1]:.4f}',

                (
                    f'{s["efficiency"]:.2f}'
                    if s["efficiency"] is not None
                    else "N/A"
                ),

                f'{s["gas_mass"]*1000:.4f}'
            ]

        metrics["Design A"] = comparison_values(da)
        metrics["Design B"] = comparison_values(db)

        st.table(metrics)

        fig = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=[
                "Pressure-volume comparison",
                "Velocity-time comparison"
            ]
        )

        for design, name, color in [
            (da, "Design A", BLUE),
            (db, "Design B", ORANGE)
        ]:
            s = design["r"]

            fig.add_trace(
                go.Scatter(
                    x=s["V"]*1e6,
                    y=s["P"]/1000,
                    name=name,
                    line=dict(color=color, width=3)
                ),
                row=1,
                col=1
            )

            fig.add_trace(
                go.Scatter(
                    x=s["t"],
                    y=s["v"],
                    name=name,
                    showlegend=False,
                    line=dict(color=color, width=3)
                ),
                row=1,
                col=2
            )

        fig.update_xaxes(
            title_text="Volume [cm³]",
            row=1, col=1
        )

        fig.update_yaxes(
            title_text="Pressure [kPa]",
            row=1, col=1
        )

        fig.update_xaxes(
            title_text="Time [s]",
            row=1, col=2
        )

        fig.update_yaxes(
            title_text="Velocity [m/s]",
            row=1, col=2
        )

        st.plotly_chart(
            format_figure(fig, 400),
            width="stretch",
            key="comparison"
        )

    else:
        st.info(
            "Save two configurations to activate "
            "side-by-side comparison."
        )


# ------------------------------------------------------------
# TAB 5: THEORY AND VERIFICATION
# ------------------------------------------------------------

if analysis == "Theory and verification":
    st.subheader("Governing equations")

    with st.expander("1. Geometry and ideal gas law"):
        st.latex(r"A=\frac{\pi D^2}{4}")

        st.latex(r"V=V_0+Ax")

        st.latex(r"PV=m_gRT")

        st.latex(r"m_g=\frac{P_0V_0}{RT_0}")

        st.write(
            "Piston displacement changes the gas volume. "
            "The initial gas mass is calculated from the "
            "ideal gas law and remains constant."
        )

    with st.expander("2. Polytropic expansion"):
        st.latex(r"PV^n=P_0V_0^n")

        st.latex(
            r"T=T_0\left(\frac{V_0}{V}\right)^{n-1}"
        )

        st.latex(
            r"\gamma=\frac{c_p}{c_v}"
        )

        st.write(
            "Isothermal expansion uses n = 1. "
            "Isentropic expansion uses n = gamma. "
            "Intermediate polytropic paths represent "
            "prescribed heat-transfer behavior."
        )

    with st.expander("3. Boundary work and first law"):
        st.latex(
            r"W_b=\int_{V_0}^{V}P\,dV"
        )

        st.latex(
            r"W_b=\frac{PV-P_0V_0}{1-n},\qquad n\ne1"
        )

        st.latex(
            r"W_b=P_0V_0\ln\left(\frac{V}{V_0}\right),"
            r"\qquad n=1"
        )

        st.latex(
            r"\Delta U=m_gc_v(T-T_0)"
        )

        st.latex(r"Q=\Delta U+W_b")

    with st.expander("4. Dynamics and numerical solution"):
        st.latex(r"\frac{dx}{dt}=v")

        st.latex(
            r"\frac{dv}{dt}="
            r"\frac{(P-P_{ext})A-F_L-F_f-cv}{m}"
        )

        st.latex(
            r"W_d=\int_0^t cv^2\,dt"
        )

        st.write(
            "The equations of motion and damping-energy "
            "equation are integrated using the classical "
            "fourth-order Runge-Kutta method. Event detection "
            "terminates the simulation at full deployment "
            "or zero forward velocity."
        )

    st.subheader("Model verification")

    checks = [

        (
            "Initial boundary work equals zero",
            abs(r["Wb"][0]) < 1e-8
        ),

        (
            "Initial pressure matches the input",
            np.isclose(
                r["P"][0],
                cfg["pressure"]*1000
            )
        ),

        (
            "Gas pressure remains positive",
            np.all(r["P"] > 0)
        ),

        (
            "Gas temperature remains positive",
            np.all(r["T"] > 0)
        ),

        (
            "Piston remains within its stroke",
            np.all(r["x"] >= -1e-8)
            and np.all(r["x"] <= r["stroke"]+1e-8)
        )
    ]

    if cfg["process"] == "Isothermal":
        checks.append((
            "Isothermal temperature remains constant",
            np.allclose(
                r["T"],
                cfg["temperature"]
            )
        ))

    if cfg["process"] == "Isentropic":
        checks.append((
            "Isentropic heat transfer approximately zero",
            np.max(np.abs(r["Q"])) < 1e-7
        ))

    if r["balance_error"] is not None:
        checks.append((
            "Mechanical energy balance error below 0.5%",
            r["balance_error"] < 0.5
        ))

    if cfg["damping"] == 0:
        checks.append((
            "Zero damping produces zero damping loss",
            np.allclose(r["Wd"], 0)
        ))

    if cfg["friction"] == 0:
        checks.append((
            "Zero friction produces zero friction loss",
            np.allclose(r["Wfriction"], 0)
        ))

    st.table({
        "Verification check": [
            check[0] for check in checks
        ],
        "Result": [
            "PASS" if check[1] else "FAIL"
            for check in checks
        ]
    })

    if st.button("Run numerical convergence test"):
        with st.spinner("Repeating with a smaller time step..."):
            fine = simulate(cfg, refinement=2)

        st.table({
            "Quantity": [
                "Time step [s]",
                "Final displacement [mm]",
                "Elapsed time [s]",
                "Peak velocity [m/s]",
                "Boundary work [J]",
                "Physical result"
            ],

            "Original": [
                f'{r["dt"]:.7f}',
                f'{r["x"][-1]*1000:.6f}',
                f'{r["t"][-1]:.6f}',
                f'{r["peak_velocity"]:.6f}',
                f'{r["Wb"][-1]:.6f}',
                r["status"]
            ],

            "Refined": [
                f'{fine["dt"]:.7f}',
                f'{fine["x"][-1]*1000:.6f}',
                f'{fine["t"][-1]:.6f}',
                f'{fine["peak_velocity"]:.6f}',
                f'{fine["Wb"][-1]:.6f}',
                fine["status"]
            ]
        })

        st.write(
            "Agreement between the original and refined "
            "solutions indicates numerical convergence. "
            "This verifies numerical behavior but does "
            "not independently validate the physical model."
        )

    st.subheader("Model assumptions and limitations")

    st.markdown("""
- Closed system with constant gas mass.
- Ideal gas with constant specific heats.
- Spatially uniform gas pressure and temperature.
- Prescribed polytropic expansion relationship.
- One-dimensional, forward-only piston motion.
- Constant useful load and friction resistance.
- Linear viscous damping.
- No leakage, valve dynamics or detailed heat transfer.
- No structural deformation or pressure vessel sizing.
- No impact, rebound or final latching analysis.
- Satellite components represented by equivalent linear loads.
- Hypothetical mission requirements and schematic geometry.
- Gas mass and chamber volume are packaging indicators,
  not validated total actuator mass.
    """)


# ============================================================
# 17. ENGINEERING INTERPRETATION
# ============================================================

st.divider()

if analysis == "Energy conservation":
    st.markdown("#### Understanding your results")

    pressure_drop = 100 * (
        1 - r["P"][-1] / r["P"][0]
    )

    temperature_change = r["T"][-1] - r["T"][0]

    initial_force = r["Fgas"][0]
    final_force = r["Fgas"][-1]

    a, b, c1 = st.columns(3)

    a.metric(
        "Pressure reduction",
        f"{pressure_drop:.1f}%"
    )

    b.metric(
        "Temperature change",
        f"{temperature_change:+.1f} K"
    )

    c1.metric(
        "Final pneumatic force",
        f"{final_force:.2f} N"
    )

    st.write(
        f"The initial pneumatic force was **{initial_force:.2f} N** against "
        f"**{r['Fres'][0]:.2f} N** of resistance, giving an initial net force "
        f"of **{r['Fnet'][0]:+.2f} N**. At the final simulated position, "
        f"the pneumatic force was **{final_force:.2f} N**."
    )
    st.caption(
        "Change the piston diameter while holding the initial pressure and gas "
        "volume constant. Compare the initial force margin, pressure reduction "
        "and deployment completion."
    )

    if r["Wb"][-1] > 1e-9:
        work = r["Wb"][-1]

        useful = 100 * r["Wload"][-1] / work

        kinetic = 100 * r["KE"][-1] / work

        dissipation = 100 * (
            r["Wd"][-1] + r["Wfriction"][-1]
        ) / work

        external_work = 100 * r["Wext"][-1] / work

        st.markdown("#### Where did the energy go?")

        st.write(
            f"Useful load work: **{useful:.1f}%**"
        )

        st.progress(
            float(np.clip(useful / 100, 0, 1))
        )

        st.write(
            f"Remaining kinetic energy: **{kinetic:.1f}%**"
        )

        st.progress(
            float(np.clip(kinetic / 100, 0, 1))
        )

        st.write(
            f"Friction and damping losses: "
            f"**{dissipation:.1f}%**"
        )

        st.progress(
            float(np.clip(dissipation / 100, 0, 1))
        )

        if external_work > 0.01:
            st.write(
                f"External pressure work: "
                f"**{external_work:.1f}%**"
            )

            st.progress(
                float(np.clip(external_work / 100, 0, 1))
            )

        st.markdown("#### Engineering insight")

        if kinetic > 40 and r["status"] == "Completed":
            st.warning(
                f"{kinetic:.1f}% of the expansion work "
                "remains as kinetic energy immediately "
                "before the end of the stroke. Although "
                "deployment is complete, this may create "
                "undesirable impact loads. Additional "
                "motion control may be beneficial."
            )

        elif dissipation > 50:
            st.info(
                f"{dissipation:.1f}% of the expansion "
                "work was dissipated through friction "
                "and damping. This demonstrates the "
                "trade-off between controlled motion "
                "and useful work efficiency."
            )

        elif useful > 50:
            st.success(
                "More than half of the gas expansion work "
                "was converted into useful load work. "
                "This indicates effective energy transfer "
                "under the modeled conditions, but other "
                "engineering constraints must still be met."
            )

        else:
            st.info(
                "The expansion work is distributed between "
                "useful mechanical work, kinetic energy "
                "and opposing forces. Engineering design "
                "requires balancing these contributions."
            )

    else:
        st.info(
            "No significant boundary work was produced. "
            "Without sufficient net driving force, stored "
            "gas energy cannot produce deployment motion."
        )

with st.expander("Understanding the design trade-offs"):
    st.markdown("""
| Design parameter | Engineering benefit | Physical limitation |
|---|---|---|
| Initial pressure | Greater force and work | Structural loading and velocity |
| Piston diameter | Greater initial force | Faster gas expansion |
| Initial gas volume | Improved pressure retention | Larger packaging requirement |
| Stroke length | Greater extension | Lower remaining pressure |
| Moving mass | Lower velocity for a given energy | Greater inertia |
| Friction | Resists unwanted motion | Dissipation and possible stalling |
| Damping | Controlled deployment | Dissipation and increased duration |
| Working gas | Changes gas mass and expansion behavior | Leakage and material considerations |
| Expansion process | Changes available work and temperature | Depends on actual thermal conditions |
    """)

with st.expander("Engineering limitations, reliability, and safety"):
    st.markdown("""
- **What the simulation can check.** The initial force margin shows whether the piston can start. The motion and energy plots show where it slows, stalls, or reaches the end of its stroke with kinetic energy.
- **What can change in service.** Leaks can reduce the initial charge, and seal wear can change friction. Compare runs with lower initial pressure or higher friction to see sensitivity to those inputs.
- **What hardware testing must establish.** Verify pressure ratings, leakage, repeatability, and end-stop loads. The model treats the gas as ideal, assumes one-dimensional motion, and ends at the configured stroke. It does not calculate seal wear, structural stress, impact loads, or flight reliability.
    """)

st.divider()

st.caption("Educational simulation.")
