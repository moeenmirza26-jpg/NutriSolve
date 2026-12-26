<script setup>
// The adult energy and nutrient calculator. It gives an estimate and saves nothing.
// App.vue owns the form, the result and the request. This component only shows them.
import { nextTick, onMounted, ref } from 'vue'
import { Calculator } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import ActivityLevelSelect from '@/components/ActivityLevelSelect.vue'
import EmptyState from '@/components/EmptyState.vue'
import AnimatedNumber from '@/components/AnimatedNumber.vue'
import { activityLabel } from '@/lib/patientFormat'

const props = defineProps({
  // { age, height_cm, weight_kg, equation_sex, activity_level }
  form: { type: Object, required: true },
  // The estimate from the API, or null before the first calculation.
  result: { type: Object, default: null },
  error: { type: String, default: '' },
  busy: { type: Boolean, default: false },
})

const emit = defineEmits(['submit'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const SEX_OPTIONS = [
  { value: 'male', label: 'Male' },
  { value: 'female', label: 'Female' },
]

// The usual acceptable ranges, as a share of energy. The API gives the grams; the bars show the share.
const MACROS = [
  { key: 'carbohydrates', label: 'Carbohydrate', color: '#C98A12', low: 45, high: 65 },
  { key: 'protein', label: 'Protein', color: '#2C7DB5', low: 10, high: 35 },
  { key: 'fat', label: 'Fat', color: '#A8447A', low: 20, high: 35 },
]

const selectClass =
  'h-10 w-full rounded-lg border border-input bg-white px-3 text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring'
</script>

<template>
  <section class="mx-auto max-w-[1100px]">
    <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold text-foreground outline-none">Calculator</h2>
    <p class="mt-1 text-sm text-muted-foreground">
      Enter the numbers yourself. This does not read or change patient records.
    </p>

    <div class="mt-5 grid items-start gap-4 lg:grid-cols-2">
      <!-- Inputs -->
      <form class="rounded-xl border border-border bg-white p-5" @submit.prevent="emit('submit')">
        <div class="grid gap-5 sm:grid-cols-2">
          <div class="space-y-1.5">
            <Label for="nutrition-age">Age (19 to 78)</Label>
            <Input id="nutrition-age" v-model="form.age" type="number" min="19" max="78" step="1" required />
          </div>
          <div class="space-y-1.5">
            <Label for="nutrition-sex">Sex used in the equation</Label>
            <select id="nutrition-sex" v-model="form.equation_sex" :class="selectClass" required>
              <option v-for="option in SEX_OPTIONS" :key="option.value" :value="option.value">{{ option.label }}</option>
            </select>
          </div>
          <div class="space-y-1.5">
            <Label for="nutrition-height">Height (cm, 100 to 230)</Label>
            <Input id="nutrition-height" v-model="form.height_cm" type="number" min="100" max="230" step="0.1" required />
          </div>
          <div class="space-y-1.5">
            <Label for="nutrition-weight">Weight (kg, 20 to 300)</Label>
            <Input id="nutrition-weight" v-model="form.weight_kg" type="number" min="20" max="300" step="0.1" required />
          </div>
          <div class="space-y-1.5 sm:col-span-2">
            <Label for="nutrition-activity">Activity level</Label>
            <ActivityLevelSelect id="nutrition-activity" :model-value="form.activity_level" @update:model-value="form.activity_level = $event" />
          </div>
        </div>

        <p v-if="error" class="mt-4 rounded-lg bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">{{ error }}</p>

        <div class="mt-5">
          <Button type="submit" :disabled="busy">{{ busy ? 'Calculating...' : 'Calculate estimate' }}</Button>
        </div>
      </form>

      <!-- Results -->
      <div class="min-w-0">
        <p v-if="busy" class="rounded-xl border border-border bg-white p-5 text-sm text-muted-foreground" role="status">Calculating...</p>

        <EmptyState
          v-else-if="!result"
          :icon="Calculator"
          title="No estimate yet"
          text="Enter the numbers and calculate to see energy and nutrient ranges."
        />

        <article v-else class="rounded-xl border border-border bg-white p-5" aria-live="polite">
          <h3 class="text-[15px] font-semibold text-foreground">Energy</h3>
          <div class="mt-2 divide-y divide-border">
            <div class="flex items-center justify-between gap-4 py-3">
              <div>
                <p class="font-medium text-foreground">At rest</p>
                <p class="text-sm text-muted-foreground">Mifflin–St Jeor equation</p>
              </div>
              <p class="font-semibold text-foreground"><AnimatedNumber :value="result.resting_energy_kcal" /> kcal a day</p>
            </div>
            <div class="flex items-center justify-between gap-4 py-3">
              <div>
                <p class="font-medium text-foreground">To maintain weight</p>
                <p class="text-sm text-muted-foreground">
                  Activity: {{ activityLabel(form.activity_level) }}, multiplied by {{ result.activity_multiplier }}
                </p>
              </div>
              <p class="text-2xl font-semibold text-foreground"><AnimatedNumber :value="result.maintenance_energy_kcal" /> kcal a day</p>
            </div>
          </div>
          <p class="text-sm text-muted-foreground">Age group {{ result.age_group }}</p>

          <h3 class="mt-6 text-[15px] font-semibold text-foreground">Nutrients</h3>
          <p class="mt-1 text-sm text-muted-foreground">Each range stands alone. They do not add up to one meal plan.</p>
          <ul class="mt-3 space-y-4">
            <li v-for="macro in MACROS" :key="macro.key">
              <div class="flex items-start justify-between gap-3">
                <div>
                  <p class="font-medium text-foreground">{{ macro.label }}</p>
                  <p class="text-sm text-muted-foreground">Usual range {{ macro.low }} to {{ macro.high }}% of energy</p>
                </div>
                <p class="text-right font-medium text-foreground">
                  {{ result[macro.key].minimum_g }}–{{ result[macro.key].maximum_g }} g a day
                </p>
              </div>
              <div class="relative mt-2 h-1.5 rounded-full bg-muted" aria-hidden="true">
                <span
                  class="calc-bar absolute inset-y-0 rounded-full"
                  :style="{ left: `${macro.low}%`, width: `${macro.high - macro.low}%`, background: macro.color }"
                />
              </div>
            </li>
          </ul>

          <dl class="mt-6 grid gap-3 border-t border-border pt-4 text-sm sm:grid-cols-3">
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

          <p class="mt-4 rounded-lg bg-muted p-3 text-sm text-foreground">{{ result.warning }}</p>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* Bars grow from the left when a result appears. Transform only, so nothing shifts. */
@media (prefers-reduced-motion: no-preference) {
  .calc-bar {
    transform-origin: left;
    animation: calc-bar-grow 0.8s cubic-bezier(0.2, 0.7, 0.2, 1) both;
  }
  @keyframes calc-bar-grow {
    from { transform: scaleX(0); }
    to { transform: scaleX(1); }
  }
}
</style>
