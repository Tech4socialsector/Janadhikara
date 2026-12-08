"""What the screens call: the schemes for one person or household, applying, and re-checking."""

import json

import frappe
from frappe import _

from janadhikara.entitlements import engine


def _readable(doctype, name):
	if not frappe.has_permission(doctype, "read", name):
		frappe.throw(_("You are not allowed to see this record."), frappe.PermissionError)


@frappe.whitelist()  # nosemgrep: frappe-semgrep-rules.rules.security.missing-argument-type-hint
def get_schemes(doctype, name):
	"""The schemes that apply to one person / household, with the reasons. Respects who may open the record."""
	_readable(doctype, name)
	applies_to = (
		"Individual"
		if doctype == engine.individual_doctype()
		else "Household"
		if doctype == engine.household_doctype()
		else None
	)
	if not applies_to:
		return {"applicable": False, "schemes": []}
	if not frappe.db.exists("Entitlement Match", {"target_doctype": doctype, "target": name}):
		# nothing kept yet (a new scheme, or a record saved before schemes existed): check now
		engine.refresh_record(doctype, name)
	rows = frappe.get_all(
		"Entitlement Match",
		filters={"target_doctype": doctype, "target": name},
		fields=["name", "scheme", "eligibility", "stage", "details", "missing", "evaluated_on"],
	)
	out = []
	for row in rows:
		scheme = frappe.db.get_value(
			"Entitlement Scheme",
			row.scheme,
			["scheme_name", "benefit", "how_to_apply", "scheme_link", "category", "welfare_board", "level"],
			as_dict=True,
		)
		if not scheme:
			continue
		documents = frappe.get_all(
			"Scheme Document",
			filters={"parent": row.scheme},
			fields=["document_name", "mandatory", "note"],
			order_by="idx",
		)
		application = frappe.db.get_value("Entitlement Application", {"match": row.name}, "name")
		out.append(
			{
				**row,
				**scheme,
				"details": json.loads(row.details or "[]"),
				"documents": documents,
				"application": application,
			}
		)
	order = {"Eligible": 0, "Needs info": 1, "Not eligible": 2}
	out.sort(key=lambda r: (order.get(r["eligibility"], 3), r["scheme_name"]))
	return {
		"applicable": True,
		"schemes": out,
		"can_apply": frappe.has_permission("Entitlement Application", "create"),
	}


@frappe.whitelist(methods=["POST"])
def start_application(match: str) -> str:
	"""Begin an application for an eligible person: makes the Entitlement Application and notes the progress on the match."""
	row = frappe.db.get_value(
		"Entitlement Match",
		match,
		["scheme", "target_doctype", "target", "target_title", "eligibility"],
		as_dict=True,
	)
	if not row:
		frappe.throw(_("This match no longer exists."))
	_readable(row.target_doctype, row.target)
	if not frappe.has_permission("Entitlement Application", "create"):
		frappe.throw(_("You are not allowed to start applications."), frappe.PermissionError)
	if row.eligibility == "Not eligible":
		frappe.throw(_("This person does not meet the rules of the scheme."))
	existing = frappe.db.get_value("Entitlement Application", {"match": match})
	if existing:
		return existing
	app = frappe.get_doc(
		{
			"doctype": "Entitlement Application",
			"scheme": row.scheme,
			"match": match,
			"target_doctype": row.target_doctype,
			"target": row.target,
			"target_title": row.target_title,
			"assigned_to": frappe.session.user,
			"status": "Identified",
		}
	)
	app.insert()
	return app.name


@frappe.whitelist()  # nosemgrep: frappe-semgrep-rules.rules.security.missing-argument-type-hint
def recheck(doctype, name):
	_readable(doctype, name)
	if doctype == engine.household_doctype():
		engine.refresh_household(name)
	else:
		engine.refresh_record(doctype, name)
	return get_schemes(doctype, name)
