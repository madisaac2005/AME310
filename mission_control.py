"""Mission workstation. All engineering results come from app.simulate."""
import json
from uuid import uuid4
from functools import partial

import numpy as np
import streamlit as st

from station_view import TEMPLATE, STATION_CSS, STATION_HTML, STATION_COMPONENT_JS, station_payload

from physics import (
    charge_plan, flight_commands, mission_design,
    preflight_faults, revised_mission,
)
PHASES = ("Briefing", "Design", "Preflight", "Deployment", "Debrief")


def advance(step, operation=0):
    ss = st.session_state
    if step == 1 and ss.phase in (3,4):
        ss.prior_run = ss.get("last_run")
    if step != ss.phase:
        ss.flight_view_id = uuid4().hex
    ss.phase, ss.operation = step, operation
    ss.revision += 1
    ss.pop("circuit_selection", None)


def begin():
    ss = st.session_state
    ss.design = ss.initial.copy()
    ss.history = []
    ss.pop("last_run", None)
    ss.pop("prior_run", None)
    advance(1)


def action(label, step, op=0, disabled=False, primary=True):
    st.button(label, on_click=advance, args=(step,op), disabled=disabled,
              type="primary" if primary else "secondary", width="stretch")


def controls(c, gases):
    # Widget state is transient when switching views. Keep a separate design.
    prefix = str(st.session_state.revision)
    def choose(label, field, values):
        c[field] = st.selectbox(label,values,index=values.index(c[field]),key=prefix+field)

    def adjust(label, field, low, high, step=1):
        c[field] = st.slider(label,low,high,c[field],step,key=prefix+field)

    adjust("Regulator · kPa absolute", "pressure", 10, 800, 1)
    adjust("Bore · mm", "diameter", 8, 50)
    adjust("Initial chamber · cm³", "volume", 5, 160, 5)
    adjust("Damping · N·s/m", "damping", 0., 200., 5.)
    with st.expander("Gas, supply & friction"):
        choose("Gas","gas",list(gases))
        choose("Expansion","process",["Isentropic","Polytropic","Isothermal"])
        if c["process"]=="Polytropic":
            adjust(f'Fraction of γ − 1 · % (n = {1 + c["poly_fraction"] / 100 * (gases[c["gas"]]["gamma"] - 1):.3f})',"poly_fraction",0,100,5)
        adjust("Tank · kPa absolute","supply",100,1200,10)
        adjust("Temperature · K","temperature",200,500,5)
        adjust("Friction · N","friction",0.,40.,.5)


def go_to(station):
    st.session_state.station = station
    st.session_state.station_nav = station


def send_design(station, target, cfg):
    key = "lab_import" if station == "Laboratory" else "review_import"
    st.session_state[key] = (target, cfg.copy())
    if station == "Laboratory":
        st.session_state.last_lab = "Free Exploration"
    go_to(station)


def apply_flight(target, cfg):
    ss = st.session_state
    if ss.get("target") == target and ss.get("phase", 0) > 0:
        ss.design = revised_mission(ss.design, cfg)
        ss.flight_design = (target, ss.design.copy())
        ss.flight_notice = "Revised design applied. Run preflight again before release."
        advance(1)
        go_to("Mission Control")


def flight_transfer(target, cfg):
    ss = st.session_state
    flight = ss.get("flight_design")
    if flight:
        st.button("Return to Mission Control", on_click=go_to,
                  args=("Mission Control",), width="stretch")
        if flight[0] == target and ss.get("phase", 0) > 0:
            st.caption("Applying replaces the mission gas, process, setpoint, chamber size, bore, damping, friction, and temperature. Stored-gas trials also transfer tank pressure. The assignment keeps its own tank size, back pressure, load, stroke and moving mass.")
            st.button("Apply revised design", on_click=apply_flight,
                      args=(target, cfg.copy()), width="stretch")


def operate(component, mission, revision, target):
    ss = st.session_state
    if ss.station != "Mission Control" or revision != ss.revision or target != ss.target:
        return
    if isinstance(component, dict):
        value = component.get("setpoint")
        if ss.phase == 2 and ss.operation < 2 and type(value) is int and 10 <= value <= 800:
            ss.design["pressure"] = value
            ss.revision += 1
            ss.circuit_selection = "regulator"
        return
    if component == "regulator" and ss.phase == 2 and ss.operation < 2:
        ss.circuit_selection = component
        return
    faults = preflight_faults(ss.design, mission)
    moves = flight_commands(ss.phase, ss.operation, bool(faults))
    if component in moves:
        advance(*moves[component])
        ss.circuit_selection = component


