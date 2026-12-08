from janadhikara.patna import PATNA_RECORDS

app_name = "janadhikara"
app_title = "Janadhikara"
app_publisher = "tech4socialsector@azimpremjifoundation.org"
app_description = "Community Health Worker Application"
app_email = "tech4socialsector@azimpremjifoundation.org"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
add_to_apps_screen = [
	{
		"name": "janadhikara",
		"logo": "/assets/janadhikara/default-logo.png",
		"title": "Janadhikara",
		"route": "/janadhikara",
	}
]

# Fixtures
# ---------
# The sidebar modules (and their items) travel with the app, so a new site gets them on install.
# Reference data every site needs. A fresh install skips one-off patches, so what they seeded is exported here and
# loaded on install and on every migrate (so these lists are changed in the app, not on a site).
fixtures = [
	{"dt": "Assam District"},
	{"dt": "Welfare Board"},
	{"dt": "Relationship Type"},
	{"dt": "Cooking Fuel"},
	{"dt": "Field Function Mapping"},
	# Hyderabad's municipal areas: loaded on every site, but only the Hyderabad site shows them (see city_packs/).
	{"dt": "HYD Municipal Corporation"},
	{"dt": "HYD Municipal Zone"},
	{"dt": "HYD Municipal Circle"},
	{"dt": "HYD Municipal Ward"},
	# Telugu text of the Hyderabad forms (from the sheets). Only the Telugu rows of this app are exported; Hindi/Assamese stay in translation_data/.
	{"dt": "Translation", "filters": [["language", "=", "te"], ["context", "like", "janadhikara:%"]]},
]

# Validation Status options are role-restricted (see masters/doctype/validation_status).
permission_query_conditions = {
	"Support Ticket": "janadhikara.helpdesk.ticket_conditions",
	"Support Ticket Reply": "janadhikara.helpdesk.reply_conditions",
	"Validation Status": "janadhikara.masters.doctype.validation_status.validation_status.get_permission_query_conditions",
	"Partner Details": "janadhikara.security.partner_conditions",
	"Household Profile": "janadhikara.security.household_conditions",
	"Settlement": "janadhikara.security.settlement_conditions",
	"HYD Settlement Profile": "janadhikara.security.settlement_profile_conditions",
	"HYD Household Profile": "janadhikara.security.hyd_household_conditions",
	"HYD Individual Profile": "janadhikara.security.hyd_individual_conditions",
	"Individual Profile": "janadhikara.security.individual_conditions",
	**{doctype: "janadhikara.security.city_record_conditions" for doctype in PATNA_RECORDS},
}
has_permission = {
	"Support Ticket": "janadhikara.helpdesk.ticket_has_permission",
	"Support Ticket Reply": "janadhikara.helpdesk.reply_has_permission",
	"Validation Status": "janadhikara.masters.doctype.validation_status.validation_status.has_permission",
	"Partner Details": "janadhikara.security.partner_has_permission",
	"Household Profile": "janadhikara.security.household_has_permission",
	"Settlement": "janadhikara.security.settlement_has_permission",
	"HYD Settlement Profile": "janadhikara.security.settlement_profile_has_permission",
	"HYD Household Profile": "janadhikara.security.hyd_household_has_permission",
	"HYD Individual Profile": "janadhikara.security.hyd_individual_has_permission",
	"Individual Profile": "janadhikara.security.individual_has_permission",
	**{doctype: "janadhikara.security.city_record_has_permission" for doctype in PATNA_RECORDS},
}

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/janadhikara/css/janadhikara_desk.css"
# app_include_js = "/assets/janadhikara/js/janadhikara.js"

# include js, css files in header of web template
# web_include_css = "/assets/janadhikara/css/janadhikara.css"
# web_include_js = "/assets/janadhikara/js/janadhikara.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "janadhikara/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "janadhikara/public/icons.svg"

# Website Route Rules
# --------------------
# Client-side routes for the Janadhikara Vue app (frontend/) all render the
# same www/janadhikara.html shell; vue-router then handles the sub-path in
# the browser.

website_route_rules = [
	{"from_route": "/janadhikara/<path:app_path>", "to_route": "janadhikara"},
]

# Serves the built service worker (and its workbox chunk) at
# /janadhikara/sw.js instead of their real build location under
# /assets/janadhikara/frontend/ - a service worker can only control paths
# at-or-below wherever it's served from, so it has to live at the app's own
# route for `scope: '/janadhikara/'` registration to be accepted by the
# browser. Runs before website_route_rules is even consulted, so it isn't
# shadowed by the catch-all above.
page_renderer = ["janadhikara.website.sw_renderer.ServiceWorkerRenderer"]

