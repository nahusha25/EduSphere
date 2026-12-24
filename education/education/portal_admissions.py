import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import today, validate_email_address


def _require_admin():
    from education.education.portal_api import _require_role

    return _require_role("admin")


def _resolve_academic_term(academic_year: str, academic_term: str | None) -> str | None:
    if not academic_term:
        return None
    if frappe.db.exists("Academic Term", academic_term):
        return academic_term
    matched = frappe.db.get_value(
        "Academic Term",
        {"academic_year": academic_year, "term_name": academic_term},
        "name",
    )
    return matched


@frappe.whitelist(allow_guest=True)
def get_admission_options():
    """Public options for the /edu-portal/apply admission form."""
    settings = frappe.get_single("Education Settings")
    programs = frappe.get_all(
        "Program",
        fields=["name", "program_name"],
        order_by="program_name asc",
    )
    academic_years = frappe.get_all(
        "Academic Year",
        fields=["name", "academic_year_name"],
        order_by="year_start_date desc",
    )
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year"],
        order_by="term_start_date desc",
    )
    genders = frappe.get_all("Gender", pluck="name", order_by="name asc") or [
        "Male",
        "Female",
        "Other",
    ]
    return {
        "programs": programs,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "genders": genders,
        "defaults": {
            "academic_year": settings.current_academic_year or "2026-27",
            "academic_term": settings.current_academic_term or "",
        },
    }


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=20, seconds=3600)
def submit_public_application(
    first_name: str,
    last_name: str = "",
    student_email_id: str = "",
    student_mobile_number: str = "",
    gender: str = "",
    date_of_birth: str = "",
    program: str = "",
    academic_year: str = "",
    academic_term: str = "",
):
    """Public endpoint to create a native Student Applicant with status 'Applied'."""
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (student_email_id or "").strip().lower()
    program = (program or "").strip()
    academic_year = (academic_year or "").strip()

    if not first_name or not email or not program or not academic_year:
        frappe.throw(_("First Name, Email, Program, and Academic Year are required."))

    if not validate_email_address(email):
        frappe.throw(_("Please enter a valid email address."))

    if not frappe.db.exists("Program", program):
        frappe.throw(_("Selected Program '{0}' does not exist.").format(program))

    if not frappe.db.exists("Academic Year", academic_year):
        frappe.throw(_("Selected Academic Year '{0}' does not exist.").format(academic_year))

    if frappe.db.exists("Student", {"student_email_id": email}):
        frappe.throw(_("A student with email {0} is already enrolled.").format(email))

    existing_app = frappe.db.get_value(
        "Student Applicant",
        {"student_email_id": email, "application_status": ["in", ["Applied", "Approved", "Admitted"]]},
        "name",
    )
    if existing_app:
        frappe.throw(
            _("An active application ({0}) already exists for {1}.").format(existing_app, email)
        )

    resolved_term = _resolve_academic_term(academic_year, academic_term)
    if gender and not frappe.db.exists("Gender", gender):
        gender = ""

    doc = frappe.get_doc(
        {
            "doctype": "Student Applicant",
            "first_name": first_name,
            "last_name": last_name,
            "student_email_id": email,
            "student_mobile_number": (student_mobile_number or "").strip(),
            "gender": gender or None,
            "date_of_birth": date_of_birth or None,
            "program": program,
            "academic_year": academic_year,
            "academic_term": resolved_term,
            "application_date": today(),
            "application_status": "Applied",
        }
    )
    doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "name": doc.name,
        "applicant_name": f"{first_name} {last_name}".strip(),
        "student_email_id": email,
        "program": doc.program,
        "academic_year": doc.academic_year,
        "academic_term": doc.academic_term,
        "application_status": doc.application_status,
        "application_date": str(doc.application_date),
    }


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=600)
def track_application(application_id: str, email: str):
    """Public status lookup. Needs the matching email, and never says which of the two was wrong."""
    row = frappe.db.get_value(
        "Student Applicant",
        {
            "name": (application_id or "").strip(),
            "student_email_id": (email or "").strip().lower(),
        },
        ["name", "title", "program", "academic_year", "application_date", "application_status"],
        as_dict=True,
    )
    if not row:
        frappe.throw(_("No application matches that Application ID and email address."))

    next_steps = {
        "Applied": _("Your application is waiting for review by the admissions office."),
        "Approved": _("Your application is approved. The admissions office will complete your enrollment."),
        "Admitted": _("You are enrolled. Sign in to the student portal with your registered email."),
        "Rejected": _("Your application was not accepted. Contact the admissions office for details."),
    }
    return {
        "name": row.name,
        "applicant_name": row.title,
        "program": row.program,
        "academic_year": row.academic_year,
        "application_date": str(row.application_date or ""),
        "application_status": row.application_status,
        "message": next_steps.get(row.application_status, ""),
    }


