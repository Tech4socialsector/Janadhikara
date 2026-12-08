import frappe

from janadhikara.menu import ENTITLEMENTS, _doctype

ITEMS = [
	("Entitlement Scheme", "Schemes"),
	("Entitlement Match", "Eligible Schemes"),
	("Entitlement Application", "Applications"),
]


def execute():
	"""Give the entitlement lists a Home group of their own, after Base Line: the schemes, who is eligible, and the
	applications. Created once (an admin can rename, move or change it later in App Module Group); a tile of these
	lists left in another group by an earlier version is moved here."""
	if not frappe.db.table_exists("App Module Group"):
		return
	names = {d for d, _ in ITEMS}
	for group in frappe.get_all("App Module Group", pluck="name"):
		if group == ENTITLEMENTS:
			continue
		doc = frappe.get_doc("App Module Group", group)
		kept = [r for r in doc.items or [] if not (r.item_type == "DocType" and r.doctype_name in names)]
		if len(kept) != len(doc.items or []):
			doc.set("items", kept)
			doc.flags.ignore_permissions = True
			doc.save()
	if not frappe.db.exists("App Module Group", ENTITLEMENTS):
		last = (
			frappe.db.sql(
				"select max(sort_order) from `tabApp Module Group` where group_name != 'Help & Support'"
			)[0][0]
			or 3
		)
		frappe.get_doc(
			{
				"doctype": "App Module Group",
				"group_name": ENTITLEMENTS,
				"enabled": 1,
				"icon": "gift",
				"color": "Red",
				"use_sidebar": 0,
				"description": "Schemes people can apply for, who is eligible and their applications.",
				"sort_order": last + 1,
				"items": [_doctype(d, label) for d, label in ITEMS if frappe.db.exists("DocType", d)],
			}
		).insert(ignore_permissions=True)
		# Help & Support stays last
		if frappe.db.exists("App Module Group", "Help & Support"):
			frappe.db.set_value(
				"App Module Group", "Help & Support", "sort_order", last + 2, update_modified=False
			)
	frappe.db.commit()
