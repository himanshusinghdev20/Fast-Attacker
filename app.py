import streamlit as st
import json
import time
import os
from pathlib import Path
import tempfile

# ─── Load API Keys ───────────────────────────────────────────────────────────
# Strategy 1: Try loading .env file from same directory as app.py
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(dotenv_path=_env_path, override=True)
    except ImportError:
        # Manual .env parse if dotenv not installed
        with open(_env_path) as _f:
            for _line in _f:
                _line = _line.strip()
                if _line and not _line.startswith("#") and "=" in _line:
                    _k, _v = _line.split("=", 1)
                    os.environ[_k.strip()] = _v.strip()

# Strategy 2: Read from environment
_ENV_GROQ = os.environ.get("GROQ_API_KEY", "").strip()
_ENV_SERPER = os.environ.get("SERPER_API_KEY", "").strip()

# Strategy 3: Streamlit Cloud secrets
try:
    if not _ENV_GROQ:
        _ENV_GROQ = st.secrets.get("GROQ_API_KEY", "").strip()
    if not _ENV_SERPER:
        _ENV_SERPER = st.secrets.get("SERPER_API_KEY", "").strip()
except Exception:
    pass

# ─── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FactGuard AI — Truth Layer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&family=Playfair+Display:ital,wght@0,700;1,500&display=swap');

:root {
  --bg: #0a0b0f;
  --surface: #13151c;
  --surface2: #1c1f2b;
  --border: #2a2d3e;
  --accent: #6366f1;
  --accent2: #818cf8;
  --green: #10b981;
  --red: #ef4444;
  --yellow: #f59e0b;
  --text: #e2e8f0;
  --muted: #64748b;
}

html, body, .stApp {
  background-color: var(--bg) !important;
  color: var(--text) !important;
  font-family: 'Space Grotesk', sans-serif !important;
}

.main .block-container {
  padding: 2rem 2.5rem;
  max-width: 1400px;
}

/* Sidebar */
[data-testid="stSidebar"] {
  background: var(--surface) !important;
  border-right: 1px solid var(--border) !important;
}

[data-testid="stSidebar"] * {
  color: var(--text) !important;
}

/* Headers */
h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; color: var(--text) !important; }

/* Hero Banner */
.hero-banner {
  background: linear-gradient(135deg, #1e1b4b 0%, #13151c 40%, #0f172a 100%);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 3rem 2.5rem;
  margin-bottom: 2rem;
  position: relative;
  overflow: hidden;
}
.hero-banner::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(ellipse at 30% 40%, rgba(99,102,241,0.15) 0%, transparent 60%);
  pointer-events: none;
}
.hero-title {
  font-family: 'Playfair Display', serif !important;
  font-size: 3rem;
  font-weight: 700;
  color: #fff !important;
  margin: 0;
  line-height: 1.1;
}
.hero-sub {
  font-size: 1.05rem;
  color: var(--muted) !important;
  margin-top: 0.75rem;
  font-weight: 400;
  letter-spacing: 0.02em;
}
.hero-badge {
  display: inline-block;
  background: rgba(99,102,241,0.2);
  border: 1px solid rgba(99,102,241,0.4);
  color: var(--accent2) !important;
  padding: 0.3rem 0.8rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin-bottom: 1rem;
}

/* Cards */
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1rem;
}

/* Claim Cards */
.claim-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 1.5rem;
  margin: 1rem 0;
  position: relative;
  transition: border-color 0.2s;
}
.claim-card.verified { border-left: 4px solid var(--green); }
.claim-card.inaccurate { border-left: 4px solid var(--yellow); }
.claim-card.false { border-left: 4px solid var(--red); }
.claim-card.unverified { border-left: 4px solid var(--muted); }

