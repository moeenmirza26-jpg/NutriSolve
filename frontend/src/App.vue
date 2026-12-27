<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import LandingPage from './components/LandingPage.vue'
import AuthPage from './components/AuthPage.vue'
import AppShell from './components/AppShell.vue'
import HomePage from './components/HomePage.vue'
import PasswordPage from './components/PasswordPage.vue'
import EmptyState from './components/EmptyState.vue'
import DateOfBirthPicker from './components/DateOfBirthPicker.vue'
import PatientsPage from './components/PatientsPage.vue'
import PatientPage from './components/PatientPage.vue'
import PatientForm from './components/PatientForm.vue'
import CalculatorPage from './components/CalculatorPage.vue'
import MyProfilePage from './components/MyProfilePage.vue'
import InviteSentSheet from './components/InviteSentSheet.vue'
import InvitePage from './components/InvitePage.vue'
import ActivityLevelSelect from './components/ActivityLevelSelect.vue'
import NoneOrTextField from './components/NoneOrTextField.vue'
import { House, Users, Calculator, CalendarDays, BookOpen, UserRound } from '@lucide/vue'
import { validateAuth, authError, passwordHint, newPasswordError } from './authValidation.js'
import { readInviteToken, inviteFailureState, resendErrorMessage, INVITE_UNREACHABLE_MESSAGE } from './invite.js'

// NutriSolve Sprint 1: authentication UI and role-aware navigation prototype.
const landing = ref(window.location.pathname === '/')
const mode = ref(window.location.pathname === '/register' ? 'register' : 'login')
const fullName = ref('')
const email = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const message = ref('')
const user = ref(null)
const accessToken = ref('')
const backendStatus = ref('Checking backend...')
const activeSection = ref('overview')

// PB-017 / PB-018: standalone synthetic adult nutrition estimate.
const nutritionForm = ref({ age: 30, weight_kg: 70, height_cm: 175, equation_sex: 'male', activity_level: 'moderate' })
const nutritionResult = ref(null)
const nutritionError = ref('')
const nutritionBusy = ref(false)
// An estimate never sits next to different inputs: changing any input clears the result and the old error.
watch(nutritionForm, () => {
  nutritionResult.value = null
  nutritionError.value = ''
}, { deep: true })
async function estimateNutrition() {
  if (user.value?.role !== 'dietitian' || !accessToken.value) return
  nutritionBusy.value = true
  nutritionError.value = ''
  nutritionResult.value = null
  try {
    const response = await fetch('/api/nutrition/estimate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken.value}` },
      body: JSON.stringify({ ...nutritionForm.value,
        age: Number(nutritionForm.value.age),
        weight_kg: Number(nutritionForm.value.weight_kg),
        height_cm: Number(nutritionForm.value.height_cm),
      }),
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 422) throw new Error('Enter valid adult test values: age 19–78, height 100–230 cm, weight 20–300 kg.')
      if (response.status === 403) throw new Error('Dietitian role required.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not calculate nutrition estimate.')
    }
    nutritionResult.value = data
  } catch (err) {
    nutritionError.value = err instanceof Error ? err.message : 'Calculation failed.'
  } finally {
    nutritionBusy.value = false
  }
}


// PB-036: Patient profile form (prototype; synthetic data only)
const patientProfile = ref({
  date_of_birth: '',
  height_cm: '',
  weight_kg: '',
  activity_level: '',
  dietary_goal: '',
  allergies: '',
  allergies_none: false,
  medical_conditions: '',
  medical_conditions_none: false,
})
const profileLoading = ref(false)
const profileSaving = ref(false)
const profileError = ref('')
const profileNotice = ref('')
const profileSaveError = ref('')
// The saved profile from the server, or null. profileLoaded is true once the server has answered, even when there is no profile.
const myProfile = ref(null)
const profileLoaded = ref(false)
const myEditor = ref(null)

// PB-035: dietitian dashboard. Only uses protected, assignment-scoped endpoints.
const assignedPatients = ref([])
const assignedLoading = ref(false)
const assignedError = ref('')

