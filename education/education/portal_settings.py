import frappe
from frappe import _


def _require_admin():
    from education.education.portal_api import _require_role

    return _require_role("admin")


@frappe.whitelist(allow_guest=True)
def get_education_settings():
    """Return Education Settings fields plus dropdown options for Academic Year and Term."""
    _require_admin()
    s = frappe.get_single("Education Settings")
    academic_years = frappe.get_all(
        "Academic Year",
        fields=["name", "academic_year_name", "year_start_date", "year_end_date"],
        order_by="year_start_date desc",
    )
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year", "term_start_date", "term_end_date", "title"],
        order_by="term_start_date desc",
    )
    for ay in academic_years:
        ay["year_start_date"] = str(ay.get("year_start_date") or "")
        ay["year_end_date"] = str(ay.get("year_end_date") or "")
    for at in academic_terms:
        at["term_start_date"] = str(at.get("term_start_date") or "")
        at["term_end_date"] = str(at.get("term_end_date") or "")

    return {
        "settings": {
            "school_college_name_abbreviation": s.school_college_name_abbreviation or "",
            "current_academic_year": s.current_academic_year or "",
            "current_academic_term": s.current_academic_term or "",
            "attendance_freeze_date": str(s.attendance_freeze_date or ""),
            "validate_batch": int(s.validate_batch or 0),
            "validate_course": int(s.validate_course or 0),
            "academic_term_reqd": int(s.academic_term_reqd or 0),
            "attendance_based_on_course_schedule": int(s.attendance_based_on_course_schedule or 0),
            "user_creation_skip": int(s.user_creation_skip or 0),
            "instructor_created_by": s.instructor_created_by or "Full Name",
        },
        "academic_years": academic_years,
        "academic_terms": academic_terms,
    }


@frappe.whitelist(allow_guest=True)
def update_education_settings(
    school_college_name_abbreviation: str | None = None,
    current_academic_year: str | None = None,
    current_academic_term: str | None = None,
    attendance_freeze_date: str | None = None,
    validate_batch: int = 0,
    validate_course: int = 0,
    academic_term_reqd: int = 0,
    attendance_based_on_course_schedule: int = 0,
    user_creation_skip: int = 0,
    instructor_created_by: str | None = None,
):
    """Update native Education Settings Single DocType."""
    _require_admin()
    s = frappe.get_single("Education Settings")

    if school_college_name_abbreviation is not None:
        s.school_college_name_abbreviation = school_college_name_abbreviation.strip()
    if current_academic_year is not None:
        if current_academic_year and not frappe.db.exists("Academic Year", current_academic_year):
            frappe.throw(_("Academic Year '{0}' not found.").format(current_academic_year))
        s.current_academic_year = current_academic_year or None
    if current_academic_term is not None:
        if current_academic_term and not frappe.db.exists("Academic Term", current_academic_term):
            frappe.throw(_("Academic Term '{0}' not found.").format(current_academic_term))
        s.current_academic_term = current_academic_term or None
    if attendance_freeze_date is not None:
        s.attendance_freeze_date = attendance_freeze_date or None

    s.validate_batch = int(validate_batch or 0)
    s.validate_course = int(validate_course or 0)
    s.academic_term_reqd = int(academic_term_reqd or 0)
    s.attendance_based_on_course_schedule = int(attendance_based_on_course_schedule or 0)
    s.user_creation_skip = int(user_creation_skip or 0)
    if instructor_created_by in ("Full Name", "Naming Series", "Employee Number"):
        s.instructor_created_by = instructor_created_by

    s.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def get_academic_years():
    """List all Academic Years and the currently active one."""
    _require_admin()
    s = frappe.get_single("Education Settings")
    rows = frappe.get_all(
        "Academic Year",
        fields=["name", "academic_year_name", "year_start_date", "year_end_date"],
        order_by="year_start_date desc",
    )
    for r in rows:
        r["year_start_date"] = str(r.get("year_start_date") or "")
        r["year_end_date"] = str(r.get("year_end_date") or "")
    return {"academic_years": rows, "active": s.current_academic_year or ""}


@frappe.whitelist(allow_guest=True)
def save_academic_year(
    academic_year_name: str,
    year_start_date: str,
    year_end_date: str,
    original_name: str | None = None,
):
    """Create or update an Academic Year."""
    _require_admin()
    academic_year_name = (academic_year_name or "").strip()
    if not academic_year_name or not year_start_date or not year_end_date:
        frappe.throw(_("Academic Year Name, Start Date, and End Date are required."))

    if original_name and frappe.db.exists("Academic Year", original_name):
        target = original_name
        if original_name != academic_year_name:
            frappe.rename_doc("Academic Year", original_name, academic_year_name, force=True)
            target = academic_year_name
        doc = frappe.get_doc("Academic Year", target)
        doc.academic_year_name = academic_year_name
        doc.year_start_date = year_start_date
        doc.year_end_date = year_end_date
        doc.save(ignore_permissions=True)
    else:
        if frappe.db.exists("Academic Year", academic_year_name):
            frappe.throw(_("Academic Year '{0}' already exists.").format(academic_year_name))
        doc = frappe.get_doc(
            {
                "doctype": "Academic Year",
                "academic_year_name": academic_year_name,
                "year_start_date": year_start_date,
                "year_end_date": year_end_date,
            }
        )
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name}


