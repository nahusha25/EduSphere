import contextlib
import json
import secrets

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, today


MODE_MAP = {
    "Cash": "Cash",
    "Card": "Credit Card",
    "Credit Card": "Credit Card",
    "Debit Card": "Credit Card",
    "UPI": "Wire Transfer",
    "NetBanking": "Wire Transfer",
    "Bank Transfer": "Wire Transfer",
    "Wire Transfer": "Wire Transfer",
}


@contextlib.contextmanager
def _as_admin():
    """Temporarily run ERPNext/Education ORM writes as Administrator after portal RBAC checks."""
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        yield
    finally:
        frappe.set_user(prev_user)


def get_school_company() -> str | None:
    """Company that carries the school's accounts.

    A site can hold unrelated companies, so without a default company use the one the
    school already bills from rather than whichever company was edited last.
    """
    return (
        frappe.defaults.get_global_default("company")
        or frappe.db.get_value(
            "Fee Structure", {"docstatus": 1, "company": ["is", "set"]}, "company", order_by="creation desc"
        )
        or frappe.db.get_value("Company", {}, "name", order_by="creation asc")
    )


def _get_company_context(company: str | None = None) -> tuple[str, str, str, str]:
    company = company or get_school_company()
    abbr = frappe.db.get_value("Company", company, "abbr") or "DU"
    receivable = (
        frappe.db.get_value("Company", company, "default_receivable_account")
        or frappe.db.get_value("Account", {"company": company, "account_type": "Receivable", "is_group": 0}, "name")
        or f"Debtors - {abbr}"
    )
    paid_to = (
        frappe.db.get_value("Account", {"company": company, "account_type": "Cash", "is_group": 0}, "name")
        or frappe.db.get_value("Account", {"company": company, "account_type": "Bank", "is_group": 0}, "name")
        or f"Cash - {abbr}"
    )
    return company, abbr, receivable, paid_to


def _invoice_status_label(inv, today_str: str) -> str:
    if flt(inv.outstanding_amount) <= 0:
        return "Paid"
    if inv.due_date and str(inv.due_date) < today_str:
        return "Overdue"
    return "Pending"


def _get_student_program_section_map() -> dict[str, dict]:
    enrollments = frappe.get_all(
        "Program Enrollment",
        filters={"docstatus": 1},
        fields=["student", "program", "academic_year"],
        order_by="creation desc",
    )
    prog_by_student = {}
    for e in enrollments:
        if e.student not in prog_by_student:
            prog_by_student[e.student] = e.program

    sg_rows = frappe.get_all(
        "Student Group Student",
        filters={"active": 1, "parenttype": "Student Group"},
        fields=["student", "parent", "group_roll_number"],
    )
    sec_by_student = {}
    for r in sg_rows:
        if r.student not in sec_by_student:
            sec_by_student[r.student] = {"section": r.parent, "roll_number": r.group_roll_number}

    all_students = set(prog_by_student.keys()) | set(sec_by_student.keys())
    name_by_student = {}
    if all_students:
        for s_row in frappe.get_all(
            "Student",
            filters={"name": ["in", list(all_students)]},
            fields=["name", "student_name"],
            order_by="name asc",
        ):
            name_by_student[s_row.name] = s_row.student_name or s_row.name
    return {
        st: {
            "student_name": name_by_student.get(st, st),
            "program": prog_by_student.get(st, ""),
            "section": sec_by_student.get(st, {}).get("section", ""),
            "roll_number": sec_by_student.get(st, {}).get("roll_number", ""),
        }
        for st in all_students
    }


def _get_linked_payment_entries(invoice_names: list[str]) -> dict[str, list[dict]]:
    if not invoice_names:
        return {}
    refs = frappe.get_all(
        "Payment Entry Reference",
        filters={
            "reference_doctype": "Sales Invoice",
            "reference_name": ["in", invoice_names],
            "docstatus": 1,
        },
        fields=["parent", "reference_name", "allocated_amount"],
    )
    pe_names = list({r.parent for r in refs})
    pe_meta = {}
    if pe_names:
        for pe in frappe.get_all(
            "Payment Entry",
            filters={"name": ["in", pe_names], "docstatus": 1},
            fields=["name", "posting_date", "mode_of_payment", "reference_no", "reference_date", "paid_amount"],
        ):
            pe_meta[pe.name] = pe

    out = {}
    for r in refs:
        pe = pe_meta.get(r.parent)
        if not pe:
            continue
        out.setdefault(r.reference_name, []).append(
            {
                "name": pe.name,
                "posting_date": str(pe.posting_date),
                "mode_of_payment": pe.mode_of_payment or "Cash",
                "reference_no": pe.reference_no or pe.name,
                "reference_date": str(pe.reference_date or pe.posting_date),
                "allocated_amount": flt(r.allocated_amount),
            }
        )
    for payments in out.values():
        payments.sort(key=lambda p: (p["posting_date"], p["name"]), reverse=True)
    return out


