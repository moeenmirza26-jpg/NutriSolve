import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  BUDGET_MAX, BUDGET_MIN, DIET_OPTIONS, FOOD_LIST_MAX, FOOD_NAME_MAX, addFood, budgetError, formFromPreferences,
  preferencesErrors, preferencesRequestError, preferencesServerErrors, preferencesToPayload, preferencesView,
  readPreferences,
} from '../src/lib/foodPreferences.js'

const backend = readFileSync(new URL('../../backend/patients.py', import.meta.url), 'utf8')
const EMPTY = { diet_type: null, liked_foods: [], disliked_foods: [], daily_budget_pkr: null, updated_at: null }
const UPDATED_AT = '2026-12-29T10:15:30.123456Z'
const SAVED = {
  diet_type: 'no_beef', liked_foods: ['Daal'], disliked_foods: ['Karela'], daily_budget_pkr: 900, updated_at: UPDATED_AT,
}
// The body a save should send for a record: the same answers, with updated_at as expected_updated_at.
const sent = ({ updated_at, ...answers }) => ({ ...answers, expected_updated_at: updated_at })
const form = (changes = {}) => ({ ...formFromPreferences(EMPTY), ...changes })
const foods = (count) => Array.from({ length: count }, (_, i) => `Food ${i + 1}`)

test('the diet codes and limits match the API', () => {
  const codes = backend.match(/^DietCode = Literal\[([^\]]+)\]/m)[1]
  assert.deepEqual(DIET_OPTIONS.map((o) => o.value), [...codes.matchAll(/'([^']+)'/g)].map((m) => m[1]))
  assert.equal(FOOD_LIST_MAX, Number(backend.match(/^FOOD_LIST_MAX_ITEMS = (\d+)/m)[1]))
  assert.equal(FOOD_NAME_MAX, Number(backend.match(/^FOOD_ITEM_MAX_LENGTH = (\d+)/m)[1]))
  const budget = backend.match(/daily_budget_pkr: int \| None = Field\(ge=(\d+), le=(\d+)\)/)
  assert.deepEqual([BUDGET_MIN, BUDGET_MAX], [Number(budget[1]), Number(budget[2])])
})

test('a saved record and an empty record are both read', () => {
  assert.deepEqual(readPreferences({ patient_id: 'x', ...SAVED }), SAVED)
  assert.deepEqual(readPreferences({ patient_id: null, ...EMPTY }), EMPTY)
})

test('an error or malformed reply is never read as empty preferences', () => {
  const replies = [
    null, undefined, [], {}, 'text', { detail: 'Patient not found' },
    { ...SAVED, liked_foods: null }, { ...SAVED, disliked_foods: [1] }, { ...SAVED, daily_budget_pkr: '900' },
  ]
  for (const reply of replies) assert.equal(readPreferences(reply), null)
  for (const field of Object.keys(SAVED)) {
    const { [field]: _, ...rest } = SAVED
    assert.equal(readPreferences(rest), null, field)
  }
})

test('saving an unchanged form sends the saved record back', () => {
  assert.deepEqual(preferencesToPayload(formFromPreferences(SAVED), SAVED.updated_at), sent(SAVED))
})

test('a save sends the time of the record it was opened from, exactly as the server wrote it', () => {
  assert.equal(preferencesToPayload(form(), readPreferences(SAVED).updated_at).expected_updated_at, UPDATED_AT)
  assert.equal(preferencesToPayload(form(), readPreferences(EMPTY).updated_at).expected_updated_at, null)
})

test('an empty form can be saved and still sends every field', () => {
  assert.deepEqual(preferencesErrors(form()), {})
  assert.deepEqual(preferencesToPayload(form(), null), sent(EMPTY))
})

test('editing the form does not change the saved record', () => {
  const saved = structuredClone(SAVED)
  formFromPreferences(saved).liked_foods.push('Rice')
  assert.deepEqual(saved, SAVED)
})

test('an added food is trimmed, and blank text adds nothing', () => {
  assert.deepEqual(addFood(['Daal'], [], ' Rice '), { items: ['Daal', 'Rice'], error: '' })
  assert.deepEqual(addFood(['Daal'], [], '   '), { items: ['Daal'], error: '' })
})

test('a duplicate is ignored and the first spelling is kept', () => {
  assert.deepEqual(addFood(['Brown rice'], [], ' brown   RICE'), { items: ['Brown rice'], error: '' })
})

