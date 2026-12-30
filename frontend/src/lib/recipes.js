// KAN-97: the rules for listing, showing and editing recipes.
// Three answers must never be mixed up: null (unknown, or allergens not checked), 0, and an empty list (none found).
// Saving replaces the whole recipe, so a failed or odd reply must never be read as an empty recipe.
import { ALLERGEN_OPTIONS, itemLabels } from './patientAnswers.js'

// Keep the names, units and limits in step with KAN-96 in backend/recipes.py.
export const NUTRIENTS = [
  { field: 'calories_kcal', label: 'Calories', unit: 'kcal', max: 5000 },
  { field: 'protein_g', label: 'Protein', unit: 'g', max: 500 },
  { field: 'carbs_g', label: 'Carbohydrates', unit: 'g', max: 500 },
  { field: 'fat_g', label: 'Fat', unit: 'g', max: 500 },
  { field: 'salt_g', label: 'Salt', unit: 'g', max: 50 },
  { field: 'free_sugars_g', label: 'Free sugars', unit: 'g', max: 500 },
  { field: 'saturated_fat_g', label: 'Saturated fat', unit: 'g', max: 500 },
]
export const UNIT_OPTIONS = [
  { value: 'g', label: 'grams (g)' },
  { value: 'ml', label: 'millilitres (ml)' },
  { value: 'piece', label: 'piece' },
]
export const RECIPE_NAME_MAX = 120
export const INGREDIENT_NAME_MAX = 80
export const SERVINGS_MAX = 50
export const AMOUNT_MAX = 10000
export const INGREDIENTS_MAX = 50

// The three allergen answers for an ingredient, saved as null, [] and a list of codes.
export const ALLERGEN_CHECKS = [
  { value: 'unchecked', label: 'Not checked' },
  { value: 'none', label: 'Checked, none found' },
  { value: 'contains', label: 'Contains allergens' },
]

const STATUS_LABELS = { draft: 'Draft', approved: 'Approved' }

// The server enforces the same access. These only decide what the screens show.
export function canViewRecipes(role) {
  return role === 'admin' || role === 'dietitian'
}

export function canManageRecipes(role) {
  return role === 'admin'
}

// --- Reading API replies ---

const isText = (value) => typeof value === 'string'
const isNullOrNumber = (value) => value === null || typeof value === 'number'

function isIngredient(item) {
  return !!item && isText(item.name) && typeof item.amount === 'number' && isText(item.unit)
    && (item.allergens === null || (Array.isArray(item.allergens) && item.allergens.every(isText)))
}

// The recipe from a successful API reply, or null when the reply is not a whole recipe.
// A missing nutrient or allergen field makes the reply invalid. It is never taken to mean null.
export function readRecipe(data) {
  if (!data || typeof data !== 'object') return null
  const valid = isText(data.id) && isText(data.name) && typeof data.servings === 'number' && isText(data.status)
    && NUTRIENTS.every(({ field }) => isNullOrNumber(data[field]))
    && Array.isArray(data.ingredients) && data.ingredients.every(isIngredient)
  return valid ? data : null
}

// Every recipe in a list reply, or null when any part of it is not a recipe.
export function readRecipeList(data) {
  return Array.isArray(data) && data.every(readRecipe) ? data : null
}

// --- Pages ---

export const PAGE_SIZE = 20

// The API gives no total. One extra recipe is requested, only to learn whether there is a next page.
export function pageQuery(page) {
  return `limit=${PAGE_SIZE + 1}&offset=${page * PAGE_SIZE}`
}

export function splitPage(recipes) {
  return { rows: recipes.slice(0, PAGE_SIZE), hasNext: recipes.length > PAGE_SIZE }
}

export function pageRange(page, count) {
  const first = page * PAGE_SIZE + 1
  return count === 1 ? `Showing ${first}` : `Showing ${first} to ${first + count - 1}`
}

// --- The form ---

// Identifies a row on the screen while rows are added and removed. It is not sent to the server.
let nextKey = 0

export function emptyIngredient() {
  return { key: ++nextKey, name: '', amount: '', unit: 'g', allergen_check: 'unchecked', allergens: [] }
}

export function emptyRecipeForm() {
  return {
    name: '', servings: '',
    ...Object.fromEntries(NUTRIENTS.map(({ field }) => [field, ''])),
    ingredients: [emptyIngredient()],
  }
}

