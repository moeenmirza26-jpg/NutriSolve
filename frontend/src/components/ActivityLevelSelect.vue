<script setup>
// The activity level choice for the profile forms. The saved values stay the same as before.
// Each option has a short explanation under its name. The closed box shows only the name.
import { computed } from 'vue'
import { Select, SelectContent, SelectItem, SelectItemText, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ACTIVITY_OPTIONS } from '@/lib/patientFormat'

const props = defineProps({
  id: { type: String, default: undefined },
  // One of the saved values below, or '' when nothing is chosen yet.
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const options = ACTIVITY_OPTIONS

const selectedLabel = computed(() => options.find((option) => option.value === props.modelValue)?.label ?? '')
</script>

<template>
  <Select :model-value="modelValue" @update:model-value="emit('update:modelValue', $event)">
    <SelectTrigger :id="id" class="h-10 w-full bg-white px-3 text-[15px] text-foreground">
      <SelectValue placeholder="Select activity level">
        <span :class="selectedLabel ? '' : 'text-muted-foreground'">{{ selectedLabel || 'Select activity level' }}</span>
      </SelectValue>
    </SelectTrigger>
    <SelectContent class="bg-white">
      <SelectItem v-for="option in options" :key="option.value" :value="option.value" class="items-start py-2">
        <!-- The description sits outside SelectItemText, so the closed box shows only the name. -->
        <span class="flex flex-col">
          <SelectItemText>{{ option.label }}</SelectItemText>
          <span class="text-xs text-muted-foreground">{{ option.description }}</span>
        </span>
      </SelectItem>
    </SelectContent>
  </Select>
</template>
