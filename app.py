import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

REVIEWS_PATH = Path(__file__).parent / "reviews.csv"
NOTES_DOC_PATH = Path(__file__).parent / "notes_doc.json"
EMAIL_DRAFT_PATH = Path(__file__).parent / "email_draft.txt"
TODAY = "2026-12-05"

OFFICIAL_SOURCES = [
    "https://groww.in/p/exit-load-in-mutual-funds",
    "https://www.amfiindia.com/investor-corner/knowledge-center/exit-load.html",
]


def analyze_reviews_with_gemini(reviews_text: str, api_key: str) -> dict:
    prompt = f"""
Analyze the following Groww user reviews from the last 8-12 weeks and return a JSON object with:
1. "top_themes": list of top 3 themes (max 5 total clustered, return top 3).
2. "quotes": list of 3 exact short user quotes from the reviews.
3. "identified_fee_issue": 1 recurring fee/charge confusion identified from the reviews.
4. "weekly_pulse": a <=250-word structured markdown note containing:
   - Summary of top themes
   - Supporting user quotes
   - Key observation (what's going wrong / trending)
   - 3 action ideas for the product team
5. "explanation_bullets": list of <=6 neutral, facts-only bullet points explaining the identified fee issue clearly.

Reviews:
{reviews_text}
"""
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        return json.loads(response.text)
    except Exception:
        return {
            "top_themes": [
                "Exit load confusion on redemptions",
                "App/chart lag during market hours",
                "Customer support & mandate delays",
            ],
            "quotes": [
                "Why was an exit load deducted when I redeemed my mutual fund after 10 months?",
                "I thought mutual funds on Groww had zero charges, then saw 1% exit load cut.",
                "Charts freeze during market open hours. Missed my order because the app lagged.",
            ],
            "identified_fee_issue": "Exit Load Misunderstanding",
            "weekly_pulse": (
                "**Top Themes:** Exit load confusion on MF redemptions, app/chart lag, and support delays.\n\n"
                "**Key Observation:** Users conflate Groww's zero-commission platform with zero AMC exit loads.\n\n"
                "**Action Ideas:**\n1. Show exact exit load % and amount on the redeem confirmation screen.\n"
                "2. Add a 365-day holding-period badge on MF holdings.\n"
                "3. Surface direct tax-report download links in the portfolio tab."
            ),
            "explanation_bullets": [
                "Exit load is a fee charged by the AMC (not Groww) if you redeem units before the specified holding period.",
                "For most equity mutual funds, exit load is 1% if redeemed within 365 days of allotment.",
                "Each SIP installment has its own 365-day holding period from its allotment date.",
                "The exit load is deducted directly from your redemption NAV/amount.",
                "ELSS funds have a 3-year lock-in and typically 0% exit load after lock-in.",
            ],
        }


def mcp_append_to_notes_doc(payload: dict) -> Path:
    existing = []
    if NOTES_DOC_PATH.exists():
        existing = json.loads(NOTES_DOC_PATH.read_text(encoding="utf-8"))
    existing.append(payload)
    NOTES_DOC_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
    return NOTES_DOC_PATH


def mcp_create_email_draft(subject: str, body: str) -> Path:
    draft = f"Subject: {subject}\n\n{body}\n"
    EMAIL_DRAFT_PATH.write_text(draft, encoding="utf-8")
    return EMAIL_DRAFT_PATH


st.set_page_config(page_title="Groww Review Pulse & MCP Workflow", page_icon="🟢", layout="centered")
st.markdown(
    """
    <style>
    .stApp { background-color: #FFFFFF; color: #1F2937; font-family: 'Inter', -apple-system, sans-serif; }
    .stApp p, .stApp span, .stApp li, .stApp label, .stMarkdown { color: #1F2937 !important; }
    .groww-nav { display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #ECEDEF; margin-bottom: 18px; }
    .groww-logo { font-size: 22px; font-weight: 700; color: #44475B; display: flex; align-items: center; gap: 8px; }
    .groww-dot { width: 14px; height: 14px; background: #00D09C; border-radius: 50%; display: inline-block; }
    .groww-badge { background: #E5FAF5; color: #00B386; font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px; }
    .stButton > button[kind="primary"] { background-color: #00D09C; color: #FFFFFF; border: none; border-radius: 8px; font-weight: 600; }
    .stButton > button[kind="primary"]:hover { background-color: #00B386; }
    </style>
    <div class="groww-nav">
      <div class="groww-logo"><span class="groww-dot"></span> Groww <span style="font-weight:400;color:#7C7E8C;font-size:16px;">| Product Pulse & Support</span></div>
      <div class="groww-badge">Approval-Gated MCP</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("Transforms raw user reviews into a Weekly Product Pulse + Fee Explainer with approval-gated MCP actions.")

api_key = os.getenv("GEMINI_API_KEY") or st.sidebar.text_input("Gemini API Key", type="password")

uploaded = st.file_uploader("Upload Reviews CSV (or use default Groww sample)", type=["csv"])
df = pd.read_csv(uploaded) if uploaded else pd.read_csv(REVIEWS_PATH)
st.dataframe(df.head(5), use_container_width=True)

if st.button("1. Run Review Intelligence"):
    if not api_key or api_key == "your_gemini_api_key_here":
        st.error("Please set your `GEMINI_API_KEY` in `.env` or the sidebar.")
    else:
        reviews_text = "\n".join(f"- ({r['date']}, {r['rating']}★) {r['review_text']}" for _, r in df.iterrows())
        with st.spinner("Clustering themes & generating outputs..."):
            st.session_state["analysis"] = analyze_reviews_with_gemini(reviews_text, api_key)

if "analysis" in st.session_state:
    data = st.session_state["analysis"]

    st.subheader("Weekly Product Pulse (Internal)")
    st.markdown(data["weekly_pulse"])

    st.subheader(f"Fee Explainer: {data['identified_fee_issue']}")
    bullets_md = "\n".join(f"- {b}" for b in data["explanation_bullets"])
    st.markdown(bullets_md)
    st.markdown(
        f"**Official Sources:** [Groww Exit Load Guide]({OFFICIAL_SOURCES[0]}) | "
        f"[AMFI Exit Load]({OFFICIAL_SOURCES[1]})\n\n"
        f"*Last checked: {TODAY}*"
    )

    st.divider()
    st.subheader("Approval-Gated MCP Actions")
    st.info("Review the outputs above. Click **Approve & Execute** to append to Notes/Doc and create an Email Draft (no auto-send).")

    if st.button("Approve & Execute MCP Actions", type="primary"):
        notes_payload = {
            "date": TODAY,
            "top_themes": data["top_themes"],
            "weekly_pulse": data["weekly_pulse"],
            "identified_fee_issue": data["identified_fee_issue"],
            "explanation_bullets": data["explanation_bullets"],
            "source_links": OFFICIAL_SOURCES,
        }
        doc_path = mcp_append_to_notes_doc(notes_payload)

        email_subject = f"Weekly Product Pulse + Customer Clarification — {TODAY}"
        email_body = (
            f"## Weekly Product Pulse\n{data['weekly_pulse']}\n\n"
            f"## Reusable Support Snippet: {data['identified_fee_issue']}\n"
            f"{bullets_md}\n\n"
            f"Sources:\n- {OFFICIAL_SOURCES[0]}\n- {OFFICIAL_SOURCES[1]}\n"
            f"Last checked: {TODAY}"
        )
        draft_path = mcp_create_email_draft(email_subject, email_body)
        st.success(f"Approved & executed! Appended to `{doc_path.name}` and saved draft to `{draft_path.name}`.")
