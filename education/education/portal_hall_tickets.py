import base64
import contextlib
import hashlib
import hmac
import html
import json
import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import flt, get_url, now_datetime, today
from frappe.utils.password import get_encryption_key

HT_PREFIX = "<!-- EDU-HALL-TICKET:"
HT_RE = re.compile(r"^<!--\s*EDU-HALL-TICKET:(\{.*?\})\s*-->\s*", re.DOTALL)

DEFAULT_INSTRUCTIONS = [
    "Bring this printed hall ticket and your Student ID card to the examination hall.",
    "Report to your assigned exam room at least 20 minutes before the session start time.",
    "Electronic gadgets, smart watches, and programmable calculators are strictly prohibited.",
    "Verify your subject codes, dates, and timings carefully before entering the hall.",
]


@contextlib.contextmanager
def _as_admin():
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        yield
    finally:
        frappe.set_user(prev_user)


def _fmt_time_12h(t_str: str) -> str:
    """Format '09:30' or '09:30:00' into '09:30 AM'."""
    if not t_str:
        return ""
    raw = str(t_str).strip()
    parts = raw.split(":")
    try:
        hh = int(parts[0])
        mm = int(parts[1]) if len(parts) > 1 else 0
    except Exception:
        return raw
    suffix = "AM" if hh < 12 else "PM"
    h12 = hh % 12 or 12
    return f"{h12:02d}:{mm:02d} {suffix}"


def _fmt_time_24h(val) -> str:
    if not val:
        return ""
    s = str(val).strip()
    parts = s.split(":")
    if len(parts) >= 2:
        try:
            return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
        except Exception:
            pass
    return s[:5]


def _default_session_for_program(program: str) -> tuple[str, str, str]:
    p = (program or "").upper()
    if "BBA" in p:
        return "Afternoon", "13:30", "16:30"
    return "Morning", "09:30", "12:30"


def _institution_name() -> str:
    """Same school name as the rest of the portal."""
    return (
        frappe.db.get_single_value("Education Settings", "school_college_name_abbreviation")
        or "Demo University"
    )


def _note_title(program: str) -> str:
    return f"EDU-HALL-TICKET::{program}"


def _unpack_note(raw: str) -> dict | None:
    text = raw or ""
    m = HT_RE.match(text)
    if not m:
        return None
    try:
        return json.loads(html.unescape(m.group(1)))
    except Exception:
        return None


def _pack_note(meta: dict) -> str:
    summary = (
        f"Hall Ticket Config for {meta.get('program', '')} — "
        f"{meta.get('session_label', '')} ({meta.get('start_time', '')} - {meta.get('end_time', '')})"
    )
    return f"{HT_PREFIX}{json.dumps(meta)} -->\n{summary}"


def _load_default_exam_schedule(program: str, session_start: str, session_end: str) -> list[dict]:
    plans = frappe.get_all(
        "Assessment Plan",
        filters={"program": program, "docstatus": ["!=", 2]},
        fields=["name", "course", "schedule_date", "from_time", "to_time", "room", "assessment_group"],
        order_by="schedule_date asc, from_time asc",
    )
    seen_courses = set()
    rows = []
    time_slot = f"{_fmt_time_12h(session_start)} – {_fmt_time_12h(session_end)}"
    for p in plans:
        if p.course in seen_courses:
            continue
        seen_courses.add(p.course)
        rows.append(
            {
                "course": p.course,
                "date": str(p.schedule_date or ""),
                "time_slot": time_slot,
                "room": p.room or "Main Exam Hall",
            }
        )
    if not rows:
        # Fallback to Program courses
        try:
            prog_doc = frappe.get_doc("Program", program)
            for pc in prog_doc.courses:
                rows.append(
                    {
                        "course": pc.course,
                        "date": "",
                        "time_slot": time_slot,
                        "room": "Main Exam Hall",
                    }
                )
        except Exception:
            pass
    return rows


