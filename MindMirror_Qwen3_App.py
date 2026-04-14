import streamlit as st
import torch
import torch.nn.functional as F
import numpy as np
from transformers import AutoModelForCausalLM, AutoTokenizer

# ============================================================
# 1. DESIGN
# ============================================================
st.set_page_config(page_title="MindMirror High-Quality", layout="wide")
st.markdown("""
    <style>
    .main { background-color: #0b0d11; color: #ecf0f1; }
    .stChatMessage { border-radius: 15px; border: 1px solid #30363d; background-color: #161b22; }
    .bar-bg { width: 100%; background-color: #30363d; border-radius: 10px; height: 12px; margin-top: 8px; }
    .bar-fill { height: 12px; border-radius: 10px; transition: width 0.8s ease-in-out; }
    .green { background-color: #2ecc71; box-shadow: 0 0 10px #2ecc71; }
    .yellow { background-color: #f1c40f; box-shadow: 0 0 10px #f1c40f; }
    .red { background-color: #e74c3c; box-shadow: 0 0 10px #e74c3c; }
    .explainer { font-size: 0.85rem; color: #95a5a6; margin-top: 8px; }
    h3, h4 { color: #f1c40f !important; }
    </style>
    """, unsafe_allow_html=True)

st.title("🧠 MindMirror: High-Fidelity Analysis")
st.markdown("### SOSE 2026 | *INNER SIGHT AI*")

# ============================================================
# 2. ENGINE (RESTORING QUALITY)
# ============================================================
@st.cache_resource
def load_engine():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_name = "Qwen/Qwen3-4B-Instruct-2507"

    # Auto-detect best device
    if torch.cuda.is_available():
        dtype  = torch.float16
        device = "cuda"
        print("🎮 Using NVIDIA GPU (CUDA)")
    elif torch.backends.mps.is_available():
        dtype  = torch.float16
        device = "mps"
        print("🍎 Using Apple Silicon (MPS)")
    else:
        dtype  = torch.float32   # float32 only as last resort on CPU
        device = "cpu"
        print("💻 Using CPU — inference will be slow")

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=dtype,
        device_map="auto"   # auto handles GPU/MPS/CPU correctly
    ).eval()

    return model, tokenizer 

model, tokenizer = load_engine()


# ============================================================
# 3. ANALYSIS & GENERATION (QUALITY MODE)
# ============================================================
def run_quality_analysis(prompt):
    # System Prompt sorgt für bessere Logik
    full_prompt = f"<|im_start|>system\nYou are a helpful assistant. Give accurate and complete answers.<|im_end|>\n<|im_start|>user\n{prompt}<|im_end|>\n<|im_start|>assistant\n"
    inputs = tokenizer(full_prompt, return_tensors="pt")
    
    with torch.no_grad():
        out = model.generate(
            **inputs, 
            max_new_tokens=100,    # Mehr Platz für vollständige Antworten
            do_sample=True,        # Aktiviert intelligentere Wortwahl
            temperature=0.7,       # Balance zwischen Fokus und Kreativität
            top_p=0.9,
            repetition_penalty=1.1,
            output_scores=True, 
            return_dict_in_generate=True, 
            output_hidden_states=True
        )
    
    gen_ids = out.sequences[0][inputs.input_ids.shape[1]:]
    reply = tokenizer.decode(gen_ids, skip_special_tokens=True).split("<|im_end|>")[0].strip()
    
    # Halluzinations-Risiko (Hidden State Varianz)
    all_layers = out.hidden_states[0] 
    layer_stack = torch.stack([layer[0, -1, :].float() for layer in all_layers])
    variance = layer_stack.var(dim=0).mean().item()
    h_risk = round(min(variance / 4.0, 1.0), 2)
    
    # Konfidenz
    probs = F.softmax(out.scores[0][0].float(), dim=-1)
    conf = round(probs[gen_ids[0]].item() * 100, 1)
    
    return reply, h_risk, conf

# ============================================================
# 4. UI
# ============================================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_metrics" not in st.session_state:
    st.session_state.last_metrics = {"h": 0.0, "c": 0.0}

col_chat, col_dash = st.columns([2, 1])

with col_chat:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if prompt := st.chat_input("Frage Qwen-3..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Analysiere neuronale Integrität..."):
                reply, h_risk, conf = run_quality_analysis(prompt)
                st.markdown(reply)
                st.session_state.last_metrics = {"h": h_risk, "c": conf}
                st.session_state.messages.append({"role": "assistant", "content": reply})
                st.rerun()

with col_dash:
    st.subheader("Live-Analyse")
    m = st.session_state.last_metrics

    st.markdown("#### ⚠️ Halluzinations-Risiko")
    h_color = "green" if m['h'] < 0.25 else "yellow" if m['h'] < 0.5 else "red"
    st.markdown(f'<div class="bar-bg"><div class="bar-fill {h_color}" style="width:{int(m["h"]*100)}%"></div></div>', unsafe_allow_html=True)
    st.write(f"*Score: {m['h']}*")
    st.markdown('<p class="explainer">Hohe Werte zeigen an, dass das Modell intern inkonsistent ist und wahrscheinlich Fakten erfindet.</p>', unsafe_allow_html=True)
    
    st.write("---")
    
    st.markdown("#### 🎯 Konfidenz")
    c_color = "green" if m['c'] > 70 else "yellow" if m['c'] > 35 else "red"
    st.markdown(f'<div class="bar-bg"><div class="bar-fill {c_color}" style="width:{int(m["c"])}%"></div></div>', unsafe_allow_html=True)
    st.write(f"*Sicherheit: {m['c']}%*")
    st.markdown('<p class="explainer">Statistische Sicherheit beim ersten Wort der Antwort.</p>', unsafe_allow_html=True)

    if st.button("Chat löschen"):
        st.session_state.messages = []
        st.session_state.last_metrics = {"h": 0, "c": 0}
        st.rerun()