function checkFor(allergens) {
  if (allergens === null) return 'unchecked'
  return allergens.length === 0 ? 'none' : 'contains'
}

// The form fields for a recipe from readRecipe. An unknown nutrient is an empty box, and 0 is "0".
export function formFromRecipe(recipe) {
  return {
    name: recipe.name,
    servings: String(recipe.servings),
    ...Object.fromEntries(NUTRIENTS.map(({ field }) => [field, recipe[field] === null ? '' : String(recipe[field])])),
    ingredients: recipe.ingredients.map((item) => ({
      key: ++nextKey, name: item.name, amount: String(item.amount), unit: item.unit,
      allergen_check: checkFor(item.allergens), allergens: [...(item.allergens ?? [])],
    })),
  }
}

// Trimmed, with inner spaces collapsed, as the server saves it.
function cleanName(text) {
  return text.trim().split(/\s+/).join(' ')
}

// The number in a text box with at most 2 decimal places, or NaN. "1e3" and "1,000" are refused.
function parseNumber(text) {
  return /^(\d+(\.\d{1,2})?|\.\d{1,2})$/.test(text.trim()) ? Number(text) : NaN
}

function nameError(text, what, max) {
  const name = cleanName(text)
  if (!name) return `Enter the ${what} name.`
  // Counted in whole characters, as the server does.
  return [...name].length > max ? `Use ${max} characters or fewer.` : ''
}

const SERVINGS_MESSAGE = `Enter a whole number from 1 to ${SERVINGS_MAX}.`
const AMOUNT_MESSAGE = `Enter a number above 0, up to ${AMOUNT_MAX}, with at most 2 decimal places.`
const UNIT_MESSAGE = 'Choose a unit from the list.'
const ALLERGENS_MESSAGE = 'Tick at least one allergen, or choose another answer.'
const INGREDIENTS_MESSAGE = `Add 1 to ${INGREDIENTS_MAX} ingredients.`
const nutrientMessage = (max) => `Enter 0 to ${max} with at most 2 decimal places, or leave it empty if unknown.`

function servingsError(text) {
  const servings = /^\d+$/.test(text.trim()) ? Number(text) : NaN
  return servings >= 1 && servings <= SERVINGS_MAX ? '' : SERVINGS_MESSAGE
}

function nutrientError(text, max) {
  return text.trim() === '' || parseNumber(text) <= max ? '' : nutrientMessage(max)
}

function amountError(text) {
  const amount = parseNumber(text)
  return amount > 0 && amount <= AMOUNT_MAX ? '' : AMOUNT_MESSAGE
}

// The name of one ingredient field in the error lists, such as "ingredients.2.amount".
export function ingredientField(index, field) {
  return `ingredients.${index}.${field}`
}

// { field: message } for the fields that cannot be saved.
export function recipeErrors(form) {
  const count = form.ingredients.length
  const found = {
    name: nameError(form.name, 'recipe', RECIPE_NAME_MAX),
    servings: servingsError(form.servings),
    ...Object.fromEntries(NUTRIENTS.map(({ field, max }) => [field, nutrientError(form[field], max)])),
    ingredients: count >= 1 && count <= INGREDIENTS_MAX ? '' : INGREDIENTS_MESSAGE,
  }
  form.ingredients.forEach((item, index) => {
    found[ingredientField(index, 'name')] = nameError(item.name, 'ingredient', INGREDIENT_NAME_MAX)
    found[ingredientField(index, 'amount')] = amountError(item.amount)
    found[ingredientField(index, 'unit')] = UNIT_OPTIONS.some((unit) => unit.value === item.unit) ? '' : UNIT_MESSAGE
    found[ingredientField(index, 'allergens')] =
      item.allergen_check === 'contains' && item.allergens.length === 0 ? ALLERGENS_MESSAGE : ''
  })
  return Object.fromEntries(Object.entries(found).filter(([, message]) => message))
}

function allergensToPayload(item) {
  if (item.allergen_check === 'unchecked') return null
  return item.allergen_check === 'none' ? [] : [...item.allergens]
}

// The API fields for the form. Check recipeErrors first. Status and position are set by the server.
export function recipeToPayload(form) {
  return {
    name: cleanName(form.name),
    servings: Number(form.servings),
    ...Object.fromEntries(NUTRIENTS.map(({ field }) => [field, form[field].trim() === '' ? null : Number(form[field])])),
    ingredients: form.ingredients.map((item) => ({
      name: cleanName(item.name), amount: Number(item.amount), unit: item.unit, allergens: allergensToPayload(item),
    })),
  }
}

