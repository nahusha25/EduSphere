import csv
import io
from calendar import monthrange
from contextlib import contextmanager
from datetime import date as dt_date

import frappe
from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday
from frappe import _
from frappe.utils import date_diff, flt, getdate, today

from education.education.doctype.student_attendance.student_attendance import (
    get_holiday_list,
)

VALID_ATTENDANCE_STATUSES = ("Present", "Absent", "Leave")


def _require_roles(*allowed_roles: str) -> dict:
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    if ctx.get("role") not in allowed_roles:
        frappe.throw(
            _("Access denied: requires {0} role").format(" or ".join(allowed_roles)),
            exc=frappe.PermissionError,
        )
    return ctx


def _get_teacher_sections(instructor_id: str) -> list[str]:
    sg_names = frappe.get_all(
        "Student Group Instructor",
        filters={"instructor": instructor_id, "parenttype": "Student Group"},
        pluck="parent",
    )
    return sorted(set(sg_names))


def _get_freeze_date() -> str | None:
    freeze = frappe.db.get_single_value("Education Settings", "attendance_freeze_date")
    if not freeze or str(freeze) == "None":
        return None
    return str(freeze)


def _is_date_frozen(target_date: str) -> tuple[bool, str | None]:
    freeze = _get_freeze_date()
    if freeze:
        freeze_dt = getdate(freeze)
        if freeze_dt and getdate(target_date) <= freeze_dt:
            return True, str(freeze_dt)
    return False, None


def _is_holiday_safe(target_date: str) -> bool:
    try:
        holiday_list = get_holiday_list()
        return bool(is_holiday(holiday_list, target_date))
    except Exception:
        return False


def _ensure_teacher_section_access(ctx: dict, student_group: str, course_schedule: str | None = None):
    if ctx["role"] == "admin":
        return
    if ctx["role"] != "teacher":
        frappe.throw(_("Access denied"), exc=frappe.PermissionError)
    # A teacher may always open the classes they are scheduled to teach
    if course_schedule and (
        frappe.db.get_value("Course Schedule", course_schedule, "instructor") == ctx["profile_id"]
    ):
        return
    allowed = _get_teacher_sections(ctx["profile_id"])
    if student_group not in allowed:
        frappe.throw(
            _("Access denied: you are not assigned to section {0}").format(student_group),
            exc=frappe.PermissionError,
        )


def _get_leave_status_and_remark(leave_name: str, docstatus: int) -> tuple[str, str]:
    latest_comment = frappe.db.get_value(
        "Comment",
        {
            "reference_doctype": "Student Leave Application",
            "reference_name": leave_name,
            "comment_type": "Comment",
        },
        "content",
        order_by="creation desc",
    ) or ""
    if docstatus == 0:
        return "Pending", ""
    if docstatus == 1:
        return "Approved", latest_comment
    if "Withdrawn by student" in latest_comment:
        return "Cancelled", latest_comment
    return "Rejected", latest_comment


@contextmanager
def _as_system_user():
    prev_user = frappe.session.user
    prev_ignore = frappe.flags.ignore_permissions
    frappe.set_user("Administrator")
    frappe.flags.ignore_permissions = True
    try:
        yield
    finally:
        frappe.flags.ignore_permissions = prev_ignore
        frappe.set_user(prev_user)


def _get_student_primary_section(student_id: str) -> str:
    return (
        frappe.db.get_value(
            "Student Group Student",
            {"student": student_id, "active": 1, "parenttype": "Student Group"},
            "parent",
        )
        or ""
    )


