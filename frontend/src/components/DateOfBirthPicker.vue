<script setup>
// A date-of-birth field: a button that opens a calendar in a popover.
// The value is a YYYY-MM-DD string, the same format the old <input type="date"> used.
// CalendarDate works on calendar days only, with no time or time zone, so the string never shifts.
import { computed, ref, watch } from 'vue'
import { CalendarDate, getLocalTimeZone, parseDate, today } from '@internationalized/date'
import { createYearRange } from 'reka-ui/date'
import { CalendarDays } from '@lucide/vue'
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

// The saved value as a CalendarDate, or undefined when empty or not a valid date.
function toCalendarDate(value) {
  if (!value) return undefined
  try {
    return parseDate(value)
  } catch {
    return undefined
  }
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
        <span :class="modelValue ? '' : 'text-muted-foreground'">{{ modelValue || 'Pick a date' }}</span>
        <CalendarDays :size="16" class="text-muted-foreground" aria-hidden="true" />
      </button>
    </PopoverTrigger>

    <PopoverContent align="start" class="w-auto bg-white p-0">
      <Calendar
        v-model:placeholder="viewDate"
        :model-value="selected"
        layout="month-and-year"
        :year-range="yearRange"
        :min-value="minDate"
        :max-value="todayDate"
        prevent-deselect
        initial-focus
        @update:model-value="choose"
      />
    </PopoverContent>
  </Popover>
</template>
