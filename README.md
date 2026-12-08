# 🔦 FARO — Clinical Trial Intelligence for Patients

FARO is a multi-agent AI system that helps patients and caregivers find and understand clinical trials. Enter a diagnosis, age, location, and treatment history — four specialized AI agents search live medical databases and generate a personalized report you can bring to your doctor.

## What it does

FARO uses four specialized CrewAI agents working in sequence:

1. **🔍 Trial Scout** — searches ClinicalTrials.gov and ISRCTN registry for recruiting trials matching the condition
2. **📚 Literature Researcher** — searches PubMed for the latest peer-reviewed evidence
3. **✅ Eligibility Specialist** — assesses whether the patient likely qualifies for each trial
4. **🧭 Patient Navigator** — synthesizes everything into a plain-language report

## What the report includes

- Plain-language summary of what the findings mean (no medical jargon)
- Latest research findings from PubMed
- Matched trials ranked by eligibility fit with trial IDs (NCT or ISRCTN), primary outcomes, and links
- Per-trial eligibility assessment with reasoning
- Questions to ask your doctor
- Concrete next steps
- Important disclaimer


## Tech stack

- Claude Sonnet 5.5 and Haiku 5.5 via Anthropic API (model IDs in `llm_config.py`)
- CrewAI 1.14.2 — role-based multi-agent orchestration
- PubMed API (NCBI E-utilities) — no key required
- ClinicalTrials.gov API v2 — no key required
- ISRCTN Registry API — UK/European clinical trials, no key required
- Python + Streamlit

## Setup

```bash
git clone https://github.com/pkotecha-eng/faro-clinical-agent
cd faro-clinical-agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Add your Anthropic API key to `.env`:
ANTHROPIC_API_KEY=your_key_here

Run:
```bash
streamlit run app.py
```

## Note

Results sourced from ClinicalTrials.gov and ISRCTN (UK/European registry). Some regional or institutional trials may still not be listed. For informational purposes only. Always consult your healthcare team before making any medical decisions. Trial eligibility must be confirmed with the trial site.

## Built by

Pooja Kotecha · [dinq.me/pkotecha-eng](https://dinq.me/pkotecha-eng)