/* Status Badges */
.badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.9rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.badge-verified { background: rgba(16,185,129,0.15); color: #34d399; border: 1px solid rgba(16,185,129,0.3); }
.badge-inaccurate { background: rgba(245,158,11,0.15); color: #fbbf24; border: 1px solid rgba(245,158,11,0.3); }
.badge-false { background: rgba(239,68,68,0.15); color: #f87171; border: 1px solid rgba(239,68,68,0.3); }
.badge-unverified { background: rgba(100,116,139,0.15); color: #94a3b8; border: 1px solid rgba(100,116,139,0.3); }

/* Claim Text */
.claim-quote {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.88rem;
  color: #c7d2fe;
  background: rgba(99,102,241,0.08);
  border-left: 3px solid var(--accent);
  padding: 0.75rem 1rem;
  border-radius: 0 8px 8px 0;
  margin: 0.75rem 0;
  line-height: 1.6;
}

.verdict-text {
  color: var(--text);
  font-size: 0.92rem;
  line-height: 1.65;
  margin: 0.5rem 0;
}

.source-chip {
  display: inline-block;
  background: rgba(99,102,241,0.1);
  border: 1px solid rgba(99,102,241,0.2);
  color: var(--accent2);
  padding: 0.2rem 0.6rem;
  border-radius: 6px;
  font-size: 0.75rem;
  margin: 0.2rem;
  text-decoration: none;
}

/* Stats Row */
.stats-row {
  display: flex;
  gap: 1rem;
  margin: 1.5rem 0;
}
.stat-box {
  flex: 1;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 1.2rem;
  text-align: center;
}
.stat-num {
  font-size: 2.2rem;
  font-weight: 700;
  line-height: 1;
  margin-bottom: 0.3rem;
}
.stat-label {
  font-size: 0.75rem;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  font-weight: 600;
}

/* Upload Zone */
.upload-zone {
  border: 2px dashed var(--border);
  border-radius: 12px;
  padding: 3rem;
  text-align: center;
  background: var(--surface);
  transition: border-color 0.2s;
}

/* Buttons */
.stButton > button {
  background: linear-gradient(135deg, var(--accent), #4f46e5) !important;
  color: white !important;
  border: none !important;
  border-radius: 8px !important;
  font-family: 'Space Grotesk', sans-serif !important;
  font-weight: 600 !important;
  letter-spacing: 0.02em !important;
  padding: 0.6rem 1.5rem !important;
  transition: all 0.2s !important;
}
.stButton > button:hover {
  opacity: 0.9 !important;
  transform: translateY(-1px) !important;
}

/* Progress */
.stProgress > div > div { background: var(--accent) !important; }

/* Input Fields */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
  background: var(--surface2) !important;
  border: 1px solid var(--border) !important;
  color: var(--text) !important;
  border-radius: 8px !important;
  font-family: 'JetBrains Mono', monospace !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
  background: var(--surface) !important;
  border: 1px dashed var(--border) !important;
  border-radius: 12px !important;
}

/* Info/Warning boxes */
.stInfo, .stSuccess, .stWarning, .stError {
  border-radius: 10px !important;
}

/* Expander */
.streamlit-expanderHeader {
  background: var(--surface2) !important;
  border-radius: 8px !important;
  color: var(--text) !important;
}

/* Divider */
hr { border-color: var(--border) !important; }

/* Spinner */
.stSpinner > div { border-top-color: var(--accent) !important; }

/* Code */
code {
  background: var(--surface2) !important;
  color: var(--accent2) !important;
  border-radius: 4px !important;
  padding: 0.15rem 0.4rem !important;
  font-family: 'JetBrains Mono', monospace !important;
}

/* Select box */
.stSelectbox > div > div {
  background: var(--surface2) !important;
  border: 1px solid var(--border) !important;
  color: var(--text) !important;
}

.footer {
  text-align: center;
  color: var(--muted);
  font-size: 0.8rem;
  margin-top: 3rem;
  padding-top: 2rem;
  border-top: 1px solid var(--border);
}
</style>
""", unsafe_allow_html=True)

# ─── Imports (with graceful error handling) ─────────────────────────────────
try:
    from core.pdf_extractor import extract_text_from_pdf
    from core.claim_extractor import extract_claims_from_text
    from core.fact_checker import fact_check_claim
    from core.report_generator import generate_summary_report, export_report_json, export_report_markdown
except ImportError as e:
    st.error(f"Module import error: {e}. Make sure all dependencies are installed.")
    st.stop()

# ─── Hero Banner ────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-banner">
  <div class="hero-badge">🛡️ AI-Powered Fact Verification</div>
  <div class="hero-title">FactGuard<span style="color:#818cf8"> AI</span></div>
  <div class="hero-sub">Automated Truth Layer · Upload a PDF · Get instant claim verification against live web data</div>
</div>
""", unsafe_allow_html=True)

# ─── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")

    # Initialize session state keys from env (only once)
    if "groq_key_input" not in st.session_state:
        st.session_state["groq_key_input"] = _ENV_GROQ
    if "serper_key_input" not in st.session_state:
        st.session_state["serper_key_input"] = _ENV_SERPER

    groq_key = st.text_input(
        "Groq API Key",
        value=st.session_state["groq_key_input"],
        type="password",
        placeholder="gsk_...",
        help="Paste your Groq API key here (console.groq.com)",
        key="groq_key_widget"
    )
    serper_key = st.text_input(
        "Serper API Key",
        value=st.session_state["serper_key_input"],
        type="password",
        placeholder="Your Serper key",
        help="Paste your Serper API key here (serper.dev)",
        key="serper_key_widget"
    )

    # Store clean keys in session_state so they survive reruns
    groq_key = groq_key.strip() if groq_key else ""
    serper_key = serper_key.strip() if serper_key else ""
    
    if groq_key:
        st.session_state["_groq_key_store"] = groq_key
    if serper_key:
        st.session_state["_serper_key_store"] = serper_key

    if groq_key:
        st.success(f"Groq key: {groq_key[:8]}...", icon="✅")
    else:
        st.warning("Enter your Groq API Key above", icon="⚠️")
    if serper_key:
        st.success(f"Serper key: {serper_key[:6]}...", icon="✅")
    else:
        st.warning("Enter your Serper API Key above", icon="⚠️")
    
    st.markdown("---")
    st.markdown("### 🧠 Model Settings")
    
    model_choice = st.selectbox(
        "Groq Model",
        ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"],
        index=0,
        help="llama-3.3-70b is most accurate"
    )
    
    max_claims = st.slider("Max Claims to Extract", 5, 30, 15, help="More claims = slower but thorough")
    search_depth = st.selectbox("Search Depth", ["Standard (1 search/claim)", "Deep (2 searches/claim)"], index=0)
    
    st.markdown("---")
    st.markdown("### 📖 How It Works")
    st.markdown("""
1. **Upload** your PDF document  
2. **Groq LLM** extracts verifiable claims  
3. **Serper** searches live web data  
4. **AI Verdict** flags each claim  
5. **Download** detailed report  
    """)
    
    st.markdown("---")
    st.markdown("""
<div style='font-size:0.75rem; color:#64748b;'>
Built with Groq · Serper · Streamlit<br/>
🚀 FactGuard AI v2.0
</div>
""", unsafe_allow_html=True)

# ─── Main Content ────────────────────────────────────────────────────────────
col_main, col_info = st.columns([3, 1], gap="large")

with col_info:
    st.markdown("""
<div class="card">
  <div style="font-weight:700; margin-bottom:0.75rem; font-size:0.9rem;">🎯 Verdict Types</div>
  <div style="margin:0.5rem 0;">
    <span class="badge badge-verified">✅ Verified</span>
    <div style="font-size:0.8rem; color:#64748b; margin-top:0.3rem;">Matches live data</div>
  </div>
  <div style="margin:0.5rem 0;">
    <span class="badge badge-inaccurate">⚠️ Inaccurate</span>
    <div style="font-size:0.8rem; color:#64748b; margin-top:0.3rem;">Outdated or wrong figure</div>
  </div>
  <div style="margin:0.5rem 0;">
    <span class="badge badge-false">❌ False</span>
    <div style="font-size:0.8rem; color:#64748b; margin-top:0.3rem;">No evidence found</div>
  </div>
  <div style="margin:0.5rem 0;">
    <span class="badge badge-unverified">❓ Unverified</span>
    <div style="font-size:0.8rem; color:#64748b; margin-top:0.3rem;">Cannot determine</div>
  </div>
</div>
""", unsafe_allow_html=True)

with col_main:
    # File Upload
    st.markdown("### 📄 Upload Document")
    uploaded_file = st.file_uploader(
        "Drop your PDF here",
        type=["pdf"],
        help="Supports text-based PDFs. Max 50MB.",
        label_visibility="collapsed"
    )

    if uploaded_file:
        st.success(f"✅ **{uploaded_file.name}** loaded — {uploaded_file.size / 1024:.1f} KB")

    # Action Button
    st.markdown("")
    run_btn = st.button("🔍 Analyze & Fact-Check", use_container_width=True, type="primary")

# ─── Validation & Run ────────────────────────────────────────────────────────
if run_btn:
    # Get keys directly from sidebar variables (already set above)
    # Fallback: read from session_state store
    groq_key = st.session_state.get("_groq_key_store", "").strip()
    serper_key = st.session_state.get("_serper_key_store", "").strip()

    errors = []
    if not groq_key: errors.append("Groq API Key is missing — paste it in the sidebar")
    if not serper_key: errors.append("Serper API Key is missing — paste it in the sidebar")
    if not uploaded_file: errors.append("No PDF uploaded")
    
    if errors:
        for e in errors:
            st.error(f"❌ {e}")
    else:
        # Save keys to session
        st.session_state["groq_key"] = groq_key
        st.session_state["serper_key"] = serper_key
        st.session_state["model"] = model_choice
        st.session_state["max_claims"] = max_claims
        
        st.markdown("---")
        st.markdown("## 🔬 Analysis Pipeline")
        
        # Phase 1: Extract PDF
        with st.status("📄 Extracting text from PDF...", expanded=True) as status:
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_file.read())
                    tmp_path = tmp.name
                
                pdf_text = extract_text_from_pdf(tmp_path)
                os.unlink(tmp_path)
                
                word_count = len(pdf_text.split())
                status.update(label=f"✅ PDF extracted — {word_count:,} words", state="complete")
                st.write(f"**Extracted:** {word_count:,} words across document")
                
                with st.expander("📝 Preview extracted text"):
                    st.text(pdf_text[:1500] + "..." if len(pdf_text) > 1500 else pdf_text)
            except Exception as e:
                status.update(label="❌ PDF extraction failed", state="error")
                st.error(f"Error: {e}")
                st.stop()
        
        # Phase 2: Extract Claims
        with st.status("🧠 Extracting verifiable claims with Groq LLM...", expanded=True) as status:
            try:
                progress = st.progress(0, "Sending to Groq...")
                claims = extract_claims_from_text(
                    pdf_text, 
                    groq_key, 
                    model_choice, 
                    max_claims
                )
                progress.progress(100, "Claims extracted!")
                status.update(label=f"✅ Extracted {len(claims)} verifiable claims", state="complete")
                st.write(f"**Found:** {len(claims)} claims to verify")
            except Exception as e:
                status.update(label="❌ Claim extraction failed", state="error")
                st.error(f"Groq API Error: {e}")
                st.stop()
        
        # Phase 3: Fact Check Each Claim
        st.markdown("### ⚡ Live Fact-Checking")
        results = []
        
        progress_bar = st.progress(0, "Starting verification...")
        results_container = st.container()
        
        for idx, claim in enumerate(claims):
            pct = int((idx / len(claims)) * 100)
            progress_bar.progress(pct, f"Checking claim {idx+1}/{len(claims)}: {claim[:50]}...")
            
            with results_container:
                with st.spinner(f"🔍 Verifying: *{claim[:80]}...*"):
                    try:
                        result = fact_check_claim(
                            claim=claim,
                            groq_key=groq_key,
                            serper_key=serper_key,
                            model=model_choice,
                            deep=(search_depth != "Standard (1 search/claim)")
                        )
                        results.append(result)
                    except Exception as e:
                        results.append({
                            "claim": claim,
                            "verdict": "UNVERIFIED",
                            "explanation": f"Error during verification: {str(e)}",
                            "sources": [],
                            "correct_fact": None,
                            "confidence": 0
                        })
        
        progress_bar.progress(100, "✅ All claims verified!")
        st.session_state["results"] = results
        st.session_state["filename"] = uploaded_file.name
        
        time.sleep(0.5)
        st.rerun()

# ─── Results Display ─────────────────────────────────────────────────────────
if "results" in st.session_state and st.session_state["results"]:
    results = st.session_state["results"]
    filename = st.session_state.get("filename", "document.pdf")
    
    st.markdown("---")
    st.markdown(f"## 📊 Fact-Check Report — `{filename}`")
    
    # Stats
    verified = sum(1 for r in results if r["verdict"] == "VERIFIED")
    inaccurate = sum(1 for r in results if r["verdict"] == "INACCURATE")
    false_cnt = sum(1 for r in results if r["verdict"] == "FALSE")
    unverified = sum(1 for r in results if r["verdict"] == "UNVERIFIED")
    total = len(results)
    
    trust_score = int((verified / total * 100)) if total > 0 else 0
    
    st.markdown(f"""
<div class="stats-row">
  <div class="stat-box">
    <div class="stat-num" style="color:#6366f1">{total}</div>
    <div class="stat-label">Total Claims</div>
  </div>
  <div class="stat-box">
    <div class="stat-num" style="color:#10b981">{verified}</div>
    <div class="stat-label">✅ Verified</div>
  </div>
  <div class="stat-box">
    <div class="stat-num" style="color:#f59e0b">{inaccurate}</div>
    <div class="stat-label">⚠️ Inaccurate</div>
  </div>
  <div class="stat-box">
    <div class="stat-num" style="color:#ef4444">{false_cnt}</div>
    <div class="stat-label">❌ False</div>
  </div>
  <div class="stat-box">
    <div class="stat-num" style="color:#94a3b8">{unverified}</div>
    <div class="stat-label">❓ Unverified</div>
  </div>
  <div class="stat-box">
    <div class="stat-num" style="color:{'#10b981' if trust_score>70 else '#f59e0b' if trust_score>40 else '#ef4444'}">{trust_score}%</div>
    <div class="stat-label">Trust Score</div>
  </div>
</div>
""", unsafe_allow_html=True)
    
    # Filter
    filter_col1, filter_col2 = st.columns([2, 3])
    with filter_col1:
        filter_verdict = st.selectbox(
            "Filter by verdict",
            ["All", "VERIFIED", "INACCURATE", "FALSE", "UNVERIFIED"],
            label_visibility="collapsed"
        )
    
    filtered = results if filter_verdict == "All" else [r for r in results if r["verdict"] == filter_verdict]
    
    st.markdown(f"Showing **{len(filtered)}** of **{total}** claims")
    
    # Claim Cards
    for i, result in enumerate(filtered):
        verdict = result.get("verdict", "UNVERIFIED")
        claim = result.get("claim", "")
        explanation = result.get("explanation", "")
        sources = result.get("sources", [])
        correct_fact = result.get("correct_fact", None)
        confidence = result.get("confidence", 0)
        
        badge_map = {
            "VERIFIED": ("badge-verified", "✅ VERIFIED"),
            "INACCURATE": ("badge-inaccurate", "⚠️ INACCURATE"),
            "FALSE": ("badge-false", "❌ FALSE"),
            "UNVERIFIED": ("badge-unverified", "❓ UNVERIFIED"),
        }
        card_class_map = {
            "VERIFIED": "verified",
            "INACCURATE": "inaccurate",
            "FALSE": "false",
            "UNVERIFIED": "unverified",
        }
        
        badge_cls, badge_text = badge_map.get(verdict, ("badge-unverified", "❓ UNVERIFIED"))
        card_cls = card_class_map.get(verdict, "unverified")
        
        sources_html = ""
        for src in sources[:3]:
            title = src.get("title", "Source")[:40]
            link = src.get("link", "#")
            sources_html += f'<a href="{link}" target="_blank" class="source-chip">🔗 {title}</a>'
        
        correct_html = ""
        if correct_fact and verdict != "VERIFIED":
            correct_html = f"""
<div style="background:rgba(99,102,241,0.08); border:1px solid rgba(99,102,241,0.2); 
     border-radius:8px; padding:0.75rem 1rem; margin-top:0.75rem;">
  <span style="font-size:0.75rem; font-weight:700; color:#818cf8; text-transform:uppercase; letter-spacing:0.05em;">
    💡 Correct Information
  </span>
  <div style="color:#c7d2fe; font-size:0.88rem; margin-top:0.3rem; line-height:1.5;">{correct_fact}</div>
</div>"""
        
        conf_color = "#10b981" if confidence > 70 else "#f59e0b" if confidence > 40 else "#ef4444"
        
        st.markdown(f"""
<div class="claim-card {card_cls}">
  <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.75rem;">
    <span class="badge {badge_cls}">{badge_text}</span>
    <span style="font-size:0.75rem; color:{conf_color}; font-weight:600;">
      Confidence: {confidence}%
    </span>
  </div>
  
  <div style="font-size:0.75rem; color:#64748b; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; margin-bottom:0.3rem;">
    Claim #{i+1}
  </div>
  
  <div class="claim-quote">{claim}</div>
  
  <div class="verdict-text">{explanation}</div>
  
  {correct_html}
  
  {f'<div style="margin-top:0.75rem;"><div style="font-size:0.75rem; color:#64748b; font-weight:600; margin-bottom:0.3rem;">SOURCES</div>{sources_html}</div>' if sources else ''}
</div>
""", unsafe_allow_html=True)
    
    # ─── Export Section ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📥 Export Report")
    
    exp_col1, exp_col2, exp_col3 = st.columns(3)
    
    with exp_col1:
        json_data = export_report_json(results, filename)
        st.download_button(
            "⬇️ Download JSON",
            data=json_data,
            file_name=f"factcheck_{filename.replace('.pdf','')}.json",
            mime="application/json",
            use_container_width=True
        )
    
    with exp_col2:
        md_data = export_report_markdown(results, filename)
        st.download_button(
            "⬇️ Download Markdown",
            data=md_data,
            file_name=f"factcheck_{filename.replace('.pdf','')}.md",
            mime="text/markdown",
            use_container_width=True
        )
    
    with exp_col3:
        summary = generate_summary_report(results, filename)
        st.download_button(
            "⬇️ Download Summary",
            data=summary,
            file_name=f"summary_{filename.replace('.pdf','')}.txt",
            mime="text/plain",
            use_container_width=True
        )
    
    # Clear results
    st.markdown("")
    if st.button("🗑️ Clear Results & Start Over"):
        del st.session_state["results"]
        if "filename" in st.session_state:
            del st.session_state["filename"]
        st.rerun()

# Footer
st.markdown("""
<div class="footer">
  FactGuard AI · Built with Groq LLM + Serper Live Search · Real-time claim verification<br/>
  <span style="color:#6366f1">⚡ Powered by llama-3.3-70b-versatile</span>
</div>
""", unsafe_allow_html=True)
