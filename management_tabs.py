"""New feature tabs for ResumeIQ: Compare Candidates, Resume Coach & Interview Prep, and Placement Hub."""
from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.exporter import (
    candidate_report_markdown,
    candidate_report_pdf,
    results_to_csv,
    sample_students_csv,
)
from utils.parser import MAX_FILE_BYTES
from utils.resume_coach import analyze_resume_coach
from utils.visualizer import get_theme, layout_base


def render_compare_tab(results: list[dict], jd_skills: list[str], dark: bool = False) -> None:
    """Render side-by-side candidate comparison matrix and Plotly radar chart."""
    st.markdown("## ⚖️ Side-by-Side Candidate Comparison")
    if not results:
        st.info("Upload and screen resumes first to compare candidates.")
        return

    t = get_theme(dark)
    lb = layout_base(dark)

    default_indices = list(range(min(3, len(results))))
    selected_indices = st.multiselect(
        "Select 2 to 4 Candidates to Compare",
        options=list(range(len(results))),
        default=default_indices,
        max_selections=4,
        format_func=lambda i: f"{results[i].get('name', f'Candidate {i + 1}')} ({results[i].get('match_score', 0)}%)",
        key="compare_candidates_multiselect",
    )

    if not selected_indices:
        st.info("Select at least one candidate above.")
        return

    axes = ["Match Score", "ATS Score", "Skill Overlap", "TF-IDF Sim", "Resume Quality"]
    palette = [t["accent2"], t["accent"], t["accent3"], "#38BDF8" if dark else "#0284C7"]

    fig = go.Figure()
    table_rows = []
    for pos, idx in enumerate(selected_indices):
        cand = results[idx]
        coach = analyze_resume_coach(cand, jd_skills)
        quality_score = round(
            (coach["action_score"] + coach["impact_score"] + coach["links_score"] + coach["length_score"]) / 4,
            1,
        )
        vals = [
            float(cand.get("match_score", 0)),
            float(cand.get("ats_score", 0)),
            float(cand.get("skill_score", 0)),
            float(cand.get("sim", 0)),
            quality_score,
        ]
        color = palette[pos % len(palette)]
        fig.add_trace(go.Scatterpolar(
            r=vals + [vals[0]],
            theta=axes + [axes[0]],
            fill="toself",
            name=cand.get("name", f"Candidate {idx + 1}"),
            line=dict(color=color, width=2),
            opacity=0.65,
        ))
        mh_status = (
            "N/A"
            if not cand.get("must_have_required")
            else ("Pass" if cand.get("must_have_pass", True) else f"Missing ({len(cand.get('must_have_missing', []))})")
        )
        table_rows.append({
            "Candidate": cand.get("name", f"Candidate {idx + 1}"),
            "Match %": cand.get("match_score", 0),
            "ATS": cand.get("ats_score", 0),
            "Skill Overlap %": cand.get("skill_score", 0),
            "TF-IDF %": cand.get("sim", 0),
            "Resume Quality %": quality_score,
            "Exp (yrs)": cand.get("exp_years", 0),
            "Must-Have": mh_status,
            "Action Verbs": len(coach["found_verbs"]),
            "Metrics": coach["metrics_count"],
            "Missing Skills": ", ".join(cand.get("missing_skills", [])) or "None",
        })

    fig.update_layout(
        **lb,
        polar=dict(
            bgcolor=t["card"],
            radialaxis=dict(visible=True, range=[0, 100], gridcolor=t["border"], color=t["muted"]),
            angularaxis=dict(gridcolor=t["border"], color=t["text"]),
        ),
        title=dict(text="Multi-Candidate Competency Radar", font=dict(color=t["text"])),
        legend=dict(font=dict(color=t["text"])),
        height=400,
    )
    st.plotly_chart(fig, width="stretch", theme=None, key="compare_radar_chart", config={"displayModeBar": False})
    st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)


