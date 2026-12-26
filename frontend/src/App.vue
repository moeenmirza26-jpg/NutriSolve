<script setup>
import { computed, onMounted, ref } from 'vue'
import LandingPage from './components/LandingPage.vue'
import AuthPage from './components/AuthPage.vue'
import AppShell from './components/AppShell.vue'
import HomePage from './components/HomePage.vue'
import PasswordPage from './components/PasswordPage.vue'
import EmptyState from './components/EmptyState.vue'
import DateOfBirthPicker from './components/DateOfBirthPicker.vue'
import ActivityLevelSelect from './components/ActivityLevelSelect.vue'
import NoneOrTextField from './components/NoneOrTextField.vue'
import { House, Users, Calculator, CalendarDays, BookOpen, UserRound } from '@lucide/vue'
import { validateAuth, authError, passwordHint, newPasswordError } from './authValidation.js'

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

// PB-035: dietitian dashboard. Only uses protected, assignment-scoped endpoints.
const assignedPatients = ref([])
const selectedPatient = ref(null)
const assignedLoading = ref(false)
const assignedError = ref('')
const detailLoading = ref(false)
const detailError = ref('')

// Dietitian editor for assigned patients. editor.mode:
//   'account' - new patient account + profile (server generates the temporary password)
//   'create'  - profile for an assigned patient who has none yet
//   'edit'    - change an existing assigned patient's profile
const editor = ref(null)
const editorSaving = ref(false)
const editorError = ref('')
const editorNotice = ref('')
// Shown once after an account is created. Cleared when the dietitian dismisses it.
const temporaryPassword = ref(null)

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
  selectedPatient.value = null
  assignedError.value = ''
  detailError.value = ''
  temporaryPassword.value = null
  closeEditor()
}

function closeEditor() {
  editor.value = null
  editorError.value = ''
  editorNotice.value = ''
}

function dismissTemporaryPassword() {
  temporaryPassword.value = null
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

function openEditProfile() {
  if (!selectedPatient.value) return
  const p = selectedPatient.value
  editor.value = {
    mode: 'edit', patientId: p.user_id, patientNumber: p.patient_number, fullName: p.full_name, email: '',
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
      temporaryPassword.value = {
        patientNumber: data.patient_number,
        fullName: data.full_name,
        password: data.temporary_password,
      }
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
    await loadAssignedPatients()
    // Write responses carry profile fields only; refetch so the patient's name is shown.
    await viewAssignedPatient(current.patientId)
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
  selectedPatient.value = null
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

async function viewAssignedPatient(patientId) {
  if (user.value?.role !== 'dietitian' || !accessToken.value) return
  detailLoading.value = true
  detailError.value = ''
  selectedPatient.value = null
  closeEditor()
  try {
    const response = await fetch(`/api/patients/assigned/${encodeURIComponent(patientId)}`, {
      headers: { Authorization: `Bearer ${accessToken.value}` },
    })
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 404) throw new Error('This profile was not found or is not assigned to you.')
      if (response.status === 401) throw new Error('Session expired. Log out and sign in again.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Unable to load this profile.')
    }
    selectedPatient.value = data
  } catch (err) {
    detailError.value = err instanceof Error ? err.message : 'Unable to load this profile.'
  } finally {
    detailLoading.value = false
  }
}

function clearPatientProfile() {
  patientProfile.value = {
    date_of_birth: '', height_cm: '', weight_kg: '',
    activity_level: '', dietary_goal: '', allergies: '', allergies_none: false, medical_conditions: '', medical_conditions_none: false,
  }
  profileError.value = ''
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
      clearPatientProfile()
      profileNotice.value = 'No patient profile saved yet. Complete the form below.'
      return
    }
    const data = await readJsonResponse(response)
    if (!response.ok) {
      if (response.status === 401) throw new Error('Your session expired. Please log out and sign in again.')
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Unable to load patient profile.')
    }
    mapPatientProfile(data)
  } catch (err) {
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
    profileError.value = missingError
    return
  }
  profileSaving.value = true
  profileError.value = ''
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
    mapPatientProfile(data)
    profileNotice.value = 'Patient profile saved successfully.'
  } catch (err) {
    profileError.value = err instanceof Error ? err.message : 'Could not save profile.'
  } finally {
    profileSaving.value = false
  }
}

