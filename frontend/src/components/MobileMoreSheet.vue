<script setup>
// The "More" sheet on phones. While it is open, keyboard focus stays inside it:
// Tab and Shift+Tab wrap around, and the page behind it is made inert.
// Escape closes it, and focus returns to the button that opened it.
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { KeyRound, LogOut, X } from '@lucide/vue'

const emit = defineEmits(['close', 'password', 'signout'])

const panel = ref(null)
let openerFocus = null
let appRoot = null

function focusableItems() {
  return [...panel.value.querySelectorAll('button:not([disabled])')]
}

function onKeydown(event) {
  if (event.key === 'Escape') {
    event.preventDefault()
    emit('close')
    return
  }
  if (event.key !== 'Tab') return

  const items = focusableItems()
  const first = items[0]
  const last = items[items.length - 1]
  if (!panel.value.contains(document.activeElement)) {
    event.preventDefault()
    first.focus()
  } else if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

onMounted(() => {
  openerFocus = document.activeElement
  // The sheet is teleported to <body>, so marking the app root inert does not affect it.
  appRoot = document.getElementById('app')
  appRoot?.setAttribute('inert', '')
  document.addEventListener('keydown', onKeydown)
  focusableItems()[0]?.focus()
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  appRoot?.removeAttribute('inert')
  openerFocus?.focus?.()
})
</script>

<template>
  <Teleport to="body">
    <div class="fixed inset-0 z-30 flex items-end bg-black/40" @click.self="emit('close')">
      <div ref="panel" role="dialog" aria-modal="true" aria-labelledby="more-sheet-title" class="w-full rounded-t-2xl bg-white p-4 pb-6">
        <div class="mb-3 flex items-center justify-between">
          <h2 id="more-sheet-title" class="text-[15px] font-semibold text-foreground">More</h2>
          <button
            type="button"
            aria-label="Close"
            class="grid size-9 place-items-center rounded-lg text-muted-foreground hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            @click="emit('close')"
          >
            <X :size="18" aria-hidden="true" />
          </button>
        </div>
        <div class="grid gap-1">
          <button
            type="button"
            class="flex h-12 items-center gap-3 rounded-lg px-3 text-left font-medium hover:bg-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            @click="emit('password')"
          >
            <KeyRound :size="19" aria-hidden="true" />
            Change password
          </button>
          <button
            type="button"
            class="flex h-12 items-center gap-3 rounded-lg px-3 text-left font-medium hover:bg-accent focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            @click="emit('signout')"
          >
            <LogOut :size="19" aria-hidden="true" />
            Sign out
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