// Dietitian editor for assigned patients. editor.mode:
//   'account' - new patient account + profile (the server then emails the patient an invite)
//   'create'  - profile for an assigned patient who has none yet
//   'edit'    - change an existing assigned patient's profile
const editor = ref(null)
const editorSaving = ref(false)
const editorError = ref('')
const editorNotice = ref('')
const patientSearch = ref('')
const patientFilter = ref('all')
const openPatientId = ref(null)
// KAN-106: the invite result after an account is created. Shown in a sheet until the dietitian closes it.
const inviteSent = ref(null)
const inviteSentBusy = ref(false)
const inviteSentError = ref('')
// The patient page's invite card: which patient is busy, and the result for that card.
const inviteBusyPatientId = ref(null)
const inviteNotice = ref('')
const inviteError = ref('')

// KAN-106: the sign-in invite screen. The token is read once from the # part of the address, kept in memory,
// and removed from the address bar.
const inviteOpen = ref(window.location.pathname === '/invite')
const inviteToken = ref(inviteOpen.value ? readInviteToken(window.location.hash) : '')
if (inviteOpen.value) history.replaceState(null, '', '/invite')
const invite = ref({ status: 'loading', firstName: '', dietitianName: '', error: '' })
const invitePassword = ref('')
const inviteConfirm = ref('')
const inviteSaving = ref(false)

// KAN-43: every assigned patient by name, including patients without a profile yet.
const roster = ref([])
const rosterLoading = ref(false)
const rosterError = ref('')

async function loadRoster() {
  if (user.value?.role !== 'dietitian' || !accessToken.value) return
  rosterLoading.value = true
  rosterError.value = ''
  try {
    const response = await fetch('/api/patients/roster', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    })
    const data = await readJsonResponse(response)
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Unable to load patient names.')
    if (!Array.isArray(data)) throw new Error('Unexpected patient roster response.')
    roster.value = data
  } catch (err) {
    roster.value = []
    rosterError.value = err instanceof Error ? err.message : 'Unable to load patient names.'
  } finally {
    rosterLoading.value = false
  }
}

function profileFor(patientId) {
  return assignedPatients.value.find((patient) => patient.user_id === patientId)
}

function emptyProfileForm() {
  return {
    date_of_birth: '', height_cm: '', weight_kg: '',
    activity_level: '', dietary_goal: '', allergies: '', allergies_none: false, medical_conditions: '', medical_conditions_none: false,
  }
}

function resetDietitianData() {
  assignedPatients.value = []
  roster.value = []
  rosterError.value = ''
  assignedError.value = ''
  inviteSent.value = null
  inviteSentError.value = ''
  inviteNotice.value = ''
  inviteError.value = ''
  openPatientId.value = null
  patientSearch.value = ''
  patientFilter.value = 'all'
  closeEditor()
}

function closeEditor() {
  editor.value = null
  editorError.value = ''
  editorNotice.value = ''
}

function dismissInviteSent() {
  inviteSent.value = null
  inviteSentError.value = ''
}

function openCreateAccount() {
  editor.value = { mode: 'account', patientId: '', patientNumber: null, fullName: '', email: '', form: emptyProfileForm() }
  editorError.value = ''
  editorNotice.value = ''
}

function openCreateProfile(item) {
  editor.value = {
    mode: 'create', patientId: item.patient_id, patientNumber: item.patient_number,
    fullName: item.full_name, email: '', form: emptyProfileForm(),
  }
  editorError.value = ''
  editorNotice.value = ''
}

function openEditProfile(row) {
  const p = row.profile
  if (!p) return
  editor.value = {
    mode: 'edit', patientId: row.patient_id, patientNumber: row.patient_number, fullName: row.full_name, email: '',
    form: {
      date_of_birth: p.date_of_birth ?? '',
      height_cm: p.height_cm == null ? '' : String(p.height_cm),
      weight_kg: p.weight_kg == null ? '' : String(p.weight_kg),
      activity_level: p.activity_level ?? '',
      dietary_goal: p.dietary_goal ?? '',
      ...profileAnswers(p.allergies, p.medical_conditions),
    },
  }
  editorError.value = ''
  editorNotice.value = ''
}

// The patient list. Each row carries its profile from the assigned-patients list, so opening a patient needs no extra request.
const patientRows = computed(() =>
  roster.value.map((item) => ({ ...item, profile: item.has_profile ? profileFor(item.patient_id) ?? null : null }))
)
const openPatientRow = computed(() => patientRows.value.find((row) => row.patient_id === openPatientId.value) ?? null)

function openPatient(patientId) {
  closeEditor()
  inviteNotice.value = ''
  inviteError.value = ''
  openPatientId.value = patientId
}

