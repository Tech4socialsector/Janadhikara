"""Chennai demo set-up helpers (local demo only)."""
import frappe


def set_city():
	s = frappe.get_single("App Setting")
	s.city_name = "Chennai"
	s.app_name = "Chennai Test"
	s.save(ignore_permissions=True)
	frappe.db.commit()
	s.reload()
	print(s.app_name, s.city_name, s.city_code, s.state)


def add_menu():
	"""Add the Welfare Rights card to Home on a site that already has its groups."""
	from janadhikara.menu import GROUPS

	if frappe.db.exists("App Module Group", "Welfare Rights"):
		print("menu already there")
		return
	name, description, icon, color, sidebar, items = next(g for g in GROUPS if g[0] == "Welfare Rights")
	frappe.get_doc({
		"doctype": "App Module Group", "group_name": name, "description": description, "icon": icon, "color": color,
		"sort_order": 2, "enabled": 1, "use_sidebar": sidebar, "items": items,
	}).insert(ignore_permissions=True)
	frappe.db.commit()
	print("menu added")


def check():
	"""Quick self-check of the cockpit API as a CO, an AC and the admin."""
	from janadhikara.welfare_rights import cards

	for user in ("co01.dbsss@demo.test", "ac02.dbsss@demo.test", "Administrator"):
		frappe.set_user(user)
		frappe.local.janadhikara_scope = None
		c = cards.get_cockpit()
		print(user, "|", c["role"], "|", c["numbers"], "| team", len(c["team"]), "| types", [(r.card_type, r.subject, int(r.pending)) for r in c["by_type"]][:9])
		h = cards.get_households()
		print("   households", h["total"], "first:", h["rows"][0].household_label if h["rows"] else None, "|", h["rows"][0].subjects if h["rows"] else None)
	frappe.set_user("Administrator")
	s = cards.get_story()
	print("layers", [(l["label"], l["count"]) for l in s["layers"]])
	print("papers", [(p.name, p.have, p.missing, p.correction, p.cards) for p in s["papers"]][:6])
	print("doctypes", [d for d in ("Intervention Unit", "Street", "Cockpit Card") if frappe.db.exists("DocType", d)])


def flow_test():
	"""One card through its life: CO done -> AC send back -> CO done -> AC accept; and one closed by evidence. Then put back."""
	from janadhikara.welfare_rights import cards

	co, ac = "co01.dbsss@demo.test", "ac02.dbsss@demo.test"
	c = frappe.get_all("Cockpit Card", {"owner_user": co, "card_type": "Scheme application", "status": "Open"}, ["name"], limit=1)[0].name
	def as_user(u):
		frappe.set_user(u); frappe.local.janadhikara_scope = None
	as_user(co); print("done", cards.card_action(c, "done", outcome="Applied", note="test")["status"])
	as_user(ac); print("send back", cards.card_action(c, "send_back", note="receipt number missing")["status"])
	as_user(co); print("done again", cards.card_action(c, "done", outcome="Applied")["review_status"])
	try:
		cards.card_action(c, "accept"); print("ERROR: CO could accept")
	except frappe.PermissionError:
		print("CO cannot accept: correct")
	as_user(ac); print("accept", cards.card_action(c, "accept")["review_status"])
	# evidence: the person's Aadhaar answer becomes Yes -> card closes itself
	as_user("Administrator")
	p = frappe.get_all("Cockpit Card", {"paper": "Aadhaar Card", "status": "Open"}, ["name", "person"], limit=1)[0]
	doc = frappe.get_doc("Individual Profile", p.person); old = doc.doc_aadhaar
	doc.doc_aadhaar = "Yes"
	try:
		doc.save(ignore_permissions=True)
		print("evidence close ->", frappe.db.get_value("Cockpit Card", p.name, ["status", "outcome"]))
	except Exception as e:
		print("SAVE FAILED:", str(e)[:400])
	# put back
	frappe.db.set_value("Individual Profile", p.person, "doc_aadhaar", old, update_modified=False)
	for n in (c, p.name):
		frappe.db.set_value("Cockpit Card", n, {"status": "Open", "outcome": None, "outcome_note": None, "done_on": None, "done_by": None, "review_status": None, "review_note": None, "reviewed_on": None}, update_modified=False)
	frappe.db.commit()
	print("put back")
