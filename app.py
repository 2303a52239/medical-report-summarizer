"""Medical Report Summarizer - Streamlit UI.  Run: streamlit run app.py"""
import os

import streamlit as st
from dotenv import load_dotenv

from src.extractor import extract_text
from src.lab_checker import check_labs
from src.redact import redact_pii
from src.summarizer import summarize, to_markdown, DEFAULT_MODEL

load_dotenv()
st.set_page_config(page_title="Medical Report Summarizer", page_icon="🩺", layout="wide")
st.title("🩺 Medical Report Summarizer")
st.caption("Upload a lab report, discharge summary or prescription and get a plain-language summary.")

with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("Anthropic API key", value=os.getenv("ANTHROPIC_API_KEY", ""), type="password",
                            help="Leave empty to use offline rule-based mode.")
    model = st.text_input("Model", value=DEFAULT_MODEL)
    language = st.selectbox("Output language", ["English", "Telugu", "Hindi", "Tamil", "Kannada"])
    level = st.selectbox("Reading level", ["Simple (patient-friendly)", "Detailed (clinical)"])
    redact = st.checkbox("Mask personal details before sending", value=True)
    st.info("Educational project. Not a substitute for professional medical advice.")

up = st.file_uploader("Report file", type=["pdf", "png", "jpg", "jpeg", "txt"])
pasted = st.text_area("...or paste report text", height=150)

text = ""
if up:
    text = extract_text(up.read(), up.name)
elif pasted.strip():
    text = pasted

if text:
    with st.expander("Extracted text (editable)", expanded=False):
        text = st.text_area("Text", value=text, height=300, label_visibility="collapsed")

    if st.button("Summarize", type="primary"):
        clean = redact_pii(text) if redact else text
        with st.spinner("Analyzing report..."):
            result = summarize(clean, api_key or None, model=model, language=language, level=level)

        if result.get("_error"):
            st.warning(result["_error"])
        st.caption(f"Mode: {result.get('_mode')}")

        badge = {"ROUTINE": "🟢", "SOON": "🟠", "URGENT": "🔴"}.get(result.get("urgency"), "⚪")
        st.subheader(f"{badge} {result.get('report_type', 'Summary')}")
        st.write(result.get("overview", ""))
        st.markdown(f"**Urgency:** {result.get('urgency')} - {result.get('urgency_reason', '')}")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### Key findings")
            for x in result.get("key_findings", []):
                st.write(f"- {x}")
            st.markdown("### Diagnoses / impressions")
            for x in result.get("diagnoses_or_impressions", []):
                st.write(f"- {x}")
            st.markdown("### Medications")
            for m in result.get("medications", []):
                st.write(f"- {m.get('name')} {m.get('dose', '')} {m.get('instructions', '')}")
        with c2:
            st.markdown("### Abnormal results")
            if result.get("abnormal_results"):
                st.dataframe(result["abnormal_results"], use_container_width=True)
            else:
                st.write("None flagged.")
            st.markdown("### Follow-up")
            for x in result.get("follow_up_actions", []):
                st.write(f"- {x}")
            st.markdown("### Questions for your doctor")
            for x in result.get("questions_for_doctor", []):
                st.write(f"- {x}")

        labs = check_labs(clean)
        if labs:
            st.markdown("### Lab value check (rule-based)")
            st.dataframe([r.to_dict() for r in labs], use_container_width=True)

        st.download_button("Download summary (.md)", to_markdown(result), "summary.md")
    st.divider()
st.caption("⚠️ AI-generated content can contain errors. Always consult a qualified doctor.")
