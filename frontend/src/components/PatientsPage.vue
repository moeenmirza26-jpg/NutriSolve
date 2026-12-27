<script setup>
// The dietitian's patient list. A table on wide screens and stacked rows on phones.
// App.vue loads the data and keeps the search and filter, so they survive a visit to a patient.
import { computed, nextTick, onMounted, ref } from 'vue'
import { Search, Users } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import EmptyState from '@/components/EmptyState.vue'
import { initialsOf } from '@/lib/initials'
import { ageFrom, answerView, goalLabel } from '@/lib/patientFormat'
import { inviteStatusLabel } from '@/invite.js'

const props = defineProps({
  // Each row: { patient_id, full_name, patient_number, has_profile, profile }. profile is null without a profile.
  rows: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  search: { type: String, default: '' },
  filter: { type: String, default: 'all' },
  // A success message, such as "Patient profile created."
  notice: { type: String, default: '' },
})

const emit = defineEmits(['update:search', 'update:filter', 'open', 'add', 'retry', 'show-all'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'needs', label: 'Needs profile' },
]

const needsProfileCount = computed(() => props.rows.filter((row) => !row.has_profile).length)

// Name or patient number. A leading "#" is ignored, so "#5" finds patient 5.
const visibleRows = computed(() => {
  const query = props.search.trim().toLowerCase().replace(/^#/, '')
  return props.rows.filter((row) => {
    if (props.filter === 'needs' && row.has_profile) return false
    if (!query) return true
    return row.full_name.toLowerCase().includes(query) || String(row.patient_number).includes(query)
  })
})

const hasSearchOrFilter = computed(() => props.search.trim() !== '' || props.filter !== 'all')

function ageOf(row) {
  const age = ageFrom(row.profile?.date_of_birth)
  return age === null ? '—' : `${age} years`
}

function goalOf(row) {
  return row.has_profile ? goalLabel(row.profile?.dietary_goal) || 'Not set' : 'Not set'
}

function weightOf(row) {
  const weight = row.profile?.weight_kg
  return weight ? `${Number(weight)} kg` : '—'
}

function allergyOf(row) {
  return answerView(row.profile?.allergies, row.has_profile)
}

// KAN-106: a small label for invites that need attention. Accepted and missing invites get no label.
function inviteLabelOf(row) {
  return inviteStatusLabel(row.invite_status)
}

function inviteToneOf(row) {
  return row.invite_status === 'pending' ? 'bg-muted text-muted-foreground' : 'bg-warning-soft text-warning'
}
</script>

<template>
  <section class="mx-auto max-w-[1100px]">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold text-foreground outline-none">Patients</h2>
        <p v-if="!loading && !error" class="mt-1 text-sm text-muted-foreground">
          {{ rows.length }} {{ rows.length === 1 ? 'patient' : 'patients' }}, {{ needsProfileCount }} need a profile
        </p>
      </div>
      <Button type="button" @click="emit('add')">Add patient</Button>
    </div>

    <p v-if="notice" class="mt-3 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ notice }}</p>

    <div class="mt-4 flex flex-wrap items-center gap-3">
      <div class="relative min-w-0 flex-1 sm:max-w-xs">
        <Search :size="16" class="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
        <Input
          type="search"
          aria-label="Search by name or patient number"
          placeholder="Name or number"
          class="pl-9"
          :model-value="search"
          @update:model-value="emit('update:search', $event)"
        />
      </div>
      <div role="group" aria-label="Filter patients" class="flex rounded-lg bg-muted p-1 text-sm">
        <button
          v-for="option in FILTERS"
          :key="option.id"
          type="button"
          :aria-pressed="filter === option.id"
          class="h-8 rounded-md px-3 font-medium text-muted-foreground focus-visible:outline-2 focus-visible:outline-ring"
          :class="filter === option.id ? 'bg-white text-foreground shadow-xs' : ''"
          @click="emit('update:filter', option.id)"
        >
          {{ option.label }}
        </button>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="mt-4" role="status" aria-live="polite">
      <p class="mb-3 text-sm text-muted-foreground">Loading patients...</p>
      <div class="grid gap-2">
        <div v-for="n in 3" :key="n" class="h-14 animate-pulse rounded-lg bg-muted" aria-hidden="true" />
      </div>
    </div>

    <!-- Error -->
    <div v-else-if="error" class="mt-4 rounded-xl border border-destructive/30 bg-destructive-soft p-4" role="alert">
      <p class="text-sm text-destructive">{{ error }}</p>
      <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
    </div>

    <!-- No patients at all -->
    <div v-else-if="rows.length === 0" class="mt-4">
      <EmptyState :icon="Users" title="No patients yet" text="Add a patient to start their profile.">
        <Button type="button" @click="emit('add')">Add patient</Button>
      </EmptyState>
    </div>

    <!-- No search results -->
    <div v-else-if="visibleRows.length === 0" class="mt-4">
      <EmptyState :icon="Search" title="No patients match" text="Try another name or number, or show all patients.">
        <Button v-if="hasSearchOrFilter" type="button" variant="outline" @click="emit('show-all')">Show all patients</Button>
      </EmptyState>
    </div>

    <template v-else>
      <!-- Wide screens: table -->
      <div class="mt-4 hidden overflow-hidden rounded-xl border border-border bg-white lg:block">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Patient</TableHead>
              <TableHead>Next step</TableHead>
              <TableHead>Goal</TableHead>
              <TableHead>Allergies</TableHead>
              <TableHead class="text-right">Weight</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="row in visibleRows" :key="row.patient_id" class="cursor-pointer transition-colors hover:bg-muted/50" @click="emit('open', row.patient_id)">
              <TableCell>
                <div class="flex items-center gap-3">
                  <span class="grid size-9 flex-none place-items-center rounded-full bg-accent text-sm font-semibold text-accent-foreground" aria-hidden="true">
                    {{ initialsOf(row.full_name) }}
                  </span>
                  <div class="min-w-0">
                    <button
                      type="button"
                      class="block max-w-full truncate text-left font-medium text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-ring"
                      @click.stop="emit('open', row.patient_id)"
                    >
                      {{ row.full_name }}
                    </button>
                    <span class="block text-sm text-muted-foreground">Patient #{{ row.patient_number }}, {{ ageOf(row) }}</span>
                    <span
                      v-if="inviteLabelOf(row)"
                      class="mt-1 inline-block rounded-md px-2 py-0.5 text-xs font-medium"
                      :class="inviteToneOf(row)"
                    >{{ inviteLabelOf(row) }}</span>
                  </div>
                </div>
              </TableCell>
              <TableCell>
                <span v-if="!row.has_profile" class="rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning">Complete profile</span>
                <span v-else class="text-muted-foreground">—</span>
              </TableCell>
              <TableCell>{{ goalOf(row) }}</TableCell>
              <TableCell class="max-w-[220px]">
                <span
                  v-if="allergyOf(row).kind === 'text'"
                  class="block truncate rounded-md bg-destructive-soft px-2 py-0.5 text-xs font-medium text-destructive"
                  :title="allergyOf(row).text"
                >{{ allergyOf(row).text }}</span>
                <span v-else class="text-muted-foreground">{{ allergyOf(row).text }}</span>
              </TableCell>
              <TableCell class="text-right">{{ weightOf(row) }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>

      <!-- Narrow screens: stacked rows -->
      <ul class="mt-4 grid gap-3 lg:hidden">
        <li
          v-for="row in visibleRows"
          :key="row.patient_id"
          class="rounded-xl border border-border bg-white p-4 motion-safe:transition-shadow hover:shadow-sm"
        >
          <div class="flex items-start gap-3">
            <span class="grid size-10 flex-none place-items-center rounded-full bg-accent text-sm font-semibold text-accent-foreground" aria-hidden="true">
              {{ initialsOf(row.full_name) }}
            </span>
            <div class="min-w-0 flex-1">
              <button
                type="button"
                class="block max-w-full truncate text-left font-medium text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-ring"
                @click="emit('open', row.patient_id)"
              >
                {{ row.full_name }}
              </button>
              <span class="block text-sm text-muted-foreground">Patient #{{ row.patient_number }}, {{ ageOf(row) }}</span>
              <span
                v-if="inviteLabelOf(row)"
                class="mt-1 inline-block rounded-md px-2 py-0.5 text-xs font-medium"
                :class="inviteToneOf(row)"
              >{{ inviteLabelOf(row) }}</span>
              <span v-if="!row.has_profile" class="mt-2 inline-block rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning">Complete profile</span>
            </div>
          </div>
          <dl class="mt-3 grid grid-cols-2 gap-2 text-sm">
            <div>
              <dt class="text-muted-foreground">Goal</dt>
              <dd class="text-foreground">{{ goalOf(row) }}</dd>
            </div>
            <div>
              <dt class="text-muted-foreground">Weight</dt>
              <dd class="text-foreground">{{ weightOf(row) }}</dd>
            </div>
          </dl>
          <div class="mt-3">
            <span
              v-if="allergyOf(row).kind === 'text'"
              class="block truncate rounded-md bg-destructive-soft px-2 py-0.5 text-xs font-medium text-destructive"
              :title="allergyOf(row).text"
            >Allergies: {{ allergyOf(row).text }}</span>
            <span v-else class="text-sm text-muted-foreground">Allergies: {{ allergyOf(row).text }}</span>
          </div>
        </li>
      </ul>
    </template>
  </section>
</template>
