# AI Resume Optimizer

Optimize your resume against any job description using open-source LLMs — completely free.

**Supports:** Llama 3 · Qwen 2.5 · Gemma 2 · Mistral  
**Providers:** Ollama (local, offline) · Groq (free cloud API)  
**Built with:** Python · Streamlit

---

## Features

- Upload PDF, DOCX, or TXT resume (or paste text directly)
- ATS keyword optimization
- Bullet-point rewriting with action verbs
- Job-description keyword matching
- Professional summary improvement
- Skills gap analysis
- ATS score before & after with category breakdown
- One-click download of the optimized resume

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-resume-optimizer.git
cd ai-resume-optimizer
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure your provider

#### Option A — Ollama (local, no API key needed)

1. Download and install Ollama from [ollama.ai](https://ollama.ai)
2. Start the server:
   ```bash
   ollama serve
   ```
3. Pull a model (pick one):
   ```bash
   ollama pull llama3.2      # recommended — fast & capable
   ollama pull qwen2.5
   ollama pull gemma2
   ```

#### Option B — Groq (free cloud API)

1. Get a **free** API key at [console.groq.com](https://console.groq.com)
2. Copy `.env.example` to `.env` and paste your key:
   ```
   GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
   ```

### 5. Run the app

```bash
streamlit run app.py
```

The browser will open automatically at `http://localhost:8501`.

---

## Project Structure

```
ai-resume-optimizer/
├── app.py                  # Streamlit UI
├── src/
│   ├── __init__.py
│   ├── resume_parser.py    # PDF / DOCX / TXT parser
│   ├── llm_handler.py      # Ollama + Groq abstraction
│   └── optimizer.py        # Prompt building & response parsing
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Deploying to Streamlit Community Cloud (free)

1. Push the project to GitHub (see steps below).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **New app** → select your repo → set **Main file path** to `app.py`.
4. Under **Advanced settings → Secrets**, add:
   ```toml
   GROQ_API_KEY = "gsk_xxxxxxxxxxxxxxxxxxxx"
   ```
5. Click **Deploy** — your app gets a public URL instantly.

> **Note:** Streamlit Cloud does not support Ollama (it can't run local models). Use Groq as the provider when deploying to the cloud.

---

## License

MIT — use freely, modify, and share.
