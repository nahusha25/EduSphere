import json
import secrets
import time

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, add_months, flt, formatdate, getdate, today
from frappe.utils.password import check_password

TOKEN_PREFIX = "edu_portal_token:"
TOKEN_TTL_SECONDS = 86400  # 24 hours
PASSWORD_CHANGED_PREFIX = "edu_portal_pw_changed:"


def _build_user_payload(user_email: str) -> dict:
    """Resolve strict 3-role identity (student | teacher | admin) and live profile metadata."""
    user_doc = frappe.db.get_value(
        "User",
        user_email,
        ["name", "full_name", "enabled", "user_image"],
        as_dict=True,
    )
    if not user_doc or not user_doc.enabled:
        frappe.throw(_("User account is disabled"), exc=frappe.AuthenticationError)

    roles = set(frappe.get_roles(user_email))
    is_admin = user_email == "Administrator" or bool(
        roles.intersection({"System Manager", "Education Manager", "Academics User"})
    )
    admin_payload = {
        "role": "admin",
        "user": user_doc.name,
        "email": user_doc.name,
        "full_name": user_doc.full_name or "Campus Administrator",
        "profile_id": user_doc.name,
        "program": "All Programs",
        "section": "Campus Admin",
        "image": user_doc.user_image or "",
    }

    # Administrator implicitly holds every role, so never resolve it as a teacher/student
    if user_email == "Administrator" or (is_admin and not roles.intersection({"Student", "Instructor"})):
        return admin_payload

    if "Instructor" in roles:
        instructor = None
        emp = frappe.db.get_value("Employee", {"user_id": user_email}, "name", order_by="modified desc")
        if emp:
            instructor = frappe.db.get_value(
                "Instructor",
                {"employee": emp},
                ["name", "instructor_name", "department", "image", "status"],
                order_by="modified desc",
                as_dict=True,
            )
        if not instructor:
            instructor = frappe.db.get_value(
                "Instructor",
                {"instructor_name": user_doc.full_name},
                ["name", "instructor_name", "department", "image", "status"],
                order_by="modified desc",
                as_dict=True,
            )
        if instructor and instructor.status == "Left":
            frappe.throw(_("Instructor account is inactive"), exc=frappe.AuthenticationError)
        if instructor:
            return {
                "role": "teacher",
                "user": user_doc.name,
                "email": user_doc.name,
                "full_name": instructor.instructor_name,
                "profile_id": instructor.name,
                "program": instructor.department or "Faculty",
                "section": "Faculty",
                "image": instructor.image or user_doc.user_image or "",
            }
        if is_admin and "Student" not in roles:
            return admin_payload
        if "Student" not in roles:
            frappe.throw(_("No Instructor profile linked to this account"), exc=frappe.PermissionError)

    if "Student" in roles:
        student = frappe.db.get_value(
            "Student",
            {"user": user_email},
            ["name", "student_name", "image", "student_email_id", "student_mobile_number", "gender", "date_of_birth", "enabled"],
            order_by="modified desc",
            as_dict=True,
        ) or frappe.db.get_value(
            "Student",
            {"student_email_id": user_email},
            ["name", "student_name", "image", "student_email_id", "student_mobile_number", "gender", "date_of_birth", "enabled"],
            order_by="modified desc",
            as_dict=True,
        )
        if not student and is_admin:
            return admin_payload
        if not student:
            frappe.throw(_("No Student profile linked to this account"), exc=frappe.PermissionError)
        if not student.enabled:
            frappe.throw(_("Student account is disabled"), exc=frappe.AuthenticationError)

        enrollment = frappe.db.get_value(
            "Program Enrollment",
            {"student": student.name, "docstatus": 1},
            ["program", "academic_year"],
            order_by="creation desc",
            as_dict=True,
        )
        section = frappe.db.get_value(
            "Student Group Student",
            {"student": student.name, "active": 1, "parenttype": "Student Group"},
            "parent",
            order_by="creation desc",
        )
        return {
            "role": "student",
            "user": user_doc.name,
            "email": student.student_email_id or user_doc.name,
            "full_name": student.student_name,
            "profile_id": student.name,
            "program": enrollment.program if enrollment else "",
            "section": section or "",
            "image": student.image or user_doc.user_image or "",
            "mobile": student.student_mobile_number or "",
            "gender": student.gender or "",
            "date_of_birth": str(student.date_of_birth or ""),
        }

    frappe.throw(_("Account does not have an Education Portal role"), exc=frappe.PermissionError)


