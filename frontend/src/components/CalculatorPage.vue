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
import NutritionEstimate from '@/components/NutritionEstimate.vue'
import { SEX_OPTIONS } from '@/lib/nutrition'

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
          <NutritionEstimate :result="result" :activity-level="form.activity_level" />
        </article>
      </div>
    </div>
  </section>
</template>