def _create_and_submit_payment_entry(
    invoice_name: str,
    payment_method: str,
    reference_no: str,
    payment_date: str | None = None,
    amount: float | None = None,
) -> dict:
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

    # The receiving account must belong to the company that raised the invoice
    invoice_company = frappe.db.get_value("Sales Invoice", invoice_name, "company")
    default_paid_to = _get_company_context(invoice_company)[3]
    ref_date = str(getdate(payment_date)) if payment_date else today()
    mop = MODE_MAP.get(payment_method, "Cash")
    if not frappe.db.exists("Mode of Payment", mop):
        mop = "Cash" if frappe.db.exists("Mode of Payment", "Cash") else None

    with _as_admin():
        pe = get_payment_entry("Sales Invoice", invoice_name, party_amount=amount)
        pe.paid_to = default_paid_to
        if mop:
            pe.mode_of_payment = mop
        pe.posting_date = ref_date
        pe.reference_no = reference_no
        pe.reference_date = ref_date
        pe.flags.ignore_permissions = True
        pe.insert()
        pe.submit()

    return {
        "payment_entry": pe.name,
        "reference_no": pe.reference_no,
        "posting_date": str(pe.posting_date),
        "paid_amount": flt(pe.paid_amount),
    }


# ---------------------------------------------------------------------------
# 1. Admin Finance Console
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_finance_overview(
    status: str = "All",
    program: str = "All",
    student_group: str = "All",
    search: str = "",
):
    """Campus-wide finance KPIs, program/section breakdown, and filterable Sales Invoices."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    today_str = today()

    raw_invoices = frappe.get_all(
        "Sales Invoice",
        filters={"docstatus": 1, "student": ["is", "set"]},
        fields=[
            "name",
            "student",
            "customer_name",
            "posting_date",
            "due_date",
            "grand_total",
            "outstanding_amount",
            "fee_schedule",
        ],
        order_by="posting_date desc, creation desc",
    )

    st_map = _get_student_program_section_map()
    inv_names = [i.name for i in raw_invoices]
    pe_map = _get_linked_payment_entries(inv_names)

    total_billed = 0.0
    total_collected = 0.0
    total_pending = 0.0
    total_overdue = 0.0
    paid_count = 0
    pending_count = 0
    overdue_count = 0

    prog_stats = {}
    sec_stats = {}
    filtered = []
    q = (search or "").strip().lower()

    for inv in raw_invoices:
        st_info = st_map.get(inv.student, {})
        st_prog = st_info.get("program", "")
        st_sec = st_info.get("section", "")
        st_status = _invoice_status_label(inv, today_str)

        grand = flt(inv.grand_total)
        out_amt = flt(inv.outstanding_amount)
        paid_amt = max(grand - out_amt, 0.0)

        total_billed += grand
        total_collected += paid_amt
        if st_status == "Paid":
            paid_count += 1
        elif st_status == "Overdue":
            overdue_count += 1
            total_overdue += out_amt
        else:
            pending_count += 1
            total_pending += out_amt

        if st_prog:
            ps = prog_stats.setdefault(st_prog, {"program": st_prog, "billed": 0.0, "collected": 0.0, "pending": 0.0})
            ps["billed"] += grand
            ps["collected"] += paid_amt
            ps["pending"] += out_amt

        if st_sec:
            ss = sec_stats.setdefault(st_sec, {"section": st_sec, "program": st_prog, "billed": 0.0, "collected": 0.0, "pending": 0.0})
            ss["billed"] += grand
            ss["collected"] += paid_amt
            ss["pending"] += out_amt

        if status and status != "All" and st_status != status:
            continue
        if program and program != "All" and st_prog != program:
            continue
        if student_group and student_group != "All" and st_sec != student_group:
            continue
        if q and q not in (inv.customer_name or "").lower() and q not in (inv.student or "").lower() and q not in inv.name.lower():
            continue

        filtered.append(
            {
                "name": inv.name,
                "student": inv.student,
                "student_name": inv.customer_name or inv.student,
                "program": st_prog,
                "section": st_sec,
                "posting_date": str(inv.posting_date),
                "due_date": str(inv.due_date or ""),
                "grand_total": grand,
                "paid_amount": paid_amt,
                "outstanding_amount": out_amt,
                "status": st_status,
                "fee_schedule": inv.fee_schedule or "",
                "payments": pe_map.get(inv.name, []),
            }
        )

    # Build per-student paid vs. not-paid summary across all active students
    student_agg = {}
    for st_id, info in st_map.items():
        student_agg[st_id] = {
            "student": st_id,
            "student_name": info.get("student_name") or st_id,
            "program": info.get("program", ""),
            "section": info.get("section", ""),
            "total_billed": 0.0,
            "paid_amount": 0.0,
            "outstanding_amount": 0.0,
            "invoice_count": 0,
            "paid_invoice_count": 0,
            "unpaid_invoice_count": 0,
            "overdue_invoice_count": 0,
            "latest_invoice": "",
            "due_date": "",
            "payable_invoice": "",
            "payable_amount": 0.0,
        }

    for inv in raw_invoices:
        st_info = st_map.get(inv.student, {})
        st_status = _invoice_status_label(inv, today_str)
        grand = flt(inv.grand_total)
        out_amt = flt(inv.outstanding_amount)
        paid_amt = max(grand - out_amt, 0.0)
        entry = student_agg.setdefault(
            inv.student,
            {
                "student": inv.student,
                "student_name": inv.customer_name or st_info.get("student_name") or inv.student,
                "program": st_info.get("program", ""),
                "section": st_info.get("section", ""),
                "total_billed": 0.0,
                "paid_amount": 0.0,
                "outstanding_amount": 0.0,
                "invoice_count": 0,
                "paid_invoice_count": 0,
                "unpaid_invoice_count": 0,
                "overdue_invoice_count": 0,
                "latest_invoice": "",
                "due_date": "",
                "payable_invoice": "",
                "payable_amount": 0.0,
            },
        )
        entry["total_billed"] += grand
        entry["paid_amount"] += paid_amt
        entry["outstanding_amount"] += out_amt
        entry["invoice_count"] += 1
        if (not entry.get("student_name") or entry["student_name"] == inv.student) and inv.customer_name:
            entry["student_name"] = inv.customer_name
        if st_status == "Paid":
            entry["paid_invoice_count"] += 1
        else:
            entry["unpaid_invoice_count"] += 1
            if st_status == "Overdue":
                entry["overdue_invoice_count"] += 1
        # Rows arrive newest first, so the last unpaid one seen is the oldest: collect that first
        if out_amt > 0:
            entry["payable_invoice"] = inv.name
            entry["payable_amount"] = out_amt
        if not entry["latest_invoice"]:
            entry["latest_invoice"] = inv.name
            entry["due_date"] = str(inv.due_date or "")

    paid_students_count = 0
    unpaid_students_count = 0
    student_fee_status = []
    for entry in sorted(student_agg.values(), key=lambda x: (x["student_name"] or x["student"]).lower()):
        if entry["invoice_count"] == 0:
            fee_status = "No Invoice"
            is_paid = False
        elif entry["outstanding_amount"] <= 0.01:
            fee_status = "Paid"
            is_paid = True
            paid_students_count += 1
        elif entry["overdue_invoice_count"] > 0:
            fee_status = "Overdue"
            is_paid = False
            unpaid_students_count += 1
        else:
            fee_status = "Not Paid"
            is_paid = False
            unpaid_students_count += 1

        entry["fee_status"] = fee_status
        entry["is_paid"] = is_paid

        if program and program != "All" and entry["program"] != program:
            continue
        if student_group and student_group != "All" and entry["section"] != student_group:
            continue
        if q and q not in (entry["student_name"] or "").lower() and q not in (entry["student"] or "").lower() and q not in (entry["latest_invoice"] or "").lower():
            continue
        student_fee_status.append(entry)

    collection_pct = round((total_collected / total_billed) * 100.0, 1) if total_billed else 0.0

    return {
        "kpis": {
            "total_billed": total_billed,
            "total_collected": total_collected,
            "total_pending": total_pending,
            "total_overdue": total_overdue,
            "collection_pct": collection_pct,
            "paid_count": paid_count,
            "pending_count": pending_count,
            "overdue_count": overdue_count,
            "total_invoices": len(raw_invoices),
            "paid_students_count": paid_students_count,
            "unpaid_students_count": unpaid_students_count,
            "currency": "INR",
        },
        "program_breakdown": sorted(prog_stats.values(), key=lambda x: x["program"]),
        "section_breakdown": sorted(sec_stats.values(), key=lambda x: x["section"]),
        "invoices": filtered,
        "students": student_fee_status,
    }


@frappe.whitelist(allow_guest=True)
def get_fee_setup():
    """Return Fee Categories, Fee Structures, Fee Schedules, and configuration options."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    company, _abbr, receivable, _paid_to = _get_company_context()

    categories = frappe.get_all("Fee Category", fields=["name", "category_name", "description"], order_by="category_name asc")

    structures_raw = frappe.get_all(
        "Fee Structure",
        filters={"docstatus": ["!=", 2]},
        fields=["name", "program", "academic_year", "academic_term", "total_amount", "docstatus", "receivable_account"],
        order_by="creation desc",
    )
    structures = []
    for fs in structures_raw:
        comps = frappe.get_all(
            "Fee Component",
            filters={"parent": fs.name, "parenttype": "Fee Structure"},
            fields=["fees_category", "item", "amount", "total"],
            order_by="idx asc",
        )
        structures.append({**fs, "components": comps})

    schedules_raw = frappe.get_all(
        "Fee Schedule",
        filters={"docstatus": ["!=", 2]},
        fields=["name", "fee_structure", "program", "academic_year", "academic_term", "posting_date", "due_date", "total_amount", "status", "docstatus"],
        order_by="creation desc",
    )
    schedules = []
    for fsc in schedules_raw:
        sgs = frappe.get_all(
            "Fee Schedule Student Group",
            filters={"parent": fsc.name, "parenttype": "Fee Schedule"},
            fields=["student_group", "total_students"],
        )
        schedules.append({**fsc, "posting_date": str(fsc.posting_date), "due_date": str(fsc.due_date), "student_groups": sgs})

    programs = frappe.get_all("Program", fields=["name", "program_name"], order_by="name asc")
    sections = frappe.get_all("Student Group", filters={"disabled": 0}, fields=["name", "student_group_name", "program", "academic_year", "academic_term"], order_by="student_group_name asc")
    academic_years = frappe.get_all("Academic Year", fields=["name"], order_by="year_start_date desc")
    academic_terms = frappe.get_all("Academic Term", fields=["name", "term_name", "academic_year"], order_by="term_start_date desc")
    modes = frappe.get_all("Mode of Payment", fields=["name", "type"], order_by="name asc")
    edu = frappe.get_single("Education Settings")

    return {
        "fee_categories": categories,
        "fee_structures": structures,
        "fee_schedules": schedules,
        "programs": programs,
        "sections": sections,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "modes_of_payment": modes,
        "company": company,
        "receivable_account": receivable,
        "current_academic_year": edu.current_academic_year,
        "current_academic_term": edu.current_academic_term,
    }