# Home Pages
# ----------

# application home page (will override Website Settings)
# Lands logged-in users on the Vue app instead of the Frappe desk - the Vue
# router's own beforeEach guard then sends '/' to '/home' from there.
home_page = "janadhikara"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "janadhikara.utils.jinja_methods",
# 	"filters": "janadhikara.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "janadhikara.install.before_install"
after_install = "janadhikara.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "janadhikara.uninstall.before_uninstall"
# after_uninstall = "janadhikara.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "janadhikara.utils.before_app_install"
# after_app_install = "janadhikara.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "janadhikara.utils.before_app_uninstall"
# after_app_uninstall = "janadhikara.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "janadhikara.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "janadhikara.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# Scheduled Tasks
# ---------------

# Testing
# -------

# before_tests = "janadhikara.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "janadhikara.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "janadhikara.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "janadhikara.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["janadhikara.utils.before_request"]
# after_request = ["janadhikara.utils.after_request"]

# Job Events
# ----------
# before_job = ["janadhikara.utils.before_job"]
# after_job = ["janadhikara.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"janadhikara.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

# AI Data Policy
# ------------------
# Every doctype of this app gets a (disabled) AI Data Policy so the AI assistant
# can't see it until someone has reviewed it - see janadhikara/ai/policy.py.
after_request = ["janadhikara.security.add_security_headers"]
before_migrate = ["janadhikara.app_modules.refresh_module_map", "janadhikara.helpdesk.ensure_roles"]
after_migrate = [
	"janadhikara.helpdesk.ensure_roles",
	"janadhikara.ai.policy.ensure_policies",
	"janadhikara.menu.ensure_module_groups",
	"janadhikara.menu.ensure_master_sidebar",
	"janadhikara.menu.dedupe_items",
	"janadhikara.statuses.ensure_statuses",
	"janadhikara.required_fields.seed_required_fields",
	"janadhikara.todo_setup.ensure_todo_setup",
	"janadhikara.translations.import_translations",
	"janadhikara.city_pack.sync_city_packs",
]
doc_events = {
	"Property Setter": {
		"after_insert": "janadhikara.customization_log.property_setter_created",
		"on_update": "janadhikara.customization_log.property_setter_changed",
		"on_trash": "janadhikara.customization_log.property_setter_removed",
	},
	"Custom Field": {
		"after_insert": "janadhikara.customization_log.custom_field_created",
		"on_update": "janadhikara.customization_log.custom_field_changed",
		"on_trash": "janadhikara.customization_log.custom_field_deleted",
	},
	"*": {
		"before_validate": [
			"janadhikara.validation.resolve_default_tokens",
			"janadhikara.photo_names.save_photos_from_device",
		],
		"validate": ["janadhikara.questions.validate_answers", "janadhikara.validation.validate_doc"],
	},
	"DocType": {"after_insert": "janadhikara.ai.policy.on_doctype_created"},
	"Error Log": {"before_insert": "janadhikara.security.scrub_error_log"},
	"Household Profile": {
		"on_update": [
			"janadhikara.worklist.household_updated",
			"janadhikara.entitlements.engine.profile_saved",
		],
		"on_trash": "janadhikara.entitlements.engine.profile_deleted",
	},
	"HYD Household Profile": {
		"on_update": [
			"janadhikara.worklist.household_updated",
			"janadhikara.entitlements.engine.profile_saved",
		],
		"on_trash": "janadhikara.entitlements.engine.profile_deleted",
	},
	"Individual Profile": {
		"on_update": "janadhikara.entitlements.engine.profile_saved",
		"on_trash": "janadhikara.entitlements.engine.profile_deleted",
	},
	"HYD Individual Profile": {
		"on_update": "janadhikara.entitlements.engine.profile_saved",
		"on_trash": "janadhikara.entitlements.engine.profile_deleted",
	},
	"PTN Household Detail": {"on_update": "janadhikara.worklist.household_updated"},
	"Notification Log": {"after_insert": "janadhikara.push.notification_created"},
	"Announcement": {"on_update": "janadhikara.announcements.announcement_saved"},
	"ToDo": {
		"before_validate": "janadhikara.worklist.ensure_task_title",
		"after_insert": "janadhikara.worklist.notify_new_task",
		"on_update": "janadhikara.worklist.todo_changed",
		"on_trash": "janadhikara.worklist.todo_deleted",
	},
}

# Scheduled Jobs
# ---------------
scheduler_events = {
	"daily": [
		"janadhikara.worklist.nudge_stale_households",
		"janadhikara.announcements.notify_started_announcements",
		"janadhikara.drafts.clear_old_drafts",
		"janadhikara.entitlements.engine.nightly",
	],
}
