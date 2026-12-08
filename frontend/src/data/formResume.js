// Where to carry on after a form has saved itself and been opened again (a new record opens as its saved record).
// Held in memory only: it is used once, by the form that opens next.
let pending = null;

export const setFormResume = (state) => {
	pending = state;
};

export const takeFormResume = () => {
	const state = pending;
	pending = null;
	return state;
};
