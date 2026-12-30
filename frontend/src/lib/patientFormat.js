// Display helpers for patient data. They only format what the API returns; they never invent values.
import { ALLERGEN_OPTIONS, CONDITION_OPTIONS, isNoneText, itemLabels } from './patientAnswers.js'

export const ACTIVITY_OPTIONS = [
  { value: 'sedentary', label: 'Sedentary', description: 'Mostly sitting, such as a desk job, little or no exercise' },
  { value: 'light', label: 'Light', description: 'Light exercise 1 to 3 days a week' },
  { value: 'moderate', label: 'Moderate', description: 'Moderate exercise 3 to 5 days a week' },
  { value: 'active', label: 'Active', description: 'Hard exercise 6 to 7 days a week' },
  { value: 'very_active', label: 'Very active', description: 'Hard daily training or a physically demanding job' },
]

// KAN-104: the goals a user can choose. Keep the values in step with validate_goal in backend/patients.py.
export const GOAL_OPTIONS = [
  { value: 'weight_loss', label: 'Lose weight' },
  { value: 'maintenance', label: 'Maintain weight' },
  { value: 'weight_gain', label: 'Gain weight' },
]

// Every goal a profile can have. general_health is no longer offered, but older profiles still have it.
export const GOAL_LABELS = {
  ...Object.fromEntries(GOAL_OPTIONS.map((option) => [option.value, option.label])),
  general_health: 'General health',
}

export function activityLabel(value) {
  return ACTIVITY_OPTIONS.find((option) => option.value === value)?.label ?? ''
}

export function goalLabel(value) {
  return GOAL_LABELS[value] ?? ''
}

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]

// "1990-02-03" becomes "3 February 1990". Built from the parts, so no time zone can shift it.
export function longDate(value) {
  const [year, month, day] = String(value ?? '').split('-').map(Number)
  if (!year || !month || !day) return ''
  return `${day} ${MONTH_NAMES[month - 1]} ${year}`
}

// Age in whole years from a YYYY-MM-DD date of birth. Built from the date's parts, so no time zone shifts it.
export function ageFrom(dateOfBirth, now = new Date()) {
  if (!dateOfBirth) return null
  const [year, month, day] = dateOfBirth.split('-').map(Number)
  const thisMonth = now.getMonth() + 1
  const hadBirthday = thisMonth > month || (thisMonth === month && now.getDate() >= day)
  return now.getFullYear() - year - (hadBirthday ? 0 : 1)
}

// Body mass index: kg divided by metres squared, one decimal place. Empty when a value is missing.
export function bmiFrom(heightCm, weightKg) {
  if (!heightCm || !weightKg) return ''
  const metres = Number(heightCm) / 100
  return (Number(weightKg) / (metres * metres)).toFixed(1)
}

// Allergies and medical conditions: the ticked items first, then the "Other" text.
// "kind" is 'text' for a real answer, otherwise 'muted'.
function answerView(options, items, value) {
  const labels = itemLabels(options, items)
  const text = String(value ?? '').trim()
  if (labels.length === 0 && isNoneText(text)) return { kind: 'muted', text: 'None known' }
  const parts = text && !isNoneText(text) ? [...labels, text] : labels
  if (parts.length === 0) return { kind: 'muted', text: 'Not answered' }
  return { kind: 'text', text: parts.join(', ') }
}

// Both take a profile from the API, or null when there is none.
export function allergiesView(profile) {
  return answerView(ALLERGEN_OPTIONS, profile?.allergens, profile?.allergies)
}

export function conditionsView(profile) {
  return answerView(CONDITION_OPTIONS, profile?.conditions, profile?.medical_conditions)
}
