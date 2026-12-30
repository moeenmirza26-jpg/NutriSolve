import test from 'node:test'
import assert from 'node:assert/strict'
import { activityText, estimateInputs, estimateRequestError, readEstimate } from '../src/lib/nutrition.js'
import { ageFrom } from '../src/lib/patientFormat.js'

const profile = {
  date_of_birth: '1990-02-03', height_cm: '175.0', weight_kg: '70.5', activity_level: 'moderate',
  dietary_goal: 'maintenance', allergies: 'None', allergens: [], medical_conditions: 'None', conditions: [],
}
const reply = {
  age_group: '31–50', resting_energy_kcal: 1649, maintenance_energy_kcal: 2556, activity_multiplier: 1.55,
  carbohydrates: { minimum_g: 287.6, maximum_g: 415.4 }, protein: { minimum_g: 63.9, maximum_g: 223.7 },
  fat: { minimum_g: 56.8, maximum_g: 99.4 }, fiber_reference_g: 35.8, carbohydrate_rda_g: 130, protein_rda_g: 56,
  warning: 'Educational estimate.',
}

test('a complete profile is ready, with decimals sent as numbers and no sex guessed', () => {
  assert.deepEqual(estimateInputs(profile), {
    status: 'ready', missing: [],
    inputs: { age: ageFrom('1990-02-03'), height_cm: 175, weight_kg: 70.5, activity_level: 'moderate' },
  })
})

test('each missing field is named and nothing is sent', () => {
  const cases = [
    ['date_of_birth', 'date of birth'], ['height_cm', 'height'], ['weight_kg', 'weight'], ['activity_level', 'activity level'],
  ]
  for (const [key, label] of cases) {
    assert.deepEqual(estimateInputs({ ...profile, [key]: null }), { status: 'missing', missing: [label], inputs: null })
  }
})

test('unanswered medical conditions are missing, not "none"', () => {
  for (const medical_conditions of ['', '  ', null]) {
    assert.deepEqual(estimateInputs({ ...profile, medical_conditions }).missing, ['medical conditions'])
  }
})

test('all missing fields are listed together', () => {
  assert.deepEqual(estimateInputs({}).missing, ['date of birth', 'height', 'weight', 'activity level', 'medical conditions'])
})

test('a recorded condition stops the estimate, even when other fields are missing', () => {
  const cases = [
    { conditions: ['type_2_diabetes'], medical_conditions: '' },
    { conditions: ['type_2_diabetes'], medical_conditions: 'None' },
    { medical_conditions: 'Asthma' },
    { medical_conditions: 'Asthma', height_cm: null },
  ]
  for (const change of cases) {
    assert.deepEqual(estimateInputs({ ...profile, ...change }), { status: 'conditions', missing: [], inputs: null })
  }
})

test('a complete reply is returned unchanged', () => {
  assert.deepEqual(readEstimate(reply), reply)
})

test('a reply with a missing or wrong field is refused', () => {
  for (const data of [null, 'text', [], {}]) assert.equal(readEstimate(data), null)
  for (const key of Object.keys(reply)) {
    assert.equal(readEstimate({ ...reply, [key]: undefined }), null, key)
    assert.equal(readEstimate({ ...reply, [key]: null }), null, key)
  }
  assert.equal(readEstimate({ ...reply, resting_energy_kcal: '1649' }), null)
  assert.equal(readEstimate({ ...reply, fat: { minimum_g: 56.8 } }), null)
})

test('a 422 names the field and uses the limit from the server', () => {
  const low = { loc: ['body', 'age'], ctx: { ge: 19 } }
  const high = { loc: ['body', 'weight_kg'], ctx: { le: 300 } }
  assert.equal(estimateRequestError(422, [low]), 'Age must be 19 or more for this estimate.')
  assert.equal(estimateRequestError(422, [low, high]),
    'Age must be 19 or more for this estimate. Weight must be 300 kg or less for this estimate.')
  assert.equal(estimateRequestError(422, [{ loc: ['body', 'activity_level'], ctx: { expected: 'x' } }]),
    'Activity level is not valid for this estimate.')
})

test('a 422 without a known field has a general message', () => {
  for (const detail of [undefined, 'text', [], [null], [{ loc: ['body', 'other'] }], [{ loc: ['body'] }]]) {
    assert.equal(estimateRequestError(422, detail), 'Some values are not valid for this estimate.')
  }
})

test('other failures have a clear message', () => {
  assert.match(estimateRequestError(401, 'x'), /session expired/)
  assert.match(estimateRequestError(403, 'x'), /cannot get nutrition estimates/)
  assert.equal(estimateRequestError(503, 'Database unavailable'), 'Database unavailable')
  assert.match(estimateRequestError(500, undefined), /Could not get the nutrition estimate/)
})

test('an unknown activity level is shown as it is', () => {
  assert.equal(activityText('very_active'), 'Very active')
  assert.equal(activityText('other'), 'other')
})
