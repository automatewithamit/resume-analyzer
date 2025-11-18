import os
from fastapi import FastAPI, UploadFile, File
from dotenv import load_dotenv
from fastapi.responses import JSONResponse
import traceback
from fastapi.middleware.cors import CORSMiddleware

from backend.app.doctly_client import extract_text_from_pdf
from .analyzer import normalize, extract_years, find_skills, gemini_compare
from .skills_taxonomy import MUST_HAVE, NICE_TO_HAVE
from .utils import save_report
load_dotenv()


app = FastAPI(title="Resume Analyzer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)


@app.post("/analyze")
async def analyze_resume(resume: UploadFile = File(...), jd: UploadFile = File(None)):
    try:
        # === Save resume file safely ===
        resume_path = f"./tmp_{resume.filename}"
        with open(resume_path, "wb") as f:
            f.write(await resume.read())

        resume_text = extract_text_from_pdf(resume_path)

        # === Save JD (optional) ===
        jd_text = ""
        if jd:
            jd_path = f"./tmp_{jd.filename}"
            with open(jd_path, "wb") as f:
                f.write(await jd.read())
            jd_text = extract_text_from_pdf(jd_path)

        # === Normalize ===
        r = normalize(resume_text)
        j = normalize(jd_text) if jd_text else ""

        # === Extract information ===
        years = extract_years(r)
        must_found = find_skills(r, MUST_HAVE)
        nice_found = find_skills(r, NICE_TO_HAVE)

        # === Gemini comparison (protected!) ===
        match = {"match_score": 0, "missing_keywords": [], "suggestions": []}

        if jd_text.strip():
            try:
                match = gemini_compare(r, j)
                if not match:
                    match = {"match_score": 0, "missing_keywords": [], "suggestions": []}
            except Exception as gex:
                print("Gemini comparison error:", gex)
                match = {"match_score": 0, "missing_keywords": [], "suggestions": []}

        # === Prepare report ===
        report_content = f"""
ATS Match Score: {match['match_score']}
Years of Experience: {years}

Must-Have Skills Found:
{must_found}

Nice-to-Have Skills Found:
{nice_found}

Missing Keywords:
{match['missing_keywords']}

Suggestions:
{match['suggestions']}
"""
        report_file = save_report(report_content)

        # === Return SAFE JSON ===
        return JSONResponse({
            "years_experience": years,
            "must_have_skills": must_found,
            "nice_to_have_skills": nice_found,
            "match_score": match["match_score"],
            "missing_keywords": match["missing_keywords"],
            "suggestions": match["suggestions"],
            "report_file": report_file
        })

    except Exception as e:
        print("\n🔥 BACKEND ERROR:", str(e))
        print(traceback.format_exc())
        return JSONResponse({"error": str(e)}, status_code=500)