function closePatient() {
  openPatientId.value = null
  editorNotice.value = ''
  inviteNotice.value = ''
  inviteError.value = ''
}

function openPatientFromHome(patientId) {
  selectSection('patients')
  openPatient(patientId)
}

function showAllPatients() {
  patientSearch.value = ''
  patientFilter.value = 'all'
}

function retryPatients() {
  loadAssignedPatients()
}

function accountError(status, data) {
  if (status === 401) return 'Session expired. Please sign in again.'
  if (status === 403) return 'This account does not have dietitian access.'
  if (status === 409) return 'An account with that email already exists.'
  if (status === 422 && Array.isArray(data.detail)) {
    if (data.detail.some((d) => d.loc?.includes('email'))) return 'Enter a valid email address in lowercase letters.'
    if (data.detail.some((d) => d.loc?.includes('full_name'))) return 'Enter the patient\'s full name (2 to 100 characters).'
  }
  if (status === 422) return 'Check the date, height, weight and selected options.'
  return typeof data.detail === 'string' ? data.detail : 'Could not create the patient account.'
}

async function saveAssignedProfile() {
  if (user.value?.role !== 'dietitian' || !accessToken.value || !editor.value || editorSaving.value) return
  const current = editor.value
  const { mode, form } = current
  if (mode === 'account') {
    if (current.fullName.trim().length < 2) {
      editorError.value = 'Enter the patient\'s full name.'
      return
    }
    if (!current.email.trim()) {
      editorError.value = 'Enter the patient\'s email address.'
      return
    }
  }
  const missingError = requiredProfileError(form)
  if (missingError) {
    editorError.value = missingError
    return
  }
  editorSaving.value = true
  editorError.value = ''
  editorNotice.value = ''
  try {
    if (mode === 'account') {
      const response = await fetch('/api/patients/accounts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken.value}` },
        body: JSON.stringify({
          full_name: current.fullName.trim(),
          email: current.email.trim(),
          ...profileFormToPayload(form),
        }),
      })
      const data = await readJsonResponse(response)
      if (!response.ok) throw new Error(accountError(response.status, data))
      editor.value = null
      inviteSent.value = {
        patientId: data.patient_id,
        patientNumber: data.patient_number,
        fullName: data.full_name,
        email: data.email,
        inviteStatus: data.invite_status,
      }
      inviteSentError.value = ''
      await loadAssignedPatients()
      return
    }

    const response = await fetch(`/api/patients/assigned/${encodeURIComponent(current.patientId)}`, {
      method: mode === 'create' ? 'POST' : 'PUT',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken.value}` },
      body: JSON.stringify(profileFormToPayload(form)),
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 401) throw new Error('Session expired. Please sign in again.')
      if (response.status === 403) throw new Error('This account does not have dietitian access or must change its password first.')
      if (response.status === 404) throw new Error('This patient is not assigned to you, or no profile exists for them yet.')
      if (response.status === 409) throw new Error('A profile already exists for this patient. Use Edit instead.')
      if (response.status === 422) throw new Error('Check the date, height, weight and selected options.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not save patient profile.')
    }
    editor.value = null
    openPatientId.value = current.patientId
    await loadAssignedPatients()
    editorNotice.value = mode === 'create' ? 'Patient profile created.' : 'Patient profile updated.'
  } catch (err) {
    editorError.value = err instanceof Error ? err.message : 'Could not save patient profile.'
  } finally {
    editorSaving.value = false
  }
}

async function loadAssignedPatients() {
  if (user.value?.role !== 'dietitian' || !accessToken.value) return
  loadRoster()
  assignedLoading.value = true
  assignedError.value = ''
  try {
    const response = await fetch('/api/patients/assigned', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 401) throw new Error('Session expired. Log out and sign in again.')
      if (response.status === 403) throw new Error('This account does not have dietitian access.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Unable to load assigned patients.')
    }
    if (!Array.isArray(data)) throw new Error('Unexpected patient list response.')
    assignedPatients.value = data
  } catch (err) {
    assignedPatients.value = []
    assignedError.value = err instanceof Error ? err.message : 'Unable to load assigned patients.'
  } finally {
    assignedLoading.value = false
  }
}

function clearPatientProfile() {
  patientProfile.value = emptyProfileForm()
  myProfile.value = null
  profileLoaded.value = false
  myEditor.value = null
  profileError.value = ''
  profileSaveError.value = ''
  profileNotice.value = ''
}

function mapPatientProfile(value) {
  patientProfile.value = {
    date_of_birth: value.date_of_birth ?? '',
    height_cm: value.height_cm == null ? '' : String(value.height_cm),
    weight_kg: value.weight_kg == null ? '' : String(value.weight_kg),
    activity_level: value.activity_level ?? '',
    dietary_goal: value.dietary_goal ?? '',
    ...profileAnswers(value.allergies, value.medical_conditions),
  }
}

async function loadPatientProfile() {
  if (user.value?.role !== 'patient' || !accessToken.value) return
  profileLoading.value = true
  profileError.value = ''
  profileNotice.value = ''
  try {
    const response = await fetch('/api/patients/me', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    })
    if (response.status === 404) {
      myProfile.value = null
      patientProfile.value = emptyProfileForm()
      profileLoaded.value = true
      return
    }
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 401) throw new Error('Your session expired. Please log out and sign in again.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Unable to load patient profile.')
    }
    myProfile.value = data
    profileLoaded.value = true
    mapPatientProfile(data)
  } catch (err) {
    myProfile.value = null
    profileError.value = err instanceof Error ? err.message : 'Unable to load patient profile.'
  } finally {
    profileLoading.value = false
  }
}

// KAN-44: required profile fields. Allergies and medical conditions need an answer:
// either text, or the "No known" box, which saves "None".
const PROFILE_REQUIRED_FIELDS = [
  ['date_of_birth', 'date of birth'],
  ['height_cm', 'height'],
  ['weight_kg', 'weight'],
  ['activity_level', 'activity level'],
  ['dietary_goal', 'dietary goal'],
]

// A saved "None" loads as the box being ticked, with an empty text box.
function answerFields(value) {
  const saved = String(value ?? '')
  const none = saved.trim().toLowerCase() === 'none'
  return { text: none ? '' : saved, none }
}

function profileAnswers(allergies, conditions) {
  const a = answerFields(allergies)
  const c = answerFields(conditions)
  return {
    allergies: a.text,
    allergies_none: a.none,
    medical_conditions: c.text,
    medical_conditions_none: c.none,
  }
}

function answerErrors(p) {
  const missing = []
  if (!p.allergies_none && String(p.allergies ?? '').trim() === '') {
    missing.push('allergies (fill in or tick "No known allergies")')
  }
  if (!p.medical_conditions_none && String(p.medical_conditions ?? '').trim() === '') {
    missing.push('medical conditions (fill in or tick "No known medical conditions")')
  }
  return missing
}

function requiredProfileError(p) {
  const missing = [
    ...PROFILE_REQUIRED_FIELDS
      .filter(([key]) => String(p[key] ?? '').trim() === '')
      .map(([, label]) => label),
    ...answerErrors(p),
  ]
  return missing.length ? `Complete the required fields: ${missing.join(', ')}.` : ''
}

function profileFormToPayload(p) {
  return {
    date_of_birth: p.date_of_birth || null,
    height_cm: p.height_cm === '' ? null : Number(p.height_cm),
    weight_kg: p.weight_kg === '' ? null : Number(p.weight_kg),
    activity_level: p.activity_level || null,
    dietary_goal: p.dietary_goal || null,
    allergies: p.allergies_none ? 'None' : p.allergies.trim(),
    medical_conditions: p.medical_conditions_none ? 'None' : p.medical_conditions.trim(),
  }
}

async function savePatientProfile() {
  if (user.value?.role !== 'patient' || !accessToken.value || profileSaving.value) return
  const missingError = requiredProfileError(patientProfile.value)
  if (missingError) {
    profileSaveError.value = missingError
    return
  }
  profileSaving.value = true
  profileSaveError.value = ''
  profileNotice.value = ''
  try {
    const response = await fetch('/api/patients/me', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${accessToken.value}`,
      },
      body: JSON.stringify(profileFormToPayload(patientProfile.value)),
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 401) throw new Error('Session expired. Please sign in again.')
      if (response.status === 422) throw new Error('Check the date, height, weight and selected options.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not save profile.')
    }
    myProfile.value = data
    profileLoaded.value = true
    mapPatientProfile(data)
    myEditor.value = null
    profileNotice.value = 'Your profile is saved.'
  } catch (err) {
    profileSaveError.value = err instanceof Error ? err.message : 'Could not save profile.'
  } finally {
    profileSaving.value = false
  }
}
// Opens the same form for editing or for the first profile. The form fills from the saved profile.
function openMyProfileEditor() {
  if (myProfile.value) mapPatientProfile(myProfile.value)
  else patientProfile.value = emptyProfileForm()
  profileNotice.value = ''
  profileSaveError.value = ''
  myEditor.value = {
    mode: 'self', patientId: '', patientNumber: user.value?.patient_number ?? null,
    fullName: user.value?.full_name ?? '', email: '', form: patientProfile.value,
  }
}

