import os
import re
import json
import traceback
import logging
import google.generativeai as genai
from dotenv import load_dotenv

# ---------------------------------------------------
# Setup logging
# ---------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="\n🔍 [ANALYZER] %(message)s"
)

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("❌ GEMINI_API_KEY missing. Add it to your .env file.")

logging.info("GEMINI API Key loaded successfully")

genai.configure(api_key=API_KEY)

# ---------------------------------------------------
# Normalize text
# ---------------------------------------------------


def normalize(text):
    try:
        logging.info(f"Normalizing text (length={len(text)})")
        cleaned = re.sub(r"[^\w\s]", " ", text.lower())
        logging.info(f"Normalized text length: {len(cleaned)}")
        return cleaned
    except Exception as e:
        logging.error("Error in normalize()")
        logging.error(traceback.format_exc())
        return ""

# ---------------------------------------------------
# Extract years of experience
# ---------------------------------------------------


def extract_years(text: str) -> int:
    try:
        logging.info("Extracting years from resume text...")
        nums = re.findall(r"(\d+)\s*\+?\s*years?", text)

        if nums:
            logging.info(f"Years found: {nums}")
        else:
            logging.info("No explicit 'years' patterns found.")

        return max([int(n) for n in nums], default=0)
    except Exception as e:
        logging.error("Error in extract_years()")
        logging.error(traceback.format_exc())
        return 0

# ---------------------------------------------------
# Skill Extraction
# ---------------------------------------------------


def find_skills(text: str, categories):
    try:
        logging.info("Finding skills...")
        found = {}
        for cat, words in categories.items():
            hit = [w for w in words if w.lower() in text]
            if hit:
                found[cat] = hit

        logging.info(f"Skills found: {found}")
        return found
    except Exception as e:
        logging.error("Error in find_skills()")
        logging.error(traceback.format_exc())
        return {}

# ---------------------------------------------------
# Gemini comparison (core logic)
# ---------------------------------------------------


def gemini_compare(resume_text, jd_text):
    logging.info("Calling Gemini for resume-JD comparison...")

    prompt = f"""
Act as an ATS Resume Analyzer.
Return ONLY valid JSON. No comments. No markdown. No backticks.

Output format:
{{
  "match_score": <0-100>,
  "missing_keywords": [...],
  "suggestions": [...]
}}

RESUME:
{resume_text}

JOB DESCRIPTION:
{jd_text}
"""

    try:
        model = genai.GenerativeModel("gemini-2.0-flash")
        result = model.generate_content(prompt)

        raw = result.text.strip()
        logging.info("Gemini raw output:")
        logging.info(raw)

        # ------------------------------------------------
        # Remove Markdown fences ("```json", "```")
        # ------------------------------------------------
        cleaned = (
            raw.replace("```json", "")
            .replace("```JSON", "")
            .replace("```", "")
            .replace("json", "")
            .strip()
        )

        logging.info("Gemini cleaned output:")
        logging.info(cleaned)

        # ------------------------------------------------
        # Extract JSON using regex (safe even if Gemini adds text)
        # ------------------------------------------------
        import re
        json_match = re.search(r"\{[\s\S]*\}", cleaned)

        if not json_match:
            logging.error("❌ Could not find JSON object in Gemini output.")
            return {
                "match_score": 0,
                "missing_keywords": [],
                "suggestions": ["Gemini returned malformed JSON"]
            }

        json_text = json_match.group()
        logging.info("Extracted JSON only:")
        logging.info(json_text)

        parsed = json.loads(json_text)
        logging.info("Gemini JSON parsed successfully.")
        return parsed

    except Exception as e:
        logging.error("❌ JSON parsing error in gemini_compare")
        logging.error(traceback.format_exc())
        return {
            "match_score": 0,
            "missing_keywords": [],
            "suggestions": [f"Gemini error: {str(e)}"]
        }