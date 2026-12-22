<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, Copy, ExternalLink, GraduationCap, MessageCircle, Phone, X } from 'lucide-vue-next'
import { useRoute } from 'vue-router'
import { SUPPORT_CONTACT } from '@/config/supportConfig'

const route = useRoute()
const isOpen = ref(false)
const copied = ref(false)
const containerRef = ref(null)
const triggerRef = ref(null)
let copyTimer = null

// Avoid covering video controls, quiz actions, or checkout/payment buttons
const isHiddenRoute = computed(() => {
  const name = String(route.name || '')
  return (
    name === 'learning'
    || name === 'checkout'
    || name === 'cart'
    || name === 'payment-result'
    || name === 'mock-payment'
  )
})

function togglePanel() {
  isOpen.value = !isOpen.value
}

function closePanel({ restoreFocus = false } = {}) {
  isOpen.value = false
  if (restoreFocus) triggerRef.value?.focus()
}

async function copyPhone() {
  try {
    await navigator.clipboard.writeText(SUPPORT_CONTACT.phoneRaw)
    copied.value = true
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 2200)
  } catch {
    copied.value = false
  }
}

function handlePointerDown(event) {
  if (isOpen.value && containerRef.value && !containerRef.value.contains(event.target)) {
    closePanel()
  }
}

function handleKeydown(event) {
  if (event.key === 'Escape' && isOpen.value) {
    closePanel({ restoreFocus: true })
  }
}

onMounted(() => {
  document.addEventListener('pointerdown', handlePointerDown)
  document.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handlePointerDown)
  document.removeEventListener('keydown', handleKeydown)
  if (copyTimer) clearTimeout(copyTimer)
})
</script>

<template>
  <div
    v-if="!isHiddenRoute"
    ref="containerRef"
    class="fixed bottom-4 right-4 z-40 flex flex-col items-end gap-2.5 sm:bottom-5 sm:right-5"
  >
    <Transition name="es-support-pop">
      <section
        v-if="isOpen"
        class="w-[calc(100vw-2rem)] max-w-[320px] origin-bottom-right overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_18px_40px_-14px_rgba(17,34,51,0.24)]"
        role="dialog"
        aria-label="Hỗ trợ và tư vấn học tập EduSuggest-UTE"
      >
        <header class="flex items-center justify-between gap-2 bg-navy px-4 py-3 text-white">
          <div class="flex items-center gap-2 min-w-0">
            <span class="flex size-7 shrink-0 items-center justify-center rounded-lg bg-teal text-white">
              <GraduationCap :size="15" aria-hidden="true" />
            </span>
            <div class="min-w-0">
              <p class="truncate text-xs font-bold leading-tight">EduSuggest-UTE</p>
              <p class="truncate text-[11px] text-slate-300">{{ SUPPORT_CONTACT.title }}</p>
            </div>
          </div>
          <button
            type="button"
            class="flex size-7 shrink-0 items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-white/10 hover:text-white"
            aria-label="Đóng khung hỗ trợ"
            @click="closePanel({ restoreFocus: true })"
          >
            <X :size="15" aria-hidden="true" />
          </button>
        </header>

        <div class="space-y-3.5 p-4">
          <p class="text-xs leading-relaxed text-slate-600">
            {{ SUPPORT_CONTACT.greeting }}
          </p>

          <div class="rounded-xl border border-border/80 bg-background/60 p-3">
            <p class="text-[11px] font-medium text-slate-500">Phụ trách hỗ trợ</p>
            <p class="mt-0.5 text-sm font-bold text-navy">{{ SUPPORT_CONTACT.name }}</p>
            <p class="mt-1 inline-flex items-center gap-1.5 text-xs font-semibold text-teal-dark tabular-nums">
              <Phone :size="13" aria-hidden="true" />
              <span>{{ SUPPORT_CONTACT.phoneDisplay }}</span>
            </p>
          </div>

          <div class="grid gap-2">
            <a
              :href="SUPPORT_CONTACT.zaloUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-teal px-3.5 py-2.5 text-xs font-semibold text-white transition-colors duration-150 hover:bg-teal-dark active:scale-[0.98]"
            >
              <MessageCircle :size="15" aria-hidden="true" />
              <span>Nhắn tin qua Zalo</span>
              <ExternalLink :size="13" aria-hidden="true" />
            </a>

            <button
              type="button"
              class="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-border bg-surface px-3.5 py-2 text-xs font-semibold text-navy transition-colors duration-150 hover:bg-subtle active:scale-[0.98]"
              @click="copyPhone"
            >
              <Check v-if="copied" :size="14" class="text-teal" aria-hidden="true" />
              <Copy v-else :size="14" aria-hidden="true" />
              <span>{{ copied ? 'Đã sao chép số điện thoại' : 'Sao chép số điện thoại' }}</span>
            </button>
          </div>
        </div>
      </section>
    </Transition>

    <button
      ref="triggerRef"
      type="button"
      :aria-expanded="isOpen"
      aria-label="Mở khung hỗ trợ Zalo EduSuggest-UTE"
      class="inline-flex items-center gap-2 rounded-full border border-navy/15 bg-navy px-3.5 py-2.5 text-xs font-semibold text-white shadow-[0_8px_22px_-6px_rgba(17,34,51,0.38)] transition-[transform,background-color] duration-150 hover:-translate-y-0.5 hover:bg-[#1a334d] active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal/50"
      @click="togglePanel"
    >
      <span class="flex size-6 items-center justify-center rounded-full bg-teal text-white">
        <MessageCircle :size="14" aria-hidden="true" />
      </span>
      <span class="hidden sm:inline">Zalo hỗ trợ</span>
    </button>
  </div>
</template>

<style scoped>
.es-support-pop-enter-active,
.es-support-pop-leave-active {
  transition:
    opacity 170ms cubic-bezier(0.23, 1, 0.32, 1),
    transform 170ms cubic-bezier(0.23, 1, 0.32, 1);
}

.es-support-pop-enter-from,
.es-support-pop-leave-to {
  opacity: 0;
  transform: scale(0.95) translateY(6px);
}

@media (prefers-reduced-motion: reduce) {
  .es-support-pop-enter-active,
  .es-support-pop-leave-active {
    transition: opacity 100ms linear;
  }

  .es-support-pop-enter-from,
  .es-support-pop-leave-to {
    transform: none;
  }
}
</style>
