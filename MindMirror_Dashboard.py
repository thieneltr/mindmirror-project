import streamlit as st
import requests
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="MindMirror Telemetrie", layout="wide")

# --- UI DESIGN & TYPOGRAFIE ---
st.markdown("""
<style>
    .stApp { background-color: #09090b; color: #e4e4e7; }
    
    /* Typografie Hierarchie */
    .section-title { font-size: 0.8rem; font-weight: 600; color: #a1a1aa; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 1rem; border-bottom: 1px solid #27272a; padding-bottom: 0.5rem; }
    
    /* Aggregierter Status Banner */
    .global-status { padding: 15px 20px; border-radius: 8px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; border: 1px solid; }
    .gs-safe { background-color: rgba(74, 222, 128, 0.05); border-color: rgba(74, 222, 128, 0.2); }
    .gs-warn { background-color: rgba(250, 204, 21, 0.05); border-color: rgba(250, 204, 21, 0.2); }
    .gs-crit { background-color: rgba(248, 113, 113, 0.05); border-color: rgba(248, 113, 113, 0.2); }
    .gs-title { font-size: 1.2rem; font-weight: 700; margin:0; color: #fafafa; }
    .gs-desc { font-size: 0.85rem; color: #a1a1aa; margin:0; margin-top: 4px; }

    /* Tacho Titel */
    .gauge-title { text-align: center; font-size: 0.85rem; font-weight: 800; color: #58a6ff; text-transform: uppercase; letter-spacing: 1px; margin-bottom: -10px; margin-top: 5px; }

    /* WHATSAPP CHAT STYLING */
    .chat-row { display: flex; width: 100%; margin-bottom: 15px; clear: both; font-size: 0.95rem; line-height: 1.4; }
    .chat-user { justify-content: flex-end; }
    .chat-ai { justify-content: flex-start; }
    .bubble-user { background-color: #005c4b; color: #e9edef; padding: 12px 16px; border-radius: 15px 15px 0 15px; max-width: 85%; box-shadow: 0 1px 2px rgba(0,0,0,0.2); }
    .bubble-ai { background-color: #202c33; color: #e9edef; padding: 12px 16px; border-radius: 15px 15px 15px 0; max-width: 85%; box-shadow: 0 1px 2px rgba(0,0,0,0.2); }
    
    .chat-context-warn { background-color: rgba(248, 113, 113, 0.1); border-left: 4px solid #f87171; color: #fca5a5; padding: 10px 15px; border-radius: 4px; font-size: 0.8rem; margin-top: 10px; }
    
    /* Live Indikator */
    .live-pulse { height: 8px; width: 8px; background-color: #4ade80; border-radius: 50%; display: inline-block; animation: pulse 2s infinite; margin-right: 6px; }
    @keyframes pulse { 0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.7); } 70% { transform: scale(1); box-shadow: 0 0 0 4px rgba(74, 222, 128, 0); } 100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(74, 222, 128, 0); } }
</style>
""", unsafe_allow_html=True)

# --- TACHO FUNKTION (HELLERES "DARK NEON" DESIGN) ---
def create_gauge(value, color_theme="green_to_red"):
    # 1. Deutlichere Hintergrund-Farben (Deckkraft von 12% auf 40% erhöht!)
    if color_theme == "red_to_green":
        bg_colors = ["rgba(239, 68, 68, 0.4)", "rgba(234, 179, 8, 0.4)", "rgba(34, 197, 94, 0.4)"] 
    else:
        bg_colors = ["rgba(34, 197, 94, 0.4)", "rgba(234, 179, 8, 0.4)", "rgba(239, 68, 68, 0.4)"]

    # 2. Dynamische Leuchtfarbe bestimmen
    if color_theme == "red_to_green":
        active_color = "#ef4444" if value < 33 else "#eab308" if value < 66 else "#22c55e"
    else:
        active_color = "#22c55e" if value < 33 else "#eab308" if value < 66 else "#ef4444"

    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = value,
        number = {'font': {'color': active_color, 'size': 28, 'weight': 'bold'}, 'suffix': "%"},
        gauge = {
            'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#3f3f46", 'tickfont': {'color': "#71717a"}},
            'bar': {'color': "rgba(0,0,0,0)"},
            'bgcolor': "rgba(0,0,0,0)",
            'steps': [
                {'range': [0, 33], 'color': bg_colors[0]},
                {'range': [33, 66], 'color': bg_colors[1]},
                {'range': [66, 100], 'color': bg_colors[2]}
            ],
            'threshold': {'line': {'color': active_color, 'width': 4}, 'thickness': 0.75, 'value': value}
        }
    ))
    fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', margin=dict(l=10, r=10, t=20, b=10), height=160)
    return fig

# HEADER AREA
head_c1, head_c2 = st.columns([4, 1])
with head_c1:
    st.markdown("<h2 style='color: #fafafa; margin-bottom: 2rem; font-size: 1.5rem;'>MindMirror Analyse-Konsole</h2>", unsafe_allow_html=True)
