"""Garment Defect Diagnosis Expert — Streamlit UI.

Drop-in replacement for the existing app.py. Depends on the existing
engine.py and backward.py; no changes to CLIPS rules or environment.
"""

from io import BytesIO
from datetime import datetime
from html import escape
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    KeepTogether, HRFlowable,
)
from engine import Consultation, DEFECTS

st.set_page_config(page_title="Garment Defect Expert", page_icon="🧵", layout="wide")

st.markdown("""
<style>
.block-container {max-width: 1150px; padding-top: 1.5rem; padding-bottom: 3rem;}
[data-testid="stMetricValue"] {font-size: 1.55rem;}
.expert-eyebrow {font-size: .82rem; color: #8394a5; margin-bottom: .4rem;}
.expert-card-title {font-size: 1.08rem; font-weight: 650; margin-bottom: .3rem;}
.expert-muted {opacity: .78; font-size: .9rem;}
</style>
""", unsafe_allow_html=True)


# --- UI-only descriptions. All diagnosis and CF values remain from CLIPS. ---
SOURCE_QUESTIONS = {
    "needle-visual-check": "needle-damaged",
    "test-after-needle-change": "needle-test",
    "needle-fabric-compatibility": "needle-suitable",
    "technician-assessment": "timing-confirmed",
    "tension-check": "tension-high",
    "controlled-tension-test": "tension-test",
    "feeding-inspection": "feeding-uneven",
    "fabric-stability-check": "fabric-unstable",
    "lot-trace": "mixed-lots",
    "controlled-shade-comparison": "shade-confirmed",
    "roll-trace": "different-rolls",
    "lighting-check": "light-standard",
    "roll-shade-check": "within-roll",
    "thread-condition-check": "thread-fraying",
    "needle-eye-check": "needle-eye-small",
    "thread-path-inspection": "thread-path-damaged",
    "incoming-inspection": "hole-before-sewing",
    "stitch-line-inspection": "hole-at-needle",
    "surface-burr-check": "sharp-surface",
    "yarn-integrity-check": "yarn-weak",
    "pre-cut-inspection": "bands-before-sewing",
    "band-pattern": "bands-repeat",
    "post-finish-observation": "washing-changes",
}

SOURCE_LABELS = {
    "needle-visual-check": "Needle inspection",
    "test-after-needle-change": "Controlled needle replacement test",
    "needle-fabric-compatibility": "Needle and fabric compatibility check",
    "technician-assessment": "Hook timing technician inspection",
    "tension-check": "Thread tension inspection",
    "controlled-tension-test": "Controlled tension adjustment test",
    "feeding-inspection": "Fabric feeding inspection",
    "fabric-stability-check": "Fabric stability inspection",
    "lot-trace": "Dye-lot tracking",
    "controlled-shade-comparison": "Controlled shade comparison",
    "roll-trace": "Fabric roll tracing",
    "lighting-check": "Lighting conditions inspection",
    "roll-shade-check": "Within-roll shade inspection",
    "thread-condition-check": "Thread quality inspection",
    "needle-eye-check": "Needle-eye and thread compatibility",
    "thread-path-inspection": "Thread path inspection",
    "incoming-inspection": "Incoming fabric inspection",
    "stitch-line-inspection": "Stitch-line damage inspection",
    "surface-burr-check": "Machine contact-surface inspection",
    "yarn-integrity-check": "Yarn integrity inspection",
    "pre-cut-inspection": "Pre-cut fabric inspection",
    "band-pattern": "Repeated band-pattern inspection",
    "post-finish-observation": "After-finishing inspection",
}


def friendly(value):
    return str(value).replace("-", " ").replace("_", " ").strip().capitalize()


def readable_source(source):
    return SOURCE_LABELS.get(source, friendly(source))


def cf_text(value):
    return f"{float(value):+.4f}"


def overall_status(verification, cf):
    support = verification["support"]["status"] == "supported"
    oppose = verification["opposition"]["status"] == "supported"
    if support and oppose:
        return "Mixed evidence", "Some observations support this hypothesis while others oppose it."
    if support:
        return "Supporting evidence found", "At least one supporting evidence rule matches the recorded observations. This does not confirm the root cause."
    if oppose:
        return "Opposing evidence found", "At least one opposing evidence rule matches the recorded observations. This does not conclusively rule out the cause."
    if cf == 0:
        return "Not established", "Current answers do not establish supporting or opposing evidence."
    return "Needs further review", "The proof results and certainty-factor record should be reviewed together."


