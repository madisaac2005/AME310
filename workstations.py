"""Experiment bench and two-candidate actuator trade studies."""
from functools import partial

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from mission_control import (
    circuit, diagnosis, diagram, energy_accounting, flight_transfer, send_design,
)
from station_view import station_payload
from physics import APPLICATIONS, ISOLATED, STORED, TANK_VOLUME, bench_charge, mission_design, revised_mission

PATHS = ["Isothermal", "Polytropic", "Isentropic"]
CHANNELS = {
    "Pressure": ("P", 1e-3, "kPa"), "Temperature": ("T", 1, "K"),
    "Gas work": ("Wb", 1, "J"), "Gas thrust": ("Fgas", 1, "N"),
    "Velocity": ("v", 1, "m/s"), "Net force": ("Fnet", 1, "N"),
    "Heat": ("Q", 1, "J"), "Load work": ("Wload", 1, "J"),
    "Travel": ("x", 1000, "mm"), "Volume": ("V", 1e6, "cm³"),
    "Time": ("t", 1, "s"),
}
LESSONS = {
    "01   Expansion paths": (
        "Compare three expansions from the same initial state through the same stroke.",
        "Which path gives the most gas work?", PATHS, "Isothermal", "Gas work",
        "Heat entering the isothermal gas keeps T constant. Its pressure stays highest as volume increases, giving the largest area under the P–V curve."),
    "02   Pressure, volume & temperature": (
        "Increase the stroke of an insulated, reversible cylinder. Keep charge and bore fixed.",
        "What happens to the final temperature?", ["Rises", "Falls", "Stays constant"], "Falls", "Temperature",
        "The expanding gas transfers energy as work without heat input. Internal energy and temperature fall. For this ideal gas, TV⁽ᵞ⁻¹⁾ is constant."),
    "03   Actuator force": (
        "Increase bore at fixed pressure. Compare thrust before the piston starts to move.",
        "Doubling bore multiplies initial thrust by…", ["2", "4", "8"], "4", "Gas thrust",
        "Thrust equals pressure difference times πD²/4. A larger bore also sweeps more volume per millimeter, so pressure falls faster with travel."),
    "04   Boundary work": (
        "Vary the polytropic exponent between the two limiting paths. Keep the endpoint volume fixed.",
        "As n increases, what happens to gas work?", ["Increases", "Decreases", "Unchanged"], "Decreases", "Pressure",
        "A higher exponent gives a faster pressure drop for V > V₀. The reduced area under the curve is less boundary work. Only part of that work reaches the load."),
}
FREE = "Free Exploration"


def ribbon(title, detail):
    st.markdown(f'<div style="border-top:2px solid #45cfff;padding:9px 0;color:#62d8ff;font:600 14px monospace;letter-spacing:1px">{title} &nbsp; / &nbsp; {detail}</div>',unsafe_allow_html=True)


def graph_axes(default, key, axis="Volume"):
    col1,col2=st.columns(2)
    with col1:
        y=st.selectbox("Measurement",list(CHANNELS),index=list(CHANNELS).index(default),key=key+"Y")
    with col2:
        axes=["Volume","Travel","Time"]
        x=st.selectbox("Horizontal axis",axes,index=axes.index(axis),key=key+"X")
    return x, y


def overlay(runs, default, key, axis="Volume", selection=None):
    x,y=selection or graph_axes(default,key,axis)
    xk,xs,xu=CHANNELS[x]
    yk,ys,yu=CHANNELS[y]
    fig=go.Figure()
    for (name,r),color in zip(runs.items(),["#51ccff","#ffbc66","#63e3b5"]):
        fig.add_scatter(x=r[xk]*xs,y=r[yk]*ys,name=name,
                        mode="lines" if len(r["t"])>1 else "markers",
                        line=dict(color=color,width=2.6),
                        hovertemplate="%{y:.4g} "+yu+"<extra>"+name+"</extra>")
    fig.update_layout(height=275,margin=dict(l=15,r=18,t=32,b=10),hovermode="x unified",
                      paper_bgcolor="#0f172a",plot_bgcolor="#0c1a31",
                      legend=dict(orientation="h",y=1.16),font_color="#d9eeff",
                      xaxis_title=f"{x} ({xu})",yaxis_title=f"{y} ({yu})")
    fig.update_xaxes(gridcolor="#233951")
    fig.update_yaxes(gridcolor="#233951")
    st.plotly_chart(fig,width="stretch",key=key+"plot")


