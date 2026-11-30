import re
from datetime import datetime, timezone
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Feedback Intelligence Agent v0.1",
    page_icon="🕵️",
    layout="centered",
)

# --- Fictional Preset Cases (BF-001 to BF-006) ---
PRESET_CASES = [
    {
        "case_id": "BF-001",
        "timestamp": "2026-11-01 14:22 UTC",
        "source": "Fictional Preset",
        "complaint": "My account was affected by a technical issue during my trading session at 14:22 UTC and caused a loss.",
        "evidence_tags": ["Cropped Screenshot", "Timestamp Provided"],
        "has_conflict": False,
        "review_status": "Pending",
        "reviewer_note": "",
    },
    {
        "case_id": "BF-002",
        "timestamp": "2026-11-02 09:15 UTC",
        "source": "Fictional Preset",
        "complaint": "I completed Phase 1 evaluation targets on Account #F-102 with zero rule breaches. Please confirm my completion badge.",
        "evidence_tags": ["Full Screenshot", "Platform Logs", "Account/Ticket ID", "Timestamp Provided"],
        "has_conflict": False,
        "review_status": "Pending",
        "reviewer_note": "",
    },
    {
        "case_id": "BF-003",
        "timestamp": "2026-11-02 16:40 UTC",
        "source": "Fictional Preset",
        "complaint": "I manually closed Trade Ticket #8841 at 16:00 UTC before the spike, but the system failed to register it. Attached log shows close submitted at 16:12 UTC.",
        "evidence_tags": ["Platform Logs", "Account/Ticket ID", "Timestamp Provided"],
        "has_conflict": True,
        "review_status": "Pending",
        "reviewer_note": "",
    },
    {
        "case_id": "BF-004",
        "timestamp": "2026-11-03 13:30 UTC",
        "source": "Fictional Preset",
        "complaint": "Complete price-feed freeze across major pairs during NY session open on Account #F-409, blocking order modification. Bridge latency alert recorded at 13:29 UTC.",
        "evidence_tags": ["Full Screenshot", "Account/Ticket ID", "Timestamp Provided", "Gateway Alert"],
        "has_conflict": False,
        "review_status": "Pending",
        "reviewer_note": "",
    },
    {
        "case_id": "BF-005",
        "timestamp": "2026-11-04 20:05 UTC",
        "source": "Fictional Preset",
        "complaint": "Something is wrong with my dashboard numbers since yesterday, please fix my account asap.",
        "evidence_tags": [],
        "has_conflict": False,
        "review_status": "Pending",
        "reviewer_note": "",
    },
    {
        "case_id": "BF-006",
        "timestamp": "2026-11-05 11:10 UTC",
        "source": "Fictional Preset",
        "complaint": "Evaluation Account #F-990 was flagged for a daily-loss breach during 22:00 UTC rollover maintenance while payout ticket #P-77 is pending review.",
        "evidence_tags": ["Full Screenshot", "Account/Ticket ID", "Timestamp Provided"],
        "has_conflict": False,
        "review_status": "Pending",
        "reviewer_note": "",
    },
]


