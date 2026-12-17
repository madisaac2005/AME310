"""Run the player and preflight adapter in Chromium without a Streamlit server."""

import json
import os
import shutil

from playwright.sync_api import expect, sync_playwright

from physics import (
    APPLICATIONS, BASELINE, MISSIONS, STORED, bench_charge, flight_commands,
    mission_design, simulate,
)
from station_view import STATION_COMPONENT_JS, STATION_CSS, STATION_HTML, TEMPLATE, station_payload


def show_player(page, payload):
    source = TEMPLATE.replace("__DATA__", json.dumps(payload, allow_nan=False))
    page.set_content('<iframe title="Player" style="width:97%;height:540px;border:0"></iframe>')
    page.locator("iframe").evaluate("(frame, source) => { frame.srcdoc = source; }", source)
    frame = page.frame_locator("iframe")
    expect(frame.locator("#meters")).to_contain_text("Chamber")
    return frame


def scrub(frame, fraction):
    frame.locator("#seek").evaluate("""(seek, fraction) => {
        seek.value = fraction * Number(seek.max);
        seek.dispatchEvent(new Event('input', {bubbles:true}));
    }""", fraction)


def inspect_preflight(page):
    page.set_viewport_size({"width":1366,"height":768})
    page.set_content('<div id="host" style="width:980px;height:460px"></div>')
    page.evaluate("""async ({css, html, js}) => {
        const root = document.querySelector('#host').attachShadow({mode:'open'});
        root.innerHTML = '<style>' + css + '</style>' + html;
        const url = URL.createObjectURL(new Blob([js], {type:'text/javascript'}));
        const {default: mount} = await import(url);
        URL.revokeObjectURL(url);
        window.commands = [];
        window.render = data => {
            window.cleanup?.();
            window.cleanup = mount({parentElement: root, data,
                setTriggerValue: (...args) => window.commands.push(args)});
        };
    }""", dict(css=STATION_CSS, html=STATION_HTML, js=STATION_COMPONENT_JS))
    target, mission = next(iter(MISSIONS.items()))
    cfg = mission_design(BASELINE, mission)
    run = simulate(cfg)

    def mount(op, prediction=False, selected=None, hold=False):
        live = dict(commands=list(flight_commands(2,op,hold,prediction)), regulator=op<2,
                    selected=selected, revision=op+10, target=target)
        payload = station_payload(cfg,mission,run,"PREFLIGHT", opened=op in (1,2),
                                  charged=op>=2, command_data=live, fill_pulse=op==2,
                                  latch_visible=True)
        page.evaluate("data => window.render(data)", payload)

    def latest(component, revision):
        assert page.evaluate("window.commands.at(-1)") == [
            "command", {"component":component, "revision":revision, "target":target},
        ]

    mount(0, hold=True)
    page.get_by_role("button", name="V1 — inspect", exact=True).click()
    assert page.evaluate("window.commands.length") == 0
    mount(0)
    page.get_by_role("button", name="Adjust regulator setpoint").press("Enter")
    latest("regulator",10)
    isolation = page.get_by_role("button", name="Open isolation valve", exact=True)
    isolation.hover()
    expect(isolation.locator(".hotspot")).to_have_css("stroke", "rgb(184, 244, 255)")
    isolation.click()
    latest("isolation",10)
    mount(1, selected="isolation")
    valve = page.get_by_role("button", name="Close isolation valve", exact=True)
    expect(valve).to_have_attribute("aria-pressed","true")
    expect(page.locator("#note")).to_contain_text("V1 is open")
    valve.click()
    latest("isolation",11)
    page.get_by_role("button", name="Charge chamber", exact=True).click()
    latest("fill",11)
    mount(2, selected="fill")
    expect(page.locator("#v2state")).to_have_text("Pulse")
    expect(page.locator("#tank")).to_have_text("528 kPa")
    page.get_by_role("button", name="PT — inspect", exact=True).press("Enter")
    expect(page.locator("#note")).to_contain_text("180.0 kPa absolute")
    page.get_by_role("button", name="TT — inspect", exact=True).click()
    expect(page.locator("#note")).to_contain_text("300.0 K")
    page.get_by_role("button", name="Close isolation valve", exact=True).click()
    latest("isolation",12)
    mount(3)
    page.get_by_role("button", name="Latch — inspect", exact=True).click()
    expect(page.locator("#note")).to_contain_text("submit your prediction")
    latest("isolation",12)
    mount(3, prediction=True)
    page.get_by_role("button", name="Release deployment latch", exact=True).press("Space")
    latest("latch",13)