# The panel and SVG share ranges, widget state and a single solver run.
LOAD_RANGES = {"pressure": (10, 500, 5), "load": (0., 150., 1.)}
FREE_RANGES = {"pressure": (10, 800, 5), "load": (0., 200., 1.)}


def bench_input(label, field, cfg, prefix, ranges):
    key = prefix + field
    st.session_state.setdefault(key, cfg[field])
    low, high, step = ranges[field]
    widget = st.slider if ranges is LOAD_RANGES else st.number_input
    cfg[field] = widget(label, low, high, step=step, key=key)


def adjust_bench(key, prefix, ranges, source):
    ss = st.session_state
    event = getattr(ss.get(key), "adjust", None)
    if not isinstance(event, dict) or event.get("source") != source or ss.station != "Laboratory":
        return
    field, value = event.get("field"), event.get("value")
    if not isinstance(field, str) or field not in ranges or type(value) not in (int, float):
        return
    low, high, step = ranges[field]
    if low <= value <= high and (value - low) % step == 0:
        ss[prefix + field] = type(low)(value)


def bench_player(cfg, run, preparation=None, chart=None, *, free=False):
    ss = st.session_state
    prefix = "bench_input" + str(ss.get("bench_version", 0)) if free else "load_"
    key = "free_player" if free else "load_player"
    ranges = FREE_RANGES if free else LOAD_RANGES
    source = prefix + cfg.get("model", ISOLATED) + cfg.get("application", "standalone")
    status = run["status"]
    data = station_payload(cfg, {"kind": cfg.get("application", "standalone")}, run,
                           "FULL STROKE" if status == "Completed" else status.upper(),
                           charged=True, replay=True, lab=True, warning=status != "Completed",
                           preparation=preparation, chart=chart)
    data["bench"] = dict(source=source, ranges=ranges, margin=float(run["initial_margin"]))
    circuit(data=data, key=key, height=568,
            on_adjust_change=partial(adjust_bench, key, prefix, ranges, source))


def tune(c,gases,key,free=False):
    def number(label,k,lo,hi,step):
        c[k]=st.number_input(label,lo,hi,c[k],step,key=key+k)

    def choose(label,k,opts):
        c[k]=st.selectbox(label,opts,index=opts.index(c[k]),key=key+k)

    choose("Expansion","process",PATHS)
    if c["process"]=="Polytropic":
        c["poly_fraction"]=st.slider("Fraction of γ − 1 (%)",0,100,c["poly_fraction"],5,key=key+"n")
    left,right=st.columns(2)
    with left:
        label = "P₀ (kPa abs)" if free and c.get("model") == ISOLATED else "Regulator (kPa abs)"
        if free:
            bench_input(label, "pressure", c, key, FREE_RANGES)
        else:
            number(label,"pressure",10,800,5)
        number("V₀ (cm³)","volume",5,160,5)
    with right:
        number("Bore (mm)","diameter",8,50,1)
        number("Damping (N·s/m)","damping",0.,200.,5.)
    if free:
        a, b = st.columns(2)
        with a:
            number("Stroke (mm)","stroke",10,250,5)
        with b:
            bench_input("Load (N)", "load", c, key, FREE_RANGES)
        if c["model"] == STORED:
            with a:
                number("Tank (kPa abs)","supply",100,1200,10)
            with b:
                number("Tank volume (cm³)","tank_volume",5,500,5)
    with st.expander("Gas & mechanical inputs"):
        choose("Gas","gas",list(gases))
        number("T₀ (K)","temperature",200,500,5)
        number("Friction (N)","friction",0.,40.,.5)
        if free:
            number("Mass (kg)","mass",.2,8.,.1)
            number("Back pressure (kPa abs)","external",0.,150.,1.)
        else:
            number("Tank (kPa abs)","supply",100,1200,10)
    if c["process"]=="Polytropic":
        gamma = gases[c["gas"]]["gamma"]
        st.caption(f'Polytropic exponent n = {1 + c["poly_fraction"] / 100 * (gamma - 1):.3f}')