def compact_proof_lines(node, depth=0, limit=10):
    """Technical tree for lecturer: include unmatched alternatives, but label clearly."""
    if depth > limit:
        return ["  " * depth + "- … maximum display depth reached"]
    status = node.get("status", "unresolved")
    marker = {"supported": "✅", "contradicted": "❌", "unresolved": "❔"}.get(status, "•")
    goal = str(node.get("goal", "Unknown goal")).replace("`", "")
    lines = ["  " * depth + f"- {marker} `{goal}` — **{status}**"]
    if node.get("reason"):
        lines.append("  " * (depth + 1) + "- _" + str(node["reason"]).replace("_", "\\_") + "_")
    for alternative in node.get("alternatives", []):
        a_status = alternative.get("status", "unresolved")
        a_marker = {"supported": "✅", "contradicted": "❌", "unresolved": "❔"}.get(a_status, "•")
        lines.append("  " * (depth + 1) + f"- {a_marker} Rule: {alternative.get('rule', 'unknown')} — **{a_status}**")
        for premise in alternative.get("premises", []):
            lines.extend(compact_proof_lines(premise, depth + 2, limit))
    return lines


def render_evidence_cards(rows, kind, answers):
    if not rows:
        st.caption("No matching " + kind.lower() + " evidence was recorded.")
        return
    for evidence in rows:
        with st.container(border=True):
            st.markdown("**" + readable_source(evidence["source"]) + "**")
            qid = SOURCE_QUESTIONS.get(evidence["source"])
            answer = next((a for a in answers if a["id"] == qid), None)
            if answer:
                st.write("**Recorded observation:** " + answer["question"] + " **" + answer["answer"].capitalize() + "**")
            else:
                st.caption("Rule evidence source: `" + evidence["source"] + "`")
            st.write("Evidence weight: **" + cf_text(evidence["weight"]) + "**")
            st.caption("Belief update: " + cf_text(evidence["before"]) + " → " + cf_text(evidence["after"]))


def render_simple_view(data, cause, verification):
    belief = next((b for b in data["beliefs"] if b["cause"] == cause), None)
    if belief is None:
        st.warning("No belief record for this hypothesis.")
        return
    cf = belief["cf"]
    title, description = overall_status(verification, cf)
    st.markdown("#### " + friendly(cause))
    with st.container(border=True):
        left, right = st.columns([3, 1])
        with left:
            st.markdown("**Assessment: " + title + "**")
            st.write(description)
        with right:
            st.metric("Certainty factor", cf_text(cf))
        st.caption("The certainty factor is a heuristic evidence score, not a probability of the cause being true.")

    associated = [e for e in data["evidence"] if e["cause"] == cause]
    supporting = [e for e in associated if e["weight"] > 0]
    opposing = [e for e in associated if e["weight"] < 0]
    left, right = st.columns(2, gap="medium")
    with left:
        st.markdown("##### ✅ Supporting observations")
        render_evidence_cards(supporting, "supporting", data.get("answers", []))
    with right:
        st.markdown("##### ⚠️ Opposing observations")
        render_evidence_cards(opposing, "opposing", data.get("answers", []))

    # Show only actual missing responses, never hypothetical failed branches.
    unanswered = [a for a in data.get("answers", []) if a["answer"] == "unknown"]
    if unanswered:
        with st.container(border=True):
            st.markdown("##### ❔ Information still needed")
            for a in unanswered:
                st.markdown("- " + a["question"])
            st.caption("These observations were not verified. Unknown does not mean No.")

    with st.container(border=True):
        st.markdown("##### Recommended investigation")
        st.write(belief["action"])
        st.caption("This recommendation comes from the CLIPS knowledge base; verify it against approved operating procedures.")

    st.info("**How backward chaining works here:** The selected cause becomes the goal. The proof engine searches its supporting and opposing evidence rules, then checks their required answers against this consultation. The result is an evidence-path assessment—not proof of physical causation.")


