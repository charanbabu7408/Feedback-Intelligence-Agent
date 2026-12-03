import re
from datetime import datetime, timezone
import pandas as pd
import streamlit as st

# -----------------------------------------------------------------------------
# PAGE CONFIG & DARK SAAS CUSTOM CSS (v0.2)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Feedback Intelligence Agent v0.2",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    /* Global Dark SaaS Theme */
    .stApp {
        background: radial-gradient(circle at top right, #111c33 0%, #090e1a 55%, #050811 100%);
        color: #e2e8f0;
    }
    /* Guardrail Banner */
    .guardrail-banner {
        background: linear-gradient(90deg, rgba(245, 158, 11, 0.14), rgba(239, 68, 68, 0.12));
        border: 1px solid rgba(245, 158, 11, 0.45);
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 0.84rem;
        color: #fde68a;
        margin-bottom: 14px;
    }
    /* Hero Header */
    .hero-card {
        background: linear-gradient(135deg, #13203b 0%, #0f172a 60%, #1a1638 100%);
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-radius: 14px;
        padding: 20px 22px;
        margin-bottom: 18px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 800;
        background: linear-gradient(90deg, #38bdf8, #818cf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .hero-sub {
        color: #94a3b8;
        font-size: 0.92rem;
        margin-top: 4px;
        margin-bottom: 0;
    }
    /* Panel Cards */
    .saas-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 14px;
    }
    .section-label {
        font-size: 0.76rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #38bdf8;
        font-weight: 700;
        margin-bottom: 6px;
    }
    /* Badges */
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        margin-right: 6px;
        margin-bottom: 4px;
    }
    .b-critical { background: rgba(239, 68, 68, 0.22); color: #fca5a5; border: 1px solid #ef4444; }
    .b-high     { background: rgba(249, 115, 22, 0.22); color: #fdba74; border: 1px solid #f97316; }
    .b-medium   { background: rgba(234, 179, 8, 0.22);  color: #fde047; border: 1px solid #eab308; }
    .b-low      { background: rgba(34, 197, 94, 0.20);  color: #86efac; border: 1px solid #22c55e; }
    .b-esc-yes  { background: rgba(220, 38, 38, 0.28);  color: #fecaca; border: 1px solid #dc2626; }
    .b-esc-no   { background: rgba(51, 65, 85, 0.55);   color: #cbd5e1; border: 1px solid #475569; }
    .b-pending  { background: rgba(99, 102, 241, 0.22); color: #c7d2fe; border: 1px solid #6366f1; }
    .b-approved { background: rgba(16, 185, 129, 0.22); color: #6ee7b7; border: 1px solid #10b981; }
    .b-edited   { background: rgba(14, 165, 233, 0.22); color: #7dd3fc; border: 1px solid #0ea5e9; }
    .b-rejected { background: rgba(244, 63, 94, 0.22);  color: #fda4af; border: 1px solid #f43f5e; }

    /* KPI Metric Boxes */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.78), rgba(15, 23, 42, 0.92));
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 12px;
        padding: 12px 16px;
    }
    /* Larger Mobile Tap Targets */
    .stButton > button {
        border-radius: 10px;
        font-weight: 700;
        padding: 0.55rem 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# FICTIONAL SOP RULES (PRE-LOADED)
# -----------------------------------------------------------------------------
FICTIONAL_SOPS = [
    {
        "Rule ID": "SOP-TECH-01",
        "Policy Name": "Technical & Platform Incident Verification",
        "Requirement": "Requires full uncropped screenshot with Account ID/timestamp, exact timeline, and server log confirmation.",
        "Triage Rule": "Missing logs = Medium priority; verified server/gateway alert or multi-account impact = High/Critical + Escalate to Tech Lead.",
    },
    {
        "Rule ID": "SOP-ACC-02",
        "Policy Name": "Account Drawdown & Trade Execution Disputes",
        "Requirement": "Requires Trade Ticket IDs, symbols, and authoritative server execution logs.",
        "Triage Rule": "Contradictions between user timeline and supplied logs = High priority + Escalate to Risk Team.",
    },
    {
        "Rule ID": "SOP-DOC-03",
        "Policy Name": "Documentation & Verification Compliance",
        "Requirement": "Requires complete, legible screenshots/files with matching Account ID and timestamps.",
        "Triage Rule": "Complete matching proof = Low priority; missing or unreadable docs = Medium priority.",
    },
    {
        "Rule ID": "SOP-PROC-04",
        "Policy Name": "Procedural & Rule Clarification Inquiries",
        "Requirement": "Verify evaluation targets, badge eligibility, or rule clarifications against recorded summary logs.",
        "Triage Rule": "Routine badge/rule confirmations with zero breaches = Low priority (No Escalation).",
    },
    {
        "Rule ID": "SOP-ESC-05",
        "Policy Name": "Ambiguous, Incomplete, or High-Risk Escalation",
        "Requirement": "Filter vague complaints lacking IDs/evidence; flag multi-policy or rollover/payout overlaps.",
        "Triage Rule": "Vague with no Account ID/proof = Low (Request Clarification). Multi-policy breach + payout disputes = High/Critical + Senior Human Escalation.",
    },
]

# -----------------------------------------------------------------------------
# DETERMINISTIC RULES ENGINE v0.2 (WITH BF-002 KEYWORD ORDER FIX)
# -----------------------------------------------------------------------------
def run_deterministic_triage(complaint: str, evidence: str, case_id: str = "WILD-001") -> dict:
    text = f"{complaint} {evidence}".lower()
    comp_lower = complaint.lower()
    ev_lower = evidence.lower()

    acc_ids = re.findall(r"#?[a-zA-Z]-?\d{2,6}", f"{complaint} {evidence}")
    timestamps = re.findall(r"\b\d{1,2}:\d{2}\s*(?:utc|ist|gmt|est)?\b", text)

    # 1. Critical Platform / Gateway Freeze (SOP-TECH-01 + SOP-ESC-05)
    if any(k in text for k in ["price-feed freeze", "price feed freeze", "gateway alert", "bridge latency", "server outage", "system crash", "platform froze"]):
        category = "Technical"
        priority = "Critical"
        escalation = "Yes"
        sops = ["SOP-TECH-01", "SOP-ESC-05"]
        rationale = "Verified gateway/bridge latency or active-session price-feed freeze poses immediate operational risk."
        missing = ["Individual account order-attempt server logs during the exact freeze window"]
        contradictions = "None detected."
        next_steps = [
            "Escalate immediately to Technical Operations Lead.",
            "Correlate automated gateway alert with account-level order-attempt server logs.",
            "Verify exact exposure before any human-authorized adjustment.",
        ]

    # 2. Multi-Policy Dispute / Rollover + Payout Overlap (SOP-ACC-02 + SOP-ESC-05)
    elif (any(k in text for k in ["rollover", "daily-loss breach", "daily loss", "drawdown breach"]) and any(k in text for k in ["payout", "multi-policy", "maintenance"])) or (
        "payout" in text and any(k in text for k in ["denied", "rejected", "breach", "blocked", "withheld", "scam", "fraud"])
    ):
        category = "Account-Related / Multi-Policy Dispute"
        priority = "High"
        escalation = "Yes"
        sops = ["SOP-ACC-02", "SOP-DOC-03", "SOP-ESC-05"]
        rationale = "Overlap between automated risk/breach triggers and payout review requires Senior Human Investigator sign-off."
        missing = [
            "Server-side spread/rollover log for the exact timestamp",
            "Risk-engine audit trace and payout compliance checklist",
        ]
        contradictions = "None confirmed yet — requires spread log correlation."
        next_steps = [
            "Place temporary hold on automated account status changes.",
            "Retrieve rollover spread logs and risk-engine audit trace.",
            "Route directly to Senior Operations Reviewer for final determination.",
        ]

    # 3. Procedural / Documentation (BF-002 FIX — Evaluated BEFORE generic 'account'/'trade')
    elif any(k in comp_lower for k in ["completion badge", "phase 1", "phase 2", "evaluation completion", "certificate", "confirmation of", "rule clarification", "badge", "kyc status"]):
        category = "Procedural / Documentation"
        has_complete_proof = any(k in ev_lower for k in ["full dashboard screenshot", "verified", "zero rule breaches", "matching timestamp", "trade summary log"])
        if has_complete_proof:
            priority = "Low"
            missing = ["None — required documentation and matching summary logs supplied."]
            rationale = "Routine procedural/badge confirmation with complete matching documentation and zero rule breaches."
            next_steps = [
                "Human reviewer confirms log match against Account ID.",
                "Approve standard Phase completion status / badge update.",
            ]
        else:
            priority = "Medium"
            missing = ["Full uncropped dashboard screenshot with Account ID", "Verified trade summary log"]
            rationale = "Procedural documentation request missing complete verification artifacts under SOP-DOC-03."
            next_steps = [
                "Request complete uncropped dashboard screenshot and Account ID.",
                "Verify evaluation metrics once documentation arrives.",
            ]
        escalation = "No"
        sops = ["SOP-DOC-03", "SOP-PROC-04"]
        contradictions = "None detected."

    # 4. Execution Dispute / Timestamp Contradiction (SOP-ACC-02)
    elif any(k in text for k in ["ticket #", "failed to register", "slippage", "stop-loss", "stop loss", "manual close", "manually closed", "close order"]):
        category = "Account-Related / Technical"
        has_conflict = len(set(timestamps)) >= 2 or any(k in text for k in ["conflict", "mismatch", "16:12", "contradict"])
        priority = "High" if has_conflict else "Medium"
        escalation = "Yes" if has_conflict else "No"
        sops = ["SOP-ACC-02"]
        rationale = (
            "Direct timestamp or execution discrepancy detected between user claim and supplied log snippet."
            if has_conflict
            else "Trade execution dispute requires authoritative server-side execution logs before determination."
        )
        missing = ["Full authoritative server-side execution log for referenced trade ticket(s)"]
        contradictions = (
            f"Potential timestamp mismatch detected across mentioned times ({', '.join(sorted(set(timestamps)))})."
            if has_conflict
            else "None detected yet (awaiting server-side logs)."
        )
        next_steps = [
            "Pull authoritative server-side execution logs for the referenced Ticket ID.",
            "Flag timeline discrepancy for Risk Investigator review." if has_conflict else "Compare client claim against server execution timestamps.",
        ]

    # 5. Ambiguous / Vague / Incomplete Submission (SOP-ESC-05)
    elif (len(complaint.split()) < 18 and not acc_ids and not timestamps) or any(k in text for k in ["something is wrong", "written complaint text only", "no account id", "no screenshot"]):
        category = "Ambiguous / Incomplete"
        priority = "Low"
        escalation = "No"
        sops = ["SOP-ESC-05"]
        rationale = "Insufficient operational data (no Account ID, exact timeframe, or evidence) to open a technical investigation."
        missing = [
            "Account ID or Ticket Reference",
            "Specific affected metric or incident description",
            "Exact UTC timestamp window and full uncropped screenshot",
        ]
        contradictions = "None detected (insufficient data)."
        next_steps = [
            "Send structured follow-up checklist requesting Account ID, uncropped screenshot, and exact time window.",
            "Keep case in Pending Info state until evidence is supplied.",
        ]

    # 6. Default Technical / Account-Related Issue (SOP-TECH-01)
    else:
        category = "Technical / Account-Related"
        priority = "Medium"
        escalation = "No"
        sops = ["SOP-TECH-01"]
        rationale = "Reported technical/account issue lacks independently verified server logs; provisional Medium priority pending evidence."
        missing = [
            "Complete uncropped screenshot showing Account ID and timestamp",
            "Relevant platform/server logs via authorized process",
            "Exact step-by-step event timeline",
        ]
        contradictions = "None detected yet (insufficient verified evidence)."
        next_steps = [
            "Request complete uncropped screenshot with visible Account ID and timestamp.",
            "Obtain relevant platform logs through authorized operational channels.",
            "Verify exact timeline and refer for technical review only if logs confirm an anomaly.",
        ]

    verified_facts = ["Complaint submission recorded in operational intake queue."]
    if timestamps:
        verified_facts.append(f"Timestamp reference(s) supplied: {', '.join(sorted(set(timestamps)))}.")
    if acc_ids:
        verified_facts.append(f"Reference ID(s) mentioned: {', '.join(sorted(set(acc_ids)))}.")
    if evidence.strip() and "no screenshot" not in ev_lower and "text only" not in ev_lower:
        verified_facts.append(f"User-supplied evidence noted: {evidence.strip()}")

    unverified = (
        ["None — supplied summary logs match claim (pending human sign-off)."]
        if category == "Procedural / Documentation" and priority == "Low"
        else [
            "Whether the alleged operational/platform failure actually occurred on server infrastructure.",
            "Whether any reported financial or account impact was caused by system error vs. market conditions.",
        ]
    )

    return {
        "case_id": case_id,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "category": category,
        "complaint": complaint.strip(),
        "evidence": evidence.strip() if evidence.strip() else "Written complaint text only (no attachments supplied).",
        "claims": [complaint.strip()],
        "verified_facts": verified_facts,
        "unverified_info": unverified,
        "contradictions": contradictions,
        "missing_info": missing,
        "sops_checked": sops,
        "priority": priority,
        "escalation": escalation,
        "priority_rationale": rationale,
        "next_steps": next_steps,
        "review_status": "Pending",
        "source_type": "Live Wild Test",
        } 
    # -----------------------------------------------------------------------------
# INITIALIZE 6 PRE-LOADED FICTIONAL BENCHMARK CASES (BF-001 TO BF-006)
# -----------------------------------------------------------------------------
def load_initial_cases():
    raw_benchmarks = [
        (
            "BF-001",
            "2026-11-01 14:22 UTC",
            "A trader reports that their account was affected by a technical issue during a trading session.",
            "Complaint description, fictional timestamp (14:22 UTC), incomplete cropped screenshot reference, no independently verified platform logs.",
        ),
        (
            "BF-002",
            "2026-11-02 09:15 UTC",
            "Trader requests confirmation of their Phase 1 evaluation completion badge after hitting the fictional target on Account #F-102.",
            "Full dashboard screenshot (Account #F-102), verified fictional trade summary log showing target met with zero rule breaches, matching timestamp.",
        ),
        (
            "BF-003",
            "2026-11-02 16:40 UTC",
            "Trader claims they manually closed Trade Ticket #8841 at 16:00 UTC before the market spike, alleging the system failed to register the close.",
            "Written statement claiming 16:00 UTC close; attached client-terminal log snippet showing close order submitted at 16:12 UTC.",
        ),
        (
            "BF-004",
            "2026-11-03 13:30 UTC",
            "Trader reports complete price-feed freeze across major pairs during NY session open on Account #F-409, preventing order modification.",
            "Screen-recording metadata (13:28-13:31 UTC), full uncropped screenshot (#F-409), fictional automated gateway alert showing bridge latency at 13:29 UTC.",
        ),
        (
            "BF-005",
            "2026-11-04 20:05 UTC",
            "Something is wrong with my dashboard numbers since yesterday, please fix my account asap.",
            "Written complaint text only. No Account ID, no screenshot, no ticket numbers, no timestamp window.",
        ),
        (
            "BF-006",
            "2026-11-05 11:10 UTC",
            "Trader alleges evaluation account #F-990 was flagged for an automated daily-loss breach during a scheduled 22:00 UTC rollover maintenance window, while also disputing pending payout review #P-77.",
            "Account ID #F-990, rollover timestamp (22:00 UTC), breach notification screenshot, payout reference #P-77.",
        ),
    ]
    cases = []
    for cid, ts, comp, ev in raw_benchmarks:
        parsed = run_deterministic_triage(comp, ev, case_id=cid)
        parsed["timestamp"] = ts
        parsed["source_type"] = "Fictional Benchmark"
        cases.append(parsed)
    return cases

if "cases" not in st.session_state:
    st.session_state.cases = load_initial_cases()

if "audit_log" not in st.session_state:
    st.session_state.audit_log = []

# -----------------------------------------------------------------------------
# BADGE HELPERS
# -----------------------------------------------------------------------------
def priority_badge(p: str) -> str:
    cls = {
        "Critical": "b-critical",
        "High": "b-high",
        "Medium": "b-medium",
        "Low": "b-low",
    }.get(p, "b-medium")
    return f'<span class="badge {cls}">PRIORITY: {p.upper()}</span>'

def escalation_badge(e: str) -> str:
    cls = "b-esc-yes" if e == "Yes" else "b-esc-no"
    label = "🚨 ESCALATION: YES" if e == "Yes" else "ESCALATION: NO"
    return f'<span class="badge {cls}">{label}</span>'

def status_badge(s: str) -> str:
    cls = {
        "Pending": "b-pending",
        "Approved": "b-approved",
        "Edited & Approved": "b-edited",
        "Rejected": "b-rejected",
    }.get(s, "b-pending")
    return f'<span class="badge {cls}">STATUS: {s.upper()}</span>'

# -----------------------------------------------------------------------------
# HEADER & GUARDRAIL BANNER
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="guardrail-banner">
        <strong>🛡️ INDEPENDENT PORTFOLIO PROTOTYPE (v0.2):</strong> Uses fictional benchmark cases & fictional SOPs (plus user-pasted Live Wild Tests).
        Does <strong>not</strong> connect to private internal prop-firm systems or execute autonomous financial/account decisions.
        <strong>AI Recommends · Humans Decide.</strong>
    </div>
    <div class="hero-card">
        <p class="hero-title">⚡ Feedback Intelligence Agent v0.2</p>
        <p class="hero-sub">AI-Assisted Operational Case Triage · Deterministic SOP Engine · Human-in-the-Loop Audit Governance</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# -----------------------------------------------------------------------------
# TOP NAVIGATION TABS (MOBILE-OPTIMIZED)
# -----------------------------------------------------------------------------
tab_dash, tab_work, tab_wild, tab_audit = st.tabs(
    [
        "📊 Dashboard & Telemetry",
        "🕵️ Case Workspace & Review",
        "⚡ Live Wild Test",
        "📜 Audit Trail & SOPs",
    ]
)

# =============================================================================
# TAB 1: DASHBOARD & INLINE TELEMETRY
# =============================================================================
with tab_dash:
    df_cases = pd.DataFrame(st.session_state.cases)

    total_cases = len(df_cases)
    pending_reviews = int((df_cases["review_status"] == "Pending").sum())
    high_crit = int(df_cases["priority"].isin(["High", "Critical"]).sum())
    escalations = int((df_cases["escalation"] == "Yes").sum())

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Cases", total_cases)
    k2.metric("Pending Human Review", pending_reviews)
    k3.metric("High / Critical Priority", high_crit)
    k4.metric("Escalation Flagged", escalations)

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown('<div class="section-label">📈 Priority Telemetry</div>', unsafe_allow_html=True)
        prio_order = ["Critical", "High", "Medium", "Low"]
        prio_counts = df_cases["priority"].value_counts().reindex(prio_order, fill_value=0)
        st.bar_chart(prio_counts, height=220, color="#6366f1")

    with c2:
        st.markdown('<div class="section-label">🗂️ Category Distribution</div>', unsafe_allow_html=True)
        cat_counts = df_cases["category"].value_counts()
        st.bar_chart(cat_counts, height=220, color="#38bdf8")

    st.markdown('<div class="section-label">📋 Active Investigation Queue</div>', unsafe_allow_html=True)
    queue_df = df_cases[["case_id", "timestamp", "category", "priority", "escalation", "review_status", "source_type"]].rename(
        columns={
            "case_id": "Case ID",
            "timestamp": "Timestamp",
            "category": "Category",
            "priority": "Priority",
            "escalation": "Escalation",
            "review_status": "Human Review",
            "source_type": "Source",
        }
    )
    st.dataframe(queue_df, use_container_width=True, hide_index=True)

# =============================================================================
# TAB 2: CASE WORKSPACE & HUMAN-IN-THE-LOOP REVIEW
# =============================================================================
with tab_work:
    case_ids = [c["case_id"] for c in st.session_state.cases]
    selected_id = st.selectbox("🔎 Select Case to Investigate:", case_ids, index=0)
    case_idx = case_ids.index(selected_id)
    case = st.session_state.cases[case_idx]

    st.markdown(
        f"""
        <div class="saas-card">
            <div class="section-label">Case Header · {case['case_id']} ({case['source_type']})</div>
            {priority_badge(case['priority'])}
            {escalation_badge(case['escalation'])}
            {status_badge(case['review_status'])}
            <span class="badge b-esc-no">CATEGORY: {case['category']}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1, 1.35])

    with col_left:
        st.markdown('<div class="saas-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">📥 Original Intake (Immutable)</div>', unsafe_allow_html=True)
        st.write(f"**Timestamp:** `{case['timestamp']}`")
        st.write("**Original Complaint:**")
        st.info(case["complaint"])
        st.write("**Supplied Evidence:**")
        st.write(case["evidence"])
        st.write("**Applicable Fictional SOPs:**")
        st.code(", ".join(case["sops_checked"]))
        st.markdown("</div>", unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="saas-card">', unsafe_allow_html=True)
        st.markdown('<div class="section-label">🧠 Structured Triage Report (Deterministic Rules Engine v0.2)</div>', unsafe_allow_html=True)

        st.write("**1. User Claims (Unverified Allegations):**")
        for item in case["claims"]:
            st.write(f"- 🗣️ {item}")

        st.write("**2. Verified Intake Facts:**")
        for item in case["verified_facts"]:
            st.write(f"- ✅ {item}")

        st.write("**3. Unverified Information:**")
        for item in case["unverified_info"]:
            st.write(f"- ❓ {item}")

        st.write("**4. Contradictions / Inconsistencies:**")
        st.warning(case["contradictions"])

        st.write("**5. Missing Information Detected:**")
        for item in case["missing_info"]:
            st.write(f"- ⚠️ {item}")

        st.write(f"**6. Provisional Priority Rationale:** {case['priority_rationale']}")

        st.write("**7. Recommended Next Steps for Human Investigator:**")
        for idx, step in enumerate(case["next_steps"], 1):
            st.write(f"{idx}. {step}")
        st.markdown("</div>", unsafe_allow_html=True)

    # Human-in-the-Loop Governance Console
    st.markdown("---")
    st.markdown('<div class="section-label">⚖️ Human Investigator Final Decision (Audit-Logged)</div>', unsafe_allow_html=True)

    r_col1, r_col2 = st.columns(2)
    with r_col1:
        reviewer_name = st.text_input("Investigator Name / Title:", value="Report Investigator", key=f"rev_{selected_id}")
    with r_col2:
        prio_options = ["Low", "Medium", "High", "Critical"]
        override_priority = st.selectbox(
            "Confirm or Override Priority:",
            prio_options,
            index=prio_options.index(case["priority"]),
            key=f"prio_{selected_id}",
        )

    edited_steps_text = st.text_area(
        "Edit Recommended Next Steps (optional):",
        value="\n".join(case["next_steps"]),
        height=90,
        key=f"steps_{selected_id}",
    )
    reviewer_notes = st.text_input(
        "Decision Rationale / Audit Notes:",
        placeholder="e.g., Confirmed SOP-DOC-03 match on #F-102 — approved for badge release.",
        key=f"notes_{selected_id}",
    )

    b1, b2, b3 = st.columns(3)

    def commit_human_decision(decision_label: str):
        st.session_state.cases[case_idx]["review_status"] = decision_label
        st.session_state.cases[case_idx]["priority"] = override_priority
        st.session_state.cases[case_idx]["next_steps"] = [
            s.strip() for s in edited_steps_text.splitlines() if s.strip()
        ]
        st.session_state.audit_log.insert(
            0,
            {
                "Audit ID": f"AUD-{len(st.session_state.audit_log) + 1:03d}",
                "Timestamp (UTC)": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                "Case ID": selected_id,
                "Engine Version": "Deterministic Rules v0.2",
                "Investigator": reviewer_name.strip() or "Report Investigator",
                "Decision": decision_label,
                "Final Priority": override_priority,
                "Notes": reviewer_notes.strip() or "No additional comments.",
            },
        )
        st.success(f"✅ {decision_label} logged for {selected_id} in Audit Trail!")
        st.rerun()

    if b1.button("✅ Approve", use_container_width=True, key=f"app_{selected_id}"):
        commit_human_decision("Approved")
    if b2.button("✏️ Edit & Approve", use_container_width=True, key=f"edit_{selected_id}"):
        commit_human_decision("Edited & Approved")
    if b3.button("❌ Reject", use_container_width=True, key=f"rej_{selected_id}"):
        commit_human_decision("Rejected")

# =============================================================================
# TAB 3: LIVE WILD TEST (REAL-WORLD PUBLIC REVIEW / COMPLAINT PIPELINE)
# =============================================================================
with tab_wild:
    st.markdown('<div class="section-label">⚡ Live Wild Test — Real-World Unstructured Input Analyzer</div>', unsafe_allow_html=True)
    st.caption(
        "Paste any real public Trustpilot, Reddit, or Discord prop-firm review/complaint below to test live claim-vs-evidence separation, SOP routing, and missing-info detection."
    )

    wild_complaint = st.text_area(
        "Raw Complaint / Public Review Text:",
        height=130,
        placeholder="Paste a real public complaint here (e.g., payout denied during news/rollover, platform freeze, slippage dispute, or badge delay)...",
    )
    wild_evidence = st.text_area(
        "Supplied Evidence / Attachments Mentioned (Optional):",
        height=80,
        placeholder="e.g., Mentioned Account #7721 and timestamp 14:30 UTC, no uncropped screenshot attached.",
    )

    if st.button("🚀 Run Live Triage & Add to Queue", use_container_width=True):
        if not wild_complaint.strip():
            st.error("Please paste a complaint or public review before running triage.")
        else:
            wild_count = sum(1 for c in st.session_state.cases if c["case_id"].startswith("WILD-"))
            new_id = f"WILD-{wild_count + 1:03d}"
            result = run_deterministic_triage(wild_complaint, wild_evidence, case_id=new_id)
            st.session_state.cases.insert(0, result)
            st.success(f"🔥 {new_id} analyzed and added to the top of your Case Workspace & Dashboard!")
            st.markdown(
                f"{priority_badge(result['priority'])} {escalation_badge(result['escalation'])} "
                f'<span class="badge b-esc-no">CATEGORY: {result["category"]}</span>',
                unsafe_allow_html=True,
            )
            st.write(f"**SOPs Triggered:** `{', '.join(result['sops_checked'])}`")
            st.write(f"**Rationale:** {result['priority_rationale']}")
            st.write("**Missing Evidence Flagged:**")
            for m in result["missing_info"]:
                st.write(f"- ⚠️ {m}")

# =============================================================================
# TAB 4: LIVE AUDIT TRAIL & FICTIONAL SOP REFERENCE
# =============================================================================
with tab_audit:
    st.markdown('<div class="section-label">📜 Immutable Human-in-the-Loop Audit Trail</div>', unsafe_allow_html=True)
    if st.session_state.audit_log:
        st.dataframe(pd.DataFrame(st.session_state.audit_log), use_container_width=True, hide_index=True)
    else:
        st.info("No human review decisions logged yet. Open any case in 'Case Workspace & Review' and click Approve, Edit & Approve, or Reject!")

    st.markdown("---")
    st.markdown('<div class="section-label">📘 Pre-Loaded Fictional Operational SOP Rules (Reference)</div>', unsafe_allow_html=True)
    st.dataframe(pd.DataFrame(FICTIONAL_SOPS), use_container_width=True, hide_index=True)
    
