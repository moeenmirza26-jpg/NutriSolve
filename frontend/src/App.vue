<script setup>
import { computed, onMounted, ref } from 'vue'

// NutriSolve Sprint 1: authentication UI and role-aware navigation prototype.
const mode = ref('login')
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

const navigationItems = computed(() => {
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

const sectionDescriptions = {
  patients: 'Patient management will be added in PB-005.',
  nutrition: 'Nutrition calculations are planned in PB-017 and PB-018.',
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
      if (response.status === 409) throw new Error('This email is already registered.')
      if (response.status === 401) throw new Error('Invalid email or password.')
      if (response.status === 422) {
        throw new Error('Check the form fields. Registration passwords need at least 12 characters.')
      }
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed. Please try again.')
    }

    if (registering) {
      mode.value = 'login'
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
  accessToken.value = ''
  user.value = null
  password.value = ''
  activeSection.value = 'overview'
  error.value = ''
  message.value = ''
}
</script>

<template>
  <div class="page">
    <div class="card" :class="{ 'dashboard-card': user }">
      <div class="logo">
        <h1>NutriSolve</h1>
        <p>AI-Based Personalized Meal Planning System</p>
      </div>

      <div v-if="!user" class="auth-panel">
        <h2>{{ mode === 'login' ? 'Welcome Back' : 'Create Account' }}</h2>
        <p class="subtitle">
          {{ mode === 'login' ? 'Sign in to continue' : 'Create a patient account' }}
        </p>

        <form @submit.prevent="submitForm">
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
              :minlength="mode === 'register' ? 12 : undefined"
              required
            />
            <small v-if="mode === 'register'">Use at least 12 characters.</small>
          </div>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <p v-if="message" class="success" role="status">{{ message }}</p>
          <button class="primary-button" type="submit" :disabled="loading">
            {{ loading ? 'Please wait...' : mode === 'login' ? 'Sign In' : 'Create Account' }}
          </button>
        </form>
        <p class="switch">
          {{ mode === 'login' ? "Don't have an account?" : 'Already have an account?' }}
          <button class="text-button" type="button" @click="switchMode">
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
          <nav class="sidebar" aria-label="Dashboard navigation">
            <h3>Navigation</h3>
            <button
              v-for="item in navigationItems"
              :key="item.id"
              class="nav-item"
              :class="{ active: activeSection === item.id }"
              :aria-current="activeSection === item.id ? 'page' : undefined"
              type="button"
              @click="activeSection = item.id"
            >
              {{ item.label }}
            </button>
          </nav>

          <main class="dashboard-content">
            <div v-if="activeSection === 'overview'">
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
                </section>
                <section class="info-card">
                  <h3>System Status</h3>
                  <p>{{ backendStatus }}</p>
                  <p>Authentication successful</p>
                </section>
              </div>
            </div>
            <div v-else-if="activeSection === 'profile' && user.role === 'patient'">
              <h2>My Profile</h2>
              <section class="info-card">
                <p><strong>Name:</strong> {{ user.full_name }}</p>
                <p><strong>Email:</strong> {{ user.email }}</p>
                <p><strong>Role:</strong> {{ user.role }}</p>
              </section>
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
@media (max-width: 700px) {
  .dashboard-layout, .info-grid { grid-template-columns: 1fr; }
  .dashboard-header { align-items: flex-start; flex-direction: column; }
  .logout-button { width: 100%; }
  .card { padding: 22px; }
}
</style>