// --- Server errors ---

// The message for a failed load or save, from the status code and the server's detail.
export function recipeRequestError(status, detail, fallback) {
  if (status === 401) return 'Your session expired. Please sign in again.'
  if (status === 403) return 'This account does not have access to do this.'
  if (status === 404) return 'This recipe was not found.'
  return typeof detail === 'string' ? detail : fallback
}

const FIELD_MESSAGES = {
  name: `Enter a recipe name of 1 to ${RECIPE_NAME_MAX} characters.`,
  servings: SERVINGS_MESSAGE,
  ...Object.fromEntries(NUTRIENTS.map(({ field, max }) => [field, nutrientMessage(max)])),
  ingredients: INGREDIENTS_MESSAGE,
}
const INGREDIENT_MESSAGES = {
  name: `Enter an ingredient name of 1 to ${INGREDIENT_NAME_MAX} characters.`,
  amount: AMOUNT_MESSAGE,
  unit: UNIT_MESSAGE,
  allergens: 'Choose allergens from the list.',
}

// Sorts the details of a 409 or 422 reply into { fields: { field: message }, message }.
export function recipeServerErrors(status, detail) {
  if (status === 409) return { fields: { name: 'A recipe with that name already exists.' }, message: '' }
  const fields = {}
  let message = ''
  for (const item of Array.isArray(detail) ? detail : []) {
    // For example ['body', 'servings'] or ['body', 'ingredients', 2, 'amount'].
    const [, field = '', index, part = ''] = Array.isArray(item?.loc) ? item.loc : []
    const unsupported = String(item?.msg ?? '').includes('unsupported characters') ? 'Remove the unsupported characters.' : ''
    if (field === 'ingredients' && Number.isInteger(index) && Object.hasOwn(INGREDIENT_MESSAGES, part)) {
      fields[ingredientField(index, part)] = unsupported || INGREDIENT_MESSAGES[part]
    } else if (Object.hasOwn(FIELD_MESSAGES, field) && index === undefined) {
      fields[field] = unsupported || FIELD_MESSAGES[field]
    } else message = 'Check the recipe and try again.'
  }
  if (Object.keys(fields).length === 0) message = 'Check the recipe and try again.'
  return { fields, message }
}

// --- Showing a recipe ---

function formatNumber(value) {
  return value.toLocaleString('en-US', { maximumFractionDigits: 2 })
}

// An unknown status is shown as it is, never hidden.
export function statusLabel(status) {
  return STATUS_LABELS[status] ?? status
}

// { label, known, text } for each nutrient. Unknown is never shown as 0.
export function nutrientsView(recipe) {
  return NUTRIENTS.map(({ field, label, unit }) => {
    const value = recipe[field]
    return { label, known: value !== null, text: value === null ? 'Not known' : `${formatNumber(value)} ${unit}` }
  })
}

export function amountText({ amount, unit }) {
  if (unit === 'piece') return `${formatNumber(amount)} ${amount === 1 ? 'piece' : 'pieces'}`
  return `${formatNumber(amount)} ${unit}`
}

// The allergen answer of one ingredient. kind is 'unchecked', 'none' or 'contains'.
export function ingredientAllergensView(allergens) {
  const kind = checkFor(allergens)
  if (kind === 'unchecked') return { kind, text: 'Not checked' }
  return { kind, text: kind === 'none' ? 'None found' : itemLabels(ALLERGEN_OPTIONS, allergens).join(', ') }
}

// The allergens of a whole recipe. found is '' when there are none.
// complete is false when any ingredient was not checked, so "none found" is only ever said of a fully checked recipe.
export function recipeAllergensView(recipe) {
  const codes = new Set(recipe.ingredients.flatMap((item) => item.allergens ?? []))
  const known = ALLERGEN_OPTIONS.map((option) => option.value)
  const ordered = [...known.filter((code) => codes.has(code)), ...[...codes].filter((code) => !known.includes(code))]
  return {
    found: itemLabels(ALLERGEN_OPTIONS, ordered).join(', '),
    complete: recipe.ingredients.length > 0 && recipe.ingredients.every((item) => item.allergens !== null),
  }
}
