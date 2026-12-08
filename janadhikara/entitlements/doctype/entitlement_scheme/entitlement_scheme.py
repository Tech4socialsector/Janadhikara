import frappe
from frappe import _
from frappe.model.document import Document

from janadhikara.entitlements import engine

NEEDS_VALUE = ("=", "!=", ">", ">=", "<", "<=", "in", "not in", "between", "contains")


class EntitlementScheme(Document):
	def validate(self):
		if self.valid_from and self.valid_to and self.valid_from > self.valid_to:
			frappe.throw(_("The scheme cannot close before it opens."))
		for row in self.rules:
			if not frappe.get_meta(row.rule_doctype).get_field(row.rule_field) and row.rule_field != "age":
				frappe.throw(
					_("Row {0}: {1} has no field {2}.").format(
						row.idx, row.rule_doctype, frappe.bold(row.rule_field)
					)
				)
			if row.operator in NEEDS_VALUE and not (row.value or "").strip():
				frappe.throw(_("Row {0}: give a value to compare with.").format(row.idx))
			if row.operator == "between" and len(engine._numbers(row.value)) != 2:
				frappe.throw(_("Row {0}: for between, write two numbers like 18,59.").format(row.idx))
			if not row.rule_label:
				row.rule_label = engine.rule_label(row)

	def on_update(self):
		engine.scheme_saved(self)

	def on_trash(self):
		for name in frappe.get_all("Entitlement Match", filters={"scheme": self.name}, pluck="name"):
			frappe.delete_doc("Entitlement Match", name, ignore_permissions=True, force=True)