# ---------------------------------------------------------------------------
# Teacher Attendance Marking
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_teacher_attendance_options(date: str | None = None, schedule: str | None = None):
    """Return teacher's assigned sections & scheduled sessions for a date (supports ?schedule= deep-link)."""
    ctx = _require_roles("teacher", "admin")

    selected_schedule = None
    target_date = str(getdate(date)) if date else today()

    if schedule and frappe.db.exists("Course Schedule", schedule):
        cs = frappe.db.get_value(
            "Course Schedule",
            schedule,
            ["name", "student_group", "course", "instructor", "schedule_date", "from_time", "to_time", "room"],
            as_dict=True,
        )
        if cs:
            _ensure_teacher_section_access(ctx, cs.student_group, cs.name)
            target_date = str(cs.schedule_date)
            selected_schedule = cs

    if ctx["role"] == "teacher":
        sg_names = _get_teacher_sections(ctx["profile_id"])
        if selected_schedule and selected_schedule.student_group not in sg_names:
            sg_names.append(selected_schedule.student_group)
    else:
        sg_names = frappe.get_all("Student Group", pluck="name", order_by="student_group_name asc")

    sections = []
    if sg_names:
        sections = frappe.get_all(
            "Student Group",
            filters={"name": ["in", sg_names]},
            fields=["name", "student_group_name", "program", "academic_year"],
            order_by="student_group_name asc",
        )

    cs_filters = {"schedule_date": target_date}
    if ctx["role"] == "teacher":
        cs_filters["instructor"] = ctx["profile_id"]
    elif sg_names:
        cs_filters["student_group"] = ["in", sg_names]

    schedules = frappe.get_all(
        "Course Schedule",
        filters=cs_filters,
        fields=["name", "student_group", "course", "instructor", "instructor_name", "schedule_date", "from_time", "to_time", "room"],
        order_by="from_time asc",
    )
    schedule_names = [s["name"] for s in schedules]
    schedule_groups = list({s["student_group"] for s in schedules if s.get("student_group")})
    marked_schedules = set()
    marked_groups = set()
    if schedule_names:
        marked_schedules = set(
            frappe.get_all(
                "Student Attendance",
                filters={"course_schedule": ["in", schedule_names], "docstatus": ["<", 2]},
                pluck="course_schedule",
                order_by="creation desc",
            )
        )
    if schedule_groups:
        marked_groups = set(
            frappe.get_all(
                "Student Attendance",
                filters={
                    "student_group": ["in", schedule_groups],
                    "date": target_date,
                    "course_schedule": ["in", ["", None]],
                    # Records created by an approved leave do not mean the class was marked
                    "leave_application": ["is", "not set"],
                    "docstatus": ["<", 2],
                },
                pluck="student_group",
                order_by="creation desc",
            )
        )

    for s in schedules:
        s["course_name"] = frappe.db.get_value("Course", s["course"], "course_name") or s["course"]
        s["room_name"] = frappe.db.get_value("Classroom", s["room"], "room_name") or s["room"]
        s["from_time"] = str(s["from_time"])[:5]
        s["to_time"] = str(s["to_time"])[:5]
        s["attendance_marked"] = (s["name"] in marked_schedules) or (s["student_group"] in marked_groups)

    is_frozen, freeze_date = _is_date_frozen(target_date)

    return {
        "date": target_date,
        "sections": sections,
        "schedules": schedules,
        "selected_schedule": selected_schedule.name if selected_schedule else "",
        "selected_student_group": selected_schedule.student_group if selected_schedule else (sections[0]["name"] if sections else ""),
        "is_frozen": is_frozen,
        "freeze_date": freeze_date,
        "is_holiday": _is_holiday_safe(target_date),
    }


