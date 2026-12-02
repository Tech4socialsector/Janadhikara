"""Cockpit cards: tasks the line list and the entitlement config raise by themselves.

How a card appears
- Paper card: an Entitlement Paper with "Open a CO card" names a line list question (profile_field). Every active
  person in its age range whose answer is "No" or "Yes, but correction needed" gets one card.
- Scheme card: an active Entitlement Scheme with "Open a CO card" gets one card per eligible person (age, gender,
  marital status) or per occupied household, unless the line list says they already receive it.
- Line listing update: an occupied household whose line listing is not yet completed.
- Validate this household: a household the CO has completed, waiting for the Area Coordinator.

How a card closes
- By evidence: when the line list answer changes (the paper is now "Yes", the household is Validated ...), the
  card closes by itself the next time the record is saved.
- By hand: the CO marks it Done with an outcome; the Area Coordinator accepts it or sends it back.

Every card belongs to the Community Organiser of the street (Street > Community Organiser allotted); a street with
no CO gets no card. One card per person / household and paper / scheme (cycle_key), so running this twice is safe."""

import frappe
from frappe import _
from frappe.utils import add_days, now, nowdate

from janadhikara.city_pack import city_doctype

PROGRAMME_ROLES = {"System Manager", "Program Coordinator", "Program Manager"}
OPEN = ("Open", "In Progress", "Sent back")
T_PAPER, T_SCHEME, T_LINE, T_VALIDATE = "Paper follow-up", "Scheme application", "Line listing update", "Validate this household"

CARD_TYPES = [
	(T_LINE, "Line listing", "Community Organiser", 15,
		"An occupied household whose line listing is not yet completed.",
		"Closes by itself when the household is marked Completed."),
	(T_PAPER, "Paper", "Community Organiser", 30,
		"A person does not have a paper, or it needs correction, as answered in the line list. Only papers switched on in the config raise cards.",
		"Closes by itself when the line list answer becomes Yes. The CO can also mark it Done with an outcome; the AC then accepts or sends it back."),
	(T_SCHEME, "Scheme", "Community Organiser", 30,
		"A person or household is eligible for an active scheme as per the config and is not yet receiving it.",
		"The CO marks Applied / Receiving / Not eligible; the AC accepts or sends it back."),
	(T_VALIDATE, "Review", "Area Coordinator", 7,
		"The CO has completed the line listing of a household.",
		"Closes by itself when the AC marks the household Validated or Revision Needed."),
]


def ensure_card_types(batch=None):
	for name, family, role, days, appears, closes in CARD_TYPES:
		if frappe.db.exists("Cockpit Card Type", name):
			continue
		frappe.get_doc({
			"doctype": "Cockpit Card Type", "type_name": name, "family": family, "owner_role": role, "allowed_days": days,
			"active": 1, "how_it_appears": appears, "how_it_closes": closes, "demo_batch": batch,
		}).insert(ignore_permissions=True)


# --- who sees what ----------------------------------------------------------------------------
def _scope(user=None):
	"""("all", None) | ("partner", partner) | ("own", user)"""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if user == "Administrator" or roles & PROGRAMME_ROLES:
		return "all", None
	if "Organization Admin" in roles:
		from janadhikara.api import get_user_employee

		emp = get_user_employee(user)
		return "partner", emp.parent if emp else "-"
	return "own", user


def _where(user=None, alias="c"):
	kind, value = _scope(user)
	if kind == "all":
		return "1=1", {}
	if kind == "partner":
		return f"{alias}.partner_organization = %(scope_partner)s", {"scope_partner": value}
	return f"{alias}.owner_user = %(scope_user)s", {"scope_user": value}


# --- generation ---------------------------------------------------------------------------------
def _person_rows(extra_where="", values=None):
	return frappe.db.sql(
		f"""
		select p.name, p.member_name, p.age, p.gender, p.marital_status, p.household, p.street, p.intervention_unit,
			p.implementing_org, h.household_label, s.community_organiser, s.area_coordinator
		from `tabIndividual Profile` p
		join `tabHousehold Profile` h on h.name = p.household
		join `tabStreet` s on s.name = p.street
		where ifnull(p.person_status, 'Active') = 'Active' and h.household_status = 'Occupied'
			and ifnull(s.community_organiser, '') != '' {extra_where}
		""",
		values or {},
		as_dict=True,
	)


