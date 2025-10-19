import os
import streamlit as st
from openai import OpenAI
from difflib import ndiff
from io import BytesIO
from fpdf import FPDF
import docx2txt
import PyPDF2

st.set_page_config(page_title="Minu's Jobfit Resume", layout="wide")

# Load OpenAI key from secrets
os.environ["OPENAI_API_KEY"] = st.secrets["OPENAI_API_KEY"]
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

def call_openai_chat(system_msg, prompt):
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"system","content":system_msg},{"role":"user","content":prompt}],
        max_tokens=1800
    )
    return response.choices[0].message.content

def show_differences(original_text, modified_text):
    diff = ndiff(original_text.splitlines(), modified_text.splitlines())
    html = ""
    for line in diff:
        if line.startswith("+ "):
            html += f"<span style='background-color:#d4edda;'>{line[2:]}</span><br>"
        elif line.startswith("- "):
            html += f"<span style='background-color:#f8d7da;text-decoration:line-through;'>{line[2:]}</span><br>"
        else:
            html += f"{line[2:]}<br>"
    return html

def make_pdf(text, filename="Tailored_Resume.pdf"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=11)
    for line in text.split("\n"):
        pdf.multi_cell(0,8,line)
    buffer = BytesIO()
    pdf.output(buffer)
    buffer.seek(0)
    return buffer

st.title("🧩 Minu's Jobfit Resume App")
col1,col2 = st.columns(2)
with col1:
    resume_file = st.file_uploader("Upload your resume (PDF or DOCX)", type=["pdf","docx"])
with col2:
    jd_file = st.file_uploader("Upload job description (PDF or DOCX)", type=["pdf","docx"])
style_option = st.radio("Select Tailoring Intensity:", ["Light (keywords only)","Full rewrite"])

if st.button("✨ Generate Tailored Resume"):
    if not resume_file or not jd_file:
        st.error("Please upload both files.")
    else:
        def extract_text(file):
            if file.name.endswith(".pdf"):
                reader = PyPDF2.PdfReader(file)
                return "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
            elif file.name.endswith(".docx"):
                return docx2txt.process(file)
            return ""

        resume_text = extract_text(resume_file)
        jd_text = extract_text(jd_file)
        system_msg = "You are a professional resume editor. Adjust the resume to fit the job description."
        if style_option.startswith("Light"):
            prompt = f"Adjust keywords only. Job Description:\n{jd_text}\nResume:\n{resume_text}"
        else:
            prompt = f"Rewrite resume for the job. Job Description:\n{jd_text}\nResume:\n{resume_text}"

        tailored_text = call_openai_chat(system_msg, prompt)
        st.subheader("📄 Tailored Resume")
        st.markdown(tailored_text)
        with st.expander("🔍 View differences"):
            st.markdown(show_differences(resume_text, tailored_text), unsafe_allow_html=True)
        pdf_buf = make_pdf(tailored_text)
        st.download_button("⬇️ Download Tailored Resume (PDF)", pdf_buf, file_name="Tailored_Resume.pdf")