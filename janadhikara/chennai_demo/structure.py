"""Welfare Rights structure: intervention units, streets, entitlement config and cockpit cards.

Run once (safe to run again):  bench --site <site> execute janadhikara.chennai_demo.structure.build
Works in developer mode, so the doctypes are written into the app as files (module "Welfare Rights")."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

MODULE = "Welfare Rights"
BATCH_FIELD = {"fieldname": "demo_batch", "fieldtype": "Data", "label": "Demo batch", "hidden": 1, "read_only": 1}

FULL = {"read": 1, "write": 1, "create": 1, "delete": 1, "report": 1, "export": 1}
EDIT = {"read": 1, "write": 1, "create": 1, "report": 1}
READ = {"read": 1, "report": 1}


def _perms(orw, admin=EDIT):
	return [
		{"role": "System Manager", **FULL},
		{"role": "Program Coordinator", **EDIT},
		{"role": "Program Manager", **EDIT},
		{"role": "Organization Admin", **admin},
		{"role": "ORW", **orw},
	]


def f(fieldname, fieldtype, label, **kw):
	return {"fieldname": fieldname, "fieldtype": fieldtype, "label": label, **kw}


LINE_STATUS = "Yet to start\nIn Progress\nCompleted by CO\nValidated by AC"

DOCTYPES = [
	{
		"name": "Intervention Unit", "autoname": "field:unit_name", "title_field": "unit_name",
		"permissions": _perms(READ),
		"fields": [
			f("unit_name", "Data", "Name of Intervention Unit", reqd=1, unique=1, in_list_view=1),
			f("settlement", "Link", "Settlement", options="Settlement", in_list_view=1),
			f("cluster", "Link", "Cluster", options="Cluster", in_list_view=1, in_standard_filter=1),
			f("partner_organization", "Link", "Partner Organization", options="Partner Details", in_standard_filter=1),
			f("cb1", "Column Break", ""),
			f("area_coordinator", "Link", "Area Coordinator", options="User"),
			f("households_considered", "Int", "No. of households considered"),
			f("line_listing_status", "Select", "Line listing status", options=LINE_STATUS, in_list_view=1),
			BATCH_FIELD,
		],
	},
	{
		"name": "Street", "autoname": "field:street_name", "title_field": "street_name",
		"permissions": _perms(READ),
		"fields": [
			f("street_name", "Data", "Name of the Street", reqd=1, unique=1, in_list_view=1),
			f("intervention_unit", "Link", "Intervention Unit", options="Intervention Unit", in_list_view=1, in_standard_filter=1),
			f("cluster", "Link", "Cluster", options="Cluster", in_standard_filter=1),
			f("partner_organization", "Link", "Partner Organization", options="Partner Details"),
			f("cb1", "Column Break", ""),
			f("community_organiser", "Link", "Community Organiser allotted", options="User", in_list_view=1),
			f("area_coordinator", "Link", "Area Coordinator allotted", options="User"),
			f("street_order", "Int", "Street order"),
			f("line_listing_status", "Select", "Line listing status", options=LINE_STATUS, in_list_view=1),
			BATCH_FIELD,
		],
	},
	{
		"name": "Entitlement Paper", "autoname": "field:paper_name", "title_field": "paper_name",
		"permissions": _perms(READ, READ),
		"fields": [
			f("paper_name", "Data", "Paper", reqd=1, unique=1, in_list_view=1),
			f("held_at", "Select", "Held by", options="Person\nHousehold", default="Person", in_list_view=1),
			f("profile_field", "Data", "Line list question (field) that tells the status", in_list_view=1),
			f("applies_in_words", "Data", "Who needs it, in plain words"),
			f("cb1", "Column Break", ""),
			f("min_age", "Int", "From age"),
			f("max_age", "Int", "Up to age"),
			f("gender", "Select", "Only for", options="\nMale\nFemale"),
			f("usual_days", "Int", "Usual days to receive once applied"),
			f("sort_order", "Int", "Sort order"),
			f("sb_card", "Section Break", "Cockpit card"),
			f("raise_card", "Check", "Open a CO card when this paper is missing or needs correction", in_list_view=1),
			f("card_note", "Small Text", "Note at the top of the card"),
			f("prerequisites", "Small Text", "Papers needed first"),
			BATCH_FIELD,
		],
	},
	{
		"name": "Entitlement Scheme Paper", "istable": 1, "permissions": [],
		"fields": [
			f("paper", "Link", "Paper", options="Entitlement Paper", reqd=1, in_list_view=1),
			f("mandatory", "Check", "Mandatory", default="1", in_list_view=1),
			f("requirement_group", "Data", "Any one of this group is enough", in_list_view=1),
		],
	},
	{
		"name": "Entitlement Scheme", "autoname": "field:scheme_name", "title_field": "scheme_name",
		"permissions": _perms(READ, READ),
		"fields": [
			f("scheme_name", "Data", "Scheme", reqd=1, unique=1, in_list_view=1),
			f("applies_at", "Select", "Applies to", options="Person\nHousehold", default="Person", in_list_view=1),
			f("active", "Check", "Active", default="1", in_list_view=1),
			f("allowed_days", "Int", "Allowed days (working days)"),
			f("description", "Small Text", "Description"),
			f("cb1", "Column Break", ""),
			f("eligibility_in_words", "Small Text", "Who is eligible, in plain words"),
			f("min_age", "Int", "From age"),
			f("max_age", "Int", "Up to age"),
			f("gender", "Select", "Only for", options="\nMale\nFemale"),
			f("marital_status", "Data", "Marital status (if it matters)"),
			f("needs_disability", "Check", "Only for persons with disability"),
			f("receiving_field", "Data", "Line list question (field) that tells they already receive it"),
			f("sb_papers", "Section Break", "Papers needed"),
			f("papers", "Table", "Papers needed", options="Entitlement Scheme Paper"),
			f("sb_card", "Section Break", "Cockpit card"),
			f("raise_card", "Check", "Open a CO card for each eligible person or household not yet receiving it"),
			BATCH_FIELD,
		],
	},
	{
		"name": "Cockpit Card Type", "autoname": "field:type_name", "title_field": "type_name",
		"permissions": _perms(READ, READ),
		"fields": [
			f("type_name", "Data", "Card type", reqd=1, unique=1, in_list_view=1),
			f("family", "Select", "Family", options="Line listing\nPaper\nScheme\nReview", in_list_view=1),
			f("owner_role", "Select", "Goes to", options="Community Organiser\nArea Coordinator", in_list_view=1),
			f("allowed_days", "Int", "Allowed days", in_list_view=1),
			f("active", "Check", "Active", default="1"),
			f("cb1", "Column Break", ""),
			f("how_it_appears", "Small Text", "How this card appears (plain words)"),
			f("how_it_closes", "Small Text", "How this card closes (plain words)"),
			BATCH_FIELD,
		],
	},
	{
		"name": "Cockpit Card", "autoname": "CARD-.#######", "title_field": "title",
		"permissions": _perms(EDIT),
		"fields": [
			f("card_type", "Link", "Card type", options="Cockpit Card Type", reqd=1, in_list_view=1, in_standard_filter=1),
			f("title", "Data", "Title", in_list_view=1),
			f("status", "Select", "Status", options="Open\nIn Progress\nDone\nSent back\nDropped", default="Open", in_list_view=1, in_standard_filter=1, search_index=1),
			f("owner_user", "Link", "Card with", options="User", in_list_view=1, in_standard_filter=1, search_index=1),
			f("due_date", "Date", "Due by", in_list_view=1),
			f("reason", "Data", "Why this card"),
			f("cb1", "Column Break", ""),
			f("household", "Link", "Household", options="Household Profile", search_index=1),
			f("household_label", "Data", "Household name"),
			f("person", "Link", "Person", options="Individual Profile"),
			f("person_name", "Data", "Person name"),
			f("paper", "Link", "Paper", options="Entitlement Paper"),
			f("scheme", "Link", "Scheme", options="Entitlement Scheme"),
			f("sb_place", "Section Break", "Place"),
			f("street", "Link", "Street", options="Street", search_index=1),
			f("intervention_unit", "Link", "Intervention Unit", options="Intervention Unit"),
			f("partner_organization", "Link", "Partner Organization", options="Partner Details"),
			f("cb2", "Column Break", ""),
			f("reviewer_user", "Link", "Reviewed by (AC)", options="User", search_index=1),
			f("sb_done", "Section Break", "Closure"),
			f("outcome", "Data", "Outcome"),
			f("outcome_note", "Small Text", "Note"),
			f("done_on", "Datetime", "Done on"),
			f("done_by", "Link", "Done by", options="User"),
			f("cb3", "Column Break", ""),
			f("review_status", "Select", "AC review", options="\nPending\nAccepted\nSent back"),
			f("review_note", "Small Text", "AC note"),
			f("reviewed_on", "Datetime", "Reviewed on"),
			f("cycle_key", "Data", "Cycle key", unique=1, hidden=1, read_only=1),
			BATCH_FIELD,
		],
	},
]

CUSTOM_FIELDS = {
	"Household Profile": [
		f("intervention_unit", "Link", "Intervention Unit", options="Intervention Unit", insert_after="settlement"),
		f("street", "Link", "Street", options="Street", insert_after="intervention_unit"),
		f("has_ration_card", "Select", "Do you have a ration card?", options="\nYes\nNo", insert_after="general_remarks"),
		f("ration_card_type", "Data", "Type of ration card", insert_after="has_ration_card"),
		f("health_insurance_status", "Data", "State health insurance (CMCHIS) status", insert_after="ration_card_type"),
		dict(BATCH_FIELD, insert_after="validation_comments"),
	],
	"Individual Profile": [
		f("intervention_unit", "Link", "Intervention Unit", options="Intervention Unit", insert_after="settlement_intervention_unit"),
		f("street", "Link", "Street", options="Street", insert_after="intervention_unit"),
		f("person_status", "Data", "Status of the person", insert_after="age"),
		f("health_insurance", "Data", "Covered in any health insurance scheme?", insert_after="doc_bocw_card"),
		dict(BATCH_FIELD, insert_after="orw_name"),
	],
	"Settlement": [dict(BATCH_FIELD, insert_after="settlement_name")],
	"Partner Details": [dict(BATCH_FIELD, insert_after="organization_name")],
}


def build():
	if not frappe.db.exists("Module Def", MODULE):
		frappe.get_doc({"doctype": "Module Def", "module_name": MODULE, "app_name": "janadhikara", "custom": 0}).insert(ignore_permissions=True)
	for spec in DOCTYPES:
		spec = dict(spec)
		name = spec.pop("name")
		if frappe.db.exists("DocType", name):
			doc = frappe.get_doc("DocType", name)
			doc.fields = []
			doc.permissions = []
		else:
			doc = frappe.new_doc("DocType")
			doc.name = name
		doc.update({"module": MODULE, "custom": 0, "engine": "InnoDB", "track_changes": 1 if name != "Cockpit Card" else 0})
		fields = spec.pop("fields")
		perms = spec.pop("permissions")
		doc.update(spec)
		for row in fields:
			doc.append("fields", row)
		for row in perms:
			doc.append("permissions", row)
		doc.flags.ignore_permissions = True
		doc.save()
		print("doctype ready:", name)
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	frappe.db.commit()
	frappe.clear_cache()
	print("custom fields ready")
