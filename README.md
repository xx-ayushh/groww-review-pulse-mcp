# Groww Review Intelligence & MCP Workflow

Transforms 8–12 weeks of public **Groww** user reviews into a structured **Weekly Product Pulse** and a **Facts-Only Fee Explainer**, with **approval-gated MCP actions** to log to Notes/Doc and create an Email Draft.

## Setup & Run
```bash
pip install -r requirements.txt
cp .env.example .env  # Add your GEMINI_API_KEY
streamlit run app.py
```

## Identified Fee Issue from Reviews
- **Exit Load Misunderstanding**: Users redeeming mutual fund units before 365 days are surprised by the 1%–2% exit load deduction because they expected "zero commission" on Groww to mean zero exit charges.

## Where MCP Approval Happens
- In `app.py`, after the Weekly Product Pulse and Fee Explainer are generated, execution pauses at the **"Approve & Execute MCP Actions"** button.
- Only after explicit user approval does the app call `mcp_append_to_notes_doc()` (writes structured JSON to `notes_doc.json`) and `mcp_create_email_draft()` (writes `email_draft.txt`, no auto-send).

## Official Source List (4 URLs)
1. https://groww.in/p/exit-load-in-mutual-funds
2. https://www.amfiindia.com/investor-corner/knowledge-center/exit-load.html
3. https://groww.in/help/mutual-funds/mf-orders/what-is-exit-load
4. https://www.sebi.gov.in/legal/circulars/oct-2018/total-expense-ratio-ter-and-performance-disclosure-for-mutual-funds_40797.html
