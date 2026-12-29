// Renders WeightGoalField.vue to HTML and checks the markup. Clicks and focus need a browser, so they are not covered here.
import test, { after, before } from 'node:test'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'
import { createSSRApp } from 'vue'
import { renderToString } from 'vue/server-renderer'

let server
let WeightGoalField

before(async () => {
  server = await createServer({
    root: fileURLToPath(new URL('..', import.meta.url)),
    appType: 'custom',
    logLevel: 'error',
    server: { middlewareMode: true, hmr: false, ws: false, watch: null },
    optimizeDeps: { noDiscovery: true },
  })
  WeightGoalField = (await server.ssrLoadModule('/src/components/WeightGoalField.vue')).default
})

after(() => server?.close())

const render = (props = {}) => renderToString(createSSRApp(WeightGoalField, { id: 'editor-goal', ...props }))
const radios = (html) => html.match(/<input[^>]*type="radio"[^>]*>/g) ?? []
const checkedValues = (html) =>
  radios(html).filter((tag) => /\schecked/.test(tag)).map((tag) => tag.match(/value="([^"]*)"/)[1])

test('shows three radio buttons in one named group', async () => {
  const html = await render()
  assert.equal(radios(html).length, 3)
  for (const tag of radios(html)) assert.match(tag, /name="editor-goal"/)
  assert.match(html, /<fieldset[^>]*role="radiogroup"[^>]*aria-labelledby="editor-goal-legend"/)
  assert.match(html, /<legend[^>]*id="editor-goal-legend"[^>]*>Weight goal<\/legend>/)
  for (const label of ['Lose weight', 'Maintain weight', 'Gain weight']) assert.ok(html.includes(label))
})

test('the first radio button has the id that the form focuses', async () => {
  assert.match(radios(await render())[0], /\sid="editor-goal"/)
})

test('nothing is chosen for a new profile', async () => {
  const html = await render()
  assert.deepEqual(checkedValues(html), [])
  assert.ok(!html.includes('Saved goal'))
})

test('only the saved goal is chosen', async () => {
  for (const goal of ['weight_loss', 'maintenance', 'weight_gain']) {
    const html = await render({ modelValue: goal })
    assert.deepEqual(checkedValues(html), [goal])
    assert.ok(!html.includes('Saved goal'))
  }
})

test('a saved general_health is shown in a note and is not swapped for a choice', async () => {
  const html = await render({ modelValue: 'general_health' })
  assert.deepEqual(checkedValues(html), [])
  assert.match(html, /Saved goal: General health\.\s+It stays unless you choose another goal\./)
  assert.match(html, /aria-describedby="editor-goal-note"/)
})

test('an error is linked to the group', async () => {
  const html = await render({ error: 'Choose a weight goal.' })
  assert.match(html, /<fieldset[^>]*aria-describedby="editor-goal-error"[^>]*aria-invalid="true"/)
  assert.match(html, /id="editor-goal-error"[^>]*>Choose a weight goal\.</)
})

test('no calorie advice is shown', async () => {
  for (const modelValue of ['', 'weight_loss', 'maintenance', 'weight_gain', 'general_health']) {
    assert.doesNotMatch(await render({ modelValue }), /calorie|kcal/i)
  }
})