@frappe.whitelist(allow_guest=True)
def get_admissions_list(status: str | None = None, search: str | None = None):
    """Admin endpoint to list Student Applicants with status counts and section options."""
    _require_admin()

    all_rows = frappe.get_all(
        "Student Applicant",
        fields=[
            "name",
            "title",
            "first_name",
            "last_name",
            "student_email_id",
            "student_mobile_number",
            "gender",
            "date_of_birth",
            "program",
            "academic_year",
            "academic_term",
            "application_date",
            "application_status",
            "creation",
        ],
        order_by="creation desc",
    )

    counts = {
        "All": len(all_rows),
        "Applied": sum(1 for r in all_rows if r.application_status == "Applied"),
        "Approved": sum(1 for r in all_rows if r.application_status == "Approved"),
        "Admitted": sum(1 for r in all_rows if r.application_status == "Admitted"),
        "Rejected": sum(1 for r in all_rows if r.application_status == "Rejected"),
    }

    filtered = all_rows
    if status and status != "All":
        filtered = [r for r in filtered if r.application_status == status]

    if search:
        q = search.strip().lower()
        filtered = [
            r
            for r in filtered
            if q in (r.name or "").lower()
            or q in (r.first_name or "").lower()
            or q in (r.last_name or "").lower()
            or q in (r.student_email_id or "").lower()
            or q in (r.program or "").lower()
        ]

    for r in filtered:
        r["full_name"] = r.get("title") or f"{r.get('first_name') or ''} {r.get('last_name') or ''}".strip()
        r["application_date"] = str(r.get("application_date") or "")

    # Section options grouped by Program
    groups = frappe.get_all(
        "Student Group",
        fields=["name", "student_group_name", "program", "max_strength"],
        order_by="student_group_name asc",
    )
    sections_by_program = {}
    for g in groups:
        cnt = frappe.db.count("Student Group Student", {"parent": g.name, "active": 1})
        sections_by_program.setdefault(g.program, []).append(
            {
                "name": g.name,
                "student_group_name": g.student_group_name,
                "student_count": cnt,
                "max_strength": g.max_strength or 30,
            }
        )

    return {
        "applicants": filtered,
        "counts": counts,
        "sections_by_program": sections_by_program,
        "programs": frappe.get_all("Program", pluck="name", order_by="program_name asc"),
    }


@frappe.whitelist(allow_guest=True)
def update_applicant_status(applicant_id: str, status: str):
    """Admin endpoint to Approve or Reject a Student Applicant."""
    _require_admin()

    if status not in ("Approved", "Rejected"):
        frappe.throw(_("Invalid status transition. Must be Approved or Rejected."))

    if not frappe.db.exists("Student Applicant", applicant_id):
        frappe.throw(_("Student Applicant {0} not found.").format(applicant_id))

    doc = frappe.get_doc("Student Applicant", applicant_id)
    if doc.application_status == "Admitted":
        frappe.throw(_("Admitted applicants cannot be changed."))

    doc.application_status = status
    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {"name": doc.name, "application_status": doc.application_status}


@frappe.whitelist(allow_guest=True)
def enroll_applicant(applicant_id: str, student_group: str, password: str = "Demo@1234"):
    """One-click enrollment: User -> Student -> Program Enrollment -> Student Group -> Admitted."""
    ctx = _require_admin()
    prev_user = frappe.session.user
    frappe.set_user(ctx["user"])
    try:
        return _enroll_applicant_impl(applicant_id, student_group, password)
    finally:
        frappe.set_user(prev_user)


