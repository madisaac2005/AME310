"""Stage 2 integration and thermodynamics regression tests."""
from pathlib import Path
import json
import math
from streamlit.testing.v1 import AppTest


def run():
    app=AppTest.from_file(str(Path(__file__).resolve().with_name("app.py")),default_timeout=60).run()

    def click(label):
        next(b for b in app.button if b.label==label).click().run()
        assert not app.exception,app.exception

    def visit(name):
        app.segmented_control[0].set_value(name).run()
        assert not app.exception,app.exception

    def samples():
        doc=app.get("iframe")[0].proto.srcdoc
        return json.loads(doc.split("const d=")[1].split(", el=")[0])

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
    app.selectbox[0].select_index(4).run()
    click("Pin as reference")
    for path,n in [("Isothermal",1.),("Polytropic",1.2),("Isentropic",1.4)]:
        app.selectbox[1].set_value(path).run()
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
    print("Import, optimization, free lab and analytic checks passed")


if __name__=="__main__":
    run()
