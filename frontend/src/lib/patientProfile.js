// The patient profile form: empty, filled from the API, and sent back to the API.
import { answersFromProfile, answersToPayload, emptyAnswers } from './patientAnswers.js'

export function emptyProfileForm() {
  return {
    date_of_birth: '', height_cm: '', weight_kg: '',
    activity_level: '', dietary_goal: '', updated_at: null, ...emptyAnswers(),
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
    // When the profile was last saved. It is sent back so an outdated save is rejected.
    updated_at: profile.updated_at ?? null,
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

// For saving over a profile (PUT). Creating one (POST) uses profileFormToPayload.
export function profileFormToUpdate(form) {
  return { ...profileFormToPayload(form), expected_updated_at: form.updated_at }
}