def verify_layout_and_playback(page):
    for (width,height),(target,mission) in zip(
        [(1366,768),(1440,900),(1920,1080)], MISSIONS.items(),
    ):
        page.set_viewport_size(dict(width=width,height=height))
        cfg = mission_design(BASELINE, mission)
        result = simulate(cfg)
        payload = station_payload(cfg, mission,result,"QUALIFIED", charged=True,replay=True)
        payload["auto"] = False
        frame = show_player(page,payload)
        expect(frame.locator("#travel")).to_contain_text("XT  0.0")
        expect(frame.locator("#graphY")).to_have_text("Pressure (kPa)")
        frame.get_by_role("button",name="Spacecraft",exact=True).click()
        expect(frame.locator("main")).to_have_class("space")
        frame.locator("#speed").select_option("0.01")
        frame.locator("#play").click()
        expect(frame.locator("#play")).to_have_text("Pause")
        frame.locator("#play").click()
        expect(frame.locator("#play")).to_have_text("Play")
        scrub(frame,1)
        endpoint = payload["frames"][-1]
        expect(frame.locator("#mode")).to_have_text("QUALIFIED")
        expect(frame.locator("#output")).to_have_text(
            {"antenna":"75.0° travel","solar":"90.0° travel","boom":"180.0 mm"}[mission["kind"]],
        )
        for index,unit,precision in [(2,"kPa",1),(3,"K",1),(7,"cm³",1),
                                    (5,"N",2),(4,"m/s",3),(6,"J",3)]:
            expect(frame.locator("#meters")).to_contain_text(f"{endpoint[index]:.{precision}f} {unit}")
        assert float(frame.locator("#pt").get_attribute("cx")) > 680
        frame.get_by_role("button",name="Circuit",exact=True).click()
        expect(frame.locator("#travel")).to_contain_text(f'{mission["stroke"]:.1f}')
        expect(frame.locator("#piston")).to_have_attribute("transform","translate(181 0)")
        frame.get_by_role("button",name="Reset",exact=True).click()
        expect(frame.locator("#travel")).to_contain_text("XT  0.0")
        expect(frame.locator("#piston")).to_have_attribute("transform","translate(0 0)")
        assert frame.locator(".station").evaluate("e => e.scrollWidth <= e.clientWidth")
        print(f"{target} player at {width} × {height}")

    page.set_viewport_size({"width":390,"height":844})
    frame = show_player(page,payload)
    expect(frame.get_by_role("button",name="Split",exact=True,include_hidden=True)).to_be_hidden()
    expect(frame.get_by_role("button",name="Circuit",exact=True)).to_be_visible()
    frame.get_by_role("button",name="Circuit",exact=True).click()
    assert frame.locator(".station").evaluate("e => e.scrollWidth <= e.clientWidth")


def verify_sandbox(page):
    page.set_viewport_size({"width":1440,"height":900})
    for label,kind in APPLICATIONS:
        m = next((m for m in MISSIONS.values() if m["kind"]==kind), None)
        base = mission_design(BASELINE, m) if m else BASELINE.copy()
        cfg, plan = bench_charge(dict(base, supply=700, tank_volume=100, model=STORED))
        result = simulate(cfg)
        chart = ("t",1,"Time (s)","T",1,"Temperature (K)")
        data = station_payload(cfg,{"kind":kind},result,"FULL STROKE", charged=True,
                               replay=True, lab=True, preparation=plan, chart=chart)
        frame = show_player(page,data)
        scrub(frame,1)
        expect(frame.locator("#mode")).to_have_text("FULL STROKE")
        expect(frame.locator("#graphX")).to_have_text("Time (s)")
        expect(frame.locator("#graphY")).to_have_text("Temperature (K)")
        assert abs(float(frame.locator("#pvVal").inner_text()) - result["T"][-1]) < .1
        if m:
            expect(frame.locator(".vehicle")).to_be_visible()
        else:
            expect(frame.locator(".vehicle")).to_be_hidden()
            expect(frame.locator("#tank")).to_be_visible()
        print(f"Sandbox player · {label}")

    for load, status in ((35.,"PARTIAL · STALLED"),(100.,"FAILED TO START")):
        cfg = dict(BASELINE,pressure=150,diameter=20,damping=10.,load=load)
        result = simulate(cfg)
        payload = station_payload(cfg,{"kind":"standalone"},result,result["status"],
                                  charged=True,replay=True,lab=True,warning=True)
        frame = show_player(page,payload)
        expect(frame.locator(".diagram svg")).to_have_attribute("viewBox","385 35 510 310")
        if load==35.:
            scrub(frame,1)
        else:
            expect(frame.locator("#controls")).to_be_hidden()
        expect(frame.locator("#mode")).to_have_text(status)


def run():
    with sync_playwright() as p:
        executable = os.environ.get("AME310_CHROMIUM") or shutil.which("chromium")
        browser = p.chromium.launch(executable_path=executable)
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        inspect_preflight(page)
        verify_layout_and_playback(page)
        verify_sandbox(page)
        browser.close()
        assert not errors, errors
    print("Chromium preflight adapter, playback, and layout checks passed")


if __name__ == "__main__":
    run()
