<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { BookOpen, Check, Copy, ExternalLink, HelpCircle, Phone, X } from 'lucide-vue-next'
import { PLATFORM_FAQS, PLATFORM_GUIDE_STEPS, SUPPORT_CONTACT } from '@/config/supportConfig'

const props = defineProps({
  open: { type: Boolean, default: false },
})

const emit = defineEmits(['close'])

const activeTab = ref('guide')
const copied = ref(false)
let copyTimer = null

function handleKeydown(event) {
  if (event.key === 'Escape' && props.open) {
    emit('close')
  }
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

onMounted(() => {
  document.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('keydown', handleKeydown)
  if (copyTimer) clearTimeout(copyTimer)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="es-modal-fade">
      <div
        v-if="open"
        class="fixed inset-0 z-[70] flex items-end justify-center bg-navy/50 p-0 sm:items-center sm:p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="guide-modal-title"
        @click.self="emit('close')"
      >
        <section class="flex max-h-[88vh] w-full max-w-2xl flex-col overflow-hidden rounded-t-2xl bg-surface shadow-xl sm:rounded-2xl">
          <header class="flex items-start justify-between gap-4 border-b border-border px-5 py-4 sm:px-6">
            <div>
              <h2 id="guide-modal-title" class="font-display text-lg font-bold text-navy">
                Hướng dẫn &amp; Câu hỏi thường gặp
              </h2>
              <p class="mt-0.5 text-xs text-slate-600">
                Thông tin sử dụng các chức năng chính trên nền tảng học tập EduSuggest-UTE.
              </p>
            </div>
            <button
              type="button"
              class="flex size-8 shrink-0 items-center justify-center rounded-lg text-slate-500 transition-colors hover:bg-subtle hover:text-navy"
              aria-label="Đóng hướng dẫn"
              @click="emit('close')"
            >
              <X :size="18" aria-hidden="true" />
            </button>
          </header>

          <div class="border-b border-border bg-background/60 px-5 py-2.5 sm:px-6">
            <div class="inline-flex rounded-xl border border-border bg-surface p-0.5" role="tablist">
              <button
                type="button"
                role="tab"
                :aria-selected="activeTab === 'guide'"
                :class="[
                  'inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
                  activeTab === 'guide' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy',
                ]"
                @click="activeTab = 'guide'"
              >
                <BookOpen :size="13" aria-hidden="true" />
                <span>Hướng dẫn sử dụng</span>
              </button>
              <button
                type="button"
                role="tab"
                :aria-selected="activeTab === 'faq'"
                :class="[
                  'inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
                  activeTab === 'faq' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy',
                ]"
                @click="activeTab = 'faq'"
              >
                <HelpCircle :size="13" aria-hidden="true" />
                <span>Câu hỏi thường gặp</span>
              </button>
            </div>
          </div>

          <div class="flex-1 overflow-y-auto px-5 py-4 sm:px-6">
            <ol v-if="activeTab === 'guide'" class="space-y-3">
              <li
                v-for="step in PLATFORM_GUIDE_STEPS"
                :key="step.id"
                class="rounded-xl border border-border/80 bg-background/40 p-3.5"
              >
                <h3 class="text-sm font-bold text-navy">{{ step.title }}</h3>
                <p class="mt-1 text-xs leading-relaxed text-slate-600">{{ step.summary }}</p>
              </li>
            </ol>

            <div v-else class="space-y-3">
              <article
                v-for="item in PLATFORM_FAQS"
                :key="item.question"
                class="rounded-xl border border-border/80 bg-background/40 p-3.5"
              >
                <h3 class="text-sm font-bold text-navy">{{ item.question }}</h3>
                <p class="mt-1 text-xs leading-relaxed text-slate-600">{{ item.answer }}</p>
              </article>
            </div>
          </div>

          <footer class="flex flex-wrap items-center justify-between gap-3 border-t border-border bg-subtle/40 px-5 py-3.5 sm:px-6">
            <div class="flex items-center gap-2 text-xs text-slate-600">
              <Phone :size="14" class="text-teal" aria-hidden="true" />
              <span>
                Hỗ trợ: <strong class="text-navy">{{ SUPPORT_CONTACT.name }}</strong> ·
                <strong class="tabular-nums text-navy">{{ SUPPORT_CONTACT.phoneDisplay }}</strong>
              </span>
            </div>
            <div class="flex items-center gap-2">
              <button
                type="button"
                class="inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy transition-colors hover:bg-subtle"
                @click="copyPhone"
              >
                <Check v-if="copied" :size="13" class="text-teal" aria-hidden="true" />
                <Copy v-else :size="13" aria-hidden="true" />
                <span>{{ copied ? 'Đã sao chép' : 'Sao chép số' }}</span>
              </button>
              <a
                :href="SUPPORT_CONTACT.zaloUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-1.5 rounded-lg bg-teal px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-teal-dark"
              >
                <span>Nhắn tin qua Zalo</span>
                <ExternalLink :size="13" aria-hidden="true" />
              </a>
            </div>
          </footer>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.es-modal-fade-enter-active,
.es-modal-fade-leave-active {
  transition: opacity 180ms ease;
}
.es-modal-fade-enter-from,
.es-modal-fade-leave-to {
  opacity: 0;
}
</style>