def pressure_load(baseline,simulate):
    ss=st.session_state
    panel,display=st.columns([1,3.2],gap="medium")
    with panel:
        st.markdown("#### Pressure vs. Load")
        st.caption("Find the lowest starting pressure that completes the stroke.")
        c=ss.setdefault("load_case",dict(baseline,pressure=150,diameter=20,load=20.,damping=10.))
        def adjust(label,k,lo,hi,step):
            c[k]=st.slider(label,lo,hi,c[k],step,key="load_"+k)
        bench_input("Initial pressure (kPa abs)", "pressure", c, "load_", LOAD_RANGES)
        bench_input("Mechanical load (N)", "load", c, "load_", LOAD_RANGES)
        adjust("Piston bore (mm)","diameter",10,45,1)
        adjust("Stroke (mm)","stroke",20,200,5)
        with st.expander("Chamber & resistance"):
            adjust("Initial volume (cm³)","volume",10,100,5)
            adjust("Friction (N)","friction",0.,20.,.5)
            adjust("Damping (N·s/m)","damping",0.,100.,5.)
            adjust("Back pressure (kPa abs)","external",0.,120.,5.)
        r=simulate(c)
        area=r["area"]
        threshold=c["external"]+(c["load"]+c["friction"])/(area*1000)
        st.markdown(f'**Breakaway threshold**　{threshold:.2f} kPa abs')
        st.caption(f'Area {area*1e6:.1f} mm² · Initial margin {r["initial_margin"]:+.2f} N. Pressure must exceed the threshold to start.')
    with display:
        status=r["status"]
        state={"Completed":"FULL STROKE","Failed to start":"NO START","Stalled":"PARTIAL · STALLED"}.get(status,"PARTIAL · TIME LIMIT")
        bench_player(c, r)
        if status=="Failed to start":
            tip="The gas cannot overcome the load and friction. Increase pressure or bore, or reduce the opposing force."
        elif status=="Stalled":
            tip="Pressure fell as the gas expanded. The piston used up its kinetic energy before completing the stroke. Try a larger initial chamber."
        elif status=="Time limit reached":
            tip="The piston did not finish in eight seconds. Check late-stroke thrust and damping. A timeout alone does not prove a permanent stall."
        else:
            tip="Full travel. Try reducing pressure until the piston stops short. Momentum can carry it forward even when resistance exceeds thrust."
        st.write(f'**{state}　·　{r["progress"]:.1f}%**　{tip}')
        fig=go.Figure()
        for name,k,color in [("Available gas force","Fgas","#54e2ff"),("Resistance","Fres","#ffb65e")]:
            fig.add_scatter(x=r["x"]*1000,y=r[k],name=name,line=dict(color=color,width=3),
                            mode="lines" if len(r["x"])>1 else "markers",marker_size=10)
        fig.update_layout(height=235,margin=dict(t=28,l=8,b=5,r=15),legend=dict(orientation="h",y=1.25),
                          hovermode="x unified",paper_bgcolor="#0f172a",plot_bgcolor="#0b1a30",
                          xaxis_title="Piston travel (mm)",yaxis_title="Force (N)",font_color="#def3ff")
        fig.update_xaxes(range=[-c["stroke"]*.01,c["stroke"]],gridcolor="#233951")
        fig.update_yaxes(gridcolor="#233951",rangemode="tozero")
        st.plotly_chart(fig,width="stretch")
        with st.expander("Why starting pressure differs from full-stroke pressure"):
            st.latex(r"F_g=(P-P_{ext})A,\quad F_r=F_L+F_f+cv,\quad P_{start}>P_{ext}+\frac{F_L+F_f}{A}")
            st.write("Pressure is force per area. Multiply the pressure difference in pascals by area in m² to obtain newtons. At rest the resistance curve shows the breakaway demand. During travel it includes damping. This nitrogen charge expands isentropically, so increasing swept volume reduces thrust.")