def _existing_keys():
	return set(frappe.db.sql_list("select cycle_key from `tabCockpit Card`"))


def _card(ctype, key, title, owner, reviewer, reason, days, batch, **kw):
	return {
		"name": None, "card_type": ctype, "title": title[:140], "status": "Open", "owner_user": owner, "reviewer_user": reviewer,
		"reason": reason, "due_date": add_days(nowdate(), days), "cycle_key": key, "demo_batch": batch,
		"household": kw.get("household"), "household_label": kw.get("household_label"), "person": kw.get("person"),
		"person_name": kw.get("person_name"), "paper": kw.get("paper"), "scheme": kw.get("scheme"), "street": kw.get("street"),
		"intervention_unit": kw.get("intervention_unit"), "partner_organization": kw.get("partner"),
	}


def _insert(cards):
	if not cards:
		return 0
	ts = now()
	start = frappe.db.sql("select ifnull(max(cast(substr(name, 6) as unsigned)), 0) from `tabCockpit Card`")[0][0]
	fields = ["name", "creation", "modified", "owner", "modified_by", "docstatus", "idx"] + [k for k in cards[0] if k != "name"]
	values = []
	for i, c in enumerate(cards, start=1):
		values.append([f"CARD-{int(start) + i:07d}", ts, ts, "Administrator", "Administrator", 0, 0] + [c[k] for k in fields[7:]])
	frappe.db.bulk_insert("Cockpit Card", fields, values, chunk_size=1000)
	return len(values)


