# backend/app/doctly_client.py
import os
from doctly import Client
from dotenv import load_dotenv

load_dotenv()

client = Client(api_key=os.getenv("DOCTLY_API_KEY"))


def extract_text_from_pdf(path: str) -> str:
    """
    Extracts structured text from PDF using Doctly.
    Returns clean Markdown text.
    """
    content = client.process(path)   # returns Markdown
    return content
