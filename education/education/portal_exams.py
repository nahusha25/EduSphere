import contextlib
import json

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, today

from education.education.portal_api import _get_token_payload, _require_role

GRADE_POINTS_10 = {
    "A+": 10.0,
    "A": 9.0,
    "B+": 8.0,
    "B": 7.0,
    "C": 6.0,
    "D": 5.0,
    "F": 0.0,
}

GRADE_ORDER = ["A+", "A", "B+", "B", "C", "D", "F"]


def _fmt_time(t) -> str:
    s = str(t or "")
    parts = s.split(":")
    if len(parts) >= 2:
        return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"
    return s


def _normalize_time(t: str) -> str:
    s = (t or "").strip()
    if len(s) == 5:
        return f"{s}:00"
    return s


def _get_teacher_authorized_groups(instructor_id: str) -> set[str]:
    sg_names = set(
        frappe.get_all(
            "Student Group Instructor",
            filters={"instructor": instructor_id, "parenttype": "Student Group"},
            pluck="parent",
        )
    )
    return sg_names


def _is_teacher_authorized_for_plan(plan, instructor_id: str, sg_names: set[str] | None = None) -> bool:
    if plan.examiner == instructor_id or plan.supervisor == instructor_id:
        return True
    if sg_names is None:
        sg_names = _get_teacher_authorized_groups(instructor_id)
    if plan.student_group and plan.student_group in sg_names:
        return True
    if plan.student_group and plan.course:
        teaches_course = frappe.db.exists(
            "Course Schedule",
            {
                "instructor": instructor_id,
                "student_group": plan.student_group,
                "course": plan.course,
            },
        )
        if teaches_course:
            return True
    return False


def _verify_teacher_plan_access(plan, instructor_id: str):
    if not _is_teacher_authorized_for_plan(plan, instructor_id):
        frappe.throw(
            _("Access denied: You are not assigned to this Assessment Plan"),
            exc=frappe.PermissionError,
        )


def _get_grading_intervals(grading_scale: str) -> list[dict]:
    if not grading_scale:
        return []
    intervals = frappe.get_all(
        "Grading Scale Interval",
        filters={"parent": grading_scale, "parenttype": "Grading Scale"},
        fields=["grade_code", "threshold", "grade_description"],
        order_by="threshold desc",
    )
    return [
        {
            "grade_code": r.grade_code,
            "threshold": flt(r.threshold),
            "grade_description": r.grade_description or "",
        }
        for r in intervals
    ]


def _grade_point_for(grade: str, percentage: float) -> float:
    if grade in GRADE_POINTS_10:
        return GRADE_POINTS_10[grade]
    return round((flt(percentage) / 100.0) * 10.0, 2)


def _ensure_root_assessment_group() -> str:
    root_name = "All Assessment Groups"
    if not frappe.db.exists("Assessment Group", root_name):
        doc = frappe.get_doc(
            {
                "doctype": "Assessment Group",
                "assessment_group_name": root_name,
                "is_group": 1,
            }
        )
        doc.insert(ignore_permissions=True)
    return root_name


@contextlib.contextmanager
def _as_admin():
    """Temporarily run ORM writes as Administrator after portal RBAC has been verified."""
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        yield
    finally:
        frappe.set_user(prev_user)


# ---------------------------------------------------------------------------
# 1. Admin Exam Configuration & Scheduling
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_exam_setup():
    """Return Grading Scales, Assessment Criteria, Assessment Groups, and Scheduling options."""
    _require_role("admin")

    scales_raw = frappe.get_all(
        "Grading Scale",
        filters={"docstatus": ["!=", 2]},
        fields=["name", "grading_scale_name", "docstatus", "description"],
        order_by="grading_scale_name asc",
    )
    grading_scales = []
    for gs in scales_raw:
        grading_scales.append(
            {
                "name": gs.name,
                "grading_scale_name": gs.grading_scale_name,
                "docstatus": gs.docstatus,
                "description": gs.description or "",
                "intervals": _get_grading_intervals(gs.name),
            }
        )

    assessment_criteria = frappe.get_all(
        "Assessment Criteria",
        fields=["name", "assessment_criteria", "assessment_criteria_group"],
        order_by="assessment_criteria asc",
    )

    assessment_groups = frappe.get_all(
        "Assessment Group",
        fields=["name", "assessment_group_name", "is_group", "parent_assessment_group"],
        order_by="assessment_group_name asc",
    )

    sections = frappe.get_all(
        "Student Group",
        filters={"disabled": 0},
        fields=["name", "student_group_name", "program", "academic_year", "academic_term", "batch"],
        order_by="student_group_name asc",
    )

    programs_raw = frappe.get_all("Program", fields=["name", "program_name"], order_by="name asc")
    programs = []
    for p in programs_raw:
        p_courses = frappe.get_all(
            "Program Course",
            filters={"parent": p.name, "parenttype": "Program"},
            fields=["course", "course_name", "required"],
            order_by="idx asc",
        )
        programs.append(
            {
                "name": p.name,
                "program_name": p.program_name or p.name,
                "courses": p_courses,
            }
        )

    courses = frappe.get_all("Course", fields=["name", "course_name"], order_by="course_name asc")
    instructors = frappe.get_all(
        "Instructor",
        filters={"status": "Active"},
        fields=["name", "instructor_name", "department"],
        order_by="instructor_name asc",
    )
    rooms = frappe.get_all(
        "Classroom",
        fields=["name", "room_name", "seating_capacity"],
        order_by="room_name asc",
    )
    academic_years = frappe.get_all(
        "Academic Year",
        fields=["name", "year_start_date", "year_end_date"],
        order_by="year_start_date desc",
    )
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year", "term_start_date", "term_end_date"],
        order_by="term_start_date desc",
    )
    edu_settings = frappe.get_single("Education Settings")

    return {
        "grading_scales": grading_scales,
        "assessment_criteria": assessment_criteria,
        "assessment_groups": assessment_groups,
        "sections": sections,
        "programs": programs,
        "courses": courses,
        "instructors": instructors,
        "rooms": rooms,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "education_settings": {
            "current_academic_year": edu_settings.current_academic_year,
            "current_academic_term": edu_settings.current_academic_term,
            "school_name": edu_settings.school_college_name_abbreviation or "Demo University",
        },
    }