def generate(batch=None):
	"""Raise every card the line list + config call for and that does not exist yet. Returns counts per type."""
	ensure_card_types(batch)
	days = {r.name: r.allowed_days or 30 for r in frappe.get_all("Cockpit Card Type", fields=["name", "allowed_days"])}
	have, cards, made = _existing_keys(), [], {}

	def add(ctype, key, *args, **kw):
		if key in have:
			return
		have.add(key)
		cards.append(_card(ctype, key, *args, **kw))
		made[ctype] = made.get(ctype, 0) + 1

	person_cols = {f.fieldname for f in frappe.get_meta("Individual Profile").fields}
	people = _person_rows()

	# paper cards
	for paper in frappe.get_all("Entitlement Paper", {"raise_card": 1}, ["name", "profile_field", "min_age", "max_age", "gender", "usual_days"]):
		if paper.profile_field not in person_cols:
			continue
		answers = dict(frappe.db.sql(f"select name, `{paper.profile_field}` from `tabIndividual Profile` where ifnull(`{paper.profile_field}`, '') not in ('', 'Yes', 'Not Applicable')"))
		for p in people:
			ans = answers.get(p.name)
			if not ans or (paper.min_age and (p.age or 0) < paper.min_age) or (paper.max_age and (p.age or 0) > paper.max_age):
				continue
			if paper.gender and p.gender != paper.gender:
				continue
			reason = "Needs correction" if ans.startswith("Yes, but") else ("Does not have" if ans == "No" else ans)
			add(T_PAPER, f"paper|{paper.name}|{p.name}", f"{paper.name}: {p.member_name}", p.community_organiser, p.area_coordinator,
				reason, paper.usual_days or days[T_PAPER], batch, person=p.name, person_name=p.member_name, household=p.household,
				household_label=p.household_label, paper=paper.name, street=p.street, intervention_unit=p.intervention_unit, partner=p.implementing_org)

	# scheme cards
	hh_cols = {f.fieldname for f in frappe.get_meta("Household Profile").fields}
	for sc in frappe.get_all("Entitlement Scheme", {"active": 1, "raise_card": 1}, ["name", "applies_at", "min_age", "max_age", "gender", "marital_status", "needs_disability", "receiving_field", "allowed_days"]):
		d = sc.allowed_days or days[T_SCHEME]
		if sc.applies_at == "Household":
			field = sc.receiving_field if sc.receiving_field in hh_cols else None
			rows = frappe.db.sql(
				f"""select h.name, h.household_label, h.street, h.intervention_unit, h.partner_organization,
					{('h.`' + field + '`') if field else "''"} as receiving, s.community_organiser, s.area_coordinator
				from `tabHousehold Profile` h join `tabStreet` s on s.name = h.street
				where h.household_status = 'Occupied' and h.availability_for_survey = 'Going Ahead' and ifnull(s.community_organiser, '') != ''""",
				as_dict=True,
			)
			for h in rows:
				if (h.receiving or "") in ("Active", "Yes"):
					continue
				reason = {"Not applied": "Not yet applied", "Rejected": "Rejected earlier - check and apply again", "Applied": "Applied - follow up"}.get(h.receiving, "Status not known - check")
				add(T_SCHEME, f"scheme|{sc.name}|{h.name}", f"{sc.name}: {h.household_label}", h.community_organiser, h.area_coordinator, reason, d, batch,
					household=h.name, household_label=h.household_label, scheme=sc.name, street=h.street, intervention_unit=h.intervention_unit, partner=h.partner_organization)
		else:
			field = sc.receiving_field if sc.receiving_field in person_cols else None
			receiving = dict(frappe.db.sql(f"select name, `{field}` from `tabIndividual Profile` where `{field}` = 'Yes'")) if field else {}
			disabled = set(frappe.db.sql_list("select name from `tabIndividual Profile` where ifnull(disability_type, '') != ''")) if sc.needs_disability else None
			statuses = [s.strip() for s in (sc.marital_status or "").split(",") if s.strip()]
			for p in people:
				if (sc.min_age and (p.age or 0) < sc.min_age) or (sc.max_age and (p.age or 0) > sc.max_age):
					continue
				if (sc.gender and p.gender != sc.gender) or (statuses and p.marital_status not in statuses):
					continue
				if p.name in receiving or (disabled is not None and p.name not in disabled):
					continue
				add(T_SCHEME, f"scheme|{sc.name}|{p.name}", f"{sc.name}: {p.member_name}", p.community_organiser, p.area_coordinator,
					"Eligible as per the line list - check and apply", d, batch, person=p.name, person_name=p.member_name, household=p.household,
					household_label=p.household_label, scheme=sc.name, street=p.street, intervention_unit=p.intervention_unit, partner=p.implementing_org)

	# line listing + validation cards
	rows = frappe.db.sql(
		"""select h.name, h.household_label, h.street, h.intervention_unit, h.partner_organization, h.validation_status,
			s.community_organiser, s.area_coordinator
		from `tabHousehold Profile` h join `tabStreet` s on s.name = h.street
		where h.household_status = 'Occupied' and ifnull(s.community_organiser, '') != ''
			and ifnull(h.validation_status, '') in ('', 'Partially Completed', 'Revision Needed', 'Completed')""",
		as_dict=True,
	)
	for h in rows:
		common = dict(household=h.name, household_label=h.household_label, street=h.street, intervention_unit=h.intervention_unit, partner=h.partner_organization)
		if h.validation_status == "Completed":
			if h.area_coordinator:
				add(T_VALIDATE, f"validate|{h.name}", f"Validate: {h.household_label}", h.area_coordinator, None, "Line listing completed by the CO", days[T_VALIDATE], batch, **common)
		else:
			reason = "Revision asked by the AC" if h.validation_status == "Revision Needed" else "Line listing not completed"
			add(T_LINE, f"line|{h.name}", f"Line listing: {h.household_label}", h.community_organiser, h.area_coordinator, reason, days[T_LINE], batch, **common)

	_insert(cards)
	frappe.db.commit()
	return made


# --- evidence closes the card -----------------------------------------------------------------
def _close(names, outcome):
	if names:
		frappe.db.sql(
			"update `tabCockpit Card` set status = 'Done', outcome = %s, done_on = %s, done_by = %s, review_status = 'Accepted', modified = %s where name in %s",
			(outcome, now(), frappe.session.user, now(), tuple(names)),
		)


def person_updated(doc, method=None):
	"""Individual Profile saved: a paper card closes when its line list answer is now Yes."""
	if doc.doctype != city_doctype("Individual Profile") or not frappe.db.exists("DocType", "Cockpit Card"):
		return
	cards = frappe.get_all("Cockpit Card", {"person": doc.name, "card_type": T_PAPER, "status": ["in", OPEN]}, ["name", "paper"])
	if not cards:
		return
	fields = dict(frappe.get_all("Entitlement Paper", {"name": ["in", [c.paper for c in cards]]}, ["name", "profile_field"], as_list=True))
	_close([c.name for c in cards if doc.get(fields.get(c.paper) or "") == "Yes"], "Line list now says Yes")


