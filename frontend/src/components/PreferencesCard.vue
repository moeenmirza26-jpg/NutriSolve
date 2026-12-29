<script setup>
// The saved food preferences and daily budget, as a reading view. Used on My profile and on the patient page.
// Edit shows only when the saved record has loaded. After a failed load there is only "Try again".
import { computed } from 'vue'
import { Button } from '@/components/ui/button'
import { preferencesView } from '@/lib/foodPreferences'

const props = defineProps({
  // The saved record, or null when it has not loaded.
  preferences: { type: Object, default: null },
  // True while Edit fetches the latest record before the form opens.
  opening: { type: Boolean, default: false },
  error: { type: String, default: '' },
  notice: { type: String, default: '' },
})

const emit = defineEmits(['edit', 'retry'])

const rows = computed(() => (props.preferences ? preferencesView(props.preferences) : []))
</script>

<template>
  <section class="mt-4 rounded-xl border border-border bg-white p-5" aria-labelledby="preferences-card-title">
    <div class="flex items-center justify-between gap-3">
      <h3 id="preferences-card-title" class="text-[15px] font-semibold text-foreground">Food preferences</h3>
      <Button v-if="preferences" type="button" variant="outline" aria-label="Edit food preferences" :aria-busy="opening" @click="emit('edit')">
        {{ opening ? 'Opening...' : 'Edit' }}
      </Button>
    </div>

    <p v-if="notice" class="mt-3 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ notice }}</p>

    <div v-if="error" class="mt-3 rounded-lg bg-destructive-soft p-3" role="alert">
      <p class="text-sm text-destructive">{{ error }}</p>
      <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
    </div>

    <dl v-else-if="preferences" class="mt-2 divide-y divide-border text-sm">
      <div v-for="row in rows" :key="row.label" class="flex justify-between gap-4 py-3">
        <dt class="flex-none text-muted-foreground">{{ row.label }}</dt>
        <dd class="min-w-0 text-right break-words" :class="row.kind === 'text' ? 'font-medium text-foreground' : 'text-muted-foreground'">{{ row.text }}</dd>
      </div>
    </dl>

    <div v-else class="mt-3" role="status">
      <p class="mb-3 text-sm text-muted-foreground">Loading food preferences...</p>
      <div class="h-24 animate-pulse rounded-lg bg-muted" aria-hidden="true" />
    </div>
  </section>
</template>
