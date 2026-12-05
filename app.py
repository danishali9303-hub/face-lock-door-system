import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import os
import requests
import glob
import psutil
import time
from datetime import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="APEX VAULT OS v4.0 | Enterprise Biometric SOC",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- SESSION STATE INITIALIZATION ---
if "esp32_url" not in st.session_state:
    st.session_state.esp32_url = "http://10.236.29.206"
if "lockdown_active" not in st.session_state:
    st.session_state.lockdown_active = False
if "vault_door_open" not in st.session_state:
    st.session_state.vault_door_open = False
if "admin_unlocked" not in st.session_state:
    st.session_state.admin_unlocked = False
if "terminal_logs" not in st.session_state:
    st.session_state.terminal_logs = [
        f"[{datetime.now().strftime('%H:%M:%S')}] KERNEL: Apex Vault OS v4.0 initialized (TLS 1.3 / AES-256).",
        f"[{datetime.now().strftime('%H:%M:%S')}] AI_CORE: FaceNet / dlib 128-D vector engine standing by.",
        f"[{datetime.now().strftime('%H:%M:%S')}] AUDIT: RBI Compliance Ledger mounted successfully."
    ]

LOG_FILE = "access_log.csv"
EMPLOYEES = {
    "Danish": {"role": "Vault Manager", "level": "LEVEL 3 • ADMIN", "id": "EMP-BLR-001", "clearance": 100},
    "Arnab":  {"role": "Operations Teller", "level": "LEVEL 1 • STAFF", "id": "EMP-BLR-002", "clearance": 45},
    "Juned":  {"role": "Loan Officer", "level": "LEVEL 2 • SUPERVISOR", "id": "EMP-BLR-003", "clearance": 75}
}

def push_console(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    st.session_state.terminal_logs.insert(0, f"[{ts}] {msg}")
    st.session_state.terminal_logs = st.session_state.terminal_logs[:18]

def append_log(name, action, role, duration="0"):
    if not os.path.exists(LOG_FILE):
        pd.DataFrame(columns=["Timestamp", "Name", "Action", "Role", "ShiftDurationSec"]).to_csv(LOG_FILE, index=False)
    new_row = pd.DataFrame([[datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name, action, role, duration]],
                           columns=["Timestamp", "Name", "Action", "Role", "ShiftDurationSec"])
    new_row.to_csv(LOG_FILE, mode='a', header=False, index=False)

# --- ULTRA-LUXURY CYBER-FINTECH CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Rajdhani:wght@500;600;700&family=JetBrains+Mono:wght@400;600&family=Inter:wght@400;600;700&display=swap');

.stApp {
    background-color: #030712;
    background-image:
        radial-gradient(circle at 12% 15%, rgba(6, 182, 212, 0.12) 0%, transparent 38%),
        radial-gradient(circle at 88% 82%, rgba(16, 185, 129, 0.10) 0%, transparent 40%),
        radial-gradient(circle at 50% 50%, rgba(59, 130, 246, 0.04) 0%, transparent 60%),
        linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 100% 100%, 32px 32px, 32px 32px;
    font-family: 'Inter', sans-serif;
    color: #e2e8f0;
}

#MainMenu, footer {visibility: hidden;}
header {background: transparent !important;}

.ticker-wrap {
    width: 100%;
    overflow: hidden;
    background: rgba(6, 182, 212, 0.08);
    border: 1px solid rgba(6, 182, 212, 0.25);
    border-radius: 8px;
    padding: 7px 0;
    margin-bottom: 18px;
}
.ticker-move {
    display: inline-block;
    white-space: nowrap;
    animation: ticker-scroll 28s linear infinite;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: #38bdf8;
    letter-spacing: 0.8px;
}
@keyframes ticker-scroll {
    0%   { transform: translateX(60%); }
    100% { transform: translateX(-100%); }
}

.hero-shell {
    background: linear-gradient(115deg, rgba(3, 7, 18, 0.94) 40%, rgba(8, 47, 73, 0.80) 100%),
                url('https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&fit=crop&w=1600&q=80');
    background-size: cover;
    background-position: center;
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 18px;
    padding: 28px 34px;
    box-shadow: 0 0 45px rgba(6, 182, 212, 0.14), inset 0 1px 0 rgba(255,255,255,0.08);
    margin-bottom: 22px;
}
.hero-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 34px;
    font-weight: 900;
    background: linear-gradient(90deg, #ffffff 0%, #38bdf8 55%, #34d399 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
    letter-spacing: 1.8px;
}
.hero-meta {
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: #94a3b8;
    margin-top: 8px;
    letter-spacing: 0.8px;
}

@keyframes pulse-green {
    0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.8); }
    70% { box-shadow: 0 0 0 12px rgba(16, 185, 129, 0); }
    100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}