@frappe.whitelist(allow_guest=True)
def save_fee_category(category_name: str, description: str = ""):
    """Create or update a native Fee Category."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    name = (category_name or "").strip()
    if not name:
        frappe.throw(_("Fee Category Name is required"))

    with _as_admin():
        if frappe.db.exists("Fee Category", name):
            doc = frappe.get_doc("Fee Category", name)
            doc.description = description or ""
            doc.flags.ignore_permissions = True
            doc.save()
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "Fee Category",
                    "category_name": name,
                    "description": description or "",
                }
            )
            doc.insert(ignore_permissions=True)
    return {"name": doc.name, "category_name": doc.category_name}


@frappe.whitelist(allow_guest=True)
def save_fee_structure(
    program: str,
    academic_year: str,
    academic_term: str | None = None,
    components=None,
):
    """Create and submit a native Fee Structure with Fee Component rows."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    if isinstance(components, str):
        components = json.loads(components)
    components = components or []

    if not program or not academic_year or not components:
        frappe.throw(_("Program, Academic Year, and at least one Fee Component are required"))

    company, _abbr, receivable, _paid_to = _get_company_context()

    with _as_admin():
        doc = frappe.new_doc("Fee Structure")
        doc.program = program
        doc.academic_year = academic_year
        doc.academic_term = academic_term or None
        doc.company = company
        doc.currency = "INR"
        doc.receivable_account = receivable
        for c in components:
            cat = c.get("fees_category")
            amt = flt(c.get("amount"))
            if not cat or amt <= 0:
                frappe.throw(_("Each fee component requires a Fee Category and positive Amount"))
            doc.append(
                "components",
                {
                    "fees_category": cat,
                    "item": cat,
                    "amount": amt,
                    "total": amt,
                },
            )
        doc.flags.ignore_permissions = True
        doc.insert()
        doc.submit()

    return {"name": doc.name, "total_amount": flt(doc.total_amount), "docstatus": doc.docstatus}


