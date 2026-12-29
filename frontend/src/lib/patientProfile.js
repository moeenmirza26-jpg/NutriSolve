// The patient profile form: empty, filled from the API, and sent back to the API.
import { answersFromProfile, answersToPayload, emptyAnswers } from './patientAnswers.js'

export function emptyProfileForm() {
  return {
    date_of_birth: '', height_cm: '', weight_kg: '',
    activity_level: '', dietary_goal: '', ...emptyAnswers(),
  }
}

// The form fields for a profile from the API. A missing value stays empty; it never gets a default.
export function formFromProfile(profile) {
  return {
    date_of_birth: profile.date_of_birth ?? '',
    height_cm: profile.height_cm == null ? '' : String(profile.height_cm),
    weight_kg: profile.weight_kg == null ? '' : String(profile.weight_kg),
    activity_level: profile.activity_level ?? '',
    dietary_goal: profile.dietary_goal ?? '',
    ...answersFromProfile(profile),
  }
}

export function profileFormToPayload(form) {
  return {
    date_of_birth: form.date_of_birth || null,
    height_cm: form.height_cm === '' ? null : Number(form.height_cm),
    weight_kg: form.weight_kg === '' ? null : Number(form.weight_kg),
    activity_level: form.activity_level || null,
    dietary_goal: form.dietary_goal || null,
    ...answersToPayload(form),
  }
}
