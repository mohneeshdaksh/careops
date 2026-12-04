import httpx
import streamlit as st

API_URL = "http://localhost:8000"

st.set_page_config(page_title="CareOps Review Queue", page_icon="🩺", layout="wide")
st.title("CareOps: Doctor Review Queue")
st.caption("Synthetic data only. Rules set the priority, AI drafts the note, the doctor decides.")

if "message" in st.session_state:
    st.success(st.session_state.pop("message"))

try:
    response = httpx.get(f"{API_URL}/reviews/pending", timeout=15)
    response.raise_for_status()
except httpx.HTTPError:
    st.error("Could not load the queue. Check that the API and worker are running.")
    st.stop()

items = sorted(response.json(), key=lambda item: item["status"]["priority"] != "urgent")
pending = {item["patient_id"]: item["status"] for item in items}

st.sidebar.metric("Waiting for review", len(pending))
st.sidebar.button("Refresh")

if not pending:
    st.info("No cycles are waiting for review.")
    st.stop()

patient_id = st.sidebar.radio(
    "Patients",
    list(pending),
    format_func=lambda p: f"🔴 {p}" if pending[p]["red_flags"] else p,
)
status = pending[patient_id]

st.header(patient_id)
if status["priority"] == "urgent":
    st.badge("Urgent", color="red")
else:
    st.badge("Routine", color="green")
for flag in status["red_flags"]:
    st.error(f"Red flag: {flag}")

left, right = st.columns(2)
with left:
    st.subheader("Lab results")
    st.dataframe(status["labs"], hide_index=True, column_config={"test_name": "Test", "value": "Value", "unit": "Unit"})
with right:
    st.subheader("AI triage note")
    if status["triage_note"]:
        st.write(status["triage_note"])
        st.caption("May not include labs that arrived after it was written.")
    else:
        st.warning("AI triage note unavailable. Please review the labs directly.")
    if status["summary"]:
        with st.expander("Lab summary"):
            st.write(status["summary"]["summary"])

with st.form(f"review-{patient_id}", enter_to_submit=False):
    st.subheader("Your decision")
    reviewer = st.text_input("Reviewer")
    note = st.text_area("Note (required to approve a flagged cycle)")
    approve = st.form_submit_button("Approve", type="primary")
    reject = st.form_submit_button("Reject")

if approve or reject:
    if not reviewer.strip():
        st.error("Enter the reviewer's name.")
        st.stop()
    decision = "approve" if approve else "reject"
    try:
        result = httpx.post(
            f"{API_URL}/cycles/{patient_id}/review",
            json={"decision": decision, "reviewer": reviewer, "note": note},
            timeout=15,
        )
    except httpx.HTTPError:
        st.error("No response from the API. Refresh to check whether the review was saved.")
        st.stop()
    if result.status_code == 200:
        st.session_state["message"] = f"{patient_id}: {'approved' if approve else 'rejected'}."
        st.rerun()
    else:
        st.error(result.json()["detail"] if result.status_code == 409 else "The review could not be saved.")