import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  AMOUNT_MAX, INGREDIENTS_MAX, INGREDIENT_NAME_MAX, NUTRIENTS, PAGE_SIZE, RECIPE_NAME_MAX, SERVINGS_MAX, UNIT_OPTIONS,
  amountText, canManageRecipes, canViewRecipes, emptyIngredient, emptyRecipeForm, formFromRecipe,
  ingredientAllergensView, nutrientsView, pageQuery, pageRange, readRecipe, readRecipeList, recipeAllergensView,
  recipeErrors, recipeRequestError, recipeServerErrors, recipeToPayload, splitPage, statusLabel,
} from '../src/lib/recipes.js'

const backend = readFileSync(new URL('../../backend/recipes.py', import.meta.url), 'utf8')

const BODY = {
  name: 'Chana Chaat', servings: 4,
  calories_kcal: 250.5, protein_g: 0, carbs_g: null, fat_g: 6, salt_g: null, free_sugars_g: 0, saturated_fat_g: null,
  ingredients: [
    { name: 'Chickpeas', amount: 400, unit: 'g', allergens: [] },
    { name: 'Yogurt', amount: 0.5, unit: 'ml', allergens: ['milk'] },
    { name: 'Chaat masala', amount: 1, unit: 'piece', allergens: null },
  ],
}
const SAVED = {
  id: 'r1', status: 'draft', created_at: 'x', updated_at: 'y', ...BODY,
  ingredients: BODY.ingredients.map((item, position) => ({ position, ...item })),
}
const form = (changes = {}) => ({ ...formFromRecipe(SAVED), ...changes })
const row = (changes = {}) => ({ ...emptyIngredient(), name: 'Rice', amount: '100', ...changes })
const errorFields = (changes) => Object.keys(recipeErrors(form(changes)))

test('the nutrients, units and limits match the API', () => {
  const names = backend.match(/^NUTRIENTS = \(([^)]+)\)/m)[1]
  assert.deepEqual(NUTRIENTS.map((n) => n.field), [...names.matchAll(/'([^']+)'/g)].map((m) => m[1]))
  const units = backend.match(/^Unit = Literal\[([^\]]+)\]/m)[1]
  assert.deepEqual(UNIT_OPTIONS.map((u) => u.value), [...units.matchAll(/'([^']+)'/g)].map((m) => m[1]))
  for (const { field, max } of NUTRIENTS) {
    assert.equal(max, Number(backend.match(new RegExp(`${field}: OptionalNumber = Field\\(default=None, ge=0, le=(\\d+)\\)`))[1]), field)
  }
  assert.equal(SERVINGS_MAX, Number(backend.match(/servings: int = Field\(ge=1, le=(\d+)\)/)[1]))
  assert.equal(AMOUNT_MAX, Number(backend.match(/amount: FiniteNumber = Field\(gt=0, le=(\d+)\)/)[1]))
  assert.equal(INGREDIENTS_MAX, Number(backend.match(/Field\(min_length=1, max_length=(\d+)\)/)[1]))
  assert.equal(RECIPE_NAME_MAX, Number(backend.match(/'Recipe name', (\d+)\)/)[1]))
  assert.equal(INGREDIENT_NAME_MAX, Number(backend.match(/'Ingredient name', (\d+)\)/)[1]))
})

test('admins manage, dietitians only view, and everyone else gets neither', () => {
  assert.deepEqual([canViewRecipes('admin'), canManageRecipes('admin')], [true, true])
  assert.deepEqual([canViewRecipes('dietitian'), canManageRecipes('dietitian')], [true, false])
  for (const role of ['patient', undefined, '', 'other']) {
    assert.deepEqual([canViewRecipes(role), canManageRecipes(role)], [false, false], String(role))
  }
})

test('a recipe and a list are read, and an empty list is valid', () => {
  assert.deepEqual(readRecipe(SAVED), SAVED)
  assert.deepEqual(readRecipeList([SAVED]), [SAVED])
  assert.deepEqual(readRecipeList([]), [])
})

test('an error or malformed reply is never read as a recipe or an empty list', () => {
  for (const reply of [null, undefined, {}, [], 'text', { detail: 'Recipe not found' }]) assert.equal(readRecipe(reply), null)
  for (const reply of [null, undefined, {}, 'text', { detail: 'x' }, [null], [SAVED, {}]]) assert.equal(readRecipeList(reply), null)
})

