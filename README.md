# Aero Actuation & TD Lab | AME 310

Design a stored-gas actuator for a spacecraft, prepare the pneumatic circuit, and release the latch. The same calculated trajectory drives the rod, payload, instruments, and pressure–volume marker.

## Run locally

Use Python 3.12 in the repository root.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For Streamlit Community Cloud, select the `mission-control-redesign` branch of `madisaac2005/AME310`, `app.py` as the entry point, and Python 3.12. The preflight schematic uses Streamlit’s built-in Custom Components v2 API. The player and component assets are checked into the repository and require no separate frontend build or external asset host.

## First flight

1. Open **Mission Control**, choose an assignment, and begin a design. Use the breakaway margin, charge mass, and tank headroom to decide what to change.
2. In **Preflight**, select the regulator on the drawing to open its setpoint control. Open isolation valve **V1** and select fill valve **V2** to charge the latched cylinder. V2 closes automatically after the idealized charge. Select **PT** and **TT** for chamber pressure and temperature.
3. Close V1, then submit a prediction about expansion work. Release from the schematic latch, or use **Arm deployment** and **Release latch** in the panel. The same charge sequence and interlocks govern both control paths. The diagram uses dashed outlines for available commands. Component controls support Enter and Space.
4. Use **Split**, **Circuit**, or **Spacecraft** to switch views. Pause, scrub, reset, or replay the calculated flight. Choose a playback speed relative to physical time. Auto stretches short flights to about five seconds. With reduced motion enabled, start playback manually.
5. In **Debrief**, compare actual results with each requirement and its margin. Full travel can still fail qualification on speed, time, or another limit. Expand **Energy accounting** to see where the chamber gas work went.

**Refine design** starts a new attempt on the same assignment. **Reset to briefing** opens assignment selection. Best scores are stored in the current Streamlit session.

## Laboratory and Design Review

- **Guided Experiments** offers four prediction-led investigations. Commit a prediction, set the input, run the trial, and compare the expansion curves.
- **Pressure vs. Load** is a separate experiment. At 150 kPa and 20 mm bore with default resistance settings, compare 5 N, 35 N, and 100 N loads for full travel, a partial stroke, and a failed start. The displayed breakaway threshold is for initial motion.
- **Free Exploration** offers a standalone actuator, antenna, solar array, and instrument boom. Changing the application preserves your inputs. **Load application defaults** replaces them explicitly. Choose an **Isolated charge** to specify initial chamber pressure directly or a **Stored-gas system** to prepare the charge from a tank and regulator. Both modes expose gas, thermal path, chamber geometry, bore, stroke, mass, load, friction, damping, and back pressure. The polytropic setting spans the existing range from isothermal to isentropic, and the bench shows the effective exponent. The stored-gas mode also exposes tank pressure and volume. The bench accepts partial and failed trials without mission limits or scoring.
- In the bench, **Pin as reference** stores an independent snapshot for comparison across both models. The measurement and horizontal-axis selectors control the player’s synchronized plot marker and the comparison chart. The force arrows share a scale for each run.
- **Design Review** compares two candidates against the same assignment. Its optional optimizer samples nearby pressure and damping combinations. **Apply to A/B** accepts the suggested settings for that candidate.

From a Mission Control design or debrief, **Investigate in Laboratory** stages a design for **Load flight design**. **Compare in Design Review** stages it for explicit import into candidate A. The bench can also send its current spacecraft trial to Design Review. **Return to Mission Control** resumes the flight. **Apply revised design** replaces the active design’s transferable settings for the matching assignment and returns to Design, requiring a new preflight. The assignment keeps its load, stroke, moving mass, back pressure, and 100 cm³ tank. Stored-gas runs and Design Review candidates can also revise initial tank pressure.

## Model scope

The stored-gas system charges an initially evacuated, latched chamber from a rigid reservoir at a common specified temperature. Let $P_s$ be the initial tank pressure and $V_s$ the tank volume. Ideally, the charged chamber reaches the lower of the regulator setpoint and $P_s V_s/(V_s+V_0)$. The tank pressure drops by $P_0 V_0/V_s$. In Mission Control the regulator setpoint must be achievable before charging. In Free Exploration a supply-limited trial can proceed at the lower equilibrium pressure. The combined tank-and-chamber gas has constant mass and no external volume change during this idealized preparation. At equal initial and final temperature its total internal energy is unchanged. The displayed valve pulse illustrates the charge event. The model does not resolve flow timing, plumbing losses, or the transient temperature.

After isolation the chamber is a closed ideal-gas system. $V=V_0+Ax$ and $PV^n$ stays constant. Pressures are absolute. Heat is positive into the gas, and boundary work is positive out of the gas. The first law is $Q=\Delta U+W_b$, where $W_b=\int P\,dV$. Boundary work supplies useful load work, work against back pressure, friction and damping losses, and piston kinetic energy. RK4 integrates forward motion to full travel, zero velocity after breakaway, or eight seconds. A timeout may occur while the piston is still moving.

The antenna and solar array reach 75° and 90° at full travel. The boom follows rod travel one-to-one. Equivalent loads and masses represent the reflected linkage at the rod. Joint torque, variable mechanical advantage, reverse motion, latch rebound, and structural impact are outside model scope. The educational mission limits are hypothetical. Qualified runs earn 70 points plus up to 30 for unused initial pressure–volume allocation.

## Tests

```sh
python test_physics.py
python test_missions.py
python test_workstations.py
```

The first suite requires NumPy. The other two use Streamlit AppTest. To test the renderer and schematic adapter in a browser independently of Streamlit, install Playwright and a Chromium runtime, then run `python test_browser.py`. Set `AME310_CHROMIUM` to a specific Chromium binary if needed. The browser suite exercises the rendered controls and trigger payloads. A live Streamlit review is still needed to verify component-to-session wiring and the complete workstation layout. See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for verification results.

## Files

- `app.py` wires the workstations and renders Plotly results.
- `physics.py` contains the isolated expansion solver, charge model, shared mission inputs, and requirement checks.
- `mission_control.py` handles the flight sequence, schematic commands, transfers, and debrief.
- `workstations.py` contains Laboratory and Design Review.
- `station.html` and `station_view.py` render and populate the shared pneumatic schematic and playback panel.
- `home.py` renders the existing workstation selector.

Educational simulation only.
