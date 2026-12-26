<script setup>
// One patient's page. It shows the saved profile and an empty meal plan card.
// App.vue supplies the patient row and handles going back, editing and completing the profile.
import { computed, nextTick, onMounted, ref } from 'vue'
import { CalendarDays } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import EmptyState from '@/components/EmptyState.vue'
import { initialsOf } from '@/lib/initials'
import { activityLabel, ageFrom, answerView, bmiFrom, goalLabel, longDate } from '@/lib/patientFormat'

const props = defineProps({
  // { patient_id, full_name, patient_number, has_profile, profile }
  row: { type: Object, required: true },
  // Success message after a save, shown above the card.
  notice: { type: String, default: '' },
})

const emit = defineEmits(['back', 'edit', 'complete'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const profile = computed(() => props.row.profile)
const age = computed(() => ageFrom(profile.value?.date_of_birth))
const allergies = computed(() => answerView(profile.value?.allergies, props.row.has_profile))
const conditions = computed(() => answerView(profile.value?.medical_conditions, props.row.has_profile))
const bmi = computed(() => bmiFrom(profile.value?.height_cm, profile.value?.weight_kg))

function valueOrNotSet(value, suffix = '') {
  return value ? `${value}${suffix}` : 'Not set'
}
</script>

<template>
  <section class="mx-auto max-w-[900px]">
    <button
      type="button"
      class="mb-3 text-sm font-medium text-primary hover:underline focus-visible:outline-2 focus-visible:outline-ring"
      @click="emit('back')"
    >
      &larr; Back to patients
    </button>

    <p v-if="notice" class="mb-3 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ notice }}</p>

    <!-- Header card -->
    <article class="rounded-xl border border-border bg-white p-5">
      <div class="flex flex-wrap items-start gap-4">
        <span class="grid size-14 flex-none place-items-center rounded-full bg-accent text-lg font-semibold text-accent-foreground" aria-hidden="true">
          {{ initialsOf(row.full_name) }}
        </span>
        <div class="min-w-0 flex-1">
          <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold text-foreground outline-none">{{ row.full_name }}</h2>
          <p class="text-sm text-muted-foreground">
            Patient #{{ row.patient_number }}<span v-if="age !== null">, {{ age }} years</span><span v-if="profile?.date_of_birth">, born {{ longDate(profile.date_of_birth) }}</span>
          </p>
        </div>
      </div>

      <template v-if="row.has_profile">
        <dl class="mt-5 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-border pt-5 text-sm sm:grid-cols-3">
          <div>
            <dt class="text-muted-foreground">Goal</dt>
            <dd class="mt-0.5 font-medium text-foreground">{{ goalLabel(profile?.dietary_goal) || 'Not set' }}</dd>
          </div>
          <div>
            <dt class="text-muted-foreground">Activity</dt>
            <dd class="mt-0.5 font-medium text-foreground">{{ activityLabel(profile?.activity_level) || 'Not set' }}</dd>
          </div>
          <div>
            <dt class="text-muted-foreground">Height</dt>
            <dd class="mt-0.5 font-medium text-foreground">{{ valueOrNotSet(profile?.height_cm, ' cm') }}</dd>
          </div>
          <div>
            <dt class="text-muted-foreground">Weight</dt>
            <dd class="mt-0.5 font-medium text-foreground">{{ valueOrNotSet(profile?.weight_kg, ' kg') }}</dd>
          </div>
          <div>
            <dt class="text-muted-foreground">BMI</dt>
            <dd class="mt-0.5 font-medium text-foreground">{{ bmi || 'Not set' }}</dd>
          </div>
        </dl>

        <div class="mt-5 grid gap-4 border-t border-border pt-5 text-sm">
          <div>
            <p class="text-muted-foreground">Allergies</p>
            <span
              v-if="allergies.kind === 'text'"
              class="mt-1 inline-block max-w-full rounded-md bg-destructive-soft px-2 py-0.5 font-medium text-destructive break-words"
            >{{ allergies.text }}</span>
            <p v-else class="mt-0.5 text-foreground">{{ allergies.text }}</p>
          </div>
          <div>
            <p class="text-muted-foreground">Medical conditions</p>
            <p class="mt-0.5 whitespace-pre-line text-foreground">{{ conditions.text }}</p>
          </div>
        </div>
        <div class="mt-5 flex justify-end border-t border-border pt-5">
          <Button type="button" variant="outline" @click="emit('edit')">Edit profile</Button>
        </div>
      </template>
      <p v-else class="mt-5 border-t border-border pt-5 text-sm text-muted-foreground">
        This patient has an account but no profile yet. Their goal, measurements and allergies appear here once it is complete.
      </p>
    </article>

    <!-- Meal plan card -->
    <section class="mt-4 rounded-xl border border-border bg-white">
      <EmptyState
        :icon="CalendarDays"
        title="No meal plan yet"
        :text="row.has_profile
          ? 'Meal plans for this patient will appear here.'
          : 'Complete this patient\'s profile before a meal plan can be written.'"
      >
        <Button v-if="!row.has_profile" type="button" @click="emit('complete')">Complete profile</Button>
      </EmptyState>
    </section>
  </section>
</template>
