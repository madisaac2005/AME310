"""Mission workstation. All engineering results come from app.simulate."""
import json
from pathlib import Path

import numpy as np
import streamlit as st

PLAYER_VERSION = 3
PHASES = ("Briefing", "Design", "Preflight", "Deployment", "Debrief")


def advance(step, operation=0):
    ss = st.session_state
    ss.phase, ss.operation = step, operation
    ss.revision += 1


def begin():
    ss = st.session_state
    ss.design = ss.initial.copy()
    ss.history = []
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

    adjust("Regulator · kPa absolute", "pressure", 30, 550, 5)
    adjust("Bore · mm", "diameter", 10, 40)
    adjust("Initial chamber · cm³", "volume", 10, 120, 5)
    adjust("Damping · N·s/m", "damping", 0., 180., 5.)
    with st.expander("Gas, supply & friction"):
        choose("Gas","gas",list(gases))
        choose("Expansion","process",["Isentropic","Polytropic","Isothermal"])
        if c["process"]=="Polytropic":
            adjust("Fraction of γ − 1 · %","poly_fraction",0,100,5)
        adjust("Tank · kPa absolute","supply",100,1100,10)
        adjust("Temperature · K","temperature",270,340,5)
        adjust("Friction · N","friction",0.,15.,.5)


def report(c,m,r,checks,plots):
    ss=st.session_state
    passed = r["status"]=="Completed" and all(row[1] for row in checks)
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
    if not passed:
        if r["status"]!="Completed":
            st.write("Increase initial thrust or reduce friction." if r["initial_margin"]<=0 else
                     "Check late-stroke pressure. A larger initial volume slows the pressure drop. Excessive damping can also delay arrival.")
        if any(not row[1] and "velocity" in row[0] and row[2]!="Unavailable" for row in checks):
            st.write("Increase damping or lower the setpoint to reduce speed. Check that the rod still reaches the latch.")
        if r["t"][-1]>m["timemax"]:
            st.write("Reduce damping or raise thrust to shorten the stroke time.")
    else:
        st.write("Try a smaller charge. Qualification earns 70 points and the unused fraction of the P₀V₀ budget earns up to 30 more.")
    st.dataframe([dict(Check=name,Status="PASS" if ok else "FAIL",Actual=value,Limit=limit,Margin=margin)
                  for name,ok,value,limit,margin in checks], hide_index=True)
    st.markdown("#### Energy accounting")
    st.write(f'Gas work **{r["Wb"][-1]:.3f} J** · Load work **{r["Wload"][-1]:.3f} J** · Heat in **{r["Q"][-1]:.3f} J** · ΔU **{r["dU"][-1]:.3f} J**')
    st.caption(f'P {c["pressure"]} → {r["P"][-1]/1000:.1f} kPa  ·  T {c["temperature"]} → {r["T"][-1]:.1f} K  ·  Final gas thrust {r["Fgas"][-1]:.2f} N against {r["Fres"][-1]:.2f} N resistance.')
    if r["x"][-1]>0:
        iso=r["P"][0]*r["V"][0]*np.log(r["V"][-1]/r["V"][0])
        st.info(f'Your prediction was {ss.prediction}. At the same starting state and achieved volume, isothermal expansion gives the most work ({iso:.3f} J). Heat entering the gas maintains temperature and pressure stays higher than on a cooling path. A polytrope with n = 1 ties it.')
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
    phase,op=ss.phase,ss.operation
    rail=[]
    for i,label in enumerate(PHASES):
        color="#53d8ff" if phase==i else "#5ee8b6" if phase>i else "#94aaca"
        rail.append(f'<div style="flex:1;border-top:2px solid {color};color:{color};padding:8px 0;font:600 clamp(10px,1vw,14px) monospace">0{i+1} / {label.upper()}</div>')
    st.markdown('<div style="display:flex;gap:10px;flex-wrap:wrap">'+"".join(rail)+'</div>',unsafe_allow_html=True)
    left,right=st.columns([1,4] if phase==3 else [1,3.15],gap="medium")
    with left:
        if phase==0:
            ss.target=st.selectbox("Flight assignment",list(missions),index=list(missions).index(ss.target))
        else:
            st.markdown("#### "+ss.target.split(" | ")[1])
        m=missions[ss.target]
        if ss.target in ss.bests:
            st.caption(f"Prior qualification　·　Best {ss.bests[ss.target]}/100")
        if phase==0:
            ss.initial={**baseline,**m["reference"],**{k:m[k] for k in ("load","stroke","mass")},"supply":600}
            # Start with an underdamped or undersized system for diagnosis.
            ss.initial["damping"]=15.
            st.caption(m["level"].upper()+"   /   ORBITAL VACUUM")
            st.write(m["description"])
            st.markdown("**Target**　"+{"antenna":"Raise the antenna 75°","solar":"Unfold both wings 90°","boom":"Extend the sensor 180 mm"}[m["kind"]])
            st.button("Begin design →",on_click=begin,type="primary",width="stretch")
            st.caption("The starting design has low damping. Protect the latch from a hard arrival while using as little charge as possible.")
        c=ss.initial if not phase else ss.design
        if phase==1:
            controls(c,gases)
            action("Review preflight →",2)
        if phase:
            ss.flight_design=(ss.target,c.copy())
        r=simulate(c)
        checks=evaluate(c,r,m)
        reserve=c["supply"]-c["pressure"]*(1+c["volume"]/100)
        faults=[]
        if reserve<0:
            faults.append("Insufficient supply. Raise tank pressure or reduce chamber volume or setpoint.")
        if c["pressure"]>m["pmax"]:
            faults.append("Regulator exceeds the chamber pressure rating.")
        if c["volume"]>m["vmax"]:
            faults.append("Initial volume exceeds the packaging limit.")
        if phase==2:
            st.caption("CHARGE SEQUENCE   /   "+str(op)+" OF 3")
            for fault in faults:
                st.error(fault)
            if r["initial_margin"]<=0:
                st.warning("No breakaway thrust. You may run a failed-start trial.")
            if op==0:
                st.write("Check the supply margin, then open V1 to feed the regulator.")
                action("Open isolation valve",2,1,bool(faults))
            elif op==1:
                st.write("Pulse V2 to charge the latched cylinder. It closes automatically.")
                action("Charge chamber",2,2)
            elif op==2:
                st.write("Close V1 to isolate the tank before releasing the load.")
                action("Isolate reservoir",2,3)
            else:
                st.success("Charge trapped · both valves closed")
                prediction=st.radio("Which path gives more work for the same initial state and larger final volume?",["Isothermal","Isentropic"],index=None,key=f"prediction_{ss.revision}")
                if prediction:
                    ss.prediction=prediction
                action("Arm deployment",3,3,prediction is None)
        if phase==3:
            if op==3:
                st.write("Latch armed. Release to run the isolated expansion.")
                action("Release latch",3,4)
            else:
                st.write("Inspect the trajectory or replay at real speed. Sim shows elapsed physical time.")
                if len(r["t"])==1:
                    st.error("Failed to start · no motion to replay")
                action("Review debrief →",4,4)
                if not all(row[1] for row in checks):
                    action("Adjust and retry",1,primary=False)
        if phase==4:
            action("Refine design",1)
            st.caption("This configuration is available in Design Review.")
            st.caption(f'Attempt {len(ss.history)+(ss.get("logged")!=ss.revision)}  /  Same mission')
        if phase in (2,3) and op<4:
            action("Return to design",1,primary=False)
        if phase:
            action("Reset to briefing",0,primary=False)
    with right:
        replay=op==4
        problem=bool(faults) or (replay and not all(row[1] for row in checks))
        label=("LIMIT HOLD" if faults else "DESIGN PREVIEW" if phase==1 else
               "ISOLATED" if not op else "SUPPLY OPEN" if op==1 else "CHARGED" if op==2 else
               "SEALED" if phase==2 else "ARMED" if op==3 else "REVIEW REQUIRED" if problem else "QUALIFIED")
        st.markdown(f'**{m["stroke"]} mm stroke**　 /　 {m["load"]} N load　 /　 {m["mass"]} kg moving mass')
        diagram(c,m,r,label,op in (1,2),op>=2,replay,problem)
        if replay and problem:
            failed=[f"{name.replace('Maximum ','').replace('Minimum ','')} {actual} (limit {limit})"
                    for name,ok,actual,limit,_ in checks if not ok and actual!="Unavailable"]
            st.warning("Not qualified　·　"+"　/　".join(failed))
        if phase in (1,2):
            st.write(f'**Breakaway margin {r["initial_margin"]:+.2f} N**　 ·　 Charge {r["gas_mass"]*1e6:.1f} mg　 ·　 Supply margin {reserve:+.1f} kPa')
            if phase==1 and faults:
                st.warning(" ".join(faults))
        if phase==4:
            report(c,m,r,checks,plots)
        else:

            st.markdown(f'**Limits**　 {m["pmax"]} kPa   /   {m["vmax"]} cm³　 ·　 Peak {m["peakmax"]} m/s　 /　 Arrival {m["speedmax"]} m/s　 /　 {m["timemax"]} s')
    with st.expander("Model assumptions & equations"):
        st.latex(r"m_g=\frac{P_0 V_0}{RT_0},\quad V=V_0+Ax,\quad P=P_0(V_0/V)^n,\quad Q=\Delta U+\int P\,dV")
        st.write("The evacuated chamber and rigid 100 cm³ tank equilibrate thermally at the selected temperature during ideal charging. Tank pressure drops by P₀V₀/Vtank. The combined gas has zero change in internal energy with the latch fixed. No line volume, regulator loss or fill time is resolved. Supply margin is remaining tank pressure above the setpoint.")
        st.write("After isolation, the solver integrates forward motion in vacuum with constant load, dry friction and viscous damping. Antenna and array angles scale linearly to 75° and 90° at full travel. The boom moves one-to-one. Equivalent loads represent the mechanism at the rod. Reset starts a new independent trial.")

