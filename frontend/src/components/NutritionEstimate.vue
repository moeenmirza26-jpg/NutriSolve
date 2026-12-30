<script setup>
// KAN-103: one nutrition estimate with its units and assumptions. Used by the Calculator and the patient page.
// Every number comes from the API and is shown as it was sent.
import { activityText } from '@/lib/nutrition'

defineProps({
  // The reply from /nutrition/estimate, checked by readEstimate.
  result: { type: Object, required: true },
  // The activity level that was sent for this result.
  activityLevel: { type: String, required: true },
})

const RANGES = [
  { key: 'carbohydrates', label: 'Carbohydrate', color: '#C98A12' },
  { key: 'protein', label: 'Protein', color: '#2C7DB5' },
  { key: 'fat', label: 'Fat', color: '#A8447A' },
]

const kcal = (value) => `${value.toLocaleString('en-US')} kcal a day`
</script>

<template>
  <div>
    <h3 class="text-[15px] font-semibold text-foreground">Estimated daily needs</h3>

    <h4 class="mt-4 text-sm font-semibold text-foreground">Energy</h4>
    <dl class="mt-1 divide-y divide-border">
      <div class="flex items-center justify-between gap-4 py-3">
        <dt>
          <span class="block font-medium text-foreground">At rest</span>
          <span class="block text-sm text-muted-foreground">Mifflin–St Jeor equation</span>
        </dt>
        <dd class="text-right font-semibold text-foreground">{{ kcal(result.resting_energy_kcal) }}</dd>
      </div>
      <div class="flex items-center justify-between gap-4 py-3">
        <dt>
          <span class="block font-medium text-foreground">To maintain weight</span>
          <span class="block text-sm text-muted-foreground">
            Activity: {{ activityText(activityLevel) }}, multiplied by {{ result.activity_multiplier }}
          </span>
        </dt>
        <dd class="text-right text-xl font-semibold text-foreground">{{ kcal(result.maintenance_energy_kcal) }}</dd>
      </div>
    </dl>

    <h4 class="mt-4 text-sm font-semibold text-foreground">Nutrients</h4>
    <p class="mt-1 text-sm text-muted-foreground">Each range stands alone. They do not add up to one meal plan.</p>
    <dl class="mt-1 divide-y divide-border">
      <div v-for="range in RANGES" :key="range.key" class="flex items-center justify-between gap-4 py-3">
        <dt class="flex items-center gap-2 font-medium text-foreground">
          <span class="size-2.5 flex-none rounded-sm" :style="{ background: range.color }" aria-hidden="true" />
          {{ range.label }}
        </dt>
        <dd class="text-right font-medium text-foreground">
          {{ result[range.key].minimum_g }} to {{ result[range.key].maximum_g }} g a day
        </dd>
      </div>
    </dl>

    <dl class="grid gap-3 border-t border-border pt-4 text-sm sm:grid-cols-3">
      <div>
        <dt class="text-muted-foreground">Fibre guide</dt>
        <dd class="font-medium text-foreground">{{ result.fiber_reference_g }} g a day</dd>
      </div>
      <div>
        <dt class="text-muted-foreground">Carbohydrate RDA</dt>
        <dd class="font-medium text-foreground">{{ result.carbohydrate_rda_g }} g a day</dd>
      </div>
      <div>
        <dt class="text-muted-foreground">Protein RDA</dt>
        <dd class="font-medium text-foreground">{{ result.protein_rda_g }} g a day</dd>
      </div>
    </dl>

    <p class="mt-4 text-sm text-muted-foreground">Age group used: {{ result.age_group }}</p>
    <p class="mt-3 rounded-lg bg-muted p-3 text-sm text-foreground">{{ result.warning }}</p>
  </div>
</template>