def render_technical_view(data, cause, verification):
    st.markdown("#### Recursive backward-chaining proof")
    st.caption("✅ A rule's premises are satisfied · ❌ Expected observation conflicts with the recorded answer · ❔ The observation is missing or unknown. A supported *opposition* branch means evidence against the hypothesis was found.")
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("##### Supporting-rule search")
        st.markdown("\n".join(compact_proof_lines(verification["support"])))
    with right:
        st.markdown("##### Opposing-rule search")
        st.markdown("\n".join(compact_proof_lines(verification["opposition"])))

    st.divider()
    st.markdown("#### Certainty-factor calculation trace")
    rows = [
        {"Evidence source": e["source"], "Evidence CF": round(e["weight"], 4),
         "Previous CF": round(e["before"], 4), "Updated CF": round(e["after"], 4)}
        for e in data["evidence"] if e["cause"] == cause
    ]
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info("There were no applied evidence updates for this cause.")
    with st.expander("Raw proof data (for debugging)"):
        st.json(verification)




def diagnostic_band(cf):
    """Display-only bands; not calibrated probabilities."""
    if cf >= 0.60:
        return "Strong supporting evidence"
    if cf >= 0.20:
        return "Some supporting evidence"
    if cf > 0:
        return "Limited supporting evidence"
    if cf <= -0.20:
        return "Evidence weighs against"
    if cf < 0:
        return "Limited opposing evidence"
    return "Not established / no evidence"


def ref_list(data):
    """Optional metadata provided by Milestone 11 engine.py."""
    return [r for r in data.get("literature", []) if r.get("name") and r.get("url")]