@frappe.whitelist(allow_guest=True)
def get_attendance_roster(
    student_group: str | None = None,
    date: str | None = None,
    course_schedule: str | None = None,
):
    """Return active students in section with roll no., existing Student Attendance, and approved leave badge."""
    ctx = _require_roles("teacher", "admin")

    target_date = str(getdate(date)) if date else today()
    resolved_group = student_group

    if course_schedule:
        cs = frappe.db.get_value(
            "Course Schedule",
            course_schedule,
            ["name", "student_group", "schedule_date", "course"],
            as_dict=True,
        )
        if not cs:
            frappe.throw(_("Course Schedule {0} not found").format(course_schedule), exc=frappe.DoesNotExistError)
        resolved_group = cs.student_group
        target_date = str(cs.schedule_date)

    if not resolved_group:
        frappe.throw(_("Student Group is required"))

    _ensure_teacher_section_access(ctx, resolved_group, course_schedule)

    sg_students = frappe.get_all(
        "Student Group Student",
        filters={"parent": resolved_group, "active": 1},
        fields=["student", "student_name", "group_roll_number"],
        order_by="group_roll_number asc, student_name asc",
    )

    student_ids = [s.student for s in sg_students]
    existing_map = {}
    if student_ids:
        att_filters = {
            "student": ["in", student_ids],
            "date": target_date,
            "docstatus": ["!=", 2],
        }
        if course_schedule:
            att_filters["course_schedule"] = course_schedule
        else:
            att_filters["student_group"] = resolved_group

        att_rows = frappe.get_all(
            "Student Attendance",
            filters=att_filters,
            fields=["name", "student", "status", "docstatus", "leave_application", "course_schedule"],
        )
        for row in att_rows:
            # Prefer exact match (course_schedule or section-level)
            if row.student not in existing_map or (course_schedule and row.course_schedule == course_schedule):
                existing_map[row.student] = row

    # Approved leaves covering target_date
    leave_map = {}
    if student_ids:
        approved_leaves = frappe.get_all(
            "Student Leave Application",
            filters={
                "student": ["in", student_ids],
                "docstatus": 1,
                "from_date": ["<=", target_date],
                "to_date": [">=", target_date],
            },
            fields=["name", "student", "reason", "mark_as_present"],
        )
        for lv in approved_leaves:
            leave_map[lv.student] = lv

    roster = []
    submitted_count = 0
    for s in sg_students:
        existing = existing_map.get(s.student)
        approved_leave = leave_map.get(s.student)
        if existing and existing.docstatus == 1 and not existing.leave_application:
            submitted_count += 1
        default_status = (
            existing.status
            if existing
            else ("Present" if (approved_leave and approved_leave.mark_as_present) else ("Leave" if approved_leave else "Present"))
        )
        roster.append(
            {
                "roll_number": s.group_roll_number,
                "student": s.student,
                "student_name": s.student_name,
                "status": default_status,
                "attendance_name": existing.name if existing else None,
                "docstatus": existing.docstatus if existing else None,
                "approved_leave": {
                    "name": approved_leave.name,
                    "reason": approved_leave.reason,
                    "mark_as_present": bool(approved_leave.mark_as_present),
                }
                if approved_leave
                else None,
            }
        )

    is_frozen, freeze_date = _is_date_frozen(target_date)

    return {
        "date": target_date,
        "student_group": resolved_group,
        "course_schedule": course_schedule or "",
        "already_submitted": submitted_count > 0,
        "submitted_count": submitted_count,
        "is_frozen": is_frozen,
        "freeze_date": freeze_date,
        "is_holiday": _is_holiday_safe(target_date),
        "is_future": getdate(target_date) > getdate(today()),
        "roster": roster,
    }


@frappe.whitelist(allow_guest=True)
def mark_batch_attendance(
    student_group: str | None = None,
    date: str | None = None,
    entries: list | str | None = None,
    course_schedule: str | None = None,
):
    """Bulk create/update & submit native Student Attendance records for a section/session."""
    ctx = _require_roles("teacher", "admin")

    if isinstance(entries, str):
        entries = frappe.parse_json(entries)
    if not entries:
        frappe.throw(_("No attendance entries provided"))

    target_date = str(getdate(date)) if date else today()
    resolved_group = student_group

    if course_schedule:
        cs = frappe.db.get_value(
            "Course Schedule",
            course_schedule,
            ["name", "student_group", "schedule_date"],
            as_dict=True,
        )
        if not cs:
            frappe.throw(_("Course Schedule {0} not found").format(course_schedule), exc=frappe.DoesNotExistError)
        resolved_group = cs.student_group
        target_date = str(cs.schedule_date)

    if not resolved_group:
        frappe.throw(_("Student Group is required"))

    _ensure_teacher_section_access(ctx, resolved_group, course_schedule)

    is_frozen, freeze_date = _is_date_frozen(target_date)
    if is_frozen:
        frappe.throw(
            _("Attendance is frozen on or before {0}. Cannot mark or edit attendance for {1}.").format(
                freeze_date, target_date
            )
        )

    if getdate(target_date) > getdate(today()):
        frappe.throw(_("Attendance cannot be marked for a future date ({0}).").format(target_date))

    if _is_holiday_safe(target_date):
        frappe.throw(_("Attendance cannot be marked for {0} as it is a holiday.").format(target_date))

    counts = {"present": 0, "absent": 0, "leave": 0}
    processed = 0

    with _as_system_user():
        for item in entries:
            student_id = item.get("student")
            status = item.get("status")
            if not student_id or status not in VALID_ATTENDANCE_STATUSES:
                frappe.throw(
                    _("Invalid attendance entry for student {0}: status must be Present, Absent, or Leave").format(
                        student_id or "Unknown"
                    )
                )

            lookup = {
                "student": student_id,
                "docstatus": ["!=", 2],
            }
            if course_schedule:
                lookup["course_schedule"] = course_schedule
            else:
                lookup["student_group"] = resolved_group
                lookup["date"] = target_date

            existing = frappe.db.get_value("Student Attendance", lookup, ["name", "docstatus", "status"], as_dict=True)

            if existing:
                doc = frappe.get_doc("Student Attendance", existing.name)
                if doc.docstatus == 1:
                    if doc.status != status:
                        doc.status = status
                        doc.save(ignore_permissions=True)
                elif doc.docstatus == 0:
                    doc.status = status
                    doc.save(ignore_permissions=True)
                    doc.submit()
            else:
                doc = frappe.get_doc(
                    {
                        "doctype": "Student Attendance",
                        "student": student_id,
                        "student_group": resolved_group,
                        "course_schedule": course_schedule or None,
                        "date": target_date,
                        "status": status,
                    }
                )
                doc.insert(ignore_permissions=True)
                doc.submit()

            counts[status.lower()] += 1
            processed += 1

    return {
        "ok": True,
        "date": target_date,
        "student_group": resolved_group,
        "course_schedule": course_schedule or "",
        "processed": processed,
        **counts,
    }


