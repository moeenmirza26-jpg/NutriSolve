<script setup>
// One patient's page. It shows the saved profile and an empty meal plan card.
// App.vue supplies the patient row and handles going back, editing and completing the profile.
import { computed, nextTick, onMounted, ref } from 'vue'
import { CalendarDays } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import EmptyState from '@/components/EmptyState.vue'
import { initialsOf } from '@/lib/initials'
import { activityLabel, ageFrom, allergiesView, bmiFrom, conditionsView, goalLabel, longDate } from '@/lib/patientFormat'

const props = defineProps({
  // { patient_id, full_name, patient_number, has_profile, profile }
  row: { type: Object, required: true },
  // Success message after a save, shown above the card.
  notice: { type: String, default: '' },
  // KAN-106: the invite card. inviteBusy disables its buttons while a request is running.
  inviteBusy: { type: Boolean, default: false },
  inviteNotice: { type: String, default: '' },
  inviteError: { type: String, default: '' },
})

// 'resend' sends the email as a string: '' means the address already on the account.
const emit = defineEmits(['back', 'edit', 'complete', 'resend'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const profile = computed(() => props.row.profile)
const age = computed(() => ageFrom(profile.value?.date_of_birth))
const allergies = computed(() => allergiesView(profile.value))
const conditions = computed(() => conditionsView(profile.value))
const bmi = computed(() => bmiFrom(profile.value?.height_cm, profile.value?.weight_kg))

function valueOrNotSet(value, suffix = '') {
  return value ? `${value}${suffix}` : 'Not set'
}

// KAN-106: the invite card shows only while the invite needs attention. Accepted and missing invites hide it.
const INVITE_TEXT = {
  pending: 'Invite sent. The patient has not set a password yet.',
  expired: 'This link has expired. Send a new invite to continue.',
  failed: 'The invite email could not be sent. Resend to try again.',
}
const inviteText = computed(() => INVITE_TEXT[props.row.invite_status] ?? '')

const changingEmail = ref(false)
const newEmail = ref('')
function sendToNewEmail() {
  emit('resend', newEmail.value.trim())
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

    <slot name="preferences" />

    <slot name="nutrition" />

    <!-- Invite card -->
    <section v-if="inviteText" class="mt-4 rounded-xl border border-border bg-white p-5" aria-labelledby="invite-card-title">
      <h3 id="invite-card-title" class="text-[15px] font-semibold text-foreground">Sign-in invite</h3>
      <p class="mt-1 text-sm text-foreground">{{ inviteText }}</p>
      <p class="mt-2 text-sm text-muted-foreground">Email: <span class="break-all text-foreground">{{ row.email }}</span></p>

      <p v-if="inviteNotice" class="mt-3 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ inviteNotice }}</p>
      <p v-if="inviteError" class="mt-3 rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ inviteError }}</p>

      <div class="mt-4 flex flex-wrap gap-2">
        <Button type="button" :disabled="inviteBusy" @click="emit('resend', '')">
          {{ inviteBusy ? 'Sending...' : 'Resend invite' }}
        </Button>
        <Button
          type="button"
          variant="outline"
          :disabled="inviteBusy"
          aria-controls="change-invite-email"
          :aria-expanded="changingEmail ? 'true' : 'false'"
          @click="changingEmail = !changingEmail"
        >
          Change email
        </Button>
      </div>

      <form v-if="changingEmail" id="change-invite-email" novalidate class="mt-4 grid gap-3 sm:max-w-sm" @submit.prevent="sendToNewEmail">
        <div class="grid gap-1.5">
          <Label for="new-invite-email">New email address</Label>
          <Input
            id="new-invite-email"
            type="email"
            autocomplete="off"
            :model-value="newEmail"
            @update:model-value="newEmail = $event"
          />
        </div>
        <Button type="submit" :disabled="inviteBusy || !newEmail.trim()">Send to new email</Button>
      </form>
    </section>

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