def _token_key(token: str) -> str:
    return f"{TOKEN_PREFIX}{frappe.local.site}:{token}"


def _password_changed_key(user: str) -> str:
    return f"{PASSWORD_CHANGED_PREFIX}{frappe.local.site}:{user}"


def _store_token(token: str, payload: dict):
    frappe.cache().set_value(
        _token_key(token),
        json.dumps({**payload, "issued_at": time.time()}),
        expires_in_sec=TOKEN_TTL_SECONDS,
        shared=True,
    )


def _get_token_payload(token: str | None = None) -> dict:
    token = token or frappe.get_request_header("X-Edu-Token")
    if not token:
        frappe.throw(_("Missing X-Edu-Token header"), exc=frappe.AuthenticationError)

    raw = frappe.cache().get_value(f"{TOKEN_PREFIX}{frappe.local.site}:{token}", shared=True)
    if not raw:
        raw = frappe.cache().get_value(f"{TOKEN_PREFIX}{token}")
    if not raw:
        frappe.throw(_("Session expired or invalid token"), exc=frappe.AuthenticationError)

    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    cached = json.loads(raw) if isinstance(raw, str) else raw
    user_email = cached.get("user")
    if not user_email:
        frappe.throw(_("Session expired or invalid token"), exc=frappe.AuthenticationError)

    # Sessions opened before the last password change are no longer valid
    changed_at = frappe.cache().get_value(_password_changed_key(user_email), shared=True)
    if changed_at and flt(cached.get("issued_at")) < flt(changed_at):
        frappe.throw(_("Your password was changed. Please sign in again."), exc=frappe.AuthenticationError)

    return _build_user_payload(user_email)


def _require_role(expected_role: str) -> dict:
    payload = _get_token_payload()
    if payload.get("role") != expected_role:
        frappe.throw(
            _("Access denied: {0} role required").format(expected_role),
            exc=frappe.PermissionError,
        )
    return payload


@frappe.whitelist(allow_guest=True)
@rate_limit(key="usr", limit=20, seconds=300)
def login(usr: str, pwd: str, portal_role: str | None = None):
    """Authenticate user with check_password and issue a Redis-backed X-Edu-Token."""
    if not usr or not pwd:
        frappe.throw(_("Email and password are required"), exc=frappe.AuthenticationError)

    user_email = usr.strip()
    try:
        check_password(user_email, pwd)
    except Exception:
        frappe.throw(_("Invalid email or password"), exc=frappe.AuthenticationError)

    payload = _build_user_payload(user_email)
    if portal_role and payload["role"] != portal_role:
        frappe.throw(
            _("This account belongs to the {0} portal, not {1}").format(
                payload["role"].title(), portal_role.title()
            ),
            exc=frappe.PermissionError,
        )

    token = secrets.token_urlsafe(36)
    _store_token(token, payload)
    return {"token": token, **payload}


@frappe.whitelist(allow_guest=True)
def logout():
    """Invalidate the current X-Edu-Token in Redis."""
    token = frappe.get_request_header("X-Edu-Token")
    if token:
        frappe.cache().delete_value(f"{TOKEN_PREFIX}{frappe.local.site}:{token}", shared=True)
        frappe.cache().delete_value(f"{TOKEN_PREFIX}{token}")
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def change_password(current_password: str, new_password: str):
    """Allow an authenticated portal user (student/teacher/admin) to change their password."""
    from frappe.utils.password import update_password

    ctx = _get_token_payload()
    if not current_password or not new_password:
        frappe.throw(_("Current password and new password are required."))
    if len(new_password) < 8:
        frappe.throw(_("New password must be at least 8 characters long."))
    if current_password == new_password:
        frappe.throw(_("New password must be different from your current password."))

    try:
        check_password(ctx["user"], current_password)
    except Exception:
        frappe.throw(_("Current password is incorrect."))

    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        update_password(ctx["user"], new_password)
        frappe.db.commit()
    finally:
        frappe.set_user(prev_user)

    # Sign out every other session, then renew the current one
    frappe.cache().set_value(
        _password_changed_key(ctx["user"]), time.time(), expires_in_sec=TOKEN_TTL_SECONDS, shared=True
    )
    _store_token(frappe.get_request_header("X-Edu-Token"), ctx)

    return {"ok": True, "message": "Password updated successfully."}