def load_bench(cfg):
    ss = st.session_state
    ss.bench = cfg.copy()
    ss.bench_version = ss.get("bench_version", 0) + 1


def import_bench(missions):
    ss = st.session_state
    target, cfg = ss.pop("lab_import")
    load_bench(dict(cfg, model=STORED, application=missions[target]["kind"]))


def free_controls(missions, baseline, gases):
    ss = st.session_state
    cfg = ss.setdefault("bench", baseline.copy())
    for field, default in (("model", ISOLATED), ("application", "standalone"),
                           ("supply", 600), ("tank_volume", TANK_VOLUME)):
        cfg.setdefault(field, default)
    suffix = str(ss.get("bench_version", 0))
    labels = {kind: label for label, kind in APPLICATIONS}
    cfg["application"] = st.selectbox(
        "Application", list(labels), format_func=labels.get,
        index=list(labels).index(cfg["application"]), key="bench_application"+suffix,
    )
    target = next((name for name, m in missions.items() if m["kind"] == cfg["application"]), None)
    cfg["model"] = st.selectbox(
        "Pneumatic model", [ISOLATED, STORED], index=int(cfg["model"] == STORED),
        key="bench_model"+suffix, help="Isolated charge starts at the entered chamber pressure. Stored gas calculates the achievable charge from the tank and regulator, then isolates the chamber.",
    )
    if "lab_import" in ss:
        st.caption(f'Flight design available from {ss.lab_import[0]}. Loading replaces the current bench inputs.')
        st.button("Load flight design", on_click=import_bench, args=(missions,), width="stretch")
    defaults = mission_design(baseline, missions[target]) if target else dict(
        baseline, supply=600, tank_volume=TANK_VOLUME,
    )
    st.button("Load application defaults", on_click=load_bench,
              args=(dict(defaults, model=cfg["model"], application=cfg["application"]),),
              width="stretch")
    st.caption("Changing application keeps the current inputs. Load defaults to replace them.")
    tune(cfg, gases, "bench_input"+suffix, True)
    if st.button("Pin as reference",width="stretch"):
        ss.reference=cfg.copy()
    if target:
        st.button("Compare in Design Review", on_click=send_design,
                  args=("Design Review", target, cfg.copy()), width="stretch",
                  help="Makes this trial available for explicit import into candidate A.")
    flight_transfer(target, cfg)
    return cfg