@frappe.whitelist(allow_guest=True)
def save_grading_scale(
    grading_scale_name: str,
    intervals=None,
    description: str = "",
    name: str | None = None,
):
    """Create or update a native submittable Grading Scale with Grading Scale Interval rows."""
    _require_role("admin")

    if isinstance(intervals, str):
        intervals = json.loads(intervals)
    intervals = intervals or []

    gs_name = (grading_scale_name or "").strip()
    if not gs_name:
        frappe.throw(_("Grading Scale Name is required"))
    if not intervals:
        frappe.throw(_("At least one grade interval is required"))

    has_zero = any(flt(i.get("threshold")) == 0.0 for i in intervals)
    if not has_zero:
        frappe.throw(_("Please define a grade interval with Threshold 0%"))

    target_name = name or (gs_name if frappe.db.exists("Grading Scale", gs_name) else None)

    if target_name and frappe.db.exists("Grading Scale", target_name):
        existing = frappe.get_doc("Grading Scale", target_name)
        if existing.docstatus == 1:
            existing.flags.ignore_permissions = True
            try:
                existing.cancel()
            except frappe.LinkExistsError:
                frappe.clear_messages()
                frappe.throw(
                    _(
                        "Grading Scale {0} is already used by exams, so it cannot be changed. "
                        "Save it under a new name instead."
                    ).format(existing.name)
                )
            doc = frappe.new_doc("Grading Scale")
            doc.grading_scale_name = gs_name
            doc.amended_from = existing.name
        else:
            doc = existing
            doc.grading_scale_name = gs_name
            doc.set("intervals", [])
    else:
        doc = frappe.new_doc("Grading Scale")
        doc.grading_scale_name = gs_name

    doc.description = description or ""
    for row in sorted(intervals, key=lambda x: flt(x.get("threshold")), reverse=True):
        code = (row.get("grade_code") or "").strip()
        if not code:
            frappe.throw(_("Grade Code is required for every interval"))
        doc.append(
            "intervals",
            {
                "grade_code": code,
                "threshold": flt(row.get("threshold")),
                "grade_description": row.get("grade_description") or "",
            },
        )

    with _as_admin():
        doc.flags.ignore_permissions = True
        doc.save()
        doc.submit()
    return {"name": doc.name, "grading_scale_name": doc.grading_scale_name, "docstatus": doc.docstatus}


@frappe.whitelist(allow_guest=True)
def save_assessment_criteria(assessment_criteria: str, assessment_criteria_group: str | None = None):
    """Create or update a native Assessment Criteria record."""
    _require_role("admin")
    crit_name = (assessment_criteria or "").strip()
    if not crit_name:
        frappe.throw(_("Assessment Criteria name is required"))

    if frappe.db.exists("Assessment Criteria", crit_name):
        doc = frappe.get_doc("Assessment Criteria", crit_name)
        if assessment_criteria_group is not None:
            doc.assessment_criteria_group = assessment_criteria_group or None
            doc.flags.ignore_permissions = True
            doc.save()
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Assessment Criteria",
                "assessment_criteria": crit_name,
                "assessment_criteria_group": assessment_criteria_group or None,
            }
        )
        doc.insert(ignore_permissions=True)
    return {"name": doc.name, "assessment_criteria": doc.assessment_criteria}


@frappe.whitelist(allow_guest=True)
def save_assessment_group(
    assessment_group_name: str,
    parent_assessment_group: str | None = None,
    is_group: int = 0,
):
    """Create a native Assessment Group under All Assessment Groups."""
    _require_role("admin")
    grp_name = (assessment_group_name or "").strip()
    if not grp_name:
        frappe.throw(_("Assessment Group name is required"))

    parent_grp = (parent_assessment_group or "").strip() or _ensure_root_assessment_group()
    if frappe.db.exists("Assessment Group", grp_name):
        doc = frappe.get_doc("Assessment Group", grp_name)
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Assessment Group",
                "assessment_group_name": grp_name,
                "parent_assessment_group": parent_grp,
                "is_group": cint(is_group),
            }
        )
        doc.insert(ignore_permissions=True)
    return {
        "name": doc.name,
        "assessment_group_name": doc.assessment_group_name,
        "parent_assessment_group": doc.parent_assessment_group,
    }