@frappe.whitelist(allow_guest=True)
@rate_limit(key="email", limit=5, seconds=3600)
def request_password_reset(email: str):
    """Trigger Frappe's native password reset email without leaking whether the email exists."""
    user_email = (email or "").strip().lower()
    if not user_email or "@" not in user_email:
        frappe.throw(_("Please enter a valid email address."))

    generic_msg = "If an active account exists for that email, a password reset link has been sent."
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        enabled = frappe.db.get_value("User", user_email, "enabled")
        if enabled:
            try:
                user_doc = frappe.get_doc("User", user_email)
                user_doc.reset_password(send_email=True)
                frappe.db.commit()
            except Exception:
                # Outgoing SMTP may not be configured on local dev benches
                frappe.log_error(frappe.get_traceback(), "Portal Password Reset Email Failed")
    finally:
        frappe.set_user(prev_user)

    return {"ok": True, "message": generic_msg}


@frappe.whitelist(allow_guest=True)
def me():
    """Return the authenticated user's role and profile context from X-Edu-Token."""
    return _get_token_payload()


@frappe.whitelist(allow_guest=True)
def get_profile_image(token: str = "", file_url: str = ""):
    """Serve a private profile image for an authenticated X-Edu-Token portal session."""
    import os

    ctx = _get_token_payload((token or "").strip() or None)

    url = (file_url or "").strip()
    if not url.startswith("/private/files/"):
        frappe.throw(_("Invalid file path"), exc=frappe.PermissionError)

    # Only profile photos may be read here: your own, or anyone's for an admin.
    # Without this check any signed-in user could download any private file on the site.
    if ctx["role"] == "admin":
        allowed = any(
            frappe.db.exists(doctype, {field: url})
            for doctype, field in (("Student", "image"), ("Instructor", "image"), ("User", "user_image"))
        )
    else:
        allowed = url == ctx.get("image")
    if not allowed:
        frappe.throw(_("You are not allowed to view this file"), exc=frappe.PermissionError)

    private_dir = os.path.realpath(frappe.get_site_path("private", "files"))
    rel_name = url[len("/private/files/"):]
    target_path = os.path.realpath(os.path.join(private_dir, rel_name))
    if not target_path.startswith(private_dir + os.sep) or not os.path.isfile(target_path):
        frappe.throw(_("File not found"), exc=frappe.DoesNotExistError)

    with open(target_path, "rb") as f:
        content = f.read()

    frappe.local.response.filename = os.path.basename(target_path)
    frappe.local.response.filecontent = content
    frappe.local.response.type = "download"
    frappe.local.response.display_content_as = "inline"


@frappe.whitelist(allow_guest=True)
def get_school_info():
    """Public campus branding info for the login page and portal shell."""
    settings = frappe.get_single("Education Settings")
    term_id = settings.current_academic_term or ""
    term_label = term_id or "Fall 2026"
    if term_id and frappe.db.exists("Academic Term", term_id):
        term_label = frappe.db.get_value("Academic Term", term_id, "term_name") or term_id
    return {
        "name": settings.school_college_name_abbreviation or "Demo University",
        "academic_year": settings.current_academic_year or "2026-27",
        "academic_term": term_id or "Fall 2026",
        "academic_term_label": term_label,
    }