@frappe.whitelist(allow_guest=True)
def set_active_academic_year(academic_year: str):
    """Set Education Settings.current_academic_year."""
    _require_admin()
    if not frappe.db.exists("Academic Year", academic_year):
        frappe.throw(_("Academic Year '{0}' not found.").format(academic_year))
    s = frappe.get_single("Education Settings")
    s.current_academic_year = academic_year
    s.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True, "current_academic_year": academic_year}


@frappe.whitelist(allow_guest=True)
def get_academic_terms():
    """List all Academic Terms and the currently active one."""
    _require_admin()
    s = frappe.get_single("Education Settings")
    rows = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year", "term_start_date", "term_end_date", "title"],
        order_by="term_start_date desc",
    )
    for r in rows:
        r["term_start_date"] = str(r.get("term_start_date") or "")
        r["term_end_date"] = str(r.get("term_end_date") or "")
    years = frappe.get_all("Academic Year", pluck="name", order_by="year_start_date desc")
    return {"academic_terms": rows, "academic_years": years, "active": s.current_academic_term or ""}


@frappe.whitelist(allow_guest=True)
def save_academic_term(
    term_name: str,
    academic_year: str,
    term_start_date: str,
    term_end_date: str,
    original_name: str | None = None,
):
    """Create or update an Academic Term linked to an Academic Year."""
    _require_admin()
    term_name = (term_name or "").strip()
    academic_year = (academic_year or "").strip()
    if not term_name or not academic_year or not term_start_date or not term_end_date:
        frappe.throw(_("Term Name, Academic Year, Start Date, and End Date are required."))
    if not frappe.db.exists("Academic Year", academic_year):
        frappe.throw(_("Academic Year '{0}' not found.").format(academic_year))

    if original_name and frappe.db.exists("Academic Term", original_name):
        doc = frappe.get_doc("Academic Term", original_name)
        doc.term_name = term_name
        doc.academic_year = academic_year
        doc.term_start_date = term_start_date
        doc.term_end_date = term_end_date
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Academic Term",
                "term_name": term_name,
                "academic_year": academic_year,
                "term_start_date": term_start_date,
                "term_end_date": term_end_date,
            }
        )
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "term_name": doc.term_name, "academic_year": doc.academic_year}


@frappe.whitelist(allow_guest=True)
def set_active_academic_term(academic_term: str):
    """Set Education Settings.current_academic_term."""
    _require_admin()
    if not frappe.db.exists("Academic Term", academic_term):
        frappe.throw(_("Academic Term '{0}' not found.").format(academic_term))
    s = frappe.get_single("Education Settings")
    s.current_academic_term = academic_term
    s.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True, "current_academic_term": academic_term}


@frappe.whitelist(allow_guest=True)
def get_departments_and_batches():
    """List native Department (non-group) and Student Batch Name records."""
    _require_admin()
    departments = frappe.get_all(
        "Department",
        filters={"is_group": 0},
        fields=["name", "department_name", "company"],
        order_by="department_name asc",
    )
    batches = frappe.get_all(
        "Student Batch Name",
        fields=["name", "batch_name"],
        order_by="batch_name asc",
    )
    return {"departments": departments, "batches": batches}


@frappe.whitelist(allow_guest=True)
def save_department(department_name: str):
    """Create a native Department record."""
    _require_admin()
    department_name = (department_name or "").strip()
    if not department_name:
        frappe.throw(_("Department Name is required."))

    companies = frappe.get_all("Company", pluck="name")
    company = companies[0] if companies else None
    if frappe.db.exists("Department", {"department_name": department_name}):
        frappe.throw(_("Department '{0}' already exists.").format(department_name))

    root_dept = frappe.db.get_value("Department", {"is_group": 1}, "name")
    doc = frappe.get_doc(
        {
            "doctype": "Department",
            "department_name": department_name,
            "company": company,
            "parent_department": root_dept,
            "is_group": 0,
        }
    )
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"name": doc.name, "department_name": doc.department_name}


@frappe.whitelist(allow_guest=True)
def save_student_batch(batch_name: str):
    """Create a native Student Batch Name record."""
    _require_admin()
    batch_name = (batch_name or "").strip()
    if not batch_name:
        frappe.throw(_("Batch Name is required."))
    if frappe.db.exists("Student Batch Name", batch_name):
        frappe.throw(_("Batch '{0}' already exists.").format(batch_name))

    doc = frappe.get_doc({"doctype": "Student Batch Name", "batch_name": batch_name})
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"name": doc.name, "batch_name": doc.batch_name}
