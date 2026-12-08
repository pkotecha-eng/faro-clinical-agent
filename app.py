"""
FARO — Clinical Trial Intelligence for Patients
Patient-facing Streamlit web app
"""

import streamlit as st
from age import is_pediatric
from crew import run_faro
from datetime import date
import uuid
from db import log_session, update_session_report_generated, update_session_downloaded, update_session_feedback

if 'session_id' not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())


CONSENT_NOTICE = (
    "🔒 **Your information:** FARO saves what you enter here (condition, age, location, "
    "treatments and other medical details) to our database, and sends it to an AI provider "
    "(Anthropic) to write your report. Please do not include names or other details that identify you."
)
CONSENT_LABEL = "I agree to my information being saved and processed as described above."


def log_run(condition, patient_profile, patient_type, session_id):
    log_session(
        session_id=session_id,
        condition=condition,
        patient_profile=patient_profile,
        patient_type=patient_type
    )

def log_download(condition, session_id):
    update_session_downloaded(session_id)


st.set_page_config(
    page_title="FARO — Clinical Trial Intelligence",
    page_icon="🔦",
    layout="wide",
)

def _render_sidebar():
    with st.sidebar:
        st.markdown("### 🔦 FARO")
        st.caption("Clinical Trial Intelligence for Patients")
        st.divider()
        st.markdown("""
**What FARO does:**
- Searches ClinicalTrials.gov and ISRCTN for recruiting trials
- Reviews latest PubMed research
- Assesses your eligibility for each trial
- Generates a report to bring to your doctor

**Four AI agents work together:**
1. 🔍 Trial Scout — finds relevant trials
2. 📚 Literature Researcher — reviews evidence
3. ✅ Eligibility Specialist — assesses your fit
4. 🧭 Patient Navigator — writes your report
        """)
        st.divider()
        st.caption("⚠️ For informational purposes only. Always consult your healthcare team.")


def _render_input_form():
    st.markdown("## 🔦 FARO Clinical Trial Intelligence")
    st.caption("Enter your information below. FARO will search for trials and generate a personalized report.")

    with st.form("patient_form"):
        col1, col2 = st.columns(2)

        with col1:
            condition = st.text_input(
                "Medical condition or diagnosis *",
                placeholder="e.g. pediatric epilepsy, lung cancer, Type 2 diabetes",
            )
            age = st.text_input(
                "Age",
                placeholder="e.g. 8 years old, 45 years old",
            )
            location = st.text_input(
                "Location (optional)",
                placeholder="e.g. New York, California",
            )

        with col2:
            treatments_tried = st.text_area(
                "Treatments already tried",
                placeholder="e.g. levetiracetam, valproate — both failed to control seizures",
                height=100,
            )
            other_info = st.text_area(
                "Other relevant medical information",
                placeholder="e.g. genetic test results, other diagnoses, symptoms",
                height=100,
            )
            patient_type = st.radio(
                "Are you searching for a trial for yourself or a family member?",
                ["Real medical situation", "Testing the tool"],
                key="patient_type"
            )

        st.caption(CONSENT_NOTICE)
        consent = st.checkbox(CONSENT_LABEL, key="consent")

        submitted = st.form_submit_button(
            "🔦 Generate My Report",
            use_container_width=True,
            type="primary",
        )

    return submitted, consent, condition, age, location, treatments_tried, other_info


def _build_patient_profile(age, location, treatments_tried, other_info):
    parts = []
    if age:
        parts.append(f"Age: {age} (pediatric patient)" if is_pediatric(age) else f"Age: {age}")
    if location:
        parts.append(f"Location: {location}")
    if treatments_tried:
        parts.append(f"Treatments tried: {treatments_tried}")
    if other_info:
        parts.append(f"Additional information: {other_info}")
    return ". ".join(parts) if parts else "No additional profile information provided."


_render_sidebar()

submitted, consent, condition, age, location, treatments_tried, other_info = _render_input_form()

if submitted:
    # A new request replaces the old report, so a failed run can't leave it on screen.
    st.session_state.pop("report_result", None)
    st.session_state.pop("report_condition", None)

    if not condition:
        st.error("Please enter a medical condition to search for.")
    elif not consent:
        st.error("Please tick the consent box to generate a report. Nothing has been saved.")
    else:
        patient_profile = _build_patient_profile(age, location, treatments_tried, other_info)
        log_run(condition, patient_profile, st.session_state.patient_type, st.session_state.session_id)

        st.divider()
        st.markdown("### 🤖 FARO is working...")
        st.caption("Four AI agents are searching trials, reviewing research, and preparing your report. This takes 2-3 minutes.")

        with st.status("Generating your report...", expanded=True) as status:
            try:
                result = run_faro(
                    condition=condition,
                    patient_profile=patient_profile,
                    age=age,
                )

                # Inject date as subheading under the report title
                lines = result.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('# '):
                        lines.insert(i + 1, f"### {date.today().strftime('%B %d, %Y')}")
                        lines.insert(i + 2, "")
                        lines.insert(i + 3, "> ⚠️ **Educational Information Only** — This report is for informational purposes only and does not constitute medical advice. Always consult your child's healthcare provider before making any treatment decisions. Clinical trial eligibility must be verified directly with trial sites.")
                        break
                result = '\n'.join(lines)

                status.update(label="Report ready!", state="complete")
                update_session_report_generated(st.session_state.session_id)

                st.session_state.report_result = result
                st.session_state.report_condition = condition

            except Exception as e:
                status.update(label="Error occurred", state="error")
                st.error(f"Something went wrong: {e}. Please try again.")

# Outside if submitted — persists across rerenders triggered by download/feedback buttons
if 'report_result' in st.session_state:
    result = st.session_state.report_result
    condition = st.session_state.report_condition

    st.success("✅ Your report is ready!")
    st.caption("📍 Results sourced from ClinicalTrials.gov and ISRCTN (UK/European registry). Some regional or institutional trials may still not be listed.")
    st.divider()
    st.markdown(result)

    st.divider()
    if st.download_button(
        label="📄 Download Report as Text",
        data=result.encode('utf-8'),
        file_name=f"FARO_report_{condition.replace(' ', '_')}.txt",
        mime="text/plain",
        key="download_report",
    ):
        log_download(condition, st.session_state.session_id)

    st.divider()
    st.markdown("### Was this report helpful?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("👍 Yes, useful"):
            update_session_feedback(st.session_state.session_id, "positive")
            st.success("Thank you! Your feedback helps improve FARO.")
    with col2:
        if st.button("👎 Could be better"):
            update_session_feedback(st.session_state.session_id, "negative")
            st.info("We'd love to know how to improve. Email feedback to pkotecha@gmail.com")