def make_diagnostic_pdf(defect, data, verification=None, selected_cause=None):
    """Build an A4 PDF from actual CLIPS-produced consultation results.

    No LLM text, inferred source citations, or computed clinical probabilities.
    """
    buffer = BytesIO()
    navy = colors.HexColor("#173047")
    teal = colors.HexColor("#087F79")
    muted = colors.HexColor("#536678")
    pale = colors.HexColor("#EDF4F6")
    rules = colors.HexColor("#D9E3E7")
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm,
        topMargin=19*mm, bottomMargin=19*mm,
        title="Garment Defect Expert - Diagnostic Report",
        author="Garment Defect Diagnosis Expert",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="GDTitle", parent=styles["Title"],
                              fontName="Helvetica-Bold", fontSize=18,
                              textColor=navy, leading=22, spaceAfter=9))
    styles.add(ParagraphStyle(name="GDSection", parent=styles["Heading2"],
                              fontSize=11, textColor=teal, leading=14,
                              spaceBefore=13, spaceAfter=7))
    styles.add(ParagraphStyle(name="GDBody", parent=styles["Normal"],
                              fontSize=8.6, leading=12.5, spaceAfter=5,
                              textColor=navy))
    styles.add(ParagraphStyle(name="GDSmall", parent=styles["Normal"],
                              fontSize=7.4, leading=10, textColor=muted))
    styles.add(ParagraphStyle(name="GDCell", parent=styles["Normal"],
                              fontSize=7.5, leading=10, textColor=navy))
    styles.add(ParagraphStyle(name="GDCellHeader", parent=styles["Normal"],
                              fontName="Helvetica-Bold", fontSize=7.4,
                              leading=9.5, textColor=colors.white))
    styles.add(ParagraphStyle(name="GDLink", parent=styles["Normal"],
                              fontSize=7.5, leading=10.5, textColor=teal,
                              wordWrap='CJK'))

    def text(s):
        return escape(str(s), quote=True)

    def cell(s, header=False):
        return Paragraph(text(s), styles["GDCellHeader" if header else "GDCell"])

    def table(headers, rows, widths=None):
        content = [[cell(x, True) for x in headers]]
        content.extend([[cell(x) for x in row] for row in rows])
        if not rows:
            return Paragraph("No records available.", styles["GDSmall"])
        t = Table(content, colWidths=widths, hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), navy),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, pale]),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("LEFTPADDING", (0,0), (-1,-1), 7),
            ("RIGHTPADDING", (0,0), (-1,-1), 7),
            ("TOPPADDING", (0,0), (-1,-1), 6),
            ("BOTTOMPADDING", (0,0), (-1,-1), 6),
            ("LINEBELOW", (0,-1), (-1,-1), 0.5, rules),
        ]))
        return t

    available = 174*mm
    story = [
        Paragraph("Garment Defect Expert", styles["GDTitle"]),
        Paragraph("Knowledge-based diagnostic consultation | CLIPS inference engine", styles["GDSmall"]),
        Spacer(1, 9),
        HRFlowable(width="100%", thickness=1.2, color=teal),
        Spacer(1, 10),
        Paragraph("Defect: <b>" + text(DEFECTS.get(defect, friendly(defect))) + "</b>", styles["GDBody"]),
        Paragraph("Report generated: " + datetime.now().strftime("%Y-%m-%d %H:%M") + " (local computer time)", styles["GDSmall"]),
    ]

    beliefs = data.get("beliefs", [])
    supported = [b for b in beliefs if float(b["cf"]) > 0]
    supported.sort(key=lambda b: -float(b["cf"]))
    story.append(Paragraph("1. Diagnostic summary", styles["GDSection"]))
    if supported:
        lead = supported[0]
        story.append(Paragraph("Leading supported hypothesis: <b>" +
              text(friendly(lead["cause"])) + "</b> (CF " +
              text(cf_text(lead["cf"])) + ")", styles["GDBody"]))
    else:
        story.append(Paragraph("No positively supported root cause was established with the available answers.", styles["GDBody"]))
    story.append(Paragraph("CF values are signed heuristic evidence scores, not probabilities. A positive score indicates supporting evidence, not confirmed causation.", styles["GDSmall"]))
    story.append(Spacer(1, 7))
    story.append(table(["Candidate cause", "CF", "Assessment"], [
        [friendly(b["cause"]), cf_text(b["cf"]), diagnostic_band(float(b["cf"]))]
        for b in beliefs], widths=[73*mm, 28*mm, 73*mm]))

    story.append(Paragraph("2. Recommended corrective investigations", styles["GDSection"]))
    for b in beliefs:
        if float(b["cf"]) > 0:
            story.append(Paragraph("<b>"+text(friendly(b["cause"]))+":</b> "+text(b["action"]), styles["GDBody"]))
    if not supported:
        story.append(Paragraph("Obtain additional inspection evidence before selecting a corrective action. The rule base did not establish a supported cause.", styles["GDBody"]))

    story.append(Paragraph("3. Consultation observations", styles["GDSection"]))
    story.append(table(["Diagnostic question", "Answer"], [
        [a["question"], a["answer"].capitalize()]
        for a in data.get("answers", [])], widths=[147*mm, 27*mm]))

    if data.get("missing"):
        story.append(Paragraph("4. Unresolved observations", styles["GDSection"]))
        qmap = {a["id"]: a["question"] for a in data.get("answers", [])}
        for q in data["missing"]:
            story.append(Paragraph("- " + text(qmap.get(q, friendly(q))), styles["GDBody"]))

    story.append(Paragraph("5. CLIPS evidence and CF calculations", styles["GDSection"]))
    story.append(table(["Hypothesis", "Evidence source", "Weight", "Before", "After"], [
        [friendly(e["cause"]), readable_source(e["source"]),
         cf_text(e["weight"]), cf_text(e["before"]), cf_text(e["after"])]
        for e in data.get("evidence", [])],
        widths=[38*mm, 66*mm, 23*mm, 23*mm, 24*mm]))

    if selected_cause and verification:
        story.append(Paragraph("6. Goal-driven hypothesis verification", styles["GDSection"]))
        story.append(Paragraph("Goal: <b>" + text(friendly(selected_cause)) + "</b>", styles["GDBody"]))
        story.append(Paragraph("Supporting-rule search: " + text(verification["support"]["status"]) +
                               "; opposing-rule search: " + text(verification["opposition"]["status"]), styles["GDBody"]))
        story.append(Paragraph("The backward resolver searches encoded evidence-rule dependencies and verifies their required observations. A supported opposition branch represents evidence against the selected hypothesis, not confirmation of the hypothesis.", styles["GDSmall"]))

    methodology = data.get("methodology", {})
    story.append(Paragraph("7. Knowledge and methodology", styles["GDSection"]))
    story.append(Paragraph(text(methodology.get("name", "MYCIN-style certainty-factor combination")) +
         ". " + text(methodology.get("weight_basis", "Weights are project-defined heuristic values.")), styles["GDBody"]))
    story.append(Paragraph("Validation status: " +
         text(methodology.get("validation_status", "Rule weights and conclusions require independent validation.")), styles["GDSmall"]))

    sources = ref_list(data)
    if sources:
        story.append(Paragraph("8. Technical references", styles["GDSection"]))
        for r in sources:
            # Links are metadata attached to the entire defect knowledge group;
            # they do not assert that a reference provides a numerical CF weight.
            url = escape(str(r["url"]), quote=True)
            story.append(Paragraph("<b>" + text(r["name"]) + "</b>", styles["GDBody"]))
            story.append(Paragraph('<link href="'+url+'">'+text(r["url"])+"</link>", styles["GDLink"]))

    story.append(Spacer(1, 12))
    story.append(Paragraph("Educational decision-support prototype. Investigations and machine adjustments must follow approved procedures and qualified technical guidance.", styles["GDSmall"]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(rules)
        canvas.line(18*mm, 15*mm, 192*mm, 15*mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(muted)
        canvas.drawString(18*mm, 11*mm, "Garment Defect Expert | Rule-based diagnostic report")
        canvas.drawRightString(192*mm, 11*mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    buffer.seek(0)
    return buffer.getvalue()


def render_cf_comparison(beliefs):
    st.markdown("#### Evidence strength comparison")
    st.caption("The bars show the magnitude of each signed CF. Negative values indicate opposing evidence, not negative probabilities.")
    for b in beliefs:
        left, right = st.columns([4, 1])
        with left:
            st.write("**" + friendly(b["cause"]) + "**")
            st.progress(min(100, round(abs(float(b["cf"])) * 100)))
        with right:
            st.metric("CF", cf_text(b["cf"]), label_visibility="collapsed")
            st.caption("Supports" if b["cf"] > 0 else "Opposes" if b["cf"] < 0 else "Unknown")


st.title("🧵 Garment Defect Diagnosis Expert")
st.caption("Sewing and fabric defects · CLIPS rule engine · Explainable consultation")

with st.sidebar:
    st.header("Consultation")
    selection = st.selectbox("Defect category", list(DEFECTS), format_func=lambda d: DEFECTS[d])
    if st.button("Start new diagnosis", type="primary", use_container_width=True):
        try:
            st.session_state.case = Consultation(selection)
            st.session_state.case_error = None
            st.session_state.pop("backward_cause", None)
        except Exception as exc:
            st.session_state.case_error = str(exc)
        st.rerun()
    if st.button("Clear consultation", use_container_width=True):
        st.session_state.pop("case", None)
        st.session_state.pop("case_error", None)
        st.session_state.pop("backward_cause", None)
        st.rerun()

if st.session_state.get("case_error"):
    st.error("Could not initialize the CLIPS engine: " + st.session_state.case_error)

case = st.session_state.get("case")
if case is None:
    st.subheader("Start a consultation")
    st.write("Choose a defect from the sidebar, then select **Start new diagnosis**.")
    st.write("The expert system will ask targeted questions, maintain candidate causes, and explain the evidence.")
    st.stop()

st.subheader(DEFECTS[case.defect])
st.caption(f"Answered questions: {len(case.history)}")

if case.question:
    q = case.question
    st.markdown("### Expert question")
    st.write(q["prompt"])
    with st.form(key=f"question_{len(case.history)}_{q['id']}", clear_on_submit=True):
        answer = st.radio(
            "Your observation", ["yes", "no", "unknown"], horizontal=True,
            format_func=lambda a: {"yes": "Yes", "no": "No", "unknown": "Unknown / not checked"}[a],
            index=None,
        )
        if st.form_submit_button("Submit answer", type="primary"):
            if answer is None:
                st.warning("Please select an answer.")
            else:
                try:
                    case.answer(answer)
                except Exception as exc:
                    st.error(f"Inference error: {exc}")
                else:
                    st.rerun()

if case.history:
    with st.expander("Observations collected", expanded=not case.finished):
        st.dataframe(
            [{"Question": h["question"], "Answer": h["answer"]} for h in case.history],
            use_container_width=True, hide_index=True,
        )

if case.finished:
    st.success("Diagnosis consultation completed")
    data = case.results()
    st.markdown("## Diagnostic report")
    supported = [b for b in data.get("beliefs", []) if b["cf"] > 0]
    if supported:
        lead = max(supported, key=lambda b: b["cf"])
        with st.container(border=True):
            st.markdown("#### Leading supported hypothesis")
            name_col, cf_col = st.columns([4, 1])
            with name_col:
                st.subheader(friendly(lead["cause"]))
                st.write(lead["action"])
                st.caption(diagnostic_band(lead["cf"]))
            with cf_col:
                st.metric("Certainty factor", cf_text(lead["cf"]))
    else:
        st.warning("No positively supported hypothesis was established. Further inspection is needed.")

    render_cf_comparison(data.get("beliefs", []))
    st.markdown("### Candidate causes and recommended checks")
    for b in data.get("beliefs", []):
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.markdown("**" + friendly(b["cause"]) + "**")
                st.write(b["action"] if b["cf"] > 0 else
                         "Potential check if new evidence supports this cause: " + b["action"])
                st.caption(diagnostic_band(b["cf"]))
            with right:
                st.metric("CF", cf_text(b["cf"]))

    if data.get("missing"):
        questions = {a["id"]: a["question"] for a in data.get("answers", [])}
        with st.container(border=True):
            st.markdown("#### Information still needed")
            for qid in data["missing"]:
                st.markdown("- " + questions.get(qid, friendly(qid)))
            st.caption("Unknown information is not evidence that a fault is absent.")

    sources = ref_list(data)
    if sources:
        st.markdown("### Technical references")
        st.caption("Sources support garment troubleshooting relationships, not the exact numerical certainty factors.")
        for source in sources:
            st.markdown("- [" + source["name"].replace("]", "") + "](" + source["url"] + ")")

    with st.expander("CLIPS evidence and certainty-factor trace"):
        if data.get("evidence"):
            st.dataframe([
                {"Cause": friendly(e["cause"]), "Evidence": readable_source(e["source"]),
                 "Weight": round(e["weight"], 4), "Previous CF": round(e["before"], 4),
                 "Updated CF": round(e["after"], 4)}
                for e in data["evidence"]], use_container_width=True, hide_index=True)
        else:
            st.info("No evidence updates were produced by CLIPS.")

    st.divider()
    st.markdown("## Verify a diagnostic hypothesis")
    st.caption("Choose a cause to inspect supporting rules, opposing rules, and their recorded observations.")
    cause_choices = [b["cause"] for b in data.get("beliefs", [])]
    selected_cause = None
    verification = None
    if cause_choices:
        selected_cause = st.selectbox("Possible root cause", cause_choices,
                                     format_func=friendly, key="backward_cause")
        try:
            verification = case.backward_verify(selected_cause)
        except Exception as exc:
            st.error("Could not verify hypothesis: " + str(exc))
        else:
            view = st.radio("Explanation view", ["Simple view", "Technical view"],
                            horizontal=True, key="proof_view")
            if view == "Simple view":
                render_simple_view(data, selected_cause, verification)
            else:
                # Keep the technical trace available without overwhelming the page.
                with st.expander("Open complete recursive backward-chaining proof", expanded=False):
                    render_technical_view(data, selected_cause, verification)

    st.divider()
    st.markdown("## Export consultation")
    st.caption("PDF includes observations, diagnoses, CLIPS CF calculations, recommendations, methodology and reference links.")
    try:
        pdf_bytes = make_diagnostic_pdf(case.defect, data, verification, selected_cause)
        st.download_button("Download diagnostic report (PDF)", data=pdf_bytes,
                           file_name=f"garment_diagnosis_{case.defect}.pdf",
                           mime="application/pdf", type="primary")
    except Exception as exc:
        st.error("PDF generation failed: " + str(exc))
        st.info("Install ReportLab in the existing virtual environment: python -m pip install reportlab")