# ---------------------------------------------------------------------------
# Student Attendance & Leaves
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_student_attendance_summary(month: int | None = None, year: int | None = None):
    """Return student's overall attendance %, monthly calendar map, and course/section breakdown."""
    ctx = _require_roles("student")
    student_id = ctx["profile_id"]

    today_dt = getdate(today())
    target_year = int(year) if year else today_dt.year
    target_month = int(month) if month else today_dt.month

    all_att = frappe.get_all(
        "Student Attendance",
        filters={"student": student_id, "docstatus": 1},
        fields=["name", "date", "status", "student_group", "course_schedule", "leave_application"],
        order_by="date asc",
    )

    total = len(all_att)
    present = sum(1 for r in all_att if r.status == "Present")
    absent = sum(1 for r in all_att if r.status == "Absent")
    leave = sum(1 for r in all_att if r.status == "Leave")
    pct = round((present / total) * 100, 1) if total else 0.0

    # Course schedule -> Course mapping
    cs_names = list({r.course_schedule for r in all_att if r.course_schedule})
    cs_course_map = {}
    course_name_map = {}
    if cs_names:
        cs_rows = frappe.get_all(
            "Course Schedule",
            filters={"name": ["in", cs_names]},
            fields=["name", "course"],
        )
        for cs in cs_rows:
            cs_course_map[cs.name] = cs.course
        courses = list({cs.course for cs in cs_rows if cs.course})
        if courses:
            for c in frappe.get_all("Course", filters={"name": ["in", courses]}, fields=["name", "course_name"]):
                course_name_map[c.name] = c.course_name or c.name

    # Monthly calendar
    days_in_month = monthrange(target_year, target_month)[1]
    month_start = f"{target_year:04d}-{target_month:02d}-01"
    month_end = f"{target_year:04d}-{target_month:02d}-{days_in_month:02d}"

    day_records_map = {}
    for r in all_att:
        d_str = str(r.date)
        if month_start <= d_str <= month_end:
            course_id = cs_course_map.get(r.course_schedule, "")
            day_records_map.setdefault(d_str, []).append(
                {
                    "name": r.name,
                    "status": r.status,
                    "student_group": r.student_group,
                    "course_schedule": r.course_schedule or "",
                    "course_name": course_name_map.get(course_id, course_id) if course_id else "Section Attendance",
                    "leave_application": r.leave_application or "",
                }
            )

    calendar_days = []
    for day_num in range(1, days_in_month + 1):
        d_obj = dt_date(target_year, target_month, day_num)
        d_str = d_obj.isoformat()
        recs = day_records_map.get(d_str, [])
        is_wknd = d_obj.weekday() >= 5
        holiday_flag = _is_holiday_safe(d_str)

        if recs:
            statuses = {x["status"] for x in recs}
            if "Absent" in statuses and "Present" not in statuses:
                day_status = "Absent"
            elif "Leave" in statuses and "Present" not in statuses:
                day_status = "Leave"
            else:
                day_status = "Present"
        elif holiday_flag or is_wknd:
            day_status = "Holiday"
        else:
            day_status = "No Class"

        calendar_days.append(
            {
                "date": d_str,
                "day": day_num,
                "weekday": d_obj.weekday(),
                "status": day_status,
                "records": recs,
            }
        )

    # Course / Subject-wise breakdown (fallback to section-level when course_schedule is not set)
    breakdown_map = {}
    for r in all_att:
        if r.course_schedule and r.course_schedule in cs_course_map:
            key = f"course:{cs_course_map[r.course_schedule]}"
            label = course_name_map.get(cs_course_map[r.course_schedule], cs_course_map[r.course_schedule])
            kind = "Course"
        else:
            key = f"section:{r.student_group or 'General'}"
            label = f"{r.student_group or 'General'} (Section Attendance)"
            kind = "Section"

        bucket = breakdown_map.setdefault(
            key,
            {"key": key, "label": label, "kind": kind, "total": 0, "present": 0, "absent": 0, "leave": 0},
        )
        bucket["total"] += 1
        bucket[r.status.lower()] += 1

    breakdown = []
    for b in breakdown_map.values():
        b["percentage"] = round((b["present"] / b["total"]) * 100, 1) if b["total"] else 0.0
        breakdown.append(b)
    breakdown.sort(key=lambda x: x["label"])

    return {
        "overall": {
            "total": total,
            "present": present,
            "absent": absent,
            "leave": leave,
            "percentage": pct,
            "low_attendance": total > 0 and pct < 75.0,
        },
        "month": target_month,
        "year": target_year,
        "calendar": calendar_days,
        "breakdown": breakdown,
    }