@frappe.whitelist(allow_guest=True)
def create_fee_schedule_and_generate(
    fee_structure: str,
    student_group: str,
    due_date: str,
    posting_date: str | None = None,
):
    """Create & submit a native Fee Schedule for a section and generate submitted Sales Invoices."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    from education.education.doctype.fee_schedule.fee_schedule import generate_fees

    if not fee_structure or not student_group or not due_date:
        frappe.throw(_("Fee Structure, Section, and Due Date are required"))
    if not frappe.db.exists("Fee Structure", fee_structure):
        frappe.throw(_("Fee Structure not found"))
    if not frappe.db.exists("Student Group", student_group):
        frappe.throw(_("Student Group not found"))

    fs = frappe.get_doc("Fee Structure", fee_structure)
    if fs.docstatus != 1:
        frappe.throw(_("Fee Structure {0} is not submitted").format(fs.name))

    section_program = frappe.db.get_value("Student Group", student_group, "program")
    if section_program and section_program != fs.program:
        frappe.throw(
            _("Fee Structure {0} is for {1}, but section {2} belongs to {3}").format(
                fs.name, fs.program, student_group, section_program
            )
        )

    existing_schedules = frappe.get_all(
        "Fee Schedule",
        filters=[
            ["Fee Schedule", "fee_structure", "=", fs.name],
            ["Fee Schedule", "docstatus", "=", 1],
            ["Fee Schedule Student Group", "student_group", "=", student_group],
        ],
        pluck="name",
    )
    if existing_schedules and frappe.db.exists(
        "Sales Invoice", {"fee_schedule": ["in", existing_schedules], "docstatus": 1}
    ):
        frappe.throw(
            _("Section {0} has already been billed for this Fee Structure ({1})").format(
                student_group, existing_schedules[0]
            )
        )

    # Always prefer the Fee Structure's own Company so accounts match (avoids stray test companies)
    fallback_company, fallback_abbr, fallback_receivable, _paid_to = _get_company_context()
    company = (
        frappe.db.get_value("Fee Structure", fs.name, "company")
        or (
            frappe.db.get_value("Account", fs.receivable_account, "company")
            if fs.receivable_account
            else None
        )
        or fallback_company
    )
    abbr = frappe.db.get_value("Company", company, "abbr") or fallback_abbr
    receivable = (
        fs.receivable_account
        if (fs.receivable_account and frappe.db.get_value("Account", fs.receivable_account, "company") == company)
        else (
            frappe.db.get_value("Company", company, "default_receivable_account")
            or frappe.db.get_value("Account", {"company": company, "account_type": "Receivable", "is_group": 0}, "name")
            or fallback_receivable
        )
    )
    income_acc = (
        frappe.db.get_value("Company", company, "default_income_account")
        or frappe.db.get_value("Account", {"company": company, "account_type": "Income Account", "is_group": 0}, "name")
        or f"Service - {abbr}"
    )
    total_students = frappe.db.count(
        "Student Group Student", {"parent": student_group, "parenttype": "Student Group", "active": 1}
    )

    with _as_admin():
        fsched = frappe.new_doc("Fee Schedule")
        fsched.fee_structure = fs.name
        fsched.program = fs.program
        fsched.academic_year = fs.academic_year
        fsched.academic_term = fs.academic_term
        fsched.company = company
        fsched.currency = "INR"
        fsched.receivable_account = fs.receivable_account or receivable
        fsched.income_account = income_acc
        fsched.posting_date = str(getdate(posting_date)) if posting_date else today()
        fsched.due_date = str(getdate(due_date))
        fsched.append(
            "student_groups",
            {"student_group": student_group, "total_students": total_students},
        )
        for comp in fs.components:
            fsched.append(
                "components",
                {
                    "fees_category": comp.fees_category,
                    "item": comp.item or comp.fees_category,
                    "amount": flt(comp.amount),
                    "total": flt(comp.total or comp.amount),
                },
            )
        fsched.flags.ignore_permissions = True
        fsched.insert()
        fsched.submit()
        # Run in this request: create_fees() queues sections above 10 students in the
        # background, and their invoices would then stay in draft.
        error = generate_fees(fsched.name)
        if error:
            frappe.throw(_("Could not generate invoices: {0}").format(error))

        # Submit draft Sales Invoices created for this Fee Schedule
        draft_invoices = frappe.get_all(
            "Sales Invoice",
            filters={"fee_schedule": fsched.name, "docstatus": 0},
            pluck="name",
        )
        already_billed = []
        for inv_name in list(draft_invoices):
            inv = frappe.get_doc("Sales Invoice", inv_name)
            # Students enrolled individually were billed for this structure at enrollment
            if frappe.db.exists(
                "Sales Invoice",
                {"student": inv.student, "docstatus": 1, "remarks": _enrollment_remark(fs.name)},
            ):
                frappe.delete_doc("Sales Invoice", inv_name, ignore_permissions=True)
                draft_invoices.remove(inv_name)
                already_billed.append(inv.student)
                continue
            inv.flags.ignore_permissions = True
            inv.submit()

        if not draft_invoices:
            frappe.throw(
                _("Every student in {0} is already billed for this Fee Structure").format(student_group)
                if already_billed
                else _("No students in {0} are enrolled for {1}").format(
                    student_group, " ".join(filter(None, [fs.academic_year, fs.academic_term]))
                )
            )

    return {
        "fee_schedule": fsched.name,
        "already_billed_count": len(already_billed),
        "generated_count": len(draft_invoices),
        "invoice_names": draft_invoices,
    }


def _enrollment_remark(fee_structure: str) -> str:
    """Marks invoices raised at enrollment, so section billing can recognise them."""
    return f"Billed at enrollment for {fee_structure}"


def ensure_student_fee_invoice(
    student_doc,
    program: str,
    academic_year: str,
    academic_term: str | None = None,
    student_group: str | None = None,
) -> str | None:
    """
    Auto-provision a submitted ERPNext Sales Invoice from the matching Fee Structure
    when a new student is enrolled so they appear immediately in Finance (Admin & Student).
    Returns the Sales Invoice name if created/existing, or None if no Fee Structure exists.
    """
    # Skip if student already has a submitted Sales Invoice
    existing = frappe.db.get_value(
        "Sales Invoice",
        {"student": student_doc.name, "docstatus": 1},
        "name",
        order_by="creation desc",
    )
    if existing:
        return existing

    fs_name = None
    if academic_term:
        fs_name = frappe.db.get_value(
            "Fee Structure",
            {"program": program, "academic_year": academic_year, "academic_term": academic_term, "docstatus": 1},
            "name",
            order_by="creation desc",
        )
    if not fs_name:
        fs_name = frappe.db.get_value(
            "Fee Structure",
            {"program": program, "academic_year": academic_year, "docstatus": 1},
            "name",
            order_by="creation desc",
        )
    if not fs_name:
        fs_name = frappe.db.get_value(
            "Fee Structure",
            {"program": program, "docstatus": 1},
            "name",
            order_by="creation desc",
        )
    if not fs_name:
        return None

    fs = frappe.get_doc("Fee Structure", fs_name)
    if not fs.components:
        return None

    # Always prefer the Fee Structure's own Company so accounts match (avoids stray test companies)
    fallback_company, fallback_abbr, fallback_receivable, _paid_to = _get_company_context()
    company = (
        frappe.db.get_value("Fee Structure", fs.name, "company")
        or (
            frappe.db.get_value("Account", fs.receivable_account, "company")
            if fs.receivable_account
            else None
        )
        or fallback_company
    )
    abbr = frappe.db.get_value("Company", company, "abbr") or fallback_abbr
    receivable = (
        fs.receivable_account
        if (fs.receivable_account and frappe.db.get_value("Account", fs.receivable_account, "company") == company)
        else (
            frappe.db.get_value("Company", company, "default_receivable_account")
            or frappe.db.get_value("Account", {"company": company, "account_type": "Receivable", "is_group": 0}, "name")
            or fallback_receivable
        )
    )
    income_acc = (
        frappe.db.get_value("Company", company, "default_income_account")
        or frappe.db.get_value("Account", {"company": company, "account_type": "Income Account", "is_group": 0}, "name")
        or f"Service - {abbr}"
    )

    with _as_admin():
        # Ensure Customer is linked to Student
        customer = getattr(student_doc, "customer", None) or frappe.db.get_value("Student", student_doc.name, "customer")
        if not customer:
            student_doc.reload()
            if hasattr(student_doc, "create_customer"):
                student_doc.create_customer()
                student_doc.reload()
            customer = getattr(student_doc, "customer", None) or frappe.db.get_value("Student", student_doc.name, "customer")
        if not customer:
            return None

        # Match existing submitted Fee Schedule for reference if available
        fee_schedule_ref = None
        if student_group:
            fsc_parents = frappe.get_all(
                "Fee Schedule Student Group",
                filters={"student_group": student_group, "parenttype": "Fee Schedule"},
                pluck="parent",
            )
            if fsc_parents:
                fee_schedule_ref = frappe.db.get_value(
                    "Fee Schedule",
                    {"name": ["in", fsc_parents], "fee_structure": fs.name, "docstatus": 1},
                    "name",
                    order_by="creation desc",
                )

        inv = frappe.new_doc("Sales Invoice")
        inv.student = student_doc.name
        inv.customer = customer
        inv.company = company
        inv.currency = frappe.db.get_value("Company", company, "default_currency") or "INR"
        inv.debit_to = receivable
        inv.posting_date = today()
        inv.due_date = add_days(today(), 14)
        inv.fee_schedule = fee_schedule_ref or None
        inv.remarks = _enrollment_remark(fs.name)
        for comp in fs.components:
            item_code = comp.item or comp.fees_category
            amt = flt(comp.amount)
            if not item_code or amt <= 0:
                continue
            inv.append(
                "items",
                {
                    "item_code": item_code,
                    "item_name": comp.fees_category or item_code,
                    "description": comp.fees_category or item_code,
                    "qty": 1,
                    "rate": amt,
                    "income_account": income_acc,
                },
            )
        if not inv.items:
            return None
        inv.set_missing_values()
        inv.flags.ignore_permissions = True
        inv.insert()
        inv.submit()
        return inv.name


@frappe.whitelist(allow_guest=True)
def record_admin_payment(
    invoice_name: str,
    payment_method: str = "Cash",
    reference_no: str | None = None,
    payment_date: str | None = None,
    amount: float | str | None = None,
):
    """Admin records a manual payment against a Pending/Overdue Sales Invoice via ERPNext Payment Entry."""
    from education.education.portal_api import _require_role
    _require_role("admin")
    if not invoice_name or not frappe.db.exists("Sales Invoice", invoice_name):
        frappe.throw(_("Sales Invoice not found"))

    inv = frappe.get_doc("Sales Invoice", invoice_name)
    if inv.docstatus != 1:
        frappe.throw(_("Sales Invoice must be submitted before recording payment"))
    if flt(inv.outstanding_amount) <= 0:
        frappe.throw(_("This invoice is already fully paid"))
    if payment_date and getdate(payment_date) > getdate(today()):
        frappe.throw(_("Payment date cannot be in the future"))

    # Blank means the full balance; a smaller amount is recorded as an instalment
    outstanding = flt(inv.outstanding_amount)
    pay_amount = outstanding if amount in (None, "") else flt(amount, 2)
    if pay_amount <= 0:
        frappe.throw(_("Payment amount must be greater than zero"))
    if pay_amount > outstanding:
        frappe.throw(_("Payment amount cannot exceed the balance of {0}").format(outstanding))

    ref = (reference_no or "").strip() or f"ADMIN-{payment_method.upper().replace(' ', '')}-{secrets.token_hex(3).upper()}"
    pe_info = _create_and_submit_payment_entry(invoice_name, payment_method, ref, payment_date, pay_amount)
    balance = flt(frappe.db.get_value("Sales Invoice", invoice_name, "outstanding_amount"))
    return {
        "invoice_name": invoice_name,
        "status": "Paid" if balance <= 0 else "Partially Paid",
        "outstanding_amount": balance,
        **pe_info,
    }


# ---------------------------------------------------------------------------
# 2. Student Fees, Simulated Checkout & Printable Receipt
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_student_fees():
    """Return ONLY logged-in Student's Sales Invoices with itemized components and Payment Entries."""
    from education.education.portal_api import _require_role
    ctx = _require_role("student")
    student_id = ctx["profile_id"]
    today_str = today()

    raw_invoices = frappe.get_all(
        "Sales Invoice",
        filters={"student": student_id, "docstatus": 1},
        fields=[
            "name",
            "posting_date",
            "due_date",
            "grand_total",
            "outstanding_amount",
            "fee_schedule",
        ],
        order_by="posting_date desc, creation desc",
    )

    inv_names = [i.name for i in raw_invoices]
    pe_map = _get_linked_payment_entries(inv_names)

    items_by_inv = {}
    if inv_names:
        for it in frappe.get_all(
            "Sales Invoice Item",
            filters={"parent": ["in", inv_names], "parenttype": "Sales Invoice"},
            fields=["parent", "item_name", "description", "amount"],
            order_by="idx asc",
        ):
            items_by_inv.setdefault(it.parent, []).append(
                {
                    "item_name": it.item_name or it.description,
                    "amount": flt(it.amount),
                }
            )

    invoices = []
    total_billed = 0.0
    total_paid = 0.0
    outstanding_amount = 0.0
    paid_count = 0
    unpaid_count = 0

    for inv in raw_invoices:
        grand = flt(inv.grand_total)
        out_amt = flt(inv.outstanding_amount)
        paid_amt = max(grand - out_amt, 0.0)
        st_label = _invoice_status_label(inv, today_str)

        total_billed += grand
        total_paid += paid_amt
        outstanding_amount += out_amt
        if st_label == "Paid":
            paid_count += 1
        else:
            unpaid_count += 1

        invoices.append(
            {
                "name": inv.name,
                "posting_date": str(inv.posting_date),
                "due_date": str(inv.due_date or ""),
                "grand_total": grand,
                "paid_amount": paid_amt,
                "outstanding_amount": out_amt,
                "status": st_label,
                "fee_schedule": inv.fee_schedule or "",
                "items": items_by_inv.get(inv.name, []),
                "payments": pe_map.get(inv.name, []),
            }
        )

    return {
        "summary": {
            "total_billed": total_billed,
            "total_paid": total_paid,
            "outstanding_amount": outstanding_amount,
            "paid_count": paid_count,
            "unpaid_count": unpaid_count,
            "currency": "INR",
        },
        "invoices": invoices,
    }