def laboratory(missions,baseline,gases,simulate,plots,mechanics):
    ss=st.session_state
    ribbon("LABORATORY","THERMODYNAMICS")
    modes=["Guided Experiments","Pressure vs. Load",FREE]
    mode=st.segmented_control("Lab mode",modes,default=ss.get("last_lab",modes[0]),required=True,
                              key="lab_mode3",label_visibility="collapsed",width="stretch")
    ss.last_lab=mode
    if mode=="Pressure vs. Load":
        pressure_load(baseline,simulate)
        return
    panel,display=st.columns([1,3.15],gap="medium")
    with panel:
        lesson=FREE if mode==FREE else st.selectbox("Investigation",list(LESSONS))
        free=lesson==FREE
        cfg=dict(baseline,diameter=20,stroke=60,volume=40,damping=35.)
        variant={}
        if free:
            cfg=free_controls(missions, baseline, gases)
            if "reference" in ss:
                variant["Pinned"]=ss.reference
            channel="Pressure"
        else:
            goal,q,options,correct,channel,why=LESSONS[lesson]
            st.markdown("**01　Objective**")
            st.write(goal)
            st.markdown("**02　Prediction**")
            k="trial"+lesson[:2]
            attempt=ss.setdefault(k,0)
            trial=k+str(attempt)
            locked=ss.get(trial)
            if not locked:
                guess=st.radio(q,options,index=None,key=trial+"choice")
                if st.button("Commit prediction",disabled=guess is None,type="primary",width="stretch"):
                    ss[trial]=guess
                    st.rerun()
            else:
                st.caption(q+"　·　"+locked)
                st.markdown("**03　Experiment**")
                if lesson.startswith("01"):
                    cfg["process"]=st.selectbox("Inspect path",PATHS)
                    cfg["stroke"]=st.slider("Common stroke (mm)",30,100,60,5)
                    variant={p:dict(cfg,process=p) for p in PATHS if p!=cfg["process"]}
                elif lesson.startswith("02"):
                    variant["30 mm"]=dict(cfg,stroke=30)
                    cfg["stroke"]=st.slider("Longer stroke (mm)",40,120,90,5)
                elif lesson.startswith("03"):
                    variant["15 mm bore"]=dict(cfg,diameter=15)
                    cfg["diameter"]=st.slider("Bore (mm)",16,35,30)
                else:
                    variant["Isothermal"]=dict(cfg,process="Isothermal")
                    cfg["process"]="Polytropic"
                    cfg["poly_fraction"]=st.slider("Fraction of γ − 1 (%)",5,100,50,5)
                if st.button("Run experiment",type="primary",width="stretch"):
                    ss[trial+"run"]=cfg.copy()
                if st.button("Predict again",width="stretch"):
                    ss[k]+=1
                    st.rerun()
    calculated, preparation = bench_charge(cfg)
    run=simulate(calculated)
    with display:
        ready=free or (locked and ss.get(trial+"run")==cfg)
        if not ready:
            st.markdown("**Test cylinder　 /　 nitrogen in vacuum**")
            diagram(cfg,{"kind":"standalone"},run,"READY",charged=True,lab=True)
            st.info("Set the experimental input and run the trial." if locked else "Make a prediction to unlock the test controls.")
            return
        runs={cfg["process"] if not free and lesson.startswith("01") else "Trial":run}
        runs.update({name:simulate(bench_charge(c)[0]) for name,c in variant.items()})
        st.markdown("**Test bench** · Reach the stroke target, then pin a trial to compare gas work." if free else "**04　Observation**")
        selection = graph_axes(channel, lesson, "Travel" if lesson.startswith("03") else "Volume")
        x, y = selection
        xkey, xscale, xu = CHANNELS[x]
        ykey, yscale, yu = CHANNELS[y]
        chart = (xkey, xscale, f"{x} ({xu})", ykey, yscale, f"{y} ({yu})")
        kind = cfg.get("application", "standalone")
        status = run["status"]
        mode = "FULL STROKE" if status == "Completed" else status.upper()
        player_cfg = dict(calculated, setpoint=cfg["pressure"])
        if free:
            bench_player(player_cfg, run, preparation, chart, free=True)
        else:
            diagram(player_cfg,{"kind":kind},run,mode,
                    charged=True,replay=True,lab=True,warning=status!="Completed",
                    preparation=preparation, chart=chart)
        if preparation:
            st.caption(f'Stored-gas preparation · Setpoint {cfg["pressure"]} kPa abs · Chamber starts at {calculated["pressure"]:.2f} kPa abs · Tank after fill {preparation["remaining"]:.2f} kPa abs.')
            if preparation["headroom"] < -1e-9:
                st.warning("The tank cannot reach the setpoint. The run uses the lower tank–chamber equilibrium pressure.")
        else:
            st.caption("Isolated charge · The specified initial pressure is applied directly to the chamber.")
        st.write(f'**{status}　·　{run["progress"]:.1f}% travel**')
        st.caption(f'{cfg["gas"]}　·　n = {run["n"]:.3f}　·　{cfg["temperature"]} K　·　{cfg["volume"]} cm³　·　{cfg["stroke"]} mm stroke')
        st.dataframe([{"Run":name,"Model":variant.get(name,cfg).get("model", ISOLATED),"n":round(r["n"],3),"Final P (kPa)":round(r["P"][-1]/1000,2),
                       "Final T (K)":round(r["T"][-1],2),"Final V (cm³)":round(r["V"][-1]*1e6,2),
                       "Start (N)":round(r["Fgas"][0],2),"Work (J)":round(r["Wb"][-1],3),
                       "Q (J)":round(r["Q"][-1],3)} for name,r in runs.items()],hide_index=True)
        if not free:
            st.markdown("**05　Explanation**")
            (st.success if locked==correct else st.info)(("Prediction confirmed. " if locked==correct else f"Your prediction was {locked}. The result was {correct}. ")+why)
        overlay(runs,channel,lesson,selection=selection)
    with st.expander("First law, energy balance & numerical verification"):
        energy_accounting(run)
        if preparation:
            st.caption("During charging, the tank plus latched chamber form a closed system. At the common modeled temperature their total internal energy is unchanged. The preparation calculation conserves gas mass and does not resolve a fill transient.")
        fine=simulate(calculated,refinement=2)
        st.write(f'Mechanical residual {run["residual"][-1]:.3g} J. Halving the time step changes peak speed by {abs(fine["peak_velocity"]-run["peak_velocity"]):.4g} m/s.')
        st.plotly_chart(plots(run),width="stretch")
        st.plotly_chart(mechanics(run),width="stretch")


