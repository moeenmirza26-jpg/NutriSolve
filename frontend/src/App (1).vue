<script setup>
import { ref, onMounted, computed } from 'vue'
// NutriSolve Sprint 1 — PB-033
// Role-based dashboard navigation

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
  const role = user.value?.role

  if (role === 'dietitian') {
    return [
      { id: 'overview', label: 'Dashboard' },
      { id: 'patients', label: 'Patient Management' },
      { id: 'nutrition', label: 'Nutrition Calculator' },
      { id: 'plans', label: 'Meal Plan Reviews' }
    ]
  }

  if (role === 'admin') {
    return [
      { id: 'overview', label: 'Dashboard' },
      { id: 'users', label: 'User Management' },
      { id: 'recipes', label: 'Recipe Management' }
    ]
  }

  return [
    { id: 'overview', label: 'Dashboard' },
    { id: 'profile', label: 'My Profile' },
    { id: 'myplans', label: 'My Meal Plans' }
  ]
})

const sectionDescriptions = {
  patients: 'Patient management will be implemented in PB-005.',
  nutrition: 'Nutrition calculations will be implemented in PB-017 and PB-018.',
  plans: 'Dietitian meal plan reviews will be implemented in a later sprint.',
  users: 'Administrator user management is planned for a later sprint.',
  recipes: 'Recipe management is planned for a later sprint.',
  myplans: 'Approved meal plans will appear here after implementation.'
}

