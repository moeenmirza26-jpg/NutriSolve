<script setup>
// The page a patient opens from the invite link. It only shows the right screen and reports what the
// patient does. App.vue checks the link, validates the password and calls the server.
import { nextTick, ref, watch } from 'vue'
import { LinkOff } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import AppLogo from '@/components/AppLogo.vue'
import { passwordHint } from '@/authValidation.js'

const props = defineProps({
  // loading | valid | expired | used | invalid | unreachable
  state: { type: String, required: true },
  firstName: { type: String, default: '' },
  dietitianName: { type: String, default: '' },
  password: { type: String, default: '' },
  confirm: { type: String, default: '' },
  error: { type: String, default: '' },
  saving: { type: Boolean, default: false },
})

const emit = defineEmits(['update:password', 'update:confirm', 'submit', 'retry', 'back', 'home'])

// Moves focus to the new heading whenever the screen changes, so keyboard and screen-reader users land on it.
const heading = ref(null)
watch(() => props.state, () => nextTick(() => heading.value?.focus()))

const DEAD_LINK = {
  expired: {
    title: 'This link has expired',
    text: 'Links work once and stop after 48 hours. Ask your dietitian to send you a new link.',
  },
  invalid: {
    title: 'This link is not valid',
    text: 'Ask your dietitian to send you a new link.',
  },
  used: {
    title: 'This link was already used',
    text: 'Your password is already set. Sign in with the password you chose.',
  },
}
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
        <!-- Loading -->
        <template v-if="state === 'loading'">
          <h1 ref="heading" tabindex="-1" class="text-[22px] leading-tight font-semibold tracking-tight text-foreground outline-none">Checking your link</h1>
          <p class="text-sm text-muted-foreground" role="status" aria-live="polite">Please wait...</p>
        </template>

        <!-- Valid link: choose a password -->
        <form v-else-if="state === 'valid'" novalidate class="grid gap-3.5" @submit.prevent="emit('submit')">
          <h1 ref="heading" tabindex="-1" class="text-[22px] leading-tight font-semibold tracking-tight text-foreground outline-none">Welcome, {{ firstName }}</h1>
          <p class="text-sm text-muted-foreground">
            {{ dietitianName }}, your dietitian, invited you. Choose a password to start.
          </p>

          <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ error }}</p>

          <div class="grid gap-1.5">
            <Label for="invite-password">New password</Label>
            <Input
              id="invite-password"
              type="password"
              autocomplete="new-password"
              required
              :model-value="password"
              @update:model-value="emit('update:password', $event)"
            />
            <small class="text-sm text-muted-foreground">{{ passwordHint }}</small>
          </div>

          <div class="grid gap-1.5">
            <Label for="invite-confirm">Repeat password</Label>
            <Input
              id="invite-confirm"
              type="password"
              autocomplete="new-password"
              required
              :model-value="confirm"
              @update:model-value="emit('update:confirm', $event)"
            />
          </div>

          <Button type="submit" class="h-11 w-full" :disabled="saving">
            {{ saving ? 'Please wait...' : 'Set password' }}
          </Button>
        </form>

        <!-- Link cannot be used: one title per case -->
        <template v-else-if="DEAD_LINK[state]">
          <span class="grid size-12 place-items-center rounded-full bg-destructive-soft text-destructive" aria-hidden="true">
            <LinkOff :size="22" />
          </span>
          <h1 ref="heading" tabindex="-1" class="text-[22px] leading-tight font-semibold tracking-tight text-foreground outline-none">{{ DEAD_LINK[state].title }}</h1>
          <p class="text-sm text-muted-foreground">{{ DEAD_LINK[state].text }}</p>
          <Button type="button" variant="outline" class="h-11 w-full" @click="emit('back')">Back to sign in</Button>
        </template>

        <!-- Server could not be reached: keep the link so the patient can try again -->
        <template v-else>
          <h1 ref="heading" tabindex="-1" class="text-[22px] leading-tight font-semibold tracking-tight text-foreground outline-none">Something went wrong</h1>
          <p class="rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ error }}</p>
          <Button type="button" class="h-11 w-full" @click="emit('retry')">Try again</Button>
          <Button type="button" variant="outline" class="h-11 w-full" @click="emit('back')">Back to sign in</Button>
        </template>
      </div>
    </section>
  </main>
</template>
