<script setup>
// The signed-in layout. On desktop it has a dark teal sidebar. On phones it has a top bar
// with the logo and a bottom bar with the navigation and "More". The page goes in the default slot.
// App.vue owns the logic: it decides which items exist and what each one does.
import { computed, ref } from 'vue'
import { LogOut, Menu } from '@lucide/vue'
import AppLogo from '@/components/AppLogo.vue'
import MobileMoreSheet from '@/components/MobileMoreSheet.vue'
import { initialsOf } from '@/lib/initials'

const props = defineProps({
  // Each item: { id, label, icon }. The id is the section id that App.vue uses.
  navItems: { type: Array, default: () => [] },
  activeSection: { type: String, default: '' },
  // When true, only "Sign out" is available.
  mustChangePassword: { type: Boolean, default: false },
  userName: { type: String, default: '' },
  userRole: { type: String, default: '' },
})

const emit = defineEmits(['navigate', 'password', 'signout'])

const moreOpen = ref(false)
const visibleItems = computed(() => (props.mustChangePassword ? [] : props.navItems))
// The phone bar has one column per item plus "More", or one column for "Sign out".
const bottomColumns = computed(() => (props.mustChangePassword ? 1 : visibleItems.value.length + 1))

// Shared styles. Focus rings are visible on both light and dark backgrounds.
const sidebarLink =
  'flex h-[38px] items-center gap-2.5 rounded-lg px-2.5 text-left font-medium text-[#CFE4E1] hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white'
const barLink =
  'flex flex-col items-center gap-1 py-2 text-[11px] font-medium text-muted-foreground focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-ring'
</script>

<template>
  <div class="min-h-screen bg-[#F0F5F4] text-foreground min-[960px]:grid min-[960px]:grid-cols-[188px_minmax(0,1fr)]">
    <!-- Phone: a top bar with the logo only -->
    <header class="flex items-center gap-2.5 border-b border-border bg-white px-4 py-3 min-[960px]:hidden">
      <AppLogo />
      <span class="text-[17px] font-semibold">NutriSolve</span>
    </header>

    <!-- Desktop: dark teal sidebar -->
    <aside
      class="hidden bg-[#0B4744] px-3 py-[18px] text-[#CFE4E1] min-[960px]:sticky min-[960px]:top-0 min-[960px]:flex min-[960px]:h-screen min-[960px]:flex-col min-[960px]:gap-1"
      aria-label="Main"
    >
      <div class="mb-3 flex items-center gap-2.5 px-2 text-[17px] font-semibold text-white">
        <AppLogo />
        NutriSolve
      </div>

      <button
        v-for="item in visibleItems"
        :key="item.id"
        type="button"
        :class="[sidebarLink, item.id === activeSection ? 'bg-white/[0.12] text-white' : '']"
        :aria-current="item.id === activeSection ? 'page' : undefined"
        @click="emit('navigate', item.id)"
      >
        <component :is="item.icon" :size="18" aria-hidden="true" />
        {{ item.label }}
      </button>

      <div class="mt-auto flex flex-col gap-1">
        <button type="button" :class="sidebarLink" @click="emit('signout')">
          <LogOut :size="17" aria-hidden="true" />
          Sign out
        </button>
        <button
          v-if="!mustChangePassword"
          type="button"
          class="flex items-center gap-2.5 rounded-lg px-2 py-2 text-left hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          :aria-current="activeSection === 'password' ? 'page' : undefined"
          @click="emit('password')"
        >
          <span class="grid size-8 flex-none place-items-center rounded-full bg-[#F2B63C] text-xs font-semibold text-[#3B2A00]">
            {{ initialsOf(userName) }}
          </span>
          <span class="min-w-0 text-[13px] leading-tight text-white">
            {{ userName }}
            <small class="block text-[#A9CCC8]">{{ userRole }}</small>
          </span>
        </button>
      </div>
    </aside>

    <main class="min-w-0 px-4 pt-5 pb-24 min-[960px]:px-7 min-[960px]:py-6">
      <slot />
    </main>

    <!-- Phone: bottom bar with the navigation and "More" -->
    <nav
      class="fixed inset-x-0 bottom-0 z-20 grid border-t border-border bg-white min-[960px]:hidden"
      :style="{ gridTemplateColumns: `repeat(${bottomColumns}, minmax(0, 1fr))` }"
      aria-label="Main"
    >
      <button
        v-for="item in visibleItems"
        :key="item.id"
        type="button"
        :class="[barLink, item.id === activeSection ? 'text-primary' : '']"
        :aria-current="item.id === activeSection ? 'page' : undefined"
        @click="emit('navigate', item.id)"
      >
        <component :is="item.icon" :size="20" aria-hidden="true" />
        {{ item.label }}
      </button>
      <button v-if="!mustChangePassword" type="button" :class="barLink" aria-haspopup="dialog" @click="moreOpen = true">
        <Menu :size="20" aria-hidden="true" />
        More
      </button>
      <button v-else type="button" :class="barLink" @click="emit('signout')">
        <LogOut :size="20" aria-hidden="true" />
        Sign out
      </button>
    </nav>

    <MobileMoreSheet
      v-if="moreOpen"
      @close="moreOpen = false"
      @password="moreOpen = false; emit('password')"
      @signout="moreOpen = false; emit('signout')"
    />
  </div>
</template>