@frappe.whitelist(allow_guest=True)
def get_assessment_plans(
    program: str | None = None,
    student_group: str | None = None,
    assessment_group: str | None = None,
):
    """Role-scoped list of Assessment Plans with criteria breakdown and grading progress."""
    ctx = _get_token_payload()
    role = ctx.get("role")

    filters = {"docstatus": ["!=", 2]}
    if role == "student":
        sec = ctx.get("section")
        if not sec:
            return []
        filters["student_group"] = sec
        filters["docstatus"] = 1
    elif role == "teacher":
        filters["docstatus"] = 1
        if student_group and student_group != "All":
            filters["student_group"] = student_group
    elif role == "admin":
        if program and program != "All":
            filters["program"] = program
        if student_group and student_group != "All":
            filters["student_group"] = student_group
        if assessment_group and assessment_group != "All":
            filters["assessment_group"] = assessment_group
    else:
        frappe.throw(_("Unauthorized role"), exc=frappe.PermissionError)

    plans = frappe.get_all(
        "Assessment Plan",
        filters=filters,
        fields=[
            "name",
            "assessment_name",
            "student_group",
            "program",
            "course",
            "academic_year",
            "academic_term",
            "assessment_group",
            "grading_scale",
            "schedule_date",
            "from_time",
            "to_time",
            "room",
            "examiner",
            "examiner_name",
            "supervisor",
            "supervisor_name",
            "maximum_assessment_score",
            "docstatus",
        ],
        order_by="schedule_date desc, from_time asc",
    )

    teacher_sg_names = (
        _get_teacher_authorized_groups(ctx["profile_id"]) if role == "teacher" else None
    )

    course_cache = {}
    room_cache = {}
    sg_count_cache = {}
    out = []

    for p in plans:
        if role == "teacher" and not _is_teacher_authorized_for_plan(p, ctx["profile_id"], teacher_sg_names):
            continue

        if p.course not in course_cache:
            course_cache[p.course] = frappe.db.get_value("Course", p.course, "course_name") or p.course
        if p.room and p.room not in room_cache:
            room_cache[p.room] = frappe.db.get_value("Classroom", p.room, "room_name") or p.room
        if p.student_group not in sg_count_cache:
            sg_count_cache[p.student_group] = frappe.db.count(
                "Student Group Student", {"parent": p.student_group, "active": 1}
            )

        criteria_rows = frappe.get_all(
            "Assessment Plan Criteria",
            filters={"parent": p.name, "parenttype": "Assessment Plan"},
            fields=["assessment_criteria", "maximum_score"],
            order_by="idx asc",
        )

        total_students = sg_count_cache[p.student_group]
        results = frappe.get_all(
            "Assessment Result",
            filters={"assessment_plan": p.name, "docstatus": ["!=", 2]},
            fields=["docstatus"],
        )
        draft_count = sum(1 for r in results if r.docstatus == 0)
        published_count = sum(1 for r in results if r.docstatus == 1)
        graded_count = draft_count + published_count

        out.append(
            {
                "name": p.name,
                "assessment_name": p.assessment_name or f"{course_cache[p.course]} ({p.assessment_group})",
                "student_group": p.student_group,
                "program": p.program,
                "course": p.course,
                "course_name": course_cache[p.course],
                "academic_year": p.academic_year,
                "academic_term": p.academic_term,
                "assessment_group": p.assessment_group,
                "grading_scale": p.grading_scale,
                "schedule_date": str(p.schedule_date) if p.schedule_date else "",
                "from_time": _fmt_time(p.from_time),
                "to_time": _fmt_time(p.to_time),
                "room": p.room or "",
                "room_name": room_cache.get(p.room, "") if p.room else "",
                "examiner": p.examiner or "",
                "examiner_name": p.examiner_name or p.examiner or "",
                "supervisor": p.supervisor or "",
                "supervisor_name": p.supervisor_name or p.supervisor or "",
                "maximum_assessment_score": flt(p.maximum_assessment_score),
                "docstatus": p.docstatus,
                "criteria": criteria_rows,
                "total_students": total_students,
                "graded_count": graded_count,
                "draft_count": draft_count,
                "published_count": published_count,
                "pending_count": max(total_students - graded_count, 0),
            }
        )

    return out


@frappe.whitelist(allow_guest=True)
def save_assessment_plan(
    student_group: str,
    course: str,
    assessment_group: str,
    grading_scale: str,
    schedule_date: str,
    from_time: str,
    to_time: str,
    maximum_assessment_score: float,
    assessment_criteria=None,
    assessment_name: str | None = None,
    examiner: str | None = None,
    supervisor: str | None = None,
    room: str | None = None,
    name: str | None = None,
    submit: int = 1,
):
    """Create or update and submit a native Assessment Plan."""
    _require_role("admin")

    if isinstance(assessment_criteria, str):
        assessment_criteria = json.loads(assessment_criteria)
    assessment_criteria = assessment_criteria or []

    if not student_group or not course or not assessment_group or not grading_scale:
        frappe.throw(_("Section, Course, Assessment Group, and Grading Scale are required"))
    if not schedule_date or not from_time or not to_time:
        frappe.throw(_("Exam Date, From Time, and To Time are required"))
    if not assessment_criteria:
        frappe.throw(_("At least one Assessment Criteria row is required"))

    sg_info = frappe.db.get_value(
        "Student Group",
        student_group,
        ["program", "academic_year", "academic_term"],
        as_dict=True,
    )
    if not sg_info:
        frappe.throw(_("Student Group {0} not found").format(student_group))

    edu = frappe.get_single("Education Settings")
    max_score = flt(maximum_assessment_score)
    crit_sum = sum(flt(c.get("maximum_score")) for c in assessment_criteria)
    if max_score <= 0:
        max_score = crit_sum
    if abs(crit_sum - max_score) > 0.001:
        frappe.throw(
            _("Sum of criteria maximum scores ({0}) must equal Maximum Assessment Score ({1})").format(
                crit_sum, max_score
            )
        )

    if name and frappe.db.exists("Assessment Plan", name):
        doc = frappe.get_doc("Assessment Plan", name)
        if doc.docstatus != 0:
            frappe.throw(_("Cannot edit a submitted or cancelled Assessment Plan"))
        doc.set("assessment_criteria", [])
    else:
        doc = frappe.new_doc("Assessment Plan")

    course_name = frappe.db.get_value("Course", course, "course_name") or course
    doc.assessment_name = (assessment_name or "").strip() or f"{course_name} - {assessment_group}"
    doc.student_group = student_group
    doc.program = sg_info.program
    doc.academic_year = sg_info.academic_year or edu.current_academic_year
    doc.academic_term = sg_info.academic_term or edu.current_academic_term
    doc.course = course
    doc.assessment_group = assessment_group
    doc.grading_scale = grading_scale
    doc.schedule_date = str(getdate(schedule_date))
    doc.from_time = _normalize_time(from_time)
    doc.to_time = _normalize_time(to_time)
    doc.room = room or None
    doc.examiner = examiner or None
    doc.supervisor = supervisor or None
    doc.maximum_assessment_score = max_score

    for c in assessment_criteria:
        doc.append(
            "assessment_criteria",
            {
                "assessment_criteria": c.get("assessment_criteria"),
                "maximum_score": flt(c.get("maximum_score")),
            },
        )

    with _as_admin():
        doc.flags.ignore_permissions = True
        doc.save()
        if cint(submit):
            doc.submit()

    return {
        "name": doc.name,
        "assessment_name": doc.assessment_name,
        "docstatus": doc.docstatus,
        "schedule_date": str(doc.schedule_date),
    }