@frappe.whitelist(allow_guest=True)
def get_student_overview():
    """Live Student Overview metrics backed by native Frappe Education DocTypes."""
    ctx = _require_role("student")
    student_id = ctx["profile_id"]
    section = ctx.get("section")
    today_str = today()

    # Attendance %
    att_rows = frappe.get_all(
        "Student Attendance",
        filters={"student": student_id, "docstatus": 1},
        fields=["status"],
    )
    total_att = len(att_rows)
    present_att = sum(1 for r in att_rows if r.status == "Present")
    att_pct = round((present_att / total_att) * 100, 1) if total_att else 0.0

    # GPA / Mid-Term Avg
    results = frappe.get_all(
        "Assessment Result",
        filters={"student": student_id, "docstatus": 1},
        fields=["course", "total_score", "maximum_score", "grade", "assessment_plan"],
        order_by="creation desc",
    )
    if results:
        avg_pct = round(
            sum(
                (flt(r.total_score) / flt(r.maximum_score or 100)) * 100
                for r in results
            )
            / len(results),
            1,
        )
        gpa_points = round((avg_pct / 100) * 10, 2)
    else:
        avg_pct = 0.0
        gpa_points = 0.0

    # Average per course, for the dashboard chart
    marks = {}
    for r in results:
        marks.setdefault(r.course, []).append(flt(r.total_score) / flt(r.maximum_score or 100) * 100)
    scores = [
        {
            "course": course,
            "course_name": frappe.db.get_value("Course", course, "course_name") or course,
            "percentage": round(sum(vals) / len(vals), 1),
            "exams": len(vals),
        }
        for course, vals in sorted(marks.items())
    ]

    # Pending Fees (Sales Invoice)
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"student": student_id, "docstatus": 1},
        fields=["name", "grand_total", "outstanding_amount", "due_date", "status"],
    )
    pending_amount = sum(flt(i.outstanding_amount) for i in invoices if flt(i.outstanding_amount) > 0)
    paid_amount = sum(flt(i.grand_total) - flt(i.outstanding_amount) for i in invoices)
    unpaid_count = sum(1 for i in invoices if flt(i.outstanding_amount) > 0)

    # Today's Classes
    today_classes = []
    if section:
        today_classes = frappe.get_all(
            "Course Schedule",
            filters={"student_group": section, "schedule_date": today_str},
            fields=["name", "course", "instructor_name", "room", "from_time", "to_time"],
            order_by="from_time asc",
        )
        today_att_rows = frappe.get_all(
            "Student Attendance",
            filters={"student": student_id, "date": today_str, "docstatus": 1},
            fields=["course_schedule", "status"],
            order_by="creation desc",
        )
        sched_att_map = {r.course_schedule: r.status for r in today_att_rows if r.course_schedule}
        section_att_status = next((r.status for r in today_att_rows if not r.course_schedule), "")
        for c in today_classes:
            c["course_name"] = frappe.db.get_value("Course", c["course"], "course_name") or c["course"]
            c["room"] = frappe.db.get_value("Classroom", c["room"], "room_name") or c["room"]
            c["is_lab"] = "LAB" in (c.get("room") or "").upper()
            c["attendance_status"] = sched_att_map.get(c["name"]) or section_att_status

    # Announcements & Upcoming Exam Alerts
    announcements = []
    if section:
        upcoming_exams = frappe.get_all(
            "Assessment Plan",
            filters={"student_group": section, "docstatus": 1, "schedule_date": [">=", today_str]},
            fields=["name", "assessment_name", "course", "schedule_date"],
            order_by="schedule_date asc",
            limit_page_length=3,
        )
        for ex in upcoming_exams:
            announcements.append(
                {
                    "type": "Exam",
                    "title": ex.assessment_name,
                    "detail": f"{ex.course} on {formatdate(ex.schedule_date, 'd MMM yyyy')}",
                    "date": str(ex.schedule_date),
                }
            )

    recent_leaves = frappe.get_all(
        "Student Leave Application",
        filters={"student": student_id},
        fields=["from_date", "to_date", "reason", "docstatus"],
        order_by="creation desc",
        limit_page_length=2,
    )
    for lv in recent_leaves:
        st_label = "Approved" if lv.docstatus == 1 else ("Rejected" if lv.docstatus == 2 else "Pending")
        announcements.append(
            {
                "type": "Leave",
                "title": f"Leave Request ({st_label})",
                "detail": f"{formatdate(lv.from_date, 'd MMM')} to {formatdate(lv.to_date, 'd MMM yyyy')}: {lv.reason}",
                "date": str(lv.from_date),
            }
        )

    return {
        "profile": ctx,
        "attendance": {
            "percentage": att_pct,
            "present": present_att,
            "absent": sum(1 for r in att_rows if r.status == "Absent"),
            "leave": sum(1 for r in att_rows if r.status == "Leave"),
            "total": total_att,
        },
        "academics": {
            "average_percentage": avg_pct,
            "gpa": gpa_points,
            "graded_courses": len(results),
            "scores": scores,
        },
        "fees": {
            "pending_amount": pending_amount,
            "paid_amount": paid_amount,
            "unpaid_count": unpaid_count,
            "currency": "INR",
        },
        "today_classes": today_classes,
        "announcements": announcements,
    }


