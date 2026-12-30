// KAN-93: the rules for the food preferences and daily budget form.
// Saving replaces the whole record, so a failed or odd reply must never be read as "no preferences".

// Keep the codes and limits in step with KAN-92 in backend/patients.py.
export const DIET_OPTIONS = [
  { value: 'no_restriction', label: 'No restriction' },
  { value: 'vegetarian', label: 'Vegetarian' },
  { value: 'no_beef', label: 'No beef' },
  { value: 'no_fish', label: 'No fish' },
]
export const FOOD_LIST_MAX = 30
export const FOOD_NAME_MAX = 50
export const BUDGET_MIN = 200
export const BUDGET_MAX = 10000

const isNullOr = (type, value) => value === null || typeof value === type
const isTextList = (value) => Array.isArray(value) && value.every((item) => typeof item === 'string')

// The saved record from a successful API reply, or null when the reply is not a preferences record.
export function readPreferences(data) {
  if (!data || typeof data !== 'object') return null
  const { diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_at } = data
  const valid = isNullOr('string', diet_type) && isNullOr('number', daily_budget_pkr)
    && isTextList(liked_foods) && isTextList(disliked_foods) && isNullOr('string', updated_at)
  return valid ? { diet_type, liked_foods, disliked_foods, daily_budget_pkr, updated_at } : null
}

// The form fields for a saved record. The drafts hold text that is typed but not added to a list yet.
export function formFromPreferences(record) {
  return {
    diet_type: record.diet_type ?? '',
    liked_foods: [...record.liked_foods], liked_draft: '',
    disliked_foods: [...record.disliked_foods], disliked_draft: '',
    daily_budget_pkr: record.daily_budget_pkr === null ? '' : String(record.daily_budget_pkr),
  }
}

// Capitals and extra spaces are ignored, so "Rice" and " rice " are the same food.
function foodKey(name) {
  return name.trim().split(/\s+/).join(' ').toLowerCase()
}

function hasFood(items, name) {
  return items.some((item) => foodKey(item) === foodKey(name))
}

// Adds typed text to a list. Blank text and a food already in the list change nothing.
// A refused food returns the list unchanged, with an error.
export function addFood(items, otherItems, text) {
  const name = text.trim()
  if (!name || hasFood(items, name)) return { items, error: '' }
  // Counted in whole characters, as the server does.
  if ([...name].length > FOOD_NAME_MAX) {
    return { items, error: `Use ${FOOD_NAME_MAX} characters or fewer for each food.` }
  }
  if (hasFood(otherItems, name)) {
    return { items, error: `"${name}" is already in the other list. A food can only be in one.` }
  }
  if (items.length >= FOOD_LIST_MAX) return { items, error: `You can add up to ${FOOD_LIST_MAX} foods.` }
  return { items: [...items, name], error: '' }
}

// Both lists with the typed but not added text included.
function listsWithDrafts(form) {
  const liked = addFood(form.liked_foods, form.disliked_foods, form.liked_draft)
  const disliked = addFood(form.disliked_foods, liked.items, form.disliked_draft)
  return { liked, disliked }
}

export function budgetError(value) {
  const text = value.trim()
  if (text === '') return ''
  const amount = /^\d+$/.test(text) ? Number(text) : NaN
  return amount >= BUDGET_MIN && amount <= BUDGET_MAX
    ? ''
    : `Enter a whole number from ${BUDGET_MIN} to ${BUDGET_MAX}, or leave it empty.`
}

// { field: message } for the fields that cannot be saved.
export function preferencesErrors(form) {
  const { liked, disliked } = listsWithDrafts(form)
  const found = {
    liked_foods: liked.error,
    disliked_foods: disliked.error,
    daily_budget_pkr: budgetError(form.daily_budget_pkr),
  }
  return Object.fromEntries(Object.entries(found).filter(([, message]) => message))
}

// The API fields for the form. All are always sent. Check preferencesErrors first.
// updatedAt is the updated_at of the record the form was opened with. Send its text as it came:
// a JavaScript Date drops the microseconds, and the server would then refuse every save.
export function preferencesToPayload(form, updatedAt) {
  const { liked, disliked } = listsWithDrafts(form)
  const budget = form.daily_budget_pkr.trim()
  return {
    diet_type: form.diet_type || null,
    liked_foods: [...liked.items],
    disliked_foods: [...disliked.items],
    daily_budget_pkr: budget === '' ? null : Number(budget),
    expected_updated_at: updatedAt,
  }
}

// The message for a failed load or save, from the status code and the server's detail.
export function preferencesRequestError(status, detail, fallback) {
  if (status === 401) return 'Your session expired. Please sign in again.'
  if (status === 403) return 'This account cannot open these food preferences.'
  if (status === 404) return 'This patient is not assigned to you.'
  return typeof detail === 'string' ? detail : fallback
}

const FIELD_MESSAGES = {
  diet_type: 'Choose a diet type from the list.',
  liked_foods: 'Check the liked foods.',
  disliked_foods: 'Check the disliked foods.',
  daily_budget_pkr: `Enter a whole number from ${BUDGET_MIN} to ${BUDGET_MAX}, or leave it empty.`,
}

// Sorts the details of a 422 reply into { fields: { field: message }, message }.
// The list checks run on the whole record, so their field is found from the start of the message.
export function preferencesServerErrors(detail) {
  const fields = {}
  let message = ''
  for (const item of Array.isArray(detail) ? detail : []) {
    const text = String(item?.msg ?? '').replace(/^Value error, /, '')
    const named = Array.isArray(item?.loc) ? item.loc[1] : undefined
    if (Object.hasOwn(FIELD_MESSAGES, named ?? '')) fields[named] = FIELD_MESSAGES[named]
    else if (text.startsWith('Liked foods')) fields.liked_foods = `${text}.`
    else if (text.startsWith('Disliked foods')) fields.disliked_foods = `${text}.`
    else if (text.startsWith('The same food')) fields.disliked_foods = `${text}.`
    else message = 'Check your answers and try again.'
  }
  if (Object.keys(fields).length === 0) message = 'Check your answers and try again.'
  return { fields, message }
}

function answer(text) {
  return text ? { kind: 'text', text } : { kind: 'muted', text: 'Not answered' }
}

// The rows of the card. An unknown diet code is shown as it is, never hidden.
export function preferencesView(record) {
  const { diet_type: diet, daily_budget_pkr: budget } = record
  return [
    { label: 'Diet type', ...answer(DIET_OPTIONS.find((option) => option.value === diet)?.label ?? diet) },
    { label: 'Liked foods', ...answer(record.liked_foods.join(', ')) },
    { label: 'Disliked foods', ...answer(record.disliked_foods.join(', ')) },
    { label: 'Daily budget', ...answer(budget === null ? '' : `PKR ${budget.toLocaleString('en-US')}`) },
  ]
}
