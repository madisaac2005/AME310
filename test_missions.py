"""Run with python test_missions.py from the repository root."""
from pathlib import Path
import json
from streamlit.testing.v1 import AppTest

def run():
    app = AppTest.from_file(str(Path(__file__).with_name("app.py").resolve()),default_timeout=25).run()

    def check():
        assert not app.exception, app.exception

    def press(label):
        button = next(b for b in app.button if b.label == label)
        assert not button.disabled, label
        button.click().run()
        check()

    def launch():
        for label in ("Review preflight →","Open isolation valve","Charge chamber","Isolate reservoir"):
            press(label)
        assert app.button[0].disabled
        app.radio[0].set_value("Isothermal").run()
        press("Arm deployment")
        assert app.session_state["operation"] == 3
        press("Release latch")
        assert app.session_state["operation"] == 4
        source = app.get("iframe")[0].proto.srcdoc
        data = json.loads(source.split("const d=")[1].split(", el=")[0])
        assert data["charged"] and not data["open"]
        press("Review debrief →")
        return data["frames"]

    check()
    press("Mission Control")
    for i,damping in enumerate([40.,80.,100.]):
        app.selectbox[0].select_index(i).run()
        press("Begin design →")
        app.slider[3].set_value(damping).run()
        samples = launch()
        assert app.success and abs(samples[-1][1]-[50,100,180][i])<1e-5
        assert samples[-1][2]<samples[0][2] and samples[-1][6]>0
        print("Qualified",i+1)
        press("Refine design")
        assert app.slider[3].value==damping
        if i==0:
            press("Review preflight →")
            press("Open isolation valve")
            press("Close isolation valve")
            assert app.session_state["operation"] == 0
            press("Return to design")
            app.slider[0].set_value(550).run()
            press("Review preflight →")
            assert app.button[0].disabled and len(app.error)>=2
            press("Return to design")
            app.slider[0].set_value(30).run()
            app.slider[1].set_value(10).run()
            assert len(launch())==1
            assert app.error and len(app.session_state["history"])==2
        if i==2:
            app.slider[0].set_value(60).run()
            app.slider[1].set_value(18).run()
            app.slider[2].set_value(10).run()
            app.slider[3].set_value(80.).run()
            partial=launch()
            assert 0<partial[-1][1]<180 and app.error
            assert app.session_state["history"][-1]["Score"]==0
        press("Reset to briefing")
        assert app.session_state["operation"]==0
    assert len(app.session_state["bests"])==3
    for station in ("Laboratory","Design Review","Mission Control"):
        app.segmented_control[0].set_value(station).run()
        check()
    print("All mission checks passed")

if __name__=="__main__":
    run()