@frappe.whitelist(allow_guest=True)
def cancel_assessment_plan(name: str):
    """Cancel a submitted Assessment Plan or delete a draft one."""
    _require_role("admin")
    if not name or not frappe.db.exists("Assessment Plan", name):
        frappe.throw(_("Assessment Plan not found"))

    with _as_admin():
        doc = frappe.get_doc("Assessment Plan", name)
        doc.flags.ignore_permissions = True
        if doc.docstatus == 1:
            doc.cancel()
            return {"name": doc.name, "status": "cancelled"}
        elif doc.docstatus == 0:
            doc.delete()
            return {"name": name, "status": "deleted"}
        return {"name": doc.name, "status": "already_cancelled"}


# ---------------------------------------------------------------------------
# 2. Teacher Bulk Gradebook
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_gradebook_plans():
    """Return submitted Assessment Plans assigned to the logged-in Teacher."""
    _require_role("teacher")
    return get_assessment_plans()


@frappe.whitelist(allow_guest=True)
def get_gradebook_sheet(assessment_plan: str):
    """Return criteria, grading scale intervals, and student rows for bulk grading."""
    ctx = _require_role("teacher")
    if not assessment_plan or not frappe.db.exists("Assessment Plan", assessment_plan):
        frappe.throw(_("Assessment Plan not found"))

    plan = frappe.get_doc("Assessment Plan", assessment_plan)
    _verify_teacher_plan_access(plan, ctx["profile_id"])

    if plan.docstatus != 1:
        frappe.throw(_("Assessment Plan must be submitted before grading"))

    course_name = frappe.db.get_value("Course", plan.course, "course_name") or plan.course
    room_name = (
        frappe.db.get_value("Classroom", plan.room, "room_name") or plan.room
        if plan.room
        else ""
    )
    intervals = _get_grading_intervals(plan.grading_scale)

    criteria = [
        {
            "assessment_criteria": c.assessment_criteria,
            "maximum_score": flt(c.maximum_score),
        }
        for c in plan.assessment_criteria
    ]

    sg_students = frappe.get_all(
        "Student Group Student",
        filters={"parent": plan.student_group, "parenttype": "Student Group", "active": 1},
        fields=["student", "student_name", "group_roll_number"],
        order_by="group_roll_number asc, student_name asc",
    )

    existing_results = frappe.get_all(
        "Assessment Result",
        filters={"assessment_plan": plan.name, "docstatus": ["!=", 2]},
        fields=["name", "student", "docstatus", "total_score", "maximum_score", "grade", "comment"],
    )
    res_by_student = {r.student: r for r in existing_results}
    res_names = [r.name for r in existing_results]

    details_by_res = {}
    if res_names:
        all_details = frappe.get_all(
            "Assessment Result Detail",
            filters={"parent": ["in", res_names], "parenttype": "Assessment Result"},
            fields=["parent", "assessment_criteria", "score", "maximum_score", "grade"],
        )
        for d in all_details:
            details_by_res.setdefault(d.parent, {})[d.assessment_criteria] = flt(d.score)

    rows = []
    for idx, st in enumerate(sg_students):
        res = res_by_student.get(st.student)
        scores = {}
        if res:
            res_scores = details_by_res.get(res.name, {})
            for c in criteria:
                cn = c["assessment_criteria"]
                scores[cn] = res_scores.get(cn, None)
            status_label = "Published" if res.docstatus == 1 else "Draft"
        else:
            for c in criteria:
                scores[c["assessment_criteria"]] = None
            status_label = "Not Graded"

        rows.append(
            {
                "student": st.student,
                "student_name": st.student_name,
                "roll_number": st.group_roll_number or (idx + 1),
                "result_name": res.name if res else None,
                "docstatus": res.docstatus if res else -1,
                "status_label": status_label,
                "scores": scores,
                "total_score": flt(res.total_score) if res else 0.0,
                "grade": res.grade if res else "",
                "comment": (res.comment or "") if res else "",
            }
        )

    return {
        "plan": {
            "name": plan.name,
            "assessment_name": plan.assessment_name or f"{course_name} ({plan.assessment_group})",
            "student_group": plan.student_group,
            "program": plan.program,
            "course": plan.course,
            "course_name": course_name,
            "assessment_group": plan.assessment_group,
            "grading_scale": plan.grading_scale,
            "schedule_date": str(plan.schedule_date) if plan.schedule_date else "",
            "from_time": _fmt_time(plan.from_time),
            "to_time": _fmt_time(plan.to_time),
            "room_name": room_name,
            "maximum_assessment_score": flt(plan.maximum_assessment_score),
        },
        "criteria": criteria,
        "intervals": intervals,
        "students": rows,
    }


