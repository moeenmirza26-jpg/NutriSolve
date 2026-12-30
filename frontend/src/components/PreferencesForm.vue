<script setup>
// The form for food preferences and the daily budget. It opens in a side panel, like PatientForm.
// App.vue opens it only after the saved record has loaded, and sends it to the server.
import { computed, nextTick, ref, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import FoodListField from '@/components/FoodListField.vue'
import { DIET_OPTIONS, addFood, preferencesErrors } from '@/lib/foodPreferences'

const props = defineProps({
  // { patientNumber, fullName, form }
  editor: { type: Object, required: true },
  saving: { type: Boolean, default: false },
  // A server message, shown above the buttons.
  error: { type: String, default: '' },
  // Server messages for single fields: { field: message }.
  fieldErrors: { type: Object, default: () => ({}) },
  // Someone else saved these preferences after the form was opened. Saving is off until they are reloaded.
  conflict: { type: Boolean, default: false },
  reloading: { type: Boolean, default: false },
})

const emit = defineEmits(['save', 'close', 'reload'])

// The input of each field, in the order they appear. The first error in this order gets focus.
const FIELD_IDS = {
  diet_type: 'preferences-diet',
  liked_foods: 'preferences-liked',
  disliked_foods: 'preferences-disliked',
  daily_budget_pkr: 'preferences-budget',
}

// The form as it was when it opened. Used to detect unsaved changes.
const snapshot = ref(JSON.stringify(props.editor.form))
const dirty = computed(() => JSON.stringify(props.editor.form) !== snapshot.value)

const errors = ref({})
const submitted = ref(false)

// A new editor means the latest saved answers were loaded into the open form, so it starts again from them.
watch(
  () => props.editor,
  (editor) => {
    snapshot.value = JSON.stringify(editor.form)
    submitted.value = false
    errors.value = {}
    nextTick(() => document.getElementById(FIELD_IDS.diet_type)?.focus())
  }
)

async function focusFirstError() {
  const first = Object.keys(FIELD_IDS).find((field) => errors.value[field])
  if (!first) return
  await nextTick()
  document.getElementById(FIELD_IDS[first])?.focus()
}

// After the first submit, the messages update as the fields change.
// Before it, a change only clears the message from a refused food.
watch(
  () => JSON.stringify(props.editor.form),
  () => {
    errors.value = submitted.value ? preferencesErrors(props.editor.form) : {}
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

// list is 'liked' or 'disliked'. A refused food stays in the text box, with the reason under it.
function add(list) {
  const { form } = props.editor
  const other = list === 'liked' ? 'disliked' : 'liked'
  const result = addFood(form[`${list}_foods`], form[`${other}_foods`], form[`${list}_draft`])
  if (result.error) {
    errors.value = { ...errors.value, [`${list}_foods`]: result.error }
    return
  }
  form[`${list}_foods`] = result.items
  form[`${list}_draft`] = ''
}

function submit() {
  if (props.saving || props.conflict) return
  submitted.value = true
  errors.value = preferencesErrors(props.editor.form)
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
        <SheetTitle class="text-[22px] font-semibold text-foreground">Food preferences</SheetTitle>
        <SheetDescription class="text-sm text-muted-foreground">
          Patient #{{ editor.patientNumber }}, {{ editor.fullName }}
        </SheetDescription>
      </SheetHeader>

      <!-- Unsaved changes -->
      <div v-if="confirmingDiscard" class="border-b border-border bg-warning-soft p-4" role="alertdialog" aria-labelledby="preferences-discard-title">
        <p id="preferences-discard-title" class="font-medium text-foreground">Discard your changes?</p>
        <p class="mt-1 text-sm text-muted-foreground">Your changes have not been saved.</p>
        <div class="mt-3 flex gap-2">
          <Button ref="keepEditingButton" type="button" @click="confirmingDiscard = false">Keep editing</Button>
          <Button type="button" variant="outline" @click="emit('close')">Discard changes</Button>
        </div>
      </div>

      <form class="flex min-h-0 flex-1 flex-col" novalidate @submit.prevent="submit">
        <div class="flex-1 space-y-5 overflow-y-auto p-5">
          <p class="text-sm text-muted-foreground">
            Every answer is optional. Allergies go in the profile, not here.
          </p>

          <div class="space-y-1.5">
            <Label for="preferences-diet">Diet type</Label>
            <select
              id="preferences-diet"
              v-model="editor.form.diet_type"
              class="h-10 w-full rounded-lg border border-input bg-white px-3 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring"
              :aria-invalid="!!errors.diet_type"
              :aria-describedby="errors.diet_type ? 'preferences-diet-error' : undefined"
            >
              <option value="">Not answered</option>
              <option v-for="option in DIET_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
            </select>
            <p v-if="errors.diet_type" id="preferences-diet-error" class="text-sm text-destructive">{{ errors.diet_type }}</p>
          </div>

          <FoodListField
            id="preferences-liked"
            v-model:items="editor.form.liked_foods"
            v-model:draft="editor.form.liked_draft"
            label="Liked foods"
            placeholder="One food at a time, e.g. Daal"
            :error="errors.liked_foods"
            @add="add('liked')"
          />

          <FoodListField
            id="preferences-disliked"
            v-model:items="editor.form.disliked_foods"
            v-model:draft="editor.form.disliked_draft"
            label="Disliked foods"
            placeholder="One food at a time, e.g. Karela"
            :error="errors.disliked_foods"
            @add="add('disliked')"
          />

          <!-- A text box, not type="number": a number box reads as empty when the text is not a number,
               and saving would then clear the budget. -->
          <div class="space-y-1.5">
            <Label for="preferences-budget">Daily food budget (PKR)</Label>
            <Input
              id="preferences-budget"
              v-model="editor.form.daily_budget_pkr"
              type="text"
              inputmode="numeric"
              autocomplete="off"
              placeholder="e.g. 900"
              :aria-invalid="!!errors.daily_budget_pkr"
              :aria-describedby="errors.daily_budget_pkr ? 'preferences-budget-error' : undefined"
            />
            <p v-if="errors.daily_budget_pkr" id="preferences-budget-error" class="text-sm text-destructive">{{ errors.daily_budget_pkr }}</p>
          </div>

          <div v-if="conflict" class="rounded-lg bg-warning-soft p-4" role="alert">
            <p class="font-medium text-foreground">Your changes were not saved</p>
            <p class="mt-1 text-sm text-muted-foreground">
              These food preferences have changed since you opened this form.
              Load the latest answers, then make your changes again. This replaces what you entered here.
            </p>
            <Button type="button" class="mt-3" :disabled="reloading" @click="emit('reload')">
              {{ reloading ? 'Loading...' : 'Load latest answers' }}
            </Button>
          </div>

          <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">{{ error }}</p>
        </div>

        <SheetFooter class="flex-row justify-end gap-2 border-t border-border p-4">
          <Button type="button" variant="outline" :disabled="saving" @click="requestClose">Cancel</Button>
          <Button type="submit" :disabled="saving || conflict">{{ saving ? 'Saving...' : 'Save preferences' }}</Button>
        </SheetFooter>
      </form>
    </SheetContent>
  </Sheet>
</template>
