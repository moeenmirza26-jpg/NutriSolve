<script setup>
// A screen with nothing to show yet: an icon, a title and one sentence.
defineProps({
  icon: { type: [Object, Function], required: true },
  title: { type: String, required: true },
  text: { type: String, required: true },
})
</script>

<template>
  <section class="mx-auto flex max-w-[520px] flex-col items-center gap-3 rounded-xl border border-border bg-white px-6 py-12 text-center">
    <span class="grid size-12 place-items-center rounded-full bg-accent text-accent-foreground">
      <component :is="icon" :size="22" aria-hidden="true" />
    </span>
    <h2 class="text-[22px] font-semibold text-foreground">{{ title }}</h2>
    <p class="text-sm text-muted-foreground">{{ text }}</p>
    <slot />
  </section>
</template>