@frappe.whitelist(allow_guest=True)
def pay_student_fee(
    invoice_name: str,
    payment_method: str = "UPI",
    payment_details=None,
):
    """Simulated Student checkout creating & submitting a native ERPNext Payment Entry."""
    from education.education.portal_api import _require_role
    ctx = _require_role("student")
    student_id = ctx["profile_id"]

    if not invoice_name or not frappe.db.exists("Sales Invoice", invoice_name):
        frappe.throw(_("Sales Invoice not found"))

    inv = frappe.get_doc("Sales Invoice", invoice_name)
    if inv.student != student_id:
        frappe.throw(_("Access denied: You can only pay your own fee invoices"), exc=frappe.PermissionError)
    if inv.docstatus != 1:
        frappe.throw(_("Invoice is not submitted"))
    if flt(inv.outstanding_amount) <= 0:
        frappe.throw(_("This invoice is already paid"))

    prefix_map = {"UPI": "DEMO-UPI", "Card": "DEMO-CARD", "NetBanking": "DEMO-NB"}
    prefix = prefix_map.get(payment_method, "DEMO-PAY")
    ref_no = f"{prefix}-{secrets.token_hex(4).upper()}"

    pe_info = _create_and_submit_payment_entry(invoice_name, payment_method, ref_no)
    receipt = get_fee_receipt(invoice_name)
    return {
        "status": "Paid",
        **pe_info,
        "receipt": receipt,
    }


