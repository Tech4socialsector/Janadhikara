"""The follow-up task of an Entitlement Application: one open ToDo for its worker, due on the next follow-up date.

The ToDo shows in the worker's Worklist. It follows the application: a new date moves it, a new worker gets it, and it
closes when the date is cleared or the application is finished."""

import frappe
from frappe import _

from janadhikara.entitlements.stages import FINAL


def sync(doc):
	"""Make the open ToDos of `doc` match its follow-up date, worker and status."""
	open_todos = frappe.get_all(
		"ToDo",
		filters={"reference_type": doc.doctype, "reference_name": doc.name, "status": "Open"},
		fields=["name", "allocated_to", "date"],
	)
	user = doc.assigned_to if _wants_task(doc) else None
	kept = None
	for todo in open_todos:
		if user and todo.allocated_to == user and not kept:
			kept = todo
			continue
		_close(todo.name, "Closed" if doc.status in FINAL else "Cancelled")
	if not user:
		return
	description = _("Follow up on the {0} application of {1}").format(
		_scheme_name(doc), doc.target_title or doc.target
	)
	if kept:
		frappe.db.set_value("ToDo", kept.name, {"date": doc.next_follow_up, "description": description})
		return
	frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": user,
			"assigned_by": frappe.session.user,
			"reference_type": doc.doctype,
			"reference_name": doc.name,
			"date": doc.next_follow_up,
			"priority": "Medium",
			"description": description,
		}
	).insert(ignore_permissions=True)


def _wants_task(doc):
	return bool(
		doc.next_follow_up
		and doc.status not in FINAL
		and doc.assigned_to
		and frappe.db.get_value("User", doc.assigned_to, "enabled")
	)


def _close(todo, status):
	todo_doc = frappe.get_doc("ToDo", todo)
	todo_doc.status = status
	todo_doc.save(ignore_permissions=True)


def _scheme_name(doc):
	return frappe.db.get_value("Entitlement Scheme", doc.scheme, "scheme_name") or doc.scheme