test('a missing field is malformed, not unknown', () => {
  for (const field of ['id', 'status', ...Object.keys(BODY)]) {
    const { [field]: _, ...rest } = SAVED
    assert.equal(readRecipe(rest), null, field)
  }
  for (const field of ['name', 'amount', 'unit', 'allergens']) {
    const { [field]: _, ...rest } = SAVED.ingredients[0]
    assert.equal(readRecipe({ ...SAVED, ingredients: [rest] }), null, field)
  }
})

test('saving an unchanged recipe sends the same values back', () => {
  assert.deepEqual(recipeErrors(form()), {})
  assert.deepEqual(recipeToPayload(form()), BODY)
})

test('editing the form does not change the saved recipe', () => {
  const saved = structuredClone(SAVED)
  formFromRecipe(saved).ingredients[1].allergens.push('eggs')
  assert.deepEqual(saved, SAVED)
})

test('an empty nutrient is null and a typed 0 is 0', () => {
  assert.equal(form().protein_g, '0')
  assert.equal(form().carbs_g, '')
  const payload = recipeToPayload(form({ calories_kcal: ' ', carbs_g: '0' }))
  assert.equal(payload.calories_kcal, null)
  assert.equal(payload.carbs_g, 0)
})

test('nutrients accept their limits and refuse everything else', () => {
  for (const value of ['', '  ', '0', '0.25', '.5', ' 12.5 ', '50']) assert.deepEqual(errorFields({ salt_g: value }), [], value)
  for (const value of ['abc', '-1', '50.01', '1.234', '1e1', '1,5', 'NaN', 'Infinity', '5 g']) {
    assert.deepEqual(errorFields({ salt_g: value }), ['salt_g'], value)
  }
})

test('servings must be a whole number from 1 to 50', () => {
  for (const value of ['1', ' 4 ', '50']) assert.deepEqual(errorFields({ servings: value }), [], value)
  for (const value of ['', '0', '51', '2.5', '-1', 'four']) assert.deepEqual(errorFields({ servings: value }), ['servings'], value)
})

test('names are required, collapsed, and limited after collapsing', () => {
  assert.equal(recipeToPayload(form({ name: '  Chana   Chaat ' })).name, 'Chana Chaat')
  assert.deepEqual(errorFields({ name: '   ' }), ['name'])
  assert.deepEqual(errorFields({ name: `${'a'.repeat(60)}    ${'b'.repeat(59)}` }), [])
  assert.deepEqual(errorFields({ name: '🍚'.repeat(120) }), [])
  assert.deepEqual(errorFields({ name: 'a'.repeat(121) }), ['name'])
  assert.deepEqual(errorFields({ ingredients: [row({ name: 'a'.repeat(80) })] }), [])
  assert.deepEqual(errorFields({ ingredients: [row({ name: 'a'.repeat(81) })] }), ['ingredients.0.name'])
})

test('amounts are above 0, up to 10000, with 2 decimals', () => {
  for (const amount of ['0.01', '10000']) assert.deepEqual(errorFields({ ingredients: [row({ amount })] }), [], amount)
  for (const amount of ['', '0', '0.00', '10000.01', '1.005', '-2', 'abc']) {
    assert.deepEqual(errorFields({ ingredients: [row({ amount })] }), ['ingredients.0.amount'], amount)
  }
})

test('a recipe has 1 to 50 ingredients', () => {
  const rows = (count) => Array.from({ length: count }, () => row())
  assert.deepEqual(errorFields({ ingredients: [] }), ['ingredients'])
  assert.deepEqual(errorFields({ ingredients: rows(50) }), [])
  assert.deepEqual(errorFields({ ingredients: rows(51) }), ['ingredients'])
})

test('a blank ingredient row is an error on that row', () => {
  assert.deepEqual(errorFields({ ingredients: [row(), emptyIngredient()] }), ['ingredients.1.name', 'ingredients.1.amount'])
})

test('a new recipe starts with unknown nutrients and unchecked allergens', () => {
  const payload = recipeToPayload({ ...emptyRecipeForm(), name: 'Daal', servings: '2', ingredients: [row()] })
  for (const { field } of NUTRIENTS) assert.equal(payload[field], null, field)
  assert.equal(payload.ingredients[0].allergens, null)
})

test('not checked, none found and ticked allergens are sent as three different answers', () => {
  const sent = (changes) => recipeToPayload(form({ ingredients: [row(changes)] })).ingredients[0].allergens
  // Ticks left over from an earlier answer do not leak into another one.
  assert.equal(sent({ allergen_check: 'unchecked', allergens: ['milk'] }), null)
  assert.deepEqual(sent({ allergen_check: 'none', allergens: ['milk'] }), [])
  assert.deepEqual(sent({ allergen_check: 'contains', allergens: ['milk'] }), ['milk'])
})