def render_coach_tab(results: list[dict], jd_skills: list[str], dark: bool = False) -> None:
    """Render resume quality scorecard, rewrite tips, interview prep, and PDF/MD export."""
    st.markdown("## 💼 Resume Coach & Interview Prep")
    if not results:
        st.info("Upload and screen resumes first to get personalized resume feedback and interview prep.")
        return

    t = get_theme(dark)
    idx = st.selectbox(
        "Select Candidate for Coaching",
        range(len(results)),
        format_func=lambda i: results[i].get("name", f"Candidate {i + 1}"),
        key="coach_candidate_select",
    )
    cand = results[idx]
    coach = analyze_resume_coach(cand, jd_skills)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Action Verbs", f"{coach['action_score']}%", f"{len(coach['found_verbs'])} found")
    c2.metric("Quantified Impact", f"{coach['impact_score']}%", f"{coach['metrics_count']} metric(s)")
    c3.metric("Profile Links", f"{coach['links_score']}%")
    c4.metric("Word Count", str(coach["word_count"]), f"Length score {coach['length_score']}%")

    col_left, col_right = st.columns(2, gap="large")
    with col_left:
        st.markdown("### 🛠️ Actionable Resume Improvements")
        for tip in coach["tips"]:
            st.markdown(f"- {tip}")

        st.markdown("### ✅ Contact & Signal Checklist")
        signals = [
            ("Email detected", coach["has_email"]),
            ("LinkedIn detected", coach["has_linkedin"]),
            ("GitHub detected", coach["has_github"]),
            ("3+ strong action verbs", len(coach["found_verbs"]) >= 3),
            ("2+ quantified metrics", coach["metrics_count"] >= 2),
        ]
        for label, ok in signals:
            bg = t["chip_matched_bg"] if ok else t["chip_missing_bg"]
            bd = t["chip_matched_border"] if ok else t["chip_missing_border"]
            fg = t["chip_matched_text"] if ok else t["chip_missing_text"]
            icon = "✓" if ok else "✗"
            st.markdown(
                f"<span style='background:{bg};border:1px solid {bd};color:{fg};"
                f"border-radius:6px;padding:3px 10px;margin:3px;display:inline-block;font-size:0.8rem'>"
                f"{icon} {html.escape(label)}</span>",
                unsafe_allow_html=True,
            )

        if coach["found_verbs"]:
            st.caption("Action verbs found: " + ", ".join(coach["found_verbs"]))

    with col_right:
        st.markdown("### 🎤 Tailored Interview Questions")
        if coach["verify_questions"]:
            st.markdown("**Verify Matched Skills**")
            for item in coach["verify_questions"]:
                st.markdown(f"- **{item['topic'].title()}**: {item['question']}")

        if coach["prep_questions"]:
            st.markdown("**Prepare for Missing JD Skills**")
            for item in coach["prep_questions"]:
                st.markdown(f"- **{item['topic'].title()}**: {item['question']}")

        st.markdown("**Project & Behavioral Deep-Dive**")
        for q in coach["behavioral_questions"]:
            st.markdown(f"- {q}")

    st.markdown("---")
    safe_file = (cand.get("name", "candidate").replace(" ", "_"))[:40]
    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label=f"⬇️ Download {cand.get('name', 'Candidate')} PDF Report (.pdf)",
            data=candidate_report_pdf(cand, coach),
            file_name=f"{safe_file}_feedback_report.pdf",
            mime="application/pdf",
            key=f"download_coach_pdf_{cand.get('uid', idx)}",
            width="stretch",
        )
    with dl2:
        st.download_button(
            label=f"⬇️ Download {cand.get('name', 'Candidate')} Markdown Report (.md)",
            data=candidate_report_markdown(cand, coach),
            file_name=f"{safe_file}_feedback_report.md",
            mime="text/markdown",
            key=f"download_coach_report_{cand.get('uid', idx)}",
            width="stretch",
        )


