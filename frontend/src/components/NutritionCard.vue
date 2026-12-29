<script setup>
// KAN-103: the nutrition estimate on a patient's page, from the saved profile. Nothing here is saved.
// App.vue owns the request. The profile does not store the sex the equation needs, so the dietitian chooses it.
import { computed } from 'vue'
import { Button } from '@/components/ui/button'
import NutritionEstimate from '@/components/NutritionEstimate.vue'
import { conditionsView, goalLabel } from '@/lib/patientFormat'
import { SEX_OPTIONS, activityText, estimateInputs } from '@/lib/nutrition'

const props = defineProps({
  hasProfile: { type: Boolean, required: true },
  // The saved profile, or null when there is none or it has not loaded.
  profile: { type: Object, default: null },
  profileLoading: { type: Boolean, default: false },
  profileError: { type: String, default: '' },
  // 'male', 'female', or '' when nothing is chosen.
  sex: { type: String, default: '' },
  // { inputs, result }: the values that were sent and the API's estimate for them. Null before a request.
  estimate: { type: Object, default: null },
  busy: { type: Boolean, default: false },
  error: { type: String, default: '' },
})

const emit = defineEmits(['update:sex', 'submit', 'edit', 'retry'])

const chosenSex = computed({
  get: () => props.sex,
  set: (value) => emit('update:sex', value),
})

const check = computed(() => (props.profile ? estimateInputs(props.profile) : null))

const state = computed(() => {
  if (props.profileLoading) return 'loading'
  if (props.profileError) return 'failed'
  if (!props.hasProfile) return 'no-profile'
  return check.value?.status ?? 'failed'
})

const status = computed(() => {
  if (props.busy) return 'Getting estimate...'
  return props.estimate ? 'Estimate ready.' : ''
})

const goalNote = computed(() => {
  const goal = props.profile?.dietary_goal
  return goal === 'weight_loss' || goal === 'weight_gain'
    ? `This patient's goal is to ${goalLabel(goal).toLowerCase()}. The estimate is not adjusted for that goal.`
    : ''
})
</script>

<template>
  <section class="mt-4 rounded-xl border border-border bg-white p-5" aria-labelledby="nutrition-card-title">
    <h3 id="nutrition-card-title" class="text-[15px] font-semibold text-foreground">Nutrition requirements</h3>

    <div v-if="state === 'loading'" class="mt-3" role="status">
      <p class="mb-3 text-sm text-muted-foreground">Loading patient profile...</p>
      <div class="h-24 animate-pulse rounded-lg bg-muted" aria-hidden="true" />
    </div>

    <div v-else-if="state === 'failed'" class="mt-3 rounded-lg bg-destructive-soft p-3" role="alert">
      <p class="text-sm text-destructive">{{ profileError || 'Unable to load this patient\'s profile.' }}</p>
      <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
    </div>

    <p v-else-if="state === 'no-profile'" class="mt-2 text-sm text-muted-foreground">
      Complete this patient's profile to see an estimate.
    </p>

    <template v-else-if="state === 'missing'">
      <p class="mt-2 text-sm text-foreground">
        An estimate needs these profile fields: {{ check.missing.join(', ') }}.
      </p>
      <Button type="button" variant="outline" class="mt-3" aria-label="Edit profile to add the missing fields" @click="emit('edit')">
        Edit profile
      </Button>
    </template>

    <p v-else-if="state === 'conditions'" class="mt-2 text-sm text-foreground">
      No estimate is shown because this profile lists medical conditions: {{ conditionsView(profile).text }}.
      The estimate is only for generally healthy adults.
    </p>

    <template v-else>
      <p class="mt-1 text-sm text-muted-foreground">
        An estimate from the saved profile. It is not saved and does not change the patient's record.
      </p>
      <form class="mt-4" @submit.prevent="emit('submit')">
        <fieldset class="min-w-0">
          <legend class="mb-1.5 text-[13.5px] font-medium text-foreground">Sex used in the equation</legend>
          <div class="grid gap-2 sm:max-w-sm sm:grid-cols-2">
            <label
              v-for="option in SEX_OPTIONS"
              :key="option.value"
              class="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-input bg-white px-3 py-2 text-sm text-foreground has-[:checked]:border-primary has-[:checked]:bg-accent has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring"
            >
              <input
                v-model="chosenSex"
                type="radio"
                name="patient-estimate-sex"
                :value="option.value"
                required
                class="size-4 shrink-0 accent-primary outline-none"
              />
              {{ option.label }}
            </label>
          </div>
          <p class="mt-1.5 text-sm text-muted-foreground">The profile does not store this, so choose it each time.</p>
        </fieldset>
        <p v-if="error" class="mt-3 rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ error }}</p>
        <Button type="submit" class="mt-4" :disabled="busy">{{ busy ? 'Getting estimate...' : 'Get estimate' }}</Button>
      </form>
      <p class="sr-only" role="status">{{ status }}</p>

      <div v-if="estimate" class="mt-5 border-t border-border pt-5">
        <NutritionEstimate :result="estimate.result" :activity-level="estimate.inputs.activity_level" />
        <p class="mt-3 text-sm text-muted-foreground">
          Based on: {{ estimate.inputs.age }} years, {{ estimate.inputs.height_cm }} cm, {{ estimate.inputs.weight_kg }} kg,
          activity {{ activityText(estimate.inputs.activity_level).toLowerCase() }}.
        </p>
        <p v-if="goalNote" class="mt-1 text-sm text-muted-foreground">{{ goalNote }}</p>
      </div>
    </template>
  </section>
</template>
