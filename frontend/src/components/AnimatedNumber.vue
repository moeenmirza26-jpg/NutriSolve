<script setup>
// A whole number that counts up to its value when it appears or changes.
// Reduced motion: the final number shows at once. The screen reader gets the final number only.
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  value: { type: Number, required: true },
  duration: { type: Number, default: 700 },
})

const shown = ref(0)
let frame = 0

const format = (n) => Math.round(n).toLocaleString('en-US')

function countTo(target) {
  cancelAnimationFrame(frame)
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    shown.value = target
    return
  }
  const from = 0
  const start = performance.now()
  const tick = (now) => {
    const t = Math.min(1, (now - start) / props.duration)
    const eased = 1 - Math.pow(1 - t, 3)
    shown.value = from + (target - from) * eased
    if (t < 1) frame = requestAnimationFrame(tick)
    else shown.value = target
  }
  frame = requestAnimationFrame(tick)
}

onMounted(() => countTo(props.value))
watch(() => props.value, countTo)
onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>

<template>
  <span class="tabular-nums">
    <span aria-hidden="true">{{ format(shown) }}</span>
    <span class="sr-only">{{ format(value) }}</span>
  </span>
</template>