@frappe.whitelist(allow_guest=True)
def get_student_leaves():
    """List the logged-in student's Student Leave Application records."""
    ctx = _require_roles("student")
    student_id = ctx["profile_id"]

    rows = frappe.get_all(
        "Student Leave Application",
        filters={"student": student_id},
        fields=[
            "name",
            "from_date",
            "to_date",
            "total_leave_days",
            "student_group",
            "reason",
            "mark_as_present",
            "docstatus",
            "creation",
        ],
        order_by="creation desc",
    )

    leaves = []
    for lv in rows:
        status, remark = _get_leave_status_and_remark(lv.name, lv.docstatus)
        leaves.append(
            {
                "name": lv.name,
                "from_date": str(lv.from_date),
                "to_date": str(lv.to_date),
                "total_leave_days": flt(lv.total_leave_days) or (date_diff(lv.to_date, lv.from_date) + 1),
                "student_group": lv.student_group or "",
                "reason": lv.reason or "",
                "mark_as_present": bool(lv.mark_as_present),
                "docstatus": lv.docstatus,
                "status": status,
                "remark": remark,
            }
        )

    return {
        "leaves": leaves,
        "student_group": ctx.get("section") or _get_student_primary_section(student_id),
    }


@frappe.whitelist(allow_guest=True)
def submit_student_leave(
    from_date: str,
    to_date: str,
    reason: str,
    student_group: str | None = None,
):
    """Create a Pending Student Leave Application for the logged-in student."""
    ctx = _require_roles("student")
    student_id = ctx["profile_id"]

    if not from_date or not to_date or not (reason or "").strip():
        frappe.throw(_("From Date, To Date, and Reason are required"))

    if getdate(to_date) < getdate(from_date):
        frappe.throw(_("To Date cannot be before From Date"))

    resolved_group = student_group or ctx.get("section") or _get_student_primary_section(student_id)
    if not resolved_group:
        frappe.throw(_("No active Student Group found for your profile"))

    is_member = frappe.db.exists(
        "Student Group Student",
        {"parent": resolved_group, "student": student_id, "active": 1},
    )
    if not is_member:
        frappe.throw(_("You are not enrolled in section {0}").format(resolved_group), exc=frappe.PermissionError)

    doc = frappe.get_doc(
        {
            "doctype": "Student Leave Application",
            "student": student_id,
            "attendance_based_on": "Student Group",
            "student_group": resolved_group,
            "from_date": str(getdate(from_date)),
            "to_date": str(getdate(to_date)),
            "reason": reason.strip(),
        }
    )
    doc.insert(ignore_permissions=True)

    return {
        "ok": True,
        "name": doc.name,
        "status": "Pending",
        "from_date": str(doc.from_date),
        "to_date": str(doc.to_date),
        "total_leave_days": flt(doc.total_leave_days),
        "student_group": doc.student_group,
    }


@frappe.whitelist(allow_guest=True)
def cancel_student_leave(name: str):
    """Withdraw a Pending Student Leave Application belonging to the logged-in student."""
    ctx = _require_roles("student")
    student_id = ctx["profile_id"]

    if not name or not frappe.db.exists("Student Leave Application", name):
        frappe.throw(_("Leave application not found"), exc=frappe.DoesNotExistError)

    doc = frappe.get_doc("Student Leave Application", name)
    if doc.student != student_id:
        frappe.throw(_("Access denied: you can only withdraw your own leave applications"), exc=frappe.PermissionError)

    if doc.docstatus != 0:
        frappe.throw(_("Only Pending leave applications can be withdrawn"))

    frappe.db.set_value("Student Leave Application", doc.name, "docstatus", 2)
    frappe.get_doc(
        {
            "doctype": "Comment",
            "comment_type": "Comment",
            "reference_doctype": "Student Leave Application",
            "reference_name": doc.name,
            "content": "Withdrawn by student",
        }
    ).insert(ignore_permissions=True)

    return {"ok": True, "name": doc.name, "status": "Cancelled"}


