"""Ideal gas expansion, finite reservoir preparation, and mission inputs."""

import numpy as np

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

    # Resolve the fastest mechanical time scales at the initial chamber volume.
    # This bounds the step for small, stiff chambers as well as large dampers.
    omega = np.sqrt(n * P0 * A**2 / (V0 * m))

    dt = min(
        0.002,
        0.25 * m / max(c, 1e-9),
        0.25 / omega,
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


TANK_VOLUME = 100  # cm³, fixed hardware in Mission Control
STORED = "Stored-gas system"
ISOLATED = "Isolated charge"
APPLICATIONS = (
    ("Standalone pneumatic actuator", "standalone"),
    *((name.split(" | ")[1], mission["kind"]) for name, mission in MISSIONS.items()),
)
DESIGN_FIELDS = (
    "pressure", "volume", "diameter", "damping", "temperature", "friction",
    "supply", "gas", "process", "poly_fraction",
)


def mission_design(baseline, mission):
    return {
        **baseline,
        **mission["reference"],
        **{field: mission[field] for field in ("load", "mass", "stroke")},
        "supply": 600,
        "tank_volume": TANK_VOLUME,
    }


def charge_plan(cfg):
    """Mass conservation for an evacuated chamber and rigid tank at common T."""
    supply = cfg.get("supply", 600)
    tank_volume = cfg.get("tank_volume", TANK_VOLUME)
    ratio = cfg["volume"] / tank_volume
    setpoint = cfg["pressure"]
    headroom = supply - setpoint * (1 + ratio)
    pressure = min(setpoint, supply / (1 + ratio))
    return {
        "headroom": headroom,
        "pressure": pressure,
        "remaining": supply - pressure * ratio,
        "tank_volume": tank_volume,
    }


def bench_charge(cfg):
    """Return isolated solver inputs and the preparation result, if applicable."""
    if cfg.get("model") != STORED:
        return cfg, None
    plan = charge_plan(cfg)
    return dict(cfg, pressure=plan["pressure"]), plan


def revised_mission(draft, candidate):
    """Apply engineering settings while keeping the flight hardware and loads."""
    supported = DESIGN_FIELDS if candidate.get("model") != ISOLATED else (
        field for field in DESIGN_FIELDS if field != "supply"
    )
    return {**draft, **{field: candidate[field] for field in supported if field in candidate}}


def preflight_faults(cfg, mission):
    faults = []
    headroom = charge_plan(cfg)["headroom"]
    if headroom < -1e-9:
        faults.append(f"Insufficient supply ({headroom:+.1f} kPa headroom). Raise tank pressure or reduce chamber volume or setpoint.")
    if cfg["pressure"] > mission["pmax"]:
        faults.append(f"Regulator exceeds the {mission['pmax']} kPa chamber pressure rating.")
    if cfg["volume"] > mission["vmax"]:
        faults.append(f"Initial volume exceeds the {mission['vmax']} cm³ packaging limit.")
    return faults


def flight_commands(phase, operation, has_faults, prediction):
    """Legal schematic transitions for the current phase and charge state."""
    if phase == 2:
        if operation == 0 and not has_faults:
            return {"isolation": (2, 1)}
        if operation == 1:
            commands = {"isolation": (2, 0)}
            if not has_faults:
                commands["fill"] = (2, 2)
            return commands
        if operation == 2:
            return {"isolation": (2, 3)}
        if operation == 3 and prediction and not has_faults:
            return {"latch": (3, 4)}
    if phase == 3 and operation == 3 and not has_faults:
        return {"latch": (3, 4)}
    return {}


def evaluate_mission(cfg, r, mission):
    completed = r["status"] == "Completed"
    travel_mm = r["x"][-1] * 1000

    # Positive margin means the design meets the requirement.
    def check(name, actual, limit, unit, *, minimum=False, digits=3):
        target = f'{"≥" if minimum else "≤"} {limit:g} {unit}'
        if actual is None:
            return name, False, "Unavailable", target, "—"

        margin = actual - limit if minimum else limit - actual
        passed = bool(margin >= -1e-9)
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
        check("Maximum deployment time", r["t"][-1] if completed or r["t"][-1] > mission["timemax"] else None,
              mission["timemax"], "s"),
        check("Minimum tank headroom", charge_plan(cfg)["headroom"], 0, "kPa", minimum=True, digits=1),
    ]
