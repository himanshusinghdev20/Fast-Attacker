# 🛡️ FactGuard AI — Automated Fact-Checking Web App

**Live truth verification for PDF documents using Groq LLM + Serper live web search.**

---

## ✨ Features

- **PDF Upload** — Extract text from any text-based PDF
- **Claim Extraction** — Groq LLM identifies 5–30 verifiable claims (stats, dates, figures)
- **Live Web Search** — Serper API searches Google in real-time for each claim
- **AI Verdict** — Each claim is flagged as:
  - ✅ **VERIFIED** — Matches current data
  - ⚠️ **INACCURATE** — Outdated or wrong figure
  - ❌ **FALSE** — Contradicted by evidence
  - ❓ **UNVERIFIED** — Cannot determine
- **Export Reports** — Download JSON, Markdown, or plain text reports
- **Trust Score** — Overall document credibility percentage

---

## 🚀 Deploy on Streamlit Cloud (Free, Recommended)

### Step 1: Fork/Push to GitHub
```bash
git init
git add .
git commit -m "Initial FactGuard AI deployment"
git remote add origin https://github.com/YOUR_USERNAME/factguard-ai.git
git push -u origin main
```

### Step 2: Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click **"New app"**
3. Connect your GitHub repo
4. Set **Main file path:** `app.py`
5. Click **Deploy**

### Step 3: Add API Keys as Secrets (Recommended)
In Streamlit Cloud → App Settings → Secrets:
```toml
GROQ_API_KEY = "gsk_your_key_here"
SERPER_API_KEY = "your_serper_key_here"
```

---

## 🔧 Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

---

## 🌐 Alternative Deployment: Render

1. Push to GitHub
2. Go to [render.com](https://render.com) → New Web Service
3. Connect your repo
4. **Build Command:** `pip install -r requirements.txt`
5. **Start Command:** `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`
6. Add environment variables: `GROQ_API_KEY`, `SERPER_API_KEY`

---

## 🔑 API Keys

### Groq API (Free)
1. Go to [console.groq.com](https://console.groq.com)
2. Create account → API Keys → Create new key
3. Copy key starting with `gsk_...`

### Serper API (Free tier: 2,500 searches)
1. Go to [serper.dev](https://serper.dev)
2. Sign up → Dashboard → API Key
3. Copy your key

---

## 🏗️ Architecture

```
app.py                      # Streamlit UI
core/
  pdf_extractor.py          # PDF → text (pdfplumber + pypdf + PyMuPDF)
  claim_extractor.py        # Text → claims (Groq LLM)
  fact_checker.py           # Claim → verdict (Serper + Groq)
  report_generator.py       # Results → JSON/MD/TXT export
.streamlit/
  config.toml               # Dark theme config
requirements.txt
```

---

## 📋 Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend | Streamlit (custom dark CSS) |
| LLM Engine | Groq (llama-3.3-70b-versatile) |
| Web Search | Serper (Google Search API) |
| PDF Parsing | pdfplumber + pypdf + PyMuPDF |
| Deployment | Streamlit Cloud / Render |

---

## 🎯 Testing with a "Trap Document"

The system is designed to catch:
- **Outdated statistics** (e.g., "GDP was $X" from 5 years ago)
- **Wrong figures** (e.g., incorrect population numbers)
- **Fabricated facts** (e.g., false founding dates)
- **Inflated claims** (e.g., exaggerated revenue figures)

---

*Built with ❤️ using Groq + Serper*
