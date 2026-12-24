import contextlib
import html
import json
import re

import frappe
from frappe import _

NOTICE_PREFIX = "<!-- EDU-NOTICE:"
NOTICE_RE = re.compile(r"^<!--\s*EDU-NOTICE:(\{.*?\})\s*-->\s*", re.DOTALL)

DEPT_TO_PROGRAM = {
    "Computer Applications": "BCA",
    "Business Administration": "BBA",
}


def get_teacher_programs(ctx: dict) -> list[str]:
    """Programs run by the teacher's department.

    Department ids carry the company suffix ("Computer Applications - DU"), so match on the
    plain department name.
    """
    dept = ctx.get("program") or ""
    if not dept:
        return []
    dept_name = frappe.db.get_value("Department", dept, "department_name") or dept
    programs = set(frappe.get_all("Program", filters={"department": dept}, pluck="name"))
    mapped = DEPT_TO_PROGRAM.get(dept_name, dept_name)
    if frappe.db.exists("Program", mapped):
        programs.add(mapped)
    return sorted(programs)


@contextlib.contextmanager
def _as_admin():
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        yield
    finally:
        frappe.set_user(prev_user)


def _pack_content(meta: dict, body: str) -> str:
    return f"<!-- EDU-NOTICE:{json.dumps(meta)} -->\n{(body or '').strip()}"


def _unpack_content(raw: str) -> tuple[dict, str]:
    text = raw or ""
    m = NOTICE_RE.match(text)
    if not m:
        return {"audience": "All", "priority": "Normal", "author": "Campus Admin"}, text
    try:
        meta = json.loads(html.unescape(m.group(1)))
    except Exception:
        meta = {"audience": "All", "priority": "Normal", "author": "Campus Admin"}
    body = html.unescape(text[m.end() :]).strip()
    return meta, body


@frappe.whitelist(allow_guest=True)
def get_notices():
    """Return role- and program-scoped Campus Notices from native Frappe Note."""
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    role = ctx.get("role")

    notes = frappe.get_all(
        "Note",
        filters={"content": ["like", f"%{NOTICE_PREFIX}%"]},
        fields=["name", "title", "content", "creation", "modified"],
        order_by="creation desc",
    )

    allowed_audiences = None
    if role == "student":
        allowed_audiences = {"All", "Students"}
        if ctx.get("program"):
            allowed_audiences.add(ctx["program"])
    elif role == "teacher":
        allowed_audiences = {"All", "Teachers"}
        allowed_audiences.update(get_teacher_programs(ctx))

    out = []
    for n in notes:
        meta, body = _unpack_content(n.content)
        aud = meta.get("audience", "All")
        if allowed_audiences is not None and aud not in allowed_audiences:
            continue
        out.append(
            {
                "name": n.name,
                "title": n.title,
                "content": body,
                "audience": aud,
                "priority": meta.get("priority", "Normal"),
                "author": meta.get("author", "Campus Admin"),
                "date": str(n.creation)[:10],
            }
        )
    return out


@frappe.whitelist(allow_guest=True)
def create_notice(
    title: str,
    content: str,
    audience: str = "All",
    priority: str = "Normal",
):
    """Create a Campus Notice stored as a native Frappe Note."""
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    role = ctx.get("role")
    if role not in ("admin", "teacher"):
        frappe.throw(_("Access denied: Only Admin or Faculty can post notices"), exc=frappe.PermissionError)

    t = (title or "").strip()
    body = (content or "").strip()
    if not t or not body:
        frappe.throw(_("Title and Message are required"))

    if role == "teacher":
        allowed = {"Students", *get_teacher_programs(ctx)}
        if audience not in allowed:
            frappe.throw(
                _("Faculty can only post notices to Students or their own department"),
                exc=frappe.PermissionError,
            )

    meta = {
        "audience": audience or "All",
        "priority": priority if priority in ("Normal", "Important") else "Normal",
        "author": ctx.get("full_name") or "Campus Admin",
    }

    with _as_admin():
        doc = frappe.get_doc(
            {
                "doctype": "Note",
                "title": t,
                "public": 1,
                "content": _pack_content(meta, body),
            }
        )
        doc.insert(ignore_permissions=True)

    return {
        "name": doc.name,
        "title": doc.title,
        "content": body,
        **meta,
        "date": str(doc.creation)[:10],
    }


@frappe.whitelist(allow_guest=True)
def delete_notice(name: str):
    """Delete a Campus Notice (Admin only)."""
    from education.education.portal_api import _require_role

    _require_role("admin")
    # Notes also store other data (hall ticket settings, personal notes), so only delete notices
    if not name or NOTICE_PREFIX not in (frappe.db.get_value("Note", name, "content") or ""):
        frappe.throw(_("Notice not found"))

    with _as_admin():
        frappe.delete_doc("Note", name, force=1, ignore_permissions=True)
    return {"deleted": name}