def household_updated(doc, method=None):
	"""Household Profile saved: line listing / validation cards follow its Status."""
	if doc.doctype != city_doctype("Household Profile") or not frappe.db.exists("DocType", "Cockpit Card"):
		return
	status = doc.get("validation_status")
	if status in ("Completed", "Validated"):
		_close(frappe.get_all("Cockpit Card", {"household": doc.name, "card_type": T_LINE, "status": ["in", OPEN]}, pluck="name"), f"Household marked {status}")
	if status in ("Validated", "Revision Needed"):
		_close(frappe.get_all("Cockpit Card", {"household": doc.name, "card_type": T_VALIDATE, "status": ["in", OPEN]}, pluck="name"), f"Household marked {status}")


# --- API for the Cockpit page ----------------------------------------------------------------
@frappe.whitelist()
def get_cockpit(user=None):
	"""Everything the first screen needs: who I am here, the four numbers, cards by type, and (for a supervisor) the team."""
	kind, _value = _scope()
	if user and kind == "own" and user != frappe.session.user:
		frappe.throw(_("You can only open your own cockpit."), frappe.PermissionError)
	where, values = _where()
	if user:
		where += " and c.owner_user = %(view_user)s"
		values["view_user"] = user
	today = nowdate()
	total, done, pending, past_due, to_review = frappe.db.sql(
		f"""select count(*), ifnull(sum(c.status = 'Done'), 0), ifnull(sum(c.status in ('Open', 'In Progress', 'Sent back')), 0),
			ifnull(sum(c.status in ('Open', 'In Progress', 'Sent back') and c.due_date < %(today)s), 0),
			ifnull(sum(c.status = 'Done' and c.review_status = 'Pending'), 0)
		from `tabCockpit Card` c where {where} and c.status != 'Dropped'""",
		{**values, "today": today},
	)[0]
	by_type = frappe.db.sql(
		f"""select c.card_type, ifnull(c.paper, c.scheme) as subject, count(*) as total,
			sum(c.status in ('Open', 'In Progress', 'Sent back')) as pending, sum(c.status = 'Done') as done
		from `tabCockpit Card` c where {where} and c.status != 'Dropped' group by c.card_type, ifnull(c.paper, c.scheme)
		order by field(c.card_type, %(t1)s, %(t2)s, %(t3)s, %(t4)s), pending desc""",
		{**values, "t1": T_LINE, "t2": T_PAPER, "t3": T_SCHEME, "t4": T_VALIDATE},
		as_dict=True,
	)
	team = []
	if kind != "own" and not user:
		team = frappe.db.sql(
			f"""select c.owner_user as user, u.full_name, count(*) as total,
				sum(c.status in ('Open', 'In Progress', 'Sent back')) as pending, sum(c.status = 'Done') as done,
				sum(c.status in ('Open', 'In Progress', 'Sent back') and c.due_date < %(today)s) as past_due,
				sum(c.status = 'Done' and c.review_status = 'Pending') as to_review
			from `tabCockpit Card` c left join `tabUser` u on u.name = c.owner_user
			where {where} and c.status != 'Dropped' group by c.owner_user order by u.full_name""",
			{**values, "today": today},
			as_dict=True,
		)
	return {
		"role": {"all": "Programme team", "partner": "Area Coordinator / partner", "own": "Community Organiser"}[kind],
		"can_review": kind != "own",
		"viewing": user and frappe.db.get_value("User", user, "full_name"),
		"numbers": {"total": int(total), "done": int(done), "pending": int(pending), "past_due": int(past_due), "to_review": int(to_review)},
		"by_type": by_type,
		"team": team,
	}