def _enroll_applicant_impl(applicant_id: str, student_group: str, password: str = "Demo@1234"):

    if not frappe.db.exists("Student Applicant", applicant_id):
        frappe.throw(_("Student Applicant {0} not found.").format(applicant_id))

    applicant = frappe.get_doc("Student Applicant", applicant_id)
    if applicant.application_status != "Approved":
        frappe.throw(_("Only Approved applicants can be enrolled."))

    if not student_group or not frappe.db.exists("Student Group", student_group):
        frappe.throw(_("Please select a valid Section (Student Group)."))

    sg_doc = frappe.get_doc("Student Group", student_group)
    if sg_doc.program and sg_doc.program != applicant.program:
        frappe.throw(
            _("Section {0} belongs to {1}, not {2}.").format(
                student_group, sg_doc.program, applicant.program
            )
        )

    email = (applicant.student_email_id or "").strip().lower()
    if not email:
        frappe.throw(_("Applicant does not have an email address."))

    from education.education.portal_academics import ensure_email_available_for

    ensure_email_available_for(email, "Student")
    pwd = (password or "").strip() or "Demo@1234"

    # 1. Create or update Frappe User with Student role (portal-only)
    if frappe.db.exists("User", email):
        user_doc = frappe.get_doc("User", email)
        user_doc.enabled = 1
        user_doc.user_type = "Website User"
        if not any(r.role == "Student" for r in user_doc.roles):
            user_doc.append("roles", {"role": "Student"})
        user_doc.new_password = pwd
        user_doc.save(ignore_permissions=True)
    else:
        user_doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": applicant.first_name,
                "last_name": applicant.last_name or "",
                "enabled": 1,
                "user_type": "Website User",
                "send_welcome_email": 0,
                "new_password": pwd,
                "roles": [{"role": "Student"}],
            }
        )
        user_doc.insert(ignore_permissions=True)

    # 2. Create Student record linked to student_applicant & user
    existing_student = frappe.db.get_value("Student", {"student_email_id": email}, "name")
    if existing_student:
        student_doc = frappe.get_doc("Student", existing_student)
    else:
        student_doc = frappe.get_doc(
            {
                "doctype": "Student",
                "first_name": applicant.first_name,
                "last_name": applicant.last_name or "",
                "student_email_id": email,
                "student_mobile_number": applicant.student_mobile_number,
                "gender": applicant.gender,
                "date_of_birth": applicant.date_of_birth,
                "user": email,
                "student_applicant": applicant.name,
                "joining_date": today(),
                "enabled": 1,
            }
        )
        student_doc.insert(ignore_permissions=True)

    # 3. Create & submit Program Enrollment with all program courses
    prog_doc = frappe.get_doc("Program", applicant.program)
    pe = frappe.get_doc(
        {
            "doctype": "Program Enrollment",
            "student": student_doc.name,
            "program": applicant.program,
            "academic_year": applicant.academic_year,
            "academic_term": applicant.academic_term or sg_doc.academic_term,
            "enrollment_date": today(),
        }
    )
    for pc in prog_doc.courses:
        pe.append("courses", {"course": pc.course})
    pe.insert(ignore_permissions=True)
    pe.submit()

    # 4. Append student to selected Student Group
    already_in_group = any(s.student == student_doc.name for s in sg_doc.students)
    if not already_in_group:
        next_roll = max([s.group_roll_number or 0 for s in sg_doc.students], default=0) + 1
        sg_doc.append(
            "students",
            {
                "student": student_doc.name,
                "student_name": student_doc.student_name,
                "group_roll_number": next_roll,
                "active": 1,
            },
        )
        sg_doc.save(ignore_permissions=True)

    # 5. Ensure Course Enrollment exists for every course in the Program Enrollment
    for pc in pe.courses:
        if not frappe.db.exists(
            "Course Enrollment",
            {"student": student_doc.name, "course": pc.course, "program_enrollment": pe.name},
        ):
            ce = frappe.get_doc(
                {
                    "doctype": "Course Enrollment",
                    "program_enrollment": pe.name,
                    "student": student_doc.name,
                    "course": pc.course,
                    "enrollment_date": today(),
                }
            )
            ce.insert(ignore_permissions=True)

    # 6. Auto-generate fee Sales Invoice from the program's submitted Fee Structure
    fee_invoice = None
    try:
        from education.education.portal_fees import ensure_student_fee_invoice

        frappe.db.savepoint("auto_fee_invoice")
        fee_invoice = ensure_student_fee_invoice(
            student_doc=student_doc,
            program=applicant.program,
            academic_year=applicant.academic_year,
            academic_term=applicant.academic_term or sg_doc.academic_term,
            student_group=sg_doc.name,
        )
    except Exception:
        # Keep the enrollment, but drop any half-created invoice
        frappe.db.rollback(save_point="auto_fee_invoice")
        frappe.clear_messages()
        frappe.log_error(frappe.get_traceback(), "Auto Fee Invoice on Applicant Enrollment Failed")

    # 7. Update Student Applicant status to Admitted
    applicant.reload()
    applicant.application_status = "Admitted"
    applicant.save(ignore_permissions=True)

    frappe.db.commit()

    return {
        "applicant": applicant.name,
        "application_status": applicant.application_status,
        "student": student_doc.name,
        "student_name": student_doc.student_name,
        "user": email,
        "program_enrollment": pe.name,
        "student_group": sg_doc.name,
        "fee_invoice": fee_invoice,
    }
