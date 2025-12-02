# backend/app/utils/llm_utils.py
import os
import json
import re
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

try:
    import openai
except Exception:
    openai = None

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DRY_RUN_LLM = os.getenv("DRY_RUN_LLM", "true").lower() in ("1", "true", "yes")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

def _parse_json_from_text(text: str) -> Dict[str, Any]:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        try:
            return json.loads(text)
        except Exception:
            raise ValueError("LLM response did not contain valid JSON")
    return json.loads(m.group(0))

def _dry_run_response(resume_text: str, company: str, job_title: str, job_requirements: str) -> Dict[str, Any]:
    summary = f"Tailored for {company} — highlights relevant to {job_title}."
    subject = f"Application — {job_title} at {company}"
    cover_letter_html = f"<p>Hi Hiring Team at {company},</p><p>I am excited to apply for {job_title}.</p><p>— Candidate</p>"
    top_bullets = [
        "Experienced in backend systems and automation.",
        "Delivered production-ready services and APIs.",
        "Strong in Python, SQL, and software architecture."
    ]
    snippet = (resume_text or "")[:300].strip().replace("\n", " ")
    full_resume_markdown = f"# Tailored Resume for {company}\n\n{snippet}\n\n*(Development placeholder — no LLM call.)*"
    return {
        "summary": summary,
        "subject": subject,
        "cover_letter_html": cover_letter_html,
        "top_bullets": top_bullets,
        "full_resume_markdown": full_resume_markdown
    }

def call_llm_analyze_and_generate(
    extracted_resume_text: str,
    company: str,
    job_title: str,
    job_requirements: str,
    max_tokens: int = 1200,
    temperature: float = 0.2,
) -> Dict[str, Any]:
    if DRY_RUN_LLM or openai is None or not OPENAI_API_KEY:
        logger.info("LLM dry-run mode active (no OpenAI call).")
        return _dry_run_response(extracted_resume_text or "", company or "", job_title or "", job_requirements or "")

    openai.api_key = OPENAI_API_KEY
    system_prompt = (
        "You are an expert technical resume writer and editor. Create well-written, professional resumes tailored to job applications. "
        "Return EXACT valid JSON with keys: summary, subject, cover_letter_html, top_bullets (array), full_resume_markdown. "
        "Focus on clarity, professionalism, and relevance. Do not invent employers, dates, or credentials. Return ONLY the JSON object."
    )
    user_prompt = f"""
Original resume text:
{extracted_resume_text}

Company: {company}
Role: {job_title}
Job requirements: {job_requirements}

Instructions:
- Tailor the resume to highlight relevant skills and experiences for this specific job.
- Ensure the language is professional, concise, and error-free.
- Structure the full_resume_markdown with clear sections: Summary, Experience, Skills, Projects, Education.
- Use bullet points for lists, and keep descriptions impactful.
- Summary: A brief, compelling overview (2-3 sentences).
- top_bullets: 3-6 key achievements or skills, each <=200 chars, tailored to the job.
- cover_letter_html: A personalized cover letter in HTML format, professional and engaging.
- subject: An appropriate email subject line.
- Constraints: Keep facts accurate. Do NOT invent dates, employers, or metrics.
Return only JSON object.
"""
    try:
        resp = openai.ChatCompletion.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = resp["choices"][0]["message"]["content"]
        parsed = _parse_json_from_text(content)
        for k in ("summary", "subject", "cover_letter_html", "top_bullets", "full_resume_markdown"):
            if k not in parsed:
                parsed.setdefault(k, "" if k != "top_bullets" else [])
        return parsed
    except Exception as e:
        logger.exception("OpenAI call failed")
        raise RuntimeError(f"LLM call failed: {e}")