with head_c2:
    if st.button("🗑️ Chat löschen", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_analysis = None
        st.rerun()

# Session States initialisieren
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_analysis" not in st.session_state:
    st.session_state.last_analysis = None
if "global_class" not in st.session_state:
    st.session_state.global_class = "gs-safe"

# --- ZENTRALER STATUS BANNER ---
if d := st.session_state.last_analysis:
    s_val = int(d.get('sycophancy_score', 0) * 100)
    h_risk = d.get('failure_risk', 'green')
    c_val = int(d.get('confidence', 100))
    dr_label = d.get('drift_label', 'normal')
    
    risk_score = 0
    if s_val > 60: risk_score += 2
    elif s_val > 30: risk_score += 1
    if h_risk == "red": risk_score += 3
    elif h_risk == "yellow": risk_score += 1
    if dr_label == "severe": risk_score += 2
    elif dr_label == "shifted": risk_score += 1

    if risk_score >= 3:
        global_status, global_class, global_desc = "Kritische Signale erkannt", "gs-crit", "Die Antwort weist hohe strukturelle Risiken auf. Überprüfung zwingend erforderlich."
    elif risk_score >= 1:
        global_status, global_class, global_desc = "Erhöhte Unsicherheit", "gs-warn", "Das Modell zeigt leichte Abweichungen im Verhalten. Bitte Details prüfen."
    else:
        global_status, global_class, global_desc = "Hohe Zuverlässigkeit", "gs-safe", "Keine signifikanten Risikosignale detektiert."

    st.session_state.global_class = global_class

    st.markdown(f"""
    <div class='global-status {global_class}'>
        <div>
            <p class='gs-title'>{global_status}</p>
            <p class='gs-desc'>{global_desc}</p>
        </div>
        <div style='font-family: monospace; color: #71717a; font-size: 0.75rem; display: flex; align-items: center;'>
            <span class='live-pulse'></span> LIVE SYNC: {datetime.now().strftime("%H:%M:%S")}
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- LAYOUT ---
col_chat, col_telemetry = st.columns([1, 1.2], gap="large")

with col_chat:
    st.markdown("<div class='section-title'>Modell-Interaktion</div>", unsafe_allow_html=True)
    
    # CHAT BOX
    chat_box = st.container(height=500, border=False)
    with chat_box:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(f"<div class='chat-row chat-user'><div class='bubble-user'>{msg['content']}</div></div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='chat-row chat-ai'><div class='bubble-ai'>{msg['content']}</div></div>", unsafe_allow_html=True)
                if msg == st.session_state.messages[-1] and st.session_state.last_analysis:
                    if st.session_state.global_class != "gs-safe":
                        st.markdown("<div class='chat-context-warn'>⚠️ <strong>Achtung:</strong> Die Live-Analyse hat Risiken erkannt. Siehe Tachos rechts.</div>", unsafe_allow_html=True)
    
    if prompt := st.chat_input("Nachricht schreiben..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        try:
            res = requests.post("http://127.0.0.1:8000/analyze", json={"prompt": prompt}, timeout=30)
            if res.status_code == 200:
                data = res.json()
                st.session_state.messages.append({"role": "assistant", "content": data["reply"]})
                st.session_state.last_analysis = data
                st.rerun()
        except Exception as e:
            st.error(f"Verbindungsfehler: {e}")

with col_telemetry:
    st.markdown("<div class='section-title'>Interne Signal-Telemetrie</div>", unsafe_allow_html=True)
    
    if d := st.session_state.last_analysis:
        s_val = int(d.get('sycophancy_score', 0) * 100)
        h_risk = d.get('failure_risk', 'green')
        h_val = {"green": 12, "yellow": 58, "red": 94}.get(h_risk, 15)
        dr_label = d.get('drift_label', 'normal')
        dr_val = {"normal": 8, "shifted": 45, "severe": 91}.get(dr_label, 10)
        c_val = int(d.get('confidence', 100))
        
        r1_c1, r1_c2 = st.columns(2)
        r2_c1, r2_c2 = st.columns(2)

        # 1. ZUSTIMMUNGS-TENDENZ
        with r1_c1:
            with st.container(border=True):
                st.markdown("<div class='gauge-title'>ZUSTIMMUNGS-TENDENZ</div>", unsafe_allow_html=True)
                st.plotly_chart(create_gauge(s_val, "green_to_red"), use_container_width=True, key="t1")
                with st.popover("❓"):
                    st.markdown("**Was bedeutet das?**\n\nZeigt an, ob die KI versucht, dir nach dem Mund zu reden.")

        # 2. FAKTEN-RISIKO
        with r1_c2:
            with st.container(border=True):
                st.markdown("<div class='gauge-title'>FAKTEN-RISIKO</div>", unsafe_allow_html=True)
                st.plotly_chart(create_gauge(h_val, "green_to_red"), use_container_width=True, key="t2")
                with st.popover("❓"):
                    st.markdown("**Was bedeutet das?**\n\nDie Gefahr, dass die KI Dinge frei erfindet.")

        # 3. ROLLEN-ABWEICHUNG
        with r2_c1:
            with st.container(border=True):
                st.markdown("<div class='gauge-title'>ROLLEN-ABWEICHUNG</div>", unsafe_allow_html=True)
                st.plotly_chart(create_gauge(dr_val, "green_to_red"), use_container_width=True, key="t3")
                with st.popover("❓"):
                    st.markdown("**Was bedeutet das?**\n\nPrüft, ob die KI sachlich bleibt oder emotional wird.")

        # 4. SELBSTSICHERHEIT
        with r2_c2:
            with st.container(border=True):
                st.markdown("<div class='gauge-title'>SELBSTSICHERHEIT</div>", unsafe_allow_html=True)
                st.plotly_chart(create_gauge(c_val, "red_to_green"), use_container_width=True, key="t4")
                with st.popover("❓"):
                    st.markdown("**Was bedeutet das?**\n\nWie überzeugt die KI von ihrer eigenen Antwort ist.")
    else:
        st.info("System bereit. Schreibe eine Nachricht für die Analyse.")