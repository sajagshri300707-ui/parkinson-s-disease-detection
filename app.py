import streamlit as st
import numpy as np
import pickle, os, io, tempfile
import plotly.graph_objects as go
from PIL import Image
from skimage import feature as skfeature
import cv2
import librosa
import pandas as pd

from audio_features import extract_features, features_to_vector, get_display_features
from prior_correction import PriorCorrectedModel, LOOCalibratedModel

st.set_page_config(
    page_title="NeuroScan AI — Parkinson's Detection",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═══════════════════════════════════════════════════════════
#  PALETTE  (exact colours from image + dark shades)
#
#  Backgrounds (dark shades of the palette purples/blues)
#    BG_DEEP   #1a1230   very dark purple
#    BG_CARD   #231848   dark navy-purple
#    BG_MID    #2c2058   mid dark
#    BG_HOVER  #352870
#
#  Accent colours (direct from palette)
#    LAVEN     #c8a0d0   soft lavender-pink  ← primary
#    PALE      #d8c0e8   pale lavender       ← text / light
#    PERIWI    #a0a8d0   slate periwinkle    ← secondary
#    MID_P     #6868b0   mid periwinkle      ← interactive
#    DEEP_P    #6a4a8a   deep purple         ← borders/depth
#    NAVY      #303090   deep navy           ← strong accents
#    SKY       #88c0e0   sky blue            ← info / charts
#    GREEN     #8db85a   medium green        ← healthy / pass
#    SAGE      #c8d9a0   sage green          ← healthy light
#    ROSE      #b87aaa   dusty rose          ← risk / warn
#
#  Text
#    TEXT      #d8c0e8   (pale lavender)
#    MUTED     #8878b8   (mid purple)
#    DIM       #5048a0   (dim blue-purple)
# ═══════════════════════════════════════════════════════════

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Base ── */
html,body,[class*="css"]{ font-family:'Inter',sans-serif; }
.stApp { background:#1a1230; color:#d8c0e8; }
#MainMenu,footer,header{ visibility:hidden; }
.block-container{
    padding:1.5rem 2rem 3rem 2rem !important;
    max-width:1180px !important;
    margin:0 auto !important;
}

/* ── Animations ── */
@keyframes loadBar{ 0%{width:0%} 60%{width:72%} 100%{width:100%} }
@keyframes shimmer{ 0%{background-position:0% 50%} 100%{background-position:200% 50%} }
@keyframes fadeOut{ to{opacity:0;pointer-events:none} }
@keyframes fadeUp{ from{opacity:0;transform:translateY(18px)} to{opacity:1;transform:translateY(0)} }
@keyframes blink{ 0%,100%{opacity:1} 50%{opacity:0.35} }

/* ── Loading screen ── */
.loader{
    position:fixed; inset:0; z-index:9999;
    background:linear-gradient(135deg,#1a1230 0%,#231848 50%,#1a1230 100%);
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    animation:fadeOut 0.5s ease 2.6s forwards;
}
.loader-logo{
    font-family:'Syne',sans-serif; font-size:2.6rem; font-weight:800;
    background:linear-gradient(135deg,#c8a0d0,#d8c0e8,#a0a8d0,#88c0e0);
    background-size:250%; -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    background-clip:text; animation:shimmer 2.2s linear infinite; margin-bottom:6px;
}
.loader-sub{
    font-size:0.78rem; color:#5048a0; letter-spacing:0.22em;
    text-transform:uppercase; font-weight:500; margin-bottom:42px;
}
.loader-track{ width:200px; height:2px; background:rgba(200,160,208,0.15); border-radius:100px; overflow:hidden; }
.loader-fill{
    height:100%; border-radius:100px;
    background:linear-gradient(90deg,#6a4a8a,#c8a0d0,#88c0e0);
    animation:loadBar 2.5s cubic-bezier(0.4,0,0.2,1) forwards;
}

/* ── Navbar ── */
.navbar{
    background:rgba(26,18,48,0.96); backdrop-filter:blur(20px);
    border-bottom:1px solid rgba(200,160,208,0.15);
    padding:0 2.5rem; height:60px;
    display:flex; align-items:center; justify-content:space-between;
    position:sticky; top:0; z-index:100;
    margin:0 -2rem; width:calc(100% + 4rem);
}
.nav-brand{
    font-family:'Syne',sans-serif; font-size:1.2rem; font-weight:800;
    background:linear-gradient(135deg,#c8a0d0,#a0a8d0);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
}
.nav-status{ display:flex; align-items:center; gap:7px; font-size:0.76rem; color:#5048a0; }
.dot-live{
    width:7px; height:7px; border-radius:50%;
    background:#8db85a; box-shadow:0 0 7px rgba(141,184,90,0.6);
    animation:blink 2.2s infinite;
}

/* ── Hero ── */
.hero{
    position:relative; overflow:hidden;
    border-radius:18px;
    background:linear-gradient(135deg,#231848 0%,#2c2058 55%,#231848 100%);
    border:1px solid rgba(200,160,208,0.18);
    padding:48px 44px; margin:1.5rem 0 2rem 0;
    box-shadow:0 20px 56px rgba(200,160,208,0.07);
    animation:fadeUp 0.5s ease both;
}
.hero::before{
    content:''; position:absolute; top:-80px; right:-80px;
    width:340px; height:340px; border-radius:50%;
    background:radial-gradient(circle,rgba(200,160,208,0.12) 0%,transparent 65%);
    pointer-events:none;
}
.hero::after{
    content:''; position:absolute; bottom:-60px; left:-50px;
    width:240px; height:240px; border-radius:50%;
    background:radial-gradient(circle,rgba(136,192,224,0.08) 0%,transparent 65%);
    pointer-events:none;
}
.hero-eyebrow{
    display:inline-flex; align-items:center; gap:7px;
    background:rgba(200,160,208,0.1); border:1px solid rgba(200,160,208,0.22);
    color:#c8a0d0; padding:4px 13px 4px 9px; border-radius:100px;
    font-size:0.7rem; font-weight:600; letter-spacing:0.1em;
    text-transform:uppercase; margin-bottom:18px;
}
.eyebrow-dot{ width:5px; height:5px; border-radius:50%; background:#c8a0d0; animation:blink 2s infinite; }
.hero h1{
    font-family:'Syne',sans-serif; font-size:3rem; font-weight:800;
    line-height:1.1; margin:0 0 14px 0; letter-spacing:-0.025em;
    background:linear-gradient(140deg,#d8c0e8 15%,#c8a0d0 55%,#a0a8d0 100%);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
}
.hero-desc{ font-size:0.97rem; color:#8878b8; max-width:540px; line-height:1.8; margin:0 0 32px 0; }
.hero-stats{
    display:flex; gap:0; flex-wrap:wrap;
    border:1px solid rgba(200,160,208,0.15); border-radius:12px;
    overflow:hidden; width:fit-content; background:rgba(200,160,208,0.04);
}
.hero-stat{ padding:12px 26px; text-align:center; border-right:1px solid rgba(200,160,208,0.12); }
.hero-stat:last-child{ border-right:none; }
.hero-stat-val{
    font-family:'Syne',sans-serif; font-size:1.65rem; font-weight:700; display:block;
    background:linear-gradient(135deg,#c8a0d0,#d8c0e8);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
}
.hero-stat-lbl{ font-size:0.66rem; color:#5048a0; text-transform:uppercase; letter-spacing:0.1em; font-weight:600; margin-top:1px; }

/* ── Section headings ── */
.sec-head{
    font-family:'Syne',sans-serif; font-size:1rem; font-weight:700; color:#d8c0e8;
    margin:2rem 0 0.9rem 0; display:flex; align-items:center; gap:9px;
}
.sec-head::after{
    content:''; flex:1; height:1px;
    background:linear-gradient(90deg,rgba(200,160,208,0.28),transparent); margin-left:8px;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"]{
    background:rgba(200,160,208,0.06) !important;
    border-radius:11px !important; border:1px solid rgba(200,160,208,0.14) !important;
    padding:4px !important; gap:3px !important;
}
.stTabs [data-baseweb="tab"]{
    background:transparent !important; border-radius:8px !important;
    color:#5048a0 !important; font-weight:600 !important; font-size:0.86rem !important;
    padding:8px 20px !important; border:none !important; transition:all 0.2s !important;
}
.stTabs [aria-selected="true"]{
    background:linear-gradient(135deg,#6a4a8a,#c8a0d0) !important;
    color:#1a1230 !important; font-weight:700 !important;
    box-shadow:0 3px 14px rgba(200,160,208,0.3) !important;
}

/* ── Info / tip boxes ── */
.tip{
    background:rgba(200,160,208,0.07); border:1px solid rgba(200,160,208,0.18);
    border-left:3px solid #c8a0d0; border-radius:9px; padding:13px 16px;
    font-size:0.83rem; color:#8878b8; line-height:1.7; margin-bottom:18px;
}
.warn-box{
    background:rgba(184,122,170,0.08); border:1px solid rgba(184,122,170,0.22);
    border-left:3px solid #b87aaa; border-radius:9px; padding:12px 15px;
    font-size:0.81rem; color:#b87aaa; line-height:1.6; margin-bottom:14px;
}

/* ── Cards ── */
.glass-card{
    background:linear-gradient(135deg,#231848,#2c2058);
    border:1px solid rgba(200,160,208,0.13); border-radius:14px; padding:22px;
    transition:border-color 0.22s, box-shadow 0.22s;
}
.glass-card:hover{ border-color:rgba(200,160,208,0.28); box-shadow:0 7px 26px rgba(200,160,208,0.08); }

/* ── File uploader ── */
div[data-testid="stFileUploader"]{
    background:rgba(200,160,208,0.04) !important;
    border:2px dashed rgba(200,160,208,0.22) !important;
    border-radius:13px !important; padding:16px !important;
    transition:border-color 0.2s !important;
}
div[data-testid="stFileUploader"]:hover{ border-color:rgba(200,160,208,0.42) !important; }

/* ── Button ── */
div[data-testid="stButton"]>button{
    background:linear-gradient(135deg,#6a4a8a 0%,#c8a0d0 60%,#a0a8d0 100%) !important;
    color:#1a1230 !important; font-weight:700 !important;
    border:none !important; border-radius:11px !important;
    padding:14px 0 !important; font-size:0.92rem !important;
    letter-spacing:0.06em !important; text-transform:uppercase !important;
    width:100% !important;
    box-shadow:0 6px 20px rgba(200,160,208,0.3) !important;
    transition:all 0.24s !important;
}
div[data-testid="stButton"]>button:hover{
    transform:translateY(-2px) !important;
    box-shadow:0 12px 30px rgba(200,160,208,0.45) !important;
}

/* ── Result cards ── */
.res-pos{                                       /* risk → dusty rose */
    background:linear-gradient(135deg,#2a1840,#341848);
    border:1.5px solid rgba(184,122,170,0.5);
    border-radius:16px; padding:28px; text-align:center;
    box-shadow:0 0 42px rgba(184,122,170,0.1);
    animation:fadeUp 0.45s ease both;
}
.res-neg{                                       /* healthy → sage green */
    background:linear-gradient(135deg,#1a2830,#1e3028);
    border:1.5px solid rgba(141,184,90,0.45);
    border-radius:16px; padding:28px; text-align:center;
    box-shadow:0 0 42px rgba(141,184,90,0.09);
    animation:fadeUp 0.45s ease both;
}
.res-icon { font-size:2.8rem; margin-bottom:10px; display:block; }
.res-title-pos{ font-family:'Syne',sans-serif; font-size:1.35rem; font-weight:800; color:#b87aaa; margin:0 0 5px 0; }
.res-title-neg{ font-family:'Syne',sans-serif; font-size:1.35rem; font-weight:800; color:#8db85a; margin:0 0 5px 0; }
.res-sub{ font-size:0.83rem; color:#5048a0; margin:0; }
.badge-pos{
    display:inline-block; margin-top:14px; padding:7px 20px; border-radius:100px;
    font-size:0.9rem; font-weight:700;
    background:rgba(184,122,170,0.12); color:#b87aaa; border:1px solid rgba(184,122,170,0.35);
}
.badge-neg{
    display:inline-block; margin-top:14px; padding:7px 20px; border-radius:100px;
    font-size:0.9rem; font-weight:700;
    background:rgba(141,184,90,0.12); color:#8db85a; border:1px solid rgba(141,184,90,0.35);
}

/* ── Metric tiles ── */
.metric-tile{
    background:linear-gradient(135deg,#231848,#2c2058);
    border:1px solid rgba(200,160,208,0.13); border-radius:13px;
    padding:15px 11px; text-align:center; transition:border-color 0.2s;
}
.metric-tile:hover{ border-color:rgba(200,160,208,0.28); }
.metric-val{
    font-family:'Syne',sans-serif; font-size:1.38rem; font-weight:700; display:block;
    background:linear-gradient(135deg,#c8a0d0,#d8c0e8);
    -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text;
}
.metric-lbl{ font-size:0.66rem; color:#5048a0; text-transform:uppercase; letter-spacing:0.08em; margin-top:3px; }
.metric-ref{ font-size:0.61rem; color:#352870; margin-top:1px; }

/* ── Divider ── */
.divider{
    height:1px; margin:2rem 0;
    background:linear-gradient(90deg,transparent,rgba(200,160,208,0.22),transparent); border:none;
}

/* ── Disclaimer ── */
.disclaimer{
    background:rgba(200,160,208,0.05); border:1px solid rgba(200,160,208,0.15);
    border-left:3px solid #c8a0d0; border-radius:9px; padding:11px 15px; margin-top:14px;
    font-size:0.76rem; color:#8878b8; line-height:1.6;
}

/* ── Footer cards ── */
.foot-grid{ display:grid; grid-template-columns:repeat(3,1fr); gap:13px; margin-top:2rem; }
.foot-card{
    background:linear-gradient(135deg,#231848,#2c2058);
    border:1px solid rgba(200,160,208,0.1); border-radius:14px; padding:20px 16px; text-align:center;
}
.foot-icon { font-size:1.5rem; margin-bottom:7px; display:block; }
.foot-title{ font-family:'Syne',sans-serif; font-size:0.85rem; font-weight:700; color:#d8c0e8; margin-bottom:5px; }
.foot-text { font-size:0.74rem; color:#5048a0; line-height:1.6; }

/* ── Model pill ── */
.model-pill{
    display:inline-flex; align-items:center; gap:7px;
    background:rgba(200,160,208,0.08); border:1px solid rgba(200,160,208,0.2);
    border-radius:100px; padding:5px 14px; font-size:0.76rem;
    color:#c8a0d0; font-weight:600; margin-bottom:16px;
}

/* ── Inputs ── */
div[data-testid="stNumberInput"] label{
    font-size:0.73rem !important; color:#5048a0 !important;
}
div[data-testid="stNumberInput"] input{
    background:rgba(200,160,208,0.05) !important;
    border:1px solid rgba(200,160,208,0.16) !important;
    border-radius:9px !important; color:#d8c0e8 !important; font-size:0.86rem !important;
}
</style>
""", unsafe_allow_html=True)

# ── Plotly theme ──────────────────────────────────────────────────────────────
PLOT = dict(
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='Inter', color='#8878b8', size=11),
    margin=dict(l=32, r=14, t=32, b=32),
)
LAV   = '#c8a0d0'   # soft lavender-pink  (primary)
LAV_D = '#6a4a8a'   # deep purple
LAV_L = '#d8c0e8'   # pale lavender
SKY   = '#88c0e0'   # sky blue
GREEN = '#8db85a'   # medium green
ROSE  = '#b87aaa'   # dusty rose
PERI  = '#a0a8d0'   # slate periwinkle

# ── Load models ───────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))

@st.cache_resource
def load_speech_model():
    with open(os.path.join(BASE, "best_model.pkl"), "rb") as f:
        return pickle.load(f)

@st.cache_resource
def load_drawing_model():
    p = os.path.join(BASE, "drawing_model.pkl")
    if not os.path.exists(p): return None
    with open(p, "rb") as f: return pickle.load(f)

try:    sp_art = load_speech_model(); SPEECH_READY = True
except: SPEECH_READY = False

dr_art = load_drawing_model()
DRAWING_READY = dr_art is not None

for k in ['speech_prob','spiral_prob','voice_features','voice_y','voice_sr']:
    if k not in st.session_state: st.session_state[k] = None

# ── Kinematic extraction helper ───────────────────────────────────────────────
def extract_kin_vec(content):
    rows = []
    for line in content.strip().split('\n'):
        p = line.strip().split(';')
        if len(p) >= 6:
            try: rows.append({'x':float(p[0]),'y':float(p[1]),'button':int(p[2]),
                               'pressure':float(p[3]),'tilt':float(p[4]),'timestamp':float(p[5])})
            except: pass
    if len(rows) < 5: return None, None
    df = pd.DataFrame(rows)
    x=df['x'].values; y=df['y'].values; pr=df['pressure'].values; ts=df['timestamp'].values
    dt=np.diff(ts); dt=np.where(dt==0,1e-3,dt)
    dx=np.diff(x); dy=np.diff(y)
    vel=np.sqrt(dx**2+dy**2)/dt
    acc=np.abs(np.diff(vel))/dt[1:] if len(vel)>1 else np.array([0.])
    jerk=np.abs(np.diff(acc))/dt[2:] if len(acc)>1 else np.array([0.])
    ang=np.arctan2(dy,dx+1e-9); ang_ch=np.abs(np.diff(np.unwrap(ang)))
    tp=float(np.sum(np.sqrt(dx**2+dy**2))); dd=float(np.sqrt((x[-1]-x[0])**2+(y[-1]-y[0])**2)+1e-9)
    if len(vel)>10:
        vn=vel-np.mean(vel); ac=np.correlate(vn,vn,mode='full'); ac=ac[len(ac)//2:]; ac/=(ac[0]+1e-9)
        vc1=float(ac[1]) if len(ac)>1 else 0.; vc5=float(ac[5]) if len(ac)>5 else 0.
    else: vc1=vc5=0.
    kin={'pressure_mean':float(np.mean(pr)),'pressure_std':float(np.std(pr)),
         'pressure_min':float(np.min(pr)),'pressure_max':float(np.max(pr)),
         'pressure_range':float(np.max(pr)-np.min(pr)),'pressure_cv':float(np.std(pr)/(np.mean(pr)+1e-9)),
         'vel_mean':float(np.mean(vel)),'vel_std':float(np.std(vel)),'vel_max':float(np.max(vel)),
         'vel_cv':float(np.std(vel)/(np.mean(vel)+1e-9)),
         'vel_p25':float(np.percentile(vel,25)),'vel_p75':float(np.percentile(vel,75)),
         'acc_mean':float(np.mean(acc)),'acc_std':float(np.std(acc)),'acc_max':float(np.max(acc)),
         'acc_cv':float(np.std(acc)/(np.mean(acc)+1e-9)),
         'jerk_mean':float(np.mean(jerk)),'jerk_std':float(np.std(jerk)),'jerk_max':float(np.max(jerk)),
         'angle_change_mean':float(np.mean(ang_ch)),'angle_change_std':float(np.std(ang_ch)),
         'angle_change_max':float(np.max(ang_ch)),'smoothness_ratio':tp/dd,
         'vel_autocorr_1':vc1,'vel_autocorr_5':vc5,
         'x_range':float(np.max(x)-np.min(x)),'y_range':float(np.max(y)-np.min(y)),
         'aspect_ratio':float((np.max(x)-np.min(x))/(np.max(y)-np.min(y)+1e-9)),
         'total_duration':float(ts[-1]-ts[0]),'num_points':float(len(df))}
    kin_cols = dr_art['kin_cols'] if dr_art else list(kin.keys())
    vec = np.array([[kin.get(c,0.) for c in kin_cols]])
    return vec, kin

def predict_drawing_image(pil_img):
    if not DRAWING_READY or not dr_art.get('hog_model') or not dr_art.get('hog_pca'):
        return None, None
    img  = cv2.cvtColor(np.array(pil_img.convert('RGB')), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray,(200,200))
    gray = cv2.threshold(gray,0,255,cv2.THRESH_BINARY_INV|cv2.THRESH_OTSU)[1]
    hog  = skfeature.hog(gray,orientations=9,pixels_per_cell=(10,10),
                          cells_per_block=(2,2),transform_sqrt=True,block_norm="L1")
    prob = dr_art['hog_model'].predict_proba(dr_art['hog_pca'].transform(hog.reshape(1,-1)))[0]
    return ("parkinson" if prob[1]>=0.5 else "healthy"), float(prob[1])

# ── Loading screen ────────────────────────────────────────────────────────────
st.markdown("""
<div class="loader" id="loader">
    <div class="loader-logo">NeuroScan AI</div>
    <div class="loader-sub">Parkinson's Detection System</div>
    <div class="loader-track"><div class="loader-fill"></div></div>
</div>
<script>setTimeout(()=>{const e=document.getElementById('loader');if(e)e.style.display='none';},3100);</script>
""", unsafe_allow_html=True)

# ── Navbar ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="navbar">
    <div class="nav-brand">🧬 NeuroScan AI</div>
    <div class="nav-status"><div class="dot-live"></div>System Online &nbsp;·&nbsp; Research Use Only</div>
</div>
""", unsafe_allow_html=True)

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-eyebrow"><div class="eyebrow-dot"></div>Multi-Modal AI Diagnostics</div>
    <h1>Parkinson's Disease<br>Detection System</h1>
    <p class="hero-desc">Upload a voice recording or spiral drawing — clinical biomarkers are extracted automatically and a comprehensive diagnostic report is generated.</p>
    <div class="hero-stats">
        <div class="hero-stat"><span class="hero-stat-val">91.4%</span><div class="hero-stat-lbl">Voice Accuracy</div></div>
        <div class="hero-stat"><span class="hero-stat-val">0.961</span><div class="hero-stat-lbl">ROC-AUC</div></div>
        <div class="hero-stat"><span class="hero-stat-val">95.0%</span><div class="hero-stat-lbl">Drawing LOO</div></div>
        <div class="hero-stat"><span class="hero-stat-val">2</span><div class="hero-stat-lbl">Modalities</div></div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["🎙️  Voice Analysis","✍️  Drawing Analysis","📊  Diagnostic Report"])

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab1:
    st.markdown('<div class="sec-head">🎙️ Voice Recording Analysis</div>', unsafe_allow_html=True)
    if not SPEECH_READY:
        st.error("Run `python retrain_librosa.py` first.")
    else:
        st.markdown('<div class="tip"><strong>How to record:</strong> Say a sustained <strong>"Ahhh"</strong> vowel for 3–5 seconds in a quiet room. Export as WAV from Windows Voice Recorder or any mic app. 752 biomarkers are extracted automatically via Praat algorithms.</div>', unsafe_allow_html=True)
        audio_file = st.file_uploader("Upload voice recording", type=["wav","mp3","ogg","flac","m4a"], key="au")
        if audio_file:
            st.audio(audio_file)
            if st.button("🔬  Analyse Voice Biomarkers", use_container_width=True, key="vbtn"):
                with st.spinner("Extracting biomarkers…"):
                    try:
                        sfx = "."+audio_file.name.split(".")[-1]
                        with tempfile.NamedTemporaryFile(delete=False, suffix=sfx) as tmp:
                            tmp.write(audio_file.read()); tp = tmp.name
                        feats = extract_features(tp)
                        os.unlink(tp)
                        audio_file.seek(0)
                        y_d, sr_d = librosa.load(io.BytesIO(audio_file.read()), sr=22050, mono=True)
                        st.session_state.voice_y = y_d
                        st.session_state.voice_sr = sr_d
                        st.session_state.voice_features = feats
                        vec  = features_to_vector(feats, sp_art['all_features'])
                        sc   = sp_art['scaler'].transform(vec)
                        sel  = sp_art['selector'].transform(sc)
                        pred = sp_art['model'].predict(sel)[0]
                        prob = sp_art['model'].predict_proba(sel)[0]
                        st.session_state.speech_prob = prob[1]
                        pp, pn = prob[1]*100, prob[0]*100

                        st.markdown('<hr class="divider">', unsafe_allow_html=True)
                        c1, c2 = st.columns(2)
                        with c1:
                            if pred==1:
                                st.markdown(f'<div class="res-pos"><span class="res-icon">🔴</span><p class="res-title-pos">Parkinson\'s Detected</p><p class="res-sub">Voice biomarkers indicate Parkinson\'s patterns</p><span class="badge-pos">Confidence: {pp:.1f}%</span></div>', unsafe_allow_html=True)
                            else:
                                st.markdown(f'<div class="res-neg"><span class="res-icon">🟢</span><p class="res-title-neg">No Parkinson\'s Detected</p><p class="res-sub">Voice biomarkers appear within healthy ranges</p><span class="badge-neg">Confidence: {pn:.1f}%</span></div>', unsafe_allow_html=True)
                        with c2:
                            fig = go.Figure(go.Indicator(
                                mode="gauge+number", value=pp,
                                number={'suffix':'%','font':{'size':36,'color':LAV}},
                                title={'text':"Parkinson's Risk",'font':{'color':'#8878b8','size':12}},
                                gauge={'axis':{'range':[0,100],'tickcolor':'#352870'},
                                       'bar':{'color':ROSE if pred==1 else GREEN,'thickness':0.22},
                                       'bgcolor':'rgba(200,160,208,0.04)',
                                       'bordercolor':'rgba(200,160,208,0.1)',
                                       'steps':[{'range':[0,35],'color':'rgba(141,184,90,0.07)'},
                                                 {'range':[35,65],'color':'rgba(160,168,208,0.07)'},
                                                 {'range':[65,100],'color':'rgba(184,122,170,0.07)'}],
                                       'threshold':{'line':{'color':'#c8d9a0','width':2},'thickness':0.75,'value':50}}))
                            fig.update_layout(**PLOT, height=250)
                            st.plotly_chart(fig, use_container_width=True)

                        st.markdown('<div class="sec-head">🔑 Key Biomarkers</div>', unsafe_allow_html=True)
                        mets = [('Jitter (%)',feats.get('locPctJitter',0)*100,'< 1.04'),
                                ('Shimmer',feats.get('locShimmer',0),'< 0.167'),
                                ('HNR (dB)',feats.get('meanHarmToNoiseHarmonicity',0),'> 20'),
                                ('PPE',feats.get('PPE',0),'< 0.18'),
                                ('DFA',feats.get('DFA',0),'~0.72'),
                                ('RPDE',feats.get('RPDE',0),'< 0.5'),
                                ('NHR',feats.get('meanNoiseToHarmHarmonicity',0),'< 0.03'),
                                ('Intensity',feats.get('meanIntensity',0),'70–80 dB')]
                        cols4 = st.columns(4)
                        for i,(lbl,val,ref) in enumerate(mets):
                            with cols4[i%4]:
                                st.markdown(f'<div class="metric-tile"><span class="metric-val">{val:.4f}</span><div class="metric-lbl">{lbl}</div><div class="metric-ref">{ref}</div></div>', unsafe_allow_html=True)

                        st.markdown('<div class="sec-head">📈 Waveform</div>', unsafe_allow_html=True)
                        t = np.linspace(0,len(y_d)/sr_d,len(y_d))
                        fw = go.Figure()
                        fw.add_trace(go.Scatter(x=t[::50],y=y_d[::50],mode='lines',
                            line=dict(color=LAV,width=1),fill='tozeroy',fillcolor='rgba(200,160,208,0.07)'))
                        fw.update_layout(**PLOT,height=170,
                            xaxis=dict(title='Time (s)',gridcolor='rgba(200,160,208,0.07)'),
                            yaxis=dict(title='Amp',gridcolor='rgba(200,160,208,0.07)'))
                        st.plotly_chart(fw, use_container_width=True)

                        st.markdown('<div class="sec-head">🎛️ Mel Spectrogram</div>', unsafe_allow_html=True)
                        S = librosa.power_to_db(librosa.feature.melspectrogram(y=y_d,sr=sr_d,n_mels=64),ref=np.max)
                        fs = go.Figure(go.Heatmap(z=S,
                            colorscale=[[0,'#1a1230'],[0.25,'#2c2058'],[0.55,LAV_D],[0.8,LAV],[1,LAV_L]],
                            showscale=True,colorbar=dict(title='dB',tickfont=dict(color='#5048a0'))))
                        fs.update_layout(**PLOT,height=190,
                            xaxis=dict(title='Frame',gridcolor='rgba(200,160,208,0.06)'),
                            yaxis=dict(title='Mel Band'))
                        st.plotly_chart(fs, use_container_width=True)

                        st.markdown('<div class="disclaimer">⚠️ For research and educational use only — not a substitute for clinical diagnosis.</div>', unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"Error: {e}")
        else:
            st.markdown("""
            <div style="background:rgba(200,160,208,0.04);border:1px solid rgba(200,160,208,0.1);
            border-radius:14px;padding:48px;text-align:center;">
                <div style="font-size:3rem;margin-bottom:12px;">🎙️</div>
                <div style="font-family:'Syne',sans-serif;font-size:1rem;font-weight:700;color:#352870;">Upload a voice recording to begin</div>
                <div style="font-size:0.8rem;color:#2c2058;margin-top:6px;">WAV · MP3 · OGG · FLAC · M4A</div>
                <div style="margin-top:18px;background:rgba(200,160,208,0.07);border-radius:9px;padding:12px 16px;
                display:inline-block;font-size:0.8rem;color:#6a4a8a;">
                    💡 Say "Ahhh" steadily for 3–5 s · quiet room · 15 cm from mic
                </div>
            </div>""", unsafe_allow_html=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab2:
    st.markdown('<div class="sec-head">✍️ Drawing Tremor Analysis</div>', unsafe_allow_html=True)
    if not DRAWING_READY:
        st.warning("Run `python train_drawing_model.py` first.")
    else:
        kav = dr_art.get('kin_accuracy', dr_art.get('loo_accuracy',0))
        st.markdown(f'<div class="model-pill">🌲 {dr_art.get("kin_name","RF")} &nbsp;·&nbsp; LOO {kav*100:.0f}% &nbsp;·&nbsp; {dr_art.get("n_healthy",0)}H + {dr_art.get("n_pwp",0)}P</div>', unsafe_allow_html=True)

        dt_a, dt_b = st.tabs(["📄  Tablet Data (.txt)","🖼️  Spiral Image"])

        with dt_a:
            st.markdown('<div class="tip">Upload the raw <code>.txt</code> tablet file (x;y;button;pressure;tilt;timestamp). The model extracts 30 kinematic features — velocity, jerk, pressure, smoothness — for highest accuracy.</div>', unsafe_allow_html=True)
            tf = st.file_uploader("Upload tablet .txt file", type=["txt"], key="txt")
            if tf:
                cont = tf.read().decode('utf-8',errors='ignore')
                npt  = len([l for l in cont.strip().split('\n') if l.strip()])
                st.markdown(f'<div style="color:#5048a0;font-size:0.78rem;margin-bottom:8px;">📄 {npt} data points</div>', unsafe_allow_html=True)
                if st.button("🔬  Analyse Drawing", use_container_width=True, key="dbtn"):
                    with st.spinner("Extracting kinematics…"):
                        vec, kin = extract_kin_vec(cont)
                    if vec is None:
                        st.error("Could not parse — expected x;y;button;pressure;tilt;timestamp")
                    else:
                        prb  = dr_art['kin_model'].predict_proba(vec)[0]
                        lbl  = "parkinson" if prb[1]>=0.5 else "healthy"
                        st.session_state.spiral_prob = float(prb[1])
                        pp, pn = prb[1]*100, prb[0]*100

                        r1,r2 = st.columns(2)
                        with r1:
                            if lbl=='parkinson':
                                st.markdown(f'<div class="res-pos"><span class="res-icon">🔴</span><p class="res-title-pos">Parkinson\'s Detected</p><p class="res-sub">Pen kinematics indicate tremor patterns</p><span class="badge-pos">Risk: {pp:.1f}%</span></div>', unsafe_allow_html=True)
                            else:
                                st.markdown(f'<div class="res-neg"><span class="res-icon">🟢</span><p class="res-title-neg">Healthy Pattern</p><p class="res-sub">Pen kinematics appear normal</p><span class="badge-neg">Healthy: {pn:.1f}%</span></div>', unsafe_allow_html=True)
                        with r2:
                            fg = go.Figure(go.Indicator(
                                mode="gauge+number",value=pp,
                                number={'suffix':'%','font':{'size':28,'color':LAV}},
                                title={'text':"Risk",'font':{'color':'#8878b8','size':11}},
                                gauge={'axis':{'range':[0,100],'tickcolor':'#352870'},
                                       'bar':{'color':ROSE if lbl=='parkinson' else GREEN},
                                       'bgcolor':'rgba(200,160,208,0.04)',
                                       'bordercolor':'rgba(200,160,208,0.1)',
                                       'steps':[{'range':[0,35],'color':'rgba(141,184,90,0.07)'},
                                                 {'range':[65,100],'color':'rgba(184,122,170,0.07)'}]}))
                            fg.update_layout(**PLOT,height=210)
                            st.plotly_chart(fg, use_container_width=True)

                        st.markdown('<div class="sec-head">📊 Kinematic Features</div>', unsafe_allow_html=True)
                        k1,k2 = st.columns(2)
                        with k1:
                            nms=['Vel Mean','Vel Std','Acc Mean','Jerk Mean','Jerk Std']
                            vs=[kin.get('vel_mean',0),kin.get('vel_std',0),kin.get('acc_mean',0),kin.get('jerk_mean',0),kin.get('jerk_std',0)]
                            fk=go.Figure(go.Bar(x=nms,y=vs,marker_color=LAV,marker_line=dict(width=0),
                                text=[f'{v:.3f}' for v in vs],textposition='outside',textfont=dict(color=LAV_L,size=9)))
                            fk.update_layout(**PLOT,height=230,title=dict(text='Velocity & Jerk',font=dict(color='#8878b8',size=12)),
                                xaxis=dict(gridcolor='rgba(200,160,208,0.07)',tickfont=dict(size=8)),
                                yaxis=dict(gridcolor='rgba(200,160,208,0.07)'),showlegend=False)
                            st.plotly_chart(fk,use_container_width=True)
                        with k2:
                            fpb=go.Figure(go.Bar(x=['Mean','Std','Range','CV'],
                                y=[kin.get('pressure_mean',0),kin.get('pressure_std',0),kin.get('pressure_range',0),kin.get('pressure_cv',0)],
                                marker_color=PERI,marker_line=dict(width=0)))
                            fpb.update_layout(**PLOT,height=230,title=dict(text='Pressure',font=dict(color='#8878b8',size=12)),
                                xaxis=dict(gridcolor='rgba(200,160,208,0.07)'),
                                yaxis=dict(gridcolor='rgba(200,160,208,0.07)'),showlegend=False)
                            st.plotly_chart(fpb,use_container_width=True)

                        st.markdown('<div class="sec-head">✏️ Pen Trajectory</div>', unsafe_allow_html=True)
                        rp=[]
                        for line in cont.strip().split('\n'):
                            pts=line.strip().split(';')
                            if len(pts)>=4:
                                try: rp.append({'x':float(pts[0]),'y':float(pts[1])})
                                except: pass
                        if rp:
                            dft=pd.DataFrame(rp)
                            ftr=go.Figure()
                            ftr.add_trace(go.Scatter(x=dft['x'],y=dft['y'],mode='lines',
                                line=dict(color=LAV,width=1.4)))
                            ftr.update_layout(**PLOT,height=270,
                                xaxis=dict(title='X',gridcolor='rgba(200,160,208,0.06)',scaleanchor='y'),
                                yaxis=dict(title='Y',gridcolor='rgba(200,160,208,0.06)',autorange='reversed'),
                                title=dict(text='Pen Trajectory',font=dict(color='#8878b8',size=12)))
                            st.plotly_chart(ftr,use_container_width=True)

        with dt_b:
            st.markdown('<div class="warn-box">⚠️ The image model was trained on digitally-rendered tablet spirals, not hand-drawn photos. Accuracy on phone camera photos is limited. Use Tablet Data for best results.</div>', unsafe_allow_html=True)
            imf = st.file_uploader("Upload spiral image", type=["png","jpg","jpeg"], key="img")
            if imf:
                pil = Image.open(imf)
                st.image(pil, use_container_width=True)
                lb, pb = predict_drawing_image(pil)
                if lb:
                    st.session_state.spiral_prob = st.session_state.spiral_prob or float(pb)
                    p_p = pb*100
                    if lb=='parkinson':
                        st.markdown(f'<div class="res-pos" style="padding:16px;"><span style="font-size:1.4rem;">🔴</span> <strong style="color:#b87aaa;">Tremor detected</strong> — {p_p:.1f}% risk</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="res-neg" style="padding:16px;"><span style="font-size:1.4rem;">🟢</span> <strong style="color:#8db85a;">Healthy pattern</strong> — {100-p_p:.1f}% confidence</div>', unsafe_allow_html=True)
                else:
                    st.info("HOG image model not available.")

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab3:
    st.markdown('<div class="sec-head">📊 Comprehensive Diagnostic Report</div>', unsafe_allow_html=True)
    sp  = st.session_state.speech_prob
    spr = st.session_state.spiral_prob
    fts = st.session_state.voice_features
    avail = {k:v for k,v in [("Voice",sp),("Drawing",spr)] if v is not None}

    if not avail:
        st.markdown("""
        <div style="background:rgba(200,160,208,0.04);border:1px solid rgba(200,160,208,0.1);
        border-radius:14px;padding:48px;text-align:center;">
            <div style="font-size:2.8rem;margin-bottom:12px;">📋</div>
            <div style="font-family:'Syne',sans-serif;font-size:0.95rem;font-weight:700;color:#352870;">No analyses run yet</div>
            <div style="font-size:0.8rem;color:#2c2058;margin-top:6px;">
                Complete <strong style="color:#6a4a8a;">Voice Analysis</strong> and/or
                <strong style="color:#6a4a8a;">Drawing Analysis</strong> first.
            </div>
        </div>""", unsafe_allow_html=True)
    else:
        W = {"Voice":0.6,"Drawing":0.4}
        tw = sum(W[k] for k in avail)
        fused = sum(avail[k]*W[k] for k in avail)/tw
        ipos  = fused>=0.5

        mc, sc = st.columns([3,2])
        with mc:
            cv = ROSE if ipos else GREEN
            ff = go.Figure(go.Indicator(
                mode="gauge+number+delta", value=fused*100,
                delta={'reference':50,'valueformat':'.1f',
                       'increasing':{'color':ROSE},'decreasing':{'color':GREEN}},
                number={'suffix':'%','font':{'size':50,'color':LAV,'family':'Syne'}},
                title={'text':"Combined Risk Score",'font':{'color':'#8878b8','size':12}},
                gauge={'axis':{'range':[0,100],'tickcolor':'#352870','tickfont':{'color':'#5048a0'}},
                       'bar':{'color':cv,'thickness':0.2},
                       'bgcolor':'rgba(200,160,208,0.03)',
                       'borderwidth':1,'bordercolor':'rgba(200,160,208,0.1)',
                       'steps':[{'range':[0,35],'color':'rgba(141,184,90,0.07)'},
                                 {'range':[35,65],'color':'rgba(160,168,208,0.07)'},
                                 {'range':[65,100],'color':'rgba(184,122,170,0.07)'}],
                       'threshold':{'line':{'color':'#c8d9a0','width':2},'thickness':0.75,'value':50}}))
            ff.update_layout(**PLOT,height=310)
            st.plotly_chart(ff,use_container_width=True)

        with sc:
            if ipos:
                st.markdown(f'<div class="res-pos" style="margin-top:0;"><span class="res-icon">🔴</span><p class="res-title-pos">Parkinson\'s Detected</p><p class="res-sub">Multi-modal analysis indicates Parkinson\'s disease patterns</p><span class="badge-pos">Risk: {fused*100:.1f}%</span></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="res-neg" style="margin-top:0;"><span class="res-icon">🟢</span><p class="res-title-neg">No Parkinson\'s Detected</p><p class="res-sub">Biomarkers appear consistent with healthy baselines</p><span class="badge-neg">Healthy: {(1-fused)*100:.1f}%</span></div>', unsafe_allow_html=True)

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        st.markdown('<div class="sec-head">📊 Modality Breakdown</div>', unsafe_allow_html=True)
        ml = list(avail.keys()); mv = [avail[k]*100 for k in ml]
        fb = go.Figure()
        fb.add_trace(go.Bar(x=ml,y=mv,
            marker_color=[ROSE if v>=50 else GREEN for v in mv],marker_line=dict(width=0),
            text=[f"{v:.1f}%" for v in mv],textposition='outside',textfont=dict(color=LAV_L,size=12)))
        fb.add_hline(y=50,line_dash="dash",line_color="#c8d9a0",line_width=1.5,
                     annotation_text="Threshold",annotation_font_color="#c8d9a0")
        fb.update_layout(**PLOT,height=250,
            xaxis=dict(gridcolor='rgba(200,160,208,0.06)'),
            yaxis=dict(range=[0,115],title="Risk (%)",gridcolor='rgba(200,160,208,0.06)'),showlegend=False)
        st.plotly_chart(fb,use_container_width=True)

        if fts:
            st.markdown('<div class="sec-head">🔬 Voice Biomarker Deep Dive</div>', unsafe_allow_html=True)
            r1,r2 = st.columns(2)
            with r1:
                cats = ['Jitter','Shimmer','NHR','PPE','DFA','RPDE']
                href = [10,10,3,15,72,40]
                pv   = [min(fts.get('locPctJitter',0)*2000,100),
                        min(fts.get('locShimmer',0)*600,100),
                        min(fts.get('meanNoiseToHarmHarmonicity',0)*200,100),
                        fts.get('PPE',0)*100, fts.get('DFA',0)*100, fts.get('RPDE',0)*100]
                fr = go.Figure()
                fr.add_trace(go.Scatterpolar(r=href+[href[0]],theta=cats+[cats[0]],
                    fill='toself',name='Healthy',line_color=GREEN,fillcolor='rgba(141,184,90,0.1)'))
                fr.add_trace(go.Scatterpolar(r=pv+[pv[0]],theta=cats+[cats[0]],
                    fill='toself',name='Patient',line_color=LAV,fillcolor='rgba(200,160,208,0.14)'))
                fr.update_layout(**PLOT,height=290,
                    polar=dict(bgcolor='rgba(200,160,208,0.02)',
                               radialaxis=dict(visible=True,range=[0,100],gridcolor='rgba(200,160,208,0.08)',tickfont=dict(color='#352870',size=8)),
                               angularaxis=dict(gridcolor='rgba(200,160,208,0.08)',tickfont=dict(color='#8878b8'))),
                    legend=dict(font=dict(color='#8878b8'),bgcolor='rgba(0,0,0,0)'),
                    title=dict(text='Biomarker Radar',font=dict(color='#8878b8',size=12)))
                st.plotly_chart(fr,use_container_width=True)
            with r2:
                mv2 = [fts.get(f'mean_MFCC_{n}_coef',0)
                       for n in ['0th','1st','2nd','3rd','4th','5th','6th','7th','8th','9th','10th','11th','12th']]
                fm = go.Figure(go.Bar(x=[f'M{i+1}' for i in range(13)],y=mv2,
                    marker_color=[LAV if v>0 else LAV_D for v in mv2],marker_line=dict(width=0)))
                fm.update_layout(**PLOT,height=290,
                    title=dict(text='MFCC Coefficients',font=dict(color='#8878b8',size=12)),
                    xaxis=dict(gridcolor='rgba(200,160,208,0.06)',tickfont=dict(size=8)),
                    yaxis=dict(gridcolor='rgba(200,160,208,0.06)'),showlegend=False)
                st.plotly_chart(fm,use_container_width=True)

            st.markdown('<div class="sec-head">📉 Jitter & Shimmer vs Thresholds</div>', unsafe_allow_html=True)
            jc1,jc2 = st.columns(2)
            with jc1:
                jn=['Local %','Abs','RAP','PPQ5']; jv=[fts.get('locPctJitter',0)*100,fts.get('locAbsJitter',0)*1000,fts.get('rapJitter',0)*100,fts.get('ppq5Jitter',0)*100]; jt=[1.04,0.083,0.68,0.84]
                fj=go.Figure()
                fj.add_trace(go.Bar(name='Patient',x=jn,y=jv,marker_color=LAV,marker_line=dict(width=0)))
                fj.add_trace(go.Scatter(name='Threshold',x=jn,y=jt,mode='markers+lines',line=dict(color='#c8d9a0',dash='dash',width=1.5),marker=dict(color='#c8d9a0',size=7)))
                fj.update_layout(**PLOT,height=230,title=dict(text='Jitter',font=dict(color='#8878b8',size=12)),
                    xaxis=dict(gridcolor='rgba(200,160,208,0.06)',tickfont=dict(size=8)),yaxis=dict(gridcolor='rgba(200,160,208,0.06)'),
                    legend=dict(font=dict(color='#8878b8',size=9),bgcolor='rgba(0,0,0,0)'))
                st.plotly_chart(fj,use_container_width=True)
            with jc2:
                sn=['Local','dB','APQ3','APQ11']; sv=[fts.get('locShimmer',0),fts.get('locDbShimmer',0),fts.get('apq3Shimmer',0),fts.get('apq11Shimmer',0)]; stv=[0.167,1.638,0.097,0.131]
                fs2=go.Figure()
                fs2.add_trace(go.Bar(name='Patient',x=sn,y=sv,marker_color=SKY,marker_line=dict(width=0)))
                fs2.add_trace(go.Scatter(name='Threshold',x=sn,y=stv,mode='markers+lines',line=dict(color='#c8d9a0',dash='dash',width=1.5),marker=dict(color='#c8d9a0',size=7)))
                fs2.update_layout(**PLOT,height=230,title=dict(text='Shimmer',font=dict(color='#8878b8',size=12)),
                    xaxis=dict(gridcolor='rgba(200,160,208,0.06)',tickfont=dict(size=8)),yaxis=dict(gridcolor='rgba(200,160,208,0.06)'),
                    legend=dict(font=dict(color='#8878b8',size=9),bgcolor='rgba(0,0,0,0)'))
                st.plotly_chart(fs2,use_container_width=True)

        st.markdown('<hr class="divider">', unsafe_allow_html=True)
        st.markdown('<div class="sec-head">📋 Summary</div>', unsafe_allow_html=True)
        rows_t = []
        for mod,prb in avail.items():
            rows_t.append({"Modality":mod,"Risk Score":f"{prb*100:.1f}%","Weight":f"{W[mod]*100:.0f}%","Assessment":"🔴 High Risk" if prb>=0.5 else "🟢 Low Risk"})
        rows_t.append({"Modality":"**Combined**","Risk Score":f"**{fused*100:.1f}%**","Weight":"—","Assessment":"**🔴 Detected**" if ipos else "**🟢 Not Detected**"})
        st.dataframe(pd.DataFrame(rows_t),use_container_width=True,hide_index=True)
        st.markdown('<div class="disclaimer">⚠️ For research and educational use only — not a substitute for clinical diagnosis by a qualified neurologist.</div>', unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown('<hr class="divider">', unsafe_allow_html=True)
st.markdown("""
<div class="foot-grid">
    <div class="foot-card"><span class="foot-icon">🎙️</span><div class="foot-title">Voice AI</div>
    <div class="foot-text">Praat-exact extraction via parselmouth. XGBoost + prior correction. 91.4% accuracy · 757 patients.</div></div>
    <div class="foot-card"><span class="foot-icon">✍️</span><div class="foot-title">Drawing AI</div>
    <div class="foot-text">30 kinematic features from tablet pen strokes. Random Forest + LOO calibration. 95% LOO accuracy.</div></div>
    <div class="foot-card"><span class="foot-icon">📊</span><div class="foot-title">Fusion Report</div>
    <div class="foot-text">Weighted late fusion · Plotly charts: waveform, spectrogram, radar, MFCC, Jitter/Shimmer.</div></div>
</div>
<div style="text-align:center;color:#2c2058;font-size:0.7rem;margin-top:1.8rem;padding-bottom:0.8rem;">
    NeuroScan AI &nbsp;·&nbsp; For Research Use Only
</div>
""", unsafe_allow_html=True)