function selectSection(sectionId) {
  activeSection.value = sectionId
  if (sectionId === 'profile' && user.value?.role === 'patient') loadPatientProfile()
  if (sectionId === 'patients' && user.value?.role === 'dietitian') loadAssignedPatients()
  if (sectionId === 'overview' && user.value?.role === 'dietitian') loadRoster()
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
      <p v-if="backendStatus === 'Backend unavailable'" class="mb-4 rounded-lg border border-[#F0C5C0] bg-destructive-soft px-3 py-2 text-sm text-destructive" role="alert">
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
        @open-patients="selectSection('patients')"
        @open-profile="selectSection('profile')"
      />
            <div v-else-if="activeSection === 'patients' && user.role === 'dietitian'">
              <h2>Assigned Patients</h2>
              <p class="subtitle">Profiles for patients explicitly assigned to your dietitian account. Synthetic data only.</p>
              <div class="form-actions">
                <button class="secondary-button" type="button" :disabled="assignedLoading" @click="loadAssignedPatients">
                  {{ assignedLoading ? 'Refreshing...' : 'Refresh Assigned Patients' }}
                </button>
                <button class="primary-button save-profile" type="button" :disabled="editorSaving" @click="openCreateAccount()">
                  Create Patient Account
                </button>
              </div>
              <section v-if="temporaryPassword" class="info-card patient-detail" role="status">
                <h3>Temporary password for Patient #{{ temporaryPassword.patientNumber }}</h3>
                <p><strong>{{ temporaryPassword.fullName }}</strong> must choose a new password at first sign-in.</p>
                <p><code class="temp-password">{{ temporaryPassword.password }}</code></p>
                <p class="subtitle">Shown only once. Copy it now and give it to the patient. It is not stored and cannot be shown again.</p>
                <button class="secondary-button" type="button" @click="dismissTemporaryPassword">I have copied it</button>
              </section>
              <p v-if="editorNotice" class="success" role="status">{{ editorNotice }}</p>
              <section v-if="editor" class="info-card patient-detail" aria-live="polite">
                <h3>{{ editor.mode === 'account' ? 'Create Patient Account' : editor.mode === 'create' ? 'Create Patient Profile' : 'Edit Patient Profile' }}</h3>
                <p class="subtitle">Only patients assigned to you can be created or edited. Use synthetic test data only.</p>
                <form class="patient-form" @submit.prevent="saveAssignedProfile">
                  <template v-if="editor.mode === 'account'">
                    <div class="form-grid">
                      <div class="field">
                        <label for="account-name">Full name</label>
                        <input id="account-name" v-model="editor.fullName" type="text" maxlength="100" required />
                      </div>
                      <div class="field">
                        <label for="account-email">Email address (lowercase)</label>
                        <input id="account-email" v-model="editor.email" type="email" required />
                      </div>
                    </div>
                  </template>
                  <p v-else><strong>Patient #{{ editor.patientNumber }}</strong> - {{ editor.fullName }}</p>
                  <div class="form-grid">
                    <div class="field">
                      <label for="editor-birth-date">Date of Birth</label>
                      <DateOfBirthPicker id="editor-birth-date" v-model="editor.form.date_of_birth" />
                    </div>
                    <div class="field">
                      <label for="editor-height">Height (cm)</label>
                      <input id="editor-height" v-model="editor.form.height_cm" type="number" min="50" max="250" step="0.1" placeholder="e.g. 175" required />
                    </div>
                    <div class="field">
                      <label for="editor-weight">Weight (kg)</label>
                      <input id="editor-weight" v-model="editor.form.weight_kg" type="number" min="10" max="400" step="0.1" placeholder="e.g. 70" required />
                    </div>
                    <div class="field">
                      <label for="editor-activity">Activity Level</label>
                      <ActivityLevelSelect id="editor-activity" :modelValue="editor.form.activity_level" @update:modelValue="editor.form.activity_level = $event" />
                    </div>
                    <div class="field">
                      <label for="editor-goal">Dietary Goal</label>
                      <select id="editor-goal" v-model="editor.form.dietary_goal" required>
                        <option value="">Select dietary goal</option>
                        <option value="maintenance">Maintenance</option>
                        <option value="weight_loss">Weight loss</option>
                        <option value="weight_gain">Weight gain</option>
                        <option value="general_health">General health</option>
                      </select>
                    </div>
                  </div>
                  <div class="field">
                    <NoneOrTextField
                      id="editor-allergies"
                      label="Allergies (synthetic test data)"
                      checkboxLabel="No known allergies"
                      helper="List them, or tick the box if there are none."
                      :textValue="editor.form.allergies"
                      :noneValue="editor.form.allergies_none"
                      @update:textValue="editor.form.allergies = $event"
                      @update:noneValue="editor.form.allergies_none = $event"
                    />
                  </div>
                  <div class="field">
                    <NoneOrTextField
                      id="editor-conditions"
                      label="Medical Conditions (synthetic test data)"
                      checkboxLabel="No known medical conditions"
                      helper="Describe them, or tick the box if there are none."
                      :textValue="editor.form.medical_conditions"
                      :noneValue="editor.form.medical_conditions_none"
                      @update:textValue="editor.form.medical_conditions = $event"
                      @update:noneValue="editor.form.medical_conditions_none = $event"
                    />
                  </div>
                  <p v-if="editorError" class="error" role="alert">{{ editorError }}</p>
                  <div class="form-actions">
                    <button class="primary-button save-profile" type="submit" :disabled="editorSaving">
                      {{ editorSaving ? 'Saving...' : editor.mode === 'account' ? 'Create Account' : editor.mode === 'create' ? 'Create Profile' : 'Save Changes' }}
                    </button>
                    <button class="secondary-button" type="button" :disabled="editorSaving" @click="closeEditor">Cancel</button>
                  </div>
                </form>
              </section>
              <p v-if="assignedLoading" role="status">Loading assigned patients...</p>
              <p v-if="assignedError" class="error" role="alert">{{ assignedError }}</p>
              <p v-if="!assignedLoading && !assignedError && roster.length === 0" class="empty-state">
                No assigned patient profiles. Assignments are set up by an authorized local project operator, not through public registration.
              </p>
              <div v-if="roster.length" class="patient-list">
                <article v-for="item in roster" :key="item.patient_id" class="info-card patient-list-item">
                  <div>
                    <h3>{{ item.full_name }}</h3>
                    <p class="subtitle">Patient #{{ item.patient_number }}</p>
                    <template v-if="item.has_profile">
                      <p><strong>Dietary goal:</strong> {{ profileFor(item.patient_id)?.dietary_goal || 'Not provided' }}</p>
                      <p><strong>Meal plans:</strong> Not available yet.</p>
                    </template>
                    <p v-else><strong>Profile:</strong> No profile yet.</p>
                  </div>
                  <button v-if="item.has_profile" class="secondary-button" type="button" :disabled="detailLoading" @click="viewAssignedPatient(item.patient_id)">
                    View profile
                  </button>
                  <button v-else class="primary-button save-profile" type="button" :disabled="editorSaving" @click="openCreateProfile(item)">
                    Create profile
                  </button>
                </article>
              </div>
              <p v-if="rosterError" class="error" role="alert">{{ rosterError }}</p>
              <p v-if="detailError" class="error" role="alert">{{ detailError }}</p>
              <p v-if="detailLoading" role="status">Loading selected profile...</p>
              <section v-if="selectedPatient" class="info-card patient-detail">
                <h3>{{ selectedPatient.full_name }}</h3>
                <p><strong>Patient number:</strong> #{{ selectedPatient.patient_number }}</p>
                <p><strong>Date of birth:</strong> {{ selectedPatient.date_of_birth || 'Not provided' }}</p>
                <p><strong>Height (cm):</strong> {{ selectedPatient.height_cm ?? 'Not provided' }}</p>
                <p><strong>Weight (kg):</strong> {{ selectedPatient.weight_kg ?? 'Not provided' }}</p>
                <p><strong>Activity level:</strong> {{ selectedPatient.activity_level || 'Not provided' }}</p>
                <p><strong>Dietary goal:</strong> {{ selectedPatient.dietary_goal || 'Not provided' }}</p>
                <p><strong>Allergies:</strong> {{ selectedPatient.allergies || 'None recorded' }}</p>
                <p><strong>Medical conditions:</strong> {{ selectedPatient.medical_conditions || 'None recorded' }}</p>
                <p><strong>Meal plans:</strong> Not available yet.</p>
                <div class="form-actions">
                  <button class="primary-button save-profile" type="button" :disabled="editorSaving" @click="openEditProfile">Edit Profile</button>
                  <button class="secondary-button" type="button" @click="selectedPatient = null">Close details</button>
                </div>
              </section>
            </div>
            <div v-else-if="activeSection === 'nutrition' && user.role === 'dietitian'">
              <h2>Adult Nutrition Calculator</h2>
              <p class="subtitle">PB-017 / PB-018 — educational estimates using synthetic adult data. Enter values manually; this does not read or change patient records.</p>
              <form class="info-card" @submit.prevent="estimateNutrition">
                <div class="profile-grid">
                  <div class="field"><label for="nutrition-age">Age (19–78)</label>
                    <input id="nutrition-age" v-model.number="nutritionForm.age" type="number" min="19" max="78" step="1" required /></div>
                  <div class="field"><label for="nutrition-height">Height (cm)</label>
                    <input id="nutrition-height" v-model.number="nutritionForm.height_cm" type="number" min="100" max="230" step="0.1" required /></div>
                  <div class="field"><label for="nutrition-weight">Weight (kg)</label>
                    <input id="nutrition-weight" v-model.number="nutritionForm.weight_kg" type="number" min="20" max="300" step="0.1" required /></div>
                  <div class="field"><label for="nutrition-sex">Equation sex parameter</label>
                    <select id="nutrition-sex" v-model="nutritionForm.equation_sex" required>
                      <option value="male">Male equation</option><option value="female">Female equation</option>
                    </select></div>
                  <div class="field"><label for="nutrition-activity">Activity level</label>
                    <select id="nutrition-activity" v-model="nutritionForm.activity_level" required>
                      <option value="sedentary">Sedentary</option><option value="light">Light</option>
                      <option value="moderate">Moderate</option><option value="active">Active</option>
                      <option value="very_active">Very active</option>
                    </select></div>
                </div>
                <p class="subtitle">The two equation parameters reflect the original Mifflin–St Jeor model; this prototype does not cover all individuals.</p>
                <p v-if="nutritionError" class="error" role="alert">{{ nutritionError }}</p>
                <button type="submit" class="primary-button" :disabled="nutritionBusy">{{ nutritionBusy ? 'Calculating…' : 'Calculate Estimate' }}</button>
              </form>
              <section v-if="nutritionResult" class="info-card patient-detail" aria-live="polite">
                <h3>Estimated Daily Nutrition References</h3>
                <p><strong>Age group:</strong> {{ nutritionResult.age_group }}</p>
                <p><strong>Resting energy:</strong> {{ nutritionResult.resting_energy_kcal }} kcal/day</p>
                <p><strong>Estimated maintenance energy:</strong> {{ nutritionResult.maintenance_energy_kcal }} kcal/day</p>
                <p><strong>Carbohydrate AMDR:</strong> {{ nutritionResult.carbohydrates.minimum_g }}–{{ nutritionResult.carbohydrates.maximum_g }} g/day</p>
                <p><strong>Protein AMDR:</strong> {{ nutritionResult.protein.minimum_g }}–{{ nutritionResult.protein.maximum_g }} g/day</p>
                <p><strong>Fat AMDR:</strong> {{ nutritionResult.fat.minimum_g }}–{{ nutritionResult.fat.maximum_g }} g/day</p>
                <p><strong>Fiber reference:</strong> {{ nutritionResult.fiber_reference_g }} g/day</p>
                <p><strong>Adult carbohydrate RDA:</strong> {{ nutritionResult.carbohydrate_rda_g }} g/day</p>
                <p><strong>Adult protein RDA:</strong> {{ nutritionResult.protein_rda_g }} g/day</p>
                <p class="subtitle">{{ nutritionResult.warning }}</p>
              </section>
            </div>
            <div v-else-if="activeSection === 'profile' && user.role === 'patient'">
              <h2>My Patient Profile</h2>
              <p class="subtitle">Enter synthetic test information only. Your changes are stored in PostgreSQL.</p>
              <section class="info-card account-summary">
                <p><strong>Account:</strong> {{ user.full_name }} ({{ user.email }})</p>
                <p v-if="user.patient_number"><strong>Patient number:</strong> #{{ user.patient_number }}</p>
              </section>

              <p v-if="profileLoading" role="status">Loading profile...</p>
              <p v-if="profileError" class="error" role="alert">{{ profileError }}</p>
              <p v-if="profileNotice" class="success" role="status">{{ profileNotice }}</p>

              <form class="patient-form" @submit.prevent="savePatientProfile">
                <div class="form-grid">
                  <div class="field">
                    <label for="birth-date">Date of Birth</label>
                    <DateOfBirthPicker id="birth-date" v-model="patientProfile.date_of_birth" />
                  </div>
                  <div class="field">
                    <label for="height">Height (cm)</label>
                    <input id="height" required v-model="patientProfile.height_cm" type="number" min="50" max="250" step="0.1" placeholder="e.g. 175" />
                  </div>
                  <div class="field">
                    <label for="weight">Weight (kg)</label>
                    <input id="weight" required v-model="patientProfile.weight_kg" type="number" min="10" max="400" step="0.1" placeholder="e.g. 70" />
                  </div>
                  <div class="field">
                    <label for="activity">Activity Level</label>
                    <ActivityLevelSelect id="activity" :modelValue="patientProfile.activity_level" @update:modelValue="patientProfile.activity_level = $event" />
                  </div>
                  <div class="field">
                    <label for="goal">Dietary Goal</label>
                    <select id="goal" required v-model="patientProfile.dietary_goal">
                      <option value="">Select dietary goal</option>
                      <option value="maintenance">Maintenance</option>
                      <option value="weight_loss">Weight loss</option>
                      <option value="weight_gain">Weight gain</option>
                      <option value="general_health">General health</option>
                    </select>
                  </div>
                </div>
                <div class="field">
                  <NoneOrTextField
                    id="allergies"
                    label="Allergies (synthetic test data)"
                    checkboxLabel="No known allergies"
                    helper="List them, or tick the box if there are none."
                    :textValue="patientProfile.allergies"
                    :noneValue="patientProfile.allergies_none"
                    @update:textValue="patientProfile.allergies = $event"
                    @update:noneValue="patientProfile.allergies_none = $event"
                  />
                </div>
                <div class="field">
                  <NoneOrTextField
                    id="medical-conditions"
                    label="Medical Conditions (synthetic test data)"
                    checkboxLabel="No known medical conditions"
                    helper="Describe them, or tick the box if there are none."
                    :textValue="patientProfile.medical_conditions"
                    :noneValue="patientProfile.medical_conditions_none"
                    @update:textValue="patientProfile.medical_conditions = $event"
                    @update:noneValue="patientProfile.medical_conditions_none = $event"
                  />
                </div>
                <div class="form-actions">
                  <button class="primary-button save-profile" type="submit" :disabled="profileSaving || profileLoading">
                    {{ profileSaving ? 'Saving...' : 'Save Patient Profile' }}
                  </button>
                  <button class="secondary-button" type="button" :disabled="profileSaving || profileLoading" @click="loadPatientProfile">
                    Reload Saved Data
                  </button>
                </div>
              </form>
            </div>
      <EmptyState v-else :icon="emptyState.icon" :title="emptyState.title" :text="emptyState.text" />
    </AppShell>
  </div>
</template>

<style scoped>
/* Styles for the Patients, Calculator and My profile content. Colours come from the theme tokens in main.css. */
h2 { margin: 0 0 6px; color: var(--foreground); font-size: 22px; font-weight: 600; }
h3 { margin: 0 0 8px; color: var(--foreground); font-size: 15px; font-weight: 600; }
.subtitle { color: var(--muted-foreground); margin: 0 0 20px; }
small { color: var(--muted-foreground); display: block; margin-top: 6px; }
.field { margin-bottom: 16px; }
label { display: block; margin-bottom: 6px; color: var(--foreground); font-weight: 500; }
input, select, textarea {
  display: block; box-sizing: border-box; width: 100%; padding: 10px 12px;
  border: 1px solid var(--input); border-radius: 8px; background: #fff;
  color: var(--foreground); font: inherit;
}
textarea { resize: vertical; }
input:focus, select:focus, textarea:focus { border-color: var(--ring); outline: 2px solid var(--accent); outline-offset: 0; }
.primary-button {
  width: 100%; border: 0; border-radius: 8px; background: var(--primary); color: var(--primary-foreground);
  padding: 11px 18px; font: inherit; font-weight: 600; cursor: pointer;
}
.primary-button:disabled { opacity: 0.65; cursor: wait; }
.save-profile { width: auto; }
.secondary-button {
  border: 1px solid var(--input); border-radius: 8px; padding: 11px 18px; background: #fff;
  color: var(--primary); font: inherit; font-weight: 600; cursor: pointer;
}
.secondary-button:disabled { opacity: 0.6; cursor: wait; }
.error { color: var(--destructive); }
.success { color: var(--primary); }
.info-card { background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; overflow-wrap: anywhere; }
.account-summary { margin-bottom: 20px; }
.temp-password { font-size: 18px; letter-spacing: 1px; background: var(--muted); padding: 8px 12px; border-radius: 8px; display: inline-block; }
.patient-form { margin-top: 18px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 18px; }
.form-actions { display: flex; gap: 12px; flex-wrap: wrap; }
.patient-list { display: grid; gap: 12px; margin-top: 18px; }
.patient-list-item { display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.patient-list-item h3 { margin-bottom: 10px; }
.patient-detail { margin-top: 20px; }
.empty-state { margin-top: 18px; color: var(--muted-foreground); }
@media (max-width: 700px) {
  .form-grid { grid-template-columns: 1fr; }
  .patient-list-item { flex-direction: column; align-items: stretch; }
}
</style>