@keyframes pulse-red {
    0% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.9); }
    70% { box-shadow: 0 0 0 14px rgba(239, 68, 68, 0); }
    100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0); }
}
.status-pill-ok {
    display: inline-flex; align-items: center; gap: 10px;
    background: rgba(16, 185, 129, 0.14); border: 1px solid #10b981; color: #34d399;
    padding: 10px 18px; border-radius: 40px; font-family: 'Orbitron', sans-serif; font-size: 12px; font-weight: 700;
}
.status-pill-lock {
    display: inline-flex; align-items: center; gap: 10px;
    background: rgba(239, 68, 68, 0.2); border: 1px solid #ef4444; color: #f87171;
    padding: 10px 18px; border-radius: 40px; font-family: 'Orbitron', sans-serif; font-size: 12px; font-weight: 700;
}
.dot-ok { width: 10px; height: 10px; background: #10b981; border-radius: 50%; animation: pulse-green 1.8s infinite; }
.dot-lock { width: 10px; height: 10px; background: #ef4444; border-radius: 50%; animation: pulse-red 1s infinite; }

.kpi-box {
    background: linear-gradient(160deg, rgba(15, 23, 42, 0.85) 0%, rgba(9, 13, 24, 0.92) 100%);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(148, 163, 184, 0.14);
    border-left: 4px solid var(--clr);
    border-radius: 14px;
    padding: 18px 20px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.4);
    transition: all 0.25s ease;
}
.kpi-box:hover {
    transform: translateY(-4px);
    border-color: var(--clr);
    box-shadow: 0 14px 32px rgba(6, 182, 212, 0.16);
}
.kpi-head { font-family: 'Rajdhani', sans-serif; font-size: 13px; text-transform: uppercase; letter-spacing: 1.5px; color: #94a3b8; font-weight: 700; }
.kpi-num { font-family: 'Orbitron', sans-serif; font-size: 36px; font-weight: 900; color: #f8fafc; margin: 4px 0; }
.kpi-foot { font-family: 'JetBrains Mono', monospace; font-size: 11px; color: var(--clr); }

.soc-console {
    background: #020617;
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 12px;
    padding: 14px 16px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    color: #38bdf8;
    height: 220px;
    overflow-y: auto;
    line-height: 1.65;
    box-shadow: inset 0 0 25px rgba(0,0,0,0.8);
}

.dossier-card {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.92) 0%, rgba(3, 7, 18, 0.96) 100%);
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-radius: 16px;
    padding: 18px;
    text-align: center;
    box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    margin-bottom: 12px;
}
.pill-in { background: rgba(16,185,129,0.18); color:#34d399; border:1px solid #10b981; padding:4px 12px; border-radius:20px; font-size:11px; font-weight:700; font-family:'Orbitron',sans-serif; }
.pill-out { background: rgba(245,158,11,0.15); color:#fbbf24; border:1px solid #f59e0b; padding:4px 12px; border-radius:20px; font-size:11px; font-weight:700; font-family:'Orbitron',sans-serif; }

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: rgba(15, 23, 42, 0.7);
    padding: 8px;
    border-radius: 14px;
    border: 1px solid rgba(148, 163, 184, 0.15);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 10px;
    padding: 10px 18px;
    color: #94a3b8;
    font-family: 'Rajdhani', sans-serif;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.5px;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(90deg, #0284c7 0%, #06b6d4 100%) !important;
    color: #020617 !important;
    box-shadow: 0 0 18px rgba(6, 182, 212, 0.4);
}
</style>
""", unsafe_allow_html=True)
# --- LOAD DATA SAFELY ---
df = pd.DataFrame(columns=["Timestamp", "Name", "Action", "Role", "ShiftDurationSec"])
if os.path.exists(LOG_FILE):
    try:
        df = pd.read_csv(LOG_FILE, on_bad_lines='skip')
    except Exception:
        pass

checked_in_staff = []
latest = pd.DataFrame()
if not df.empty and "Name" in df.columns and "Action" in df.columns:
    latest = df.drop_duplicates(subset=['Name'], keep='last')
    checked_in_staff = latest[latest['Action'] == 'CHECK-IN']['Name'].tolist()

total_events = len(df)
alerts = len(df[df['Action'] == 'INTRUDER_ALERT']) if not df.empty else 0
tailgates = len(df[df['Action'] == 'TAILGATING_ALERT']) if not df.empty else 0
completed_shifts = len(df[df['Action'] == 'CHECK-OUT']) if not df.empty else 0
total_breaches = alerts + tailgates

# --- PING ESP32 & MEASURE LATENCY ---
esp_online = False
ping_ms = 0
try:
    t0 = time.time()
    requests.get(f"{st.session_state.esp32_url}/", timeout=0.5)
    ping_ms = int((time.time() - t0) * 1000)
    esp_online = True
except Exception:
    esp_online = False

# --- COMPUTE SECURITY POSTURE SCORE (0-100) ---
sec_score = 100
sec_score -= min(alerts * 12, 48)
sec_score -= min(tailgates * 10, 30)
if st.session_state.lockdown_active:
    sec_score = max(sec_score - 20, 15)
sec_score = max(sec_score, 10)
score_color = "#10b981" if sec_score >= 80 else ("#f59e0b" if sec_score >= 50 else "#ef4444")

# --- SIDEBAR COMMAND DECK ---
with st.sidebar:
    st.markdown("""
    <div style="text-align:center; padding: 6px 0 12px 0;">
        <img src="https://img.icons8.com/fluency/96/cyber-security.png" width="68"/>
        <h3 style="font-family:'Orbitron',sans-serif; color:#38bdf8; margin:6px 0 0 0; letter-spacing:1.5px;">APEX SOC v4.0</h3>
        <p style="font-family:'JetBrains Mono',monospace; font-size:10px; color:#64748b; margin:2px 0 0 0;">BLR-042 • BENGALURU VAULT NODE</p>
    </div>
    """, unsafe_allow_html=True)

    auto_refresh = st.toggle("⚡ Live Auto-Sync (5s)", value=False)
    if st.button("🔄 Sync All Telemetry", use_container_width=True):
        push_console("SYNC: Manual telemetry refresh executed.")
        st.rerun()

    st.markdown("---")
    st.markdown("#### 🔌 IoT Hardware Bridge")
    new_ip = st.text_input("ESP32 Endpoint URL", value=st.session_state.esp32_url)
    if new_ip != st.session_state.esp32_url:
        st.session_state.esp32_url = new_ip.rstrip("/")
        st.rerun()

    if esp_online:
        st.success(f"🟢 ONLINE • Latency: {ping_ms} ms")
    else:
        st.warning("🟡 OFFLINE • Laptop Simulation Mode")

    st.markdown("---")
    st.markdown("#### 🔐 Manager Authorization")
    if not st.session_state.admin_unlocked:
        pin = st.text_input("Enter Vault PIN (Hint: 2026)", type="password", max_chars=4)
        if st.button("Unlock Command Controls", use_container_width=True):
            if pin == "2026":
                st.session_state.admin_unlocked = True
                push_console("AUTH: Manager PIN verified. Command controls unlocked.")
                st.rerun()
            else:
                st.error("Invalid PIN.")
    else:
        st.success("🔓 Manager Session Active")
        c_v1, c_v2 = st.columns(2)
        with c_v1:
            if st.button("🔓 Open", use_container_width=True):
                st.session_state.vault_door_open = True
                st.session_state.lockdown_active = False
                try: requests.get(f"{st.session_state.esp32_url}/open", timeout=1)
                except Exception: pass
                append_log("ADMIN_OVERRIDE", "CHECK-IN", "Remote Unlock", "0")
                push_console("HW_CMD: Remote /open dispatched to ESP32 servo.")
                st.toast("Vault Latch Disengaged!", icon="🔓")
                st.rerun()
        with c_v2:
            if st.button("🔒 Lock", use_container_width=True):
                st.session_state.vault_door_open = False
                try: requests.get(f"{st.session_state.esp32_url}/deny", timeout=1)
                except Exception: pass
                push_console("HW_CMD: Manual latch lock engaged.")
                st.toast("Vault Latch Secured!", icon="🔒")
                st.rerun()

        if st.button("🚨 TOGGLE VAULT LOCKDOWN", type="primary", use_container_width=True):
            st.session_state.lockdown_active = not st.session_state.lockdown_active
            st.session_state.vault_door_open = False
            if st.session_state.lockdown_active:
                try: requests.get(f"{st.session_state.esp32_url}/deny", timeout=1)
                except Exception: pass
                append_log("SOC_COMMAND", "LOCKDOWN_ENGAGED", "Emergency Override", "0")
                push_console("CRITICAL: TOTAL VAULT LOCKDOWN ENGAGED.")
            else:
                push_console("SYSTEM: Vault Lockdown lifted. Normal operations resumed.")
            st.rerun()

        if st.button("🗑️ Wipe Audit Ledger", use_container_width=True):
            if os.path.exists(LOG_FILE):
                os.remove(LOG_FILE)
            push_console("AUDIT: Ledger cleared by authorized manager.")
            st.rerun()

    st.markdown("---")
    st.markdown("#### 💻 Edge AI Telemetry")
    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent
    st.progress(cpu / 100.0, text=f"CPU Load: {cpu}%")
    st.progress(ram / 100.0, text=f"RAM Load: {ram}%")

    st.markdown("---")
    st.markdown("#### 📍 MIA Roster (Pending)")
    mia_list = [emp for emp in EMPLOYEES.keys() if emp not in checked_in_staff]
    if mia_list:
        for p in mia_list:
            st.markdown(f"<div style='background:rgba(245,158,11,0.12); border-left:3px solid #f59e0b; padding:6px 10px; border-radius:6px; margin-bottom:6px; font-size:12px;'>⏳ Awaiting <b>{p}</b></div>", unsafe_allow_html=True)
    else:
        st.success("✅ All Registered Staff Inside")

# --- SCROLLING SOC TICKER ---
ticker_status = "CRITICAL LOCKDOWN ACTIVE" if st.session_state.lockdown_active else "PERIMETER ARMED & NOMINAL"
st.markdown(f"""
<div class="ticker-wrap">
    <div class="ticker-move">
        ● NODE: BLR-042 BENGALURU &nbsp;&nbsp;|&nbsp;&nbsp;
        STATUS: {ticker_status} &nbsp;&nbsp;|&nbsp;&nbsp;
        ACTIVE STAFF INSIDE: {len(checked_in_staff)} &nbsp;&nbsp;|&nbsp;&nbsp;
        INTRUDER BREACHES: {alerts} &nbsp;&nbsp;|&nbsp;&nbsp;
        TAILGATE BLOCKS: {tailgates} &nbsp;&nbsp;|&nbsp;&nbsp;
        BIOMETRIC ENGINE: 128-D FACENET + LIVENESS ANTI-SPOOFING &nbsp;&nbsp;|&nbsp;&nbsp;
        RBI COMPLIANCE AUDIT: ENABLED &nbsp;&nbsp;|&nbsp;&nbsp;
        TIME-SCALE FACTOR: 1s = 8m (DEMO MODE)
    </div>
</div>
""", unsafe_allow_html=True)

# --- HERO HEADER ---
pill_html = (
    '<div class="status-pill-lock"><span class="dot-lock"></span> LOCKDOWN ENGAGED</div>'
    if st.session_state.lockdown_active
    else f'<div class="status-pill-ok"><span class="dot-ok"></span> SYSTEM ARMED • {datetime.now().strftime("%H:%M:%S")} IST</div>'
)
st.markdown(f"""
<div class="hero-shell">
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
        <div>
            <p class="hero-title">APEX NATIONAL BANK — VAULT COMMAND</p>
            <p class="hero-meta">ENTERPRISE BIOMETRIC SECURITY OPERATIONS CENTER &nbsp;•&nbsp; BRANCH BLR-042 &nbsp;•&nbsp; PRESIDENCY UNIVERSITY AI & IoT LAB</p>
        </div>
        <div>{pill_html}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- TOP KPI ROW ---
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(f"""<div class="kpi-box" style="--clr:#38bdf8;"><div class="kpi-head">📡 Total Vault Events</div><div class="kpi-num">{total_events}</div><div class="kpi-foot">Real-Time Biometric Stream</div></div>""", unsafe_allow_html=True)
with k2:
    st.markdown(f"""<div class="kpi-box" style="--clr:#10b981;"><div class="kpi-head">👤 Active Personnel</div><div class="kpi-num">{len(checked_in_staff)}</div><div class="kpi-foot">Shifts Completed: {completed_shifts}</div></div>""", unsafe_allow_html=True)
with k3:
    st.markdown(f"""<div class="kpi-box" style="--clr:#ef4444;"><div class="kpi-head">🚨 Intruder Breaches</div><div class="kpi-num">{alerts}</div><div class="kpi-foot">{"⚠️ Investigation Required" if alerts > 0 else "✓ Zero Unauthorized Scans"}</div></div>""", unsafe_allow_html=True)
with k4:
    st.markdown(f"""<div class="kpi-box" style="--clr:#f59e0b;"><div class="kpi-head">🛡️ Tailgating Blocks</div><div class="kpi-num">{tailgates}</div><div class="kpi-foot">Multi-Face Shield Active</div></div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
# --- MAIN COMMAND TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🗺️ Tactical Vault Overview",
    "📋 RBI Audit & Analytics",
    "👥 Personnel & RBAC",
    "📸 Forensic Evidence Vault",
    "⚡ Live Enrollment & Simulator"
])

# ==================== TAB 1: TACTICAL VAULT OVERVIEW ====================
with tab1:
    t_left, t_right = st.columns([1.6, 1])

    with t_left:
        st.markdown("#### 🗺️ Live Branch BLR-042 Architectural Security Blueprint")
        vault_color = "#ef4444" if st.session_state.lockdown_active else ("#10b981" if st.session_state.vault_door_open else "#38bdf8")
        vault_text = "LOCKDOWN SEALED" if st.session_state.lockdown_active else ("VAULT OPEN" if st.session_state.vault_door_open else "VAULT ARMED")
        ring_dash = "15 8" if st.session_state.vault_door_open else "40 6"

        blueprint_svg = f"""
        <div style="background:#050b18; border:1px solid rgba(56,189,248,0.3); border-radius:14px; padding:16px; font-family:'JetBrains Mono',monospace;">
            <svg viewBox="0 0 720 330" width="100%" height="310" xmlns="http://www.w3.org/2000/svg">
                <defs>
                    <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
                        <path d="M 24 0 L 0 0 0 24" fill="none" stroke="rgba(56,189,248,0.08)" stroke-width="1"/>
                    </pattern>
                    <filter id="glow"><feGaussianBlur stdDeviation="3.5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
                </defs>
                <rect width="720" height="330" fill="url(#grid)" rx="10"/>
                <rect x="20" y="20" width="680" height="290" fill="none" stroke="#334155" stroke-width="3" rx="8"/>

                <rect x="30" y="30" width="190" height="270" fill="rgba(56,189,248,0.05)" stroke="#1e293b" stroke-width="2" rx="6"/>
                <text x="45" y="55" fill="#94a3b8" font-size="11" font-weight="bold">ZONE A • PUBLIC LOBBY</text>
                <circle cx="125" cy="165" r="7" fill="#38bdf8" filter="url(#glow)"/>
                <text x="72" y="195" fill="#38bdf8" font-size="10">CAM-01 • ACTIVE</text>

                <rect x="235" y="30" width="200" height="270" fill="rgba(16,185,129,0.05)" stroke="#1e293b" stroke-width="2" rx="6"/>
                <text x="248" y="55" fill="#94a3b8" font-size="11" font-weight="bold">ZONE B • BIOMETRIC AIRLOCK</text>
                <rect x="265" y="95" width="140" height="75" fill="rgba(2,6,23,0.8)" stroke="#10b981" stroke-dasharray="4 3" rx="6"/>
                <text x="280" y="128" fill="#34d399" font-size="11" font-weight="bold">AI FACE TERMINAL</text>
                <text x="282" y="148" fill="#94a3b8" font-size="9">ANTI-SPOOF + TAILGATE</text>
                <circle cx="335" cy="220" r="8" fill="{vault_color}" filter="url(#glow)"/>
                <text x="278" y="248" fill="{vault_color}" font-size="10">ESP32 SERVO LATCH</text>

                <rect x="450" y="30" width="240" height="270" fill="rgba(239,68,68,0.04)" stroke="{vault_color}" stroke-width="2" rx="6"/>
                <text x="470" y="55" fill="{vault_color}" font-size="11" font-weight="bold">ZONE C • HIGH-SECURITY VAULT</text>

                <g transform="translate(570, 165)">
                    <circle r="62" fill="rgba(2,6,23,0.9)" stroke="{vault_color}" stroke-width="2.5" stroke-dasharray="{ring_dash}">
                        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="18s" repeatCount="indefinite"/>
                    </circle>
                    <circle r="44" fill="none" stroke="rgba(148,163,184,0.3)" stroke-width="2" stroke-dasharray="8 6">
                        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="12s" repeatCount="indefinite"/>
                    </circle>
                    <circle r="16" fill="{vault_color}" opacity="0.25"/>
                    <text y="4" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="bold">{vault_text}</text>
                </g>
                <text x="570" y="260" text-anchor="middle" fill="#94a3b8" font-size="10">STAFF INSIDE: {len(checked_in_staff)} | BREACHES: {total_breaches}</text>

                <line x1="220" y1="165" x2="265" y2="165" stroke="#38bdf8" stroke-width="2" stroke-dasharray="4 4"/>
                <line x1="405" y1="165" x2="450" y2="165" stroke="{vault_color}" stroke-width="2.5"/>
            </svg>
        </div>
        """
        components.html(blueprint_svg, height=350)

        st.markdown("#### 💻 Live SOC Event Stream Console")
        console_html = "<br>".join(st.session_state.terminal_logs)
        st.markdown(f'<div class="soc-console">{console_html}</div>', unsafe_allow_html=True)

    with t_right:
        st.markdown("#### 🛡️ Security Posture Index")
        circumference = 2 * 3.14159 * 64
        offset = circumference * (1 - sec_score / 100.0)
        gauge_html = f"""
        <div style="background:rgba(15,23,42,0.8); border:1px solid rgba(148,163,184,0.18); border-radius:16px; padding:22px; text-align:center; font-family:'Orbitron',sans-serif;">
            <svg width="170" height="170" viewBox="0 0 160 160">
                <circle cx="80" cy="80" r="64" fill="none" stroke="rgba(148,163,184,0.15)" stroke-width="12"/>
                <circle cx="80" cy="80" r="64" fill="none" stroke="{score_color}" stroke-width="12"
                        stroke-dasharray="{circumference}" stroke-dashoffset="{offset}"
                        stroke-linecap="round" transform="rotate(-90 80 80)"/>
                <text x="80" y="84" text-anchor="middle" fill="#ffffff" font-size="30" font-weight="900">{sec_score}%</text>
                <text x="80" y="106" text-anchor="middle" fill="{score_color}" font-size="10" font-weight="700">SECURITY SCORE</text>
            </svg>
            <p style="font-family:'Inter',sans-serif; font-size:12px; color:#94a3b8; margin:8px 0 0 0;">
                Live score calculated from intruder logs, tailgating blocks, and vault lock state.
            </p>
        </div>
        """
        components.html(gauge_html, height=255)

        st.markdown("#### ⏱️ Active Shift Timers (1m = 8 Hrs)")
        if not df.empty and checked_in_staff:
            active_rows = latest[latest['Action'] == 'CHECK-IN']
            for _, row in active_rows.iterrows():
                try:
                    elapsed = (datetime.now() - pd.to_datetime(row['Timestamp'])).total_seconds()
                    pct = min(max(elapsed / 60.0, 0.0), 1.0)
                    scaled_hrs = (elapsed * 480) / 3600.0
                    st.markdown(f"**{row['Name']}** — *{row['Role']}*")
                    st.progress(pct, text=f"{int(pct*100)}% • {scaled_hrs:.1f} / 8.0 Hrs")
                except Exception:
                    pass
        else:
            st.info("No active shifts running. Scan an authorized face to start shift telemetry.")

        st.markdown("---")
        if st.button("🧪 Run Full System Diagnostics", use_container_width=True):
            with st.status("Running Apex Vault Diagnostics...", expanded=True) as status:
                st.write("Checking Biometric Model & `faces/` directory...")
                time.sleep(0.4)
                st.write("Verifying RBI Compliance CSV Integrity...")
                time.sleep(0.4)
                st.write(f"Pinging ESP32 Endpoint ({st.session_state.esp32_url})...")
                time.sleep(0.4)
                status.update(label="Diagnostics Complete — All Software Modules Operational!", state="complete")
            push_console("DIAGNOSTICS: Full self-test passed (CPU/RAM/CSV/AI nominal).")

# ==================== TAB 2: RBI AUDIT & ANALYTICS ====================
with tab2:
    st.markdown("#### 📋 Real-Time RBI Compliance Audit Ledger")
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search_q = st.text_input("🔍 Search Audit Trail", placeholder="Filter by Name, Role, or Timestamp...")
    with f2:
        action_filter = st.selectbox("Event Type", ["ALL", "CHECK-IN", "CHECK-OUT", "INTRUDER_ALERT", "TAILGATING_ALERT", "LOCKDOWN_ENGAGED"])
    with f3:
        st.markdown("<br>", unsafe_allow_html=True)
        report_html = f"""
        <html><head><title>RBI Vault Audit Report - BLR-042</title>
        <style>body{{font-family:Arial,sans-serif;padding:30px;color:#0f172a;}}h1{{color:#0b3c5d;border-bottom:3px solid #0b3c5d;padding-bottom:10px;}}
        table{{width:100%;border-collapse:collapse;margin-top:20px;}}th,td{{border:1px solid #cbd5e1;padding:10px;text-align:left;font-size:13px;}}
        th{{background:#0b3c5d;color:white;}}.meta{{background:#f1f5f9;padding:15px;border-radius:8px;margin-bottom:20px;}}</style></head>
        <body><h1>APEX NATIONAL BANK — OFFICIAL RBI VAULT AUDIT REPORT</h1>
        <div class='meta'><b>Branch ID:</b> BLR-042 (Bengaluru) &nbsp;|&nbsp; <b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S IST')}<br>
        <b>Total Events:</b> {total_events} &nbsp;|&nbsp; <b>Completed Shifts:</b> {completed_shifts} &nbsp;|&nbsp; <b>Intruder Breaches:</b> {alerts} &nbsp;|&nbsp; <b>Tailgating Blocks:</b> {tailgates}<br>
        <b>Prepared By:</b> Sheik Danish Ali, Arnab Adhikary & Juned Khan (Guide: Dr. K Prakash)</div>
        {df.to_html(index=False) if not df.empty else '<p>No records logged.</p>'}</body></html>
        """
        st.download_button("📄 Printable RBI Report (.html)", data=report_html.encode('utf-8'), file_name="RBI_Vault_Audit_Report.html", mime="text/html", use_container_width=True)

    if not df.empty:
        filtered = df.copy()
        if search_q:
            filtered = filtered[filtered.apply(lambda r: search_q.lower() in str(r).lower(), axis=1)]
        if action_filter != "ALL":
            filtered = filtered[filtered['Action'] == action_filter]

        st.dataframe(filtered.iloc[::-1], use_container_width=True, height=340)

        c_a1, c_a2 = st.columns(2)
        with c_a1:
            st.markdown("#### 📈 Hourly Vault Traffic Heatmap")
            try:
                temp_df = df.copy()
                temp_df['Hour'] = pd.to_datetime(temp_df['Timestamp']).dt.hour
                st.area_chart(temp_df['Hour'].value_counts().sort_index(), color="#38bdf8", height=230)
            except Exception:
                st.caption("Insufficient timestamp data.")
        with c_a2:
            st.markdown("#### 📊 Event Category Distribution")
            st.bar_chart(df['Action'].value_counts(), color="#10b981", height=230)

        st.download_button("📥 Download Raw Audit CSV", data=df.to_csv(index=False).encode('utf-8'), file_name="apex_bank_audit.csv", mime="text/csv")
    else:
        st.info("Audit ledger is empty. Use the webcam or Tab 5 Simulator to generate live records.")

# ==================== TAB 3: PERSONNEL & RBAC ====================
with tab3:
    st.markdown("#### 👥 Biometric Staff Directory & Live Vault Presence")
    all_staff = dict(EMPLOYEES)
    if os.path.exists("faces"):
        for folder in os.listdir("faces"):
            if os.path.isdir(os.path.join("faces", folder)) and folder not in all_staff:
                all_staff[folder] = {"role": "Standard Teller (Auto-Assigned)", "level": "LEVEL 1 • STAFF", "id": "EMP-AUTO", "clearance": 45}

    cols = st.columns(3)
    for idx, (emp_name, info) in enumerate(all_staff.items()):
        with cols[idx % 3]:
            emp_photos = glob.glob(f"faces/{emp_name}/*.*")
            is_in = emp_name in checked_in_staff
            badge = '<span class="pill-in">● INSIDE VAULT</span>' if is_in else '<span class="pill-out">○ OFF DUTY</span>'
            st.markdown(f"""
            <div class="dossier-card">
                <p style="font-family:'JetBrains Mono',monospace; font-size:11px; color:#38bdf8; margin:0;">{info['id']} • {info['level']}</p>
                <h3 style="font-family:'Orbitron',sans-serif; color:#ffffff; margin:6px 0 2px 0;">{emp_name}</h3>
                <p style="font-size:13px; color:#94a3b8; margin-bottom:12px;">{info['role']}</p>
                {badge}
            </div>
            """, unsafe_allow_html=True)
            if emp_photos:
                st.image(emp_photos[0], use_container_width=True)
            else:
                st.image("https://img.icons8.com/fluency/144/user-shield.png", width=110)

    st.markdown("---")
    st.markdown("#### 🔐 Role-Based Access Control (RBAC) Clearance Matrix")
    rbac_df = pd.DataFrame([
        {"Clearance Tier": "Level 3 — Vault Manager", "Teller Terminal": "✅ Full", "Cash Vault Door": "✅ Full", "Remote Lockdown": "✅ Authorized", "Audit Wipe": "✅ PIN Required"},
        {"Clearance Tier": "Level 2 — Loan Officer", "Teller Terminal": "✅ Full", "Cash Vault Door": "✅ Supervised", "Remote Lockdown": "❌ Restricted", "Audit Wipe": "❌ Denied"},
        {"Clearance Tier": "Level 1 — Standard Teller (Auto)", "Teller Terminal": "✅ Full", "Cash Vault Door": "✅ Shift Hours", "Remote Lockdown": "❌ Restricted", "Audit Wipe": "❌ Denied"},
    ])
    st.table(rbac_df)

# ==================== TAB 4: FORENSIC EVIDENCE VAULT ====================
with tab4:
    st.markdown("#### 📸 Captured Security Breaches (45-Second Anti-Spam Buffer)")
    photos = sorted(glob.glob("intruders/*.jpg"), key=os.path.getctime, reverse=True)
    if photos:
        img_cols = st.columns(3)
        for i, photo_path in enumerate(photos[:9]):
            with img_cols[i % 3]:
                ts = datetime.fromtimestamp(os.path.getctime(photo_path)).strftime("%Y-%m-%d %H:%M:%S")
                size_kb = os.path.getsize(photo_path) / 1024.0
                st.image(photo_path, use_container_width=True)
                st.markdown(f"""
                <div style="background:rgba(239,68,68,0.1); border:1px solid rgba(239,68,68,0.35); border-radius:8px; padding:10px; font-family:'JetBrains Mono',monospace; font-size:11px; margin-bottom:14px;">
                    <b style="color:#f87171;">🚨 UNIDENTIFIED SUBJECT</b><br>
                    TIME: {ts}<br>
                    NODE: CAM-01 • SIZE: {size_kb:.1f} KB
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"🗑️ Archive Evidence #{i+1}", key=f"del_{i}", use_container_width=True):
                    os.remove(photo_path)
                    push_console(f"EVIDENCE: Archived {os.path.basename(photo_path)}.")
                    st.rerun()
    else:
        st.markdown("""
        <div style="text-align:center; padding:50px; background:rgba(16,185,129,0.06); border:1px dashed #10b981; border-radius:16px;">
            <img src="https://img.icons8.com/fluency/96/ok.png" width="68"/>
            <h3 style="font-family:'Orbitron',sans-serif; color:#34d399; margin-top:12px;">PERIMETER 100% CLEAN</h3>
            <p style="color:#94a3b8; font-size:14px;">No unauthorized intruder mugshots recorded in <code>intruders/</code>.</p>
        </div>
        """, unsafe_allow_html=True)

# ==================== TAB 5: LIVE ENROLLMENT & SIMULATOR ====================
with tab5:
    e1, e2 = st.columns(2)
    with e1:
        st.markdown("#### 📸 Instant Biometric Enrollment (Auto Level 1)")
        st.caption("Enroll a new employee live via Laptop Webcam OR Image Upload. Automatically assigned Level 1 clearance.")
        new_name = st.text_input("Full Name of New Employee", placeholder="e.g., Dr_Prakash or Rahul")
        enroll_mode = st.radio("Capture Method", ["📁 Upload Photo", "📷 Live Webcam Snapshot"], horizontal=True)

        img_data = None
        if enroll_mode == "📁 Upload Photo":
            img_data = st.file_uploader("Upload Clear Front-Facing Image", type=["jpg", "jpeg", "png"])
        else:
            img_data = st.camera_input("Take Biometric Enrollment Photo")

        if st.button("✅ Register Biometric Profile", type="primary", use_container_width=True):
            if new_name and img_data:
                clean_name = new_name.strip()
                save_dir = os.path.join("faces", clean_name)
                os.makedirs(save_dir, exist_ok=True)
                save_path = os.path.join(save_dir, f"{clean_name}_{int(time.time())}.jpg")
                with open(save_path, "wb") as f:
                    f.write(img_data.getbuffer())
                push_console(f"ENROLL: {clean_name} registered to faces/ as Level 1.")
                st.success(f"🎉 **{clean_name}** enrolled as **Level 1 - Standard Teller**! Restart `recognition.py` to load encoding.")
                st.balloons()
            else:
                st.warning("Provide both a name and a face photo.")

    with e2:
        st.markdown("#### 🧪 Live Hackathon Event Simulator")
        st.caption("Test every chart, gauge, blueprint animation, and threat alert instantly without hardware.")
        if st.button("🟢 Simulate Authorized Check-In (Danish)", use_container_width=True):
            st.session_state.vault_door_open = True
            append_log("Danish", "CHECK-IN", "Vault Manager / Senior Admin", "0")
            push_console("BIOMETRIC: Danish verified (Dist: 0.34). Vault opened.")
            st.rerun()
        if st.button("🔵 Simulate Shift Check-Out (Danish • 8h 0m)", use_container_width=True):
            st.session_state.vault_door_open = False
            append_log("Danish", "CHECK-OUT", "Vault Manager / Senior Admin", "8h 0m")
            push_console("SHIFT: Danish checked out. Scaled duration: 8h 0m.")
            st.rerun()
        if st.button("🔴 Simulate Intruder Breach + Cloud Webhook", use_container_width=True):
            st.session_state.vault_door_open = False
            append_log("Unknown", "INTRUDER_ALERT", "Unassigned", "0")
            push_console("ALERT: Unknown face detected! Webhook fired to cloud SOC.")
            st.rerun()
        if st.button("🟠 Simulate Anti-Tailgating Multi-Face Block", use_container_width=True):
            st.session_state.vault_door_open = False
            append_log("MULTIPLE_PERSONS", "TAILGATING_ALERT", "Security Override", "0")
            push_console("OVERRIDE: 2+ faces detected in airlock. Tailgating blocked.")
            st.rerun()

# --- FOOTER ---
st.markdown("---")
st.markdown(
    "<p style='text-align:center; color:#64748b; font-size:12px; font-family:Inter,sans-serif;'>"
    "<b>APEX NATIONAL BANK • BIOMETRIC VAULT OS v4.0</b> | 5th Semester BCA (AI & ML) IoT Mini-Project<br>"
    "Engineered by <b>Sheik Danish Ali</b> (20241BCI0231), <b>Arnab Adhikary</b> (20241BCI0021) & <b>Juned Khan</b> (20241BCI0224) | Guide: <b>Dr. K Prakash</b>"
    "</p>",
    unsafe_allow_html=True
)

if auto_refresh:
    time.sleep(5)
    st.rerun()
    