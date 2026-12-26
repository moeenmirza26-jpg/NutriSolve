<script setup>
// Sign-in and create-account screen. It only shows the form and reports what the user does.
// App.vue owns the logic: validation, API calls and messages.
import { computed } from 'vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import AppLogo from '@/components/AppLogo.vue'
import { passwordHint } from '@/authValidation.js'

const props = defineProps({
  // 'login' or 'register', the same names App.vue uses.
  mode: { type: String, required: true },
  fullName: { type: String, default: '' },
  email: { type: String, default: '' },
  password: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  message: { type: String, default: '' },
})

const emit = defineEmits([
  'update:fullName',
  'update:email',
  'update:password',
  'submit',
  'switch-mode',
  'home',
])

const registering = computed(() => props.mode === 'register')
</script>

<template>
  <main class="grid min-h-screen bg-white md:grid-cols-2">
    <!-- Brand panel: the logo on every screen size, and the tagline on desktop only -->
    <aside class="flex flex-col justify-center gap-5 bg-primary px-6 py-8 text-primary-foreground md:sticky md:top-0 md:h-screen md:gap-6 md:px-12 md:py-12">
      <button type="button" class="flex items-center gap-2.5 text-left text-[17px] font-semibold text-primary-foreground" @click="emit('home')">
        <AppLogo />
        NutriSolve
      </button>
      <p class="hidden max-w-md text-xl leading-snug font-medium md:block">
        Meal plans checked against every allergy, approved by a dietitian.
      </p>
    </aside>

    <section class="flex flex-col justify-center px-5 py-9">
      <div class="mx-auto flex w-full max-w-[400px] flex-col gap-3.5">
        <h1 class="text-[22px] leading-tight font-semibold tracking-tight text-foreground">
          {{ registering ? 'Create an account' : 'Sign in' }}
        </h1>

        <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2.5 text-destructive" role="alert">{{ error }}</p>
        <p v-if="message" class="text-primary" role="status">{{ message }}</p>

        <form novalidate class="auth-form grid gap-3.5" @submit.prevent="emit('submit')">
          <div v-if="registering" class="grid gap-1.5">
            <Label for="full-name">Full name</Label>
            <Input
              id="full-name"
              type="text"
              autocomplete="name"
              required
              :model-value="fullName"
              @update:model-value="emit('update:fullName', $event)"
            />
          </div>

          <div class="grid gap-1.5">
            <Label for="email">Email</Label>
            <Input
              id="email"
              type="email"
              autocomplete="email"
              required
              :model-value="email"
              @update:model-value="emit('update:email', $event)"
            />
          </div>

          <div class="grid gap-1.5">
            <Label for="password">Password</Label>
            <Input
              id="password"
              type="password"
              :autocomplete="registering ? 'new-password' : 'current-password'"
              :minlength="registering ? 8 : undefined"
              required
              :model-value="password"
              @update:model-value="emit('update:password', $event)"
            />
            <small v-if="registering" class="text-sm text-muted-foreground">{{ passwordHint }}</small>
          </div>

          <Button type="submit" class="h-11 w-full" :disabled="loading">
            {{ loading ? 'Please wait...' : registering ? 'Create account' : 'Sign in' }}
          </Button>
        </form>

        <p class="text-center text-sm text-muted-foreground">
          <template v-if="registering">
            <button type="button" class="font-medium text-primary underline-offset-4 hover:underline" :disabled="loading" @click="emit('switch-mode')">I already have an account</button>
          </template>
          <template v-else>
            New here?
            <button type="button" class="font-medium text-primary underline-offset-4 hover:underline" :disabled="loading" @click="emit('switch-mode')">Create an account</button>
          </template>
        </p>
      </div>
    </section>
  </main>
</template>

<style scoped>
/* App.vue has a global "input" rule with a light grey border. This more specific rule
   overrides it for the auth form only, so the dashboard inputs are not affected. */
.auth-form input {
  background-color: #ffffff;
  border: 1px solid var(--input);
}
.auth-form input:focus {
  border-color: var(--ring);
}
</style>
