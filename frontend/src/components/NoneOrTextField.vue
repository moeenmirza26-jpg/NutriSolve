<script setup>
// A list answer (allergies or medical conditions): tick boxes, an "Other" text box and a "none" checkbox.
// Ticking "none" clears the ticked items and the text, and disables both. The form then sends "None".
// The rules are in lib/patientAnswers.js. PatientForm.vue shows the errors and App.vue saves the answer.
import { Checkbox } from '@/components/ui/checkbox'
import { Label } from '@/components/ui/label'
import { setNone, toggleItem } from '@/lib/patientAnswers'

const props = defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  otherLabel: { type: String, required: true },
  checkboxLabel: { type: String, required: true },
  helper: { type: String, default: '' },
  // [{ value, label }], one tick box each.
  options: { type: Array, required: true },
  // The codes of the ticked items.
  items: { type: Array, default: () => [] },
  textValue: { type: String, default: '' },
  noneValue: { type: Boolean, default: false },
  invalid: { type: Boolean, default: false },
})

const emit = defineEmits(['update:items', 'update:textValue', 'update:noneValue'])

function onItemChange(code, checked) {
  emit('update:items', toggleItem(props.options, props.items, code, checked === true))
}

function onNoneChange(checked) {
  const next = setNone({ items: props.items, text: props.textValue }, checked === true)
  emit('update:noneValue', next.none)
  emit('update:items', next.items)
  emit('update:textValue', next.text)
}
</script>

<template>
  <fieldset class="grid min-w-0 gap-3" :aria-describedby="`${id}-helper`">
    <legend class="mb-1.5 text-[13.5px] font-medium text-foreground">{{ label }}</legend>
    <small :id="`${id}-helper`" class="text-sm text-muted-foreground">{{ helper }}</small>
    <div class="grid gap-x-4 gap-y-3 sm:grid-cols-2">
      <div v-for="option in options" :key="option.value" class="flex items-center gap-2">
        <Checkbox
          :id="`${id}-${option.value}`"
          :model-value="items.includes(option.value)"
          :disabled="noneValue"
          @update:model-value="onItemChange(option.value, $event)"
        />
        <Label :for="`${id}-${option.value}`" class="text-sm font-normal text-foreground">{{ option.label }}</Label>
      </div>
    </div>
    <div class="grid gap-1.5">
      <Label :for="id" class="text-sm font-normal text-foreground">{{ otherLabel }}</Label>
      <textarea
        :id="id"
        rows="2"
        maxlength="2000"
        :value="textValue"
        :disabled="noneValue"
        :aria-invalid="invalid"
        class="w-full min-w-0 rounded-lg border border-input bg-white px-3 py-2.5 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring disabled:cursor-not-allowed disabled:bg-muted disabled:text-muted-foreground"
        @input="emit('update:textValue', $event.target.value)"
      ></textarea>
    </div>
    <div class="flex items-center gap-2">
      <Checkbox :id="`${id}-none`" :model-value="noneValue" @update:model-value="onNoneChange" />
      <Label :for="`${id}-none`" class="text-sm font-normal text-foreground">{{ checkboxLabel }}</Label>
    </div>
  </fieldset>
</template>