@frappe.whitelist(allow_guest=True)
def get_teacher_overview():
    """Live Teacher Overview metrics backed by native Frappe Education DocTypes."""
    ctx = _require_role("teacher")
    instructor_id = ctx["profile_id"]
    today_str = today()

    # Assigned sections
    sg_names = frappe.get_all(
        "Student Group Instructor",
        filters={"instructor": instructor_id, "parenttype": "Student Group"},
        pluck="parent",
    )
    sections = []
    if sg_names:
        groups = frappe.get_all(
            "Student Group",
            filters={"name": ["in", sg_names]},
            fields=["name", "student_group_name", "program", "academic_year"],
            order_by="student_group_name asc",
        )
        for g in groups:
            g["student_count"] = frappe.db.count(
                "Student Group Student", {"parent": g["name"], "active": 1}
            )
            courses = frappe.get_all(
                "Course Schedule",
                filters={"instructor": instructor_id, "student_group": g["name"]},
                distinct=True,
                pluck="course",
            )
            g["courses"] = courses
            marked = frappe.get_all(
                "Student Attendance",
                filters={"student_group": g["name"], "docstatus": 1},
                pluck="status",
            )
            g["attendance_pct"] = (
                round(marked.count("Present") / len(marked) * 100, 1) if marked else None
            )
            sections.append(g)

    # Today's Teaching Schedule
    today_classes = frappe.get_all(
        "Course Schedule",
        filters={"instructor": instructor_id, "schedule_date": today_str},
        fields=["name", "student_group", "course", "room", "from_time", "to_time"],
        order_by="from_time asc",
    )
    awaiting_attendance = 0
    for c in today_classes:
        c["course_name"] = frappe.db.get_value("Course", c["course"], "course_name") or c["course"]
        c["room"] = frappe.db.get_value("Classroom", c["room"], "room_name") or c["room"]
        c["is_lab"] = "LAB" in (c.get("room") or "").upper()
        marked = frappe.db.exists(
            "Student Attendance",
            {"course_schedule": c["name"], "docstatus": ["<", 2]},
        ) or frappe.db.exists(
            "Student Attendance",
            {
                "student_group": c["student_group"],
                "date": today_str,
                "course_schedule": ["in", ["", None]],
                # Records created by an approved leave do not mean the class was marked
                "leave_application": ["is", "not set"],
                "docstatus": ["<", 2],
            },
        )
        c["attendance_marked"] = bool(marked)
        if not marked:
            awaiting_attendance += 1

    # Pending Leave Requests for students in assigned sections
    pending_leaves_count = 0
    if sg_names:
        student_ids = frappe.get_all(
            "Student Group Student",
            filters={"parent": ["in", sg_names], "active": 1},
            pluck="student",
        )
        pending_leaves_count = frappe.db.count(
            "Student Leave Application",
            {
                "docstatus": 0,
                "student_group": ["in", sg_names],
            },
        )
        if student_ids:
            pending_leaves_count += frappe.db.count(
                "Student Leave Application",
                {
                    "docstatus": 0,
                    "student": ["in", list(set(student_ids))],
                    "student_group": ["in", ["", None]],
                },
            )

    from education.education.portal_notices import get_teacher_programs

    return {
        "profile": ctx,
        "notice_programs": get_teacher_programs(ctx),
        "today_classes": today_classes,
        "awaiting_attendance": awaiting_attendance,
        "pending_leaves_count": pending_leaves_count,
        "assigned_sections": sections,
    }


