<script setup>
// One ingredient on the recipe form: name, amount, unit and the allergen answer.
// "Not checked" and "Checked, none found" are separate answers and are saved differently.
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { ALLERGEN_OPTIONS, toggleItem } from '@/lib/patientAnswers'
import { ALLERGEN_CHECKS, UNIT_OPTIONS } from '@/lib/recipes'

const props = defineProps({
  id: { type: String, required: true },
  // The position in the list, from 1.
  number: { type: Number, required: true },
  // The form's own row. This component changes it directly, like the other form fields.
  item: { type: Object, required: true },
  // { name, amount, unit, allergens }: the message for each field, if any.
  errors: { type: Object, default: () => ({}) },
  removable: { type: Boolean, default: true },
})

const emit = defineEmits(['remove'])

const selectClass =
  'h-10 w-full rounded-lg border border-input bg-white px-3 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring aria-invalid:border-destructive'

function describedBy(field) {
  return props.errors[field] ? `${props.id}-${field}-error` : undefined
}

function toggleAllergen(code, checked) {
  props.item.allergens = toggleItem(ALLERGEN_OPTIONS, props.item.allergens, code, checked === true)
}
</script>

<template>
  <fieldset class="min-w-0 rounded-xl border border-border p-4">
    <legend class="px-1 text-[13.5px] font-medium text-foreground">Ingredient {{ number }}</legend>
    <div class="grid gap-4 sm:grid-cols-2">
      <div class="space-y-1.5 sm:col-span-2">
        <Label :for="`${id}-name`">Name</Label>
        <Input :id="`${id}-name`" v-model="item.name" type="text" autocomplete="off" :aria-invalid="!!errors.name" :aria-describedby="describedBy('name')" />
        <p v-if="errors.name" :id="`${id}-name-error`" class="text-sm text-destructive">{{ errors.name }}</p>
      </div>

      <div class="space-y-1.5">
        <Label :for="`${id}-amount`">Amount</Label>
        <Input :id="`${id}-amount`" v-model="item.amount" type="text" inputmode="decimal" autocomplete="off" :aria-invalid="!!errors.amount" :aria-describedby="describedBy('amount')" />
        <p v-if="errors.amount" :id="`${id}-amount-error`" class="text-sm text-destructive">{{ errors.amount }}</p>
      </div>

      <div class="space-y-1.5">
        <Label :for="`${id}-unit`">Unit</Label>
        <select :id="`${id}-unit`" v-model="item.unit" :class="selectClass" :aria-invalid="!!errors.unit" :aria-describedby="describedBy('unit')">
          <option v-for="unit in UNIT_OPTIONS" :key="unit.value" :value="unit.value">{{ unit.label }}</option>
        </select>
        <p v-if="errors.unit" :id="`${id}-unit-error`" class="text-sm text-destructive">{{ errors.unit }}</p>
      </div>

      <div class="space-y-1.5 sm:col-span-2">
        <Label :for="`${id}-allergens`">Allergens</Label>
        <select :id="`${id}-allergens`" v-model="item.allergen_check" :class="selectClass" :aria-invalid="!!errors.allergens" :aria-describedby="describedBy('allergens')">
          <option v-for="check in ALLERGEN_CHECKS" :key="check.value" :value="check.value">{{ check.label }}</option>
        </select>
        <div v-if="item.allergen_check === 'contains'" role="group" :aria-label="`Allergens in ingredient ${number}`" class="grid grid-cols-2 gap-x-4 gap-y-3 pt-2">
          <div v-for="option in ALLERGEN_OPTIONS" :key="option.value" class="flex items-center gap-2">
            <Checkbox
              :id="`${id}-${option.value}`"
              :model-value="item.allergens.includes(option.value)"
              @update:model-value="toggleAllergen(option.value, $event)"
            />
            <Label :for="`${id}-${option.value}`" class="text-sm font-normal text-foreground">{{ option.label }}</Label>
          </div>
        </div>
        <p v-if="errors.allergens" :id="`${id}-allergens-error`" class="text-sm text-destructive">{{ errors.allergens }}</p>
      </div>
    </div>

    <div v-if="removable" class="mt-3 flex justify-end">
      <Button type="button" variant="ghost" size="sm" :aria-label="`Remove ingredient ${number}`" @click="emit('remove')">Remove</Button>
    </div>
  </fieldset>
</template>
