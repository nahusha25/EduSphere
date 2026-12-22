import contextlib
import functools
import inspect
import json
import re

import frappe
from frappe import _

AUDIT_SUBJECT_PREFIX = "[EDU-AUDIT]"
AUDIT_META_PREFIX = "<!-- EDU-AUDIT:"
AUDIT_META_RE = re.compile(r"^<!--\s*EDU-AUDIT:(\{.*?\})\s*-->\s*", re.DOTALL)

SENSITIVE_KEYS = {"password", "pwd", "token", "secret", "pass", "x_edu_token"}


@contextlib.contextmanager
def _as_admin():
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        yield
    finally:
        frappe.set_user(prev_user)


def _sanitize_value(val, depth: int = 0):
    if depth > 2:
        return "..."
    if isinstance(val, dict):
        out = {}
        for k, v in val.items():
            if str(k).lower() in SENSITIVE_KEYS:
                out[k] = "***"
            else:
                out[k] = _sanitize_value(v, depth + 1)
        return out
    if isinstance(val, list):
        if len(val) > 10:
            return f"[{len(val)} items]"
        return [_sanitize_value(v, depth + 1) for v in val]
    if isinstance(val, (str, int, float, bool)) or val is None:
        if isinstance(val, str) and len(val) > 140:
            return val[:140] + "…"
        return val
    return str(val)[:140]


def _extract_target(params: dict, result) -> tuple[str | None, str]:
    """Best-effort extraction of target record ID from arguments or return payload."""
    if isinstance(result, dict):
        for key in (
            "name",
            "student",
            "student_id",
            "schedule_id",
            "invoice_name",
            "payment_entry",
            "fee_schedule",
            "applicant_id",
            "assessment_plan",
        ):
            val = result.get(key)
            if val and isinstance(val, str):
                return val, key
    for key in (
        "name",
        "student_id",
        "schedule_id",
        "invoice_name",
        "applicant_id",
        "assessment_plan",
        "student_group",
        "program",
        "course",
        "instructor",
        "room",
        "academic_year",
        "academic_term",
        "department_name",
        "batch_name",
    ):
        val = params.get(key)
        if val and isinstance(val, str):
            return val, key
    return None, ""


def _build_summary(action_label: str, params: dict, target: str | None) -> str:
    parts = [action_label]
    if target:
        parts.append(f"({target})")
    if params.get("student_group") and params.get("student_group") != target:
        parts.append(f"· {params['student_group']}")
    if params.get("date"):
        parts.append(f"· {params['date']}")
    if params.get("schedule_date"):
        parts.append(f"· {params['schedule_date']}")
    if params.get("action") in ("approve", "reject", "publish", "draft", "Approve", "Reject"):
        parts.append(f"· {str(params['action']).title()}")
    if params.get("status"):
        parts.append(f"· Status: {params['status']}")
    return " ".join(parts)


def log_audit_event(
    action: str,
    module: str,
    summary: str,
    actor: dict,
    ref_doctype: str | None = None,
    ref_name: str | None = None,
    details: dict | None = None,
    operation: str = "Update",
):
    """Persist a portal audit log entry inside Frappe's native Activity Log."""
    role = (actor or {}).get("role")
    if role not in ("teacher", "admin"):
        return

    meta = {
        "actor_role": role,
        "actor_name": actor.get("full_name") or actor.get("user") or "Unknown",
        "actor_email": actor.get("email") or actor.get("user") or "",
        "profile_id": actor.get("profile_id") or "",
        "module": module,
        "action": action,
        "summary": summary,
        "ref_doctype": ref_doctype or "",
        "ref_name": ref_name or "",
        "details": _sanitize_value(details or {}),
    }
    subject = f"{AUDIT_SUBJECT_PREFIX} [{module}] {summary}"[:135]
    content = f"{AUDIT_META_PREFIX}{json.dumps(meta)} -->\n{summary}"

    try:
        with _as_admin():
            doc = frappe.get_doc(
                {
                    "doctype": "Activity Log",
                    "subject": subject,
                    "content": content,
                    "user": actor.get("user") if frappe.db.exists("User", actor.get("user")) else "Administrator",
                    "full_name": meta["actor_name"],
                    "operation": operation if operation in ("Login", "Logout", "Impersonate") else "",
                    "status": "Success",
                    "reference_doctype": ref_doctype if (ref_doctype and frappe.db.exists("DocType", ref_doctype)) else None,
                    "reference_name": ref_name or None,
                }
            )
            doc.insert(ignore_permissions=True)
    except Exception:
        # Never block a legitimate portal mutation because audit logging failed
        frappe.log_error(frappe.get_traceback(), "Portal Audit Log Error")


