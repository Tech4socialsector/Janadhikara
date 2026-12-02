<template>
  <AppLayout>
    <div ref="guideRoot" class="w-full">
      <!-- Landing: a card for every topic -->
      <template v-if="!activeSection">
        <PageHeader>
          <template #title>
            <h1 class="text-lg font-semibold text-ink-gray-9 sm:text-xl">{{ t('User Guide') }}</h1>
            <p class="mt-0.5 text-sm text-ink-gray-5">{{ t('Pick a topic to see what it covers and how to use it.') }}</p>
          </template>
        </PageHeader>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <button
            v-for="section in visibleSections"
            :key="section.id"
            class="group flex flex-col items-start gap-3 rounded-xl border border-outline-gray-2 bg-surface-white p-5 text-left shadow-sm transition-all hover:-translate-y-0.5 hover:border-outline-gray-3 hover:shadow-md"
            @click="goToTopic(section.id)"
          >
            <span class="flex h-11 w-11 items-center justify-center rounded-lg bg-surface-gray-2 text-ink-gray-6 transition-colors group-hover:bg-gray-900 group-hover:text-white dark:group-hover:bg-gray-100 dark:group-hover:text-gray-900">
              <LucideIcon :name="section.icon || 'file-text'" class="h-5 w-5" />
            </span>
            <div>
              <div class="font-semibold text-ink-gray-9">{{ t(section.title) }}</div>
              <div class="mt-1 text-sm text-ink-gray-5">{{ t(section.summary) }}</div>
            </div>
          </button>
        </div>
      </template>

      <!-- Article: one topic, with an "On this page" rail built from its own headings -->
      <template v-else>
        <button class="inline-flex items-center gap-1.5 text-sm font-medium text-ink-gray-6 hover:text-ink-gray-9 max-sm:hidden" @click="backToGuide">
          <LucideIcon name="arrow-left" class="h-4 w-4" />
          {{ t('Back to guide') }}
        </button>

        <div class="mt-5 flex flex-col gap-10 lg:flex-row lg:items-start lg:gap-16 lg:px-[6vw]">
          <div class="min-w-0 flex-1">
            <h1 class="text-2xl font-bold tracking-tight text-ink-gray-9">{{ t(activeSection.title) }}</h1>
            <img v-if="activeSection.image" :src="activeSection.image" :alt="t(activeSection.title)" class="mt-5 block w-full rounded-md border border-outline-gray-2" />

            <div ref="articleBody" class="guide-prose mt-5" v-html="activeSection.html"></div>

            <!-- Previous / step dots / Next -->
            <div class="mt-12 border-t border-outline-gray-2 pt-8">
              <div class="flex items-center gap-3">
                <button
                  class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full bg-gray-900 text-white shadow-sm transition-colors hover:bg-gray-800 disabled:cursor-not-allowed disabled:bg-surface-gray-2 disabled:text-ink-gray-4 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-white"
                  :disabled="!previousSection"
                  :aria-label="previousSection ? `${t('Previous')}: ${t(previousSection.title)}` : t('No previous topic')"
                  @click="previousSection && goToTopic(previousSection.id)"
                >
                  <LucideIcon name="arrow-left" class="h-4 w-4" />
                </button>

                <div class="flex min-w-0 flex-1 flex-wrap items-center justify-center gap-1.5">
                  <button
                    v-for="(section, i) in visibleSections"
                    :key="section.id"
                    class="flex h-2.5 flex-shrink-0 rounded-full transition-all"
                    :class="i === activeIndex ? 'w-6 bg-gray-900 dark:bg-gray-100' : 'w-2.5 bg-gray-200 hover:bg-gray-300 dark:bg-gray-700 dark:hover:bg-gray-600'"
                    :aria-label="t(section.title)"
                    :aria-current="i === activeIndex ? 'step' : undefined"
                    @click="goToTopic(section.id)"
                  />
                </div>

                <button
                  class="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-full bg-gray-900 text-white shadow-sm transition-colors hover:bg-gray-800 disabled:cursor-not-allowed disabled:bg-surface-gray-2 disabled:text-ink-gray-4 dark:bg-gray-100 dark:text-gray-900 dark:hover:bg-white"
                  :disabled="!nextSection"
                  :aria-label="nextSection ? `${t('Next')}: ${t(nextSection.title)}` : t('No next topic')"
                  @click="nextSection && goToTopic(nextSection.id)"
                >
                  <LucideIcon name="arrow-right" class="h-4 w-4" />
                </button>
              </div>
              <p class="mt-3 text-center text-xs text-ink-gray-4">
                {{ activeIndex + 1 }} {{ t('of') }} {{ visibleSections.length }}
                <template v-if="nextSection"> &middot; {{ t('Next') }}: {{ t(nextSection.title) }}</template>
                <template v-else> &middot; {{ t('You have reached the end of the guide.') }}</template>
              </p>
            </div>
          </div>

          <nav v-if="onThisPage.length" class="order-first shrink-0 lg:sticky lg:top-6 lg:order-last lg:w-48">
            <div class="text-[0.6875rem] font-bold uppercase tracking-wider text-ink-gray-4">{{ t('On this page') }}</div>
            <ul class="mt-2 flex flex-col gap-1 border-l border-outline-gray-2">
              <li v-for="heading in onThisPage" :key="heading.id">
                <a :href="`#${heading.id}`" class="-ml-px block border-l-2 border-transparent px-3 py-1 text-sm text-ink-gray-6 hover:border-outline-gray-3 hover:text-ink-gray-9" @click.prevent="jumpTo(heading.id)">
                  {{ heading.text }}
                </a>
              </li>
            </ul>
          </nav>
        </div>
      </template>
    </div>
  </AppLayout>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { goBack } from '@/utils/goBack'
