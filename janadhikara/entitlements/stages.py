"""The steps of an Entitlement Application, and what each step needs before an application can move to it.

An application moves forward one step at a time: Identified -> Documents ready -> Applied -> Approved or Rejected, and
Approved -> Benefit received. Only a coordinator may move it back or skip a step (to correct a mistake). Every move,
by anyone, must meet the needs of the step it moves to."""

import frappe
from frappe import _

STAGES = ("Identified", "Documents ready", "Applied", "Approved", "Rejected", "Benefit received")
NEXT = {
	"Identified": ("Documents ready",),
	"Documents ready": ("Applied",),
	"Applied": ("Approved", "Rejected"),
	"Approved": ("Benefit received",),
	"Rejected": (),
	"Benefit received": (),
}
FINAL = {"Rejected", "Benefit received"}
CORRECTING_ROLES = {"System Manager", "Program Coordinator"}


def can_correct(user=None):
	"""May this user move an application back, or skip a step?"""
	return bool(CORRECTING_ROLES & set(frappe.get_roles(user)))


def allowed_moves(status, user=None):
	"""The steps this user may move an application to from `status`, forward ones first."""
	forward = list(NEXT.get(status, ()))
	if not can_correct(user):
		return forward
	return forward + [s for s in STAGES if s != status and s not in forward]


def missing_for(doc, stage):
	"""What the application still lacks before it can move to `stage`: a list of short messages, empty when ready."""
	missing = []
	if stage == "Documents ready":
		for row in doc.get("documents") or []:
			if row.mandatory and row.status != "Collected":
				missing.append(_("Collect: {0}").format(row.document_name))
	elif stage == "Applied" and not (doc.get("reference_no") or "").strip():
		missing.append(_("Enter the reference number of the application"))
	elif stage == "Rejected" and not (doc.get("rejection_reason") or "").strip():
		missing.append(_("Enter the reason for rejection"))
	return missing


def check_move(doc, old_status):
	"""Throw when the change of status from `old_status` (None for a new application) is not allowed."""
	new_status = doc.status
	if new_status not in STAGES:
		frappe.throw(_("Choose a valid status."))
	if old_status == new_status:
		return
	if old_status is None:
		if new_status != "Identified" and not (
			frappe.flags.in_import or frappe.flags.in_patch or can_correct()
		):
			frappe.throw(_("A new application starts at {0}.").format(_("Identified")))
	elif new_status not in allowed_moves(old_status):
		frappe.throw(
			_("An application at {0} can move only to: {1}.").format(
				_(old_status), ", ".join(_(s) for s in NEXT[old_status]) or _("nothing - it is finished")
			)
		)
	missing = missing_for(doc, new_status)
	if missing:
		frappe.throw(
			_("Before {0}:").format(_(new_status)) + "<br>" + "<br>".join(missing), title=_("Not ready yet")
		)
