import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  ALLERGEN_OPTIONS, CONDITION_OPTIONS, allergiesError, answersFromProfile, answersToPayload,
  conditionsError, emptyAnswers, setNone, toggleItem,
} from '../src/lib/patientAnswers.js'
import { allergiesView, conditionsView } from '../src/lib/patientFormat.js'

const form = (changes = {}) => ({ ...emptyAnswers(), ...changes })

// The codes in a Literal[...] line of the backend.
function backendCodes(name) {
  const source = readFileSync(new URL('../../backend/patients.py', import.meta.url), 'utf8')
  const list = source.match(new RegExp(`^${name} = Literal\\[([^\\]]+)\\]`, 'm'))[1]
  return [...list.matchAll(/'([^']+)'/g)].map((match) => match[1])
}

test('the tick boxes match the codes the API accepts', () => {
  assert.deepEqual(ALLERGEN_OPTIONS.map((o) => o.value), backendCodes('AllergenCode'))
  assert.deepEqual(CONDITION_OPTIONS.map((o) => o.value), backendCodes('ConditionCode'))
})

test('ticking and unticking keeps the order of the options', () => {
  const items = toggleItem(ALLERGEN_OPTIONS, ['milk'], 'peanuts', true)
  assert.deepEqual(items, ['peanuts', 'milk'])
  assert.deepEqual(toggleItem(ALLERGEN_OPTIONS, items, 'milk', false), ['peanuts'])
  assert.deepEqual(toggleItem(ALLERGEN_OPTIONS, ['milk'], 'milk', true), ['milk'])
})

test('changing a tick keeps a code the form does not know', () => {
  assert.deepEqual(toggleItem(ALLERGEN_OPTIONS, ['celery'], 'milk', true), ['milk', 'celery'])
})

test('"No known" clears both the ticks and the text', () => {
  assert.deepEqual(setNone({ items: ['milk'], text: 'kiwi' }, true), { items: [], text: '', none: true })
})

test('unticking "No known" leaves the answer empty and unanswered', () => {
  assert.deepEqual(setNone({ items: [], text: '' }, false), { items: [], text: '', none: false })
})

test('a ticked item with empty text can be saved', () => {
  assert.equal(allergiesError(form({ allergens: ['milk'] })), '')
  assert.equal(conditionsError(form({ conditions: ['type_2_diabetes'] })), '')
})

test('text alone or "No known" alone can be saved', () => {
  assert.equal(allergiesError(form({ allergies: 'kiwi' })), '')
  assert.equal(allergiesError(form({ allergies_none: true })), '')
  assert.equal(conditionsError(form({ medical_conditions: 'asthma' })), '')
  assert.equal(conditionsError(form({ medical_conditions_none: true })), '')
})

test('an empty or blank answer cannot be saved', () => {
  assert.match(allergiesError(form({ allergies: '  ' })), /No known allergies/)
  assert.match(conditionsError(form()), /No known medical conditions/)
})

test('"None" typed next to a ticked item cannot be saved', () => {
  assert.match(allergiesError(form({ allergens: ['milk'], allergies: ' none ' })), /Remove "None"/)
  assert.match(conditionsError(form({ conditions: ['high_cholesterol'], medical_conditions: 'None' })), /Remove "None"/)
})

test('a saved profile loads its ticks and text', () => {
  assert.deepEqual(
    answersFromProfile({ allergens: ['milk'], allergies: 'kiwi', conditions: ['high_cholesterol'], medical_conditions: '' }),
    form({ allergens: ['milk'], allergies: 'kiwi', conditions: ['high_cholesterol'] })
  )
})

test('a saved "None" loads as the "No known" box', () => {
  assert.deepEqual(
    answersFromProfile({ allergens: [], allergies: 'None', conditions: [], medical_conditions: 'none' }),
    form({ allergies_none: true, medical_conditions_none: true })
  )
})

test('a profile without lists still loads, and typed text is not turned into ticks', () => {
  assert.deepEqual(
    answersFromProfile({ allergies: 'peanuts', medical_conditions: null }),
    form({ allergies: 'peanuts' })
  )
})

test('editing the loaded ticks does not change the saved profile', () => {
  const saved = { allergens: ['milk'], conditions: [] }
  answersFromProfile(saved).allergens.push('eggs')
  assert.deepEqual(saved.allergens, ['milk'])
})

test('ticks and trimmed text are sent', () => {
  assert.deepEqual(answersToPayload(form({ allergens: ['milk'], allergies: ' kiwi ', conditions: ['type_2_diabetes'] })), {
    allergens: ['milk'], allergies: 'kiwi', conditions: ['type_2_diabetes'], medical_conditions: '',
  })
})

test('"No known" sends "None" with empty lists, so stored codes are cleared', () => {
  assert.deepEqual(answersToPayload(form({ allergies_none: true, medical_conditions_none: true })), {
    allergens: [], allergies: 'None', conditions: [], medical_conditions: 'None',
  })
})

test('ticked items are shown with their labels, before the other text', () => {
  assert.deepEqual(allergiesView({ allergens: ['peanuts', 'tree_nuts'], allergies: '' }), { kind: 'text', text: 'Peanuts, Tree nuts' })
  assert.deepEqual(allergiesView({ allergens: ['milk'], allergies: 'kiwi' }), { kind: 'text', text: 'Milk, kiwi' })
  assert.deepEqual(conditionsView({ conditions: ['type_2_diabetes'], medical_conditions: '' }), { kind: 'text', text: 'Type 2 diabetes' })
})

test('an unknown code is shown, not hidden', () => {
  assert.equal(allergiesView({ allergens: ['celery'], allergies: '' }).text, 'celery')
})

test('"None" shows as none known, and an empty answer or no profile as not answered', () => {
  assert.deepEqual(allergiesView({ allergens: [], allergies: 'None' }), { kind: 'muted', text: 'None known' })
  assert.deepEqual(allergiesView({ allergens: [], allergies: '' }), { kind: 'muted', text: 'Not answered' })
  assert.deepEqual(conditionsView(null), { kind: 'muted', text: 'Not answered' })
})
