import frappe


def execute():
	"""Applications made before the checklist and the snapshot existed get both, without going through the stage rules."""
	if not frappe.db.table_exists("Application Document"):
		return
	for name in frappe.get_all("Entitlement Application", pluck="name"):
		doc = frappe.get_doc("Entitlement Application", name)
		if not doc.documents:
			doc.copy_documents()
			for idx, row in enumerate(doc.documents, start=1):
				row.update(
					{"parent": doc.name, "parenttype": doc.doctype, "parentfield": "documents", "idx": idx}
				)
				row.db_insert()
		if not doc.eligibility_snapshot:
			doc.take_snapshot()
			doc.db_set(
				{
					"eligibility_snapshot": doc.eligibility_snapshot,
					"eligibility_checked_on": doc.eligibility_checked_on,
				},
				update_modified=False,
			)