def _get_program_config(program: str) -> dict:
    title = _note_title(program)
    note = frappe.db.get_value(
        "Note",
        {"title": title},
        ["name", "content", "modified"],
        order_by="modified desc",
        as_dict=True,
    )
    settings = frappe.get_single("Education Settings")
    term_label = settings.current_academic_term or "Fall 2026"
    default_session, default_start, default_end = _default_session_for_program(program)

    if note:
        meta = _unpack_note(note.content)
        if isinstance(meta, dict):
            meta.setdefault("program", program)
            meta.setdefault("exam_title", f"Semester End Examination — {term_label}")
            meta.setdefault("session_label", default_session)
            meta.setdefault("start_time", default_start)
            meta.setdefault("end_time", default_end)
            meta.setdefault("venue", "Main Examination Block")
            meta.setdefault("instructions", DEFAULT_INSTRUCTIONS)
            meta.setdefault("released", False)
            meta.setdefault("released_at", "")
            meta.setdefault("released_by", "")
            meta.setdefault("allow_unpaid", False)
            meta.setdefault("allowed_unpaid_students", [])
            meta.setdefault("enforce_attendance", False)
            meta.setdefault("min_attendance_pct", 75.0)
            if not meta.get("exam_schedule"):
                meta["exam_schedule"] = _load_default_exam_schedule(
                    program, meta["start_time"], meta["end_time"]
                )
            return meta

    return {
        "program": program,
        "exam_title": f"Semester End Examination — {term_label}",
        "session_label": default_session,
        "start_time": default_start,
        "end_time": default_end,
        "venue": "Main Examination Block",
        "instructions": list(DEFAULT_INSTRUCTIONS),
        "released": False,
        "released_at": "",
        "released_by": "",
        "allow_unpaid": False,
        "allowed_unpaid_students": [],
        "enforce_attendance": False,
        "min_attendance_pct": 75.0,
        "exam_schedule": _load_default_exam_schedule(program, default_start, default_end),
    }


def _save_program_config(program: str, meta: dict):
    title = _note_title(program)
    content = _pack_note(meta)
    with _as_admin():
        existing = frappe.db.get_value("Note", {"title": title}, "name", order_by="modified desc")
        if existing:
            doc = frappe.get_doc("Note", existing)
            doc.content = content
            doc.public = 0
            doc.flags.ignore_permissions = True
            doc.save()
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "Note",
                    "title": title,
                    "content": content,
                    "public": 0,
                }
            )
            doc.insert(ignore_permissions=True)


def _get_student_fee_state(student_id: str) -> dict:
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"student": student_id, "docstatus": 1},
        fields=["name", "grand_total", "outstanding_amount", "due_date"],
        order_by="posting_date desc, creation desc",
    )
    if not invoices:
        return {
            "fee_status": "No Invoice",
            "is_paid": False,
            "total_billed": 0.0,
            "paid_amount": 0.0,
            "outstanding_amount": 0.0,
            "latest_invoice": "",
        }
    total_billed = sum(flt(i.grand_total) for i in invoices)
    outstanding = sum(flt(i.outstanding_amount) for i in invoices)
    paid = max(total_billed - outstanding, 0.0)
    today_str = today()
    has_overdue = any(
        flt(i.outstanding_amount) > 0.01 and i.due_date and str(i.due_date) < today_str
        for i in invoices
    )
    if outstanding <= 0.01:
        status = "Paid"
        is_paid = True
    elif has_overdue:
        status = "Overdue"
        is_paid = False
    else:
        status = "Not Paid"
        is_paid = False
    return {
        "fee_status": status,
        "is_paid": is_paid,
        "total_billed": total_billed,
        "paid_amount": paid,
        "outstanding_amount": outstanding,
        "latest_invoice": invoices[0].name,
    }


def _get_students_for_program(program: str) -> list[dict]:
    enrollments = frappe.get_all(
        "Program Enrollment",
        filters={"program": program, "docstatus": 1},
        fields=["student", "academic_year", "academic_term"],
        order_by="creation desc",
    )
    seen = set()
    st_ids = []
    for e in enrollments:
        if e.student not in seen:
            seen.add(e.student)
            st_ids.append(e.student)
    if not st_ids:
        return []

    st_rows = frappe.get_all(
        "Student",
        filters={"name": ["in", st_ids], "enabled": 1},
        fields=["name", "student_name", "student_email_id", "image"],
        order_by="student_name asc",
    )
    sg_rows = frappe.get_all(
        "Student Group Student",
        filters={"student": ["in", st_ids], "active": 1, "parenttype": "Student Group"},
        fields=["student", "parent", "group_roll_number"],
        order_by="parent asc, group_roll_number asc",
    )
    sec_map = {}
    for r in sg_rows:
        if r.student not in sec_map:
            sec_map[r.student] = {"section": r.parent, "roll_number": r.group_roll_number or ""}

    out = []
    for s in st_rows:
        sec_info = sec_map.get(s.name, {})
        fee = _get_student_fee_state(s.name)
        out.append(
            {
                "student": s.name,
                "student_name": s.student_name or s.name,
                "email": s.student_email_id or "",
                "image": s.image or "",
                "section": sec_info.get("section", ""),
                "roll_number": sec_info.get("roll_number", ""),
                **fee,
            }
        )
    return out