@frappe.whitelist(allow_guest=True)
def save_gradebook_scores(assessment_plan: str, rows=None, action: str = "draft"):
    """Bulk save or publish Assessment Result records for an Assessment Plan."""
    ctx = _require_role("teacher")
    if isinstance(rows, str):
        rows = json.loads(rows)
    rows = rows or []

    if action not in ("draft", "publish"):
        frappe.throw(_("Action must be 'draft' or 'publish'"))
    if not assessment_plan or not frappe.db.exists("Assessment Plan", assessment_plan):
        frappe.throw(_("Assessment Plan not found"))

    plan = frappe.get_doc("Assessment Plan", assessment_plan)
    _verify_teacher_plan_access(plan, ctx["profile_id"])
    if plan.docstatus != 1:
        frappe.throw(_("Assessment Plan must be submitted before grading"))

    criteria_max = {c.assessment_criteria: flt(c.maximum_score) for c in plan.assessment_criteria}
    created = 0
    updated = 0
    amended = 0
    published = 0

    with _as_admin():
        for row in rows:
            student = row.get("student")
            scores_map = row.get("scores") or {}
            comment = (row.get("comment") or "").strip()

            if not student:
                continue

            # Skip completely unentered rows
            has_any_score = any(
                scores_map.get(c_name) is not None and scores_map.get(c_name) != ""
                for c_name in criteria_max
            )
            if not has_any_score:
                continue

            details_payload = []
            for c_name, max_sc in criteria_max.items():
                raw_val = scores_map.get(c_name)
                val = flt(raw_val) if raw_val is not None and raw_val != "" else 0.0
                if val < 0 or val > max_sc:
                    frappe.throw(
                        _("Score {0} for {1} ({2}) must be between 0 and {3}").format(
                            val, student, c_name, max_sc
                        )
                    )
                details_payload.append({"assessment_criteria": c_name, "score": val})

            existing_name = frappe.db.get_value(
                "Assessment Result",
                {"student": student, "assessment_plan": plan.name, "docstatus": ["!=", 2]},
                "name",
            )

            if existing_name:
                doc = frappe.get_doc("Assessment Result", existing_name)
                if doc.docstatus == 0:
                    doc.set("details", [])
                    for d in details_payload:
                        doc.append("details", d)
                    doc.comment = comment
                    doc.flags.ignore_permissions = True
                    doc.save()
                    updated += 1
                    if action == "publish":
                        doc.submit()
                        published += 1
                elif doc.docstatus == 1:
                    current_scores = {d.assessment_criteria: flt(d.score) for d in doc.details}
                    scores_changed = any(
                        abs(current_scores.get(d["assessment_criteria"], -1) - d["score"]) > 0.001
                        for d in details_payload
                    )
                    comment_changed = (doc.comment or "").strip() != comment
                    if scores_changed or comment_changed:
                        doc.flags.ignore_permissions = True
                        doc.cancel()
                        new_doc = frappe.new_doc("Assessment Result")
                        new_doc.assessment_plan = plan.name
                        new_doc.student = student
                        new_doc.student_group = plan.student_group
                        new_doc.program = plan.program
                        new_doc.course = plan.course
                        new_doc.academic_year = plan.academic_year
                        new_doc.academic_term = plan.academic_term
                        new_doc.assessment_group = plan.assessment_group
                        new_doc.grading_scale = plan.grading_scale
                        new_doc.maximum_score = flt(plan.maximum_assessment_score)
                        new_doc.comment = comment
                        new_doc.amended_from = doc.name
                        for d in details_payload:
                            new_doc.append("details", d)
                        new_doc.flags.ignore_permissions = True
                        new_doc.insert()
                        amended += 1
                        if action == "publish":
                            new_doc.submit()
                            published += 1
            else:
                doc = frappe.new_doc("Assessment Result")
                doc.assessment_plan = plan.name
                doc.student = student
                doc.student_group = plan.student_group
                doc.program = plan.program
                doc.course = plan.course
                doc.academic_year = plan.academic_year
                doc.academic_term = plan.academic_term
                doc.assessment_group = plan.assessment_group
                doc.grading_scale = plan.grading_scale
                doc.maximum_score = flt(plan.maximum_assessment_score)
                doc.comment = comment
                for d in details_payload:
                    doc.append("details", d)
                doc.flags.ignore_permissions = True
                doc.insert()
                created += 1
                if action == "publish":
                    doc.submit()
                    published += 1

    return {
        "action": action,
        "created": created,
        "updated": updated,
        "amended": amended,
        "published": published,
    }