function closeMyEditor() {
  myEditor.value = null
  profileSaveError.value = ''
}


function selectSection(sectionId) {
  activeSection.value = sectionId
  if (sectionId === 'patients') openPatientId.value = null
  if ((sectionId === 'profile' || sectionId === 'overview') && user.value?.role === 'patient') loadPatientProfile()
  if (sectionId === 'patients' && user.value?.role === 'dietitian') loadAssignedPatients()
  if (sectionId === 'overview' && user.value?.role === 'dietitian') loadRoster()
}


// KAN-106: send or resend a patient's invite. A new email, when given, is saved first.
async function requestInvite(patientId, newEmail = '') {
  const response = await fetch(`/api/patients/assigned/${encodeURIComponent(patientId)}/invite`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken.value}` },
    body: JSON.stringify(newEmail ? { email: newEmail } : {}),
  })
  const data = await readJsonResponse(response)
  if (!response.ok) throw new Error(resendErrorMessage(response.status, data.detail))
  return data
}

// The patient page's invite card. newEmail is '' to resend to the address already on the account.
async function resendInvite(row, newEmail = '') {
  if (inviteBusyPatientId.value || !accessToken.value) return
  inviteBusyPatientId.value = row.patient_id
  inviteNotice.value = ''
  inviteError.value = ''
  try {
    const data = await requestInvite(row.patient_id, newEmail)
    inviteNotice.value = data.invite_status === 'failed'
      ? 'The invite email could not be sent. Try again.'
      : `Invite sent to ${data.email}. The link works once and lasts 48 hours.`
    await loadRoster()
  } catch (err) {
    inviteError.value = err instanceof Error ? err.message : 'Could not send the invite. Try again.'
  } finally {
    inviteBusyPatientId.value = null
  }
}

// The sheet after account creation.
async function resendFromSheet() {
  if (!inviteSent.value || inviteSentBusy.value) return
  inviteSentBusy.value = true
  inviteSentError.value = ''
  try {
    const data = await requestInvite(inviteSent.value.patientId)
    inviteSent.value = { ...inviteSent.value, email: data.email, inviteStatus: data.invite_status }
    await loadRoster()
  } catch (err) {
    inviteSentError.value = err instanceof Error ? err.message : 'Could not send the invite. Try again.'
  } finally {
    inviteSentBusy.value = false
  }
}

// The invite screen: checks the link once, and again when the patient asks to try again.
async function checkInvite() {
  if (!inviteToken.value) {
    invite.value = { ...invite.value, status: 'invalid', error: '' }
    return
  }
  invite.value = { ...invite.value, status: 'loading', error: '' }
  try {
    const response = await fetch('/api/auth/invite/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: inviteToken.value }),
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      invite.value = { ...invite.value, status: inviteFailureState(response.status, data.detail), error: INVITE_UNREACHABLE_MESSAGE }
      return
    }
    invite.value = {
      status: 'valid',
      firstName: data.patient_first_name,
      dietitianName: data.dietitian_name || 'Your dietitian',
      error: '',
    }
  } catch {
    invite.value = { ...invite.value, status: 'unreachable', error: INVITE_UNREACHABLE_MESSAGE }
  }
}

// Sets the password. The invite is used up only when the server accepts it.
async function setInvitePassword() {
  if (inviteSaving.value) return
  const problem = newPasswordError(invitePassword.value, inviteConfirm.value)
  if (problem) {
    invite.value = { ...invite.value, error: problem }
    return
  }
  inviteSaving.value = true
  invite.value = { ...invite.value, error: '' }
  try {
    const response = await fetch('/api/auth/invite/accept', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: inviteToken.value, new_password: invitePassword.value }),
    })
    if (response.status === 204) {
      backToSignIn()
      message.value = 'Password set. Please sign in.'
      return
    }
    const data = await readJsonResponse(response)
    if (response.status === 404 || response.status === 410) {
      invite.value = { ...invite.value, status: inviteFailureState(response.status, data.detail), error: '' }
      return
    }
    if (response.status === 422) {
      invite.value = { ...invite.value, error: passwordHint }
      return
    }
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not set the password. Try again.')
  } catch (err) {
    const text = err instanceof TypeError
      ? 'We could not reach NutriSolve. Your password was not set. Try again.'
      : err instanceof Error ? err.message : 'Could not set the password. Try again.'
    invite.value = { ...invite.value, error: text }
  } finally {
    inviteSaving.value = false
  }
}

// Leaves the invite screen for sign-in. The token is cleared from memory.
function backToSignIn() {
  inviteOpen.value = false
  inviteToken.value = ''
  invitePassword.value = ''
  inviteConfirm.value = ''
  mode.value = 'login'
  error.value = ''
  history.replaceState(null, '', '/login')
}

// Password change: forced when the server flags the account (dietitian-created patients), optional otherwise.
const passwordForm = ref({ current: '', next: '', confirm: '' })
const passwordError = ref('')
const passwordNotice = ref('')
const passwordSaving = ref(false)

async function submitChangePassword() {
  if (passwordSaving.value || !accessToken.value) return
  passwordError.value = ''
  passwordNotice.value = ''
  const problem = newPasswordError(passwordForm.value.next, passwordForm.value.confirm)
  if (problem) {
    passwordError.value = problem
    return
  }
  passwordSaving.value = true
  try {
    const response = await fetch('/api/auth/change-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken.value}` },
      body: JSON.stringify({
        current_password: passwordForm.value.current,
        new_password: passwordForm.value.next,
      }),
    })
    if (response.status === 204) {
      passwordForm.value = { current: '', next: '', confirm: '' }
      user.value = { ...user.value, must_change_password: false }
      passwordNotice.value = 'Your password has been changed.'
      return
    }
    const data = await readJsonResponse(response)
    if (response.status === 401) throw new Error('Your session expired. Please sign in again.')
    if (response.status === 400) throw new Error('The current password is incorrect.')
    if (response.status === 422) throw new Error(typeof data.detail === 'string' ? data.detail : passwordHint)
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not change the password.')
  } catch (err) {
    passwordError.value = err instanceof Error ? err.message : 'Could not change the password.'
  } finally {
    passwordSaving.value = false
  }
}

