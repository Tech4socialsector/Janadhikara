# Copyright (c) 2026, tech4socialsector@azimpremjifoundation.org and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from janadhikara.security import enforce_own_partner
from janadhikara.validation import clear_hidden_answers, require_shown_answers


class Settlement(Document):
	def validate(self):
		self.fill_partner()
		enforce_own_partner(self)
		self.fill_orw_name()
		clear_hidden_answers(self)
		require_shown_answers(self)
		self.validate_questionnaire()
		self.validate_validation_status()

	def on_update(self):
		from janadhikara.photo_names import name_table_photos

		# street view photos are stored as <Settlement ID>-<day><month>, e.g. SET0013-19Nov.jpg
		name_table_photos(self, "q19_3_street_view_photos")

	def validate_validation_status(self):
		"""The Status question, with the same rule as on the Household and Individual Profile: only an option the user's
		role may use can be set, and a Validated record is changed only by someone who may use Validated."""
		from janadhikara.masters.doctype.validation_status.validation_status import check_status_change

		check_status_change(self)

	def validate_questionnaire(self):
		# values can arrive as text from the form: compare them as numbers
		# a "Yes" to a housing type means there is at least one such house
		for key in range(1, 10):
			answer = next(
				(
					df.fieldname
					for df in self.meta.fields
					if df.fieldname.startswith(f"q6_{key}_") and df.fieldtype == "Select"
				),
				None,
			)
			count = next(
				(df.fieldname for df in self.meta.fields if df.fieldname.startswith(f"q6_{key}_1_")), None
			)
			if (
				answer
				and count
				and self.get(answer) == "Yes"
				and self.get(count) not in (None, "")
				and flt(self.get(count)) < 1
			):
				frappe.throw(
					_(  # nosemgrep: frappe-semgrep-rules.rules.frappe-untranslated-label-in-translated-message
						"{0}: enter at least 1, or answer No above."
					).format(  # nosemgrep: frappe-semgrep-rules.rules.frappe-untranslated-label-in-translated-message
						self.meta.get_label(count)
					)  # nosemgrep: frappe-semgrep-rules.rules.frappe-untranslated-label-in-translated-message
				)

		total = flt(self.get("q7_1_indicate_total_number_houses_physical"))
		families = self.get("q7_2_specify_total_number_families_currently")
		if families not in (None, "") and flt(families) < 0:
			frappe.throw(_("Number of families can't be negative."))

		shares = [
			flt(self.get(f"q16_1_{n}_proportion_children_going_{kind}"))
			for n, kind in ((2, "private_school"), (3, "government_sch"), (4, "government_aid"))
		]
		if any(share < 0 or share > 100 for share in shares):
			frappe.throw(_("Enter the share of children as a percentage between 0 and 100."))
		if sum(shares) > 100:
			frappe.throw(
				_(
					"The shares of children going to private, government and government-aided schools add up to more than 100."
				)
			)

		partial = flt(self.get("q20_3_if_yes_partially_no_houses"))
		if partial and total and partial > total:
			frappe.throw(
				_(
					"Houses considered for the programme can't be more than the total number of houses in the settlement."
				)
			)

	def fill_partner(self):
		"""The partner organisation of the signed-in worker, when none was chosen (and its name, for lists and exports)."""
		if not self.partner_organization:
			from janadhikara.api import get_user_employee

			employee = get_user_employee()
			if employee:
				self.partner_organization = employee.parent
		if self.partner_organization and not self.organization_name:
			self.organization_name = frappe.db.get_value(
				"Partner Details", self.partner_organization, "organization_name"
			)

	def fill_orw_name(self):
		"""Name of the ORW (a User): the signed-in user, when left empty."""
		if not self.orw_name and frappe.session.user != "Guest":
			self.orw_name = frappe.session.user
