<script setup>
import { onMounted, ref } from 'vue'

const state = ref('checking')

async function checkBackend() {
  state.value = 'checking'
  try {
    const response = await fetch('/api/health', { signal: AbortSignal.timeout(5000) })
    if (!response.ok || (await response.json()).status !== 'ok') {
      throw new Error('Health check failed')
    }
    state.value = 'connected'
  } catch {
    state.value = 'offline'
  }
}

onMounted(checkBackend)
</script>

<template>
  <main>
    <p class="eyebrow">LOCAL DEVELOPMENT</p>
    <h1>NutriSolve</h1>
    <p>FastAPI and Vue starter</p>
    <p role="status">
      {{ state === 'checking' ? 'Checking backend…' : state === 'connected' ? 'Backend connected' : 'Backend unavailable. Start FastAPI, then try again.' }}
    </p>
    <button type="button" :disabled="state === 'checking'" @click="checkBackend">
      Check again
    </button>
  </main>
</template>

<style>
:root { color: #183529; background: #f2f8f3; font: 16px/1.5 system-ui, sans-serif; }
body { margin: 0; padding: 2rem 1rem; }
main { margin: 4rem auto; max-width: 32rem; padding: 2rem; background: white; border: 1px solid #bfd3c5; border-radius: 1rem; }
.eyebrow { font-size: .75rem; letter-spacing: .09em; font-weight: 700; }
h1 { margin: .25rem 0; font-size: clamp(2rem, 8vw, 3rem); }
[role="status"] { padding: .75rem 1rem; background: #e5f3e8; border-radius: .5rem; }
button { padding: .55rem .85rem; color: white; background: #245740; border: 0; border-radius: .4rem; font: inherit; cursor: pointer; }
button:disabled { opacity: .65; cursor: wait; }
</style>
