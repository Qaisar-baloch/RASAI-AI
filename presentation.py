"""Static presentation helpers for the Streamlit demo."""
import base64

import streamlit as st


def theme():
    st.markdown("""
<style>
.stApp {background:#f6f7fc;color:#202345}
.block-container {max-width:1120px;padding-top:4.2rem;padding-bottom:2rem}
[data-testid="stHeader"] {background:transparent}
[data-testid="stVerticalBlockBorderWrapper"][style*="border: 1px"],[data-testid="stForm"] {
 background:white;border-color:#e2e4f0;border-radius:20px}
.stButton button,.stFormSubmitButton button {border-radius:12px;min-height:44px;
 font-weight:600;border-color:#dfe2ef;color:#313657;background:white}
.stButton button:hover,.stFormSubmitButton button:hover {border-color:#6555d8;color:#5241bf}
button[kind="primary"],button[kind="primaryFormSubmit"] {
 background:#5345c8!important;color:white!important;border-color:#5345c8!important}
.brand {display:flex;align-items:center;font-size:25px;font-weight:800;letter-spacing:-1px;gap:10px}
.brand b {display:grid;place-items:center;background:#5345c8;color:white;border-radius:13px;
 width:42px;height:42px;font-size:26px}
.brand span {font-size:12px;color:#585d7b;letter-spacing:.3px;font-weight:600;
 border-left:1px solid #d5d9e7;padding-left:14px;margin-left:5px}
.hero {display:flex;align-items:center;justify-content:space-between;overflow:hidden;
 background:linear-gradient(112deg,#242054,#433891 80%,#5348ad);color:white;
 border-radius:24px;padding:0 24px 0 36px;min-height:194px}
.hero img {width:39%;align-self:end}
.hero strong {font-size:clamp(28px,3vw,42px);line-height:1.16;display:block;
 letter-spacing:-1.3px;margin:12px 0 8px}
.hero small {font-size:11px;letter-spacing:2px;color:#ffce9a;font-weight:700}
.hero div {padding:24px 0;color:#e3e3ff;font-size:16px}
.hero strong {color:white}
@media(max-width:700px){
 .hero img,.brand span {display:none}
 .hero {padding:0 20px;min-height:0}
 .block-container {padding:3.5rem 1rem 2rem}
}
</style>""", unsafe_allow_html=True)


def banner(hospital):
    """Draw the selected service desk with a small inline illustration."""
    if hospital:
        label, copy = "Hospital", "Explore clinic hours, sample bookings and billing support."
        center = '<rect x="131" y="46" width="100" height="118" rx="6" fill="#faf6ff"/><path fill="#ed745d" d="M175 57h12v10h10v12h-10v10h-12V79h-10V67h10z"/>'
    else:
        label, copy = "University / HEC", "Find answers about transcripts, scholarships and fees."
        center = '<path fill="#ffb57d" d="M140 86v-9a41 41 0 0 1 82 0v9Z"/><path d="M181 38V12l23 6-23 7" fill="#ffcf96" stroke="#ffcf96" stroke-width="2"/><path fill="#fdf5ec" d="M124 92l57-30 57 30v72H124Z"/><circle cx="181" cy="82" r="7" fill="#5a51a6"/>'
    windows = "".join(f'<rect x="{x}" y="{y}" width="10" height="15" rx="2" fill="#6257ad"/>'
                      for x in (74, 94, 114, 238, 258, 278) for y in (105, 130))
    trees = "".join(f'<ellipse cx="{x}" cy="128" rx="15" ry="31" fill="#6ec7bf"/><path d="M{x} 119v44" stroke="#252058" stroke-width="3"/>' for x in (48, 309))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 184">
    <circle cx="261" cy="73" r="46" fill="#ffd29e"/>
    <path d="M10 158Q22 51 130 106T351 103V171H10Z" fill="#786bcc"/>
    <path d="M61 91h240v73H61Z" fill="#c6c3fa"/>{windows}{center}
    <path d="M120 94h122M24 165h314" stroke="#ffc28e" stroke-width="5" stroke-linecap="round"/>
    <path fill="#393376" d="M164 162v-36a17 17 0 0 1 34 0v36Z"/>
    <path d="M142 105v53m77-53v53" stroke="#c6c3fa" stroke-width="11"/>{trees}
    <path d="M61 48l8 5 8-5m10-15 7 4 7-4m199 31 7 4 7-4" stroke="#faf7ff" fill="none" stroke-width="2"/>
    </svg>"""
    image = base64.b64encode(svg.encode()).decode()
    st.markdown(f'<section class="hero"><div><small>{label.upper()} &nbsp; / &nbsp; HELP DESK</small>'
                f'<strong>How can we help?</strong>{copy}</div>'
                f'<img alt="" src="data:image/svg+xml;base64,{image}"></section>', unsafe_allow_html=True)