# ---------------------------------------------------------------------------
# Teacher & Admin Leave Approval Inbox
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_leave_requests(status: str = "Pending", student_group: str | None = None):
    """Role-scoped list of Student Leave Applications for Teacher (assigned sections) or Admin (all)."""
    ctx = _require_roles("teacher", "admin")

    if ctx["role"] == "teacher":
        allowed_sections = _get_teacher_sections(ctx["profile_id"])
        if student_group and student_group not in allowed_sections:
            frappe.throw(
                _("Access denied: you are not assigned to section {0}").format(student_group),
                exc=frappe.PermissionError,
            )
    else:
        allowed_sections = frappe.get_all("Student Group", pluck="name", order_by="student_group_name asc")

    if not allowed_sections:
        return {
            "requests": [],
            "counts": {"Pending": 0, "Approved": 0, "Rejected": 0, "All": 0},
            "sections": [],
        }

    target_sections = [student_group] if student_group else allowed_sections

    # Match by student_group OR students belonging to those sections
    section_students = frappe.get_all(
        "Student Group Student",
        filters={"parent": ["in", target_sections], "active": 1},
        pluck="student",
    )

    all_rows = frappe.get_all(
        "Student Leave Application",
        filters={
            "student_group": ["in", target_sections],
        },
        fields=[
            "name",
            "student",
            "student_name",
            "student_group",
            "from_date",
            "to_date",
            "total_leave_days",
            "reason",
            "mark_as_present",
            "docstatus",
            "creation",
        ],
        order_by="creation desc",
    )

    # Also include any leave applications without student_group whose student is in target_sections
    if section_students:
        extra_rows = frappe.get_all(
            "Student Leave Application",
            filters={
                "student": ["in", list(set(section_students))],
                "student_group": ["in", ["", None]],
            },
            fields=[
                "name",
                "student",
                "student_name",
                "student_group",
                "from_date",
                "to_date",
                "total_leave_days",
                "reason",
                "mark_as_present",
                "docstatus",
                "creation",
            ],
            order_by="creation desc",
        )
        seen = {r.name for r in all_rows}
        for er in extra_rows:
            if er.name not in seen:
                er.student_group = _get_student_primary_section(er.student)
                all_rows.append(er)

    counts = {"Pending": 0, "Approved": 0, "Rejected": 0, "All": 0}
    enriched = []
    for lv in all_rows:
        st_label, remark = _get_leave_status_and_remark(lv.name, lv.docstatus)
        if st_label == "Cancelled":
            continue
        counts[st_label] += 1
        counts["All"] += 1
        if status in ("All", st_label):
            enriched.append(
                {
                    "name": lv.name,
                    "student": lv.student,
                    "student_name": lv.student_name,
                    "student_group": lv.student_group or "",
                    "from_date": str(lv.from_date),
                    "to_date": str(lv.to_date),
                    "total_leave_days": flt(lv.total_leave_days) or (date_diff(lv.to_date, lv.from_date) + 1),
                    "reason": lv.reason or "",
                    "mark_as_present": bool(lv.mark_as_present),
                    "docstatus": lv.docstatus,
                    "status": st_label,
                    "remark": remark,
                }
            )

    sections = frappe.get_all(
        "Student Group",
        filters={"name": ["in", allowed_sections]},
        fields=["name", "student_group_name", "program"],
        order_by="student_group_name asc",
    )

    return {
        "requests": enriched,
        "counts": counts,
        "sections": sections,
    }


