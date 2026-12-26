<script setup>
// The hero's sample week. It fills in meal by meal, flags the meal with peanuts, swaps it for a safe one,
// and ends on "Ready for dietitian review". It plays once. Replay starts it again.
// With reduced motion on, it shows the final state at once.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RotateCcw } from '@lucide/vue'
import { SWAP_CELL, sampleWeek, sampleWeekBefore, slotNames, weekDays } from '@/data/sampleMeals'

const FILL_STEP_MS = 90
const CHECK_MS = 1100
const SWAP_MS = 800

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const CELL_COUNT = weekDays.length * slotNames.length

// writing -> checking (flagged) -> swapping -> done
const stage = ref('writing')
const filled = ref(0)
let timers = []

const cellIndex = (day, slot) => day * slotNames.length + slot
const isFlagged = (day, slot) => stage.value === 'checking' && day === SWAP_CELL.day && slot === SWAP_CELL.slot
const mealAt = (day, slot) => (stage.value === 'writing' || stage.value === 'checking' ? sampleWeekBefore : sampleWeek)[day][slot]

const status = computed(() => {
  switch (stage.value) {
    case 'writing':
      return `Writing meals, ${filled.value} of ${CELL_COUNT}`
    case 'checking':
      return 'Checking allergies: one meal contains peanuts'
    case 'swapping':
      return 'Swapping that meal for a safe one'
    default:
      return 'Ready for dietitian review'
  }
})

function later(ms, fn) {
  timers.push(setTimeout(fn, ms))
}

function finish() {
  stage.value = 'done'
  filled.value = CELL_COUNT
}

function play() {
  timers.forEach(clearTimeout)
  timers = []
  if (reduceMotion) {
    finish()
    return
  }
  stage.value = 'writing'
  filled.value = 0
  for (let i = 1; i <= CELL_COUNT; i++) {
    later(i * FILL_STEP_MS, () => {
      filled.value = i
      if (i === CELL_COUNT) {
        stage.value = 'checking'
        later(CHECK_MS, () => {
          stage.value = 'swapping'
          later(SWAP_MS, () => { stage.value = 'done' })
        })
      }
    })
  }
}

onMounted(play)
onBeforeUnmount(() => timers.forEach(clearTimeout))
</script>

<template>
  <div>
    <div class="grid grid-cols-7 gap-1.5 sm:gap-2">
      <div v-for="(day, dayIndex) in weekDays" :key="day" class="grid gap-1.5 sm:gap-2">
        <span class="text-center text-xs font-semibold text-muted-foreground">{{ day }}</span>
        <div
          v-for="(slotName, slot) in slotNames"
          :key="slotName"
          class="relative aspect-square overflow-hidden rounded-md bg-[#EAF2F1]"
          :class="isFlagged(dayIndex, slot) ? 'ring-3 ring-destructive' : ''"
        >
          <template v-if="cellIndex(dayIndex, slot) < filled">
            <img
              :key="mealAt(dayIndex, slot).name"
              :src="mealAt(dayIndex, slot).img"
              :alt="mealAt(dayIndex, slot).name"
              class="meal-in size-full object-cover"
            />
          </template>
          <span
            v-if="isFlagged(dayIndex, slot)"
            class="absolute bottom-1 left-1 rounded bg-destructive px-1.5 py-0.5 text-[10px] font-semibold text-white"
          >Peanuts</span>
        </div>
      </div>
    </div>

    <div class="mt-3 flex min-h-9 flex-wrap items-center gap-3">
      <p class="text-sm font-medium text-foreground" role="status" aria-live="polite">{{ status }}</p>
      <button
        v-if="stage === 'done'"
        type="button"
        class="ml-auto inline-flex h-9 items-center gap-1.5 rounded-md px-2 text-sm font-medium text-primary hover:bg-accent focus-visible:outline-2 focus-visible:outline-ring motion-safe:transition-colors"
        @click="play"
      >
        <RotateCcw :size="14" aria-hidden="true" />
        Replay
      </button>
    </div>
  </div>
</template>

<style scoped>
/* Fades a meal in as it appears. Transform and opacity only, so nothing moves the layout. */
@media (prefers-reduced-motion: no-preference) {
  .meal-in {
    animation: meal-in 0.35s ease-out;
  }
  @keyframes meal-in {
    from { opacity: 0; transform: scale(0.96); }
    to { opacity: 1; transform: scale(1); }
  }
}
</style>
