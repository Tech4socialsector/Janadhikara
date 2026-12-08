import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, get_datetime, now_datetime, nowdate

from janadhikara.entitlements import follow_up, stages

STAGE_DATE_FIELD = {
	"Applied": "applied_on",
	"Approved": "decision_on",
	"Rejected": "decision_on",
	"Benefit received": "benefit_received_on",
}
# what else is worth a line in the timeline when it changes
TRACKED = {"reference_no": "Reference no.", "assigned_to": "Worker", "next_follow_up": "Next follow-up"}


class EntitlementApplication(Document):
	def before_insert(self):
		if not self.match:
			self.match = frappe.db.get_value(
				"Entitlement Match",
				{"scheme": self.scheme, "target_doctype": self.target_doctype, "target": self.target},
			)
		self.copy_documents()
		self.take_snapshot()

	def before_validate(self):
		# first of all, so nothing sent for the timeline or the snapshot is even looked at
		self.keep_snapshot()
		self.keep_checklist()
		self.update_timeline()

	def validate(self):
		if not frappe.db.exists("Entitlement Scheme", self.scheme):
			frappe.throw(_("Choose a scheme."))
		before = self.get_doc_before_save()
		if before and (before.scheme, before.target_doctype, before.target) != (
			self.scheme,
			self.target_doctype,
			self.target,
		):
			frappe.throw(
				_(
					"The scheme and the person of an application cannot be changed. Start a new application instead."
				)
			)
		stages.check_move(self, before.status if before else None)
		field = STAGE_DATE_FIELD.get(self.status)
		if field and not self.get(field):
			self.set(field, nowdate())
		if self.status != "Rejected":
			self.rejection_reason = None
		for row in self.documents:
			if row.status == "Collected" and not row.collected_on:
				row.collected_on = nowdate()
			elif row.status != "Collected":
				row.collected_on = None

	def on_update(self):
		# the match shows how far the application has got
		if self.match and frappe.db.exists("Entitlement Match", self.match):
			frappe.db.set_value("Entitlement Match", self.match, "stage", self.status, update_modified=False)
		# true for a new application too: there is nothing before it to compare with
		if any(self.has_value_changed(f) for f in ("next_follow_up", "status", "assigned_to")):
			follow_up.sync(self)

	def on_trash(self):
		if self.match and frappe.db.exists("Entitlement Match", self.match):
			frappe.db.set_value("Entitlement Match", self.match, "stage", "", update_modified=False)
		for todo in frappe.get_all(
			"ToDo", filters={"reference_type": self.doctype, "reference_name": self.name}, pluck="name"
		):
			frappe.delete_doc("ToDo", todo, ignore_permissions=True)

	def copy_documents(self):
		"""The scheme's list of documents becomes this application's checklist."""
		if self.documents:
			return
		for row in frappe.get_all(
			"Scheme Document",
			filters={"parent": self.scheme, "parenttype": "Entitlement Scheme"},
			fields=["document_name", "mandatory", "note"],
			order_by="idx",
		):
			self.append(
				"documents",
				{
					"document_name": row.document_name,
					"mandatory": row.mandatory,
					"note": row.note,
					"status": "Pending",
				},
			)

	def take_snapshot(self):
		"""Keep the rule results that made the person eligible, as they were when the application started."""
		match = (
			frappe.db.get_value(
				"Entitlement Match", self.match, ["eligibility", "details", "evaluated_on"], as_dict=True
			)
			if self.match
			else None
		)
		if not match:
			self.eligibility_snapshot = None
			return
		self.eligibility_snapshot = json.dumps(
			{"eligibility": match.eligibility, "groups": json.loads(match.details or "[]")}
		)
		self.eligibility_checked_on = match.evaluated_on

	def keep_snapshot(self):
		"""The snapshot is written once, at the start: a later save keeps the stored one, whatever was sent."""
		before = self.get_doc_before_save()
		if before:
			self.eligibility_snapshot = before.eligibility_snapshot
			self.eligibility_checked_on = before.eligibility_checked_on

	def keep_checklist(self):
		"""The checklist comes from the scheme: its documents and which are mandatory are not changed afterwards, and a
		mandatory one is never removed. Only a row's status, copy and note are filled in."""
		before = self.get_doc_before_save()
		if not before:
			return
		current = {row.name for row in self.documents}
		for was in before.documents:
			if was.mandatory and was.name not in current:
				frappe.throw(
					_("{0} is a mandatory document of this scheme and cannot be removed.").format(
						was.document_name
					)
				)
		old = {row.name: row for row in before.documents}
		for row in self.documents:
			if row.name in old:
				row.document_name, row.mandatory = old[row.name].document_name, old[row.name].mandatory

	def update_timeline(self):
		"""The timeline is written only here, never by hand: whatever was sent for it is dropped, then a line is added for
		each change of status, reference number, worker, follow-up date or document - who, when, and how long the
		previous step took."""
		before = self.get_doc_before_save()
		self.set("progress_log", [row.as_dict() for row in before.progress_log] if before else [])

		changes = []
		if not before or before.status != self.status:
			changes.append(
				_("Status: {0}").format(_(self.status))
				if before
				else _("Application started. Status: {0}").format(_(self.status))
			)
		if before:
			changes += self._field_changes(before) + self._document_changes(before)
		if not changes:
			return

		now = now_datetime()
		last = self.progress_log[-1].changed_on if self.progress_log else None
		self.append(
			"progress_log",
			{
				"status": self.status,
				"changed_on": now,
				"changed_by": frappe.session.user,
				"days_since_last": date_diff(now, get_datetime(last)) if last else 0,
				"details": "\n".join(changes),
			},
		)

	def _field_changes(self, before):
		changes = []
		for fieldname, label in TRACKED.items():
			old, new = str(before.get(fieldname) or ""), str(self.get(fieldname) or "")
			if old != new:
				changes.append(f"{_(label)}: {new}" if new else f"{_(label)} {_('removed')}")
		return changes

	def _document_changes(self, before):
		old = {row.name: row for row in before.documents}
		changes = []
		for row in self.documents:
			was = old.get(row.name)
			if was and was.status != row.status:
				changes.append(_("{0}: {1}").format(row.document_name, _(row.status)))
			if was and not was.attachment and row.attachment:
				changes.append(_("{0}: copy added").format(row.document_name))
		return changes