import { t } from '@/utils/translate'
import AppLayout from '@/layouts/AppLayout.vue'
import PageHeader from '@/components/PageHeader.vue'
import LucideIcon from '@/components/LucideIcon.vue'
import { userContextResource } from '@/data/userContext'
import { setPageTitle } from '@/data/pageTitle'
import { GUIDE_SECTIONS } from '@/data/helpGuideContent'

// The route's :topicId (router.js '/help/:topicId?'): the URL says which topic
// is open, so back/forward and a shared link both work.
const props = defineProps({ topicId: { type: String, default: null } })

setPageTitle('User Guide')
const router = useRouter()
const guideRoot = ref(null)

const isPrivileged = computed(() => !!userContextResource.data?.is_privileged)
const visibleSections = computed(() => GUIDE_SECTIONS.filter((s) => !s.adminOnly || isPrivileged.value))

const activeIndex = computed(() => visibleSections.value.findIndex((s) => s.id === props.topicId))
const activeSection = computed(() => visibleSections.value[activeIndex.value] || null)
const previousSection = computed(() => (activeIndex.value > 0 ? visibleSections.value[activeIndex.value - 1] : null))
const nextSection = computed(() => (activeIndex.value >= 0 && activeIndex.value < visibleSections.value.length - 1 ? visibleSections.value[activeIndex.value + 1] : null))

function scrollParent() {
  return guideRoot.value?.closest('main')
}
// the guide's cards are where a topic was opened from, so this is a step back (the phone's Back does the same)
function backToGuide() {
  goBack(router, { name: 'Help' })
}
function goToTopic(id) {
  router.push(id ? { name: 'Help', params: { topicId: id } } : { name: 'Help' })
  scrollParent()?.scrollTo({ top: 0, behavior: 'smooth' })
}
function jumpTo(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// Left / Right arrows move between topics, except while typing
function onKeydown(e) {
  if (!activeSection.value) return
  const tag = document.activeElement?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA') return
  if (e.key === 'ArrowRight' && nextSection.value) goToTopic(nextSection.value.id)
  if (e.key === 'ArrowLeft' && previousSection.value) goToTopic(previousSection.value.id)
}
onMounted(() => document.addEventListener('keydown', onKeydown))
onUnmounted(() => document.removeEventListener('keydown', onKeydown))

// The "On this page" rail reads the article's own <h3> headings, so it never drifts from the text
const articleBody = ref(null)
const onThisPage = ref([])
watch(
  () => props.topicId,
  async () => {
    onThisPage.value = []
    if (!props.topicId) return
    await nextTick()
    const headings = articleBody.value?.querySelectorAll('h3') || []
    onThisPage.value = Array.from(headings).map((h, i) => {
      if (!h.id) h.id = `${props.topicId}-heading-${i}`
      return { id: h.id, text: h.textContent }
    })
  },
  { immediate: true },
)
</script>

<style scoped>
.guide-prose :deep(p) {
  margin-top: 1em;
  font-size: 0.9375rem;
  line-height: 1.7;
  color: theme('colors.ink.gray.7', #374151);
}
.guide-prose :deep(p:first-child) {
  margin-top: 0;
}
.guide-prose :deep(h3) {
  margin-top: 1.75em;
  margin-bottom: 0.5em;
  scroll-margin-top: 1rem;
  font-size: 1.0625rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: theme('colors.ink.gray.9', #111827);
}
.guide-prose :deep(ul) {
  margin-top: 1em;
  padding-left: 1.3em;
  list-style: disc;
}
.guide-prose :deep(li) {
  margin-top: 0.4em;
  font-size: 0.9375rem;
  line-height: 1.7;
  color: theme('colors.ink.gray.7', #374151);
}
.guide-prose :deep(li::marker) {
  color: theme('colors.ink.gray.4', #9ca3af);
}
.guide-prose :deep(strong) {
  font-weight: 600;
  color: theme('colors.ink.gray.9', #111827);
}
</style>