def analyze_case(case: dict) -> dict:
    """Deterministic hybrid rules engine: AI/rules recommend, humans decide."""
    text = case["complaint"].lower()
    tags = case.get("evidence_tags", [])
    has_conflict = case.get("has_conflict", False)

    # 1. Classification
    if any(w in text for w in ["freeze", "latency", "glitch", "bug", "server", "technical", "slippage", "platform"]):
        category = "Technical"
    elif any(w in text for w in ["payout", "breach", "drawdown", "ticket", "close", "account", "loss", "withdraw"]):
        category = "Account-Related"
    elif any(w in text for w in ["phase", "badge", "certificate", "confirm", "kyc", "document"]):
        category = "Procedural / Documentation"
    elif len(text.split()) < 18 and not tags:
        category = "Ambiguous / Incomplete"
    else:
        category = "General Operations"

    # 2. Separate Claims vs. Verified Facts
    claims = [s.strip() for s in re.split(r"[.!?]+", case["complaint"]) if s.strip()]
    verified_facts = [f"Complaint logged at {case['timestamp']} ({case['source']})."]
    for tag in tags:
        verified_facts.append(f"Attached evidence present: {tag}.")

    # 3. Missing Information Detection
    missing = []
    if "Full Screenshot" not in tags:
        missing.append("Full uncropped screenshot (needed to verify UI state & account ID)")
    if "Platform Logs" not in tags:
        missing.append("Authoritative server/platform execution logs")
    if "Account/Ticket ID" not in tags and not re.search(r"#\w+", case["complaint"]):
        missing.append("Specific Account ID or Trade Ticket reference")
    if "Timestamp Provided" not in tags:
        missing.append("Exact UTC timestamp of the incident")

    # 4. Fictional SOP Checks
    sops = []
    if category == "Technical":
        sops.append("SOP-TECH-01: Correlate user timestamp with server/gateway logs.")
    if category == "Account-Related":
        sops.append("SOP-ACC-02: Verify order/breach timestamps against authoritative server trace.")
    if category == "Procedural / Documentation":
        sops.append("SOP-DOC-03 / SOP-PROC-04: Validate completion criteria against trade summary.")
    if has_conflict or "payout" in text or "breach" in text or "freeze" in text:
        sops.append("SOP-ESC-05: Flag for Senior Human Investigator review.")
    if not sops:
        sops.append("SOP-ESC-05: Request minimum required case details before investigator triage.")

    # 5. Priority & Escalation
    if "freeze" in text or "Gateway Alert" in tags:
        priority = "Critical"
        escalate = True
    elif has_conflict or ("breach" in text and "payout" in text):
        priority = "High"
        escalate = True
    elif category == "Ambiguous / Incomplete" or (len(tags) >= 3 and not missing):
        priority = "Low"
        escalate = False
    else:
        priority = "Medium"
        escalate = False

    # 6. Actionable Next Steps
    if missing:
        next_steps = "Hold automated action. Request missing items (" + "; ".join(missing[:2]) + ") before final ruling."
    elif escalate:
        next_steps = "Escalate immediately to Senior Risk/Tech Lead with attached evidence & SOP flags."
    else:
        next_steps = "Ready for Human Investigator sign-off and standard status update."

    return {
        "category": category,
        "claims": claims,
        "verified_facts": verified_facts,
        "missing": missing,
        "sops": sops,
        "priority": priority,
        "escalate": escalate,
        "next_steps": next_steps,
    }


# --- Session State Init ---
if "cases" not in st.session_state:
    st.session_state.cases = [c.copy() for c in PRESET_CASES]
if "audit_log" not in st.session_state:
    st.session_state.audit_log = []

# --- Header & Guardrail ---
st.title("🕵️ Feedback Intelligence Agent v0.1")
st.caption("AI-Assisted Operational Case Investigation · **Rule: AI Recommends, Humans Decide**")
st.info(
    "Independent portfolio prototype inspired by prop-firm operations. "
    "Uses fictional preset cases (BF-001 to BF-006) and fictional SOPs—or paste any public review below to test live."
)

# --- Live KPI Dashboard ---
analyses = {c["case_id"]: analyze_case(c) for c in st.session_state.cases}
total = len(st.session_state.cases)
pending = sum(1 for c in st.session_state.cases if c["review_status"] == "Pending")
high_crit = sum(1 for c in st.session_state.cases if analyses[c["case_id"]]["priority"] in ["High", "Critical"])
escalations = sum(1 for c in st.session_state.cases if analyses[c["case_id"]]["escalate"])

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Cases", total)
k2.metric("Pending Review", pending)
k3.metric("High / Critical", high_crit)
k4.metric("Escalations", escalations)

st.divider()

# --- Tabs: Investigate vs Wild Test vs Audit Log ---
tab1, tab2, tab3 = st.tabs(["📋 Case Workspace", "🌍 Live Wild Test", "📜 Audit & Overview"])

