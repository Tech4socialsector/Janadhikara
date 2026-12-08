<template>
	<!-- Why the person could apply: the scheme's rules and the answers they were checked against, kept as they were when
  the application started (later changes to the profile or the scheme do not change this). -->
	<details class="rounded-xl border border-outline-gray-2 bg-surface-white dark:border-gray-800">
		<summary class="flex cursor-pointer items-center gap-2 px-4 py-3">
			<h2 class="flex-1 text-base font-semibold text-ink-gray-9">{{ t("Why eligible") }}</h2>
			<span
				v-if="snapshot"
				class="rounded-full px-2 py-0.5 text-xs font-medium"
				:class="BADGE[snapshot.eligibility] || BADGE['Not eligible']"
				>{{ t(snapshot.eligibility) }}</span
			>
		</summary>
		<div class="px-4 pb-4 text-sm text-ink-gray-7">
			<p v-if="!snapshot" class="text-ink-gray-6">
				{{ t("No rule results were kept for this application.") }}
			</p>
			<template v-else>
				<p v-if="checkedOn" class="mb-2 text-xs text-ink-gray-5">
					{{ t("Checked on") }} {{ checkedOn }}
				</p>
				<div v-for="g in snapshot.groups" :key="g.group" class="mb-2">
					<p
						v-if="snapshot.groups.length > 1"
						class="text-xs font-semibold text-ink-gray-5"
					>
						{{ t("Way") }} {{ g.group }}
					</p>
					<ul class="space-y-1">
						<li v-for="r in g.rows" :key="r.label" class="flex items-start gap-1.5">
							<FeatherIcon
								:name="RESULT_ICON[r.result]"
								class="mt-0.5 h-4 w-4 flex-shrink-0"
								:class="RESULT_TONE[r.result]"
							/>
							<span
								>{{ r.label
								}}<span v-if="r.actual" class="text-ink-gray-5">
									({{ t("answer") }}: {{ r.actual }})</span
								></span
							>
						</li>
					</ul>
				</div>
			</template>
		</div>
	</details>
</template>

<script setup>
import { computed } from "vue";
import { FeatherIcon } from "frappe-ui";
import { fullDatetime } from "@/utils/time";
import { t } from "@/utils/translate";

const props = defineProps({
	snapshot: { type: Object, default: null },
	checkedAt: { type: String, default: null },
});

const checkedOn = computed(() => (props.checkedAt ? fullDatetime(props.checkedAt) : ""));
const BADGE = {
	Eligible: "bg-surface-green-2 text-ink-green-3",
	"Needs info": "bg-surface-amber-2 text-ink-amber-3",
	"Not eligible": "bg-surface-gray-2 text-ink-gray-6",
};
const RESULT_ICON = { met: "check", unmet: "x", unknown: "help-circle" };
const RESULT_TONE = { met: "text-green-600", unmet: "text-red-500", unknown: "text-amber-500" };
</script>