# ---------------------------------------------------------------------------
# 3. Student Grades & Official Transcript
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_student_grades():
    """Return logged-in Student's published (docstatus=1) Assessment Results & Transcript data."""
    ctx = _require_role("student")
    student_id = ctx["profile_id"]
    section = ctx.get("section")
    today_str = today()

    # Strictly docstatus = 1 ONLY
    raw_results = frappe.get_all(
        "Assessment Result",
        filters={"student": student_id, "docstatus": 1},
        fields=[
            "name",
            "assessment_plan",
            "program",
            "course",
            "academic_year",
            "academic_term",
            "student_group",
            "assessment_group",
            "grading_scale",
            "maximum_score",
            "total_score",
            "grade",
            "comment",
        ],
        order_by="creation desc",
    )

    res_names = [r.name for r in raw_results]
    details_by_res = {}
    if res_names:
        all_details = frappe.get_all(
            "Assessment Result Detail",
            filters={"parent": ["in", res_names], "parenttype": "Assessment Result"},
            fields=["parent", "assessment_criteria", "maximum_score", "score", "grade"],
            order_by="idx asc",
        )
        for d in all_details:
            details_by_res.setdefault(d.parent, []).append(
                {
                    "assessment_criteria": d.assessment_criteria,
                    "maximum_score": flt(d.maximum_score),
                    "score": flt(d.score),
                    "grade": d.grade,
                }
            )

    course_cache = {}
    plan_cache = {}
    term_cache = {}
    scales_used = set()
    results = []

    for r in raw_results:
        if r.course not in course_cache:
            course_cache[r.course] = frappe.db.get_value("Course", r.course, "course_name") or r.course
        if r.assessment_plan not in plan_cache:
            plan_cache[r.assessment_plan] = frappe.db.get_value(
                "Assessment Plan",
                r.assessment_plan,
                ["assessment_name", "schedule_date"],
                as_dict=True,
            ) or {}
        if r.academic_term and r.academic_term not in term_cache:
            term_cache[r.academic_term] = (
                frappe.db.get_value("Academic Term", r.academic_term, "term_name") or r.academic_term
            )
        if r.grading_scale:
            scales_used.add(r.grading_scale)

        max_sc = flt(r.maximum_score) or 100.0
        tot_sc = flt(r.total_score)
        pct = round((tot_sc / max_sc) * 100.0, 1) if max_sc else 0.0
        gp = _grade_point_for(r.grade or "", pct)
        passed = (r.grade != "F") and (pct >= 40.0)
        p_info = plan_cache[r.assessment_plan]

        results.append(
            {
                "name": r.name,
                "assessment_plan": r.assessment_plan,
                "assessment_name": p_info.get("assessment_name") or f"{course_cache[r.course]} ({r.assessment_group})",
                "schedule_date": str(p_info.get("schedule_date") or ""),
                "program": r.program,
                "course": r.course,
                "course_name": course_cache[r.course],
                "academic_year": r.academic_year,
                "academic_term": r.academic_term,
                "academic_term_label": term_cache.get(r.academic_term, r.academic_term or ""),
                "assessment_group": r.assessment_group,
                "grading_scale": r.grading_scale,
                "maximum_score": max_sc,
                "total_score": tot_sc,
                "percentage": pct,
                "grade": r.grade or "",
                "grade_point": gp,
                "passed": passed,
                "comment": r.comment or "",
                "details": details_by_res.get(r.name, []),
            }
        )

    total_graded = len(results)
    avg_pct = round(sum(r["percentage"] for r in results) / total_graded, 1) if total_graded else 0.0
    gpa = round((avg_pct / 100.0) * 10.0, 2) if total_graded else 0.0
    courses_passed = sum(1 for r in results if r["passed"])

    # Upcoming Exams for student's section
    upcoming_exams = []
    if section:
        up_raw = frappe.get_all(
            "Assessment Plan",
            filters={"student_group": section, "docstatus": 1, "schedule_date": [">=", today_str]},
            fields=[
                "name",
                "assessment_name",
                "course",
                "assessment_group",
                "schedule_date",
                "from_time",
                "to_time",
                "room",
                "maximum_assessment_score",
            ],
            order_by="schedule_date asc, from_time asc",
        )
        for ex in up_raw:
            c_name = course_cache.get(ex.course) or frappe.db.get_value("Course", ex.course, "course_name") or ex.course
            r_name = frappe.db.get_value("Classroom", ex.room, "room_name") or ex.room if ex.room else ""
            upcoming_exams.append(
                {
                    "name": ex.name,
                    "assessment_name": ex.assessment_name or c_name,
                    "course": ex.course,
                    "course_name": c_name,
                    "assessment_group": ex.assessment_group,
                    "schedule_date": str(ex.schedule_date),
                    "from_time": _fmt_time(ex.from_time),
                    "to_time": _fmt_time(ex.to_time),
                    "room_name": r_name,
                    "maximum_assessment_score": flt(ex.maximum_assessment_score),
                }
            )

    # Grading scale legend for Transcript
    legend_scale = next(iter(scales_used), "Standard Grading")
    grading_legend = _get_grading_intervals(legend_scale)

    student_doc = frappe.db.get_value(
        "Student",
        student_id,
        ["name", "student_name", "student_email_id", "joining_date"],
        as_dict=True,
    ) or {}
    edu = frappe.get_single("Education Settings")
    term_label = (
        frappe.db.get_value("Academic Term", edu.current_academic_term, "term_name")
        or edu.current_academic_term
        or "Fall 2026"
    )

    return {
        "student": {
            "id": student_id,
            "name": student_doc.get("student_name") or ctx.get("full_name"),
            "email": student_doc.get("student_email_id") or ctx.get("user"),
            "program": ctx.get("program") or "",
            "section": section or "",
            "joining_date": str(student_doc.get("joining_date") or ""),
        },
        "institution": {
            "name": edu.school_college_name_abbreviation or "Demo University",
            "academic_year": edu.current_academic_year or "2026-27",
            "academic_term": edu.current_academic_term or "",
            "academic_term_label": term_label,
        },
        "summary": {
            "average_percentage": avg_pct,
            "gpa": gpa,
            "courses_passed": courses_passed,
            "total_graded": total_graded,
            "upcoming_exams_count": len(upcoming_exams),
        },
        "results": results,
        "upcoming_exams": upcoming_exams,
        "grading_legend": grading_legend,
    }


