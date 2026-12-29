<script setup>
// The form to add or edit a recipe. It opens in a side panel, like PreferencesForm.
// App.vue opens it for an edit only after the latest recipe has loaded, and sends it to the server.
import { computed, nextTick, ref, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import IngredientFields from '@/components/IngredientFields.vue'
import { INGREDIENTS_MAX, NUTRIENTS, emptyIngredient, ingredientField, recipeErrors } from '@/lib/recipes'

const props = defineProps({
  // { id, status, form }. id is '' for a new recipe.
  editor: { type: Object, required: true },
  saving: { type: Boolean, default: false },
  // A server message, shown above the buttons.
  error: { type: String, default: '' },
  // Server messages for single fields: { field: message }, with fields such as "ingredients.2.amount".
  fieldErrors: { type: Object, default: () => ({}) },
})

const emit = defineEmits(['save', 'close'])

const isNew = computed(() => !props.editor.id)

// The form as it was when it opened. Used to detect unsaved changes.
const snapshot = JSON.stringify(props.editor.form)
const dirty = computed(() => JSON.stringify(props.editor.form) !== snapshot)

const errors = ref({})
const submitted = ref(false)
const formElement = ref(null)

async function focusFirstError() {
  await nextTick()
  formElement.value?.querySelector('[aria-invalid="true"]')?.focus()
}

// After the first submit, the messages update as the fields change.
watch(
  () => JSON.stringify(props.editor.form),
  () => {
    if (submitted.value) errors.value = recipeErrors(props.editor.form)
  }
)

watch(
  () => props.fieldErrors,
  (fields) => {
    if (Object.keys(fields).length === 0) return
    errors.value = { ...fields }
    focusFirstError()
  }
)

function ingredientErrors(index) {
  return Object.fromEntries(
    ['name', 'amount', 'unit', 'allergens'].map((field) => [field, errors.value[ingredientField(index, field)]])
  )
}

const ingredientId = (item) => `recipe-ingredient-${item.key}`

async function addIngredient() {
  const item = emptyIngredient()
  props.editor.form.ingredients.push(item)
  await nextTick()
  document.getElementById(`${ingredientId(item)}-name`)?.focus()
}

// Focus moves to the row that takes the removed row's place, or to the last row.
async function removeIngredient(index) {
  const { ingredients } = props.editor.form
  ingredients.splice(index, 1)
  await nextTick()
  document.getElementById(`${ingredientId(ingredients[Math.min(index, ingredients.length - 1)])}-name`)?.focus()
}

function submit() {
  if (props.saving) return
  submitted.value = true
  errors.value = recipeErrors(props.editor.form)
  if (Object.keys(errors.value).length) {
    focusFirstError()
    return
  }
  emit('save')
}

const confirmingDiscard = ref(false)
const keepEditingButton = ref(null)

function requestClose() {
  if (props.saving) return
  if (dirty.value) {
    confirmingDiscard.value = true
    nextTick(() => keepEditingButton.value?.$el?.focus())
    return
  }
  emit('close')
}
</script>

<template>
  <Sheet :open="true" @update:open="(open) => { if (!open) requestClose() }">
    <SheetContent class="flex w-full flex-col gap-0 bg-white p-0 sm:max-w-lg">
      <SheetHeader class="border-b border-border p-5 pr-12">
        <SheetTitle class="text-[22px] font-semibold text-foreground">{{ isNew ? 'Add recipe' : 'Edit recipe' }}</SheetTitle>
        <SheetDescription class="text-sm text-muted-foreground">
          {{ editor.status === 'approved' ? 'This recipe is approved. Saving changes sets it back to draft.' : 'The recipe is saved as a draft.' }}
        </SheetDescription>
      </SheetHeader>

      <!-- Unsaved changes -->
      <div v-if="confirmingDiscard" class="border-b border-border bg-warning-soft p-4" role="alertdialog" aria-labelledby="recipe-discard-title">
        <p id="recipe-discard-title" class="font-medium text-foreground">Discard your changes?</p>
        <p class="mt-1 text-sm text-muted-foreground">Your changes have not been saved.</p>
        <div class="mt-3 flex gap-2">
          <Button ref="keepEditingButton" type="button" @click="confirmingDiscard = false">Keep editing</Button>
          <Button type="button" variant="outline" @click="emit('close')">Discard changes</Button>
        </div>
      </div>

      <form ref="formElement" class="flex min-h-0 flex-1 flex-col" novalidate @submit.prevent="submit">
        <div class="flex-1 space-y-5 overflow-y-auto p-5">
          <div class="space-y-1.5">
            <Label for="recipe-name">Recipe name</Label>
            <Input id="recipe-name" v-model="editor.form.name" type="text" autocomplete="off" :aria-invalid="!!errors.name" :aria-describedby="errors.name ? 'recipe-name-error' : undefined" />
            <p v-if="errors.name" id="recipe-name-error" class="text-sm text-destructive">{{ errors.name }}</p>
          </div>

          <!-- Text boxes, not type="number": a number box reads as empty when the text is not a number,
               and an empty nutrient is saved as unknown. -->
          <div class="space-y-1.5">
            <Label for="recipe-servings">Servings</Label>
            <Input id="recipe-servings" v-model="editor.form.servings" type="text" inputmode="numeric" autocomplete="off" :aria-invalid="!!errors.servings" :aria-describedby="errors.servings ? 'recipe-servings-error' : undefined" />
            <p v-if="errors.servings" id="recipe-servings-error" class="text-sm text-destructive">{{ errors.servings }}</p>
          </div>

          <fieldset class="min-w-0" aria-describedby="recipe-nutrition-helper">
            <legend class="text-[15px] font-semibold text-foreground">Nutrition per serving</legend>
            <p id="recipe-nutrition-helper" class="mt-1 text-sm text-muted-foreground">Leave a box empty if the value is unknown. Enter 0 only when there is none.</p>
            <div class="mt-3 grid gap-4 sm:grid-cols-2">
              <div v-for="nutrient in NUTRIENTS" :key="nutrient.field" class="space-y-1.5">
                <Label :for="`recipe-${nutrient.field}`">{{ nutrient.label }} ({{ nutrient.unit }})</Label>
                <Input
                  :id="`recipe-${nutrient.field}`"
                  v-model="editor.form[nutrient.field]"
                  type="text"
                  inputmode="decimal"
                  autocomplete="off"
                  placeholder="Unknown"
                  :aria-invalid="!!errors[nutrient.field]"
                  :aria-describedby="errors[nutrient.field] ? `recipe-${nutrient.field}-error` : undefined"
                />
                <p v-if="errors[nutrient.field]" :id="`recipe-${nutrient.field}-error`" class="text-sm text-destructive">{{ errors[nutrient.field] }}</p>
              </div>
            </div>
          </fieldset>

          <section class="space-y-4" aria-labelledby="recipe-ingredients-title">
            <div>
              <h3 id="recipe-ingredients-title" class="text-[15px] font-semibold text-foreground">Ingredients</h3>
              <p class="mt-1 text-sm text-muted-foreground">Choose "Checked, none found" only after checking the ingredient.</p>
            </div>
            <IngredientFields
              v-for="(item, index) in editor.form.ingredients"
              :id="ingredientId(item)"
              :key="item.key"
              :number="index + 1"
              :item="item"
              :errors="ingredientErrors(index)"
              :removable="editor.form.ingredients.length > 1"
              @remove="removeIngredient(index)"
            />
            <p v-if="errors.ingredients" class="text-sm text-destructive" role="alert">{{ errors.ingredients }}</p>
            <Button v-if="editor.form.ingredients.length < INGREDIENTS_MAX" type="button" variant="outline" @click="addIngredient">Add ingredient</Button>
          </section>

          <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">{{ error }}</p>
        </div>

        <SheetFooter class="flex-row justify-end gap-2 border-t border-border p-4">
          <Button type="button" variant="outline" :disabled="saving" @click="requestClose">Cancel</Button>
          <Button type="submit" :disabled="saving">{{ saving ? 'Saving...' : 'Save recipe' }}</Button>
        </SheetFooter>
      </form>
    </SheetContent>
  </Sheet>
</template>