@frappe.whitelist()
def get_households(card_type=None, subject=None, user=None, status="pending", start=0, page_length=30, search=None):
	"""Households that have cards (never one long list of people): one row per household with its cards counted."""
	where, values = _where()
	cond = [where, "c.status != 'Dropped'"]
	if status == "pending":
		cond.append("c.status in ('Open', 'In Progress', 'Sent back')")
	elif status == "review":
		cond.append("c.status = 'Done' and c.review_status = 'Pending'")
	elif status == "done":
		cond.append("c.status = 'Done'")
	if card_type:
		cond.append("c.card_type = %(card_type)s")
		values["card_type"] = card_type
	if subject:
		cond.append("ifnull(c.paper, c.scheme) = %(subject)s")
		values["subject"] = subject
	if user:
		cond.append("c.owner_user = %(view_user)s")
		values["view_user"] = user
	if search:
		cond.append("(c.household_label like %(search)s or c.person_name like %(search)s or c.street like %(search)s)")
		values["search"] = f"%{search}%"
	values.update(start=int(start), page_length=int(page_length), today=nowdate())
	rows = frappe.db.sql(
		f"""select c.household, max(c.household_label) as household_label, max(c.street) as street, count(*) as cards,
			min(c.due_date) as due_date, sum(c.due_date < %(today)s) as past_due,
			group_concat(distinct ifnull(c.paper, ifnull(c.scheme, c.card_type)) order by c.card_type separator ', ') as subjects
		from `tabCockpit Card` c where {' and '.join(cond)}
		group by c.household order by max(c.street), min(c.due_date), c.household limit %(start)s, %(page_length)s""",
		values,
		as_dict=True,
	)
	total = frappe.db.sql(f"select count(distinct c.household) from `tabCockpit Card` c where {' and '.join(cond)}", values)[0][0]
	return {"rows": rows, "total": total}


@frappe.whitelist()
def get_household_cards(household):
	"""One door: every card of one family, with the family's members."""
	where, values = _where()
	cards = frappe.db.sql(
		f"""select c.name, c.card_type, c.title, c.status, c.reason, c.due_date, c.person, c.person_name, c.paper, c.scheme,
			c.outcome, c.outcome_note, c.review_status, c.review_note, c.owner_user, c.done_on
		from `tabCockpit Card` c where {where} and c.household = %(household)s and c.status != 'Dropped'
		order by field(c.status, 'Sent back', 'In Progress', 'Open', 'Done'), c.card_type, c.person_name""",
		{**values, "household": household},
		as_dict=True,
	)
	if not cards:
		frappe.throw(_("No cards for this household."), frappe.PermissionError)
	hh = frappe.db.get_value("Household Profile", household, ["name", "household_label", "street", "intervention_unit", "member_count", "validation_status", "has_ration_card", "health_insurance_status"], as_dict=True)
	members = frappe.get_all("Individual Profile", {"household": household, "person_status": ["in", ["Active", None, ""]]}, ["name", "member_name", "age", "gender"], order_by="age desc", limit_page_length=30)
	return {"household": hh, "members": members, "cards": cards}


OUTCOMES = {
	T_PAPER: ["Received", "Applied - waiting", "Correction done", "Not needed", "Could not do - see note"],
	T_SCHEME: ["Applied", "Already receiving", "Not eligible", "Not willing", "Could not do - see note"],
	T_LINE: ["Line listing updated", "Could not meet - see note"],
	T_VALIDATE: ["Validated", "Sent for revision"],
}


@frappe.whitelist()
def get_outcomes():
	return OUTCOMES


@frappe.whitelist()
def card_action(name, action, outcome=None, note=None):
	"""start | done | accept | send_back - the card's owner does the first two, a supervisor the last two."""
	kind, _value = _scope()
	card = frappe.db.sql(f"select c.* from `tabCockpit Card` c where c.name = %(name)s and {_where()[0]}", {"name": name, **_where()[1]}, as_dict=True)
	if not card:
		frappe.throw(_("You can't open this card."), frappe.PermissionError)
	card, me, ts = card[0], frappe.session.user, now()
	if action in ("start", "done") and kind == "own" and card.owner_user != me:
		frappe.throw(_("This card is with someone else."), frappe.PermissionError)
	if action == "start":
		values = {"status": "In Progress"}
	elif action == "done":
		if not outcome:
			frappe.throw(_("Choose what happened."))
		values = {"status": "Done", "outcome": outcome, "outcome_note": note, "done_on": ts, "done_by": me, "review_status": "Pending"}
	elif action in ("accept", "send_back"):
		if kind == "own":
			frappe.throw(_("Only the Area Coordinator can review a card."), frappe.PermissionError)
		if action == "accept":
			values = {"review_status": "Accepted", "review_note": note, "reviewed_on": ts, "reviewer_user": me}
		else:
			if not note:
				frappe.throw(_("Say why you are sending it back."))
			values = {"status": "Sent back", "review_status": "Sent back", "review_note": note, "reviewed_on": ts, "reviewer_user": me}
	else:
		frappe.throw(_("Unknown action."))
	frappe.db.set_value("Cockpit Card", name, values)
	return {"name": name, **values}


