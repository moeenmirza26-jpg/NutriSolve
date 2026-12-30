<script setup>
// The patient's own profile, as a reading view. Editing happens in PatientForm, opened by App.vue.
// Empty states: loading, an error with "Try again" (never an empty form), and a welcome when there is no profile yet.
import { computed, nextTick, onMounted, ref } from 'vue'
import { UserRound } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import EmptyState from '@/components/EmptyState.vue'
import { activityLabel, ageFrom, allergiesView, conditionsView, goalLabel } from '@/lib/patientFormat'

const props = defineProps({
  // The saved profile from the API, or null when there is none.
  profile: { type: Object, default: null },
  name: { type: String, default: '' },
  patientNumber: { type: Number, default: null },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  notice: { type: String, default: '' },
})

const emit = defineEmits(['edit', 'fill', 'retry'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const age = computed(() => ageFrom(props.profile?.date_of_birth))
const allergies = computed(() => allergiesView(props.profile))
const conditions = computed(() => conditionsView(props.profile))

function measured(value, unit) {
  return value == null ? 'Not set' : `${value} ${unit}`
}
</script>

<template>
  <section class="mx-auto max-w-[760px]">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold text-foreground outline-none">My profile</h2>
        <p class="mt-1 text-sm text-muted-foreground">Check that these details are right. Your dietitian uses them.</p>
      </div>
      <Button v-if="profile" type="button" variant="outline" @click="emit('edit')">Edit</Button>
    </div>

    <p v-if="notice" class="mt-4 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ notice }}</p>

    <!-- Loading -->
    <div v-if="loading" class="mt-5" role="status" aria-live="polite">
      <p class="mb-3 text-sm text-muted-foreground">Loading your profile...</p>
      <div class="grid gap-3">
        <div class="h-20 animate-pulse rounded-xl bg-muted" aria-hidden="true" />
        <div class="h-64 animate-pulse rounded-xl bg-muted" aria-hidden="true" />
      </div>
    </div>

    <!-- Error: never show an empty form in its place -->
    <div v-else-if="error && !profile" class="mt-5 rounded-xl border border-destructive/30 bg-destructive-soft p-4" role="alert">
      <p class="text-sm text-destructive">{{ error }}</p>
      <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
    </div>

    <!-- No profile yet -->
    <div v-else-if="!profile" class="mt-5">
      <EmptyState
        :icon="UserRound"
        title="Welcome to NutriSolve"
        text="Fill in your profile so your dietitian can see your details and allergies."
      >
        <Button type="button" @click="emit('fill')">Fill in my profile</Button>
      </EmptyState>
    </div>

    <!-- Saved profile -->
    <div v-else class="mt-5 grid gap-4">
      <article class="rounded-xl border border-border bg-white p-5">
        <h3 class="text-[15px] font-semibold text-foreground">Allergies</h3>
        <span
          v-if="allergies.kind === 'text'"
          class="mt-2 inline-block max-w-full rounded-md bg-destructive-soft px-2.5 py-1 text-sm font-medium text-destructive break-words"
        >{{ allergies.text }}</span>
        <p v-else class="mt-2 text-sm text-muted-foreground">{{ allergies.text }}</p>
      </article>

      <article class="rounded-xl border border-border bg-white p-5">
        <h3 class="text-[15px] font-semibold text-foreground">About me</h3>
        <dl class="mt-2 divide-y divide-border text-sm">
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Name</dt>
            <dd class="text-right font-medium text-foreground">{{ name }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Patient number</dt>
            <dd class="text-right font-medium text-foreground">{{ patientNumber ? `#${patientNumber}` : 'Not set' }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Age</dt>
            <dd class="text-right font-medium text-foreground">{{ age === null ? 'Not set' : `${age} years` }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Height</dt>
            <dd class="text-right font-medium text-foreground">{{ measured(profile.height_cm, 'cm') }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Weight</dt>
            <dd class="text-right font-medium text-foreground">{{ measured(profile.weight_kg, 'kg') }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Activity</dt>
            <dd class="text-right font-medium text-foreground">{{ activityLabel(profile.activity_level) || 'Not set' }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Goal</dt>
            <dd class="text-right font-medium text-foreground">{{ goalLabel(profile.dietary_goal) || 'Not set' }}</dd>
          </div>
          <div class="flex justify-between gap-4 py-3">
            <dt class="text-muted-foreground">Medical conditions</dt>
            <dd class="max-w-[60%] text-right whitespace-pre-line text-foreground" :class="conditions.kind === 'text' ? 'font-medium' : 'text-muted-foreground'">{{ conditions.text }}</dd>
          </div>
        </dl>
      </article>
    </div>

    <!-- Food preferences load on their own, so they show whatever the state of the profile. -->
    <slot name="preferences" />
  </section>
</template>