def assessment(c,m,simulate,evaluate):
    r=simulate(c)
    checks=evaluate(c,r,m)
    return r,checks,r["status"]=="Completed" and all(row[1] for row in checks)



def search(c,m,simulate,evaluate,goal):
    # Small deterministic grid. Hold all hardware except the damper fixed.
    results=[]
    for p in sorted({max(10,min(m["pmax"],c["pressure"]+offset)) for offset in (-60,-30,-15,0,15,30)}):
        if c["supply"]<p*(1+c["volume"]/TANK_VOLUME):
            continue
        for damping in sorted({c["damping"],20.,40.,60.,80.,100.,130.,160.}):
            option=dict(c,pressure=p,damping=damping)
            r,_,ok=assessment(option,m,simulate,evaluate)
            if ok:
                results.append((r["gas_mass"],r["t"][-1],option))
    if results:
        return min(results,key=lambda pair:pair[:2] if goal=="Least gas" else (pair[1],pair[0]))[2]


def import_candidate(target, cfg, baseline, missions):
    ss = st.session_state
    ref = mission_design(baseline, missions[target])
    pair = ss.setdefault("pair"+target, [dict(ref,damping=15.),ref.copy()])
    pair[0] = revised_mission(ref, cfg)
    ss.review_target = target
    ss.review_candidate = "A"
    ss.study_version = ss.get("study_version", 0) + 1
    ss.pop("review_import", None)