def wrap_audit_endpoints(module_globals: dict, endpoint_specs: dict[str, tuple[str, str, str | None]]):
    """
    Wrap mutating portal_api endpoints so every teacher/admin change is logged automatically.
    endpoint_specs maps: func_name -> (module_label, action_label, ref_doctype)
    """
    from education.education.portal_api import _get_token_payload

    for func_name, (module_label, action_label, ref_doctype) in endpoint_specs.items():
        orig = module_globals.get(func_name)
        if not orig or getattr(orig, "_edu_audit_wrapped", False):
            continue

        sig = inspect.signature(orig)

        def _make_wrapper(fn, mod_lbl, act_lbl, r_dt, f_sig):
            @frappe.whitelist(allow_guest=True)
            @functools.wraps(fn)
            def _wrapped(*args, **kwargs):
                result = fn(*args, **kwargs)
                try:
                    actor = _get_token_payload()
                except Exception:
                    actor = None
                if actor and actor.get("role") in ("teacher", "admin"):
                    try:
                        bound = f_sig.bind_partial(*args, **kwargs)
                        bound.apply_defaults()
                        params = {
                            k: v
                            for k, v in bound.arguments.items()
                            if k.lower() not in SENSITIVE_KEYS
                        }
                    except Exception:
                        params = {
                            k: v
                            for k, v in kwargs.items()
                            if k.lower() not in SENSITIVE_KEYS
                        }
                    target, _ = _extract_target(params, result)
                    summary = _build_summary(act_lbl, params, target)
                    log_audit_event(
                        action=act_lbl,
                        module=mod_lbl,
                        summary=summary,
                        actor=actor,
                        ref_doctype=r_dt,
                        ref_name=target,
                        details=params,
                    )
                return result

            _wrapped._edu_audit_wrapped = True
            return _wrapped

        module_globals[func_name] = _make_wrapper(orig, module_label, action_label, ref_doctype, sig)


def _unpack_audit_meta(content: str, fallback_subject: str, fallback_user: str, fallback_name: str) -> dict:
    text = content or ""
    m = AUDIT_META_RE.match(text)
    if m:
        try:
            meta = json.loads(m.group(1))
            return meta
        except Exception:
            pass
    return {
        "actor_role": "admin",
        "actor_name": fallback_name or fallback_user or "System",
        "actor_email": fallback_user or "",
        "module": "System",
        "action": fallback_subject.replace(AUDIT_SUBJECT_PREFIX, "").strip(),
        "summary": fallback_subject.replace(AUDIT_SUBJECT_PREFIX, "").strip(),
        "ref_doctype": "",
        "ref_name": "",
        "details": {},
    }


@frappe.whitelist(allow_guest=True)
def get_audit_logs(
    role: str = "All",
    module: str = "All",
    search: str = "",
    limit: int = 100,
):
    """Return audit logs for admin (all teachers & admins) or teacher (own changes)."""
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    caller_role = ctx.get("role")
    if caller_role not in ("admin", "teacher"):
        frappe.throw(_("Access denied: teacher or admin role required"), exc=frappe.PermissionError)

    try:
        limit_num = min(max(int(limit or 100), 1), 300)
    except Exception:
        limit_num = 100

    rows = frappe.get_all(
        "Activity Log",
        filters={"subject": ["like", f"{AUDIT_SUBJECT_PREFIX}%"]},
        fields=[
            "name",
            "subject",
            "content",
            "user",
            "full_name",
            "reference_doctype",
            "reference_name",
            "creation",
        ],
        order_by="creation desc",
        limit_page_length=limit_num * 3,
    )

    q = (search or "").strip().lower()
    role_filter = (role or "All").strip().lower()
    module_filter = (module or "All").strip().lower()

    logs = []
    modules_seen = set()
    teacher_count = 0
    admin_count = 0

    for row in rows:
        meta = _unpack_audit_meta(row.content, row.subject, row.user, row.full_name)
        actor_role = (meta.get("actor_role") or "admin").lower()
        actor_email = (meta.get("actor_email") or row.user or "").lower()
        mod_name = meta.get("module") or "System"

        # Teachers only see their own changes
        if caller_role == "teacher" and actor_email != (ctx.get("email") or "").lower():
            continue

        modules_seen.add(mod_name)
        if actor_role == "teacher":
            teacher_count += 1
        elif actor_role == "admin":
            admin_count += 1

        if caller_role == "admin" and role_filter not in ("", "all") and actor_role != role_filter:
            continue
        if module_filter not in ("", "all") and mod_name.lower() != module_filter:
            continue

        summary = meta.get("summary") or row.subject
        actor_name = meta.get("actor_name") or row.full_name or row.user or ""
        action = meta.get("action") or ""
        ref_name = meta.get("ref_name") or row.reference_name or ""

        if q:
            haystack = " ".join(
                [
                    summary,
                    actor_name,
                    actor_email,
                    mod_name,
                    action,
                    ref_name,
                    json.dumps(meta.get("details") or {}),
                ]
            ).lower()
            if q not in haystack:
                continue

        logs.append(
            {
                "name": row.name,
                "timestamp": str(row.creation)[:19],
                "actor_role": actor_role,
                "actor_name": actor_name,
                "actor_email": meta.get("actor_email") or row.user or "",
                "module": mod_name,
                "action": action,
                "summary": summary,
                "ref_doctype": meta.get("ref_doctype") or row.reference_doctype or "",
                "ref_name": ref_name,
                "details": meta.get("details") or {},
            }
        )
        if len(logs) >= limit_num:
            break

    return {
        "logs": logs,
        "summary": {
            "total": len(logs),
            "teacher_actions": teacher_count,
            "admin_actions": admin_count,
        },
        "modules": sorted(modules_seen),
        "viewer_role": caller_role,
    }
