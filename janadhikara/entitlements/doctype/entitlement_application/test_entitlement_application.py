import json

import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Entitlement Scheme", "Entitlement Match", "User"]


class IntegrationTestEntitlementApplication(IntegrationTestCase):
	def setUp(self):
		self.scheme = frappe.get_doc(
			{
				"doctype": "Entitlement Scheme",
				"scheme_name": "Test Pension " + frappe.generate_hash(length=6),
				"applies_to": "Individual",
				"documents": [
					{"document_name": "Aadhaar", "mandatory": 1},
					{"document_name": "Ration card", "mandatory": 0},
				],
			}
		).insert(ignore_permissions=True)
		self.match = frappe.get_doc(
			{
				"doctype": "Entitlement Match",
				"scheme": self.scheme.name,
				"applies_to": "Individual",
				"target_doctype": "User",
				"target": "Administrator",
				"eligibility": "Eligible",
				"details": json.dumps(
					[{"group": 1, "rows": [{"label": "Age >= 60", "result": "met", "actual": "64"}]}]
				),
			}
		).insert(ignore_permissions=True)

	def worker(self):
		email = "test-orw-applications@example.com"
		if not frappe.db.exists("User", email):
			user = frappe.get_doc(
				{"doctype": "User", "email": email, "first_name": "Test ORW", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
			user.add_roles("ORW")
		return email

	def new_application(self, **values):
		return frappe.get_doc(
			{
				"doctype": "Entitlement Application",
				"scheme": self.scheme.name,
				"target_doctype": "User",
				"target": "Administrator",
				"target_title": "Test person",
				"assigned_to": "Administrator",
				**values,
			}
		).insert()

	def collect(self, doc, document_name):
		next(r for r in doc.documents if r.document_name == document_name).status = "Collected"

	def test_checklist_and_snapshot_are_copied_on_start(self):
		doc = self.new_application()
		self.assertEqual(
			[(r.document_name, r.mandatory, r.status) for r in doc.documents],
			[("Aadhaar", 1, "Pending"), ("Ration card", 0, "Pending")],
		)
		self.assertEqual(doc.match, self.match.name)
		self.assertEqual(json.loads(doc.eligibility_snapshot)["eligibility"], "Eligible")

	def test_snapshot_cannot_be_overwritten(self):
		doc = self.new_application()
		doc.eligibility_snapshot = json.dumps({"eligibility": "Not eligible", "groups": []})
		doc.save()
		self.assertEqual(json.loads(doc.eligibility_snapshot)["eligibility"], "Eligible")

	def test_documents_ready_needs_mandatory_documents(self):
		doc = self.new_application()
		doc.status = "Documents ready"
		self.assertRaises(frappe.ValidationError, doc.save)
		doc.reload()
		self.collect(doc, "Aadhaar")
		doc.status = "Documents ready"
		doc.save()
		self.assertEqual(doc.status, "Documents ready")
		self.assertTrue(doc.documents[0].collected_on)

	def test_stages_move_one_step_at_a_time(self):
		worker = self.worker()
		doc = self.new_application(assigned_to=worker)
		self.collect(doc, "Aadhaar")
		doc.update({"status": "Applied", "reference_no": "REF-1"})
		with self.set_user(worker):
			self.assertRaises(frappe.ValidationError, doc.save)

	def test_applied_needs_reference_and_rejected_needs_reason(self):
		doc = self.new_application()
		self.collect(doc, "Aadhaar")
		doc.status = "Documents ready"
		doc.save()
		doc.status = "Applied"
		self.assertRaises(frappe.ValidationError, doc.save)
		doc.reload()
		doc.update({"status": "Applied", "reference_no": "REF-1"})
		doc.save()
		self.assertTrue(doc.applied_on)
		doc.status = "Rejected"
		self.assertRaises(frappe.ValidationError, doc.save)
		doc.reload()
		doc.update({"status": "Rejected", "rejection_reason": "Income above the limit"})
		doc.save()
		self.assertTrue(doc.decision_on)

	def test_mandatory_document_cannot_be_removed(self):
		doc = self.new_application()
		doc.documents = [r for r in doc.documents if not r.mandatory]
		self.assertRaises(frappe.ValidationError, doc.save)

	def test_follow_up_task_follows_the_application(self):
		doc = self.new_application(next_follow_up=frappe.utils.add_days(frappe.utils.nowdate(), 3))
		todos = frappe.get_all(
			"ToDo", filters={"reference_name": doc.name, "status": "Open"}, fields=["date"]
		)
		self.assertEqual(len(todos), 1)
		doc.next_follow_up = frappe.utils.add_days(frappe.utils.nowdate(), 5)
		doc.save()
		todos = frappe.get_all(
			"ToDo", filters={"reference_name": doc.name, "status": "Open"}, fields=["date"]
		)
		self.assertEqual([str(t.date) for t in todos], [str(doc.next_follow_up)])
		doc.next_follow_up = None
		doc.save()
		self.assertFalse(frappe.get_all("ToDo", filters={"reference_name": doc.name, "status": "Open"}))

	def test_scheme_and_person_are_fixed_after_start(self):
		doc = self.new_application()
		doc.target = "Guest"
		self.assertRaises(frappe.ValidationError, doc.save)
