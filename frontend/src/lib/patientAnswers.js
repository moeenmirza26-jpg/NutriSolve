// KAN-90: the rules for the allergy and medical condition answers on the patient form.
// Each answer has three parts: ticked items (codes), "Other" text, and a "No known ..." box.

// Keep the codes in step with AllergenCode and ConditionCode in backend/patients.py.
export const ALLERGEN_OPTIONS = [
  { value: 'peanuts', label: 'Peanuts' },
  { value: 'tree_nuts', label: 'Tree nuts' },
  { value: 'milk', label: 'Milk' },
  { value: 'eggs', label: 'Eggs' },
  { value: 'wheat', label: 'Wheat' },
  { value: 'fish', label: 'Fish' },
  { value: 'shellfish', label: 'Shellfish' },
  { value: 'sesame', label: 'Sesame' },
]

export const CONDITION_OPTIONS = [
  { value: 'high_blood_pressure', label: 'High blood pressure' },
  { value: 'type_2_diabetes', label: 'Type 2 diabetes' },
  { value: 'high_cholesterol', label: 'High cholesterol' },
]

export function isNoneText(value) {
  return String(value ?? '').trim().toLowerCase() === 'none'
}

export function emptyAnswers() {
  return {
    allergens: [], allergies: '', allergies_none: false,
    conditions: [], medical_conditions: '', medical_conditions_none: false,
  }
}

// A saved "None" loads as the "No known ..." box being ticked, with an empty text box.
// Ticked items always win over "None", so a stored allergy is never hidden.
function loadAnswer(savedItems, savedText) {
  const items = [...(savedItems ?? [])]
  const none = isNoneText(savedText)
  return { items, text: none ? '' : String(savedText ?? ''), none: none && items.length === 0 }
}

// The form fields for a profile from the API.
export function answersFromProfile(profile) {
  const a = loadAnswer(profile.allergens, profile.allergies)
  const c = loadAnswer(profile.conditions, profile.medical_conditions)
  return {
    allergens: a.items, allergies: a.text, allergies_none: a.none,
    conditions: c.items, medical_conditions: c.text, medical_conditions_none: c.none,
  }
}

// The API fields for the form. Both lists are always sent: a list left out would keep the stored codes.
export function answersToPayload(form) {
  return {
    allergens: form.allergies_none ? [] : [...form.allergens],
    allergies: form.allergies_none ? 'None' : form.allergies.trim(),
    conditions: form.medical_conditions_none ? [] : [...form.conditions],
    medical_conditions: form.medical_conditions_none ? 'None' : form.medical_conditions.trim(),
  }
}

// Ticks or unticks one code. The result follows the order of the options, whatever order they were ticked in.
// A code that is not in the options is kept, at the end.
export function toggleItem(options, items, code, ticked) {
  const chosen = items.filter((item) => item !== code)
  if (ticked) chosen.push(code)
  const known = options.map((option) => option.value)
  return [
    ...known.filter((value) => chosen.includes(value)),
    ...chosen.filter((value) => !known.includes(value)),
  ]
}

// Ticking "No known ..." clears the ticked items and the text. Unticking it changes neither.
export function setNone(answer, ticked) {
  return ticked ? { items: [], text: '', none: true } : { ...answer, none: false }
}

function answerError(items, text, none, missingMessage) {
  if (none) return ''
  if (items.length > 0) {
    return isNoneText(text) ? 'Remove "None" from Other, or untick the items above.' : ''
  }
  return text.trim() === '' ? missingMessage : ''
}

export function allergiesError(form) {
  return answerError(
    form.allergens, form.allergies, form.allergies_none,
    'Tick or type the allergies, or tick "No known allergies".'
  )
}

export function conditionsError(form) {
  return answerError(
    form.conditions, form.medical_conditions, form.medical_conditions_none,
    'Tick or type the conditions, or tick "No known medical conditions".'
  )
}

// The labels for saved codes. An unknown code is shown as it is, never hidden.
export function itemLabels(options, items) {
  return (items ?? []).map((code) => options.find((option) => option.value === code)?.label ?? code)
}