onMounted(async () => {
  try {
    const response = await fetch('/api/health')
    backendStatus.value = response.ok
      ? 'Backend connected'
      : 'Backend unavailable'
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

async function submitForm() {
  error.value = ''
  message.value = ''
  loading.value = true

  try {
    const isRegistering = mode.value === 'register'

    const endpoint = isRegistering
      ? '/api/auth/register'
      : '/api/auth/login'

    const payload = {
      email: email.value.trim(),
      password: password.value
    }

    if (isRegistering) {
      payload.full_name = fullName.value.trim()
    }

    const response = await fetch(endpoint, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(payload)
    })

    const data = await response.json()

    if (!response.ok) {
      if (response.status === 409) {
        throw new Error('This email is already registered.')
      }

      if (response.status === 401) {
        throw new Error('Invalid email or password.')
      }

      if (response.status === 422) {
        throw new Error(
          'Please check your information. Passwords must contain at least 12 characters.'
        )
      }

      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : 'Something went wrong. Please try again.'
      )
    }

    if (isRegistering) {
      message.value = 'Account created successfully. Please sign in.'
      mode.value = 'login'
      password.value = ''
      return
    }

    if (!data.access_token) {
      throw new Error('No authentication token received.')
    }

    // Prototype: keep the token in memory, not localStorage.
    accessToken.value = data.access_token
    password.value = ''

    const profileResponse = await fetch('/api/auth/me', {
      headers: {
        Authorization: `Bearer ${accessToken.value}`
      }
    })

    if (!profileResponse.ok) {
      accessToken.value = ''
      throw new Error('Could not verify your account.')
    }

    user.value = await profileResponse.json()
    activeSection.value = 'overview'
    message.value = 'Login successful!'

  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function logout() {
  activeSection.value = 'overview'
  accessToken.value = ''
  user.value = null
  password.value = ''
  message.value = ''
  error.value = ''
}
</script>

<template>
  <div class="page">
    <div class="card" :class="{ 'dashboard-card': user }">

      <div class="logo">
        <h1>NutriSolve</h1>
        <p>AI-Based Personalized Meal Planning System</p>
      </div>

      <template v-if="!user">

        <h2>
          {{ mode === 'login' ? 'Welcome Back' : 'Create Account' }}
        </h2>

        <p class="subtitle">
          {{
            mode === 'login'
              ? 'Sign in to continue'
              : 'Create your NutriSolve patient account'
          }}
        </p>

        <form @submit.prevent="submitForm">

          <div v-if="mode === 'register'" class="field">
            <label for="full-name">Full Name</label>
            <input
              id="full-name"
              v-model="fullName"
              type="text"
              placeholder="Enter your full name"
              autocomplete="name"
              required
            />
          </div>

          <div class="field">
            <label for="email">Email Address</label>
            <input
              id="email"
              v-model="email"
              type="email"
              placeholder="Enter your email"
              autocomplete="email"
              required
            />
          </div>

          <div class="field">
            <label for="password">Password</label>
            <input
              id="password"
              v-model="password"
              type="password"
              placeholder="Enter your password"
              :autocomplete="
                mode === 'register'
                  ? 'new-password'
                  : 'current-password'
              "
              :minlength="mode === 'register' ? 12 : undefined"
              required
            />
          </div>

          <p v-if="error" class="error" role="alert">
            {{ error }}
          </p>

          <p v-if="message" class="success" role="status">
            {{ message }}
          </p>

          <button type="submit" :disabled="loading">
            {{
              loading
                ? 'Please wait...'
                : mode === 'login'
                  ? 'Sign In'
                  : 'Create Account'
            }}
          </button>

        </form>

        <p class="switch">
          {{
            mode === 'login'
              ? "Don't have an account?"
              : 'Already have an account?'
          }}

          <button
            type="button"
            class="link"
            @click="switchMode"
          >
            {{ mode === 'login' ? 'Register' : 'Sign In' }}
          </button>
        </p>

      </template>

   <template v-else>
  <div class="dashboard">

    <!-- Dashboard Header -->
    <header class="dashboard-header">
      <div>
        <h2>NutriSolve Dashboard</h2>
        <p>Welcome, {{ user.full_name }}</p>
      </div>

      <button
        type="button"
        class="logout-button"
        @click="logout"
      >
        Log Out
      </button>
    </header>

    <!-- Dashboard Layout -->
    <div class="dashboard-layout">

      <!-- Sidebar Navigation -->
      <nav class="sidebar" aria-label="Dashboard navigation">
        <h3>Navigation</h3>

        <button
          v-for="item in navigationItems"
          :key="item.id"
          type="button"
          class="nav-item"
          :class="{ active: activeSection === item.id }"
          :aria-current="activeSection === item.id ? 'page' : undefined"
          @click="activeSection = item.id"
        >
          {{ item.label }}
        </button>
      </nav>

      <!-- Main Dashboard Content -->
      <main class="dashboard-content">

        <!-- Overview -->
        <template v-if="activeSection === 'overview'">

          <h2>
            {{
              user.role === 'dietitian'
                ? 'Dietitian Overview'
                : user.role === 'admin'
                  ? 'Administrator Overview'
                  : 'Patient Overview'
            }}
          </h2>

          <p>Welcome to your NutriSolve workspace.</p>

          <div class="info-grid">

            <div class="info-card">
              <h3>Account Information</h3>
              <p><strong>Name:</strong> {{ user.full_name }}</p>
              <p><strong>Email:</strong> {{ user.email }}</p>
              <p><strong>Role:</strong> {{ user.role }}</p>
            </div>

            <div class="info-card">
              <h3>System Status</h3>
              <p>{{ backendStatus }}</p>
              <p>Authentication successful</p>
            </div>

          </div>
        </template>

        <!-- Patient Profile -->
        <template v-else-if="activeSection === 'profile'">

          <h2>My Profile</h2>

          <div class="info-card">
            <p><strong>Name:</strong> {{ user.full_name }}</p>
            <p><strong>Email:</strong> {{ user.email }}</p>
            <p><strong>Role:</strong> {{ user.role }}</p>
          </div>

        </template>

        <!-- Other Sections -->
        <template v-else>

          <h2>
            {{
              navigationItems.find(
                item => item.id === activeSection
              )?.label
            }}
          </h2>

          <div class="info-card">
            <p>{{ sectionDescriptions[activeSection] }}</p>
          </div>

        </template>

      </main>

    </div>
  </div>
</template>

      <div class="status" role="status">
        {{ backendStatus }}
      </div>

    </div>
  </div>
</template>

<style scoped>
.page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #edf6f0;
  font-family: Arial, sans-serif;
  padding: 20px;
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 420px;
  padding: 35px;
  background: #ffffff;
  border-radius: 16px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
  box-sizing: border-box;
}

.logo {
  text-align: center;
  margin-bottom: 30px;
}

.logo h1 {
  color: #146c43;
  font-size: 34px;
  margin-bottom: 8px;
}

.logo p {
  color: #666;
  font-size: 14px;
}

h2 {
  color: #243b30;
  margin-bottom: 8px;
}

.subtitle {
  color: #777;
  margin-bottom: 25px;
}

.field {
  margin-bottom: 18px;
}

label {
  display: block;
  margin-bottom: 7px;
  font-weight: 600;
  color: #333;
}

input {
  width: 100%;
  padding: 12px;
  border: 1px solid #ccc;
  border-radius: 8px;
  font-size: 14px;
  box-sizing: border-box;
}

input:focus {
  border-color: #146c43;
  outline: 2px solid #cce7d7;
}

button[type="submit"],
.profile + button {
  width: 100%;
  padding: 13px;
  background: #146c43;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 15px;
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.switch {
  text-align: center;
  margin-top: 22px;
  font-size: 14px;
}

.link {
  border: none;
  background: none;
  color: #146c43;
  font-weight: bold;
  cursor: pointer;
}

.error {
  color: #c62828;
  font-size: 14px;
}

.success {
  color: #146c43;
  font-size: 14px;
}

.profile {
  background: #edf6f0;
  padding: 15px;
  border-radius: 8px;
  margin: 20px 0;
}

.status {
  margin-top: 25px;
  text-align: center;
  font-size: 12px;
  color: #666;
}

/* Sprint 1 (PB-033) dashboard and responsive role-based navigation */
.dashboard-card {
  max-width: 1100px;
}

.dashboard {
  width: 100%;
}

.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 20px;
  padding-bottom: 20px;
  border-bottom: 1px solid #dce6df;
}

.dashboard-header h2 {
  color: #146c43;
  margin: 0 0 8px;
}

.dashboard-header p {
  color: #53685d;
  margin: 0;
}

.logout-button {
  flex-shrink: 0;
  padding: 12px 20px;
  color: #ffffff;
  background: #146c43;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}

.logout-button:hover,
.nav-item.active:hover {
  background: #0d5433;
}

.dashboard-layout {
  display: grid;
  grid-template-columns: 230px minmax(0, 1fr);
  gap: 24px;
  margin-top: 24px;
}

.sidebar {
  padding: 18px;
  background: #edf6f0;
  border-radius: 12px;
}

.sidebar h3 {
  margin: 0 0 16px;
  color: #146c43;
}

.nav-item {
  display: block;
  width: 100%;
  margin-bottom: 8px;
  padding: 12px;
  text-align: left;
  background: transparent;
  border: none;
  border-radius: 8px;
  color: #243b30;
  font-size: 14px;
  cursor: pointer;
}

.nav-item:hover {
  background: #d6e8dc;
}

.nav-item.active {
  background: #146c43;
  color: #ffffff;
}

.dashboard-content {
  min-width: 0;
}

.dashboard-content h2 {
  margin-top: 0;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  margin-top: 22px;
}

.info-card {
  padding: 20px;
  background: #f1f8f4;
  border-radius: 12px;
  overflow-wrap: anywhere;
}

.info-card h3 {
  margin-top: 0;
  color: #146c43;
}

.info-card p {
  line-height: 1.6;
}

@media (max-width: 700px) {
  .card.dashboard-card {
    padding: 22px;
  }

  .dashboard-layout,
  .info-grid {
    grid-template-columns: 1fr;
  }

  .dashboard-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .logout-button {
    width: 100%;
  }
}
</style>