// Navigation for each role. The ids are the section ids that selectSection uses.
const roleNavigation = computed(() => {
  switch (user.value?.role) {
    case 'dietitian':
      return [
        { id: 'overview', label: 'Home', icon: House },
        { id: 'patients', label: 'Patients', icon: Users },
        { id: 'nutrition', label: 'Calculator', icon: Calculator },
        { id: 'plans', label: 'Meal plans', icon: CalendarDays },
      ]
    case 'admin':
      return [
        { id: 'overview', label: 'Home', icon: House },
        { id: 'users', label: 'People', icon: Users },
        { id: 'recipes', label: 'Recipes', icon: BookOpen },
      ]
    default:
      return [
        { id: 'overview', label: 'Home', icon: House },
        { id: 'myplans', label: 'My plan', icon: CalendarDays },
        { id: 'profile', label: 'My profile', icon: UserRound },
      ]
  }
})

const roleLabel = computed(() => {
  switch (user.value?.role) {
    case 'dietitian':
      return 'Dietitian'
    case 'admin':
      return 'Administrator'
    default:
      return 'Patient'
  }
})

// Sections that are not built yet. Each one shows EmptyState.
const emptyStates = {
  plans: { icon: CalendarDays, title: 'Meal plans', text: 'Meal plans waiting for your review will appear here.' },
  myplans: { icon: CalendarDays, title: 'My plan', text: 'Your meal plan will appear here once your dietitian approves it.' },
  users: { icon: Users, title: 'People', text: 'Accounts and their roles will appear here.' },
  recipes: { icon: BookOpen, title: 'Recipes', text: 'Recipes will appear here.' },
}
const fallbackEmptyState = { icon: House, title: 'Nothing here yet', text: 'Choose a section from the menu.' }
const emptyState = computed(() => emptyStates[activeSection.value] ?? fallbackEmptyState)

