<script setup>
import { computed, onMounted, ref } from 'vue'
import LandingPage from './components/LandingPage.vue'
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
  medical_conditions: '',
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
    activity_level: '', dietary_goal: '', allergies: '', medical_conditions: '',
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
      allergies: p.allergies ?? '',
      medical_conditions: p.medical_conditions ?? '',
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
    activity_level: '', dietary_goal: '', allergies: '', medical_conditions: '',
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
    allergies: value.allergies ?? '',
    medical_conditions: value.medical_conditions ?? '',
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

// KAN-44: required profile fields. Allergies and medical conditions must be answered (enter "None").
const PROFILE_REQUIRED_FIELDS = [
  ['date_of_birth', 'date of birth'],
  ['height_cm', 'height'],
  ['weight_kg', 'weight'],
  ['activity_level', 'activity level'],
  ['dietary_goal', 'dietary goal'],
  ['allergies', 'allergies (enter None if none)'],
  ['medical_conditions', 'medical conditions (enter None if none)'],
]

function requiredProfileError(p) {
  const missing = PROFILE_REQUIRED_FIELDS
    .filter(([key]) => String(p[key] ?? '').trim() === '')
    .map(([, label]) => label)
  return missing.length ? `Complete the required fields: ${missing.join(', ')}.` : ''
}

