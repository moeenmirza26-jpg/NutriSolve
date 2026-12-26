<script setup>
// The public landing page. It shows only what works today.
// Anything not built yet is marked "Coming soon". The sample meals are fixed example data.
import AppLogo from '@/components/AppLogo.vue'
import { sampleDay, sampleDayKcal, sampleDayName, slotNames } from '@/data/sampleMeals'
import SampleWeekAnimation from '@/components/SampleWeekAnimation.vue'
import { photoCredits } from '@/data/photoCredits'

const STEPS = [
  {
    title: 'Create the account, then fill in the profile',
    text: 'The dietitian creates the patient’s account. The patient or dietitian then fills in the profile: measurements, goal, activity, allergies and conditions.',
    soon: false,
  },
  {
    title: 'Estimate energy needs',
    text: 'The dietitian estimates energy needs with the Mifflin-St Jeor equation.',
    soon: false,
  },
  {
    title: 'The AI drafts the week',
    text: 'Breakfast, lunch, snack and dinner for seven days, close to the target each day.',
    soon: true,
  },
  {
    title: 'You review and approve',
    text: 'Swap any meal you don’t like. The patient sees nothing until you say yes.',
    soon: true,
  },
]

// Fades a section in as it scrolls into view. Only moves opacity and transform, so the layout never shifts.
// With reduced motion on, nothing is hidden at all.
const vReveal = {
  mounted(el) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) return
    el.classList.add('reveal')
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          el.classList.add('is-visible')
          observer.disconnect()
        }
      },
      { threshold: 0.12 }
    )
    observer.observe(el)
    el._revealObserver = observer
  },
  unmounted(el) {
    el._revealObserver?.disconnect()
  },
}

// Scrolls to a section on this page. Motion is off when the visitor asks for reduced motion.
function goTo(event, id) {
  const target = document.getElementById(id)
  if (!target) return
  event.preventDefault()
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  target.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
  history.replaceState(null, '', `#${id}`)
}

const primaryLink =
  'motion-safe:transition-transform motion-safe:hover:-translate-y-px motion-safe:active:scale-[0.98] inline-flex h-11 items-center justify-center rounded-lg bg-[#F2B63C] px-5 font-semibold text-[#2E2100] hover:bg-[#FFC857] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#F2B63C]'
const tealLink =
  'motion-safe:transition-transform motion-safe:hover:-translate-y-px motion-safe:active:scale-[0.98] inline-flex h-11 items-center justify-center rounded-lg bg-primary px-5 font-semibold text-primary-foreground hover:bg-[#085350] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring'
const outlineLink =
  'motion-safe:transition-transform motion-safe:hover:-translate-y-px motion-safe:active:scale-[0.98] inline-flex h-11 items-center justify-center rounded-lg border border-white/40 px-5 font-semibold text-white hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white'
const sectionLink =
  'rounded-md px-3 py-2 text-[15px] text-[#D6EAE7] hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-white'
const tag =
  'ml-2 inline-block rounded-md bg-[#FFF3DA] px-2 py-0.5 align-middle text-xs font-semibold text-[#7A4B00]'
</script>

