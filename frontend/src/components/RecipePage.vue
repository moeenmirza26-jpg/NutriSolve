<script setup>
// One recipe: nutrition per serving, then the ingredients with their allergens.
// Edit shows only for an admin, and only when the recipe has loaded. After a failed load there is only "Try again".
import { computed, nextTick, onMounted, ref } from 'vue'
import { Button } from '@/components/ui/button'
import { amountText, ingredientAllergensView, nutrientsView, recipeAllergensView, statusLabel } from '@/lib/recipes'

const props = defineProps({
  // The recipe from the server, or null when it has not loaded.
  recipe: { type: Object, default: null },
  // True while Edit fetches the latest recipe before the form opens.
  opening: { type: Boolean, default: false },
  error: { type: String, default: '' },
  notice: { type: String, default: '' },
  canManage: { type: Boolean, default: false },
})

const emit = defineEmits(['back', 'edit', 'retry'])

const title = ref(null)
onMounted(() => nextTick(() => title.value?.focus()))

const nutrients = computed(() => (props.recipe ? nutrientsView(props.recipe) : []))
const allergens = computed(() => (props.recipe ? recipeAllergensView(props.recipe) : null))

const ALLERGEN_TONES = {
  contains: 'rounded-md bg-destructive-soft px-2 py-0.5 text-xs font-medium text-destructive',
  unchecked: 'rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning',
  none: 'text-muted-foreground',
}
const ingredients = computed(() => (props.recipe?.ingredients ?? []).map((item) => ({
  name: item.name, amount: amountText(item), allergens: ingredientAllergensView(item.allergens),
})))
</script>

<template>
  <section class="mx-auto max-w-[900px]">
    <button
      type="button"
      class="mb-3 text-sm font-medium text-primary hover:underline focus-visible:outline-2 focus-visible:outline-ring"
      @click="emit('back')"
    >
      &larr; Back to recipes
    </button>

    <p v-if="notice" class="mb-3 rounded-lg bg-accent px-3 py-2 text-sm text-accent-foreground" role="status">{{ notice }}</p>

    <article class="rounded-xl border border-border bg-white p-5">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div class="min-w-0">
          <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold break-words text-foreground outline-none">{{ recipe?.name ?? 'Recipe' }}</h2>
          <p v-if="recipe" class="mt-1 text-sm text-muted-foreground">
            {{ statusLabel(recipe.status) }}, {{ recipe.servings }} {{ recipe.servings === 1 ? 'serving' : 'servings' }}
          </p>
        </div>
        <Button v-if="recipe && canManage" type="button" variant="outline" :aria-busy="opening" @click="emit('edit')">
          {{ opening ? 'Opening...' : 'Edit recipe' }}
        </Button>
      </div>

      <div v-if="error" class="mt-4 rounded-lg bg-destructive-soft p-3" role="alert">
        <p class="text-sm text-destructive">{{ error }}</p>
        <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
      </div>

      <div v-else-if="!recipe" class="mt-4" role="status">
        <p class="mb-3 text-sm text-muted-foreground">Loading recipe...</p>
        <div class="h-24 animate-pulse rounded-lg bg-muted" aria-hidden="true" />
      </div>

      <template v-else>
        <div class="mt-5 border-t border-border pt-5">
          <h3 class="text-[15px] font-semibold text-foreground">Nutrition per serving</h3>
          <dl class="mt-3 grid grid-cols-2 gap-x-6 gap-y-4 text-sm sm:grid-cols-4">
            <div v-for="nutrient in nutrients" :key="nutrient.label">
              <dt class="text-muted-foreground">{{ nutrient.label }}</dt>
              <dd class="mt-0.5" :class="nutrient.known ? 'font-medium text-foreground' : 'text-muted-foreground'">{{ nutrient.text }}</dd>
            </div>
          </dl>
        </div>

        <div class="mt-5 border-t border-border pt-5 text-sm">
          <h3 class="text-[15px] font-semibold text-foreground">Allergens</h3>
          <p v-if="allergens.found" class="mt-2 w-fit max-w-full rounded-md bg-destructive-soft px-2 py-0.5 font-medium break-words text-destructive">{{ allergens.found }}</p>
          <p v-if="!allergens.complete" class="mt-2 text-warning">Not fully checked. Some ingredients have no allergen answer, so there may be others.</p>
          <p v-else-if="!allergens.found" class="mt-2 text-muted-foreground">None found. Every ingredient was checked.</p>
        </div>

        <div class="mt-5 border-t border-border pt-5">
          <h3 class="text-[15px] font-semibold text-foreground">Ingredients</h3>
          <ol class="mt-2 divide-y divide-border text-sm">
            <li v-for="(item, index) in ingredients" :key="index" class="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3">
              <span class="min-w-0 break-words text-foreground"><span class="font-medium">{{ item.name }}</span>, {{ item.amount }}</span>
              <span :class="ALLERGEN_TONES[item.allergens.kind]"><span class="sr-only">Allergens: </span>{{ item.allergens.text }}</span>
            </li>
          </ol>
        </div>
      </template>
    </article>
  </section>
</template>
