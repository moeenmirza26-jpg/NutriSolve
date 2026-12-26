<script setup>
// A text box for a list answer (allergies or medical conditions) with a "none" checkbox.
// Ticking the box clears the text and disables it. The form then sends "None".
// App.vue checks the answer and saves it.
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'

const props = defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  checkboxLabel: { type: String, required: true },
  helper: { type: String, default: '' },
  textValue: { type: String, default: '' },
  noneValue: { type: Boolean, default: false },
})

const emit = defineEmits(['update:textValue', 'update:noneValue'])

function onNoneChange(checked) {
  const ticked = checked === true
  emit('update:noneValue', ticked)
  if (ticked) emit('update:textValue', '')
}
</script>

<template>
  <div class="grid gap-1.5">
    <Label :for="id" class="text-[13.5px] font-medium text-foreground">{{ label }}</Label>
    <textarea
      :id="id"
      rows="3"
      maxlength="2000"
      :value="textValue"
      :disabled="noneValue"
      :aria-describedby="`${id}-helper`"
      class="w-full min-w-0 rounded-lg border border-input bg-white px-3 py-2.5 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring disabled:cursor-not-allowed disabled:bg-muted disabled:text-muted-foreground"
      @input="emit('update:textValue', $event.target.value)"
    ></textarea>
    <div class="flex items-center gap-2">
      <Checkbox :id="`${id}-none`" :model-value="noneValue" @update:model-value="onNoneChange" />
      <Label :for="`${id}-none`" class="text-sm font-normal text-foreground">{{ checkboxLabel }}</Label>
    </div>
    <small :id="`${id}-helper`" class="text-sm text-muted-foreground">{{ helper }}</small>
  </div>
</template>
