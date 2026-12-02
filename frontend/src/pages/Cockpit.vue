<template>
  <AppLayout>
    <PageHeader>
      <template #title>
        <h1 class="text-lg font-semibold text-ink-gray-9 sm:text-xl">{{ t('My Cockpit') }}</h1>
        <p class="mt-0.5 text-xs text-ink-gray-5">
          {{ data?.role }}
          <template v-if="data?.viewing">
            · {{ t('Looking at') }} <b>{{ data.viewing }}</b>
            <button class="ml-1 underline" @click="viewUser = ''">{{ t('back to the team') }}</button>
          </template>
        </p>
      </template>
      <template #actions>
        <TabButtons v-model="tab" :buttons="tabButtons" />
      </template>
    </PageHeader>

    <ErrorMessage v-if="cockpit.error" :message="cockpit.error.messages?.[0] || cockpit.error.message" />

    <!-- ============ CARDS ============ -->
    <template v-if="tab === 'cards'">
      <div v-if="cockpit.loading && !data" class="space-y-2"><Skeleton v-for="i in 3" :key="i" height="4.5rem" /></div>
      <template v-else-if="data">
        <!-- the few plain numbers: Total = Done + Pending; Past due is inside Pending -->
        <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <button v-for="n in numbers" :key="n.key" class="rounded-xl border p-3 text-left dark:border-gray-800" :class="n.pick && status === n.status ? 'ring-2 ring-[var(--app-accent)]' : ''" @click="n.status && setStatus(n.status)">
            <div class="text-xs text-ink-gray-5">{{ t(n.label) }}</div>
            <div class="mt-1 text-2xl font-semibold" :class="n.tone">{{ fmt(n.value) }}</div>
            <div class="text-[11px] text-ink-gray-5">{{ t(n.hint) }}</div>
          </button>
        </div>
        <p v-if="data.can_review && data.numbers.to_review" class="mt-2 text-sm">
          <button class="rounded-lg bg-amber-50 px-3 py-1.5 text-amber-800 dark:bg-amber-900/30 dark:text-amber-200" @click="setStatus('review')">
            {{ fmt(data.numbers.to_review) }} {{ t('cards done by the COs are waiting for your review') }} →
          </button>
        </p>

        <!-- the team, for an Area Coordinator / programme team -->
        <section v-if="data.team.length" class="mt-5">
          <h2 class="mb-2 text-sm font-semibold text-ink-gray-8">{{ t('Team') }}</h2>
          <div class="overflow-x-auto rounded-xl border dark:border-gray-800">
            <table class="w-full text-sm">
              <thead class="bg-surface-gray-1 text-left text-xs text-ink-gray-5">
                <tr><th class="px-3 py-2">{{ t('Community Organiser') }}</th><th class="px-3 py-2 text-right">{{ t('Total') }}</th><th class="px-3 py-2 text-right">{{ t('Done') }}</th><th class="px-3 py-2 text-right">{{ t('Pending') }}</th><th class="px-3 py-2 text-right">{{ t('Past due') }}</th><th class="px-3 py-2 text-right">{{ t('To review') }}</th></tr>
              </thead>
              <tbody>
                <tr v-for="m in data.team" :key="m.user" class="cursor-pointer border-t hover:bg-surface-gray-1 dark:border-gray-800" @click="viewUser = m.user">
                  <td class="px-3 py-2 font-medium text-ink-gray-8">{{ m.full_name || m.user }}</td>
                  <td class="px-3 py-2 text-right">{{ fmt(m.total) }}</td><td class="px-3 py-2 text-right">{{ fmt(m.done) }}</td>
                  <td class="px-3 py-2 text-right">{{ fmt(m.pending) }}</td><td class="px-3 py-2 text-right" :class="m.past_due > 0 ? 'text-red-600' : ''">{{ fmt(m.past_due) }}</td>
                  <td class="px-3 py-2 text-right">{{ fmt(m.to_review) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- what the cards are about -->
        <section class="mt-5">
          <h2 class="mb-2 text-sm font-semibold text-ink-gray-8">{{ t('Cards by work') }}</h2>
          <div class="flex flex-wrap gap-2">
            <button class="rounded-full border px-3 py-1.5 text-sm dark:border-gray-700" :class="!pick ? chipOn : ''" @click="pick = null">{{ t('All') }}</button>
            <button v-for="r in data.by_type" :key="r.card_type + r.subject" class="rounded-full border px-3 py-1.5 text-sm dark:border-gray-700" :class="isPicked(r) ? chipOn : ''" @click="pick = r">
              {{ r.subject || r.card_type }} <span class="ml-1 font-semibold">{{ fmt(r.pending) }}</span>
              <span v-if="r.subject" class="ml-1 text-[11px] opacity-70">{{ r.card_type === 'Paper follow-up' ? t('paper') : t('scheme') }}</span>
            </button>
          </div>
        </section>

        <!-- households (one door per family, never one long list of people) -->
        <section class="mt-5">
          <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-sm font-semibold text-ink-gray-8">{{ statusTitle }} · {{ fmt(list.total) }} {{ t('households') }}</h2>
            <TextInput v-model="search" type="text" :placeholder="t('Search name or street')" class="w-full sm:w-64">
              <template #prefix><FeatherIcon name="search" class="h-4 w-4 text-ink-gray-5" /></template>
            </TextInput>
          </div>
          <div v-if="list.loading && !list.rows.length" class="space-y-2"><Skeleton v-for="i in 4" :key="i" height="3.5rem" /></div>
          <div v-else-if="!list.rows.length" class="rounded-xl border border-dashed py-10 text-center text-sm text-ink-gray-5 dark:border-gray-700">{{ t('No cards here.') }}</div>
          <div v-else class="space-y-2">
            <button v-for="h in list.rows" :key="h.household" class="flex w-full items-center justify-between gap-3 rounded-xl border bg-white p-3 text-left hover:bg-surface-gray-1 dark:border-gray-800 dark:bg-gray-900" @click="openHousehold(h.household)">
              <div class="min-w-0">
                <div class="truncate font-medium text-ink-gray-9">{{ h.household_label || h.household }}</div>
                <div class="truncate text-xs text-ink-gray-5">{{ h.street }} · {{ h.subjects }}</div>
              </div>
              <div class="flex flex-shrink-0 flex-col items-end">
                <span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-xs font-semibold">{{ h.cards }} {{ h.cards == 1 ? t('card') : t('cards') }}</span>
                <span class="mt-1 text-[11px]" :class="h.past_due > 0 ? 'text-red-600' : 'text-ink-gray-5'">{{ h.past_due > 0 ? t('Past due') : t('Due by') + ' ' + day(h.due_date) }}</span>
              </div>
            </button>
            <Button v-if="list.rows.length < list.total" class="w-full" :loading="list.loading" @click="loadMore">{{ t('Show more') }}</Button>
          </div>
        </section>
      </template>
    </template>

    <!-- ============ HOW IT WORKS ============ -->
    <template v-else>
      <div v-if="story.loading && !story.data" class="space-y-2"><Skeleton v-for="i in 4" :key="i" height="4rem" /></div>
      <div v-else-if="story.data" class="space-y-6">
        <section>
          <h2 class="text-sm font-semibold text-ink-gray-8">1. {{ t('The layers, from partner to person') }}</h2>
          <p class="mb-2 text-xs text-ink-gray-5">{{ t('Each layer sits inside the one before it. Tap a layer to open its list.') }}</p>
          <div class="flex flex-wrap items-stretch gap-2">
            <template v-for="(l, i) in story.data.layers" :key="l.label">
              <button class="min-w-[8.5rem] flex-1 rounded-xl border p-3 text-left hover:bg-surface-gray-1 dark:border-gray-800" @click="openList(l.doctype)">
                <div class="text-xl font-semibold text-ink-gray-9">{{ fmt(l.count) }}</div>
                <div class="text-xs text-ink-gray-5">{{ t(l.label) }}</div>
              </button>
              <span v-if="i < story.data.layers.length - 1" class="hidden items-center text-ink-gray-4 lg:flex">→</span>
            </template>
          </div>
        </section>

        <section>
          <h2 class="text-sm font-semibold text-ink-gray-8">2. {{ t('Papers: what the line list says') }}</h2>
          <p class="mb-2 text-xs text-ink-gray-5">{{ t('Counted from the line list answers of active persons in the age range. A paper switched on for cards raises one card for every person who does not have it or needs a correction.') }}</p>
          <div class="overflow-x-auto rounded-xl border dark:border-gray-800">
            <table class="w-full text-sm">
              <thead class="bg-surface-gray-1 text-left text-xs text-ink-gray-5"><tr><th class="px-3 py-2">{{ t('Paper') }}</th><th class="px-3 py-2">{{ t('Who needs it') }}</th><th class="px-3 py-2 text-right">{{ t('Have') }}</th><th class="px-3 py-2 text-right">{{ t('Do not have') }}</th><th class="px-3 py-2 text-right">{{ t('Need correction') }}</th><th class="px-3 py-2 text-right">{{ t('Cards raised') }}</th></tr></thead>
              <tbody>
                <tr v-for="p in story.data.papers" :key="p.name" class="border-t dark:border-gray-800">
                  <td class="px-3 py-2 font-medium text-ink-gray-8">{{ p.name }}</td><td class="px-3 py-2 text-xs text-ink-gray-6">{{ p.applies_in_words }}</td>
                  <td class="px-3 py-2 text-right">{{ fmt(p.have) }}</td><td class="px-3 py-2 text-right">{{ fmt(p.missing) }}</td><td class="px-3 py-2 text-right">{{ fmt(p.correction) }}</td>
                  <td class="px-3 py-2 text-right"><span v-if="p.raise_card" class="font-semibold text-ink-gray-9">{{ fmt(p.cards) }}</span><span v-else class="text-xs text-ink-gray-5">{{ t('cards off') }}</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section>
          <h2 class="text-sm font-semibold text-ink-gray-8">3. {{ t('Schemes: who is eligible') }}</h2>
          <div class="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <div v-for="s in story.data.schemes" :key="s.name" class="rounded-xl border p-3 dark:border-gray-800" :class="s.active ? '' : 'opacity-60'">
              <div class="flex items-center justify-between gap-2"><div class="font-medium text-ink-gray-9">{{ s.name }}</div><span class="rounded-full bg-surface-gray-2 px-2 py-0.5 text-[11px]">{{ s.active ? t(s.applies_at) : t('Not active') }}</span></div>
              <p class="mt-1 text-xs text-ink-gray-6">{{ s.eligibility_in_words }}</p>
              <p v-if="s.papers.length" class="mt-1 text-xs text-ink-gray-5">{{ t('Papers') }}: {{ s.papers.join(', ') }}</p>
              <p v-if="s.active" class="mt-2 text-sm"><b>{{ fmt(s.cards) }}</b> {{ t('cards raised') }} · {{ t('allowed days') }} {{ s.allowed_days }}</p>
            </div>
          </div>
        </section>

        <section>
          <h2 class="text-sm font-semibold text-ink-gray-8">4. {{ t('Cards: how they appear and how they close') }}</h2>
          <div class="mt-2 grid gap-2 sm:grid-cols-2">
            <div v-for="c in story.data.card_types" :key="c.name" class="rounded-xl border p-3 dark:border-gray-800">
              <div class="flex items-center justify-between gap-2"><div class="font-medium text-ink-gray-9">{{ c.name }}</div><span class="text-sm font-semibold">{{ fmt(c.cards) }}</span></div>
              <p class="text-xs text-ink-gray-5">{{ t('Goes to') }}: {{ c.owner_role }} · {{ t('allowed days') }} {{ c.allowed_days }}</p>
              <p class="mt-2 text-xs text-ink-gray-7"><b>{{ t('Appears') }}:</b> {{ c.how_it_appears }}</p>
              <p class="mt-1 text-xs text-ink-gray-7"><b>{{ t('Closes') }}:</b> {{ c.how_it_closes }}</p>
            </div>
          </div>
        </section>
      </div>
    </template>

    <!-- ============ ONE HOUSEHOLD, ALL ITS CARDS ============ -->
    <Dialog v-model="showHousehold" :options="{ title: hh.data?.household?.household_label || t('Household'), size: 'xl' }">
      <template #body-content>
        <div v-if="hh.loading && !hh.data" class="space-y-2"><Skeleton v-for="i in 3" :key="i" height="3rem" /></div>
        <div v-else-if="hh.data" class="space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-gray-6">
            <span>{{ hh.data.household.street }} · {{ hh.data.household.intervention_unit }} · {{ hh.data.members.length }} {{ t('members') }}</span>
            <Button size="sm" icon-left="external-link" @click="openProfile('Household Profile', hh.data.household.name)">{{ t('Open the household profile') }}</Button>
          </div>
          <div v-for="c in hh.data.cards" :key="c.name" class="rounded-xl border p-3 dark:border-gray-800">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="font-medium text-ink-gray-9">{{ c.paper || c.scheme || c.card_type }}<span v-if="c.person_name" class="font-normal text-ink-gray-6"> · {{ c.person_name }}</span></div>
                <div class="text-xs text-ink-gray-5">{{ c.card_type }} · {{ c.reason }} · {{ t('Due by') }} {{ day(c.due_date) }}</div>
                <div v-if="c.outcome" class="mt-1 text-xs text-ink-gray-7">{{ t('Outcome') }}: <b>{{ c.outcome }}</b><span v-if="c.outcome_note"> - {{ c.outcome_note }}</span></div>
                <div v-if="c.review_note" class="mt-1 text-xs text-amber-700">{{ t('AC note') }}: {{ c.review_note }}</div>
              </div>
              <span class="rounded-full px-2 py-0.5 text-[11px] font-semibold" :class="statusTone(c)">{{ statusLabel(c) }}</span>
            </div>

            <div v-if="acting === c.name" class="mt-3 space-y-2 rounded-lg bg-surface-gray-1 p-3">
              <FormControl v-if="actingKind === 'done'" type="select" :label="t('What happened?')" v-model="form.outcome" :options="outcomeOptions(c)" />
              <FormControl type="textarea" :rows="2" :label="actingKind === 'send_back' ? t('Why are you sending it back?') : t('Note (optional)')" v-model="form.note" />
              <div class="flex justify-end gap-2"><Button size="sm" @click="acting = ''">{{ t('Cancel') }}</Button><Button size="sm" variant="solid" :loading="saving" @click="submit(c)">{{ t('Save') }}</Button></div>
            </div>
            <div v-else class="mt-3 flex flex-wrap gap-2">
              <template v-if="isOpenCard(c) && canWork(c)">
                <Button v-if="c.person" size="sm" icon-left="edit-3" @click="openProfile('Individual Profile', c.person)">{{ t('Open the person and update') }}</Button>
                <Button v-if="c.status === 'Open'" size="sm" @click="act(c, 'start')">{{ t('Start') }}</Button>
                <Button size="sm" variant="solid" @click="begin(c, 'done')">{{ t('Mark done') }}</Button>
              </template>
              <template v-if="data?.can_review && c.status === 'Done' && c.review_status === 'Pending'">
                <Button size="sm" variant="solid" @click="act(c, 'accept')">{{ t('Accept') }}</Button>
                <Button size="sm" @click="begin(c, 'send_back')">{{ t('Send back') }}</Button>
              </template>
            </div>
          </div>
        </div>
      </template>
    </Dialog>
  </AppLayout>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useCall, call, toast, ErrorMessage, TabButtons, Button, Dialog, FormControl, TextInput, FeatherIcon } from 'frappe-ui'
import { t } from '@/utils/translate'
import AppLayout from '@/layouts/AppLayout.vue'
import PageHeader from '@/components/PageHeader.vue'
import Skeleton from '@/components/Skeleton.vue'
import { session } from '@/data/session'
import { findModuleByDoctype } from '@/data/modules'
import { setPageTitle } from '@/data/pageTitle'

const API = 'janadhikara.welfare_rights.cards.'
const router = useRouter()
const tab = ref('cards')
const tabButtons = [
  { label: 'Cards', value: 'cards' },
  { label: 'How it works', value: 'story' },
]
const chipOn = 'border-transparent bg-[var(--app-accent)] text-white'
const viewUser = ref('')
const status = ref('pending')
const pick = ref(null)
const search = ref('')

const cockpit = reactive({ loading: false, error: null, data: null })
const data = computed(() => cockpit.data)
async function loadCockpit() {
  cockpit.loading = true
  cockpit.error = null
  try {
    cockpit.data = await call(API + 'get_cockpit', { user: viewUser.value || undefined })
  } catch (e) {
    cockpit.error = e
  }
  cockpit.loading = false
}

const numbers = computed(() => {
  const n = data.value?.numbers || {}
  return [
    { key: 'total', label: 'Total cards', value: n.total, hint: 'Done + Pending', status: '', tone: 'text-ink-gray-9' },
    { key: 'done', label: 'Done', value: n.done, hint: 'closed by evidence or by hand', status: 'done', pick: true, tone: 'text-green-700' },
    { key: 'pending', label: 'Pending', value: n.pending, hint: 'still to be done', status: 'pending', pick: true, tone: 'text-ink-gray-9' },
    { key: 'past', label: 'Past due', value: n.past_due, hint: 'inside Pending', status: 'pending', tone: n.past_due > 0 ? 'text-red-600' : 'text-ink-gray-9' },
  ]
})
const statusTitle = computed(() => ({ pending: t('Pending'), done: t('Done'), review: t('Waiting for review') })[status.value])
function setStatus(s) {
  status.value = s
}
const isPicked = (r) => pick.value && pick.value.card_type === r.card_type && pick.value.subject === r.subject

const list = reactive({ loading: false, rows: [], total: 0 })
async function loadList(more = false) {
  list.loading = true
  try {
    const res = await call(API + 'get_households', {
      card_type: pick.value?.card_type, subject: pick.value?.subject || undefined, user: viewUser.value || undefined,
      status: status.value, start: more ? list.rows.length : 0, search: search.value || undefined,
    })
    list.rows = more ? list.rows.concat(res.rows) : res.rows
    list.total = res.total
  } catch (e) {
    toast.error(e.messages?.[0] || 'Could not load the cards')
  }
  list.loading = false
}
const loadMore = () => loadList(true)
let timer = null
watch([status, pick, viewUser], () => loadList())
watch(viewUser, loadCockpit)
watch(search, () => {
  clearTimeout(timer)
  timer = setTimeout(() => loadList(), 350)
})

const story = reactive({ loading: false, data: null })
watch(tab, async (v) => {
  if (v !== 'story' || story.data) return
  story.loading = true
  try {
    story.data = await call(API + 'get_story')
  } catch (e) {
    toast.error(e.messages?.[0] || 'Could not load')
  }
  story.loading = false
})

// one household
const showHousehold = ref(false)
const hh = reactive({ loading: false, data: null, name: '' })
const outcomes = ref({})
async function openHousehold(name) {
  hh.name = name
  hh.data = null
  showHousehold.value = true
  await reloadHousehold()
}
async function reloadHousehold() {
  hh.loading = true
  try {
    hh.data = await call(API + 'get_household_cards', { household: hh.name })
  } catch (e) {
    showHousehold.value = false
  }
  hh.loading = false
}
const isOpenCard = (c) => ['Open', 'In Progress', 'Sent back'].includes(c.status)
const canWork = (c) => c.owner_user === session.user || data.value?.can_review
const statusLabel = (c) => (c.status === 'Done' ? (c.review_status === 'Pending' ? t('Done - waiting for AC') : t('Done')) : t(c.status))
const statusTone = (c) =>
  c.status === 'Done' ? 'bg-green-100 text-green-800' : c.status === 'Sent back' ? 'bg-amber-100 text-amber-800' : c.status === 'In Progress' ? 'bg-blue-100 text-blue-800' : 'bg-surface-gray-2 text-ink-gray-7'
const outcomeOptions = (c) => [{ label: t('Choose'), value: '' }, ...(outcomes.value[c.card_type] || []).map((o) => ({ label: t(o), value: o }))]

const acting = ref('')
const actingKind = ref('')
const saving = ref(false)
const form = reactive({ outcome: '', note: '' })
function begin(c, kind) {
  acting.value = c.name
  actingKind.value = kind
  form.outcome = ''
  form.note = ''
}
async function act(c, action, extra = {}) {
  saving.value = true
  try {
    await call(API + 'card_action', { name: c.name, action, ...extra })
    toast.success(t('Saved'))
    acting.value = ''
    await Promise.all([reloadHousehold(), loadCockpit(), loadList()])
  } catch (e) {
    toast.error(e.messages?.[0] || 'Could not save')
  }
  saving.value = false
}
const submit = (c) => act(c, actingKind.value, { outcome: form.outcome || undefined, note: form.note || undefined })

function slug(doctype) {
  return findModuleByDoctype(doctype)?.route || doctype.toLowerCase().replace(/\s+/g, '-')
}
function openProfile(doctype, name) {
  showHousehold.value = false
  router.push(`/${slug(doctype)}/${encodeURIComponent(name)}`)
}
const openList = (doctype) => router.push(`/${slug(doctype)}`)

const fmt = (n) => (n === null || n === undefined ? '-' : Number(n).toLocaleString('en-IN'))
const day = (d) => (d ? new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }) : '-')

onMounted(async () => {
  setPageTitle?.('My Cockpit')
  loadCockpit()
  loadList()
  try {
    outcomes.value = await call(API + 'get_outcomes')
  } catch (e) {
    /* the card still works without the list */
  }
})
</script>