@frappe.whitelist(allow_guest=True)
def get_admin_overview():
    """Live Admin Overview metrics backed by native Frappe Education & ERPNext DocTypes."""
    ctx = _require_role("admin")
    today_str = today()

    # Active Students (total + BCA / BBA)
    enrollments = frappe.get_all(
        "Program Enrollment",
        filters={"docstatus": 1},
        fields=["student", "program"],
    )
    bca_students = {e.student for e in enrollments if e.program == "BCA"}
    bba_students = {e.student for e in enrollments if e.program == "BBA"}
    total_students = frappe.db.count("Student", {"enabled": 1})
    faculty_count = frappe.db.count("Instructor", {"status": "Active"})

    # Campus Attendance % (today, or latest marked date if today has none yet)
    att_date = today_str
    att_rows = frappe.get_all(
        "Student Attendance",
        filters={"date": att_date, "docstatus": 1},
        fields=["status"],
    )
    if not att_rows:
        latest_date = frappe.db.get_value(
            "Student Attendance", {"docstatus": 1}, "date", order_by="date desc"
        )
        if latest_date:
            att_date = str(latest_date)
            att_rows = frappe.get_all(
                "Student Attendance",
                filters={"date": att_date, "docstatus": 1},
                fields=["status"],
            )
    total_att = len(att_rows)
    present_att = sum(1 for r in att_rows if r.status == "Present")
    att_pct = round((present_att / total_att) * 100, 1) if total_att else 0.0

    # Fee Collection vs Pending/Overdue (Sales Invoice)
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"docstatus": 1, "student": ["is", "set"]},
        fields=["name", "student", "grand_total", "outstanding_amount", "due_date"],
    )
    collected_amount = 0.0
    pending_amount = 0.0
    overdue_amount = 0.0
    paid_count = 0
    pending_count = 0
    overdue_count = 0
    today_dt = getdate(today_str)

    for inv in invoices:
        gt = flt(inv.grand_total)
        out = flt(inv.outstanding_amount)
        collected_amount += max(gt - out, 0.0)
        if out <= 0:
            paid_count += 1
        elif inv.due_date and getdate(inv.due_date) < today_dt:
            overdue_amount += out
            overdue_count += 1
        else:
            pending_amount += out
            pending_count += 1

    # Daily attendance, last 14 marked days
    by_day = {}
    for r in frappe.get_all(
        "Student Attendance",
        filters={"docstatus": 1, "date": ["between", [add_days(today_str, -60), today_str]]},
        fields=["date", "status", "leave_application"],
    ):
        day = by_day.setdefault(str(r.date), [0, 0, False])
        day[0] += r.status == "Present"
        day[1] += 1
        # An approved leave alone does not mean attendance was taken that day
        day[2] = day[2] or not r.leave_application
    attendance_trend = [
        {"date": d, "present": p, "total": t, "percentage": round(p / t * 100, 1)}
        for d, (p, t, taken) in sorted(i for i in by_day.items() if i[1][2])[-14:]
    ]

    # Fee money received per month, last 6 months
    invoice_names = [i.name for i in invoices]
    received = {}
    if invoice_names:
        payments = frappe.get_all(
            "Payment Entry Reference",
            filters={
                "reference_doctype": "Sales Invoice",
                "reference_name": ["in", invoice_names],
                "docstatus": 1,
            },
            fields=["parent", "allocated_amount"],
        )
        posted = dict(
            frappe.get_all(
                "Payment Entry",
                filters={"name": ["in", [p.parent for p in payments] or [""]], "docstatus": 1},
                fields=["name", "posting_date"],
                as_list=True,
            )
        )
        for p in payments:
            if posted.get(p.parent):
                month = str(posted[p.parent])[:7]
                received[month] = received.get(month, 0) + flt(p.allocated_amount)
    collections = [
        {"month": month, "amount": received.get(month, 0)}
        for month in (str(add_months(today_dt.replace(day=1), -n))[:7] for n in range(5, -1, -1))
    ]

    # Every class on campus today
    course_names = dict(frappe.get_all("Course", fields=["name", "course_name"], as_list=True))
    room_names = dict(frappe.get_all("Classroom", fields=["name", "room_name"], as_list=True))
    today_classes = frappe.get_all(
        "Course Schedule",
        filters={"schedule_date": today_str},
        fields=["name", "course", "student_group", "instructor_name", "room", "from_time", "to_time"],
        order_by="from_time asc",
    )
    for c in today_classes:
        c["course_name"] = course_names.get(c["course"]) or c["course"]
        c["room"] = room_names.get(c["room"]) or c["room"]

    # Pending Admissions (Student Applicant)
    applicants = frappe.get_all("Student Applicant", fields=["application_status"])
    admissions = {
        "total": len(applicants),
        "applied": sum(1 for a in applicants if a.application_status == "Applied"),
        "approved": sum(1 for a in applicants if a.application_status == "Approved"),
        "admitted": sum(1 for a in applicants if a.application_status == "Admitted"),
    }

    # Section-wise Quick Stats
    sections = []
    for sg in frappe.get_all(
        "Student Group",
        fields=["name", "student_group_name", "program"],
        order_by="student_group_name asc",
    ):
        sg_students = frappe.get_all(
            "Student Group Student",
            filters={"parent": sg.name, "active": 1},
            pluck="student",
        )
        sg_att = frappe.get_all(
            "Student Attendance",
            filters={"student_group": sg.name, "docstatus": 1},
            fields=["status"],
        )
        sg_att_pct = (
            round((sum(1 for a in sg_att if a.status == "Present") / len(sg_att)) * 100, 1)
            if sg_att
            else 0.0
        )
        sg_pending_fee = sum(
            flt(i.outstanding_amount)
            for i in invoices
            if i.student in sg_students and flt(i.outstanding_amount) > 0
        )
        sections.append(
            {
                "name": sg.student_group_name,
                "program": sg.program,
                "student_count": len(sg_students),
                "attendance_pct": sg_att_pct,
                "pending_fees": sg_pending_fee,
            }
        )

    return {
        "profile": ctx,
        "students": {
            "total": total_students,
            "bca": len(bca_students),
            "bba": len(bba_students),
        },
        "faculty_count": faculty_count,
        "attendance": {
            "percentage": att_pct,
            "present": present_att,
            "total": total_att,
            "date": att_date,
        },
        "fees": {
            "collected_amount": collected_amount,
            "pending_amount": pending_amount,
            "overdue_amount": overdue_amount,
            "paid_count": paid_count,
            "pending_count": pending_count,
            "overdue_count": overdue_count,
            "currency": "INR",
        },
        "admissions": admissions,
        "attendance_trend": attendance_trend,
        "collections": collections,
        "today_classes": today_classes,
        "sections": sections,
        "programs": frappe.get_all("Program", pluck="name", order_by="program_name asc"),
    }