test('"contains" with nothing ticked is an error, not "none found"', () => {
  assert.deepEqual(errorFields({ ingredients: [row({ allergen_check: 'contains' })] }), ['ingredients.0.allergens'])
})

test('one ingredient shows its own allergen answer', () => {
  assert.deepEqual(ingredientAllergensView(null), { kind: 'unchecked', text: 'Not checked' })
  assert.deepEqual(ingredientAllergensView([]), { kind: 'none', text: 'None found' })
  assert.deepEqual(ingredientAllergensView(['tree_nuts', 'celery']), { kind: 'contains', text: 'Tree nuts, celery' })
})

test('a recipe is complete only when every ingredient was checked', () => {
  const view = (...lists) => recipeAllergensView({ ingredients: lists.map((allergens) => ({ allergens })) })
  assert.deepEqual(view([], []), { found: '', complete: true })
  assert.deepEqual(view([], null), { found: '', complete: false })
  assert.deepEqual(view(['eggs', 'milk'], ['milk']), { found: 'Milk, Eggs', complete: true })
  assert.deepEqual(view(['milk'], null), { found: 'Milk', complete: false })
  assert.deepEqual(view(), { found: '', complete: false })
})

test('an unknown nutrient is shown as not known, and 0 as 0', () => {
  const texts = nutrientsView({ ...SAVED, calories_kcal: 1250.5 }).map((n) => n.text)
  assert.deepEqual(texts, ['1,250.5 kcal', '0 g', 'Not known', '6 g', 'Not known', '0 g', 'Not known'])
})

test('amounts and statuses are readable', () => {
  assert.deepEqual([1, 2, 0.5].map((amount) => amountText({ amount, unit: 'piece' })), ['1 piece', '2 pieces', '0.5 pieces'])
  assert.equal(amountText({ amount: 1500, unit: 'ml' }), '1,500 ml')
  assert.deepEqual(['draft', 'approved', 'retired'].map(statusLabel), ['Draft', 'Approved', 'retired'])
})

test('a page asks for one extra recipe and never shows it', () => {
  assert.equal(pageQuery(0), 'limit=21&offset=0')
  assert.equal(pageQuery(2), 'limit=21&offset=40')
  const list = (count) => Array.from({ length: count }, (_, i) => i)
  assert.deepEqual(splitPage(list(PAGE_SIZE + 1)), { rows: list(PAGE_SIZE), hasNext: true })
  // Exactly full, with nothing after it.
  assert.deepEqual(splitPage(list(PAGE_SIZE)), { rows: list(PAGE_SIZE), hasNext: false })
  assert.deepEqual(splitPage([]), { rows: [], hasNext: false })
})

test('the page range counts from 1', () => {
  assert.equal(pageRange(0, 20), 'Showing 1 to 20')
  assert.equal(pageRange(1, 3), 'Showing 21 to 23')
  assert.equal(pageRange(1, 1), 'Showing 21')
})

test('server errors go to their field and ingredient row', () => {
  const { fields, message } = recipeServerErrors(422, [
    { loc: ['body', 'servings'], msg: 'x' },
    { loc: ['body', 'ingredients', 2, 'amount'], msg: 'x' },
    { loc: ['body', 'ingredients', 0, 'allergens', 1], msg: 'x' },
    { loc: ['body', 'name'], msg: 'Value error, Remove the unsupported characters' },
  ])
  assert.deepEqual(Object.keys(fields).sort(), ['ingredients.0.allergens', 'ingredients.2.amount', 'name', 'servings'])
  assert.equal(fields.name, 'Remove the unsupported characters.')
  assert.equal(message, '')
})

test('a duplicate name goes under the name', () => {
  assert.deepEqual(recipeServerErrors(409, 'A recipe with that name already exists'), {
    fields: { name: 'A recipe with that name already exists.' }, message: '',
  })
})

test('an unknown server error becomes a general message', () => {
  for (const detail of [undefined, 'text', [], [{}], [{ loc: ['body'] }], [{ loc: ['body', 'ingredients', 1] }], [{ loc: ['path', 'recipe_id'] }]]) {
    assert.deepEqual(recipeServerErrors(422, detail), { fields: {}, message: 'Check the recipe and try again.' })
  }
})

test('failed requests get a clear message', () => {
  assert.match(recipeRequestError(401, 'x', 'f'), /session expired/)
  assert.match(recipeRequestError(403, 'x', 'f'), /does not have access/)
  assert.match(recipeRequestError(404, 'x', 'f'), /not found/)
  assert.equal(recipeRequestError(500, undefined, 'f'), 'f')
})