def render_placement_hub_tab(
    db: Any,
    results: list[dict] | None,
    min_ats: int,
    min_match: int,
    current_user: dict | None,
    dark: bool = False,
    db_status: dict | None = None,
) -> None:
    """Render live placement analytics (Supabase/SQLite), company drives, eligibility matcher, applications, and student roster."""
    st.markdown("## 🏢 Placement Hub & Dynamic Analytics")
    t = get_theme(dark)
    lb = layout_base(dark)

    if db_status:
        backend = db_status.get("backend", "sqlite")
        if backend == "supabase":
            st.success("☁️ Connected to **Supabase Postgres** live database.")
        elif backend == "sqlite_fallback":
            c_info, c_btn = st.columns([4, 1])
            c_info.info(db_status.get("reason", "Using local SQLite fallback."))
            if c_btn.button("🔄 Retry Supabase", key="retry_supabase_btn", width="stretch"):
                st.cache_resource.clear()
                st.rerun()

    has_admin_account = db.has_admin()
    is_officer = (not has_admin_account) or (
        current_user is not None and current_user.get("role") == "admin"
    )

    summary = db.get_analytics_summary()
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total Students", summary["total_students"])
    k2.metric("Placed", summary["placed_count"], f"{summary['placement_pct']}%")
    k3.metric("Eligible (≥6.5 CGPA)", summary["eligible_students"])
    k4.metric("Avg Package", f"{summary['avg_package']} LPA")
    k5.metric("Highest Package", f"{summary['max_package']} LPA", f"{summary['open_drives']} open drives")

    if current_user and current_user.get("role") == "student":
        user_cgpa = float(current_user.get("cgpa", 0.0))
        open_drives = db.list_drives(status="Open")
        eligible_count = sum(1 for d in open_drives if user_cgpa >= float(d["min_cgpa"]))
        st.info(
            f"Signed in as student **{current_user['full_name']}** "
            f"({current_user['department']}, CGPA {user_cgpa:.1f}) — "
            f"eligible by CGPA for **{eligible_count} / {len(open_drives)}** open drives."
        )

    # Dynamic Analytics Charts Row 1
    ch1, ch2 = st.columns(2)
    with ch1:
        dept_stats = summary["dept_stats"]
        if dept_stats:
            depts = [d["department"] for d in dept_stats]
            fig_dept = go.Figure()
            fig_dept.add_bar(name="Placed", x=depts, y=[d["placed"] for d in dept_stats], marker_color=t["accent"])
            fig_dept.add_bar(name="Unplaced", x=depts, y=[d["unplaced"] for d in dept_stats], marker_color=t["muted"])
            fig_dept.update_layout(
                **lb,
                barmode="stack",
                title=dict(text="Department-wise Placement Status", font=dict(color=t["text"])),
                xaxis=dict(color=t["muted"]),
                yaxis=dict(color=t["muted"], gridcolor=t["border"]),
                legend=dict(font=dict(color=t["text"])),
                height=310,
            )
            st.plotly_chart(fig_dept, width="stretch", theme=None, key="hub_dept_chart", config={"displayModeBar": False})

    with ch2:
        comp_stats = summary["company_stats"]
        if comp_stats:
            comps = [c["company"] for c in comp_stats]
            fig_comp = go.Figure()
            fig_comp.add_bar(
                name="Hires",
                x=comps,
                y=[c["hires"] for c in comp_stats],
                marker_color=t["accent2"],
                text=[f"{c['avg_package']} LPA" for c in comp_stats],
                textposition="outside",
                textfont=dict(color=t["text"], size=10),
            )
            fig_comp.update_layout(
                **lb,
                title=dict(text="Company-wise Offers & Avg Package", font=dict(color=t["text"])),
                xaxis=dict(color=t["muted"]),
                yaxis=dict(color=t["muted"], gridcolor=t["border"], range=[0, max(c["hires"] for c in comp_stats) + 2]),
                height=310,
            )
            st.plotly_chart(fig_comp, width="stretch", theme=None, key="hub_company_chart", config={"displayModeBar": False})

    # Dynamic Analytics Charts Row 2: Package Distribution & Application Funnel
    ch3, ch4 = st.columns(2)
    with ch3:
        packages = summary.get("packages", [])
        if packages:
            fig_pkg = go.Figure(go.Histogram(x=packages, nbinsx=6, marker_color=t["accent"]))
            fig_pkg.update_layout(
                **lb,
                title=dict(text="Salary Package Distribution (LPA)", font=dict(color=t["text"])),
                xaxis=dict(title="Package (LPA)", color=t["muted"]),
                yaxis=dict(title="Students", color=t["muted"], gridcolor=t["border"]),
                height=280,
            )
            st.plotly_chart(fig_pkg, width="stretch", theme=None, key="hub_pkg_hist", config={"displayModeBar": False})

    with ch4:
        status_counts = summary.get("status_counts", {})
        if any(status_counts.values()):
            fig_funnel = go.Figure(go.Bar(
                x=list(status_counts.keys()),
                y=list(status_counts.values()),
                marker_color=[t["muted"], t["accent2"], t["accent3"], t["accent"], t["danger"]],
            ))
            fig_funnel.update_layout(
                **lb,
                title=dict(text="Saved Screening Application Funnel", font=dict(color=t["text"])),
                xaxis=dict(color=t["muted"]),
                yaxis=dict(color=t["muted"], gridcolor=t["border"]),
                height=280,
            )
            st.plotly_chart(fig_funnel, width="stretch", theme=None, key="hub_app_funnel", config={"displayModeBar": False})

    st.markdown("---")
    sub1, sub2, sub3 = st.tabs(["📌 Job Drives & Eligibility", "📋 Applications Tracker", "🎓 Student Roster & CSV Import"])

    # ------------------------------------------------------------------
    # SUBTAB 1: JOB DRIVES & ELIGIBILITY MATCHER
    # ------------------------------------------------------------------
    with sub1:
        drives = db.list_drives()
        if results and drives:
            open_drives = [d for d in drives if d["status"] == "Open"] or drives
            st.markdown("#### Save Current Screened Candidates to a Drive")
            sc1, sc2 = st.columns([3, 1])
            drive_idx = sc1.selectbox(
                "Target Job Drive",
                range(len(open_drives)),
                format_func=lambda i: f"{open_drives[i]['company']} — {open_drives[i]['role']} ({open_drives[i]['package_lpa']} LPA)",
                key="save_to_drive_select",
            )
            if sc2.button("💾 Save Results to Drive", key="save_screening_btn", width="stretch"):
                saved = db.save_screening_results(open_drives[drive_idx]["id"], results, min_ats=min_ats, min_match=min_match)
                st.success(f"Saved {saved} screened candidate(s) to {open_drives[drive_idx]['company']}.")

        st.markdown("#### Active & Past Campus Drives")
        for d in drives:
            with st.expander(f"🏢 {d['company']} — {d['role']} | {d['package_lpa']} LPA | [{d['status']}]"):
                st.caption(
                    f"Min CGPA: {d['min_cgpa']} · Max Backlogs: {d['max_backlogs']} · "
                    f"Depts: {d['department_eligibility']} · Deadline: {d['deadline']}"
                )
                if current_user and current_user.get("role") == "student":
                    elig = float(current_user.get("cgpa", 0.0)) >= float(d["min_cgpa"])
                    st.markdown("✅ Eligible based on your CGPA" if elig else "⚠️ Below drive minimum CGPA")
                b1, b2, b3 = st.columns(3)
                if b1.button("📋 Load JD into Screener", key=f"load_jd_{d['id']}", width="stretch"):
                    st.session_state["pending_jd_text"] = d["jd_text"]
                    st.session_state["pending_jd_preset"] = "Custom / Current"
                    st.rerun()
                if is_officer:
                    next_status = "Closed" if d["status"] == "Open" else "Open"
                    if b2.button(f"Mark {next_status}", key=f"toggle_drive_{d['id']}", width="stretch"):
                        db.update_drive_status(d["id"], next_status)
                        st.rerun()
                    if b3.button("🗑️ Delete Drive", key=f"del_drive_{d['id']}", width="stretch"):
                        db.delete_drive(d["id"])
                        st.rerun()

        if drives:
            with st.expander("🎯 Drive Eligibility Matcher (Students Qualifying from DB)"):
                ec1, ec2 = st.columns([3, 1])
                elig_drive_idx = ec1.selectbox(
                    "Check Eligible Students For",
                    range(len(drives)),
                    format_func=lambda i: f"{drives[i]['company']} — {drives[i]['role']} (CGPA ≥ {drives[i]['min_cgpa']}, Max Backlogs {drives[i]['max_backlogs']})",
                    key="elig_drive_select",
                )
                include_placed = ec2.checkbox("Include Already Placed", value=False, key="elig_include_placed")
                elig_students = db.get_eligible_students_for_drive(drives[elig_drive_idx]["id"], include_placed=include_placed)
                st.caption(f"{len(elig_students)} matching student(s) found in database.")
                if elig_students:
                    elig_df = pd.DataFrame(elig_students)[
                        ["roll_no", "name", "department", "cgpa", "backlogs", "skills_count", "projects", "internships"]
                    ]
                    st.dataframe(elig_df, width="stretch", hide_index=True)

        if is_officer:
            with st.expander("➕ Add New Company Drive"):
                with st.form("add_drive_form", clear_on_submit=True):
                    dc1, dc2, dc3 = st.columns(3)
                    company = dc1.text_input("Company Name")
                    role = dc2.text_input("Role Title")
                    package_lpa = dc3.number_input("Package (LPA)", 1.0, 100.0, 8.0, 0.5)
                    dc4, dc5, dc6 = st.columns(3)
                    min_cgpa = dc4.number_input("Min CGPA", 0.0, 10.0, 6.5, 0.1)
                    max_backlogs = dc5.number_input("Max Backlogs", 0, 10, 0)
                    depts = dc6.text_input("Eligible Departments", value="CSE, AIML, IT")
                    deadline = st.text_input("Deadline (YYYY-MM-DD)", value="2027-03-31")
                    jd_body = st.text_area("Job Description", height=120)
                    if st.form_submit_button("Create Drive", width="stretch"):
                        try:
                            db.add_drive(
                                company, role, package_lpa, min_cgpa, max_backlogs, depts, deadline, jd_body,
                                created_by=(current_user["username"] if current_user else "officer"),
                            )
                            st.success(f"Added drive for {company} — {role}.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))
        else:
            st.caption("Sign in as a Placement Officer in the sidebar to create, close, or delete drives.")

    # ------------------------------------------------------------------
    # SUBTAB 2: APPLICATIONS TRACKER
    # ------------------------------------------------------------------
    with sub2:
        apps = db.list_applications()
        if not apps:
            st.info("No saved drive applications yet. Screen resumes and click 'Save Results to Drive' above.")
        else:
            app_df = pd.DataFrame(apps)[
                ["id", "company", "role", "candidate_name", "match_score", "ats_score", "status", "screened_at"]
            ]
            st.dataframe(app_df, width="stretch", hide_index=True)

            if is_officer:
                ac1, ac2, ac3 = st.columns([2, 2, 1])
                sel_idx = ac1.selectbox(
                    "Application",
                    range(len(apps)),
                    format_func=lambda i: f"#{apps[i]['id']} {apps[i]['candidate_name']} ({apps[i]['company']})",
                    key="app_status_pick",
                )
                new_status = ac2.selectbox(
                    "Status",
                    ["Applied", "Shortlisted", "Interview", "Selected", "Rejected"],
                    key="app_new_status",
                )
                if ac3.button("Update", key="update_app_status_btn", width="stretch"):
                    db.update_application_status(apps[sel_idx]["id"], new_status)
                    st.success("Application status updated.")
                    st.rerun()

        if results:
            csv_bytes = results_to_csv(results, min_ats=min_ats, min_match=min_match)
            st.download_button(
                label="⬇️ Download Screened Shortlist (.csv)",
                data=csv_bytes,
                file_name="resumeiq_shortlist.csv",
                mime="text/csv",
                key="hub_export_csv_btn",
                width="stretch",
            )

    # ------------------------------------------------------------------
    # SUBTAB 3: STUDENT ROSTER & BULK CSV IMPORT
    # ------------------------------------------------------------------
    with sub3:
        students = db.list_students()
        depts_avail = ["All"] + sorted({s["department"] for s in students})
        dept_filter = st.selectbox("Filter by Department", depts_avail, key="roster_dept_filter")
        filtered = students if dept_filter == "All" else [s for s in students if s["department"] == dept_filter]
        if filtered:
            roster_df = pd.DataFrame(filtered)[
                ["roll_no", "name", "department", "cgpa", "backlogs", "skills_count", "projects", "internships", "placed", "placed_company", "package_lpa"]
            ]
            roster_df["placed"] = roster_df["placed"].map({1: "Placed", 0: "Unplaced"})
            st.dataframe(roster_df, width="stretch", hide_index=True)

        if is_officer:
            with st.expander("📥 Bulk Import Students (.csv)"):
                st.download_button(
                    label="⬇️ Download Sample Student CSV Template",
                    data=sample_students_csv(),
                    file_name="students_template.csv",
                    mime="text/csv",
                    key="download_student_csv_tpl",
                    width="stretch",
                )
                csv_file = st.file_uploader(
                    "Upload students CSV (roll_no, name, email, department, cgpa, ...)",
                    type=["csv"],
                    key="bulk_student_csv_upload",
                )
                if csv_file is not None and st.button("Import / Update Students from CSV", key="bulk_import_btn", width="stretch"):
                    raw_csv = csv_file.getvalue()
                    if len(raw_csv) > MAX_FILE_BYTES:
                        st.error("CSV exceeds 10 MB limit.")
                    else:
                        try:
                            up_df = pd.read_csv(csv_file)
                            stats = db.bulk_upsert_students(up_df)
                            st.cache_resource.clear()
                            st.success(
                                f"Imported {stats['inserted']} new, updated {stats['updated']}, skipped {stats['skipped']} row(s)."
                            )
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not import CSV: {exc}")

            with st.expander("➕ Add Student Placement Record"):
                with st.form("add_student_form", clear_on_submit=True):
                    sc1, sc2, sc3, sc4 = st.columns(4)
                    roll_no = sc1.text_input("Roll No")
                    s_name = sc2.text_input("Student Name")
                    s_email = sc3.text_input("Email")
                    s_dept = sc4.text_input("Department", value="CSE")
                    sc5, sc6, sc7, sc8 = st.columns(4)
                    s_cgpa = sc5.number_input("CGPA", 0.0, 10.0, 8.0, 0.1)
                    s_back = sc6.number_input("Backlogs", 0, 15, 0)
                    s_skills = sc7.number_input("Skills Count", 0, 50, 8)
                    s_proj = sc8.number_input("Projects", 0, 20, 2)
                    sc9, sc10, sc11, sc12 = st.columns(4)
                    s_cert = sc9.number_input("Certifications", 0, 20, 1)
                    s_int = sc10.number_input("Internships", 0, 10, 1)
                    s_placed = sc11.checkbox("Placed")
                    s_pkg = sc12.number_input("Package (LPA)", 0.0, 100.0, 0.0, 0.5)
                    s_comp = st.text_input("Placed Company (if placed)")
                    if st.form_submit_button("Add Student", width="stretch"):
                        try:
                            db.add_student(
                                roll_no, s_name, s_email, s_dept, s_cgpa, s_back,
                                s_skills, s_cert, s_proj, s_int, s_placed, s_comp, s_pkg,
                            )
                            st.cache_resource.clear()
                            st.success(f"Added student {s_name}.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

            if filtered:
                with st.expander("✏️ Update / Remove Student Record"):
                    u1, u2, u3, u4 = st.columns([2, 1, 2, 1])
                    st_idx = u1.selectbox(
                        "Select Student",
                        range(len(filtered)),
                        format_func=lambda i: f"{filtered[i]['roll_no']} — {filtered[i]['name']}",
                        key="edit_student_pick",
                    )
                    st_placed = u2.checkbox("Placed", value=bool(filtered[st_idx]["placed"]), key="edit_st_placed")
                    st_comp = u3.text_input("Company", value=filtered[st_idx]["placed_company"], key="edit_st_comp")
                    st_pkg = u4.number_input("LPA", 0.0, 100.0, float(filtered[st_idx]["package_lpa"]), 0.5, key="edit_st_pkg")
                    ub1, ub2 = st.columns(2)
                    if ub1.button("Save Student Status", key="save_st_btn", width="stretch"):
                        db.update_student_placement(filtered[st_idx]["id"], st_placed, st_comp, st_pkg)
                        st.cache_resource.clear()
                        st.success("Student updated.")
                        st.rerun()
                    if ub2.button("🗑️ Delete Student", key="del_st_btn", width="stretch"):
                        db.delete_student(filtered[st_idx]["id"])
                        st.cache_resource.clear()
                        st.rerun()
