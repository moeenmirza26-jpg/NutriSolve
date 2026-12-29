// Renders NutritionCard.vue and CalculatorPage.vue to HTML and checks the markup.
// Clicks and the requests in App.vue need a browser, so they are not covered here.
import test, { after, before } from 'node:test'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'
import { createSSRApp } from 'vue'
import { renderToString } from 'vue/server-renderer'

let server
let NutritionCard
let CalculatorPage

before(async () => {
  server = await createServer({
    root: fileURLToPath(new URL('..', import.meta.url)),
    appType: 'custom',
    logLevel: 'error',
    server: { middlewareMode: true, hmr: false, ws: false, watch: null },
    optimizeDeps: { noDiscovery: true },
  })
  NutritionCard = (await server.ssrLoadModule('/src/components/NutritionCard.vue')).default
  CalculatorPage = (await server.ssrLoadModule('/src/components/CalculatorPage.vue')).default
})

after(() => server?.close())

const profile = {
  date_of_birth: '1990-02-03', height_cm: '175.0', weight_kg: '70.5', activity_level: 'moderate',
  dietary_goal: 'maintenance', allergies: 'None', allergens: [], medical_conditions: 'None', conditions: [],
}
// Made-up values that no formula gives, so a number worked out in the frontend would not match.
const result = {
  age_group: 'test group', resting_energy_kcal: 1111, maintenance_energy_kcal: 2222, activity_multiplier: 3.33,
  carbohydrates: { minimum_g: 10.1, maximum_g: 20.2 }, protein: { minimum_g: 30.3, maximum_g: 40.4 },
  fat: { minimum_g: 50.5, maximum_g: 60.6 }, fiber_reference_g: 70.7, carbohydrate_rda_g: 808, protein_rda_g: 909,
  warning: 'Warning text from the server.',
}
const inputs = { age: 36, height_cm: 175, weight_kg: 70.5, activity_level: 'moderate', equation_sex: 'male' }
const VALUES = [
  '1,111 kcal a day', '2,222 kcal a day', 'multiplied by 3.33',
  '10.1 to 20.2 g a day', '30.3 to 40.4 g a day', '50.5 to 60.6 g a day',
  '70.7 g a day', '808 g a day', '909 g a day', 'test group', 'Warning text from the server.',
]

const render = (props = {}) => renderToString(createSSRApp(NutritionCard, { hasProfile: true, profile, ...props }))
// The visible text, with single spaces.
const textOf = (html) => html.replace(/<!--.*?-->/g, '').replace(/<[^>]*>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ')
const noEstimate = (html) => {
  assert.doesNotMatch(textOf(html), /kcal|\bg a day/)
  assert.ok(!html.includes('<form'))
}

test('shows every value as the server sent it, with units, labelled as an estimate', async () => {
  const text = textOf(await render({ sex: 'male', estimate: { inputs, result } }))
  assert.ok(text.includes('Estimated daily needs'))
  assert.ok(text.includes('Mifflin–St Jeor equation'))
  for (const value of VALUES) assert.ok(text.includes(value), value)
  assert.ok(text.includes('Based on: 36 years, 175 cm, 70.5 kg, activity moderate.'))
})

test('no share of energy is shown, because the server does not send one', async () => {
  const calculator = await renderToString(createSSRApp(CalculatorPage, { form: inputs, result }))
  for (const html of [await render({ estimate: { inputs, result } }), calculator]) {
    assert.doesNotMatch(textOf(html), /%/)
  }
})

test('the Calculator shows the same values', async () => {
  const text = textOf(await renderToString(createSSRApp(CalculatorPage, { form: inputs, result })))
  assert.ok(text.includes('Estimated daily needs'))
  for (const value of VALUES) assert.ok(text.includes(value), value)
})

test('no sex is chosen at first, and an answer is required', async () => {
  const html = await render()
  const radios = html.match(/<input[^>]*type="radio"[^>]*>/g) ?? []
  assert.equal(radios.length, 2)
  for (const tag of radios) {
    assert.doesNotMatch(tag, /\schecked/)
    assert.match(tag, /\srequired/)
  }
  assert.doesNotMatch(textOf(html), /kcal/)
})

test('the button is disabled while the estimate is requested', async () => {
  const html = await render({ sex: 'male', busy: true })
  assert.match(html.replace(/<!--.*?-->/g, ''), /<button[^>]*\sdisabled[^>]*>\s*Getting estimate\.\.\./)
  assert.doesNotMatch(textOf(html), /kcal/)
})

test('a failed request shows its message and can be tried again', async () => {
  const html = await render({ sex: 'male', error: 'Age must be 19 or more for this estimate.' })
  assert.match(html, /role="alert"[^>]*>Age must be 19 or more for this estimate\.</)
  assert.match(textOf(html), /Get estimate/)
  assert.doesNotMatch(textOf(html), /kcal/)
})

test('a loading profile shows a loading message only', async () => {
  const html = await render({ profile: null, profileLoading: true })
  assert.ok(html.includes('Loading patient profile...'))
  noEstimate(html)
})

test('a profile that failed to load can be tried again', async () => {
  for (const [profileError, message] of [['Server error.', 'Server error.'], ['', "Unable to load this patient's profile."]]) {
    const html = await render({ profile: null, profileError })
    assert.ok(textOf(html).includes(message))
    assert.ok(html.includes('Try again'))
    noEstimate(html)
  }
})

test('a patient without a profile is asked to have one completed', async () => {
  const html = await render({ hasProfile: false, profile: null })
  assert.ok(textOf(html).includes("Complete this patient's profile to see an estimate."))
  noEstimate(html)
})

test('missing fields are named, with a way to edit the profile', async () => {
  const html = await render({ profile: { ...profile, height_cm: null, activity_level: null } })
  assert.ok(textOf(html).includes('An estimate needs these profile fields: height, activity level.'))
  assert.ok(html.includes('Edit profile'))
  noEstimate(html)
})

test('a recorded condition is named and hides any estimate', async () => {
  const html = await render({
    profile: { ...profile, conditions: ['type_2_diabetes'], medical_conditions: '' }, estimate: { inputs, result },
  })
  assert.ok(textOf(html).includes('lists medical conditions: Type 2 diabetes.'))
  noEstimate(html)
})

test('a goal to lose or gain weight says the estimate is not adjusted for it', async () => {
  const note = async (dietary_goal) =>
    textOf(await render({ profile: { ...profile, dietary_goal }, estimate: { inputs, result } }))
  assert.ok((await note('weight_loss')).includes('goal is to lose weight. The estimate is not adjusted'))
  assert.ok((await note('weight_gain')).includes('goal is to gain weight. The estimate is not adjusted'))
  assert.ok(!(await note('maintenance')).includes('not adjusted'))
})