@frappe.whitelist(allow_guest=True)
def review_leave_request(name: str, action: str, remark: str | None = None):
    """Approve (submit native doc -> auto-updates Student Attendance) or Reject a Pending leave request."""
    ctx = _require_roles("teacher", "admin")

    if action not in ("approve", "reject"):
        frappe.throw(_("Invalid action: must be 'approve' or 'reject'"))

    if not name or not frappe.db.exists("Student Leave Application", name):
        frappe.throw(_("Leave application not found"), exc=frappe.DoesNotExistError)

    doc = frappe.get_doc("Student Leave Application", name)

    if ctx["role"] == "teacher":
        allowed_sections = _get_teacher_sections(ctx["profile_id"])
        student_section = doc.student_group or _get_student_primary_section(doc.student)
        if student_section not in allowed_sections:
            frappe.throw(
                _("Access denied: student is not in your assigned sections"),
                exc=frappe.PermissionError,
            )

    if doc.docstatus != 0:
        frappe.throw(_("This leave application has already been processed"))

    clean_remark = (remark or "").strip()

    if action == "approve":
        with _as_system_user():
            doc.submit()
        if clean_remark:
            frappe.get_doc(
                {
                    "doctype": "Comment",
                    "comment_type": "Comment",
                    "reference_doctype": "Student Leave Application",
                    "reference_name": doc.name,
                    "content": f"Approved by {ctx['full_name']}: {clean_remark}",
                }
            ).insert(ignore_permissions=True)
        new_status = "Approved"
    else:
        frappe.db.set_value("Student Leave Application", doc.name, "docstatus", 2)
        comment_text = f"Rejected by {ctx['full_name']}" + (f": {clean_remark}" if clean_remark else "")
        frappe.get_doc(
            {
                "doctype": "Comment",
                "comment_type": "Comment",
                "reference_doctype": "Student Leave Application",
                "reference_name": doc.name,
                "content": comment_text,
            }
        ).insert(ignore_permissions=True)
        new_status = "Rejected"

    return {
        "ok": True,
        "name": doc.name,
        "status": new_status,
    }


# ---------------------------------------------------------------------------
# Admin Attendance & Defaulters Console
# ---------------------------------------------------------------------------


