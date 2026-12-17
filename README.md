# Aero Actuation & TD Lab | AME 310

Design a stored-gas actuator for a spacecraft, prepare the pneumatic circuit and release the latch. The same trajectory drives the rod, payload, pressure–volume marker and instruments.

## Run

Use Python 3.12 in the repository root.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
python test_missions.py
python test_workstations.py
```

For a separate Streamlit Community Cloud preview, choose madisaac2005/AME310, branch mission-control-redesign, entry point app.py and Python 3.12. Keep the original deployment on its existing branch.

## First flight

1. Open Mission Control from Home and choose the antenna. Inspect the tank and valves directly in the diagram.
2. Begin design. Check breakaway force, charge inventory and supply margin. Damping trades speed against deployment time. Expand Gas, supply & friction to change gas or process.
3. Review preflight. Clear hard limits, open V1, pulse V2 and close V1. Predict which expansion delivers more work.
4. Arm and release. Pause or scrub the calculated path. The clock shows physical time even during slowed playback.
5. Review the debrief. Compare useful work with gas work, then refine the design. Reset to briefing starts a fresh assignment. Attempts are session-local.

Home opens three workstations. Qualified scores and mission progress persist in the current Streamlit session. Reloading or starting another session can reset progress.

The Laboratory offers guided trials, Pressure vs. Load and Free Exploration. In Pressure vs. Load keep the 20 mm bore, 150 kPa absolute initial pressure and default resistance settings. Compare 5 N, 35 N and 100 N loads to see full travel, a partial stroke and a failed start. The displayed threshold is for initial motion only. The force arrows share a scale within each run.

The player interpolates between sampled trajectory points for smooth display. The simulation clock uses physical seconds. Auto stretches short runs to about five seconds. The brief valve pulse illustrates a discrete charge event, with no inferred mass flow or valve timing. Reduced-motion preferences disable automatic playback and decorative movement.

The guided lab includes four prediction-led trials. Commit a prediction, choose a test setting, run the experiment and compare the paths. Pin a free run before changing inputs to retain a reference. Expand the verification panel for a time-step check and energy accounting.

Design Review compares two candidates for the same payload. Import the latest flight settings into A or edit either design directly. Check margins and compare curves. The optional optimizer searches a limited set of pressure and damping combinations for lower gas mass or shorter time. Applying a suggestion changes only the selected review candidate.

Use Split, Circuit or Spacecraft in Mission Control. On narrow screens switch between the two detailed views. Animation shows illustrative linkage geometry. Piston displacement drives the ideal travel ratio, with no separate joint-force or torque calculation.

## Model scope

The mission circuit has no compressor. An ideal regulator charges an evacuated, latched chamber from a rigid 100 cm³ reservoir. Both start and finish the preparation step at the selected gas temperature. For the combined fixed gas inventory, no external boundary moves and total internal energy is unchanged. Ideal-gas mass conservation gives a tank pressure drop of P₀V₀/Vtank. The remaining tank pressure must reach the setpoint. No filling transient, valve flow, plumbing losses or dead volumes are predicted.

The isolated cylinder uses the original ideal-gas model with absolute pressures, constant specific heats and V = V₀ + Ax. PVⁿ is constant. The thermal path sets n to 1, γ or an interpolated value. Q = ΔU + boundary work. Forward RK4 dynamics include vacuum back pressure, payload resistance, friction and viscous damping. Useful work is load times travel. The solver stops at the stroke limit, stall or eight seconds. A timeout does not prove permanent stall.

Antenna rotation (75°), array opening (90°) and boom extension (180 mm) follow normalized rod travel with constant equivalent loads and moving masses. These are ideal kinematic mappings. No hinge dynamics, structural impacts or latch rebound are resolved. All limits are hypothetical. Qualified runs earn 70 points plus up to 30 for unused P₀V₀ allowance relative to the product of chamber limits. This proxy measures pressure–volume allocation, not efficiency. Failed runs earn zero.

## Files

- app.py contains the solver, legacy lab and workstation routing.
- mission_control.py manages operations, state, preparation checks and debrief.
- station.html draws the interactive SVG schematic and calculated samples in a Streamlit iframe.
- workstations.py contains the lab and comparative design review.
- test_missions.py and test_workstations.py run simulated Streamlit interactions and check the physics.
- DEVELOPMENT_STATUS.md records checks and remaining work.

Educational simulation only.