def command_button(label, component, mission, enabled, primary=True):
    ss = st.session_state
    st.button(label, on_click=operate, args=(component, mission, ss.revision, ss.target),
              disabled=not enabled, type="primary" if primary else "secondary", width="stretch")


def update_setpoint(key):
    ss = st.session_state
    if ss.phase == 2 and ss.operation < 2:
        ss.design["pressure"] = ss[key]


def circuit_event(mission):
    ss = st.session_state
    result = ss.get("flight_circuit")
    event = getattr(result, "command", None)
    if isinstance(event, dict) and isinstance(event.get("component"), (str, dict)):
        operate(event["component"], mission, event.get("revision"), event.get("target"))


def energy_accounting(result):
    st.latex(r"Q- W_b = \Delta U,\qquad W_b = \int_{V_0}^{V} P\,dV")
    st.caption("The system is the trapped chamber gas during expansion. Heat into the gas and work out of the gas are positive. The mechanical balance includes work against back pressure, energy dissipated by friction and damping, and kinetic energy immediately before the end stop.")
    quantities = {
        "Boundary work": "Wb", "Internal energy change": "dU", "Heat into gas": "Q",
        "Useful load work": "Wload", "Back-pressure work": "Wext",
        "Friction loss": "Wfriction", "Damping loss": "Wd",
        "Kinetic energy": "KE", "Mechanical balance residual": "residual",
    }
    st.table([{"Quantity": label, "Energy (J)": f'{result[key][-1]:.5g}'}
              for label, key in quantities.items()])


def diagnosis(c, m, r, checks):
    tips = []
    area = r["area"]
    threshold = c["external"] + (c["load"] + c["friction"]) / (1000 * area)
    if r["status"] == "Failed to start":
        tips.append(f'Breakaway failed at {r["P"][0]/1000:.1f} kPa. This bore needs more than {threshold:.1f} kPa to overcome load and friction. Raise the setpoint within the rating or increase the bore.')
    elif r["status"] == "Stalled":
        tips.append(f'The rod stopped at {r["x"][-1]*1000:.1f} mm of {m["stroke"]} mm. Chamber pressure fell to {r["P"][-1]/1000:.1f} kPa, with {r["Fgas"][-1]:.2f} N thrust against {r["Fres"][-1]:.2f} N resistance. More initial volume slows the pressure drop, within the packaging limit.')
    elif r["status"] != "Completed":
        tips.append(f'The solver reached {r["t"][-1]:.2f} s at {r["x"][-1]*1000:.1f} mm of {m["stroke"]} mm. Final velocity was {r["v"][-1]:.3f} m/s with {r["Fgas"][-1]:.2f} N thrust and {r["Fres"][-1]:.2f} N resistance. Check late-stroke pressure and damping.')
    failed = {name for name, passed, *_ in checks if not passed}
    if "Maximum peak velocity" in failed or (
        "Maximum terminal velocity" in failed and r["status"] == "Completed"
    ):
        speed = "arrival" if "Maximum terminal velocity" in failed and r["status"]=="Completed" else "peak"
        actual, limit = (r["v"][-1], m["speedmax"]) if speed=="arrival" else (r["peak_velocity"], m["peakmax"])
        tips.append(f"The gas accelerated the load to an excessive {speed} speed ({actual:.3f} m/s vs {limit:g} m/s). Increase damping or reduce the setpoint, then recheck travel and time.")
    if "Maximum deployment time" in failed and r["t"][-1] > m["timemax"]:
        tips.append(f'The run exceeded the {m["timemax"]:g} s deadline. Reduce damping or retain more pressure over the stroke while checking the speed limits.')
    tips.extend(preflight_faults(c, m))
    return tips


