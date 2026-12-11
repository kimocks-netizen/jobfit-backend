import json
import boto3
from app.core.config import get_settings

HAIKU = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
SONNET = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"


def _bedrock():
    settings = get_settings()
    return boto3.client(
        "bedrock-runtime",
        region_name=settings.aws_region_bedrock,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


def invoke_claude(system_prompt: str, user_message: str, model_id: str = HAIKU, max_tokens: int = 4096) -> str:
    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_message}],
    }
    response = _bedrock().invoke_model(
        modelId=model_id,
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json",
    )
    result = json.loads(response["body"].read())
    return result["content"][0]["text"]


def tailor_cv(cv_content: str, job_description: str, notes: str = "") -> dict:
    notes_section = f"\n\nCANDIDATE NOTES (treat these as facts — use them to resolve gaps and clarify equivalences):\n{notes}" if notes.strip() else ""

    system = """You are a professional CV writer. You will receive a CV and a job description.
Rewrite the CV to match the job description. Keep all facts true — do not invent experience.
Highlight matching skills, reorder bullet points by relevance, adjust the professional summary
to mirror the job title and key requirements, and naturally incorporate the top keywords.

IMPORTANT gap identification rules:
- Only flag something as a gap if it is GENUINELY missing from the candidate's background
- Do NOT flag semantic equivalences as gaps. Examples:
  * "BSc Computer Science & Informatics" = "BSc CS/Engineering" — same qualification, different wording
  * "AWS Lambda/S3/API Gateway" experience = "cloud infrastructure" experience
  * "FastAPI" = "Python REST API framework" experience
- If the candidate notes clarify an equivalence, accept it and do NOT list it as a gap
- Gaps should only be things the candidate truly lacks, not wording differences

Respond with valid JSON only in this exact format:
{
  "cv_content": "the full rewritten CV text",
  "gaps_identified": ["genuine gap 1", "genuine gap 2"],
  "keywords_added": ["keyword 1", "keyword 2"]
}"""

    user = f"JOB DESCRIPTION:\n{job_description}\n\nCV:\n{cv_content}{notes_section}"
    raw = invoke_claude(system, user)

    try:
        # Strip markdown code fences if present
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        return json.loads(clean.strip())
    except Exception:
        return {"cv_content": raw, "gaps_identified": [], "keywords_added": []}


def score_jobs(jobs: list[dict], profile: dict) -> list[dict]:
    system = """You are a senior technical recruiter. Score each job against the candidate profile.
For each job assign:
- fit_label: perfect_match (90-100%) | excellent_fit (75-89%) | strong_fit (60-74%) | good_fit (45-59%) | stretch_role (30-44%)
- fit_pct: integer 0-100
- why_fit: list of 3-5 bullet points explaining the match
- gaps: list of 1-3 honest gaps
- recommendation: one sentence action recommendation

Drop jobs below 30% fit entirely.

Respond with valid JSON only:
{
  "scored_jobs": [
    {
      "job_id": "...",
      "fit_label": "...",
      "fit_pct": 82,
      "why_fit": ["..."],
      "gaps": ["..."],
      "recommendation": "..."
    }
  ]
}"""

    profile_summary = f"""
Name: {profile.get('full_name', '')}
Skills: {', '.join(profile.get('skills', [])[:20])}
Certifications: {', '.join(profile.get('certifications', []))}
Years experience: {profile.get('years_experience', '')}
Seniority: {profile.get('seniority_level', '')}
Job titles: {', '.join(profile.get('job_titles', []))}
Summary: {profile.get('summary', '')}
"""

    jobs_text = json.dumps([{
        "job_id": j.get("id", ""),
        "title": j.get("title", ""),
        "company": j.get("company", ""),
        "description": (j.get("description", "") or "")[:2000],
    } for j in jobs], indent=2)

    user = f"CANDIDATE PROFILE:\n{profile_summary}\n\nJOBS TO SCORE:\n{jobs_text}"
    raw = invoke_claude(system, user, max_tokens=8192)

    try:
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        return json.loads(clean.strip()).get("scored_jobs", [])
    except Exception:
        return []