with tab1:
    case_ids = [f"{c['case_id']} ({c['review_status']})" for c in st.session_state.cases]
    selected_label = st.selectbox("Select a case to investigate:", case_ids)
    selected_idx = case_ids.index(selected_label)
    case = st.session_state.cases[selected_idx]
    report = analyses[case["case_id"]]

    st.subheader(f"Case {case['case_id']} — {report['category']}")
    b1, b2, b3 = st.columns(3)
    b1.markdown(f"**Priority:** `{report['priority']}`")
    b2.markdown(f"**Escalate:** `{'YES 🚨' if report['escalate'] else 'No'}`")
    b3.markdown(f"**Status:** `{case['review_status']}`")

    st.markdown("**Original Complaint:**")
    st.warning(case["complaint"])

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown("**Unverified User Claims:**")
        for cl in report["claims"]:
            st.write(f"- {cl}")
        st.markdown("**Missing Information:**")
        if report["missing"]:
            for m in report["missing"]:
                st.write(f"- ⚠️ {m}")
        else:
            st.write("- ✅ None detected")

    with col_r:
        st.markdown("**Verified Facts / Evidence:**")
        for vf in report["verified_facts"]:
            st.write(f"- ✅ {vf}")
        st.markdown("**Fictional SOP Checks:**")
        for sop in report["sops"]:
            st.write(f"- 📜 {sop}")

    st.success(f"**Recommended Next Step:** {report['next_steps']}")

    # Human-in-the-Loop Decision Controls
    st.markdown("### ⚖️ Human Investigator Decision")
    note = st.text_input("Reviewer Comment:", value=case["reviewer_note"], key=f"note_{case['case_id']}")
    d1, d2, d3 = st.columns(3)
    for col, action in zip([d1, d2, d3], ["Approved", "Edited", "Rejected"]):
        if col.button(action, key=f"btn_{action}_{case['case_id']}", use_container_width=True):
            st.session_state.cases[selected_idx]["review_status"] = action
            st.session_state.cases[selected_idx]["reviewer_note"] = note
            st.session_state.audit_log.append({
                "Time (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                "Case ID": case["case_id"],
                "Decision": action,
                "Reviewer Note": note or "—",
            })
            st.rerun()

with tab2:
    st.subheader("🌍 Test in the Wild (Paste Any Real Review or Complaint)")
    st.caption("Paste a public Trustpilot review, Reddit post, or Discord message to see instant claim-vs-fact triage.")
    with st.form("wild_case_form"):
        wild_source = st.text_input("Source (e.g., Trustpilot, Discord, Reddit):", value="Public Review")
        wild_text = st.text_area("Paste complaint or feedback text here:", height=120)
        wild_tags = st.multiselect(
            "What evidence is actually attached?",
            ["Full Screenshot", "Cropped Screenshot", "Platform Logs", "Account/Ticket ID", "Timestamp Provided"],
        )
        wild_conflict = st.checkbox("Contains conflicting dates/claims?")
        submitted = st.form_submit_button("Analyze & Add to Queue 🚀")

        if submitted and wild_text.strip():
            new_id = f"WILD-{len(st.session_state.cases) + 1:03d}"
            st.session_state.cases.insert(0, {
                "case_id": new_id,
                "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "source": wild_source,
                "complaint": wild_text.strip(),
                "evidence_tags": wild_tags,
                "has_conflict": wild_conflict,
                "review_status": "Pending",
                "reviewer_note": "",
            })
            st.success(f"Added {new_id}! Switch to 'Case Workspace' tab to inspect & review it.")
        elif submitted:
            st.error("Please paste some complaint text first.")

with tab3:
    st.subheader("📊 Queue Overview")
    overview_df = pd.DataFrame([
        {
            "Case ID": c["case_id"],
            "Source": c["source"],
            "Category": analyses[c["case_id"]]["category"],
            "Priority": analyses[c["case_id"]]["priority"],
            "Escalate": "Yes" if analyses[c["case_id"]]["escalate"] else "No",
            "Review Status": c["review_status"],
        }
        for c in st.session_state.cases
    ])
    st.dataframe(overview_df, use_container_width=True, hide_index=True)

    st.subheader("📜 Human Review Audit Log")
    if st.session_state.audit_log:
        st.dataframe(pd.DataFrame(st.session_state.audit_log), use_container_width=True, hide_index=True)
    else:
        st.caption("No human review decisions logged yet. Approve, Edit, or Reject a case in the Case Workspace tab.")