<template>
  <div class="min-h-screen bg-white text-foreground">
    <!-- Header and hero -->
    <header class="bg-sidebar text-white">
      <nav class="mx-auto flex max-w-[1160px] flex-wrap items-center gap-2 px-6 py-4" aria-label="Main">
        <a href="/" class="mr-auto flex items-center gap-2 text-lg font-semibold focus-visible:outline-2 focus-visible:outline-white">
          <AppLogo class="size-7" />
          NutriSolve
        </a>
        <a href="#how" :class="sectionLink" @click="goTo($event, 'how')">How it works</a>
        <a href="#about" :class="sectionLink" @click="goTo($event, 'about')">About</a>
        <a href="/login" :class="outlineLink" class="ml-2 h-10 px-4">Sign in</a>
        <a href="/register" :class="primaryLink" class="h-10 px-4">Create a patient account</a>
      </nav>

      <div class="mx-auto grid max-w-[1160px] gap-8 px-6 pt-12 pb-10 md:grid-cols-[1.2fr_1fr] md:items-end">
        <div>
          <h1 class="text-[clamp(34px,4.3vw,54px)] leading-[1.05] font-semibold tracking-tight text-balance">
            Clinical nutrition, organised around each patient
          </h1>
        </div>
        <div>
          <p class="mb-6 max-w-[44ch] text-lg text-[#D6EAE7]">
            Keep patient profiles in one place, estimate energy needs, and see allergies at a glance. Weekly meal plans are next.
          </p>
          <div class="flex flex-wrap gap-3">
            <a href="/login" :class="outlineLink">Sign in</a>
            <a href="/register" :class="primaryLink">Create a patient account</a>
          </div>
        </div>
      </div>

      <!-- Sample plan: a still picture, not a live plan -->
      <div class="mx-auto max-w-[1104px] px-6">
        <figure class="rounded-t-2xl bg-white p-4 text-foreground sm:p-5">
          <figcaption class="mb-3 flex flex-wrap items-center gap-2">
            <span class="font-semibold">Sample plan</span>
            <span class="text-sm text-muted-foreground">Example meals for illustration, not a real patient’s plan.</span>
            <span class="ml-auto rounded-md bg-[#FFF3DA] px-2 py-0.5 text-xs font-semibold text-[#7A4B00]">Coming soon</span>
          </figcaption>
          <SampleWeekAnimation />
        </figure>
      </div>
    </header>

    <main>
      <!-- Four steps -->
      <section v-reveal id="how" class="mx-auto max-w-[1160px] scroll-mt-4 px-6 py-20">
        <h2 class="text-[34px] leading-tight font-semibold tracking-tight">You stay in charge of every plan</h2>
        <ol class="mt-10 grid gap-7 sm:grid-cols-2 lg:grid-cols-4">
          <li v-for="(step, index) in STEPS" :key="step.title" class="border-t-2 border-primary pt-4 motion-safe:transition-transform motion-safe:hover:-translate-y-0.5">
            <h3 class="text-[17px] font-semibold">
              {{ index + 1 }}. {{ step.title }}
              <span v-if="step.soon" :class="tag">Coming soon</span>
            </h3>
            <p class="mt-2 text-[15px] text-muted-foreground">{{ step.text }}</p>
          </li>
        </ol>
      </section>

      <!-- Allergy check: not built yet -->
      <section v-reveal id="allergies" class="scroll-mt-4 bg-[#E8F2F0] py-20">
        <div class="mx-auto max-w-[1160px] px-6">
          <h2 class="text-[34px] leading-tight font-semibold tracking-tight">
            Try the allergy check
            <span :class="tag" class="text-sm">Coming soon</span>
          </h2>
          <p class="mt-3 max-w-[60ch] text-lg text-[#41605D]">
            Pick what a patient can’t eat. Unsafe meals will be marked, and NutriSolve will look for a safe one to replace each.
          </p>
          <p class="mt-6 max-w-[60ch] rounded-xl bg-white p-4 text-[15px] text-foreground">
            <span class="font-semibold">Example:</span> for a patient allergic to milk, a meal with yogurt would be marked unsafe.
          </p>
        </div>
      </section>

      <!-- Patient view: not built yet -->
      <section v-reveal id="patients" class="mx-auto grid max-w-[1160px] scroll-mt-4 gap-12 px-6 py-20 md:grid-cols-[360px_1fr] md:items-center">
        <div class="mx-auto w-full max-w-[340px] rounded-[40px] bg-[#17302F] p-3">
          <div class="rounded-[30px] bg-[#F0F5F4] p-4">
            <p class="text-xl font-semibold">{{ sampleDayName }}</p>
            <p class="text-sm text-muted-foreground">{{ sampleDayKcal }} kcal, sample day</p>
            <ul class="mt-3 grid gap-2">
              <li v-for="(meal, slot) in sampleDay" :key="slotNames[slot]" class="flex items-center gap-3 overflow-hidden rounded-xl border border-border bg-white">
                <img :src="meal.img" :alt="meal.name" loading="lazy" class="h-20 w-24 flex-none object-cover" />
                <span class="pr-3 text-sm">
                  <span class="block text-muted-foreground">{{ slotNames[slot] }}</span>
                  <span class="font-semibold">{{ meal.name }}</span>
                </span>
              </li>
            </ul>
          </div>
        </div>
        <div>
          <h2 class="text-[34px] leading-tight font-semibold tracking-tight">Patients open one page and know what to eat</h2>
          <span :class="tag" class="mt-3 inline-block text-sm">Coming soon</span>
          <p class="mt-4 max-w-[50ch] text-lg text-muted-foreground">
            Planned: each patient sees their meals for the day on their phone, with any allergy warnings. This is not live yet.
          </p>
        </div>
      </section>

      <!-- About -->
      <section v-reveal id="about" class="scroll-mt-4 bg-[#E8F2F0] py-20">
        <div class="mx-auto max-w-[1160px] px-6">
          <h2 class="text-[34px] leading-tight font-semibold tracking-tight">About NutriSolve</h2>
          <p class="mt-4 max-w-[68ch] text-lg text-[#41605D]">
            NutriSolve is a final year project at the University of Management and Technology. It helps dietitians spend less time
            writing plans and more time with patients. A dietitian approves every plan. NutriSolve doesn’t diagnose, prescribe or
            replace medical advice.
          </p>
        </div>
      </section>

      <!-- Closing -->
      <section v-reveal class="bg-sidebar py-20 text-center text-white">
        <div class="mx-auto flex max-w-[1160px] flex-col items-center gap-6 px-6">
          <h2 class="text-[34px] leading-tight font-semibold tracking-tight">Start with the patient records</h2>
          <div class="flex flex-wrap justify-center gap-3">
            <a href="/login" :class="outlineLink">Sign in</a>
            <a href="/register" :class="primaryLink">Create a patient account</a>
          </div>
        </div>
      </section>

      <!-- Photo credits -->
      <section v-reveal id="photo-credits" class="scroll-mt-4 mx-auto max-w-[1160px] px-6 py-16">
        <h2 class="text-[22px] font-semibold">Photo credits</h2>
        <p class="mt-2 text-sm text-muted-foreground">
          Photos from Flickr under CC BY 2.0, cropped. Several show a similar dish rather than the exact meal named.
        </p>
        <ul class="mt-4 grid gap-2 text-sm sm:grid-cols-2">
          <li v-for="credit in photoCredits" :key="credit.source">
            <a :href="credit.source" target="_blank" rel="noopener noreferrer" class="font-medium text-primary underline underline-offset-2 focus-visible:outline-2 focus-visible:outline-ring">{{ credit.title }}</a>
            <span class="text-muted-foreground"> by {{ credit.author }}, CC BY 2.0</span>
          </li>
        </ul>
      </section>
    </main>

    <footer class="border-t border-border">
      <div class="mx-auto flex max-w-[1160px] flex-wrap items-center gap-4 px-6 py-6 text-sm text-muted-foreground">
        <span class="flex items-center gap-2 font-semibold text-foreground">
          <AppLogo class="size-6" />
          NutriSolve
        </span>
        <span class="flex-1">Academic prototype. Not ready for clinical use.</span>
        <a href="#photo-credits" class="text-primary underline underline-offset-2 focus-visible:outline-2 focus-visible:outline-ring" @click="goTo($event, 'photo-credits')">Photo credits</a>
      </div>
    </footer>
  </div>
</template>

<style scoped>
/* Scroll reveal. Shown only when the visitor has not asked for reduced motion. */
@media (prefers-reduced-motion: no-preference) {
  .reveal {
    opacity: 0;
    transform: translateY(16px);
    transition: opacity 0.6s ease, transform 0.6s ease;
  }
  .reveal.is-visible {
    opacity: 1;
    transform: none;
  }
}
</style>
