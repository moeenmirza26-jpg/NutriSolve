<script setup>
// The signed-in home screen. Each role sees its own content, using only data the API returns.
import { computed } from 'vue'
import { Button } from '@/components/ui/button'
import { initialsOf } from '@/lib/initials'

const props = defineProps({
  role: { type: String, default: '' },
  userName: { type: String, default: '' },
  roster: { type: Array, default: () => [] },
  rosterLoading: { type: Boolean, default: false },
  rosterError: { type: String, default: '' },
  // True for a patient whose profile has loaded and is empty.
  patientProfileMissing: { type: Boolean, default: false },
})

const emit = defineEmits(['open-patient', 'open-profile'])

// Patients without a profile come first, so the dietitian sees what needs doing.
const sortedRoster = computed(() =>
  [...(props.roster ?? [])].sort((a, b) => Number(a.has_profile) - Number(b.has_profile))
)
const patientCount = computed(() => (props.roster ?? []).length)
</script>

<template>
  <div class="mx-auto max-w-[900px]">
    <h2 class="text-[22px] font-semibold text-foreground">Welcome, {{ userName }}</h2>

    <!-- Dietitian: assigned patients -->
    <section v-if="role === 'dietitian'" class="mt-5 rounded-xl border border-border bg-white p-4">
      <h3 class="text-[15px] font-semibold text-foreground">Your patients</h3>
      <p v-if="rosterLoading" class="mt-2 text-sm text-muted-foreground" role="status">Loading patients...</p>
      <p v-else-if="rosterError" class="mt-2 text-sm text-destructive" role="alert">{{ rosterError }}</p>
      <template v-else>
        <p class="mt-1 text-sm text-muted-foreground">
          {{ patientCount }} {{ patientCount === 1 ? 'patient' : 'patients' }} assigned to you
        </p>
        <ul v-if="patientCount" class="mt-3 divide-y divide-border">
          <li v-for="item in sortedRoster" :key="item.patient_id">
            <button
              type="button"
              class="flex w-full items-center gap-3 rounded-lg py-3 text-left transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
              @click="emit('open-patient', item.patient_id)"
            >
              <span class="grid size-9 flex-none place-items-center rounded-full bg-accent text-sm font-semibold text-accent-foreground">
                {{ initialsOf(item.full_name) }}
              </span>
              <span class="min-w-0 flex-1">
                <span class="block font-medium text-foreground">{{ item.full_name }}</span>
                <span class="block text-sm text-muted-foreground">Patient #{{ item.patient_number }}</span>
              </span>
              <span v-if="!item.has_profile" class="rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning">
                Complete profile
              </span>
            </button>
          </li>
        </ul>
        <p v-else class="mt-2 text-sm text-muted-foreground">No assigned patients yet.</p>
      </template>
    </section>

    <!-- Patient without a profile: fill it in first -->
    <section v-else-if="role === 'patient' && patientProfileMissing" class="mt-5 rounded-xl border border-border bg-white p-5">
      <h3 class="text-[15px] font-semibold text-foreground">Fill in your profile first</h3>
      <p class="mt-1 text-sm text-muted-foreground">Add your details and allergies so your dietitian has them.</p>
      <Button type="button" class="mt-4" @click="emit('open-profile')">Fill in my profile</Button>
    </section>

    <!-- Patient: plan not ready yet -->
    <section v-else-if="role === 'patient'" class="mt-5 rounded-xl border border-border bg-white p-5">
      <h3 class="text-[15px] font-semibold text-foreground">Your meal plan is not ready yet</h3>
      <p class="mt-1 text-sm text-muted-foreground">Your dietitian will show your plan here once it is approved.</p>
      <Button type="button" class="mt-4" @click="emit('open-profile')">Go to My profile</Button>
    </section>

    <!-- Administrator: short welcome -->
    <section v-else class="mt-5 rounded-xl border border-border bg-white p-5">
      <p class="text-sm text-muted-foreground">Choose a section from the menu to get started.</p>
    </section>
  </div>
</template>