# ---------------------------------------------------------------------------
# 4. Admin Performance Analytics & Batch Term Promotion
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_exam_analytics(
    program: str | None = None,
    student_group: str | None = None,
    assessment_group: str | None = None,
):
    """Campus-wide exam analytics: pass rate, grade distribution, course breakdown, at-risk students."""
    _require_role("admin")

    filters = {"docstatus": 1}
    if program and program != "All":
        filters["program"] = program
    if student_group and student_group != "All":
        filters["student_group"] = student_group
    if assessment_group and assessment_group != "All":
        filters["assessment_group"] = assessment_group

    results = frappe.get_all(
        "Assessment Result",
        filters=filters,
        fields=[
            "name",
            "student",
            "student_name",
            "student_group",
            "program",
            "course",
            "assessment_group",
            "total_score",
            "maximum_score",
            "grade",
        ],
    )

    total_results = len(results)
    if not total_results:
        return {
            "kpis": {
                "total_results": 0,
                "pass_rate": 0.0,
                "avg_percentage": 0.0,
                "at_risk_count": 0,
            },
            "grade_distribution": [{"grade": g, "count": 0} for g in GRADE_ORDER],
            "course_breakdown": [],
            "top_performers": [],
            "at_risk_students": [],
        }

    grade_counts = {g: 0 for g in GRADE_ORDER}
    course_stats = {}
    student_stats = {}
    pass_count = 0
    pct_sum = 0.0
    course_cache = {}

    for r in results:
        max_sc = flt(r.maximum_score) or 100.0
        pct = round((flt(r.total_score) / max_sc) * 100.0, 1)
        pct_sum += pct
        passed = (r.grade != "F") and (pct >= 40.0)
        if passed:
            pass_count += 1

        g_code = r.grade or "F"
        grade_counts[g_code] = grade_counts.get(g_code, 0) + 1

        if r.course not in course_cache:
            course_cache[r.course] = frappe.db.get_value("Course", r.course, "course_name") or r.course

        cs = course_stats.setdefault(
            r.course,
            {
                "course": r.course,
                "course_name": course_cache[r.course],
                "pcts": [],
                "passed": 0,
            },
        )
        cs["pcts"].append(pct)
        if passed:
            cs["passed"] += 1

        ss = student_stats.setdefault(
            r.student,
            {
                "student": r.student,
                "student_name": r.student_name or r.student,
                "student_group": r.student_group or "",
                "program": r.program or "",
                "pcts": [],
                "failed_courses": [],
            },
        )
        ss["pcts"].append(pct)
        if not passed:
            ss["failed_courses"].append(course_cache[r.course])

    course_breakdown = []
    for cs in course_stats.values():
        n = len(cs["pcts"])
        course_breakdown.append(
            {
                "course": cs["course"],
                "course_name": cs["course_name"],
                "graded_count": n,
                "avg_pct": round(sum(cs["pcts"]) / n, 1),
                "pass_rate": round((cs["passed"] / n) * 100.0, 1),
                "highest_pct": max(cs["pcts"]),
                "lowest_pct": min(cs["pcts"]),
            }
        )
    course_breakdown.sort(key=lambda x: x["course_name"])

    student_summaries = []
    for ss in student_stats.values():
        n = len(ss["pcts"])
        avg_s = round(sum(ss["pcts"]) / n, 1)
        student_summaries.append(
            {
                "student": ss["student"],
                "student_name": ss["student_name"],
                "student_group": ss["student_group"],
                "program": ss["program"],
                "graded_count": n,
                "avg_pct": avg_s,
                "failed_courses": ss["failed_courses"],
                "is_at_risk": bool(ss["failed_courses"]) or avg_s < 40.0,
            }
        )

    top_performers = sorted(student_summaries, key=lambda x: x["avg_pct"], reverse=True)[:5]
    at_risk_students = sorted(
        [s for s in student_summaries if s["is_at_risk"]],
        key=lambda x: x["avg_pct"],
    )

    grade_distribution = [{"grade": g, "count": grade_counts.get(g, 0)} for g in GRADE_ORDER]
    for g, cnt in grade_counts.items():
        if g not in GRADE_ORDER:
            grade_distribution.append({"grade": g, "count": cnt})

    return {
        "kpis": {
            "total_results": total_results,
            "pass_rate": round((pass_count / total_results) * 100.0, 1),
            "avg_percentage": round(pct_sum / total_results, 1),
            "at_risk_count": len(at_risk_students),
        },
        "grade_distribution": grade_distribution,
        "course_breakdown": course_breakdown,
        "top_performers": top_performers,
        "at_risk_students": at_risk_students,
    }