onMounted(() => {
  if (inviteOpen.value) checkInvite()
})

onMounted(async () => {
  try {
    const response = await fetch('/api/health', { signal: AbortSignal.timeout(5000) })
    backendStatus.value = response.ok ? 'Backend connected' : 'Backend unavailable'
  } catch {
    backendStatus.value = 'Backend unavailable'
  }
})

function switchMode() {
  mode.value = mode.value === 'login' ? 'register' : 'login'
  history.replaceState(null, '', mode.value === 'register' ? '/register' : '/login')
  error.value = ''
  message.value = ''
  password.value = ''
}

// The sign-in screen's logo goes back to the landing page, as the old "Back to home" link did.
function goHome() {
  window.location.assign('/')
}

async function readJsonResponse(response) {
  const text = await response.text()
  if (!text) throw new Error('The server returned an empty response. Check the backend and Vite proxy.')
  try {
    return JSON.parse(text)
  } catch {
    throw new Error('The server did not return valid JSON. Check the backend and Vite proxy.')
  }
}

async function submitForm() {
  if (loading.value) return
  loading.value = true
  error.value = ''
  message.value = ''

  const registering = mode.value === 'register'
  try {
    const validation = validateAuth(email.value.trim(), password.value, registering)
    if (validation) throw new Error(validation)
    const payload = {
      email: email.value.trim(),
      password: password.value,
    }
    if (registering) payload.full_name = fullName.value.trim()

    const response = await fetch(registering ? '/api/auth/register' : '/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    const data = await readJsonResponse(response)

    if (!response.ok) {
      throw new Error(authError(response.status, data.detail, registering))
    }

    if (registering) {
      mode.value = 'login'
      history.replaceState(null, '', '/login')
      password.value = ''
      message.value = 'Account created. Please sign in.'
      return
    }

    if (!data.access_token) throw new Error('Login returned no access token.')
    // Sprint 1 prototype: token is held in memory only.
    accessToken.value = data.access_token
    password.value = ''

    const profileResponse = await fetch('/api/auth/me', {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    })
    if (!profileResponse.ok) throw new Error('Could not verify your account. Please sign in again.')
    user.value = await readJsonResponse(profileResponse)
    activeSection.value = 'overview'
    clearPatientProfile()
    resetDietitianData()
    nutritionResult.value = null
    if (user.value.role === 'dietitian') loadRoster()
    if (user.value.role === 'patient') loadPatientProfile()
    message.value = 'Login successful.'
  } catch (err) {
    accessToken.value = ''
    user.value = null
    error.value = err instanceof Error ? err.message : 'Unexpected error. Please try again.'
  } finally {
    loading.value = false
  }
}

function logout() {
  passwordForm.value = { current: '', next: '', confirm: '' }
  passwordError.value = ''
  passwordNotice.value = ''
  accessToken.value = ''
  user.value = null
  password.value = ''
  activeSection.value = 'overview'
  clearPatientProfile()
  resetDietitianData()
  nutritionResult.value = null
  error.value = ''
  message.value = ''
}
</script>

<template>
  <LandingPage v-if="landing && !user" />
  <InvitePage
    v-else-if="inviteOpen && !user"
    :state="invite.status"
    :first-name="invite.firstName"
    :dietitian-name="invite.dietitianName"
    :password="invitePassword"
    :confirm="inviteConfirm"
    :error="invite.error"
    :saving="inviteSaving"
    @update:password="invitePassword = $event"
    @update:confirm="inviteConfirm = $event"
    @submit="setInvitePassword"
    @retry="checkInvite"
    @back="backToSignIn"
    @home="goHome"
  />
  <AuthPage
    v-else-if="!user"
    :mode="mode"
    :full-name="fullName"
    :email="email"
    :password="password"
    :loading="loading"
    :error="error"
    :message="message"
    @update:fullName="fullName = $event"
    @update:email="email = $event"
    @update:password="password = $event"
    @submit="submitForm"
    @switch-mode="switchMode"
    @home="goHome"
  />
  <div v-else>
    <AppShell
      :nav-items="roleNavigation"
      :active-section="activeSection"
      :must-change-password="user.must_change_password"
      :user-name="user.full_name"
      :user-role="roleLabel"
      @navigate="selectSection"
      @password="selectSection('password')"
      @signout="logout"
    >
      <p v-if="backendStatus === 'Backend unavailable'" class="mb-4 rounded-lg border border-destructive/30 bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">
        The backend is unavailable. Some information may not load.
      </p>

      <PasswordPage
        v-if="user.must_change_password || activeSection === 'password'"
        :forced="user.must_change_password"
        :current="passwordForm.current"
        :next="passwordForm.next"
        :confirm="passwordForm.confirm"
        :error="passwordError"
        :notice="passwordNotice"
        :saving="passwordSaving"
        @update:current="passwordForm.current = $event"
        @update:next="passwordForm.next = $event"
        @update:confirm="passwordForm.confirm = $event"
        @submit="submitChangePassword"
      />
      <HomePage
        v-else-if="activeSection === 'overview'"
        :role="user.role"
        :user-name="user.full_name"
        :roster="roster"
        :roster-loading="rosterLoading"
        :roster-error="rosterError"
        :patient-profile-missing="profileLoaded && !myProfile"
        @open-patient="openPatientFromHome"
        @open-profile="selectSection('profile')"
      />
            <div v-else-if="activeSection === 'patients' && user.role === 'dietitian'">
              <template v-if="openPatientRow">
                <PatientPage
                  :row="openPatientRow"
                  :notice="editorNotice"
                  :invite-busy="inviteBusyPatientId === openPatientRow.patient_id"
                  :invite-notice="inviteNotice"
                  :invite-error="inviteError"
                  @back="closePatient"
                  @edit="openEditProfile(openPatientRow)"
                  @complete="openCreateProfile(openPatientRow)"
                  @resend="(email) => resendInvite(openPatientRow, email)"
                />
              </template>
              <template v-else>
                <PatientsPage
                  v-model:search="patientSearch"
                  v-model:filter="patientFilter"
                  :rows="patientRows"
                  :loading="assignedLoading || rosterLoading"
                  :error="assignedError || rosterError"
                  :notice="editorNotice"
                  @open="openPatient"
                  @add="openCreateAccount"
                  @retry="retryPatients"
                  @show-all="showAllPatients"
                />
              </template>
              <PatientForm
                v-if="editor"
                :editor="editor"
                :saving="editorSaving"
                :error="editorError"
                @save="saveAssignedProfile"
                @close="closeEditor"
              />
              <InviteSentSheet
                :info="inviteSent"
                :busy="inviteSentBusy"
                :error="inviteSentError"
                @done="dismissInviteSent"
                @resend="resendFromSheet"
              />
            </div>
            <div v-else-if="activeSection === 'nutrition' && user.role === 'dietitian'">
              <CalculatorPage
                :form="nutritionForm"
                :result="nutritionResult"
                :error="nutritionError"
                :busy="nutritionBusy"
                @submit="estimateNutrition"
              />
            </div>
            <div v-else-if="activeSection === 'profile' && user.role === 'patient'">
              <MyProfilePage
                :profile="myProfile"
                :name="user.full_name"
                :patient-number="user.patient_number"
                :loading="profileLoading || (!profileLoaded && !profileError)"
                :error="profileError"
                :notice="profileNotice"
                @edit="openMyProfileEditor"
                @fill="openMyProfileEditor"
                @retry="loadPatientProfile"
              />
              <PatientForm
                v-if="myEditor"
                :editor="myEditor"
                :saving="profileSaving"
                :error="profileSaveError"
                @save="savePatientProfile"
                @close="closeMyEditor"
              />
            </div>
      <EmptyState v-else :icon="emptyState.icon" :title="emptyState.title" :text="emptyState.text" />
    </AppShell>
  </div>
</template>

<style scoped>
/* Styles for the Patients, Calculator and My profile content. Colours come from the theme tokens in main.css. */
h2 { margin: 0 0 6px; color: var(--foreground); font-size: 22px; font-weight: 600; }
h3 { margin: 0 0 8px; color: var(--foreground); font-size: 15px; font-weight: 600; }
small { color: var(--muted-foreground); display: block; margin-top: 6px; }
label { display: block; margin-bottom: 6px; color: var(--foreground); font-weight: 500; }
input, select, textarea {
  display: block; box-sizing: border-box; width: 100%; padding: 10px 12px;
  border: 1px solid var(--input); border-radius: 8px; background: #fff;
  color: var(--foreground); font: inherit;
}
textarea { resize: vertical; }
input:focus, select:focus, textarea:focus { border-color: var(--ring); outline: 2px solid var(--accent); outline-offset: 0; }

</style>
