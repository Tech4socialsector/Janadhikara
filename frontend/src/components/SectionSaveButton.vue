<template>
  <div class="mt-5 flex flex-col items-end gap-1 border-t border-outline-gray-1 pt-4">
    <Button variant="solid" :loading="loading" @click="$emit('go')">
      <template #prefix>
        <FeatherIcon :name="nav.target ? 'arrow-right-circle' : 'save'" class="h-4 w-4" />
      </template>
      <span class="whitespace-normal text-left">{{ nav.target ? `${t('Save and go to')} ${nav.target.label}` : t('Save') }}</span>
    </Button>
  </div>
</template>

<script setup>
import { Button, FeatherIcon } from 'frappe-ui'
import { t } from '@/utils/translate'

// The button at the end of a questionnaire section: saves what has been answered and moves on to the next section.
// nav = { target: { tabIdx, id, label } | null }; no target means the last section, where it just saves.
defineProps({
  nav: { type: Object, required: true },
  loading: { type: Boolean, default: false },
})
defineEmits(['go'])
</script>