def report(c,m,r,checks,plots):
    ss=st.session_state
    completed = r["status"] == "Completed"
    passed = completed and all(row[1] for row in checks)
    score = round(70+30*(1-c["pressure"]*c["volume"]/(m["pmax"]*m["vmax"]))) if passed else 0
    result = dict(Attempt=len(ss.history)+1, Outcome="Qualified" if passed else r["status"] if r["status"]!="Completed" else "Limit exceeded",
                  Score=score, Gas=c["gas"], Process=c["process"], kPa=c["pressure"],
                  **{"Bore (mm)":c["diameter"],"V₀ (cm³)":c["volume"],"Damping":c["damping"],
                     "Travel (%)":round(r["progress"],1),"Work (J)":round(r["Wb"][-1],3)})
    if ss.get("logged")!=ss.revision:
        if passed and score > ss.bests.get(ss.target,0):
            ss.bests[ss.target]=score
            st.toast(f"Session best · {ss.target.split(' | ')[1]} · {score}/100",icon=":material/check_circle:")
        ss.history.append(result)
        ss.logged=ss.revision
    (st.success if passed else st.error)(f'{result["Outcome"]}  ·  {score}/100  ·  {r["progress"]:.1f}% travel')
    st.write(f'**Mechanical travel**　{r["x"][-1]*1000:.2f} / {m["stroke"]} mm　·　{r["status"]}')
    if not passed:
        for tip in diagnosis(c, m, r, checks):
            st.write(tip)
    else:
        st.write("Try a smaller charge. Qualification earns 70 points and the unused fraction of the P₀V₀ budget earns up to 30 more.")
    st.dataframe([dict(Requirement=name, Required=limit, Actual=value,
                       Status="PASS" if ok else "FAIL", Margin=margin)
                  for name,ok,value,limit,margin in checks], hide_index=True)
    with st.expander("Energy accounting"):
        energy_accounting(r)
    st.caption(f'P {c["pressure"]} → {r["P"][-1]/1000:.1f} kPa  ·  T {c["temperature"]} → {r["T"][-1]:.1f} K  ·  Final gas thrust {r["Fgas"][-1]:.2f} N against {r["Fres"][-1]:.2f} N resistance.')
    if r["x"][-1]>0:
        iso=r["P"][0]*r["V"][0]*np.log(r["V"][-1]/r["V"][0])
        st.info(f'At the same starting state and achieved volume, isothermal expansion gives the most work ({iso:.3f} J). Heat entering the gas maintains temperature and pressure stays higher than on a cooling path. A polytrope with n = 1 ties it.')
    else:
        st.info("No motion means no boundary work. Over a nonzero expansion, isothermal gas retains more pressure at the same volume than isentropic gas.")
    with st.expander("Pressure–volume path and telemetry"):
        st.plotly_chart(plots(r),width="stretch")
    st.dataframe(ss.history,hide_index=True)


