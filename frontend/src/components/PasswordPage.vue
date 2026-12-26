<script setup>
// The change-password screen, used for the forced change and the optional one.
// It only shows the form and reports what the user types. App.vue checks and saves the password.
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { passwordHint } from '@/authValidation.js'

defineProps({
  forced: { type: Boolean, default: false },
  current: { type: String, default: '' },
  next: { type: String, default: '' },
  confirm: { type: String, default: '' },
  error: { type: String, default: '' },
  notice: { type: String, default: '' },
  saving: { type: Boolean, default: false },
})

const emit = defineEmits(['update:current', 'update:next', 'update:confirm', 'submit'])
</script>

<template>
  <section class="mx-auto w-full max-w-[440px] rounded-xl border border-border bg-white p-6">
    <h2 class="text-[22px] font-semibold text-foreground">
      {{ forced ? 'Set a new password to continue' : 'Change password' }}
    </h2>
    <p class="mt-1 text-sm text-muted-foreground">
      {{ forced
        ? 'Your dietitian created this account with a temporary password. Choose your own password before you continue.'
        : 'Choose a new password. Your current password is required.' }}
    </p>

    <form novalidate class="mt-5 grid gap-3.5" @submit.prevent="emit('submit')">
      <div class="grid gap-1.5">
        <Label for="current-password-change">Current password</Label>
        <Input
          id="current-password-change"
          type="password"
          autocomplete="current-password"
          required
          :model-value="current"
          @update:model-value="emit('update:current', $event)"
        />
      </div>

      <div class="grid gap-1.5">
        <Label for="new-password-change">New password</Label>
        <Input
          id="new-password-change"
          type="password"
          autocomplete="new-password"
          minlength="8"
          required
          :model-value="next"
          @update:model-value="emit('update:next', $event)"
        />
        <small class="text-sm text-muted-foreground">{{ passwordHint }}</small>
      </div>

      <div class="grid gap-1.5">
        <Label for="confirm-password-change">Confirm new password</Label>
        <Input
          id="confirm-password-change"
          type="password"
          autocomplete="new-password"
          required
          :model-value="confirm"
          @update:model-value="emit('update:confirm', $event)"
        />
      </div>

      <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ error }}</p>
      <p v-if="notice" class="text-sm text-primary" role="status">{{ notice }}</p>

      <Button type="submit" class="h-11 w-full" :disabled="saving">
        {{ saving ? 'Saving...' : 'Save new password' }}
      </Button>
    </form>
  </section>
</template>
