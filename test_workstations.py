"""Stage 2 integration and thermodynamics regression tests."""
from pathlib import Path
import json
import math
from streamlit.testing.v1 import AppTest

from physics import APPLICATIONS, ISOLATED, STORED


def run():
    app=AppTest.from_file(str(Path(__file__).resolve().with_name("app.py")),default_timeout=60).run()

    def click(label):
        next(b for b in app.button if b.label==label).click().run()
        assert not app.exception,app.exception

    def visit(name):
        app.segmented_control[0].set_value(name).run()
        assert not app.exception,app.exception

    def samples():
        if players := app.get("bidi_component"):
            return json.loads(players[0].proto.json)
        doc=app.get("iframe")[0].proto.srcdoc
        return json.loads(doc.split("const d=")[1].split(", el=")[0])

    click("Mission Control")
    click("Begin design →")
    app.slider[0].set_value(195).run()
    visit("Design Review")
    click("Import flight design into A")
    assert app.number_input[0].value==195
    click("Copy to B")
    app.segmented_control[1].set_value("B").run()
    assert app.number_input[0].value==195
    app.number_input[0].set_value(550).run()
    assert app.warning
    click("Restore B")
    click("Search feasible designs")
    click("Apply to B")
    assert app.session_state["pair01 | Communication Antenna"][0]["pressure"]==195
    visit("Mission Control")
    assert app.slider[0].value==195
    visit("Laboratory")
    for i,answer in enumerate(["Isothermal","Falls","4","Decreases"]):
        app.selectbox[0].select_index(i).run()
        app.radio[0].set_value(answer).run()
        click("Commit prediction")
        click("Run experiment")
        assert app.success
        data=samples()
        assert data["lab"] and len(data["frames"])>1
        print("Lesson",i+1,"passed")
    app.segmented_control[1].set_value("Pressure vs. Load").run()
    assert not app.exception
    assert samples()["bench"]["ranges"]["load"] == [0.,150.,1.]
    app.slider[1].set_value(100.).run()
    assert samples()["status"]=="Failed to start"
    assert samples()["load"]==100 and samples()["bench"]["margin"]<=0
    app.slider[1].set_value(5.).run()
    assert samples()["status"]=="Completed"
    app.slider[1].set_value(35.).run()
    partial=samples()
    assert partial["status"]=="Stalled" and 0<partial["frames"][-1][1]<100
    for row,resist in zip(partial["frames"],partial["resistance"]):
        assert abs(resist-(35+2+10*row[4]))<1e-7
    app.segmented_control[1].set_value("Free Exploration").run()
    click("Pin as reference")
    for path,n in [("Isothermal",1.),("Polytropic",1.2),("Isentropic",1.4)]:
        next(widget for widget in app.selectbox if widget.label=="Expansion").set_value(path).run()
        assert not app.exception
        d=samples()
        for t,x,p,T,v,F,W,V in d["frames"]:
            ratio=V/d["volume"]
            pv=d["pressure"]*d["volume"]*.001
            work=pv*(math.log(ratio) if n==1 else (ratio**(1-n)-1)/(1-n))
            assert math.isclose(p,d["pressure"]/ratio**n,abs_tol=1e-8)
            assert math.isclose(T,d["temperature"]*ratio**(1-n),abs_tol=1e-8)
            assert math.isclose(W,work,abs_tol=1e-8)
            assert math.isclose(F,(p-d["external"])*1000*math.pi*(d["diameter"]*.001)**2/4,abs_tol=1e-8)
    visit("Home")
    click("Design Review")
    visit("Home")
    click("Thermodynamics Laboratory")
    assert app.segmented_control[1].value=="Free Exploration"
    for _,kind in APPLICATIONS:
        next(w for w in app.selectbox if w.label=="Application").set_value(kind).run()
        click("Load application defaults")
        for model in (ISOLATED, STORED):
            next(w for w in app.selectbox if w.label=="Pneumatic model").set_value(model).run()
            assert not app.exception,app.exception
            data=samples()
            assert data["setpoint"]==app.session_state["bench"]["pressure"]
            assert data["bench"]["ranges"]["pressure"]==[10,800,5]
            assert data["kind"]==kind and data["supply_visible"]==(model==STORED)
            assert data["standalone"]==(kind=="standalone")
    print("All free exploration applications and both preparation models passed")

    visit("Mission Control")
    original=app.session_state["design"].copy()
    click("Investigate in Laboratory")
    assert app.segmented_control[1].value=="Free Exploration"
    assert app.session_state["design"]==original
    assert app.session_state["bench"]["application"]=="boom"
    click("Load flight design")
    assert samples()["kind"]=="antenna" and samples()["pressure"]==195
    assert app.session_state["reference"]["application"]=="standalone"
    next(w for w in app.number_input if w.label=="Regulator (kPa abs)").set_value(210).run()
    next(w for w in app.number_input if w.label=="Stroke (mm)").set_value(125).run()
    click("Compare in Design Review")
    assert app.session_state["design"]==original
    click("Import shared design into A")
    assert next(w for w in app.number_input if w.label=="Regulator (kPa abs)").value==210
    click("Apply revised design")
    assert app.session_state["phase"]==1 and app.session_state["operation"]==0
    assert app.session_state["design"]["stroke"]==original["stroke"]
    assert app.slider[0].value==210
    click("Investigate in Laboratory")
    click("Return to Mission Control")
    assert app.slider[0].value==210
    print("Import, optimization, explicit transfers, free lab and analytic checks passed")


if __name__=="__main__":
    run()