def console(missions, baseline, gases, simulate, evaluate, plots):
    ss=st.session_state
    ss.setdefault("bests",{})
    ss.setdefault("phase",0)
    ss.setdefault("revision",0)
    ss.setdefault("operation",0)
    ss.setdefault("target",next(iter(missions)))
    ss.setdefault("flight_view_id", uuid4().hex)
    phase,op=ss.phase,ss.operation
    rail=[]
    for i,label in enumerate(PHASES):
        color="#53d8ff" if phase==i else "#5ee8b6" if phase>i else "#94aaca"
        rail.append(f'<div style="flex:1;border-top:2px solid {color};color:{color};padding:8px 0;font:600 clamp(10px,1vw,14px) monospace">0{i+1} / {label.upper()}</div>')
    st.markdown('<div style="display:flex;gap:10px;flex-wrap:wrap">'+"".join(rail)+'</div>',unsafe_allow_html=True)
    left,right=st.columns([1,4] if phase in (2,3) else [1,3.15],gap="small")
    with (left.expander("Panel controls", expanded=False) if phase==2 else left):
        if phase==0:
            ss.target=st.selectbox("Flight assignment",list(missions),index=list(missions).index(ss.target))
        else:
            st.markdown("#### "+ss.target.split(" | ")[1])
        m=missions[ss.target]
        if ss.target in ss.bests:
            st.caption(f"Prior qualification　·　Best {ss.bests[ss.target]}/100")
        if phase==0:
            ss.initial=mission_design(baseline,m)
            # Start with an underdamped or undersized system for diagnosis.
            ss.initial["damping"]=15.
            st.caption(m["level"].upper()+"   /   ORBITAL VACUUM")
            st.write(m["description"])
            st.markdown("**Target**　"+{"antenna":"Raise the antenna 75°","solar":"Unfold both wings 90°","boom":"Extend the sensor 180 mm"}[m["kind"]])
            st.button("Begin design →",on_click=begin,type="primary",width="stretch")
            st.caption("The starting design has low damping. Protect the latch from a hard arrival while using as little charge as possible.")
        c=ss.initial if not phase else ss.design
        if phase==1:
            if notice := ss.pop("flight_notice", None):
                st.success(notice)
            controls(c,gases)
            action("Review preflight →",2)
        if phase:
            ss.flight_design=(ss.target,c.copy())
        r=simulate(c)
        checks=evaluate(c,r,m)
        reserve = charge_plan(c)["headroom"]
        faults = preflight_faults(c, m)
        if phase == 2 and op < 2:
            st.markdown("**Pressure regulator**")
            key = f"preflight_p_{ss.revision}"
            st.slider("Preflight setpoint · kPa absolute", 10, 800, c["pressure"], 1,
                      key=key, on_change=update_setpoint, args=(key,))
        if phase==2:
            st.caption(f"CHARGE  {op}/3   ·   Supply margin {reserve:+.1f} kPa")
            for fault in faults:
                st.error(fault)
            if r["initial_margin"]<=0:
                st.warning("No breakaway thrust. You may run a failed-start trial.")
            if op==0:
                st.write("Select V1 to feed the regulator. Use PR to adjust the setpoint.")
                command_button("Open isolation valve","isolation",m,not faults)
            elif op==1:
                st.write("Pulse V2 to charge the latched cylinder. It closes automatically.")
                command_button("Charge chamber","fill",m,not faults)
                command_button("Close isolation valve","isolation",m,True,primary=False)
            elif op==2:
                st.write("Close V1 to isolate the tank before releasing the load.")
                command_button("Isolate reservoir","isolation",m,True)
            else:
                st.success("Charge trapped · both valves closed")
                st.caption("Release on the circuit or arm here first.")
                action("Arm deployment",3,3,bool(faults))
        if phase==3:
            if op==3:
                st.write("Latch armed. Release to run the isolated expansion.")
                command_button("Release latch","latch",m,not faults)
            else:
                st.write("Latch released. Jump to peak speed or arrival to inspect the run.")
                if len(r["t"])==1:
                    st.error("Failed to start · no motion to replay")
                action("Review debrief →",4,4)
                if not all(row[1] for row in checks):
                    action("Adjust and retry",1,primary=False)
        if phase==4:
            action("Refine design",1)
            st.caption(f'Attempt {len(ss.history)+(ss.get("logged")!=ss.revision)}  /  Same mission')
        if phase in (2,3) and op<4:
            action("Return to design",1,primary=False)
        if phase in (1, 4) or (phase == 3 and op == 4):
            st.button("Investigate in Laboratory", on_click=send_design,
                      args=("Laboratory", ss.target, c.copy()), width="stretch")
            st.button("Compare in Design Review", on_click=send_design,
                      args=("Design Review", ss.target, c.copy()), width="stretch")
        if phase:
            action("Reset to briefing",0,primary=False)
    with right:
        replay=op==4
        problem=bool(faults) or (replay and not all(row[1] for row in checks))
        label=("LIMIT HOLD" if faults else "DESIGN PREVIEW" if phase==1 else
               "ISOLATED" if not op else "SUPPLY OPEN" if op==1 else "CHARGED" if op==2 else
               "SEALED" if phase==2 else "ARMED" if op==3 else "REVIEW REQUIRED" if problem else "QUALIFIED")
        st.markdown(f'**{m["stroke"]} mm stroke**　 /　 {m["load"]} N load　 /　 {m["mass"]} kg moving mass')
        interactive = phase == 2 or (phase == 3 and op == 3)
        command_data = None
        if interactive:
            moves = flight_commands(phase, op, bool(faults))
            command_data = dict(
                commands=list(moves), selected=ss.get("circuit_selection"),
                regulator=phase == 2 and op < 2, revision=ss.revision, target=ss.target,
                fault=" ".join(faults), margin=float(reserve), operation=op,
            )
        diagram(c,m,r,label,op in (1,2),op>=2,replay,problem,
                command_data=command_data, on_command=partial(circuit_event, m),
                fill_pulse=phase==2 and op==2, latch_visible=phase in (2,3))
        if replay:
            current = (f'{1000*r["x"][-1]:.2f} mm',
                       f'{r["v"][-1]:.3f} m/s' if r["status"]=="Completed" else "No arrival",
                       f'{r["t"][-1]:.4f} s' if r["status"]=="Completed" else "No arrival")
            ss.last_run = (ss.target, current)
            previous = ss.get("prior_run")
            if phase==3 and previous and previous[0]==ss.target:
                limits = (f'≥ {m["stroke"]} mm', f'≤ {m["speedmax"]} m/s', f'≤ {m["timemax"]} s')
                st.caption("Previous → Current / Limit")
                for col, name, old, new, limit in zip(st.columns(3), ("Travel","Arrival speed","Time"), previous[1], current, limits):
                    col.markdown(f"**{name}** · {old} → **{new}** / {limit}")
        if replay and problem:
            failed=[f"{name.replace('Maximum ','').replace('Minimum ','')} {actual} (limit {limit})"
                    for name,ok,actual,limit,_ in checks if not ok and actual!="Unavailable"]
            st.warning(f'Mechanical travel {r["progress"]:.1f}% · Not qualified · '+(" / ".join(failed) or r["status"]))
            if phase==3:
                tips=diagnosis(c,m,r,checks)
                if tips:
                    st.caption(tips[0])
        if phase==1:
            st.write(f'**Breakaway margin {r["initial_margin"]:+.2f} N**　 ·　 Charge {r["gas_mass"]*1e6:.1f} mg　 ·　 Supply margin {reserve:+.1f} kPa')
            if faults:
                st.warning(" ".join(faults))
        if phase==4:
            report(c,m,r,checks,plots)
        else:
            st.markdown(f'**Limits**　 {m["pmax"]} kPa   /   {m["vmax"]} cm³　 ·　 Peak {m["peakmax"]} m/s　 /　 Arrival {m["speedmax"]} m/s　 /　 {m["timemax"]} s')
    with st.expander("Model assumptions & equations"):
        st.latex(r"m_g=\frac{P_0 V_0}{RT_0},\quad V=V_0+Ax,\quad P=P_0(V_0/V)^n,\quad Q=\Delta U+\int P\,dV")
        st.write("The evacuated chamber and rigid 100 cm³ tank equilibrate thermally at the selected temperature during ideal charging. Tank pressure drops by P₀V₀/Vtank. The combined gas has zero change in internal energy with the latch fixed. No line volume, regulator loss or fill time is resolved. Supply margin is remaining tank pressure above the setpoint.")
        st.write("After isolation, the solver integrates forward motion in vacuum with constant load, dry friction and viscous damping. Antenna and array angles scale linearly to 75° and 90° at full travel. The boom moves one-to-one. Equivalent loads represent the mechanism at the rod. Reset starts a new independent trial.")

