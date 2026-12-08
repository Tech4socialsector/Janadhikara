<template>
  <div
    class="mb-4 flex flex-wrap items-center justify-between gap-3 border-b pb-4 dark:border-gray-800"
    :class="sticky ? 'sticky top-[-1rem] z-40 -mx-5 -mt-4 bg-surface-white px-5 pt-4 sm:-mx-6 sm:px-6' : ''"
  >
    <div class="min-w-0">
      <slot name="title" />
      <p v-if="description" class="mt-0.5 text-sm text-gray-500 dark:text-gray-400">{{ description }}</p>
    </div>
    <div class="flex flex-shrink-0 items-center gap-2">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  description: { type: String, default: '' },
  // Stay pinned at the top while the page body scrolls underneath.
  sticky: { type: Boolean, default: false },
})
</script>