def review(missions,baseline,gases,simulate,evaluate):
    ss=st.session_state
    ribbon("DESIGN REVIEW","ACTUATOR TRADE STUDY")
    left,right=st.columns([1,3.05],gap="medium")
    with left:
        flight=ss.get("flight_design")
        incoming=ss.get("review_import") or flight
        if incoming:
            target, cfg = incoming
            label = "Import shared design into A" if "review_import" in ss else "Import flight design into A"
            st.button(label, on_click=import_candidate, args=(target, cfg, baseline, missions), width="stretch")
            st.caption("Available · "+target+" · Import replaces candidate A using this assignment’s fixed hardware.")
        else:
            st.caption("Begin a Mission Control design to make it available here.")
        target=st.selectbox("Requirements",list(missions),key="review_target")
        m=missions[target]
        ref = mission_design(baseline, m)
        pair=ss.setdefault("pair"+target,[dict(ref,damping=15.),ref.copy()])
        ss.setdefault("study_version",0)
        ss.setdefault("review_candidate", "A")
        name=st.segmented_control("Edit candidate",["A","B"],key="review_candidate",required=True)
        i=int(name=="B")
        c=pair[i]
        tune(c,gases,f"study_{target}_{name}_{ss.study_version}")
        flight_transfer(target, c)
        a,b=st.columns(2)
        if a.button("Copy to "+("A" if i else "B"),width="stretch"):
            pair[1-i]=c.copy()
            ss.study_version+=1
            st.rerun()
        if b.button("Restore "+name,width="stretch"):
            pair[i]=ref.copy()
            ss.study_version+=1
            st.rerun()
        with st.expander("Optimize "+name):
            goal=st.radio("Search objective",["Least gas","Fastest deployment"])
            st.caption("Try up to 48 nearby pressure and damping pairs. Other inputs stay fixed. Only qualified trials are eligible. This is a local search.")
            if st.button("Search feasible designs",type="primary"):
                best=search(c,m,simulate,evaluate,goal)
                ss.suggestion=(target,name,c.copy(),goal,best)
            result=ss.get("suggestion")
            if result and result[:4]==(target,name,c,goal):
                best=result[-1]
                if best:
                    st.write(f'{best["pressure"]} kPa · {best["damping"]:g} N·s/m')
                    if st.button("Apply to "+name):
                        pair[i]=best
                        ss.study_version+=1
                        del ss.suggestion
                        st.rerun()
                else:
                    st.warning("No feasible point sampled. Try changing bore or chamber volume.")
    with right:
        st.markdown(f'**{target.split(" | ")[1]}**　 /　 {m["mass"]} kg　 ·　 {m["load"]} N　 ·　 {m["stroke"]} mm')
        values=[assessment(c,m,simulate,evaluate) for c in pair]
        runs={}
        for col,letter,c,(r,rows,ok) in zip(st.columns(2),"AB",pair,values):
            runs[letter]=r
            with col:
                status="QUALIFIED" if ok else "HOLD · "+str(sum(not row[1] for row in rows))+" unmet"
                color="#52dfb7" if ok else "#ffb765"
                st.markdown(f'<div style="padding:12px;border:1px solid #305276;border-top:3px solid {color};background:#12253f;border-radius:8px"><b style="color:{color}">{letter}　/　{status}</b><br>{c["gas"]} · {c["process"]} · n {r["n"]:.2f}<br>{c["pressure"]} kPa · {c["volume"]} cm³ · Ø {c["diameter"]} mm<br>{c["damping"]:g} N·s/m · {r["gas_mass"]*1e6:.1f} mg</div>',unsafe_allow_html=True)
        table=[]
        for a,b in zip(values[0][1],values[1][1]):
            if a[0] in ("Minimum moving mass","Minimum load resistance"):
                continue
            limit=a[3]
            table.append({"Requirement":a[0].replace("Maximum ","").replace("Minimum ","").capitalize(),"Limit":limit,
                          **{letter:("✓ " if row[1] else "✕ ")+row[2] for letter,row in zip("AB",(a,b))}})
        st.dataframe(table,hide_index=True,width="stretch")
        if all(v[2] for v in values):
            delta=(runs["B"]["gas_mass"]-runs["A"]["gas_mass"])*1e6
            dt=runs["B"]["t"][-1]-runs["A"]["t"][-1]
            st.success(f'Both qualify. B relative to A　·　{delta:+.1f} mg gas　·　{dt:+.3f} s deployment time.')
        else:
            for letter,c,(r,rows,ok) in zip("AB",pair,values):
                if not ok:
                    st.warning(letter+"　·　"+" ".join(diagnosis(c,m,r,rows)))
        st.caption("Fixed load and moving mass. A supply hold means the plotted isolated charge is hypothetical.")
        overlay(runs,"Velocity","review","Time")
        with st.expander("Energy, inputs & margins"):
            st.dataframe([{"Candidate":letter,"Boundary (J)":round(r["Wb"][-1],4),
                           "Load (J)":round(r["Wload"][-1],4),"Dissipated (J)":round(r["Wd"][-1]+r["Wfriction"][-1],4),
                           "Efficiency (%)":r["efficiency"],"Breakaway (N)":round(r["initial_margin"],3)}
                          for letter,r in runs.items()],hide_index=True)
            st.dataframe([{"Requirement":a[0],"A margin":a[4],"B margin":b[4]} for a,b in zip(values[0][1],values[1][1])],hide_index=True)
            st.dataframe([dict(Candidate=k,**v) for k,v in zip("AB",pair)],hide_index=True)

