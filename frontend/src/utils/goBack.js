// Leaving a page the way the phone's Back button does: one step back through the app's own history. A page opened
// directly (a link, a push alert, a fresh start of the installed app) has no step to go back to, so it is replaced by
// `fallback` instead. Never push the page we came from: that adds a new entry, and the phone's Back button then
// returns to the page just left (the form after Back, the deleted record after Delete).
export function goBack(router, fallback = { name: "Home" }) {
	if (window.history.state?.back) router.back();
	else router.replace(fallback);
}
