import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { GOAL_LABELS, GOAL_OPTIONS, goalLabel } from '../src/lib/patientFormat.js'
import { emptyProfileForm, formFromProfile, profileFormToPayload, profileFormToUpdate } from '../src/lib/patientProfile.js'

// A profile as the API returns it. Decimals arrive as strings.
const saved = (changes = {}) => ({
  user_id: '00000000-0000-0000-0000-000000000001',
  date_of_birth: '1990-02-03', height_cm: '175.0', weight_kg: '70.5',
  activity_level: 'moderate', dietary_goal: 'maintenance',
  allergies: 'None', medical_conditions: 'None', allergens: [], conditions: [],
  ...changes,
})

test('there are three goal choices: lose, maintain and gain weight', () => {
  assert.deepEqual(GOAL_OPTIONS, [
    { value: 'weight_loss', label: 'Lose weight' },
    { value: 'maintenance', label: 'Maintain weight' },
    { value: 'weight_gain', label: 'Gain weight' },
  ])
})

test('the goals match the ones the API accepts', () => {
  const source = readFileSync(new URL('../../backend/patients.py', import.meta.url), 'utf8')
  const list = source.match(/def validate_goal[\s\S]*?choices = \{([^}]+)\}/)[1]
  const accepted = [...list.matchAll(/'([^']+)'/g)].map((match) => match[1])
  assert.deepEqual(Object.keys(GOAL_LABELS).sort(), accepted.sort())
})

test('every saved goal loads and is sent back unchanged, general_health included', () => {
  for (const goal of ['weight_loss', 'maintenance', 'weight_gain', 'general_health']) {
    const form = formFromProfile(saved({ dietary_goal: goal }))
    assert.equal(form.dietary_goal, goal)
    assert.equal(profileFormToPayload(form).dietary_goal, goal)
  }
})

test('changing another field keeps general_health', () => {
  const form = formFromProfile(saved({ dietary_goal: 'general_health' }))
  form.weight_kg = '68'
  const payload = profileFormToPayload(form)
  assert.equal(payload.weight_kg, 68)
  assert.equal(payload.dietary_goal, 'general_health')
})

test('a missing goal stays empty and never gets a default', () => {
  assert.equal(emptyProfileForm().dietary_goal, '')
  assert.equal(formFromProfile(saved({ dietary_goal: null })).dietary_goal, '')
  assert.equal(profileFormToPayload(emptyProfileForm()).dietary_goal, null)
})

test('the whole profile is sent in the shape the API expects', () => {
  assert.deepEqual(profileFormToPayload(formFromProfile(saved())), {
    date_of_birth: '1990-02-03', height_cm: 175, weight_kg: 70.5,
    activity_level: 'moderate', dietary_goal: 'maintenance',
    allergies: 'None', medical_conditions: 'None', allergens: [], conditions: [],
  })
})

test('the profile pages have a label for every goal', () => {
  assert.equal(goalLabel('weight_loss'), 'Lose weight')
  assert.equal(goalLabel('maintenance'), 'Maintain weight')
  assert.equal(goalLabel('weight_gain'), 'Gain weight')
  assert.equal(goalLabel('general_health'), 'General health')
  assert.equal(goalLabel(null), '')
})

test('saving over a profile sends back the time it was last saved', () => {
  const opened = '2026-12-29T10:00:00.123456Z'
  const form = formFromProfile(saved({ updated_at: opened }))
  assert.equal(profileFormToUpdate(form).expected_updated_at, opened)
})

test('a first profile has no saved time, and creating one does not send the field', () => {
  assert.equal(profileFormToUpdate(emptyProfileForm()).expected_updated_at, null)
  assert.equal('expected_updated_at' in profileFormToPayload(emptyProfileForm()), false)
})
