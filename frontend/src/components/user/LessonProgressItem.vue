<script setup>
import { computed } from 'vue'
import { Check } from 'lucide-vue-next'
import { resolveLessonDisplayState } from '@/utils/lessonProgress'

const props = defineProps({
  lesson: {
    type: Object,
    required: true,
  },
  index: {
    type: Number,
    required: true,
  },
  active: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['select'])

const state = computed(() => resolveLessonDisplayState(props.lesson))
</script>

<template>
  <button
    type="button"
    :aria-current="active ? 'step' : undefined"
    data-testid="lesson-progress-item"
    :class="[
      'flex w-full items-start gap-2.5 rounded-lg border p-2.5 text-left text-xs transition-colors',
      active
        ? 'border-teal/40 bg-teal/10 font-semibold text-navy'
        : 'border-transparent font-medium text-ink hover:bg-subtle',
    ]"
    @click="emit('select', index)"
  >
    <!-- Step Number / Completed Check -->
    <span
      v-if="state.isCompleted"
      class="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700"
      title="Đã hoàn thành"
    >
      <Check :size="11" aria-hidden="true" />
    </span>
    <span
      v-else
      :class="[
        'mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold tabular-nums',
        active ? 'bg-teal text-white' : 'bg-subtle text-muted',
      ]"
    >
      {{ index + 1 }}
    </span>

    <!-- Content + Status + Unified 4px Progress Bar -->
    <span class="min-w-0 flex-1 space-y-1.5">
      <span
        :class="[
          'block line-clamp-2 leading-snug',
          active ? 'text-navy' : 'text-ink',
        ]"
      >
        {{ lesson.title }}
      </span>

      <span class="flex items-center justify-between gap-2 text-[11px] leading-tight">
        <span class="flex min-w-0 flex-wrap items-center gap-1.5">
          <span
            :class="[
              'font-medium',
              state.statusTone === 'completed'
                ? 'text-emerald-700'
                : state.statusTone === 'warning'
                  ? 'text-amber-dark'
                  : state.statusTone === 'active'
                    ? 'text-teal-dark'
                    : 'text-slate-500',
            ]"
          >
            {{ state.statusLabel }}
          </span>

          <span
            v-if="state.quizBadgeLabel"
            :class="[
              'rounded px-1.5 py-0.5 text-[10px] font-semibold',
              state.quizBadgeTone === 'passed'
                ? 'bg-emerald-50 text-emerald-700'
                : state.quizBadgeTone === 'failed' || state.quizBadgeTone === 'unavailable' || state.quizBadgeTone === 'pending'
                  ? 'bg-amber-50 text-amber-dark'
                  : 'bg-subtle text-slate-600',
            ]"
          >
            {{ state.quizBadgeLabel }}
          </span>
        </span>

        <span
          v-if="state.roundedPercent !== null"
          data-testid="lesson-item-percent"
          :class="[
            'shrink-0 font-semibold tabular-nums',
            state.roundedPercent > 0 ? 'text-teal-dark' : 'text-slate-400',
          ]"
          title="Vị trí xem xa nhất trong video, không phải tổng thời gian đã xem"
        >
          {{ state.roundedPercent }}%
        </span>
      </span>

      <!-- Unified 4px Video Progress Bar (shown for video lessons with valid duration; grey when 0%, Teal when > 0%) -->
      <span
        v-if="state.percent !== null"
        data-testid="lesson-item-bar"
        class="block h-1 w-full overflow-hidden rounded-full bg-slate-200/90"
      >
        <span
          :class="[
            'block h-full rounded-full transition-[width] duration-300',
            state.percent > 0 ? 'bg-teal' : 'bg-slate-300',
          ]"
          :style="{ width: `${state.percent}%` }"
        />
      </span>
    </span>
  </button>
</template>