# Phase 2 endpoints exposed through education.education.portal_api.*
from education.education.portal_admissions import (  # noqa: E402, F401
    enroll_applicant,
    get_admission_options,
    get_admissions_list,
    submit_public_application,
    track_application,
    update_applicant_status,
)
from education.education.portal_academics import (  # noqa: E402, F401
    add_course_topic,
    attach_course_to_program,
    create_section,
    create_student_direct,
    detach_course_from_program,
    get_academics_instructors,
    get_academics_programs_courses,
    get_academics_rooms,
    get_academics_sections,
    get_academics_students,
    get_student_detail,
    remove_course_topic,
    save_course,
    save_instructor,
    save_program,
    save_room,
    save_section,
    toggle_program_course_required,
    update_section_roster,
    update_student_direct,
)
from education.education.portal_courses import get_student_courses  # noqa: E402, F401
from education.education.portal_timetable import (  # noqa: E402, F401
    delete_course_schedule,
    generate_semester_timetable,
    get_timetable,
    get_timetable_options,
    save_course_schedule,
    validate_timetable_slot,
)
from education.education.portal_settings import (  # noqa: E402, F401
    get_academic_terms,
    get_academic_years,
    get_departments_and_batches,
    get_education_settings,
    save_academic_term,
    save_academic_year,
    save_department,
    save_student_batch,
    set_active_academic_term,
    set_active_academic_year,
    update_education_settings,
)
from education.education.portal_attendance import (  # noqa: E402, F401
    cancel_student_leave,
    export_defaulters_csv,
    get_admin_attendance_overview,
    get_attendance_roster,
    get_leave_requests,
    get_student_attendance_summary,
    get_student_leaves,
    get_teacher_attendance_options,
    mark_batch_attendance,
    review_leave_request,
    submit_student_leave,
)
from education.education.portal_exams import (  # noqa: E402, F401
    cancel_assessment_plan,
    get_assessment_plans,
    get_exam_analytics,
    get_exam_setup,
    get_gradebook_plans,
    get_gradebook_sheet,
    get_promotion_candidates,
    get_student_grades,
    promote_students_batch,
    save_assessment_criteria,
    save_assessment_group,
    save_assessment_plan,
    save_gradebook_scores,
    save_grading_scale,
)
from education.education.portal_fees import (  # noqa: E402, F401
    create_fee_schedule_and_generate,
    get_fee_receipt,
    get_fee_setup,
    get_finance_overview,
    get_student_fees,
    get_student_id_card,
    pay_student_fee,
    record_admin_payment,
    save_fee_category,
    save_fee_structure,
)
from education.education.portal_notices import (  # noqa: E402, F401
    create_notice,
    delete_notice,
    get_notices,
)
from education.education.portal_audit import (  # noqa: E402, F401
    get_audit_logs,
    wrap_audit_endpoints,
)
from education.education.portal_hall_tickets import (  # noqa: E402, F401
    get_admin_hall_tickets,
    get_student_hall_ticket,
    release_hall_ticket,
    save_hall_ticket_config,
    set_student_hall_ticket_override,
    verify_hall_ticket,
)