@frappe.whitelist(allow_guest=True)
def get_fee_receipt(invoice_name: str):
    """Return printable Fee Receipt payload (Student self-only or Admin)."""
    from education.education.portal_api import _get_token_payload
    ctx = _get_token_payload()
    role = ctx.get("role")
    if role not in ("student", "admin"):
        frappe.throw(_("Access denied"), exc=frappe.PermissionError)

    if not invoice_name or not frappe.db.exists("Sales Invoice", invoice_name):
        frappe.throw(_("Sales Invoice not found"))

    inv = frappe.get_doc("Sales Invoice", invoice_name)
    if role == "student" and inv.student != ctx["profile_id"]:
        frappe.throw(_("Access denied: You can only view your own fee receipts"), exc=frappe.PermissionError)

    pe_list = _get_linked_payment_entries([invoice_name]).get(invoice_name, [])
    latest_pe = pe_list[0] if pe_list else {}

    st_map = _get_student_program_section_map()
    st_info = st_map.get(inv.student, {})
    edu = frappe.get_single("Education Settings")
    term_label = (
        frappe.db.get_value("Academic Term", edu.current_academic_term, "term_name")
        or edu.current_academic_term
        or "Fall 2026"
    )

    items = [
        {"item_name": it.item_name or it.description, "amount": flt(it.amount)}
        for it in inv.items
    ]

    return {
        "institution": {
            "name": edu.school_college_name_abbreviation or "Demo University",
            "academic_year": edu.current_academic_year or "2026-27",
            "academic_term_label": term_label,
        },
        "receipt_id": latest_pe.get("name") or f"RCPT-{inv.name}",
        "invoice_name": inv.name,
        "payment_date": latest_pe.get("posting_date") or str(inv.posting_date),
        "payment_method": latest_pe.get("mode_of_payment") or "Online",
        "reference_no": latest_pe.get("reference_no") or "—",
        "status": "PAID" if flt(inv.outstanding_amount) <= 0 else "PARTIAL / UNPAID",
        "student": {
            "id": inv.student,
            "name": frappe.db.get_value("Student", inv.student, "student_name") or inv.customer_name or inv.student,
            "program": st_info.get("program", ""),
            "section": st_info.get("section", ""),
        },
        "items": items,
        "payments": pe_list,
        "grand_total": flt(inv.grand_total),
        "amount_paid": max(flt(inv.grand_total) - flt(inv.outstanding_amount), 0.0),
        "outstanding_amount": flt(inv.outstanding_amount),
        "currency": "INR",
    }


