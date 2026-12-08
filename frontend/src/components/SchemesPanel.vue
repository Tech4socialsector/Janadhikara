<template>
	<!-- The government schemes this person (or household) can apply for, worked out from their baseline answers. Shown only
  on the profile forms the scheme rules apply to, and only once there is at least one scheme. -->
	<div
		v-if="result?.applicable && schemes.length"
		class="mb-5 rounded-lg border border-outline-gray-2 px-3 py-3"
	>
		<div class="flex flex-wrap items-center gap-x-3 gap-y-1.5">
			<h3 class="text-sm font-medium text-ink-gray-8">{{ t("Schemes") }}</h3>
			<span
				class="rounded-full bg-surface-green-2 px-2 py-0.5 text-xs font-medium text-ink-green-3"
				>{{ count("Eligible") }} {{ t("eligible") }}</span
			>
			<span
				v-if="count('Needs info')"
				class="rounded-full bg-surface-amber-2 px-2 py-0.5 text-xs font-medium text-ink-amber-3"
				>{{ count("Needs info") }} {{ t("need more answers") }}</span
			>
			<Button
				class="ml-auto"
				variant="ghost"
				size="sm"
				icon-left="refresh-cw"
				:loading="rechecking"
				@click="recheck"
				>{{ t("Check again") }}</Button
			>
		</div>
		<p class="mt-1 text-xs text-ink-gray-5">
			{{
				t(
					"Worked out from the answers saved on this record. Save the form after changing an answer, then check again."
				)
			}}
		</p>

		<div v-for="section in sections" :key="section.key" class="mt-3">
			<button
				type="button"
				class="flex w-full items-center gap-1.5 text-left text-xs font-semibold uppercase tracking-wide text-ink-gray-5"
				@click="toggle(section.key)"
			>
				<FeatherIcon
					:name="open[section.key] ? 'chevron-down' : 'chevron-right'"
					class="h-3.5 w-3.5"
				/>
				{{ t(section.title) }} ({{ section.rows.length }})
			</button>
			<div v-if="open[section.key]" class="mt-1.5 space-y-1.5">
				<div
					v-for="s in section.rows"
					:key="s.name"
					class="rounded-md border border-outline-gray-1 px-3 py-2"
				>
					<div class="flex flex-wrap items-center gap-2">
						<FeatherIcon
							:name="icon(s)"
							class="h-4 w-4 flex-shrink-0"
							:class="tone(s)"
						/>
						<button
							type="button"
							class="min-w-0 flex-1 truncate text-left text-sm font-medium text-ink-gray-9"
							@click="toggle(s.name)"
						>
							{{ s.scheme_name }}
						</button>
						<span
							v-if="s.stage"
							class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs text-ink-gray-6"
							>{{ t(s.stage) }}</span
						>
						<Button
							v-if="s.application"
							size="sm"
							variant="subtle"
							@click="openApplication(s.application)"
							>{{ t("Open application") }}</Button
						>
						<Button
							v-else-if="result.can_apply && s.eligibility !== 'Not eligible'"
							size="sm"
							variant="solid"
							:loading="starting === s.name"
							@click="apply(s)"
							>{{ t("Apply") }}</Button
						>
					</div>
					<p v-if="s.benefit" class="mt-0.5 pl-6 text-sm text-ink-gray-6">
						{{ s.benefit }}
					</p>

					<div v-if="open[s.name]" class="mt-2 space-y-2 pl-6 text-sm text-ink-gray-7">
						<div v-if="s.eligibility === 'Needs info' && s.missing">
							<p class="font-medium text-ink-amber-3">
								{{ t("Ask the family to find out:") }}
							</p>
							<ul class="list-disc pl-5">
								<li v-for="m in s.missing.split('\n')" :key="m">{{ m }}</li>
							</ul>
						</div>
						<div v-for="g in s.details" :key="g.group">
							<p
								v-if="s.details.length > 1"
								class="text-xs font-semibold text-ink-gray-5"
							>
								{{ t("Way") }} {{ g.group }}
							</p>
							<ul>
								<li
									v-for="r in g.rows"
									:key="r.label"
									class="flex items-start gap-1.5"
								>
									<FeatherIcon
										:name="
											r.result === 'met'
												? 'check'
												: r.result === 'unmet'
												? 'x'
												: 'help-circle'
										"
										class="mt-0.5 h-3.5 w-3.5 flex-shrink-0"
										:class="
											r.result === 'met'
												? 'text-green-600'
												: r.result === 'unmet'
												? 'text-red-500'
												: 'text-amber-500'
										"
									/>
									<span
										>{{ r.label
										}}<span v-if="r.actual" class="text-ink-gray-5">
											({{ t("now") }}: {{ r.actual }})</span
										></span
									>
								</li>
							</ul>
						</div>
						<div v-if="s.documents?.length">
							<p class="font-medium">{{ t("Documents needed") }}</p>
							<ul class="list-disc pl-5">
								<li v-for="d in s.documents" :key="d.document_name">
									{{ d.document_name
									}}<span v-if="!d.mandatory" class="text-ink-gray-5">
										({{ t("if available") }})</span
									><span v-if="d.note" class="text-ink-gray-5">
										- {{ d.note }}</span
									>
								</li>
							</ul>
						</div>
						<p v-if="s.how_to_apply">{{ s.how_to_apply }}</p>
						<a
							v-if="s.scheme_link"
							:href="s.scheme_link"
							target="_blank"
							rel="noopener"
							class="text-ink-blue-3 underline"
							>{{ t("Official page") }}</a
						>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { Button, FeatherIcon, createResource, toast } from "frappe-ui";
