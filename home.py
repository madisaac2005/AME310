"""Accessible Streamlit navigation with self-contained vector artwork."""
from base64 import b64encode

import streamlit as st

STATIONS = ["Home", "Mission Control", "Laboratory", "Design Review"]

ART = [
    """<circle cx="240" cy="672" r="495" fill="#11335a" stroke="#61caff" stroke-width="3"/>
    <circle cx="240" cy="683" r="499" fill="none" stroke="#2475af" stroke-width="6"/>
    <ellipse cx="205" cy="118" rx="198" ry="55" transform="rotate(-17 205 118)" stroke="#537ba1" stroke-dasharray="4 6" fill="none"/>
    <g transform="translate(205 112) rotate(-17)">
    <path d="M-160 0H160" stroke="#a0bdd6" stroke-width="8"/>
    <g stroke="#95d9ff" stroke-width="2" fill="url(#cells)"><rect x="-162" y="-29" width="114" height="58"/><rect x="48" y="-29" width="114" height="58"/></g>
    <path d="M-105 -29V29M105 -29V29" stroke="#e4f6ff" stroke-width="3"/>
    <path d="M-36 -35L-19 -48H46L32 -35Z" fill="#ffdf9e"/><path d="M32 -35L46 -48V22L32 36Z" fill="#9f753e"/>
    <rect x="-36" y="-35" width="68" height="71" fill="#d5a457" stroke="#c6d5e3" stroke-width="4"/>
    <rect x="-27" y="-25" width="50" height="51" fill="#122d49"/>
    <circle r="17" fill="#051326" stroke="#b6d9ed" stroke-width="4"/><circle r="9" fill="#228db7"/>
    <path d="M-5 -41V-69M-32 -71Q-6 -34 21 -71Z" fill="url(#steel)" stroke="#a2cde3" stroke-width="3"/>
    <path d="M-26 38l-6 12h20l-4-12M10 38l-5 12h20l-5-12" fill="url(#steel)"/></g>""",
    """<path d="M40 30V206H380M56 188H376" stroke="#52718e" fill="none"/>
    <path d="M57 43Q116 178 364 188L364 205H57Z" fill="#1b6684" opacity=".45"/>
    <path d="M57 43Q116 178 364 188" stroke="#55ead9" stroke-width="3" fill="none"/>
    <g transform="translate(92 69)"><rect width="220" height="82" rx="8" fill="url(#steel)"/>
    <rect x="7" y="9" width="203" height="64" fill="#0b192c"/><rect x="7" y="9" width="105" height="64" fill="url(#gas)"/>
    <path d="M111 41H275" stroke="#ccdeeb" stroke-width="14"/>
    <rect x="110" y="8" width="18" height="66" fill="url(#steel)"/>
    <path d="M25 41H88M74 28L89 41L74 54" stroke="#7af2f4" stroke-width="4" fill="none"/>
    <path d="M225 12H266M225 7V17M266 7V17" stroke="#8eabc6" stroke-width="2"/></g>
    <g fill="#c9ffee" font-size="15" font-family="monospace"><text x="18" y="44">P</text><text x="368" y="224">V</text></g>""",
    """<g fill="#0c1e36" stroke="#50799d" stroke-width="2"><rect x="43" y="42" width="144" height="154" rx="10"/><rect x="219" y="42" width="144" height="154" rx="10"/></g>
    <path d="M58 153H171M234 153H347" stroke="#496683"/>
    <g fill="none" stroke-width="4"><path d="M59 152Q73 75 99 98T170 138" stroke="#ffb662"/><path d="M235 152Q250 98 277 118T347 136" stroke="#51e8d1"/></g>
    <path d="M59 108H171M235 108H347" stroke="#bbd6ed" stroke-dasharray="5 5"/>
    <g fill="#d3e8f9" font-family="monospace" font-size="18"><text x="60" y="72">A</text><text x="236" y="72">B</text></g>
    <path d="M59 174H117M235 174H317" stroke="#6c9cc5" stroke-width="6"/>
    <path d="M323 66l6 6 14-16" stroke="#55eab8" stroke-width="4" fill="none"/>""",
]


