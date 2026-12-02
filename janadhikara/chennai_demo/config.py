"""Entitlement config for the Chennai demo: papers and schemes, taken from the Chennai MIS config and pointed at the
questions of the shared line list. Run: janadhikara.chennai_demo.config.seed (safe to run again)."""

import frappe

from janadhikara.chennai_demo.load import BATCH

# paper, held by, line list field, who (plain words), from age, up to age, usual days, card?, note
PAPERS = [
	("Aadhaar Card", "Person", "doc_aadhaar", "Everyone", 0, 0, 7, 1, "Needed for every scheme. Enrol or correct at the Aadhaar centre."),
	("Ration Card", "Person", "doc_ration_card", "Everyone - the name must be on the family's ration card", 0, 0, 30, 1, "Add the member's name to the family ration card."),
	("Bank Account", "Person", "doc_bank_account", "Adults (18+)", 18, 0, 2, 1, "Needed before any pension can be paid."),
	("Birth Certificate", "Person", "doc_birth_certificate", "Children up to 17", 0, 17, 14, 1, "Needed for school admission and other certificates."),
	("PWD Certificate (UDID)", "Person", "doc_pwd_certificate", "Persons marked as having a disability", 0, 0, 30, 0, ""),
	("Income Certificate", "Person", "doc_income_certificate", "Everyone above 4 (household paper)", 4, 0, 4, 0, ""),
	("Community Certificate", "Person", "doc_caste_certificate", "Age 3 to 21", 3, 21, 15, 0, ""),
	("Voter ID", "Person", "doc_voter_id", "Adults (18+)", 18, 0, 30, 0, ""),
	("PAN Card", "Person", "doc_pan", "Adults (18+)", 18, 0, 10, 0, ""),
	("Marriage Certificate", "Person", "doc_marriage_certificate", "Adults who have married", 18, 0, 15, 0, ""),
	("e-Shram Card", "Person", "doc_eshram", "16 and above", 16, 0, 7, 0, ""),
	("Welfare Board Registration", "Person", "welfare_board_registered", "Adults (18+) - working people", 18, 0, 30, 0, ""),
	("Living Certificate", "Person", "doc_living_certificate", "80 and above", 80, 0, 7, 0, ""),
	("Widow Certificate", "Person", "", "Widowed women (18+) - not asked in the line list yet", 18, 0, 10, 0, ""),
	("Death Certificate", "Person", "", "Households with a death in the last 24 months", 0, 0, 14, 0, ""),
]

# scheme, applies to, active, card?, allowed days, eligibility in words, from age, up to age, gender, marital, receiving field, papers
SCHEMES = [
	("CMCHIS", "Household", 1, 1, 30, "Every occupied household. Tracked per family: done when the family's health insurance card is active.",
		0, 0, "", "", "health_insurance_status", ["Ration Card", "Income Certificate", "Aadhaar Card"],
		"Chief Minister's Comprehensive Health Insurance Scheme (Tamil Nadu). A family cover."),
	("Old Age Pension", "Person", 1, 1, 30, "Active persons aged 60 and above who do not already receive a pension.",
		60, 0, "", "", "", ["Ration Card", "Aadhaar Card", "Bank Account"], "Indira Gandhi / Tamil Nadu old age pension."),
	("Destitute Widow Pension", "Person", 1, 1, 30, "Widowed women aged 18 to 59 (60 and above go to Old Age Pension first).",
		18, 59, "Female", "Widowed", "", ["Ration Card", "Widow Certificate", "Death Certificate", "Aadhaar Card", "Bank Account"], "Tamil Nadu Destitute Widow Pension."),
	("Disability Pension", "Person", 0, 0, 30, "Not yet configured.", 0, 0, "", "", "", [], "Kept inactive until eligibility and papers are agreed."),
	("Unmarried Women Pension", "Person", 0, 0, 30, "Not yet configured.", 0, 0, "", "", "", [], "Kept inactive until eligibility and papers are agreed."),
]


def seed():
	for i, (name, held, field, who, lo, hi, days, card, note) in enumerate(PAPERS, start=1):
		if frappe.db.exists("Entitlement Paper", name):
			continue
		frappe.get_doc({
			"doctype": "Entitlement Paper", "paper_name": name, "held_at": held, "profile_field": field, "applies_in_words": who,
			"min_age": lo, "max_age": hi, "usual_days": days, "raise_card": card, "card_note": note, "sort_order": i, "demo_batch": BATCH,
		}).insert(ignore_permissions=True)
	for name, at, active, card, days, words, lo, hi, gender, marital, receiving, papers, desc in SCHEMES:
		if frappe.db.exists("Entitlement Scheme", name):
			continue
		frappe.get_doc({
			"doctype": "Entitlement Scheme", "scheme_name": name, "applies_at": at, "active": active, "raise_card": card, "allowed_days": days,
			"eligibility_in_words": words, "min_age": lo, "max_age": hi, "gender": gender, "marital_status": marital,
			"receiving_field": receiving, "description": desc, "demo_batch": BATCH,
			"papers": [{"paper": p, "mandatory": 1} for p in papers],
		}).insert(ignore_permissions=True)
	frappe.db.commit()
	print("papers", frappe.db.count("Entitlement Paper"), "schemes", frappe.db.count("Entitlement Scheme"))


def cards():
	from janadhikara.welfare_rights.cards import generate

	made = generate(BATCH)
	print("cards made:", made, "| total", frappe.db.count("Cockpit Card"))
