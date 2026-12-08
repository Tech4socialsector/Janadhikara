// Settlement Profile: like Settlement, the ORW and the partner organisation of the signed-in worker are filled in
// on a new record. (Settlement's housing totals are Guwahati's questions and do not apply here.)
export { onLoad } from "./settlement";

// Switched on for this doctype (read by DoctypeForm.vue):
//  - autoSave: the answers are saved as they are entered, without pressing Save; what can't be saved yet (a mandatory
//    answer missing, no network) is kept as a draft and put back when the form is opened again.
//  - sectionSave: every section ends with "Save and continue to the next section", and Submit lists the unanswered
//    questions first.
export const autoSave = true;
export const sectionSave = true;