@frappe.whitelist()
def get_story():
	"""The layers and what the data says, for the 'How it works' panel: every number is counted live."""
	where, values = _where()
	kind, partner = _scope()
	pf = "" if kind == "all" else " and partner_organization = %(p)s"
	pv = {"p": partner} if kind == "partner" else ({"p": frappe.db.get_value("Employee", {"user": frappe.session.user, "parenttype": "Partner Details"}, "parent")} if kind == "own" else {})
	def n(dt, extra="", field="partner_organization"):
		return frappe.db.sql(f"select count(*) from `tab{dt}` where 1=1 {pf.replace('partner_organization', field)} {extra}", pv)[0][0]
	layers = [
		{"label": "Partner organisations", "count": frappe.db.count("Partner Details") if kind == "all" else 1, "doctype": "Partner Details"},
		{"label": "Clusters", "count": frappe.db.sql(f"select count(distinct cluster) from `tabIntervention Unit` where 1=1 {pf}", pv)[0][0], "doctype": "Cluster"},
		{"label": "Settlements profiled", "count": n("Settlement"), "doctype": "Settlement"},
		{"label": "Intervention units", "count": n("Intervention Unit"), "doctype": "Intervention Unit"},
		{"label": "Streets mapped", "count": n("Street"), "doctype": "Street"},
		{"label": "Households listed", "count": n("Household Profile"), "doctype": "Household Profile"},
		{"label": "Occupied households", "count": n("Household Profile", "and household_status = 'Occupied'"), "doctype": "Household Profile"},
		{"label": "Individuals listed", "count": n("Individual Profile", "", "implementing_org"), "doctype": "Individual Profile"},
	]
	papers = frappe.get_all("Entitlement Paper", fields=["name", "profile_field", "raise_card", "applies_in_words", "min_age", "max_age"], order_by="sort_order asc")
	cols = {f.fieldname for f in frappe.get_meta("Individual Profile").fields}
	pfi = pf.replace("partner_organization", "implementing_org")
	for p in papers:
		p["have"] = p["missing"] = p["correction"] = None
		if p.profile_field in cols:
			age = (f" and age >= {int(p.min_age)}" if p.min_age else "") + (f" and age <= {int(p.max_age)}" if p.max_age else "")
			row = frappe.db.sql(
				f"""select sum(`{p.profile_field}` = 'Yes'), sum(`{p.profile_field}` = 'No'), sum(`{p.profile_field}` like 'Yes, but%%')
				from `tabIndividual Profile` where ifnull(person_status, 'Active') = 'Active' {age} {pfi}""", pv)[0]
			p["have"], p["missing"], p["correction"] = [int(x or 0) for x in row]
		p["cards"] = frappe.db.sql(f"select count(*) from `tabCockpit Card` c where {where} and c.paper = %(x)s and c.status != 'Dropped'", {**values, "x": p.name})[0][0]
	schemes = frappe.get_all("Entitlement Scheme", fields=["name", "applies_at", "active", "raise_card", "eligibility_in_words", "allowed_days"], order_by="active desc, name asc")
	for s in schemes:
		s["cards"] = frappe.db.sql(f"select count(*) from `tabCockpit Card` c where {where} and c.scheme = %(x)s and c.status != 'Dropped'", {**values, "x": s.name})[0][0]
		s["papers"] = frappe.get_all("Entitlement Scheme Paper", {"parent": s.name}, pluck="paper", order_by="idx asc")
	types = frappe.get_all("Cockpit Card Type", fields=["name", "family", "owner_role", "allowed_days", "how_it_appears", "how_it_closes"], order_by="creation asc")
	for t in types:
		t["cards"] = frappe.db.sql(f"select count(*) from `tabCockpit Card` c where {where} and c.card_type = %(x)s and c.status != 'Dropped'", {**values, "x": t.name})[0][0]
	return {"layers": layers, "papers": papers, "schemes": schemes, "card_types": types}