def diagram(c, m, r, mode, opened=False, charged=False, replay=False, warning=False, lab=False):
    # Preserve the first, peak-speed and terminal samples, even for a failed start.
    idx = np.unique(np.r_[np.linspace(0,len(r["t"])-1, min(360,len(r["t"])),dtype=int),
                          np.argmax(r["v"])]) if replay else [0]
    frames = np.column_stack([r[k][idx]*scale for k,scale in zip(
        ("t","x","P","T","v","Fgas","Wb","V"), (1,1000,.001,1,1,1,1,1e6))])
    data = dict(c, kind=m["kind"], frames=frames.tolist(), mode=mode,
                open=opened, charged=charged, warning=warning, auto=replay, lab=lab, status=r["status"], replay=replay,
                peak=m.get("peakmax"),arrival=m.get("speedmax"),deadline=m.get("timemax"),
                resistance=r["Fres"][idx].tolist(),
                tank=round(c.get("supply",600)-(c["pressure"]*c["volume"]/100 if charged else 0),1))
    template = Path(__file__).with_name("station.html").read_text(encoding="utf8")
    st.iframe(template.replace("__DATA__", json.dumps(data,allow_nan=False)), height=(470 if replay else 320) if lab else (538 if replay else 440),
              alt="Interactive pneumatic circuit and deployment telemetry")