function profileFormToPayload(p) {
  return {
    date_of_birth: p.date_of_birth || null,
    height_cm: p.height_cm === '' ? null : Number(p.height_cm),
    weight_kg: p.weight_kg === '' ? null : Number(p.weight_kg),
    activity_level: p.activity_level || null,
    dietary_goal: p.dietary_goal || null,
    allergies: p.allergies.trim(),
    medical_conditions: p.medical_conditions.trim(),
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

const roleNavigation = computed(() => {
  switch (user.value?.role) {
    case 'dietitian':
      return [
        { id: 'overview', label: 'Dashboard' },
        { id: 'patients', label: 'Patient Management' },
        { id: 'nutrition', label: 'Nutrition Calculator' },
        { id: 'plans', label: 'Meal Plan Reviews' },
      ]
    case 'admin':
      return [
        { id: 'overview', label: 'Dashboard' },
        { id: 'users', label: 'User Management' },
        { id: 'recipes', label: 'Recipe Management' },
      ]
    default:
      return [
        { id: 'overview', label: 'Dashboard' },
        { id: 'profile', label: 'My Profile' },
        { id: 'myplans', label: 'My Meal Plans' },
      ]
  }
})

const navigationItems = computed(() => [
  ...roleNavigation.value,
  { id: 'password', label: 'Change Password' },
])

const sectionDescriptions = {
  plans: 'Dietitian meal plan reviews are planned for a later sprint.',
  users: 'Administrator user management is planned for a later sprint.',
  recipes: 'Recipe management is planned for a later sprint.',
  myplans: 'Approved meal plans will appear here when implemented.',
}

const activeLabel = computed(() =>
  navigationItems.value.find((item) => item.id === activeSection.value)?.label ?? 'Dashboard'
)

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
  <div v-else class="page">
    <div class="card" :class="{ 'dashboard-card': user }">
      <div class="logo">
        <h1>NutriSolve</h1>
        <p>AI-Based Personalized Meal Planning System</p>
      </div>

      <div v-if="!user" class="auth-panel">
        <a href="/">Back to home</a>
        <h2>{{ mode === 'login' ? 'Welcome Back' : 'Create Account' }}</h2>
        <p class="subtitle">
          {{ mode === 'login' ? 'Sign in to continue' : 'Create a patient account' }}
        </p>

        <form novalidate @submit.prevent="submitForm">
          <div v-if="mode === 'register'" class="field">
            <label for="full-name">Full Name</label>
            <input id="full-name" v-model.trim="fullName" type="text" autocomplete="name" required />
          </div>
          <div class="field">
            <label for="email">Email Address</label>
            <input id="email" v-model.trim="email" type="email" autocomplete="email" required />
          </div>
          <div class="field">
            <label for="password">Password</label>
            <input
              id="password"
              v-model="password"
              type="password"
              :autocomplete="mode === 'register' ? 'new-password' : 'current-password'"
              :minlength="mode === 'register' ? 8 : undefined"
              required
            />
            <small v-if="mode === 'register'">{{ passwordHint }}</small>
          </div>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <p v-if="message" class="success" role="status">{{ message }}</p>
          <button class="primary-button" type="submit" :disabled="loading">
            {{ loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account' }}
          </button>
        </form>
        <p class="switch">
          {{ mode === 'login' ? "Don't have an account?" : 'Already have an account?' }}
          <button class="text-button" type="button" :disabled="loading" @click="switchMode">
            {{ mode === 'login' ? 'Register' : 'Sign In' }}
          </button>
        </p>
      </div>

      <div v-else class="dashboard">
        <header class="dashboard-header">
          <div>
            <h2>NutriSolve Dashboard</h2>
            <p>Welcome, {{ user.full_name }}</p>
          </div>
          <button class="logout-button" type="button" @click="logout">Log Out</button>
        </header>

        <div class="dashboard-layout">
          <nav v-if="!user.must_change_password" class="sidebar" aria-label="Dashboard navigation">
            <h3>Navigation</h3>
            <button
              v-for="item in navigationItems"
              :key="item.id"
              class="nav-item"
              :class="{ active: activeSection === item.id }"
              :aria-current="activeSection === item.id ? 'page' : undefined"
              type="button"
              @click="selectSection(item.id)"
            >
              {{ item.label }}
            </button>
          </nav>

          <main class="dashboard-content">
            <div v-if="user.must_change_password || activeSection === 'password'">
              <h2>{{ user.must_change_password ? 'Set a new password to continue' : 'Change Password' }}</h2>
              <p class="subtitle">
                {{ user.must_change_password
                  ? 'Your dietitian created this account with a temporary password. Choose your own password before you continue.'
                  : 'Choose a new password. Your current password is required.' }}
              </p>
              <form class="patient-form" @submit.prevent="submitChangePassword">
                <div class="field">
                  <label for="current-password-change">Current password</label>
                  <input id="current-password-change" v-model="passwordForm.current" type="password" autocomplete="current-password" required />
                </div>
                <div class="field">
                  <label for="new-password-change">New password</label>
                  <input id="new-password-change" v-model="passwordForm.next" type="password" autocomplete="new-password" minlength="8" required />
                  <small>{{ passwordHint }}</small>
                </div>
                <div class="field">
                  <label for="confirm-password-change">Confirm new password</label>
                  <input id="confirm-password-change" v-model="passwordForm.confirm" type="password" autocomplete="new-password" required />
                </div>
                <p v-if="passwordError" class="error" role="alert">{{ passwordError }}</p>
                <p v-if="passwordNotice" class="success" role="status">{{ passwordNotice }}</p>
                <button class="primary-button save-profile" type="submit" :disabled="passwordSaving">
                  {{ passwordSaving ? 'Saving...' : 'Save New Password' }}
                </button>
              </form>
            </div>
            <div v-else-if="activeSection === 'overview'">
              <h2>
                {{ user.role === 'dietitian' ? 'Dietitian Overview' : user.role === 'admin' ? 'Administrator Overview' : 'Patient Overview' }}
              </h2>
              <p class="subtitle">Welcome to your NutriSolve workspace.</p>
              <div class="info-grid">
                <section class="info-card">
                  <h3>Account Information</h3>
                  <p><strong>Name:</strong> {{ user.full_name }}</p>
                  <p><strong>Email:</strong> {{ user.email }}</p>
                  <p><strong>Role:</strong> {{ user.role }}</p>
                  <p v-if="user.patient_number"><strong>Patient number:</strong> #{{ user.patient_number }}</p>
                </section>
                <section class="info-card">
                  <h3>System Status</h3>
                  <p>{{ backendStatus }}</p>
                  <p>Authentication successful</p>
                </section>
                <section v-if="user.role === 'dietitian'" class="info-card">
                  <h3>Assigned Patients</h3>
                  <p v-if="rosterLoading" role="status">Loading patients...</p>
                  <p v-else-if="rosterError" class="error" role="alert">{{ rosterError }}</p>
                  <template v-else>
                    <p><strong>Count:</strong> {{ roster.length }}</p>
                    <ul v-if="roster.length">
                      <li v-for="item in roster" :key="item.patient_id">
                        {{ item.full_name }} (Patient #{{ item.patient_number }})<span v-if="!item.has_profile" class="subtitle"> - no profile yet</span>
                      </li>
                    </ul>
                    <p v-else class="empty-state">No assigned patients yet.</p>
                  </template>
                </section>
              </div>
            </div>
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
                      <input id="editor-birth-date" v-model="editor.form.date_of_birth" type="date" min="1900-01-01" :max="new Date().toISOString().slice(0, 10)" required />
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
                      <select id="editor-activity" v-model="editor.form.activity_level" required>
                        <option value="">Select activity level</option>
                        <option value="sedentary">Sedentary</option>
                        <option value="light">Light</option>
                        <option value="moderate">Moderate</option>
                        <option value="active">Active</option>
                        <option value="very_active">Very active</option>
                      </select>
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
                    <label for="editor-allergies">Allergies (synthetic test data)</label>
                    <textarea id="editor-allergies" v-model="editor.form.allergies" rows="3" maxlength="2000" placeholder="Enter None if there are none" required></textarea>
                  </div>
                  <div class="field">
                    <label for="editor-conditions">Medical Conditions (synthetic test data)</label>
                    <textarea id="editor-conditions" v-model="editor.form.medical_conditions" rows="3" maxlength="2000" placeholder="Enter None if there are none" required></textarea>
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
                      <p><strong>Meal plans:</strong> Not yet available (planned for a later sprint).</p>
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
                <p><strong>Allergies:</strong> {{ selectedPatient.allergies || 'Not provided' }}</p>
                <p><strong>Medical conditions:</strong> {{ selectedPatient.medical_conditions || 'Not provided' }}</p>
                <p><strong>Meal plans:</strong> Not yet available (planned for a later sprint).</p>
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
                    <input id="birth-date" required v-model="patientProfile.date_of_birth" type="date" min="1900-01-01" :max="new Date().toISOString().slice(0, 10)" />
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
                    <select id="activity" required v-model="patientProfile.activity_level">
                      <option value="">Select activity level</option>
                      <option value="sedentary">Sedentary</option>
                      <option value="light">Light</option>
                      <option value="moderate">Moderate</option>
                      <option value="active">Active</option>
                      <option value="very_active">Very active</option>
                    </select>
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
                  <label for="allergies">Allergies (synthetic test data)</label>
                  <textarea id="allergies" required v-model="patientProfile.allergies" rows="3" maxlength="2000" placeholder="Enter None if there are none"></textarea>
                </div>
                <div class="field">
                  <label for="medical-conditions">Medical Conditions (synthetic test data)</label>
                  <textarea id="medical-conditions" required v-model="patientProfile.medical_conditions" rows="3" maxlength="2000" placeholder="Enter None if there are none"></textarea>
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
            <div v-else>
              <h2>{{ activeLabel }}</h2>
              <section class="info-card">
                <p>{{ sectionDescriptions[activeSection] ?? 'This feature is not yet implemented.' }}</p>
              </section>
            </div>
          </main>
        </div>
      </div>

      <p class="status" role="status">{{ backendStatus }}</p>
    </div>
  </div>
</template>

<style scoped>
.page {
  min-height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  box-sizing: border-box;
  padding: 24px;
  background: #edf6f0;
  color: #243b30;
  font-family: Arial, sans-serif;
}
.card {
  box-sizing: border-box;
  width: 100%;
  max-width: 420px;
  padding: 34px;
  background: white;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
}
.dashboard-card { max-width: 1080px; }
.logo { text-align: center; margin-bottom: 28px; }
.logo h1 { color: #146c43; font-size: 34px; margin: 0 0 8px; }
.logo p { color: #666; font-size: 14px; margin: 0; }
h2 { margin-top: 0; color: #243b30; }
.subtitle { color: #666; margin-bottom: 24px; }
.field { margin-bottom: 18px; }
label { display: block; margin-bottom: 8px; font-weight: 600; }
input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  padding: 12px;
  border: 1px solid #ccc;
  border-radius: 8px;
  font: inherit;
}
input:focus { border-color: #146c43; outline: 2px solid #d0e8d8; }
small { color: #666; display: block; margin-top: 6px; }
.primary-button, .logout-button {
  border: 0;
  border-radius: 8px;
  background: #146c43;
  color: white;
  padding: 12px 18px;
  cursor: pointer;
  font: inherit;
}
.primary-button { width: 100%; }
.primary-button:disabled { opacity: 0.65; cursor: wait; }
.switch { text-align: center; margin-top: 22px; }
.text-button {
  border: 0;
  background: transparent;
  color: #146c43;
  font: inherit;
  font-weight: 700;
  cursor: pointer;
}
.error { color: #b71c1c; }
.success { color: #146c43; }
.status { font-size: 12px; color: #666; text-align: center; margin: 26px 0 0; }
.dashboard-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 18px;
  border-bottom: 1px solid #e4e9e5;
}
.dashboard-header p { color: #666; margin: 0; }
.dashboard-layout {
  display: grid;
  grid-template-columns: 225px minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}
.sidebar { background: #edf6f0; padding: 18px; border-radius: 12px; }
.sidebar h3 { color: #146c43; margin-top: 0; }
.nav-item {
  display: block;
  width: 100%;
  padding: 12px;
  margin-bottom: 10px;
  border: none;
  border-radius: 8px;
  background: transparent;
  text-align: left;
  color: #243b30;
  font: inherit;
  cursor: pointer;
}
.nav-item.active { background: #146c43; color: white; }
.dashboard-content { min-width: 0; }
.info-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.info-card { background: #f1f8f4; border-radius: 12px; padding: 18px; overflow-wrap: anywhere; }
.info-card h3 { color: #146c43; margin-top: 0; }
.account-summary { margin-bottom: 20px; }
.temp-password { font-size: 18px; letter-spacing: 1px; background: #fff; padding: 8px 12px; border-radius: 8px; display: inline-block; }
.patient-form { margin-top: 18px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 18px; }
select, textarea {
  display: block; box-sizing: border-box; width: 100%; padding: 12px;
  border: 1px solid #ccc; border-radius: 8px; background: white;
  color: #243b30; font: inherit;
}
textarea { resize: vertical; }
select:focus, textarea:focus { border-color: #146c43; outline: 2px solid #d0e8d8; }
.form-actions { display: flex; gap: 12px; flex-wrap: wrap; }
.save-profile { width: auto; }
.secondary-button { border: 1px solid #146c43; border-radius: 8px; padding: 12px 18px; background: #fff; color: #146c43; cursor: pointer; font: inherit; }
.secondary-button:disabled { opacity: .6; cursor: wait; }
@media (max-width: 700px) {
  .form-grid { grid-template-columns: 1fr; }
  .dashboard-layout, .info-grid { grid-template-columns: 1fr; }
  .dashboard-header { align-items: flex-start; flex-direction: column; }
  .logout-button { width: 100%; }
  .card { padding: 22px; }
}
.patient-list { display: grid; gap: 12px; margin-top: 18px; }
.patient-list-item { display: flex; justify-content: space-between; gap: 16px; align-items: center; }
.patient-list-item h3 { margin-bottom: 10px; }
.patient-detail { margin-top: 20px; border: 1px solid #bbdccc; }
.empty-state { margin-top: 18px; color: #666; }
@media (max-width: 700px) { .patient-list-item { flex-direction: column; align-items: stretch; } }
</style>
