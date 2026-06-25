import streamlit as st
from main import ask, MODELS

st.set_page_config(page_title="Multi-Model Comparison Tool", layout="wide")

# ── Per-model display metadata ───────────────────────────────────────────────
MODEL_META = {
    "openai/gpt-oss-120b:free":                          {"label": "GPT OSS 120B",  "color": "#112244"},
    "deepseek/deepseek-r1:free":                         {"label": "DeepSeek R1",   "color": "#0d3b2e"},
    "qwen/qwen3-next-80b-a3b-instruct:free":             {"label": "Qwen3 80B",     "color": "#7a5200"},
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free":{"label": "Nemotron Nano", "color": "#1a1a3e"},
}

def meta(model):
    return MODEL_META.get(model, {"label": model.split("/")[-1], "color": "#333333"})

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Page background */
section.main { background: #f5f6fa; }

/* Question banner */
.question-banner {
    background: #0d1b2a;
    color: #ffffff;
    padding: 14px 20px;
    border-radius: 8px;
    font-size: 16px;
    margin-bottom: 24px;
}
.question-banner span { font-weight: 700; font-style: italic; }

/* Model card */
.model-card {
    background: #ffffff;
    border-radius: 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.10);
    overflow: hidden;
    margin-bottom: 16px;
    height: 100%;
}
.model-header {
    color: #ffffff;
    font-size: 17px;
    font-weight: 700;
    text-align: center;
    padding: 14px 10px;
    letter-spacing: 0.5px;
}
.model-answer {
    padding: 18px 16px;
    font-size: 14px;
    color: #333;
    line-height: 1.6;
    min-height: 120px;
    border-bottom: 1px solid #eee;
}
.model-answer.error {
    color: #c0392b;
    font-style: italic;
}
.model-answer.placeholder {
    color: #aaa;
    font-style: italic;
    text-align: center;
    padding-top: 40px;
}

/* Metrics table inside card */
.metrics-table {
    width: 100%;
    padding: 12px 16px;
}
.metric-row {
    display: flex;
    justify-content: space-between;
    padding: 6px 0;
    border-bottom: 1px solid #f0f0f0;
    font-size: 14px;
    color: #444;
}
.metric-row:last-child { border-bottom: none; }
.metric-label { color: #777; }
.metric-value { font-weight: 700; color: #111; }

/* Footer caption */
.footer-caption {
    text-align: center;
    color: #888;
    font-style: italic;
    font-size: 13px;
    margin-top: 20px;
}
</style>
""", unsafe_allow_html=True)

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown("## Multi-Model Comparison Tool")

if "running" not in st.session_state:
    st.session_state.running = False

# ── Inputs ────────────────────────────────────────────────────────────────────
question = st.text_area(
    "Your question",
    placeholder="e.g. Explain RAG to a new engineer in 3 sentences.",
    height=90,
)

selected_models = st.multiselect(
    "Models to compare",
    options=MODELS,
    default=MODELS,
)

clicked = st.button("Compare models", type="primary", disabled=st.session_state.running)

# ── Run comparison ─────────────────────────────────────────────────────────────
if clicked:
    if not question.strip():
        st.warning("Please type a question above before running the comparison.")
    elif not selected_models:
        st.warning("Please select at least one model.")
    else:
        st.session_state.running = True
        results = []
        with st.spinner("Querying models — this may take a few seconds…"):
            for model in selected_models:
                try:
                    answer, latency, in_tok, out_tok, cost = ask(question, model)
                    results.append({
                        "model": model, "answer": answer,
                        "latency": latency, "cost": cost, "error": None,
                    })
                except Exception as e:
                    results.append({
                        "model": model, "answer": None,
                        "latency": None, "cost": None, "error": str(e),
                    })
        st.session_state.running = False
        st.session_state.results  = results
        st.session_state.question = question

# ── Display results ───────────────────────────────────────────────────────────
if "results" in st.session_state and st.session_state.results:
    q = st.session_state.question
    st.markdown(
        f'<div class="question-banner">Your question → <span>"{q}"</span></div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(len(st.session_state.results))
    for col, r in zip(cols, st.session_state.results):
        m = meta(r["model"])
        with col:
            if r["error"]:
                answer_html = f'<div class="model-answer error">⚠ {r["error"]}</div>'
                metrics_html = ""
            else:
                answer_html = f'<div class="model-answer">{r["answer"]}</div>'
                metrics_html = f"""
                <div class="metrics-table">
                    <div class="metric-row">
                        <span class="metric-label">Speed</span>
                        <span class="metric-value">{r['latency']:.2f} s</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-label">Cost</span>
                        <span class="metric-value">${r['cost']:.6f}</span>
                    </div>
                </div>"""

            st.markdown(f"""
            <div class="model-card">
                <div class="model-header" style="background:{m['color']};">{m['label']}</div>
                {answer_html}
                {metrics_html}
            </div>""", unsafe_allow_html=True)

    st.markdown(
        '<div class="footer-caption">Illustrative figures. '
        'Costs are estimates based on published per-token prices and may not reflect actual charges.</div>',
        unsafe_allow_html=True,
    )
