import frappe


def execute():
	"""Applications made before the timeline existed get one line, for their current status."""
	if not frappe.db.table_exists("Entitlement Application"):
		return
	for app in frappe.get_all("Entitlement Application", fields=["name", "status", "owner", "modified"]):
		if frappe.db.exists(
			"Application Progress", {"parent": app.name, "parenttype": "Entitlement Application"}
		):
			continue
		row = frappe.get_doc(
			{
				"doctype": "Application Progress",
				"parent": app.name,
				"parenttype": "Entitlement Application",
				"parentfield": "progress_log",
				"status": app.status,
				"changed_on": app.modified,
				"changed_by": app.owner,
				"idx": 1,
				"days_since_last": 0,
				"details": "Status: " + (app.status or ""),
			}
		)
		row.db_insert()
	frappe.db.commit()
