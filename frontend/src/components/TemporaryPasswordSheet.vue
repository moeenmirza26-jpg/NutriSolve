<script setup>
// Shows a new patient's temporary password, once. It cannot be closed with Escape or by
// clicking outside. The only way out is "I have copied it", which clears it from memory.
import { ref, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from '@/components/ui/sheet'

const props = defineProps({
  // { patientNumber, fullName, password }, or null when there is nothing to show.
  info: { type: Object, default: null },
})

const emit = defineEmits(['done'])

const copied = ref(false)
const copyFailed = ref(false)

// A new password starts with no copy message.
watch(
  () => props.info,
  () => {
    copied.value = false
    copyFailed.value = false
  }
)

async function copyPassword() {
  try {
    await navigator.clipboard.writeText(props.info.password)
    copied.value = true
    copyFailed.value = false
  } catch {
    copyFailed.value = true
  }
}
</script>

<template>
  <!-- The no-op update:open keeps the panel open on Escape, outside clicks and the close button. -->
  <Sheet v-if="info" :open="true" @update:open="() => {}">
    <SheetContent :show-close-button="false" class="flex w-full flex-col gap-0 bg-white p-0 sm:max-w-md">
      <SheetHeader class="border-b border-border p-5">
        <SheetTitle class="text-[22px] font-semibold text-foreground">Temporary password</SheetTitle>
        <SheetDescription class="text-sm text-muted-foreground">
          Patient #{{ info.patientNumber }}, {{ info.fullName }}
        </SheetDescription>
      </SheetHeader>

      <div class="space-y-4 p-5">
        <p class="text-sm text-foreground">
          Give this password to the patient. They must choose a new password when they first sign in.
        </p>
        <code class="block rounded-lg border border-border bg-muted p-3 font-mono text-base break-all select-all text-foreground">{{ info.password }}</code>
        <p class="text-sm text-muted-foreground">
          It is shown only once. It is not stored, and it cannot be shown again.
        </p>
        <div class="flex flex-wrap items-center gap-3">
          <Button type="button" variant="outline" @click="copyPassword">Copy password</Button>
          <p v-if="copied" class="text-sm text-muted-foreground" role="status">Copied.</p>
          <p v-if="copyFailed" class="text-sm text-destructive" role="alert">Could not copy. Select the password and copy it by hand.</p>
        </div>
      </div>

      <SheetFooter class="border-t border-border p-4">
        <Button type="button" class="w-full sm:w-auto" @click="emit('done')">I have copied it</Button>
      </SheetFooter>
    </SheetContent>
  </Sheet>
</template>
