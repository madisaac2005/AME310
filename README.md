# AME 310 Aerospace Actuation & Thermodynamics Lab

An interactive Streamlit lab that models how compressed gas drives a piston to deploy a spacecraft mechanism. Use the simulation to explore how pressure, temperature, actuator geometry, and mechanical resistance affect deployment.

## Run locally

Open a terminal in the `SatelliteDeployment` folder. With Python 3.12 installed, run these commands in PowerShell:

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m streamlit run app.py
```

If the app does not open automatically, open the **Local URL** shown in the terminal. Press **Ctrl+C** in the terminal to stop the app.

## Explore the lab

- **Thermodynamics & Physics Laboratory** — Choose a guided experiment or use **Free exploration** to vary the design parameters. Try changing only the piston diameter, then compare deployment completion, peak velocity, and gas expansion work.
- **Aerospace Engineering Challenge** — Select a mission, review its requirements, and adjust the design. Check the mission results to see whether the design meets the deployment, velocity, timing, and packaging limits.
- **Deployment visualization** — Use **Play**, **Pause**, **Reset**, or the time slider to inspect the piston and spacecraft mechanism at different points in the simulation. The schematic bore height changes with the selected piston diameter.

The analysis tabs cover thermodynamics, dynamics, energy conservation, design comparison, and model verification. The engineering interpretation connects the calculated results to the design choices.

## Project files

- `app.py` — Streamlit interface, physics model, animation, and mission evaluation.
- `requirements.txt` — Python packages needed to run the app.
- `.streamlit/config.toml` — Navy and blue theme settings.

*Educational simulation. Mission requirements are hypothetical and the actuator drawing is schematic.*