# Automatically audit-log every mutating teacher & admin portal endpoint
wrap_audit_endpoints(
    globals(),
    {
        # Hall Tickets
        "save_hall_ticket_config": ("Hall Tickets", "Saved hall ticket config", "Program"),
        "release_hall_ticket": ("Hall Tickets", "Released hall tickets", "Program"),
        "set_student_hall_ticket_override": ("Hall Tickets", "Updated unpaid hall ticket override", "Student"),
        # Admissions
        "update_applicant_status": ("Admissions", "Updated applicant status", "Student Applicant"),
        "enroll_applicant": ("Admissions", "Enrolled applicant", "Student"),
        # Academics
        "save_program": ("Academics", "Saved program", "Program"),
        "toggle_program_course_required": ("Academics", "Toggled required course", "Program"),
        "save_course": ("Academics", "Saved course", "Course"),
        "add_course_topic": ("Academics", "Added course topic", "Course"),
        "remove_course_topic": ("Academics", "Removed course topic", "Course"),
        "attach_course_to_program": ("Academics", "Attached course to program", "Program"),
        "detach_course_from_program": ("Academics", "Detached course from program", "Program"),
        "create_section": ("Academics", "Created section", "Student Group"),
        "save_section": ("Academics", "Saved section", "Student Group"),
        "update_section_roster": ("Academics", "Updated section roster", "Student Group"),
        "create_student_direct": ("Academics", "Created student", "Student"),
        "update_student_direct": ("Academics", "Updated student", "Student"),
        "save_instructor": ("Academics", "Saved instructor", "Instructor"),
        "save_room": ("Academics", "Saved room", "Classroom"),
        # Timetable
        "save_course_schedule": ("Timetable", "Saved course schedule", "Course Schedule"),
        "delete_course_schedule": ("Timetable", "Deleted course schedule", "Course Schedule"),
        "generate_semester_timetable": ("Timetable", "Generated semester timetable", "Course Schedule"),
        # Attendance & Leaves
        "mark_batch_attendance": ("Attendance", "Marked attendance", "Student Attendance"),
        "review_leave_request": ("Leaves", "Reviewed leave request", "Student Leave Application"),
        # Exams & Gradebook
        "save_grading_scale": ("Exams", "Saved grading scale", "Grading Scale"),
        "save_assessment_criteria": ("Exams", "Saved assessment criteria", "Assessment Criteria"),
        "save_assessment_group": ("Exams", "Saved assessment group", "Assessment Group"),
        "save_assessment_plan": ("Exams", "Saved assessment plan", "Assessment Plan"),
        "cancel_assessment_plan": ("Exams", "Cancelled assessment plan", "Assessment Plan"),
        "save_gradebook_scores": ("Gradebook", "Saved gradebook scores", "Assessment Plan"),
        "promote_students_batch": ("Exams", "Promoted students", "Program Enrollment"),
        # Fees & Finance
        "save_fee_category": ("Fees", "Saved fee category", "Fee Category"),
        "save_fee_structure": ("Fees", "Saved fee structure", "Fee Structure"),
        "create_fee_schedule_and_generate": ("Fees", "Generated fee schedule", "Fee Schedule"),
        "record_admin_payment": ("Fees", "Recorded payment", "Sales Invoice"),
        # Notices
        "create_notice": ("Notices", "Created notice", "Note"),
        "delete_notice": ("Notices", "Deleted notice", "Note"),
        # Settings
        "update_education_settings": ("Settings", "Updated education settings", "Education Settings"),
        "save_academic_year": ("Settings", "Saved academic year", "Academic Year"),
        "set_active_academic_year": ("Settings", "Set active academic year", "Academic Year"),
        "save_academic_term": ("Settings", "Saved academic term", "Academic Term"),
        "set_active_academic_term": ("Settings", "Set active academic term", "Academic Term"),
        "save_department": ("Settings", "Saved department", "Department"),
        "save_student_batch": ("Settings", "Saved student batch", "Student Batch Name"),
    },
)
