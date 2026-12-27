<script setup>
// Shown after a dietitian creates a patient account. It says whether the invite email was sent,
// and lets the dietitian resend it when sending failed. It closes normally. App.vue sends the resend.
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'

defineProps({
  // { patientId, patientNumber, fullName, email, inviteStatus }, or null when there is nothing to show.
  info: { type: Object, default: null },
  busy: { type: Boolean, default: false },
  error: { type: String, default: '' },
})

const emit = defineEmits(['done', 'resend'])
</script>

<template>
  <Sheet v-if="info" :open="true" @update:open="(open) => { if (!open) emit('done') }">
    <SheetContent class="flex w-full flex-col gap-0 bg-white p-0 sm:max-w-md">
      <SheetHeader class="border-b border-border p-5 pr-12">
        <SheetTitle class="text-[22px] font-semibold text-foreground">
          {{ info.inviteStatus === 'failed' ? 'Invite not sent' : 'Invite sent' }}
        </SheetTitle>
        <SheetDescription class="text-sm text-muted-foreground">
          Patient #{{ info.patientNumber }}, {{ info.fullName }}
        </SheetDescription>
      </SheetHeader>

      <div class="space-y-4 p-5">
        <p v-if="info.inviteStatus === 'failed'" class="text-sm text-foreground">
          The account was created, but the email could not be sent.
        </p>
        <p v-else class="text-sm text-foreground">
          Invite sent to {{ info.email }}. The link works once and lasts 48 hours.
        </p>
        <p v-if="error" class="rounded-lg bg-destructive-soft px-3 py-2.5 text-sm text-destructive" role="alert">{{ error }}</p>
        <Button
          v-if="info.inviteStatus === 'failed'"
          type="button"
          variant="outline"
          :disabled="busy"
          @click="emit('resend')"
        >
          {{ busy ? 'Sending...' : 'Resend invite' }}
        </Button>
      </div>

      <SheetFooter class="border-t border-border p-4">
        <Button type="button" class="w-full sm:w-auto" @click="emit('done')">Close</Button>
      </SheetFooter>
    </SheetContent>
  </Sheet>
</template>
