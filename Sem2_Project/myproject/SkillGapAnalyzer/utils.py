from pdfminer.high_level import extract_text
import spacy
from .models import Skills
import io
from pdfminer.high_level import extract_text

nlp = spacy.load("en_core_web_sm")

def extract_resume_text(file_path):
    text = extract_text(file_path)
    return text.lower()

def extract_skills_from_text(text):
    doc = nlp(text)
    db_skills = Skills.objects.all()
    detected_skills = []
    for skill in db_skills:
        if skill.skill_name.lower() in text:
            detected_skills.append(skill)
    return detected_skills

def parse_resume(pdf_file):
    # This extracts text from the uploaded PDF
    text = extract_text(io.BytesIO(pdf_file.read()))
    return text.lower()
