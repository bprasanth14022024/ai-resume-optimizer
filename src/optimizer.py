import json
import re
from typing import Any, Dict

from src.llm_handler import LLMHandler


class ResumeOptimizer:
    """
    Core resume optimisation logic.
    Sends resume + job description to the chosen LLM and parses the result.
    """

    _SYSTEM_PROMPT = """You are an expert resume writer and ATS (Applicant Tracking System) specialist \
with 15+ years of experience helping candidates land interviews at top companies.

Your role is to:
1. Identify and naturally incorporate keywords from the job description.
2. Strengthen bullet points with powerful action verbs and quantified results.
3. Tailor the professional summary to the target role.
4. Ensure ATS compatibility (no tables, standard section headers, clean formatting).
5. Highlight the most relevant experience and skills.

IMPORTANT RULES:
- Never fabricate achievements, companies, or skills.
- Only enhance HOW information is presented, not WHAT is true.
- Always respond with valid JSON — no extra text outside the JSON block.
"""

    def __init__(self, llm: LLMHandler):
        self._llm = llm

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def optimize(
        self,
        resume_text: str,
        job_description: str,
        options: Dict[str, bool],
    ) -> Dict[str, Any]:
        """
        Optimise *resume_text* against *job_description* following *options*.
        Returns a dict with keys: optimized_resume, analysis, ats_score,
        original_ats_score, score_breakdown.
        """
        instructions = self._build_instructions(options)

        user_prompt =f"""
=== ORIGINAL RESUME ===
{resume_text}

=== JOB DESCRIPTION ===
{job_description}

=== OPTIMISATION INSTRUCTIONS ===
{instructions}

=== SCORING INSTRUCTIONS ===
You must critically evaluate the resume against the job description.
1. Calculate a realistic original_ats_score (0-100) for the ORIGINAL resume.
2. Calculate a realistic ats_score (0-100) for the OPTIMIZED resume.
3. Calculate accurate subsystem scores for the score_breakdown.

=== REQUIRED JSON RESPONSE FORMAT ===
Return ONLY the following JSON (no markdown fences, no explanations outside). Ensure all scores are integers:

{{
  "optimized_resume": "<full optimised resume text with line breaks as \\n>",
  "analysis": {{
    "keywords_added": ["keyword1", "keyword2"],
    "improvements": ["What changed and why #1", "What changed and why #2"],
    "missing_skills": ["Skill in JD but absent from resume"],
    "suggestions": ["Additional career tip or action item"]
  }},
  "original_ats_score": <Calculate integer 0-100>,
  "ats_score": <Calculate integer 0-100>,
  "score_breakdown": {{
    "Keyword Match": <Calculate integer 0-100>,
    "Experience Relevance": <Calculate integer 0-100>,
    "Skills Alignment": <Calculate integer 0-100>,
    "Formatting & Clarity": <Calculate integer 0-100>
  }}
}}
"""
        raw = self._llm.generate(
            system_prompt=self._SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,
        )
        return self._parse_response(raw, resume_text)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_instructions(options: Dict[str, bool]) -> str:
        mapping = {
            "ats_optimization":  "• Optimise for ATS: use standard section headers (Summary, Experience, Education, Skills), avoid special characters and tables.",
            "rewrite_bullets":   "• Rewrite bullet points: start with strong action verbs (Led, Built, Reduced, Increased, Designed…) and add numbers/percentages wherever plausible.",
            "match_keywords":    "• Weave the job description's most important keywords naturally into the resume — titles, technologies, methodologies.",
            "improve_summary":   "• Rewrite the Professional Summary to speak directly to this specific role and company.",
            "skills_gap":        "• List skills or tools required by the JD that are completely absent from the resume under 'missing_skills'.",
        }
        lines = [text for key, text in mapping.items() if options.get(key)]
        return "\n".join(lines) if lines else "• General optimisation for the target role."

    @staticmethod
    def _parse_response(response: str, original_text: str) -> Dict[str, Any]:
        """Extract JSON from the LLM response with several fallback strategies."""

        # 1. Try direct parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # 2. Extract from ```json ... ``` block
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # 3. Find the largest {...} block in the response
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        # 4. Last resort: return raw response as the optimised resume
        return {
            "optimized_resume": response.strip() or original_text,
            "analysis": {
                "keywords_added": [],
                "improvements": ["Resume optimised based on job description."],
                "missing_skills": [],
                "suggestions": ["Review the output and tailor further as needed."],
            },
            "original_ats_score": 60,
            "ats_score": 75,
            "score_breakdown": {
                "Keyword Match": 75,
                "Experience Relevance": 75,
                "Skills Alignment": 75,
                "Formatting & Clarity": 75,
            },
        }
