"""Shared HTML player, sampled telemetry, and custom component assets."""

from pathlib import Path

import numpy as np

from physics import charge_plan


TEMPLATE = Path(__file__).with_name("station.html").read_text(encoding="utf8")
STATION_CSS = TEMPLATE.split("<style>", 1)[1].split("</style>", 1)[0]
STATION_HTML = TEMPLATE.split("</style>", 1)[1].split("<script>", 1)[0]
STATION_JS = TEMPLATE.split("<script>", 1)[1].split("const d=__DATA__", 1)[0]
STATION_COMPONENT_JS = STATION_JS + """
export default function({ parentElement, data, setTriggerValue }) {
    const station = parentElement.querySelector('.station');
    return renderStation(station, data, component => {
        if (data.bench) {
            setTriggerValue('adjust', {...component, source: data.bench.source});
            return;
        }
        setTriggerValue('command', {component, revision: data.live.revision, target: data.live.target});
    });
}
"""


def station_payload(c, m, r, mode, opened=False, charged=False, replay=False, warning=False,
                    lab=False, *, command_data=None, fill_pulse=False, latch_visible=False,
                    preparation=None, chart=None):
    # Preserve the first, peak-speed and terminal samples, even for a failed start.
    idx = np.unique(np.r_[np.linspace(0,len(r["t"])-1, min(360,len(r["t"])),dtype=int),
                          np.argmax(r["v"])]) if replay else [0]
    frames = np.column_stack([r[k][idx]*scale for k,scale in zip(
        ("t","x","P","T","v","Fgas","Wb","V"), (1,1000,.001,1,1,1,1,1e6))])
    plan = preparation or charge_plan(c)
    data = dict(c, kind=m["kind"], frames=frames.tolist(), mode=mode,
                open=opened, charged=charged, warning=warning, auto=replay and not lab,
                lab=lab, standalone=lab and (not m.get("kind") or m["kind"] == "standalone"),
                supply_visible=not lab or preparation is not None, status=r["status"], replay=replay,
                peak=m.get("peakmax"), arrival=m.get("speedmax"), deadline=m.get("timemax"),
                resistance=r["Fres"][idx].tolist(), setpoint=c.get("setpoint", c["pressure"]),
                tank_volume=plan["tank_volume"],
                tank=round(plan["remaining"] if charged else c.get("supply", 600), 1),
                fill_pulse=fill_pulse, latch_visible=latch_visible, live=command_data)
    if chart:
        xkey, xscale, xlabel, ykey, yscale, ylabel = chart
        data["chart"] = dict(x=(r[xkey][idx]*xscale).tolist(), y=(r[ykey][idx]*yscale).tolist(),
                             xlabel=xlabel, ylabel=ylabel)
    return data
