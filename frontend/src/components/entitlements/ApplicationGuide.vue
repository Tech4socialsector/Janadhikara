<template>
	<!-- Top of the Entitlement Application form: where the application is, what the next step needs (read live from
  the form, so it updates as documents are ticked), and why the person could apply. The server checks the same rules on
  save (janadhikara/entitlements/stages.py); this only tells the worker in advance. -->
	<div class="mb-5 space-y-3">
		<div class="rounded-lg border border-outline-gray-2 px-2 py-3 dark:border-gray-800">
			<StageStepper :status="savedStatus" />
		</div>

		<div
			v-if="hint"
			class="flex items-start gap-2 rounded-lg px-3 py-2.5 text-sm"
			:class="TONE[hint.tone]"
			role="status"
		>
			<FeatherIcon :name="ICON[hint.tone]" class="mt-0.5 h-4 w-4 flex-shrink-0" />
			<div class="min-w-0">
				<p class="font-medium">{{ hint.title }}</p>
				<ul v-if="hint.needs.length" class="mt-1 list-disc pl-4">
					<li v-for="n in hint.needs" :key="n">{{ n }}</li>
				</ul>
			</div>
		</div>

		<EligibilityReasons
			:snapshot="snapshot"
			:checked-at="values.eligibility_checked_on || null"
		/>
	</div>
</template>

<script setup>
import { computed } from "vue";
import { FeatherIcon } from "frappe-ui";
import StageStepper from "@/components/entitlements/StageStepper.vue";
import EligibilityReasons from "@/components/entitlements/EligibilityReasons.vue";
import { t } from "@/utils/translate";

const props = defineProps({
	values: { type: Object, required: true },
	savedStatus: { type: String, default: "Identified" },
});

// keep in step with stages.py
const NEXT = {
	Identified: ["Documents ready"],
	"Documents ready": ["Applied"],
	Applied: ["Approved", "Rejected"],
	Approved: ["Benefit received"],
	Rejected: [],
	"Benefit received": [],
};
const TONE = {
	done: "bg-surface-green-2 text-ink-green-3",
	ready: "bg-surface-blue-1 text-ink-blue-3",
	todo: "bg-surface-amber-1 text-ink-amber-3",
	blocked: "bg-surface-red-1 text-ink-red-4",
};
const ICON = {
	done: "check-circle",
	ready: "arrow-right-circle",
	todo: "alert-circle",
	blocked: "slash",
};

const snapshot = computed(() => {
	const raw = props.values.eligibility_snapshot;
	if (!raw) return null;
	try {
		return typeof raw === "string" ? JSON.parse(raw) : raw;
	} catch {
		return null;
	}
});

function needsFor(stage) {
	const v = props.values;
	if (stage === "Documents ready")
		return (v.documents || [])
			.filter((d) => d.mandatory && d.status !== "Collected")
			.map((d) => `${t("Set to Collected")}: ${d.document_name}`);
	if (stage === "Applied" && !(v.reference_no || "").trim())
		return [t("Enter the Reference no.")];
	if (stage === "Rejected" && !(v.rejection_reason || "").trim())
		return [t("Enter the Reason for rejection")];
	return [];
}

const hint = computed(() => {
	const saved = props.savedStatus;
	const chosen = props.values.status;
	if (chosen && chosen !== saved) {
		if (!NEXT[saved]?.includes(chosen)) {
			return {
				tone: "blocked",
				title: t(
					"{0} cannot follow {1}. Only a coordinator can move an application back or skip a step."
				)
					.replace("{0}", t(chosen))
					.replace("{1}", t(saved)),
				needs: [],
			};
		}
		const needs = needsFor(chosen);
		return needs.length
			? { tone: "todo", title: t("Before {0}:").replace("{0}", t(chosen)), needs }
			: {
					tone: "ready",
					title: t("Save to move the application to {0}.").replace("{0}", t(chosen)),
					needs: [],
			  };
	}
	const next = NEXT[saved] || [];
	if (!next.length)
		return {
			tone: "done",
			title:
				saved === "Rejected"
					? t("The application was rejected.")
					: t("The benefit has been received."),
			needs: [],
		};
	// documents are ticked before the status changes; the reference and the reason have their boxes only once it has
	const missingDocs = next[0] === "Documents ready" ? needsFor("Documents ready") : [];
	if (missingDocs.length)
		return {
			tone: "todo",
			title: t("Next step: {0}. Still needed:").replace("{0}", t(next[0])),
			needs: missingDocs,
		};
	const title = t("Next: set Status to {0} and save.").replace(
		"{0}",
		next.map((s) => t(s)).join(` ${t("or")} `)
	);
	const extra = next.includes("Applied")
		? [t("Fill in the Reference no. that appears.")]
		: next.includes("Rejected")
		? [t("For Rejected, also give the reason.")]
		: [];
	return { tone: "ready", title, needs: extra };
});
</script>