test('a food in the other list is refused', () => {
  const result = addFood([], ['Rice'], ' rice ')
  assert.deepEqual(result.items, [])
  assert.match(result.error, /already in the other list/)
})

test('a food can have 50 characters but not 51', () => {
  assert.equal(addFood([], [], 'a'.repeat(50)).error, '')
  assert.match(addFood([], [], 'a'.repeat(51)).error, /50 characters/)
  assert.equal(addFood([], [], '🍚'.repeat(50)).error, '')
})

test('a list can have 30 foods but not 31', () => {
  assert.equal(addFood(foods(29), [], 'Rice').items.length, 30)
  assert.match(addFood(foods(30), [], 'Rice').error, /up to 30/)
  assert.equal(addFood(foods(30), [], 'food 1').error, '')
})

test('text that is typed but not added is saved', () => {
  const payload = preferencesToPayload(form({ liked_foods: ['Daal'], liked_draft: ' Rice ', disliked_draft: 'Karela' }))
  assert.deepEqual(payload.liked_foods, ['Daal', 'Rice'])
  assert.deepEqual(payload.disliked_foods, ['Karela'])
})

test('text that is typed but not added is checked', () => {
  assert.deepEqual(Object.keys(preferencesErrors(form({ liked_draft: 'a'.repeat(51) }))), ['liked_foods'])
  assert.deepEqual(Object.keys(preferencesErrors(form({ liked_draft: 'Rice', disliked_draft: 'rice' }))), ['disliked_foods'])
})

test('the budget is empty or a whole number in range', () => {
  for (const value of ['', '  ', '200', ' 900 ', '10000']) assert.equal(budgetError(value), '', value)
  for (const value of ['0', '199', '10001', '-500', '500.5', '1e3', '1,000', 'abc']) {
    assert.match(budgetError(value), /whole number from 200 to 10000/, value)
  }
})

test('a budget that is not a number is an error, not a cleared budget', () => {
  assert.deepEqual(Object.keys(preferencesErrors(form({ daily_budget_pkr: 'abc' }))), ['daily_budget_pkr'])
})

test('server errors go to their field', () => {
  assert.deepEqual(Object.keys(preferencesServerErrors([
    { loc: ['body', 'daily_budget_pkr'], msg: 'Input should be greater than or equal to 200' },
    { loc: ['body', 'diet_type'], msg: 'Input should be ...' },
  ]).fields).sort(), ['daily_budget_pkr', 'diet_type'])
  assert.deepEqual(preferencesServerErrors([{ loc: ['body'], msg: 'Value error, Liked foods can have at most 30 items' }]), {
    fields: { liked_foods: 'Liked foods can have at most 30 items.' }, message: '',
  })
  assert.deepEqual(preferencesServerErrors([{ loc: ['body'], msg: 'Value error, The same food cannot be both liked and disliked' }]), {
    fields: { disliked_foods: 'The same food cannot be both liked and disliked.' }, message: '',
  })
})

test('an unknown server error becomes a general message', () => {
  for (const detail of [undefined, 'text', [], [{}], [{ loc: ['body'], msg: 'Value error, Remove the unsupported characters' }]]) {
    assert.deepEqual(preferencesServerErrors(detail), { fields: {}, message: 'Check your answers and try again.' })
  }
})

test('failed requests get a clear message', () => {
  assert.match(preferencesRequestError(401, 'x', 'f'), /session expired/)
  assert.match(preferencesRequestError(403, 'x', 'f'), /cannot open/)
  assert.match(preferencesRequestError(404, 'x', 'f'), /not assigned/)
  assert.equal(preferencesRequestError(500, undefined, 'f'), 'f')
})

test('the card shows labels, and empty answers as not answered', () => {
  assert.deepEqual(preferencesView({ ...SAVED, liked_foods: ['Daal', 'Rice'], daily_budget_pkr: 1100 }).map((row) => row.text),
    ['No beef', 'Daal, Rice', 'Karela', 'PKR 1,100'])
  assert.ok(preferencesView(EMPTY).every((row) => row.kind === 'muted' && row.text === 'Not answered'))
  assert.equal(preferencesView({ ...EMPTY, diet_type: 'vegan' })[0].text, 'vegan')
})
