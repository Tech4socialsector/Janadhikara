<template>
	<!-- Where the application is: five steps in a row, the decision step showing Approved or Rejected once known.
  Narrow enough for a phone: dots and a short label, the current step's full name underneath. -->
	<div>
		<ol class="flex items-start" :aria-label="t('Application steps')">
			<li
				v-for="(step, i) in steps"
				:key="step.key"
				class="flex flex-1 flex-col items-center text-center"
				:aria-current="i === current ? 'step' : undefined"
			>
				<div class="flex w-full items-center">
					<span
						class="h-0.5 flex-1"
						:class="i === 0 ? 'invisible' : i <= current ? lineDone : lineTodo"
					/>
					<span
						class="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full text-xs font-semibold"
						:class="dotClass(i)"
					>
						<FeatherIcon
							v-if="i < current || (i === current && finished)"
							:name="rejected && i === current ? 'x' : 'check'"
							class="h-4 w-4"
						/>
						<span v-else>{{ i + 1 }}</span>
					</span>
					<span
						class="h-0.5 flex-1"
						:class="
							i === steps.length - 1
								? 'invisible'
								: i < current
								? lineDone
								: lineTodo
						"
					/>
				</div>
				<span
					class="mt-1 px-0.5 text-[11px] leading-tight"
					:class="i === current ? 'font-semibold text-ink-gray-9' : 'text-ink-gray-5'"
					>{{ t(step.short) }}</span
				>
			</li>
		</ol>
	</div>
</template>

<script setup>
import { computed } from "vue";
import { FeatherIcon } from "frappe-ui";
import { t } from "@/utils/translate";

const props = defineProps({ status: { type: String, required: true } });

const rejected = computed(() => props.status === "Rejected");
const finished = computed(() => ["Rejected", "Benefit received"].includes(props.status));
const steps = computed(() => [
	{ key: "Identified", short: "Identified" },
	{ key: "Documents ready", short: "Documents" },
	{ key: "Applied", short: "Applied" },
	{
		key: "decision",
		short: rejected.value
			? "Rejected"
			: props.status === "Approved" || props.status === "Benefit received"
			? "Approved"
			: "Decision",
	},
	{ key: "Benefit received", short: "Benefit" },
]);
const current = computed(() => {
	if (props.status === "Approved" || rejected.value) return 3;
	return Math.max(
		0,
		steps.value.findIndex((s) => s.key === props.status)
	);
});

const lineDone = "bg-gray-700 dark:bg-gray-300";
const lineTodo = "bg-surface-gray-3";
function dotClass(i) {
	if (i === current.value && rejected.value) return "bg-red-600 text-white";
	if (i < current.value || (i === current.value && finished.value))
		return "bg-gray-800 text-white dark:bg-gray-200 dark:text-gray-900";
	if (i === current.value)
		return "border-2 border-gray-800 bg-surface-white text-ink-gray-9 dark:border-gray-200";
	return "bg-surface-gray-2 text-ink-gray-5";
}
</script>