def _compute_admin_attendance_data(
    date: str | None = None,
    threshold: float = 75.0,
    program: str | None = None,
    student_group: str | None = None,
):
    today_str = today()
    target_date = str(getdate(date)) if date else today_str

    # If no date explicitly passed and today has no records, check latest marked date
    has_today = bool(frappe.db.exists("Student Attendance", {"date": target_date, "docstatus": 1}))
    latest_marked = frappe.db.get_value("Student Attendance", {"docstatus": 1}, "date", order_by="date desc")
    effective_date = target_date if (date or has_today or not latest_marked) else str(latest_marked)

    groups = frappe.get_all(
        "Student Group",
        fields=["name", "student_group_name", "program"],
        order_by="student_group_name asc",
    )
    group_program_map = {g.name: g.program for g in groups}

    # All active students mapped to section
    sg_students = frappe.get_all(
        "Student Group Student",
        filters={"active": 1, "parenttype": "Student Group"},
        fields=["parent", "student", "student_name"],
    )
    student_section_map = {}
    section_student_count = {}
    for sgs in sg_students:
        student_section_map.setdefault(sgs.student, sgs.parent)
        section_student_count[sgs.parent] = section_student_count.get(sgs.parent, 0) + 1

    student_emails = {
        s.name: (s.student_email_id or s.user or "")
        for s in frappe.get_all("Student", fields=["name", "student_email_id", "user"])
    }

    # All submitted attendance records
    all_att = frappe.get_all(
        "Student Attendance",
        filters={"docstatus": 1},
        fields=["name", "student", "student_name", "student_group", "date", "status"],
    )

    # Per-student overall stats
    student_stats = {}
    for r in all_att:
        st = student_stats.setdefault(
            r.student,
            {
                "student": r.student,
                "student_name": r.student_name,
                "student_group": r.student_group or student_section_map.get(r.student, ""),
                "total": 0,
                "present": 0,
                "absent": 0,
                "leave": 0,
            },
        )
        st["total"] += 1
        st[r.status.lower()] += 1

    # Section-wise stats for effective_date
    day_att = [r for r in all_att if str(r.date) == effective_date]
    day_total = len(day_att)
    day_present = sum(1 for r in day_att if r.status == "Present")
    day_absent = sum(1 for r in day_att if r.status == "Absent")
    day_leave = sum(1 for r in day_att if r.status == "Leave")

    sections_summary = []
    for g in groups:
        sec_day = [r for r in day_att if r.student_group == g.name]
        sec_all = [r for r in all_att if r.student_group == g.name]
        sec_day_present = sum(1 for r in sec_day if r.status == "Present")
        sec_day_absent = sum(1 for r in sec_day if r.status == "Absent")
        sec_day_leave = sum(1 for r in sec_day if r.status == "Leave")
        sec_all_present = sum(1 for r in sec_all if r.status == "Present")
        sections_summary.append(
            {
                "name": g.name,
                "student_group_name": g.student_group_name,
                "program": g.program,
                "student_count": section_student_count.get(g.name, 0),
                "marked_count": len(sec_day),
                "present": sec_day_present,
                "absent": sec_day_absent,
                "leave": sec_day_leave,
                "day_pct": round((sec_day_present / len(sec_day)) * 100, 1) if sec_day else 0.0,
                "overall_pct": round((sec_all_present / len(sec_all)) * 100, 1) if sec_all else 0.0,
            }
        )

    # Absentees on effective_date
    absentees = []
    for r in day_att:
        if r.status == "Absent":
            st = student_stats.get(r.student, {})
            st_tot = st.get("total", 0)
            st_pres = st.get("present", 0)
            absentees.append(
                {
                    "attendance_name": r.name,
                    "student": r.student,
                    "student_name": r.student_name,
                    "student_group": r.student_group or "",
                    "program": group_program_map.get(r.student_group, ""),
                    "email": student_emails.get(r.student, ""),
                    "overall_pct": round((st_pres / st_tot) * 100, 1) if st_tot else 0.0,
                }
            )
    absentees.sort(key=lambda x: (x["student_group"], x["student_name"]))

    # Defaulters (< threshold)
    thresh = flt(threshold) if threshold is not None else 75.0
    defaulters = []
    for st in student_stats.values():
        if st["total"] == 0:
            continue
        pct = round((st["present"] / st["total"]) * 100, 1)
        sec = st["student_group"]
        prog = group_program_map.get(sec, "")
        if program and prog != program:
            continue
        if student_group and sec != student_group:
            continue
        if pct < thresh:
            defaulters.append(
                {
                    "student": st["student"],
                    "student_name": st["student_name"],
                    "email": student_emails.get(st["student"], ""),
                    "student_group": sec,
                    "program": prog,
                    "total_classes": st["total"],
                    "present": st["present"],
                    "absent": st["absent"],
                    "leave": st["leave"],
                    "percentage": pct,
                }
            )
    defaulters.sort(key=lambda x: (x["percentage"], x["student_name"]))

    programs = sorted({g.program for g in groups if g.program})

    return {
        "effective_date": effective_date,
        "requested_date": target_date,
        "latest_marked_date": str(latest_marked) if latest_marked else "",
        "threshold": thresh,
        "kpis": {
            "total_records": day_total,
            "present": day_present,
            "absent": day_absent,
            "leave": day_leave,
            "campus_pct": round((day_present / day_total) * 100, 1) if day_total else 0.0,
            "absentees_count": len(absentees),
            "defaulters_count": len(defaulters),
        },
        "sections": sections_summary,
        "absentees": absentees,
        "defaulters": defaulters,
        "programs": programs,
        "all_sections": [g.name for g in groups],
    }


@frappe.whitelist(allow_guest=True)
def get_admin_attendance_overview(
    date: str | None = None,
    threshold: float = 75.0,
    program: str | None = None,
    student_group: str | None = None,
):
    """Campus-wide attendance KPIs, section breakdown, absentees list, and defaulters report."""
    _require_roles("admin")
    return _compute_admin_attendance_data(
        date=date,
        threshold=flt(threshold) if threshold is not None else 75.0,
        program=program or None,
        student_group=student_group or None,
    )


@frappe.whitelist(allow_guest=True)
def export_defaulters_csv(
    threshold: float = 75.0,
    program: str | None = None,
    student_group: str | None = None,
):
    """Export attendance defaulters (< threshold%) as CSV text for Admin download."""
    _require_roles("admin")
    data = _compute_admin_attendance_data(
        threshold=flt(threshold) if threshold is not None else 75.0,
        program=program or None,
        student_group=student_group or None,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["Student ID", "Student Name", "Email", "Program", "Section", "Classes Attended", "Total Classes", "Absent", "Leave", "Attendance %"]
    )
    for d in data["defaulters"]:
        writer.writerow(
            [
                d["student"],
                d["student_name"],
                d["email"],
                d["program"],
                d["student_group"],
                d["present"],
                d["total_classes"],
                d["absent"],
                d["leave"],
                f"{d['percentage']}%",
            ]
        )

    return {
        "filename": f"attendance_defaulters_below_{int(data['threshold'])}pct.csv",
        "csv": output.getvalue(),
        "count": len(data["defaulters"]),
    }
