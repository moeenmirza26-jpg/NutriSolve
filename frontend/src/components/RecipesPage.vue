<script setup>
// The recipe list, one page at a time. A table on wide screens and stacked rows on phones.
// App.vue loads each page. Only an admin sees "Add recipe".
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { BookOpen } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import EmptyState from '@/components/EmptyState.vue'
import { nutrientsView, pageRange, recipeAllergensView, statusLabel } from '@/lib/recipes'

const props = defineProps({
  recipes: { type: Array, default: () => [] },
  // The page number, from 0.
  page: { type: Number, default: 0 },
  hasNext: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  canManage: { type: Boolean, default: false },
})

const emit = defineEmits(['open', 'add', 'retry', 'page'])

// Focus goes to the title on arrival and on each new page, because the page buttons are replaced while it loads.
const title = ref(null)
const focusTitle = () => nextTick(() => title.value?.focus())
onMounted(focusTitle)
watch(() => props.page, focusTitle)

const rows = computed(() => props.recipes.map((recipe) => ({
  id: recipe.id,
  name: recipe.name,
  servings: recipe.servings,
  status: recipe.status,
  calories: nutrientsView(recipe)[0],
  allergens: recipeAllergensView(recipe),
})))
</script>

<template>
  <section class="mx-auto max-w-[1100px]">
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 ref="title" tabindex="-1" class="text-[22px] font-semibold text-foreground outline-none">Recipes</h2>
        <p class="mt-1 text-sm text-muted-foreground">Nutrition is per serving.</p>
      </div>
      <Button v-if="canManage" type="button" @click="emit('add')">Add recipe</Button>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="mt-4" role="status" aria-live="polite">
      <p class="mb-3 text-sm text-muted-foreground">Loading recipes...</p>
      <div class="grid gap-2">
        <div v-for="n in 3" :key="n" class="h-14 animate-pulse rounded-lg bg-muted" aria-hidden="true" />
      </div>
    </div>

    <!-- Error -->
    <div v-else-if="error" class="mt-4 rounded-xl border border-destructive/30 bg-destructive-soft p-4" role="alert">
      <p class="text-sm text-destructive">{{ error }}</p>
      <Button type="button" variant="outline" class="mt-3" @click="emit('retry')">Try again</Button>
    </div>

    <!-- Nothing to show -->
    <div v-else-if="rows.length === 0" class="mt-4">
      <EmptyState v-if="page > 0" :icon="BookOpen" title="No more recipes" text="Go back to the previous page." />
      <EmptyState
        v-else
        :icon="BookOpen"
        title="No recipes yet"
        :text="canManage ? 'Add a recipe to start the list.' : 'Recipes will appear here once an administrator adds them.'"
      >
        <Button v-if="canManage" type="button" @click="emit('add')">Add recipe</Button>
      </EmptyState>
    </div>

    <template v-else>
      <!-- Wide screens: table -->
      <div class="mt-4 hidden overflow-hidden rounded-xl border border-border bg-white lg:block">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Recipe</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Allergens</TableHead>
              <TableHead class="text-right">Servings</TableHead>
              <TableHead class="text-right">Calories</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow v-for="row in rows" :key="row.id" class="cursor-pointer transition-colors hover:bg-muted/50" @click="emit('open', row.id)">
              <TableCell class="max-w-[320px]">
                <button
                  type="button"
                  class="block max-w-full truncate text-left font-medium text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-ring"
                  :title="row.name"
                  @click.stop="emit('open', row.id)"
                >
                  {{ row.name }}
                </button>
              </TableCell>
              <TableCell>
                <span class="rounded-md px-2 py-0.5 text-xs font-medium" :class="row.status === 'approved' ? 'bg-accent text-accent-foreground' : 'bg-muted text-muted-foreground'">{{ statusLabel(row.status) }}</span>
              </TableCell>
              <TableCell class="max-w-[280px]">
                <span v-if="row.allergens.found" class="block w-fit max-w-full truncate rounded-md bg-destructive-soft px-2 py-0.5 text-xs font-medium text-destructive" :title="row.allergens.found">{{ row.allergens.found }}</span>
                <span v-if="!row.allergens.complete" class="mt-1 inline-block rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning">Not fully checked</span>
                <span v-else-if="!row.allergens.found" class="text-muted-foreground">None found</span>
              </TableCell>
              <TableCell class="text-right">{{ row.servings }}</TableCell>
              <TableCell class="text-right" :class="row.calories.known ? '' : 'text-muted-foreground'">{{ row.calories.text }}</TableCell>
            </TableRow>
          </TableBody>
        </Table>
      </div>

      <!-- Narrow screens: stacked rows -->
      <ul class="mt-4 grid gap-3 lg:hidden">
        <li v-for="row in rows" :key="row.id" class="min-w-0 rounded-xl border border-border bg-white p-4">
          <div class="flex items-start justify-between gap-3">
            <button
              type="button"
              class="min-w-0 text-left font-medium break-words text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-ring"
              @click="emit('open', row.id)"
            >
              {{ row.name }}
            </button>
            <span class="flex-none rounded-md px-2 py-0.5 text-xs font-medium" :class="row.status === 'approved' ? 'bg-accent text-accent-foreground' : 'bg-muted text-muted-foreground'">{{ statusLabel(row.status) }}</span>
          </div>
          <dl class="mt-3 grid grid-cols-2 gap-2 text-sm">
            <div>
              <dt class="text-muted-foreground">Calories</dt>
              <dd :class="row.calories.known ? 'text-foreground' : 'text-muted-foreground'">{{ row.calories.text }}</dd>
            </div>
            <div>
              <dt class="text-muted-foreground">Servings</dt>
              <dd class="text-foreground">{{ row.servings }}</dd>
            </div>
          </dl>
          <div class="mt-3 flex flex-wrap items-center gap-2 text-sm">
            <span class="text-muted-foreground">Allergens:</span>
            <span v-if="row.allergens.found" class="min-w-0 rounded-md bg-destructive-soft px-2 py-0.5 text-xs font-medium break-words text-destructive">{{ row.allergens.found }}</span>
            <span v-if="!row.allergens.complete" class="rounded-md bg-warning-soft px-2 py-0.5 text-xs font-medium text-warning">Not fully checked</span>
            <span v-else-if="!row.allergens.found" class="text-muted-foreground">None found</span>
          </div>
        </li>
      </ul>
    </template>

    <!-- Pages. The API gives no total, so there is no "page 1 of 5". -->
    <nav v-if="!loading && (page > 0 || hasNext)" class="mt-4 flex flex-wrap items-center justify-between gap-3" aria-label="Recipe pages">
      <p class="text-sm text-muted-foreground">{{ rows.length ? pageRange(page, rows.length) : '' }}</p>
      <div class="flex gap-2">
        <Button type="button" variant="outline" :disabled="page === 0" @click="emit('page', page - 1)">Previous</Button>
        <Button type="button" variant="outline" :disabled="!hasNext" @click="emit('page', page + 1)">Next</Button>
      </div>
    </nav>
  </section>
</template>