def artwork(index):
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 240">
    <defs><pattern id="cells" width="14" height="14" patternUnits="userSpaceOnUse"><rect width="13" height="13" fill="#2364ac" stroke="#87b5e1" stroke-width=".65"/></pattern>
    <linearGradient id="steel" x2="0" y2="1"><stop stop-color="#597994"/><stop offset=".4" stop-color="#e2f6ff"/><stop offset="1" stop-color="#547697"/></linearGradient>
    <linearGradient id="gas"><stop stop-color="#137caa"/><stop offset="1" stop-color="#085076"/></linearGradient>
    <pattern id="dots" width="19" height="19" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".9" fill="#386185"/></pattern></defs>
    <rect width="410" height="240" fill="url(#dots)"/>""" + ART[index] + "</svg>"
    return b64encode(svg.encode()).decode()


def enter(destination):
    st.session_state.station = destination


def home(title):
    cards = ["Mission Control", "Thermodynamics Laboratory", "Design Review"]
    styles = "".join(f".st-key-launch{i} button::before{{background-image:url(data:image/svg+xml;base64,{artwork(i)})}}" for i in range(3))
    st.html("""<style>
    [data-testid=stAppViewContainer],.stApp{background:radial-gradient(ellipse at 48% 0%,#173859,transparent 68%),radial-gradient(#395978 0.65px,transparent 1px) 0 0/48px 49px,#081426}
    .launch-title{text-align:center;margin:clamp(12px,4vh,80px) 0 1vh}
    .launch-title h1{font-size:clamp(30px,3.3vw,60px);padding:.3em 0;letter-spacing:-1.4px}
    .launch-title span{font:600 14px monospace;letter-spacing:3px;color:#78dcff}
    [class*=st-key-launch] button{display:flex;flex-direction:column;justify-content:center;gap:14px;border-radius:19px;border:1px solid #396081;background:linear-gradient(160deg,#16304d,#0a1c33);color:#f0f9ff;padding:22px 12px;min-height:clamp(305px,26vw,465px);transition:transform .23s,border-color .23s,box-shadow .23s}
    [class*=st-key-launch] button::before{content:"";display:block;width:96%;height:clamp(150px,15vw,302px);background:center/contain no-repeat;transition:transform .3s}
    [class*=st-key-launch] button p{font-size:clamp(17px,1.52vw,28px);font-weight:650}
    [class*=st-key-launch] button::after{content:"OPEN  ↗";color:#6edaff;font:600 13px monospace;letter-spacing:2px}
    [class*=st-key-launch] button:is(:hover,:focus-visible){transform:translateY(-5px);border-color:#70defc;box-shadow:0 12px 32px #03142699}
    [class*=st-key-launch] button:hover::before{transform:scale(1.045)}
    @media(max-width:760px){[class*=st-key-launch] button{min-height:160px;gap:6px;padding:10px}[class*=st-key-launch] button::before{height:100px}.launch-title{margin:0}}
    @media(prefers-reduced-motion:reduce){[class*=st-key-launch] button,[class*=st-key-launch] button::before{transition:none!important;transform:none!important}}
    """+styles+"</style>")
    st.html(f'<div class="launch-title"><span>SELECT A WORKSTATION</span><h1>{title}</h1></div>')
    for i,(column,label) in enumerate(zip(st.columns(3,gap="medium"),cards)):
        column.button(label,key=f"launch{i}",on_click=enter,args=(STATIONS[i+1],),width="stretch")
    count=len(st.session_state.get("bests",{}))
    st.html(f'<p style="text-align:center;margin-top:22px;color:#bcd1e6">Session progress　·　{count} / 3 missions qualified</p>')

