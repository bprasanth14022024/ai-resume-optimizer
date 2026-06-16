import io
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

import streamlit as st
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# Ensure src/ is importable when running from project root
sys.path.insert(0, str(Path(__file__).parent))

from src.resume_parser import parse_resume
from src.llm_handler import LLMHandler
from src.optimizer import ResumeOptimizer

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="AI Resume Optimizer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Hide Streamlit branding */
    #MainMenu, footer {visibility: hidden;}

    .hero-title {
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(135deg, #1565C0, #42A5F5);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .hero-sub {
        color: #555;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    .section-label {
        font-size: 1.1rem;
        font-weight: 700;
        color: #1565C0;
        margin-bottom: 0.3rem;
    }
    div[data-testid="stMetricValue"] {
        font-size: 2rem !important;
    }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

_SECTION_KEYWORDS = {
    "SUMMARY", "PROFESSIONAL SUMMARY", "CAREER SUMMARY", "EXECUTIVE SUMMARY",
    "OBJECTIVE", "CAREER OBJECTIVE", "PROFILE", "ABOUT ME",
    "EXPERIENCE", "WORK EXPERIENCE", "PROFESSIONAL EXPERIENCE",
    "EMPLOYMENT HISTORY", "EMPLOYMENT",
    "EDUCATION", "ACADEMIC BACKGROUND", "ACADEMIC QUALIFICATIONS",
    "SKILLS", "TECHNICAL SKILLS", "CORE SKILLS", "KEY SKILLS",
    "COMPETENCIES", "EXPERTISE", "AREAS OF EXPERTISE",
    "CERTIFICATIONS", "CERTIFICATES", "LICENSES", "ACCREDITATIONS",
    "PROJECTS", "KEY PROJECTS", "NOTABLE PROJECTS", "PORTFOLIO",
    "ACHIEVEMENTS", "ACCOMPLISHMENTS", "AWARDS", "HONORS",
    "LANGUAGES", "INTERESTS", "HOBBIES", "EXTRACURRICULAR",
    "REFERENCES", "CONTACT", "CONTACT INFORMATION",
    "VOLUNTEER", "VOLUNTEERING", "COMMUNITY INVOLVEMENT",
    "PUBLICATIONS", "RESEARCH", "LEADERSHIP",
}


def _is_section_header(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 50:
        return False
    if s.upper() in _SECTION_KEYWORDS:
        return True
    # ALL-CAPS short line that isn't a bullet
    if s == s.upper() and not s.startswith(("•", "-", "–", "*")) and len(s) > 2:
        return True
    return False


def _add_bottom_border(paragraph):
    """Draw a thin horizontal line under a paragraph (section divider)."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _to_docx(text: str) -> bytes:
    doc = Document()

    # Page margins
    for sec in doc.sections:
        sec.top_margin    = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin   = Inches(1.0)
        sec.right_margin  = Inches(1.0)

    # Default style — black Calibri 11pt throughout
    normal = doc.styles["Normal"]
    normal.font.name  = "Calibri"
    normal.font.size  = Pt(11)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    lines = text.split("\n")
    first_idx = next((i for i, l in enumerate(lines) if l.strip()), 0)

    for i, line in enumerate(lines):
        stripped = line.strip()

        # ── Blank line → small spacer ──
        if not stripped:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after  = Pt(3)
            continue

        # ── Candidate name (very first non-empty line) ──
        if i == first_idx:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(stripped)
            run.bold = True
            run.font.size = Pt(20)
            run.font.color.rgb = RGBColor(0, 0, 0)
            continue

        # ── Contact / tagline line (email / phone / LinkedIn within first 3 lines) ──
        if i <= first_idx + 3 and any(
            x in stripped.lower() for x in ["@", "linkedin", "github", "phone", "|", "·", "+91", "http"]
        ):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(stripped)
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0, 0, 0)
            continue

        # ── Section header ──
        if _is_section_header(stripped):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after  = Pt(3)
            run = p.add_run(stripped.upper())
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0, 0, 0)
            _add_bottom_border(p)
            continue

        # ── Bullet point ──
        if stripped.startswith(("•", "-", "–", "*", "○")):
            bullet_text = stripped.lstrip("•-–*○ ").strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent  = Inches(0.25)
            p.paragraph_format.space_after  = Pt(2)
            run = p.add_run(f"• {bullet_text}")
            run.font.size = Pt(11)
            run.font.color.rgb = RGBColor(0, 0, 0)
            continue

        # ── Regular text ──
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(stripped)
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0, 0, 0)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


def _to_html_preview(text: str) -> str:
    """Render resume text as clean professional HTML for in-app preview."""
    lines = text.split("\n")
    first_idx = next((i for i, l in enumerate(lines) if l.strip()), 0)

    parts = [
        "<div style='"
        "font-family:Calibri,Arial,sans-serif;"
        "max-width:780px;margin:0 auto;padding:28px 36px;"
        "background:#fff;color:#000;line-height:1.5;"
        "border:1px solid #ddd;border-radius:6px;'>"
    ]

    for i, line in enumerate(lines):
        s = line.strip()

        if not s:
            parts.append("<div style='height:6px'></div>")
            continue

        if i == first_idx:
            parts.append(
                f"<h1 style='text-align:center;font-size:22px;font-weight:700;"
                f"margin:0 0 4px;color:#000;letter-spacing:1px;'>{s}</h1>"
            )
        elif i <= first_idx + 3 and any(
            x in s.lower() for x in ["@", "linkedin", "github", "phone", "|", "·", "+91", "http"]
        ):
            parts.append(
                f"<p style='text-align:center;font-size:10.5px;color:#333;"
                f"margin:0 0 10px;'>{s}</p>"
            )
        elif _is_section_header(s):
            parts.append(
                f"<h2 style='font-size:12.5px;font-weight:700;color:#000;"
                f"text-transform:uppercase;letter-spacing:0.8px;"
                f"border-bottom:1.5px solid #000;margin:16px 0 4px;"
                f"padding-bottom:3px;'>{s}</h2>"
            )
        elif s.startswith(("•", "-", "–", "*", "○")):
            bullet = s.lstrip("•-–*○ ").strip()
            parts.append(
                f"<p style='margin:2px 0 2px 18px;font-size:11px;color:#000;'>"
                f"• {bullet}</p>"
            )
        else:
            parts.append(
                f"<p style='margin:2px 0;font-size:11px;color:#000;'>{s}</p>"
            )

    parts.append("</div>")
    return "\n".join(parts)


# ──────────────────────────────────────────────
# Sidebar — LLM Configuration
# ──────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/document.png", width=64)
    st.markdown("## ⚙️ LLM Configuration")

    # ── Provider (locked to Groq — uncomment below block to re-enable Ollama selection) ──
    # provider_label = st.selectbox(
    #     "Provider",
    #     ["🖥️  Ollama  (Local — Free, Private)", "☁️  Groq  (Cloud — Free API)"],
    #     help="Ollama runs models on your machine. Groq gives free access to the same open-source models via cloud API.",
    # )
    # use_ollama = "Ollama" in provider_label

    # ── Ollama config (commented out — enable when shifting to local Ollama) ──
    # if use_ollama:
    #     ollama_url = st.text_input("Ollama URL", value="http://localhost:11434")
    #     model = st.selectbox(
    #         "Model",
    #         ["llama3.2", "llama3.1", "llama3.1:8b", "qwen2.5", "qwen2.5:7b", "gemma2", "gemma2:9b", "mistral"],
    #     )
    #     api_key = None
    #     st.info(
    #         "**Setup:**\n"
    #         "1. Install Ollama → [ollama.ai](https://ollama.ai)\n"
    #         "2. `ollama serve`\n"
    #         f"3. `ollama pull {model}`"
    #     )

    # ── Groq — locked provider & model ──
    use_ollama = False
    ollama_url = None
    model = "llama-3.3-70b-versatile"  # locked model — best free Groq model

    st.markdown("**Provider:** ☁️ Groq (Cloud — Free)")
    st.markdown("**Model:** `llama-3.3-70b-versatile`")

    # ── Model selector (commented out — uncomment to let user pick Groq model) ──
    # model = st.selectbox(
    #     "Model",
    #     [
    #         "llama-3.3-70b-versatile",
    #         "llama3-70b-8192",
    #         "llama3-8b-8192",
    #         "gemma2-9b-it",
    #         "mixtral-8x7b-32768",
    #     ],
    # )

    _env_key = os.getenv("GROQ_API_KEY", "")
    if _env_key:
        api_key = _env_key
        st.success("✅ Groq API key loaded from environment")
    else:
        st.markdown("🔑 [Get a free Groq API key](https://console.groq.com)")
        api_key = st.text_input("Groq API Key", type="password")

    st.info("Free tier: ~100 requests/day with no credit card needed.")

    st.markdown("---")
    st.markdown("## 🎯 Optimisation Options")

    options = {
        "ats_optimization":  st.checkbox("ATS Keyword Optimisation",     value=True),
        "rewrite_bullets":   st.checkbox("Rewrite Bullet Points",         value=True),
        "match_keywords":    st.checkbox("Match Job Description Keywords", value=True),
        "improve_summary":   st.checkbox("Improve Professional Summary",   value=True),
        "skills_gap":        st.checkbox("Skills Gap Analysis",            value=True),
    }

# ──────────────────────────────────────────────
# Main area
# ──────────────────────────────────────────────
st.markdown('<div class="hero-title">📄 AI Resume Optimizer</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">Powered by open-source LLMs &nbsp;·&nbsp; '
    'Llama &nbsp;|&nbsp; Qwen &nbsp;|&nbsp; Gemma &nbsp;|&nbsp; Mistral</div>',
    unsafe_allow_html=True,
)

col_left, col_right = st.columns(2, gap="large")

# ── Left column: Resume input ──
with col_left:
    st.markdown('<div class="section-label">📄 Your Resume</div>', unsafe_allow_html=True)

    input_mode = st.radio("Input method", ["Upload File (PDF / DOCX / TXT)", "Paste Text"], horizontal=True)

    resume_text = ""

    if "Upload" in input_mode:
        uploaded = st.file_uploader("Choose your resume file", type=["pdf", "docx", "txt"])
        if uploaded:
            with st.spinner("Parsing…"):
                try:
                    resume_text = parse_resume(uploaded)
                    st.success(f"✅ Parsed  ({len(resume_text.split())} words)")
                    with st.expander("Preview"):
                        st.text(resume_text[:1200] + ("…" if len(resume_text) > 1200 else ""))
                except Exception as exc:
                    st.error(f"Parse error: {exc}")
    else:
        resume_text = st.text_area(
            "Paste resume text",
            height=320,
            placeholder="Paste your resume here…",
        )

# ── Right column: Job description ──
with col_right:
    st.markdown('<div class="section-label">💼 Job Description</div>', unsafe_allow_html=True)
    job_description = st.text_area(
        "Paste the full job description",
        height=340,
        placeholder=(
            "Include:\n"
            "• Job title & company\n"
            "• Key responsibilities\n"
            "• Required skills & qualifications\n"
            "• Nice-to-have skills"
        ),
    )
    if job_description:
        st.caption(f"{len(job_description.split())} words")

# ──────────────────────────────────────────────
# Optimise button
# ──────────────────────────────────────────────
st.markdown("---")
_, btn_col, _ = st.columns([2, 1, 2])
with btn_col:
    run = st.button("🚀  Optimise Resume", type="primary", use_container_width=True)

# ──────────────────────────────────────────────
# Run optimisation
# ──────────────────────────────────────────────
if run:
    if not resume_text.strip():
        st.error("❌ Please provide your resume.")
        st.stop()
    if not job_description.strip():
        st.error("❌ Please provide the job description.")
        st.stop()
    if not use_ollama and not api_key:
        st.error("❌ Enter your Groq API key in the sidebar.")
        st.stop()

    try:
        llm = LLMHandler(
            provider="ollama" if use_ollama else "groq",
            model=model,
            api_key=api_key,
            ollama_url=ollama_url or "http://localhost:11434",
        )
        optimizer = ResumeOptimizer(llm)

        with st.spinner(f"🤖 Analysing & optimising with **{model}** …  (may take 30–90 s)"):
            result = optimizer.optimize(
                resume_text=resume_text,
                job_description=job_description,
                options=options,
            )

    except ConnectionError as exc:
        st.error(str(exc))
        st.stop()
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    except Exception as exc:
        st.error(f"Unexpected error: {exc}")
        st.exception(exc)
        st.stop()

    # ── Results ──────────────────────────────
    st.markdown("---")
    st.markdown("## ✨ Optimisation Results")

    tab_resume, tab_analysis, tab_score = st.tabs(
        ["📝 Optimised Resume", "🔍 Analysis & Suggestions", "📊 ATS Score"]
    )

    optimised = result.get("optimized_resume", "")
    analysis  = result.get("analysis", {})

    with tab_resume:
        # Formatted preview
        st.markdown(
            _to_html_preview(optimised),
            unsafe_allow_html=True,
        )

        st.markdown("<br>", unsafe_allow_html=True)

        col_dl, col_copy = st.columns([1, 1])
        with col_dl:
            st.download_button(
                "⬇️ Download as Word (.docx)",
                data=_to_docx(optimised),
                file_name="optimised_resume.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with col_copy:
            with st.expander("📋 Copy raw text"):
                st.text_area("", value=optimised, height=300, key="output_box")

    with tab_analysis:
        keywords = analysis.get("keywords_added", [])
        if keywords:
            st.markdown("#### ✅ Keywords Added / Strengthened")
            st.markdown("  ".join(f"`{k}`" for k in keywords))

        improvements = analysis.get("improvements", [])
        if improvements:
            st.markdown("#### 💡 Key Improvements")
            for item in improvements:
                st.markdown(f"- {item}")

        missing = analysis.get("missing_skills", [])
        if missing:
            st.markdown("#### ⚠️ Skills Gap  *(in JD but not in your resume)*")
            for item in missing:
                st.markdown(f"- {item}")

        suggestions = analysis.get("suggestions", [])
        if suggestions:
            st.markdown("#### 📌 Additional Tips")
            for item in suggestions:
                st.markdown(f"- {item}")

    with tab_score:
        orig  = result.get("original_ats_score", 60)
        final = result.get("ats_score", 75)
        delta = final - orig

        c1, c2, c3 = st.columns(3)
        c1.metric("Original Score",  f"{orig}/100")
        c2.metric("Optimised Score", f"{final}/100", delta=f"+{delta}")
        c3.metric("Improvement",     f"+{delta} pts", delta=delta)

        breakdown = result.get("score_breakdown", {})
        if breakdown:
            st.markdown("#### Breakdown")
            for category, val in breakdown.items():
                st.progress(int(val) / 100, text=f"{category}: **{val}/100**")

# ──────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<center style='color:#888; font-size:0.85rem;'>"
    "Built with Streamlit · Open-Source LLMs (Llama · Qwen · Gemma · Mistral) · 100% Free to run"
    "<br>Built by <a href='https://linkedin.com/in/bprasanth6559' target='_blank' style='color:#1565C0; font-weight:700; text-decoration:none;'>B Prasanth</a>"
    "</center>",
    unsafe_allow_html=True,
)