@frappe.whitelist(allow_guest=True)
def get_promotion_candidates(
    academic_year: str,
    program: str,
    academic_term: str | None = None,
    student_group: str | None = None,
    target_academic_year: str | None = None,
    target_academic_term: str | None = None,
    target_program: str | None = None,
):
    """Return enrolled students with attendance % and exam status for batch term promotion."""
    _require_role("admin")

    if not academic_year or not program:
        frappe.throw(_("Source Academic Year and Program are required"))

    enroll_filters = {
        "academic_year": academic_year,
        "program": program,
        "docstatus": 1,
    }
    if academic_term and academic_term != "All":
        enroll_filters["academic_term"] = academic_term

    enrollments = frappe.get_all(
        "Program Enrollment",
        filters=enroll_filters,
        fields=["student", "student_name", "student_batch_name"],
        order_by="student_name asc",
    )

    group_students = None
    if student_group and student_group != "All":
        group_students = set(
            frappe.get_all(
                "Student Group Student",
                filters={"parent": student_group, "parenttype": "Student Group", "active": 1},
                pluck="student",
            )
        )

    t_year = target_academic_year or academic_year
    t_prog = target_program or program

    seen = set()
    candidates = []
    for enr in enrollments:
        st_id = enr.student
        if st_id in seen:
            continue
        seen.add(st_id)
        if group_students is not None and st_id not in group_students:
            continue

        # Check enabled
        if not frappe.db.get_value("Student", st_id, "enabled"):
            continue

        section = frappe.db.get_value(
            "Student Group Student",
            {"student": st_id, "active": 1, "parenttype": "Student Group"},
            "parent",
        )

        # Attendance %
        att_rows = frappe.get_all(
            "Student Attendance",
            filters={"student": st_id, "docstatus": 1},
            fields=["status"],
        )
        att_pct = (
            round((sum(1 for a in att_rows if a.status == "Present") / len(att_rows)) * 100.0, 1)
            if att_rows
            else 0.0
        )

        # Exam average & pass status
        res_rows = frappe.get_all(
            "Assessment Result",
            filters={"student": st_id, "docstatus": 1},
            fields=["total_score", "maximum_score", "grade"],
        )
        if res_rows:
            exam_avg = round(
                sum((flt(r.total_score) / (flt(r.maximum_score) or 100.0)) * 100.0 for r in res_rows)
                / len(res_rows),
                1,
            )
            failed_count = sum(
                1
                for r in res_rows
                if r.grade == "F" or ((flt(r.total_score) / (flt(r.maximum_score) or 100.0)) * 100.0) < 40.0
            )
            exam_status = "Pass" if failed_count == 0 else "Needs Review"
        else:
            exam_avg = 0.0
            failed_count = 0
            exam_status = "No Results"

        dup_filters = {
            "student": st_id,
            "program": t_prog,
            "academic_year": t_year,
            "docstatus": 1,
        }
        if target_academic_term:
            dup_filters["academic_term"] = target_academic_term
        already_enrolled = bool(frappe.db.exists("Program Enrollment", dup_filters))

        candidates.append(
            {
                "student": st_id,
                "student_name": enr.student_name,
                "section": section or "",
                "batch": enr.student_batch_name or "",
                "attendance_pct": att_pct,
                "exam_avg_pct": exam_avg,
                "graded_count": len(res_rows),
                "exam_status": exam_status,
                "already_enrolled_target": already_enrolled,
            }
        )

    return candidates


@frappe.whitelist(allow_guest=True)
def promote_students_batch(
    students=None,
    target_academic_year: str = "",
    target_academic_term: str = "",
    target_program: str = "",
    target_student_group: str | None = None,
    enrollment_date: str | None = None,
):
    """Create and submit native Program Enrollment records (with courses) in batch."""
    _require_role("admin")

    if isinstance(students, str):
        students = json.loads(students)
    students = students or []

    if not students:
        frappe.throw(_("Select at least one student to promote"))
    if not target_academic_year or not target_program:
        frappe.throw(_("Target Academic Year and Target Program are required"))

    program_courses = frappe.get_all(
        "Program Course",
        filters={"parent": target_program, "parenttype": "Program"},
        fields=["course", "course_name"],
        order_by="idx asc",
    )

    enr_date = str(getdate(enrollment_date)) if enrollment_date else today()
    created_enrollments = []
    skipped_students = []
    promoted_students = []

    target_sg_doc = None
    existing_sg_members = set()
    if target_student_group and target_student_group != "Keep Existing":
        if frappe.db.exists("Student Group", target_student_group):
            target_sg_doc = frappe.get_doc("Student Group", target_student_group)
            # A returning student may still have an inactive row here; it is replaced below
            promoting = {i.get("student") if isinstance(i, dict) else i for i in students}
            target_sg_doc.students = [
                s for s in target_sg_doc.students if s.active or s.student not in promoting
            ]
            existing_sg_members = {s.student for s in target_sg_doc.students}

    with _as_admin():
        for item in students:
            st_id = item.get("student") if isinstance(item, dict) else item
            if not st_id:
                continue

            dup_filters = {
                "student": st_id,
                "program": target_program,
                "academic_year": target_academic_year,
                "docstatus": 1,
            }
            if target_academic_term:
                dup_filters["academic_term"] = target_academic_term

            if frappe.db.exists("Program Enrollment", dup_filters):
                skipped_students.append(st_id)
                continue

            promoted_students.append(st_id)
            st_name = frappe.db.get_value("Student", st_id, "student_name") or st_id
            pe = frappe.new_doc("Program Enrollment")
            pe.student = st_id
            pe.student_name = st_name
            pe.program = target_program
            pe.academic_year = target_academic_year
            pe.academic_term = target_academic_term or None
            pe.enrollment_date = enr_date

            for pc in program_courses:
                pe.append(
                    "courses",
                    {
                        "course": pc.course,
                        "course_name": pc.course_name
                        or frappe.db.get_value("Course", pc.course, "course_name")
                        or pc.course,
                    },
                )

            pe.flags.ignore_permissions = True
            pe.insert()
            pe.submit()
            created_enrollments.append(pe.name)

            if target_sg_doc and st_id not in existing_sg_members:
                target_sg_doc.append(
                    "students",
                    {
                        "student": st_id,
                        "student_name": st_name,
                        "active": 1,
                    },
                )
                existing_sg_members.add(st_id)

        if target_sg_doc and created_enrollments:
            target_sg_doc.flags.ignore_permissions = True
            target_sg_doc.save()

            # They have moved on, so take them off the rosters of their previous sections
            frappe.db.set_value(
                "Student Group Student",
                {
                    "student": ["in", promoted_students],
                    "parenttype": "Student Group",
                    "parent": ["!=", target_sg_doc.name],
                },
                "active",
                0,
                update_modified=False,
            )

    return {
        "created_count": len(created_enrollments),
        "skipped_count": len(skipped_students),
        "created_enrollments": created_enrollments,
        "skipped_students": skipped_students,
    }