def _hall_ticket_no(program: str, student_id: str) -> str:
    suffix = (student_id or "").split("-")[-1] or student_id
    return f"HT-{program.upper()}-{suffix}"


def _get_signing_secret() -> bytes:
    """Return the server-side Frappe site encryption key as bytes. Never log or expose."""
    key = get_encryption_key()
    if not key:
        frappe.throw(_("Site encryption key is not configured."))
    return key.encode("utf-8") if isinstance(key, str) else bytes(key)


def _sign_hall_ticket(student_id: str, program: str, academic_year: str) -> str:
    """Return a 32-char lowercase hex HMAC-SHA256 signature for the hall ticket."""
    msg = f"{student_id}:{program}:{academic_year}".encode("utf-8")
    return hmac.new(_get_signing_secret(), msg, hashlib.sha256).hexdigest()[:32]


def _make_verify_token(student_id: str, signature: str) -> str:
    """Build a URL-safe token from base64url(student_id) and the HMAC signature."""
    encoded_id = base64.urlsafe_b64encode(student_id.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{encoded_id}.{signature}"


def _parse_verify_token(token: str | None) -> tuple[str, str] | None:
    """Parse a verification token into (student_id, signature), or None if malformed."""
    if not token or not isinstance(token, str) or "." not in token:
        return None
    parts = token.strip().split(".")
    if len(parts) != 2:
        return None
    encoded_id, signature = parts
    if not encoded_id or len(signature) < 32:
        return None
    try:
        int(signature, 16)
        padding = "=" * (-len(encoded_id) % 4)
        student_id = base64.urlsafe_b64decode(encoded_id + padding).decode("utf-8")
    except Exception:
        return None
    if not student_id:
        return None
    return student_id, signature.lower()


def _build_verify_url(token: str) -> str:
    """Return the full public verification URL for a hall ticket token."""
    return get_url(f"/edu-portal/verify/hall-ticket?token={token}")


def _verify_code(program: str, student_id: str, academic_year: str, signature: str | None = None) -> str:
    """Derive the short printed verification code from the HMAC-SHA256 signature."""
    sig = signature or _sign_hall_ticket(student_id, program, academic_year)
    return sig[:12].upper()


def _evaluate_eligibility(cfg: dict, fee: dict, att_pct: float, student_id: str) -> dict:
    """Single source of truth for hall ticket release, fee, attendance, and override rules."""
    min_att = flt(75.0 if cfg.get("min_attendance_pct") is None else cfg["min_attendance_pct"])
    enforce_att = bool(cfg.get("enforce_attendance"))
    att_ok = (not enforce_att) or (att_pct >= min_att)
    fee_ok = bool(fee.get("is_paid")) or bool(cfg.get("allow_unpaid"))
    allowed_set = set(cfg.get("allowed_unpaid_students") or [])
    per_student_override = student_id in allowed_set
    released = bool(cfg.get("released"))
    eligible = per_student_override or (fee_ok and att_ok)
    can_download = released and eligible
    return {
        "min_att": min_att,
        "enforce_att": enforce_att,
        "att_ok": att_ok,
        "fee_ok": fee_ok,
        "per_student_override": per_student_override,
        "class_override": bool(cfg.get("allow_unpaid") and not fee.get("is_paid")),
        "released": released,
        "eligible": eligible,
        "can_download": can_download,
    }


def _get_student_attendance_pct(student_id: str) -> tuple[float, int, int]:
    """Return (percentage, present_count, total_count) from submitted Student Attendance."""
    rows = frappe.get_all(
        "Student Attendance",
        filters={"student": student_id, "docstatus": 1},
        fields=["status"],
        order_by="date desc",
    )
    total = len(rows)
    if total == 0:
        return 100.0, 0, 0
    present = sum(1 for r in rows if r.status == "Present")
    half = sum(1 for r in rows if r.status == "Half Day")
    pct = round(((present + 0.5 * half) / total) * 100.0, 1)
    return pct, present, total


# ---------------------------------------------------------------------------
# Admin Endpoints
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_admin_hall_tickets():
    """Return class/program-wise hall ticket configs, schedules, and student fee eligibility."""
    from education.education.portal_api import _require_role

    _require_role("admin")
    programs = frappe.get_all(
        "Program",
        fields=["name", "program_name"],
        order_by="name asc",
    )
    settings = frappe.get_single("Education Settings")
    inst_name = _institution_name()

    items = []
    ay = settings.current_academic_year or "2026-27"
    for p in programs:
        cfg = _get_program_config(p.name)
        students = _get_students_for_program(p.name)
        paid_count = 0
        unpaid_count = 0
        override_count = 0
        eligible_count = 0

        for st in students:
            att_pct, att_present, att_total = _get_student_attendance_pct(st["student"])
            elig = _evaluate_eligibility(cfg, st, att_pct, st["student"])
            sig = _sign_hall_ticket(st["student"], p.name, ay)

            st["attendance_pct"] = att_pct
            st["attendance_present"] = att_present
            st["attendance_total"] = att_total
            st["attendance_ok"] = elig["att_ok"]
            st["admin_override"] = elig["per_student_override"]
            st["class_override"] = elig["class_override"]
            st["eligible"] = elig["eligible"]
            st["can_download"] = elig["can_download"]
            st["hall_ticket_no"] = _hall_ticket_no(p.name, st["student"])
            st["verify_code"] = _verify_code(p.name, st["student"], ay, sig)
            if st["is_paid"]:
                paid_count += 1
            else:
                unpaid_count += 1
            if elig["per_student_override"]:
                override_count += 1
            if elig["eligible"]:
                eligible_count += 1

        items.append(
            {
                "program": p.name,
                "program_name": p.program_name or p.name,
                "config": {
                    **cfg,
                    "time_display": f"{_fmt_time_12h(cfg.get('start_time', ''))} – {_fmt_time_12h(cfg.get('end_time', ''))}",
                },
                "stats": {
                    "total_students": len(students),
                    "paid_count": paid_count,
                    "unpaid_count": unpaid_count,
                    "override_count": override_count,
                    "eligible_count": eligible_count,
                },
                "students": students,
            }
        )

    return {
        "institution_name": inst_name,
        "academic_year": settings.current_academic_year or "2026-27",
        "academic_term": settings.current_academic_term or "Fall 2026",
        "programs": items,
    }


@frappe.whitelist(allow_guest=True)
def save_hall_ticket_config(
    program: str,
    exam_title: str = "",
    session_label: str = "Morning",
    start_time: str = "09:30",
    end_time: str = "12:30",
    venue: str = "",
    instructions=None,
    exam_schedule=None,
):
    """Save class-wise hall ticket session, timing, venue, instructions, and subject schedule."""
    from education.education.portal_api import _require_role

    _require_role("admin")
    if not program or not frappe.db.exists("Program", program):
        frappe.throw(_("Valid program is required."))

    cfg = _get_program_config(program)
    cfg["exam_title"] = (exam_title or cfg.get("exam_title") or "").strip()
    cfg["session_label"] = "Afternoon" if (session_label or "").strip().lower() == "afternoon" else "Morning"
    cfg["start_time"] = _fmt_time_24h(start_time) or cfg.get("start_time") or "09:30"
    cfg["end_time"] = _fmt_time_24h(end_time) or cfg.get("end_time") or "12:30"
    cfg["venue"] = (venue or "").strip() or "Main Examination Block"

    if instructions is not None:
        if isinstance(instructions, str):
            try:
                parsed_inst = json.loads(instructions)
                if isinstance(parsed_inst, list):
                    cfg["instructions"] = [str(i).strip() for i in parsed_inst if str(i).strip()]
                else:
                    cfg["instructions"] = [line.strip() for line in instructions.splitlines() if line.strip()]
            except Exception:
                cfg["instructions"] = [line.strip() for line in instructions.splitlines() if line.strip()]
        elif isinstance(instructions, list):
            cfg["instructions"] = [str(i).strip() for i in instructions if str(i).strip()]

    if exam_schedule is not None:
        if isinstance(exam_schedule, str):
            exam_schedule = json.loads(exam_schedule)
        if isinstance(exam_schedule, list):
            default_slot = f"{_fmt_time_12h(cfg['start_time'])} – {_fmt_time_12h(cfg['end_time'])}"
            clean_rows = []
            for r in exam_schedule:
                course = (r.get("course") or "").strip()
                if not course:
                    continue
                clean_rows.append(
                    {
                        "course": course,
                        "date": (r.get("date") or "").strip(),
                        "time_slot": (r.get("time_slot") or default_slot).strip(),
                        "room": (r.get("room") or "Main Exam Hall").strip(),
                    }
                )
            cfg["exam_schedule"] = clean_rows

    _save_program_config(program, cfg)
    return {"program": program, "config": cfg}


@frappe.whitelist(allow_guest=True)
def release_hall_ticket(
    program: str,
    released: int = 1,
    allow_unpaid: int | None = None,
    enforce_attendance: int | None = None,
    min_attendance_pct: float | None = None,
):
    """Release or unrelease hall tickets for a program, with optional unpaid & attendance overrides."""
    from education.education.portal_api import _require_role

    ctx = _require_role("admin")
    if not program or not frappe.db.exists("Program", program):
        frappe.throw(_("Valid program is required."))

    cfg = _get_program_config(program)
    is_rel = bool(int(released)) if str(released).isdigit() else bool(released)
    cfg["released"] = is_rel
    if is_rel:
        cfg["released_at"] = str(now_datetime())[:19]
        cfg["released_by"] = ctx.get("full_name") or ctx.get("user") or "Campus Admin"
    if allow_unpaid is not None:
        cfg["allow_unpaid"] = bool(int(allow_unpaid)) if str(allow_unpaid).isdigit() else bool(allow_unpaid)
    if enforce_attendance is not None:
        cfg["enforce_attendance"] = bool(int(enforce_attendance)) if str(enforce_attendance).isdigit() else bool(enforce_attendance)
    if min_attendance_pct is not None:
        cfg["min_attendance_pct"] = max(0.0, min(100.0, flt(min_attendance_pct)))

    _save_program_config(program, cfg)
    return {
        "program": program,
        "released": cfg["released"],
        "allow_unpaid": cfg["allow_unpaid"],
        "enforce_attendance": cfg.get("enforce_attendance", False),
        "min_attendance_pct": cfg.get("min_attendance_pct", 75.0),
        "released_at": cfg["released_at"],
    }


@frappe.whitelist(allow_guest=True)
def set_student_hall_ticket_override(
    program: str,
    student: str,
    allow: int = 1,
):
    """Allow or revoke an individual unpaid student's hall ticket download access."""
    from education.education.portal_api import _require_role

    _require_role("admin")
    if not program or not frappe.db.exists("Program", program):
        frappe.throw(_("Valid program is required."))
    if not student or not frappe.db.exists("Student", student):
        frappe.throw(_("Valid student is required."))

    cfg = _get_program_config(program)
    allowed = set(cfg.get("allowed_unpaid_students") or [])
    do_allow = bool(int(allow)) if str(allow).isdigit() else bool(allow)
    if do_allow:
        allowed.add(student)
    else:
        allowed.discard(student)
    cfg["allowed_unpaid_students"] = sorted(allowed)
    _save_program_config(program, cfg)
    return {
        "program": program,
        "student": student,
        "admin_override": do_allow,
    }


# ---------------------------------------------------------------------------
# Student Endpoint
# ---------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
def get_student_hall_ticket():
    """Return the authenticated student's hall ticket release & fee-eligibility status."""
    from education.education.portal_api import _require_role

    ctx = _require_role("student")
    student_id = ctx.get("profile_id")
    program = ctx.get("program") or ""
    if not program:
        enrollment = frappe.db.get_value(
            "Program Enrollment",
            {"student": student_id, "docstatus": 1},
            "program",
            order_by="creation desc",
        )
        program = enrollment or ""

    if not program:
        return {
            "status": "not_enrolled",
            "released": False,
            "can_download": False,
            "message": "No active program enrollment found.",
        }

    cfg = _get_program_config(program)
    fee = _get_student_fee_state(student_id)
    att_pct, att_present, att_total = _get_student_attendance_pct(student_id)
    elig = _evaluate_eligibility(cfg, fee, att_pct, student_id)
    min_att = elig["min_att"]
    enforce_att = elig["enforce_att"]
    att_ok = elig["att_ok"]
    fee_ok = elig["fee_ok"]
    has_override = elig["per_student_override"]
    released = elig["released"]
    can_download = elig["can_download"]

    settings = frappe.get_single("Education Settings")
    ay = settings.current_academic_year or "2026-27"

    blocked_reason = ""
    if not released:
        status = "not_released"
        msg = f"Hall tickets for {program} have not been released yet."
    elif can_download:
        status = "ready"
        msg = "Your hall ticket is ready to download."
    elif not fee_ok and not att_ok:
        status = "fee_pending"
        blocked_reason = "both"
        msg = f"Both fee clearance and minimum attendance ({min_att:.0f}%) are required. Your attendance is {att_pct:.1f}%."
    elif not att_ok:
        status = "attendance_low"
        blocked_reason = "attendance"
        msg = f"Minimum {min_att:.0f}% attendance is required to download your hall ticket. Your current attendance is {att_pct:.1f}%."
    else:
        status = "fee_pending"
        blocked_reason = "fee"
        msg = "Your fees are pending. Please clear your dues (or contact Admin) to download your hall ticket."

    ticket = None
    if can_download:
        roll_no = frappe.db.get_value(
            "Student Group Student",
            {"student": student_id, "active": 1, "parenttype": "Student Group"},
            "group_roll_number",
            order_by="creation desc",
        )
        inst_name = _institution_name()
        sig = _sign_hall_ticket(student_id, program, ay)
        verify_token = _make_verify_token(student_id, sig)
        ticket = {
            "hall_ticket_no": _hall_ticket_no(program, student_id),
            "verify_code": _verify_code(program, student_id, ay, sig),
            "verify_url": _build_verify_url(verify_token),
            "institution_name": inst_name,
            "academic_year": ay,
            "academic_term": settings.current_academic_term or "Fall 2026",
            "exam_title": cfg.get("exam_title"),
            "program": program,
            "section": ctx.get("section") or "",
            "student_id": student_id,
            "student_name": ctx.get("full_name") or student_id,
            "email": ctx.get("email") or "",
            "image": ctx.get("image") or "",
            "roll_number": roll_no or "—",
            "session_label": cfg.get("session_label"),
            "start_time": cfg.get("start_time"),
            "end_time": cfg.get("end_time"),
            "time_display": f"{_fmt_time_12h(cfg.get('start_time', ''))} – {_fmt_time_12h(cfg.get('end_time', ''))}",
            "venue": cfg.get("venue"),
            "released_at": cfg.get("released_at"),
            "instructions": cfg.get("instructions") or DEFAULT_INSTRUCTIONS,
            "exam_schedule": cfg.get("exam_schedule") or [],
            "fee_status": "Allowed by Admin" if (has_override and not fee["is_paid"]) else fee["fee_status"],
            "attendance_pct": att_pct,
        }

    return {
        "status": status,
        "blocked_reason": blocked_reason,
        "message": msg,
        "program": program,
        "released": released,
        "can_download": can_download,
        "admin_override": has_override and (not fee["is_paid"] or not att_ok),
        "fee": fee,
        "attendance": {
            "percentage": att_pct,
            "present": att_present,
            "total": att_total,
            "min_required": min_att,
            "enforced": enforce_att,
        },
        "ticket": ticket,
    }


# ---------------------------------------------------------------------------
# Public Verification Endpoint
# ---------------------------------------------------------------------------

_INVALID_VERIFY_RESPONSE = {
    "valid": False,
    "message": "This hall ticket could not be verified.",
}


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=60)
def verify_hall_ticket(token: str | None = ""):
    """Publicly verify a signed hall ticket QR token without leaking private data."""
    parsed = _parse_verify_token(token)
    if not parsed:
        return dict(_INVALID_VERIFY_RESPONSE)

    student_id, provided_sig = parsed

    with _as_admin():
        student = frappe.db.get_value(
            "Student",
            student_id,
            ["name", "student_name", "enabled"],
            as_dict=True,
        )
        if not student or not student.enabled:
            return dict(_INVALID_VERIFY_RESPONSE)

        program = frappe.db.get_value(
            "Program Enrollment",
            {"student": student_id, "docstatus": 1},
            "program",
            order_by="creation desc",
        )
        if not program:
            return dict(_INVALID_VERIFY_RESPONSE)

        settings = frappe.get_single("Education Settings")
        ay = settings.current_academic_year or "2026-27"
        expected_sig = _sign_hall_ticket(student_id, program, ay)
        if not hmac.compare_digest(provided_sig, expected_sig):
            return dict(_INVALID_VERIFY_RESPONSE)

        cfg = _get_program_config(program)
        fee = _get_student_fee_state(student_id)
        att_pct, _att_present, _att_total = _get_student_attendance_pct(student_id)
        elig = _evaluate_eligibility(cfg, fee, att_pct, student_id)
        if not elig["can_download"]:
            return dict(_INVALID_VERIFY_RESPONSE)

    return {
        "valid": True,
        "student_name": student.student_name or student_id,
        "hall_ticket_no": _hall_ticket_no(program, student_id),
        "program": program,
        "exam_title": cfg.get("exam_title") or "",
        "exam_schedule": cfg.get("exam_schedule") or [],
    }
