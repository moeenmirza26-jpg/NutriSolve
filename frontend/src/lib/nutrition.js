// KAN-103: the rules for the nutrition estimate. The backend does every calculation (backend/nutrition.py).
// These helpers choose what to send, check the reply and word the errors. They never make or change a nutrition number.
import { ACTIVITY_OPTIONS, ageFrom } from './patientFormat.js'
import { isNoneText } from './patientAnswers.js'

// The sex the equation uses. The values match equation_sex in backend/nutrition.py.
export const SEX_OPTIONS = [
  { value: 'male', label: 'Male' },
  { value: 'female', label: 'Female' },
]

// What a saved profile allows:
//   'conditions' - a medical condition is recorded, and the estimate does not cover those
//   'missing'    - fields named in "missing" have no saved answer
//   'ready'      - "inputs" holds everything the backend needs, except the sex
// Unanswered conditions count as missing, never as "none".
export function estimateInputs(profile) {
  const text = String(profile.medical_conditions ?? '').trim()
  if ((profile.conditions ?? []).length > 0 || (text && !isNoneText(text))) {
    return { status: 'conditions', missing: [], inputs: null }
  }
  // The API sends decimals as text, such as "175.0".
  const inputs = {
    age: ageFrom(profile.date_of_birth),
    height_cm: Number(profile.height_cm ?? 0),
    weight_kg: Number(profile.weight_kg ?? 0),
    activity_level: profile.activity_level,
  }
  const missing = [
    [inputs.age === null, 'date of birth'],
    [!inputs.height_cm, 'height'],
    [!inputs.weight_kg, 'weight'],
    [!inputs.activity_level, 'activity level'],
    [!text, 'medical conditions'],
  ].filter(([isMissing]) => isMissing).map(([, label]) => label)
  return missing.length
    ? { status: 'missing', missing, inputs: null }
    : { status: 'ready', missing: [], inputs }
}

const NUMBER_FIELDS = [
  'resting_energy_kcal', 'maintenance_energy_kcal', 'activity_multiplier',
  'fiber_reference_g', 'carbohydrate_rda_g', 'protein_rda_g',
]
const RANGE_FIELDS = ['carbohydrates', 'protein', 'fat']
const TEXT_FIELDS = ['age_group', 'warning']

// The estimate from a successful API reply, or null when any part of it is missing or has the wrong type.
export function readEstimate(data) {
  if (!data || typeof data !== 'object') return null
  const valid = NUMBER_FIELDS.every((key) => Number.isFinite(data[key]))
    && RANGE_FIELDS.every((key) => Number.isFinite(data[key]?.minimum_g) && Number.isFinite(data[key]?.maximum_g))
    && TEXT_FIELDS.every((key) => typeof data[key] === 'string' && data[key] !== '')
  return valid ? data : null
}

const INPUT_FIELDS = {
  age: { label: 'Age', unit: '' },
  height_cm: { label: 'Height', unit: ' cm' },
  weight_kg: { label: 'Weight', unit: ' kg' },
  equation_sex: { label: 'Sex used in the equation', unit: '' },
  activity_level: { label: 'Activity level', unit: '' },
}

// One sentence for one detail of a 422 reply. The limit comes from the server's reply, so it is not copied here.
function inputProblem(item) {
  const field = INPUT_FIELDS[Array.isArray(item?.loc) ? item.loc[1] : '']
  if (!field) return ''
  const { ge, le } = item.ctx ?? {}
  if (Number.isFinite(ge)) return `${field.label} must be ${ge}${field.unit} or more for this estimate.`
  if (Number.isFinite(le)) return `${field.label} must be ${le}${field.unit} or less for this estimate.`
  return `${field.label} is not valid for this estimate.`
}

// The message for a failed request, from the status code and the server's detail.
export function estimateRequestError(status, detail) {
  if (status === 401) return 'Your session expired. Please sign in again.'
  if (status === 403) return 'This account cannot get nutrition estimates.'
  if (status === 422) {
    const problems = (Array.isArray(detail) ? detail : []).map(inputProblem).filter(Boolean)
    return [...new Set(problems)].join(' ') || 'Some values are not valid for this estimate.'
  }
  return typeof detail === 'string' ? detail : 'Could not get the nutrition estimate. Try again.'
}

// "Moderate", or the saved value itself when it is not a known level.
export function activityText(value) {
  return ACTIVITY_OPTIONS.find((option) => option.value === value)?.label ?? value
}