def diagram(c, m, r, mode, opened=False, charged=False, replay=False, warning=False, lab=False,
            *, command_data=None, on_command=None, fill_pulse=False, latch_visible=False,
            preparation=None, chart=None):
    data = station_payload(c, m, r, mode, opened, charged, replay, warning, lab,
                           command_data=command_data, fill_pulse=fill_pulse,
                           latch_visible=latch_visible, preparation=preparation, chart=chart)
    if not lab:
        ss = st.session_state
        data["flight"] = dict(phase=ss.phase, view_id=ss.flight_view_id)
        if replay:
            data["flight"]["speed_fail"] = r["status"]=="Completed" and bool(
                r["peak_velocity"] > m["peakmax"]+1e-9 or r["v"][-1] > m["speedmax"]+1e-9)
        if replay and len(r["t"])>1:
            events = {}
            peak = int(np.argmax(r["v"]))
            if r["v"][peak] > 0:
                events["Peak speed"] = float(r["t"][peak])
            if r["status"] == "Completed":
                events["Arrival"] = float(r["t"][-1])
            data["flight"]["events"] = events
    if command_data is not None:
        circuit(data=data, key="flight_circuit", height=448, on_command_change=on_command)
    else:
        st.iframe(TEMPLATE.replace("__DATA__", json.dumps(data,allow_nan=False)),
                  height=555 if replay and data["standalone"] else 540 if replay else 440,
                  alt="Interactive pneumatic circuit and deployment telemetry")


circuit = st.components.v2.component(
    "ame310_flight_circuit", css=STATION_CSS, html=STATION_HTML,
    js=STATION_COMPONENT_JS,
)
