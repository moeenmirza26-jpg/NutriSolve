<script setup>
// A list of foods: a text box with an Add button, and the added foods with a remove button each.
// The rules are in lib/foodPreferences.js. PreferencesForm.vue adds the food and shows the errors.
import { X } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'

const props = defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  placeholder: { type: String, default: '' },
  items: { type: Array, default: () => [] },
  // Text that is typed but not added yet.
  draft: { type: String, default: '' },
  error: { type: String, default: '' },
})

const emit = defineEmits(['update:items', 'update:draft', 'add'])

function focusInput() {
  document.getElementById(props.id)?.focus()
}

function add() {
  emit('add')
  focusInput()
}

// Enter adds the food instead of saving the form.
function onEnter(event) {
  if (event.isComposing) return
  event.preventDefault()
  add()
}

function remove(index) {
  emit('update:items', props.items.filter((_, i) => i !== index))
  focusInput()
}
</script>

<template>
  <!-- grid-cols-1 lets a long food name wrap instead of widening the panel. -->
  <div class="grid grid-cols-1 gap-1.5">
    <Label :for="id">{{ label }}</Label>
    <div class="flex gap-2">
      <Input
        :id="id"
        type="text"
        autocomplete="off"
        :placeholder="placeholder"
        :model-value="draft"
        :aria-invalid="!!error"
        :aria-describedby="error ? `${id}-error` : undefined"
        @update:model-value="emit('update:draft', String($event))"
        @keydown.enter="onEnter"
      />
      <Button type="button" variant="outline" :aria-label="`Add to ${label.toLowerCase()}`" @click="add">Add</Button>
    </div>
    <p v-if="error" :id="`${id}-error`" class="text-sm text-destructive">{{ error }}</p>
    <ul v-if="items.length" class="mt-1 flex flex-wrap gap-2" :aria-label="label">
      <li
        v-for="(item, index) in items"
        :key="item"
        class="inline-flex max-w-full items-center gap-1 rounded-md bg-accent py-1 pr-1 pl-2.5 text-sm text-accent-foreground"
      >
        <span class="min-w-0 break-words">{{ item }}</span>
        <button
          type="button"
          class="grid size-6 flex-none place-items-center rounded hover:bg-white focus-visible:outline-2 focus-visible:outline-ring"
          :aria-label="`Remove ${item}`"
          @click="remove(index)"
        >
          <X :size="14" aria-hidden="true" />
        </button>
      </li>
    </ul>
  </div>
</template>