import { findModuleByDoctype } from "@/data/modules";
import { t } from "@/utils/translate";

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
});
const router = useRouter();

const schemesResource = createResource({
	url: "janadhikara.entitlements.api.get_schemes",
	auto: false,
});
const recheckResource = createResource({
	url: "janadhikara.entitlements.api.recheck",
	auto: false,
});
const startResource = createResource({
	url: "janadhikara.entitlements.api.start_application",
	auto: false,
});

const result = ref(null);
const rechecking = ref(false);
const starting = ref("");
const open = reactive({ eligible: true, needs: true, progress: true, not: false });

async function load() {
	result.value = await schemesResource.fetch({ doctype: props.doctype, name: props.name });
}
watch(() => [props.doctype, props.name], load, { immediate: true });

const schemes = computed(() => result.value?.schemes || []);
const count = (e) => schemes.value.filter((s) => s.eligibility === e).length;
const sections = computed(() => {
	const inProgress = (s) => !!s.stage;
	return [
		{
			key: "eligible",
			title: "Can apply",
			rows: schemes.value.filter((s) => s.eligibility === "Eligible" && !inProgress(s)),
		},
		{
			key: "needs",
			title: "Needs more answers",
			rows: schemes.value.filter((s) => s.eligibility === "Needs info" && !inProgress(s)),
		},
		{ key: "progress", title: "Applications", rows: schemes.value.filter(inProgress) },
		{
			key: "not",
			title: "Not eligible",
			rows: schemes.value.filter((s) => s.eligibility === "Not eligible" && !inProgress(s)),
		},
	].filter((s) => s.rows.length);
});
const toggle = (key) => (open[key] = !open[key]);
const icon = (s) =>
	s.stage
		? "file-text"
		: s.eligibility === "Eligible"
		? "check-circle"
		: s.eligibility === "Needs info"
		? "help-circle"
		: "x-circle";
const tone = (s) =>
	s.stage
		? "text-blue-600"
		: s.eligibility === "Eligible"
		? "text-green-600"
		: s.eligibility === "Needs info"
		? "text-amber-500"
		: "text-ink-gray-4";

async function recheck() {
	rechecking.value = true;
	try {
		result.value = await recheckResource.fetch({ doctype: props.doctype, name: props.name });
	} catch (e) {
		toast.error(e?.messages?.[0] || t("Could not check the schemes."));
	} finally {
		rechecking.value = false;
	}
}

function openApplication(name) {
	const mod = findModuleByDoctype("Entitlement Application");
	if (mod?.route)
		router.push({ name: "DoctypeForm", params: { doctypeRoute: mod.route, name } });
}
async function apply(s) {
	starting.value = s.name;
	try {
		const name = await startResource.fetch({ match: s.name });
		openApplication(name);
		await load();
	} catch (e) {
		toast.error(e?.messages?.[0] || t("Could not start the application."));
	} finally {
		starting.value = "";
	}
}
</script>
