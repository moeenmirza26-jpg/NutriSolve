<script setup>
// KAN-104: the weight goal choice on the patient form. Three radio buttons, so only one can be chosen.
// An older profile can have a saved goal that is not one of the three (general_health). It is shown in a
// note and kept as it is until the user picks another goal.
import { computed, nextTick, ref } from 'vue'
import { Button } from '@/components/ui/button'
import { GOAL_OPTIONS, goalLabel } from '@/lib/patientFormat'

const props = defineProps({
  // Also the id of the first radio button, so the form can focus it when the goal is missing.
  id: { type: String, required: true },
  // A saved goal value, or '' when nothing is chosen yet.
  modelValue: { type: String, default: '' },
  error: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const chosen = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value),
})

// The goal the form opened with, when it is not one of the three choices. Otherwise ''.
const openedWith = props.modelValue
const otherGoal = GOAL_OPTIONS.some((option) => option.value === openedWith) ? '' : openedWith
const otherGoalLabel = goalLabel(otherGoal) || otherGoal
const replacingOther = computed(() => otherGoal !== '' && props.modelValue !== otherGoal)

const describedBy = computed(() =>
  [otherGoal && `${props.id}-note`, props.error && `${props.id}-error`].filter(Boolean).join(' ') || undefined
)

const group = ref(null)

// The button disappears when it is used, so focus moves to the first choice.
async function keepOtherGoal() {
  emit('update:modelValue', otherGoal)
  await nextTick()
  group.value?.querySelector('input')?.focus()
}
</script>

<template>
  <fieldset
    ref="group"
    role="radiogroup"
    class="min-w-0"
    aria-required="true"
    :aria-labelledby="`${id}-legend`"
    :aria-describedby="describedBy"
    :aria-invalid="!!error"
  >
    <legend :id="`${id}-legend`" class="mb-1.5 text-[13.5px] font-medium text-foreground">Weight goal</legend>
    <div class="grid gap-2 sm:grid-cols-3">
      <label
        v-for="(option, index) in GOAL_OPTIONS"
        :key="option.value"
        class="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-input bg-white px-3 py-2 text-sm text-foreground has-[:checked]:border-primary has-[:checked]:bg-accent has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring"
      >
        <input
          :id="index === 0 ? id : `${id}-${option.value}`"
          v-model="chosen"
          type="radio"
          :name="id"
          :value="option.value"
          class="size-4 shrink-0 accent-primary outline-none"
        />
        {{ option.label }}
      </label>
    </div>
    <div v-if="otherGoal" class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-2">
      <p :id="`${id}-note`" class="text-sm text-muted-foreground" role="status">
        Saved goal: {{ otherGoalLabel }}.
        {{ replacingOther ? 'Saving will replace it.' : 'It stays unless you choose another goal.' }}
      </p>
      <Button v-if="replacingOther" type="button" variant="outline" size="sm" @click="keepOtherGoal">
        Keep {{ otherGoalLabel }}
      </Button>
    </div>
    <p v-if="error" :id="`${id}-error`" class="mt-1.5 text-sm text-destructive">{{ error }}</p>
  </fieldset>
</template>