# ---------------------------------------------------------------------------
# 3. Printable Student ID Card
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_student_id_card(student_id: str | None = None):
    """Return printable Student ID Card metadata (Student self-only or Admin)."""
    from education.education.portal_api import _get_token_payload
    ctx = _get_token_payload()
    role = ctx.get("role")
    if role == "student":
        if student_id and student_id != ctx["profile_id"]:
            frappe.throw(_("Access denied: You can only view your own ID Card"), exc=frappe.PermissionError)
        target_id = ctx["profile_id"]
    elif role == "admin":
        if not student_id:
            frappe.throw(_("Student ID is required"))
        target_id = student_id
    else:
        frappe.throw(_("Access denied"), exc=frappe.PermissionError)

    student = frappe.db.get_value(
        "Student",
        target_id,
        ["name", "student_name", "student_email_id", "student_mobile_number", "joining_date", "image", "user"],
        as_dict=True,
    )
    if not student:
        frappe.throw(_("Student not found"))

    user_image = ""
    if not student.image and (student.user or student.student_email_id):
        user_image = frappe.db.get_value("User", student.user or student.student_email_id, "user_image") or ""

    st_info = _get_student_program_section_map().get(target_id, {})
    edu = frappe.get_single("Education Settings")

    return {
        "institution_name": edu.school_college_name_abbreviation or "Demo University",
        "academic_year": edu.current_academic_year or "2026-27",
        "valid_thru": str(
            frappe.db.get_value("Academic Year", edu.current_academic_year, "year_end_date") or ""
        ),
        "student_id": student.name,
        "student_name": student.student_name,
        "email": student.student_email_id or "",
        "mobile": student.student_mobile_number or "",
        "image": student.image or user_image or "",
        "program": st_info.get("program", ""),
        "section": st_info.get("section", ""),
        "roll_number": st_info.get("roll_number") or "—",
        "joining_date": str(student.joining_date or ""),
    }
