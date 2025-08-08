import streamlit as st
import os
import pandas as pd
import tempfile
import re
from pdfminer.high_level import extract_text
import spacy

nlp = spacy.load("en_core_web_sm")

def load_skills():
    with open("skills.txt", "r") as file:
        return [line.strip() for line in file.readlines()]

SKILLS = load_skills()

def extract_text_from_pdf(pdf_file):
    with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
        tmp_file.write(pdf_file.read())
        tmp_path = tmp_file.name
    return extract_text(tmp_path)

def extract_entities(text):
    doc = nlp(text)
    name = None
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            name = ent.text
            break
    email = re.findall(r'\S+@\S+', text)
    email = email[0] if email else None
    return name, email

def extract_skills(text, skills):
    text = text.lower()
    found = [skill for skill in skills if skill.lower() in text]
    return list(set(found))

def extract_experience(text):
    exp_matches = re.findall(r'(\d+)\+?\s+years?', text.lower())
    if exp_matches:
        return max([int(e) for e in exp_matches])
    return 0

def match_score(resume_data, job_description):
    job_description = job_description.lower()
    job_words = set(job_description.split())
    matched_skills = [skill.lower() for skill in resume_data['skills'] if skill.lower() in job_words]
    score = len(matched_skills) * 10 + resume_data['experience'] * 5
    return score

# --- Page Setup ---
st.set_page_config(page_title="Resume Analyzer", layout="wide")

# --- Custom Design ---
st.markdown("""
    <style>
    /* Smooth background animation */
    body {
        background: linear-gradient(-45deg, #fceabb, #f8b500, #e2d1c3, #fffde4);
        background-size: 400% 400%;
        animation: gradientBG 15s ease infinite;
    }

    @keyframes gradientBG {
        0% {background-position: 0% 50%;}
        50% {background-position: 100% 50%;}
        100% {background-position: 0% 50%;}
    }

    .stApp {
        font-family: 'Segoe UI', sans-serif;
        padding: 20px;
    }

    /* Title Styling */
    .st-emotion-cache-10trblm {
        text-align: center;
        font-weight: bold;
        font-size: 3em;
        color: #2c3e50;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }

    /* Custom TextArea and FileUploader */
    textarea, .stFileUploader {
        background: #fffbea !important;
        border-radius: 12px !important;
        padding: 15px !important;
        border: 1px solid #ccc !important;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        transition: all 0.3s ease-in-out;
    }

    textarea:focus, .stFileUploader:focus-within {
        border-color: #ffb347 !important;
        box-shadow: 0 0 10px rgba(255, 179, 71, 0.3);
    }

    /* Stylish Button */
    .stButton > button {
        background: linear-gradient(145deg, #ffe29f, #ffa751);
        color: #000;
        border: none;
        padding: 0.75em 2em;
        font-size: 1.1em;
        font-weight: 600;
        border-radius: 12px;
        box-shadow: 6px 6px 12px #d1bfa4, -6px -6px 12px #fff4d4;
        transition: all 0.3s ease-in-out;
    }

    .stButton > button:hover {
        background: linear-gradient(145deg, #ffd194, #ffaf7b);
        color: #fff;
        box-shadow: 0px 0px 20px rgba(255, 165, 0, 0.5);
        transform: scale(1.05);
        cursor: pointer;
    }

    /* Table/Dataframe Styling */
    .stDataFrame {
        background: #ffffff;
        border-radius: 16px;
        padding: 10px;
        box-shadow: 0 8px 24px rgba(0,0,0,0.1);
        margin-top: 20px;
    }

    /* Success/Warning Message Style */
    .stAlert {
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

# --- Title ---
st.title("📄 AI-Powered Resume Parser with Ranking")

# --- UI Elements ---
jd = st.text_area("📋 Paste the Job Description below", height=150)
uploaded_files = st.file_uploader("📤 Upload one or more resumes (.pdf)", type=["pdf"], accept_multiple_files=True)

if st.button("🔍 Parse & Rank"):
    if not jd:
        st.warning("⚠️ Please enter a job description.")
    elif not uploaded_files:
        st.warning("⚠️ Please upload at least one resume.")
    else:
        results = []
        for pdf in uploaded_files:
            text = extract_text_from_pdf(pdf)
            name, email = extract_entities(text)
            skills = extract_skills(text, SKILLS)
            experience = extract_experience(text)
            data = {
                'name': name,
                'email': email,
                'skills': skills,
                'experience': experience
            }
            score = match_score(data, jd)
            data['score'] = score
            data['filename'] = pdf.name
            results.append(data)

        df = pd.DataFrame(results)
        df_sorted = df.sort_values(by='score', ascending=False)

        st.success("✅ Parsing complete! Top candidates ranked:")
        st.dataframe(df_sorted[['filename', 'name', 'email', 'skills', 'experience', 'score']], use_container_width=True)

        csv = df_sorted.to_csv(index=False).encode('utf-8')
        st.download_button("⬇️ Download Results (CSV)", data=csv, file_name="ranked_candidates.csv", mime='text/csv')
