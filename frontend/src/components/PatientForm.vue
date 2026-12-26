<script setup>
// The form to add a patient, complete a profile, or edit one. It opens in a side panel.
// App.vue owns the data and sends it to the server. This component checks each field,
// puts each message under its own field, focuses the first problem, and asks before
// it throws away unsaved changes.
import { computed, nextTick, ref, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import ActivityLevelSelect from '@/components/ActivityLevelSelect.vue'
import DateOfBirthPicker from '@/components/DateOfBirthPicker.vue'
import NoneOrTextField from '@/components/NoneOrTextField.vue'
import { GOAL_LABELS } from '@/lib/patientFormat'

const props = defineProps({
  // { mode: 'account' | 'create' | 'edit' | 'self', patientId, patientNumber, fullName, email, form }
  editor: { type: Object, required: true },
  saving: { type: Boolean, default: false },
  // A server message, shown above the buttons.
  error: { type: String, default: '' },
})

const emit = defineEmits(['save', 'close'])

// Field ids in the order they appear on the form. The first error in this order gets focus.
const FIELD_ORDER = [
  'account-name', 'account-email',
  'editor-birth-date', 'editor-height', 'editor-weight', 'editor-activity', 'editor-goal',
  'editor-allergies', 'editor-conditions',
]

const TITLES = {
  account: 'Add patient',
  create: 'Complete profile',
  edit: 'Edit profile',
  self: 'My profile',
}
const BUTTONS = {
  account: 'Create account',
  create: 'Save profile',
  edit: 'Save changes',
  self: 'Save changes',
}

const title = computed(() => TITLES[props.editor.mode] ?? 'Patient')
const submitLabel = computed(() => (props.saving ? 'Saving...' : BUTTONS[props.editor.mode] ?? 'Save'))

// The form as it was when it opened. Used to detect unsaved changes.
const snapshot = JSON.stringify(props.editor)
const dirty = computed(() => JSON.stringify(props.editor) !== snapshot)

const errors = ref({})
const submitted = ref(false)

// Checks every field and returns { fieldId: message } for the ones that fail.
function validate() {
  const { mode, form } = props.editor
  const found = {}
  if (mode === 'account') {
    if (props.editor.fullName.trim().length < 2) {
      found['account-name'] = 'Enter the full name (2 to 100 characters).'
    }
    if (!props.editor.email.trim()) {
      found['account-email'] = 'Enter an email address.'
    }
  }
  if (!form.date_of_birth) found['editor-birth-date'] = 'Choose the date of birth.'
  if (String(form.height_cm).trim() === '') found['editor-height'] = 'Enter the height in cm.'
  if (String(form.weight_kg).trim() === '') found['editor-weight'] = 'Enter the weight in kg.'
  if (!form.activity_level) found['editor-activity'] = 'Choose an activity level.'
  if (!form.dietary_goal) found['editor-goal'] = 'Choose a dietary goal.'
  if (!form.allergies_none && form.allergies.trim() === '') {
    found['editor-allergies'] = 'Fill in the allergies, or tick "No known allergies".'
  }
  if (!form.medical_conditions_none && form.medical_conditions.trim() === '') {
    found['editor-conditions'] = 'Describe the conditions, or tick "No known medical conditions".'
  }
  return found
}

// After the first submit, the messages update as the fields change.
watch(
  () => JSON.stringify(props.editor),
  () => {
    if (submitted.value) errors.value = validate()
  }
)

async function submit() {
  submitted.value = true
  errors.value = validate()
  const first = FIELD_ORDER.find((id) => errors.value[id])
  if (first) {
    await nextTick()
    document.getElementById(first)?.focus()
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

function keepEditing() {
  confirmingDiscard.value = false
}
</script>

<template>
  <Sheet :open="true" @update:open="(open) => { if (!open) requestClose() }">
    <SheetContent class="flex w-full flex-col gap-0 bg-white p-0 sm:max-w-lg">
      <SheetHeader class="border-b border-border p-5 pr-12">
        <SheetTitle class="text-[22px] font-semibold text-foreground">{{ title }}</SheetTitle>
        <SheetDescription v-if="editor.mode !== 'account'" class="text-sm text-muted-foreground">
          Patient #{{ editor.patientNumber }}, {{ editor.fullName }}
        </SheetDescription>
        <SheetDescription v-else class="text-sm text-muted-foreground">
          The temporary password is shown once, after the account is created.
        </SheetDescription>
      </SheetHeader>

      <!-- Unsaved changes -->
      <div v-if="confirmingDiscard" class="border-b border-border bg-warning-soft p-4" role="alertdialog" aria-labelledby="discard-title">
        <p id="discard-title" class="font-medium text-foreground">Discard your changes?</p>
        <p class="mt-1 text-sm text-muted-foreground">Nothing you typed has been saved.</p>
        <div class="mt-3 flex gap-2">
          <Button ref="keepEditingButton" type="button" @click="keepEditing">Keep editing</Button>
          <Button type="button" variant="outline" @click="emit('close')">Discard changes</Button>
        </div>
      </div>

      <form class="flex min-h-0 flex-1 flex-col" novalidate @submit.prevent="submit">
        <div class="flex-1 space-y-5 overflow-y-auto p-5">
          <!-- Account fields (add patient only) -->
          <template v-if="editor.mode === 'account'">
            <div class="space-y-1.5">
              <Label for="account-name">Full name</Label>
              <Input id="account-name" v-model="editor.fullName" type="text" maxlength="100" :aria-invalid="!!errors['account-name']" />
              <p v-if="errors['account-name']" class="text-sm text-destructive">{{ errors['account-name'] }}</p>
            </div>
            <div class="space-y-1.5">
              <Label for="account-email">Email address (lowercase)</Label>
              <Input id="account-email" v-model="editor.email" type="email" :aria-invalid="!!errors['account-email']" />
              <p v-if="errors['account-email']" class="text-sm text-destructive">{{ errors['account-email'] }}</p>
            </div>
          </template>

          <div class="space-y-1.5">
            <Label for="editor-birth-date">Date of birth</Label>
            <DateOfBirthPicker id="editor-birth-date" v-model="editor.form.date_of_birth" />
            <p v-if="errors['editor-birth-date']" class="text-sm text-destructive">{{ errors['editor-birth-date'] }}</p>
          </div>

          <div class="grid gap-5 sm:grid-cols-2">
            <div class="space-y-1.5">
              <Label for="editor-height">Height (cm)</Label>
              <Input id="editor-height" v-model="editor.form.height_cm" type="number" min="50" max="250" step="0.1" placeholder="e.g. 175" :aria-invalid="!!errors['editor-height']" />
              <p v-if="errors['editor-height']" class="text-sm text-destructive">{{ errors['editor-height'] }}</p>
            </div>
            <div class="space-y-1.5">
              <Label for="editor-weight">Weight (kg)</Label>
              <Input id="editor-weight" v-model="editor.form.weight_kg" type="number" min="10" max="400" step="0.1" placeholder="e.g. 70" :aria-invalid="!!errors['editor-weight']" />
              <p v-if="errors['editor-weight']" class="text-sm text-destructive">{{ errors['editor-weight'] }}</p>
            </div>
          </div>

          <div class="space-y-1.5">
            <Label for="editor-activity">Activity level</Label>
            <ActivityLevelSelect id="editor-activity" :model-value="editor.form.activity_level" @update:model-value="editor.form.activity_level = $event" />
            <p v-if="errors['editor-activity']" class="text-sm text-destructive">{{ errors['editor-activity'] }}</p>
          </div>

          <div class="space-y-1.5">
            <Label for="editor-goal">Dietary goal</Label>
            <select
              id="editor-goal"
              v-model="editor.form.dietary_goal"
              class="h-10 w-full rounded-lg border border-input bg-white px-3 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring"
              :aria-invalid="!!errors['editor-goal']"
            >
              <option value="">Select a goal</option>
              <option v-for="(label, value) in GOAL_LABELS" :key="value" :value="value">{{ label }}</option>
            </select>
            <p v-if="errors['editor-goal']" class="text-sm text-destructive">{{ errors['editor-goal'] }}</p>
          </div>

          <div class="space-y-1.5">
            <NoneOrTextField
              id="editor-allergies"
              label="Allergies"
              checkbox-label="No known allergies"
              helper="List them, or tick the box if there are none."
              :text-value="editor.form.allergies"
              :none-value="editor.form.allergies_none"
              @update:text-value="editor.form.allergies = $event"
              @update:none-value="editor.form.allergies_none = $event"
            />
            <p v-if="errors['editor-allergies']" class="text-sm text-destructive">{{ errors['editor-allergies'] }}</p>
          </div>

          <div class="space-y-1.5">
            <NoneOrTextField
              id="editor-conditions"
              label="Medical conditions"
              checkbox-label="No known medical conditions"
              helper="Describe them, or tick the box if there are none."
              :text-value="editor.form.medical_conditions"
              :none-value="editor.form.medical_conditions_none"
              @update:text-value="editor.form.medical_conditions = $event"
              @update:none-value="editor.form.medical_conditions_none = $event"
            />
            <p v-if="errors['editor-conditions']" class="text-sm text-destructive">{{ errors['editor-conditions'] }}</p>
          </div>

          <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">{{ error }}</p>
        </div>

        <SheetFooter class="flex-row justify-end gap-2 border-t border-border p-4">
          <Button type="button" variant="outline" :disabled="saving" @click="requestClose">Cancel</Button>
          <Button type="submit" :disabled="saving">{{ submitLabel }}</Button>
        </SheetFooter>
      </form>
    </SheetContent>
  </Sheet>
</template>
