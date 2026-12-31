<script setup>
// A date-of-birth field: a button that opens a calendar in a popover.
// The value is a YYYY-MM-DD string, the same format the old <input type="date"> used.
// CalendarDate works on calendar days only, with no time or time zone, so the string never shifts.
import { computed, ref, watch } from 'vue'
import { CalendarDate, getLocalTimeZone, parseDate, today } from '@internationalized/date'
import { createYearRange } from 'reka-ui/date'
import { CalendarDays, ChevronDown } from '@lucide/vue'
import { Calendar } from '@/components/ui/calendar'
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover'

const props = defineProps({
  // Passed to the button, so a <label for="..."> points at it.
  id: { type: String, default: undefined },
  // 'YYYY-MM-DD', or '' when nothing is chosen yet.
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const MIN_YEAR = 1900
const todayDate = today(getLocalTimeZone())
const minDate = new CalendarDate(MIN_YEAR, 1, 1)
// Years from 1900 to this year. Future dates are disabled by maxValue.
const yearRange = createYearRange({ start: minDate, end: todayDate })
const twentyFiveYearsAgo = todayDate.subtract({ years: 25 })

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]

// The saved value as a CalendarDate, or undefined when empty or not a valid date.
function toCalendarDate(value) {
  if (!value) return undefined
  try {
    return parseDate(value)
  } catch {
    return undefined
  }
}

// "1990-02-03" becomes "3 February 1990". The date is built from its parts, so no time zone can shift it.
function formatLong(value) {
  const date = toCalendarDate(value)
  if (!date) return ''
  return `${date.day} ${MONTH_NAMES[date.month - 1]} ${date.year}`
}

const selected = computed(() => toCalendarDate(props.modelValue))

const open = ref(false)
// The month the calendar shows. It opens on the saved date, or on 25 years ago when empty.
const viewDate = ref(twentyFiveYearsAgo)

watch(open, (isOpen) => {
  if (isOpen) viewDate.value = selected.value ?? twentyFiveYearsAgo
})

function choose(date) {
  if (!date) return
  emit('update:modelValue', date.toString())
  open.value = false
}

// Month and year dropdowns for the calendar header. Months after today are disabled in the current year.
const monthOptions = computed(() =>
  MONTH_NAMES.map((name, index) => ({
    value: index + 1,
    label: name,
    disabled: viewDate.value.year === todayDate.year && index + 1 > todayDate.month,
  }))
)

const yearOptions = yearRange.map((year) => ({ value: year.year, label: String(year.year) }))

function setMonth(event) {
  viewDate.value = viewDate.value.set({ month: Number(event.target.value) })
}

function setYear(event) {
  viewDate.value = viewDate.value.set({ year: Number(event.target.value) })
}

const dropdownClass =
  'h-9 w-full appearance-none rounded-lg border border-input bg-white py-1 pr-8 pl-3 text-sm text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-ring'
</script>

<template>
  <Popover v-model:open="open">
    <PopoverTrigger as-child>
      <button
        :id="id"
        type="button"
        aria-haspopup="dialog"
        :aria-expanded="open"
        class="flex h-10 w-full items-center justify-between gap-2 rounded-lg border border-input bg-white px-3 text-left text-[15px] text-foreground focus-visible:border-ring focus-visible:outline-2 focus-visible:outline-offset-0 focus-visible:outline-ring"
      >
        <span :class="modelValue ? '' : 'text-muted-foreground'">{{ formatLong(modelValue) || 'Pick a date' }}</span>
        <CalendarDays :size="16" class="text-muted-foreground" aria-hidden="true" />
      </button>
    </PopoverTrigger>

    <PopoverContent align="start" :collision-padding="8" prioritize-position class="w-auto bg-white p-3">
      <Calendar
        v-model:placeholder="viewDate"
        :model-value="selected"
        :year-range="yearRange"
        :min-value="minDate"
        :max-value="todayDate"
        prevent-deselect
        initial-focus
        @update:model-value="choose"
      >
        <template #calendar-heading="{ date }">
          <!-- Plain native selects with their own box, so the arrow sits inside the box. -->
          <div class="flex w-full items-center justify-center gap-2">
            <label class="relative min-w-0 flex-1">
              <span class="sr-only">Month</span>
              <select :class="dropdownClass" :value="date.month" @change="setMonth">
                <option v-for="month in monthOptions" :key="month.value" :value="month.value" :disabled="month.disabled">
                  {{ month.label }}
                </option>
              </select>
              <ChevronDown :size="16" class="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
            </label>
            <label class="relative w-28">
              <span class="sr-only">Year</span>
              <select :class="dropdownClass" :value="date.year" @change="setYear">
                <option v-for="year in yearOptions" :key="year.value" :value="year.value">{{ year.label }}</option>
              </select>
              <ChevronDown :size="16" class="pointer-events-none absolute top-1/2 right-2.5 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
            </label>
          </div>
        </template>
      </Calendar>
    </PopoverContent>
  </Popover>
</template>
