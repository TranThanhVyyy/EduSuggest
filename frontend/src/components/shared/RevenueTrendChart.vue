<script setup>
import { computed, ref } from 'vue'
import { BarChart3 } from 'lucide-vue-next'
import { formatCurrencyVnd } from '@/service/commerceApiService'

const props = defineProps({
  title: { type: String, default: 'Biểu đồ doanh thu theo thời gian' },
  subtitle: { type: String, default: '' },
  series: {
    type: Object,
    default: () => ({ theoNgay: [], theoThang: [], theoNam: [] }),
  },
  emptyText: { type: String, default: 'Chưa có dữ liệu thống kê.' },
  showAllPoints: { type: Boolean, default: false },
  accentHeader: { type: Boolean, default: false },
})

const granularity = ref('theoNgay')
const hoveredKey = ref(null)

const tabs = [
  { key: 'theoNgay', label: 'Theo ngày', unit: 'ngày' },
  { key: 'theoThang', label: 'Theo tháng', unit: 'tháng' },
  { key: 'theoNam', label: 'Theo năm', unit: 'năm' },
]

const activeTab = computed(() => tabs.find((t) => t.key === granularity.value) || tabs[0])

const availablePoints = computed(() =>
  [...(props.series?.[granularity.value] || [])]
    .sort((a, b) => String(a.ky || '').localeCompare(String(b.ky || '')))
)
const points = computed(() => {
  const items = props.showAllPoints ? availablePoints.value : availablePoints.value.slice(-12)
  return items
    .map((p) => ({
      ...p,
      displayAmt: Number(p.tong || 0),
      displayCnt: Number(p.soLuot || 0),
    }))
})

const totalInRange = computed(() =>
  points.value.reduce((sum, p) => sum + p.displayAmt, 0),
)

const totalCountInRange = computed(() =>
  points.value.reduce((sum, p) => sum + p.displayCnt, 0),
)

const peakPoint = computed(() => {
  if (!points.value.length) return null
  return points.value.reduce((best, p) => (p.displayAmt > best.displayAmt ? p : best), points.value[0])
})

const maxValue = computed(() => {
  const rawMax = Math.max(0, ...points.value.map((p) => p.displayAmt))
  if (rawMax <= 0) return 100000
  const magnitude = 10 ** Math.floor(Math.log10(rawMax))
  const step = magnitude / 2
  return Math.ceil(rawMax / step) * step
})

const yTicks = computed(() => {
  const top = maxValue.value
  return [top, Math.round((top * 2) / 3), Math.round(top / 3), 0]
})

function formatCompactVnd(value) {
  const n = Number(value || 0)
  if (n === 0) return '0 ₫'
  if (n >= 1_000_000) {
    const m = n / 1_000_000
    return `${Number.isInteger(m) ? m : m.toFixed(1).replace('.', ',')} tr`
  }
  if (n >= 1_000) {
    return `${Math.round(n / 1_000)}k`
  }
  return `${n} ₫`
}

function formatAxisLabel(ky) {
  if (!ky) return ''
  const parts = String(ky).split('-')
  if (parts.length === 3) return `${parts[2]}/${parts[1]}/${parts[0]}`
  if (parts.length === 2) return `Thg ${parts[1]}/${parts[0]}`
  return ky
}

function barHeightPct(value) {
  const n = Number(value || 0)
  if (n <= 0) return 0
  return Math.max(6, Math.round((n / maxValue.value) * 100))
}
</script>

<template>
  <section class="overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(17,34,51,0.04)]">
    <!-- Header -->
    <div class="flex flex-wrap items-center justify-between gap-3 px-6 py-4" :class="{ 'bg-teal/5': accentHeader }">
      <div class="space-y-0.5">
        <div class="flex items-center gap-2">
          <BarChart3 :size="16" class="text-teal" aria-hidden="true" />
          <h3 class="text-base font-bold leading-snug" :class="accentHeader ? 'text-teal-dark' : 'text-navy'">{{ title }}</h3>
        </div>
        <p v-if="subtitle" class="text-xs text-slate-500">{{ subtitle }}</p>
      </div>

      <div class="inline-flex rounded-xl border border-border bg-background p-0.5" role="tablist">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          type="button"
          role="tab"
          :aria-selected="granularity === tab.key"
          :class="[
            'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors outline-none',
            granularity === tab.key
              ? 'bg-navy text-white shadow-xs'
              : 'text-slate-600 hover:text-navy',
          ]"
          @click="granularity = tab.key; hoveredKey = null"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <!-- Compact Summary Strip -->
    <div
      v-if="points.length"
      class="grid grid-cols-1 divide-y divide-border/70 border-y border-border/70 bg-background/50 sm:grid-cols-3 sm:divide-x sm:divide-y-0"
    >
      <div class="px-6 py-3">
        <p class="text-[11px] font-medium text-slate-500">Tổng trong kỳ hiển thị</p>
        <p class="mt-0.5 text-base font-bold text-navy tabular-nums">
          {{ formatCurrencyVnd(totalInRange) }}
        </p>
      </div>
      <div class="px-6 py-3">
        <p class="text-[11px] font-medium text-slate-500">Mốc cao nhất</p>
        <p class="mt-0.5 text-base font-bold text-teal-dark tabular-nums">
          {{ peakPoint ? formatCurrencyVnd(peakPoint.tong) : '0 ₫' }}
          <span v-if="peakPoint" class="ml-1 text-[11px] font-medium text-slate-500">
            ({{ formatAxisLabel(peakPoint.ky) }})
          </span>
        </p>
      </div>
      <div class="px-6 py-3">
        <p class="text-[11px] font-medium text-slate-500">{{ showAllPoints ? 'Số lượt trong thống kê' : 'Số giao dịch ghi nhận' }}</p>
        <p class="mt-0.5 text-base font-bold text-navy tabular-nums">
          {{ totalCountInRange.toLocaleString('vi-VN') }} lượt
          <span class="ml-1 text-[11px] font-medium text-slate-500">
            · {{ points.length }} {{ activeTab.unit }}
          </span>
        </p>
      </div>
    </div>

    <!-- Empty State -->
    <div v-if="!points.length" class="px-6 py-10 text-center text-xs sm:text-sm text-muted">
      {{ emptyText }}
    </div>

    <!-- Vertical Column Chart Canvas -->
    <div
      v-else
      class="px-6 py-6"
      :class="{ 'overflow-x-auto': showAllPoints }"
      :tabindex="showAllPoints ? 0 : undefined"
      :role="showAllPoints ? 'region' : undefined"
      :aria-label="showAllPoints ? 'Biểu đồ có thể cuộn ngang' : undefined"
    >
      <div class="relative flex gap-3" :style="showAllPoints ? { minWidth: `${points.length * 5.5 + 4}rem` } : undefined">
        <!-- Y-Axis Labels -->
        <div class="flex h-52 w-12 shrink-0 flex-col justify-between pb-1 text-right text-[11px] font-medium text-slate-400 tabular-nums select-none">
          <span v-for="(tick, i) in yTicks" :key="`y-${i}`">{{ formatCompactVnd(tick) }}</span>
        </div>

        <!-- Plot Area -->
        <div class="relative flex-1 min-w-0">
          <!-- Horizontal Hairline Gridlines -->
          <div class="pointer-events-none absolute inset-0 flex h-52 flex-col justify-between">
            <div
              v-for="(_, i) in yTicks"
              :key="`grid-${i}`"
              class="w-full border-t"
              :class="i === yTicks.length - 1 ? 'border-border' : 'border-dashed border-border/70'"
            />
          </div>

          <!-- Columns -->
          <div
            class="relative z-10 flex h-52 items-end px-2 sm:px-4"
            :class="[showAllPoints ? 'gap-2' : 'gap-3 sm:gap-5', points.length <= 4 ? 'justify-around' : 'justify-between']"
          >
            <div
              v-for="pt in points"
              :key="pt.ky"
              class="group relative flex h-full flex-1 flex-col items-center justify-end max-w-[96px]"
              @mouseenter="hoveredKey = pt.ky"
              @mouseleave="hoveredKey = null"
            >
              <!-- Hover / Always-crisp Value Label above bar -->
              <div
                class="mb-1.5 whitespace-nowrap rounded-md px-1.5 py-0.5 text-[11px] font-bold tabular-nums transition-all duration-150"
                :class="
                  hoveredKey === pt.ky
                    ? 'bg-navy text-white shadow-sm -translate-y-0.5'
                    : 'text-navy'
                "
              >
                {{ formatCompactVnd(pt.displayAmt) }}
              </div>

              <!-- Column Bar -->
              <div
                class="w-full max-w-[48px] rounded-t-lg bg-gradient-to-t from-teal-dark to-teal transition-all duration-200"
                :class="hoveredKey && hoveredKey !== pt.ky ? 'opacity-45' : 'opacity-100'"
                :style="{ height: `${barHeightPct(pt.displayAmt)}%` }"
              />

              <!-- Rich Tooltip on Hover -->
              <div
                v-if="hoveredKey === pt.ky"
                class="pointer-events-none absolute -top-12 left-1/2 z-20 -translate-x-1/2 whitespace-nowrap rounded-lg bg-navy px-2.5 py-1.5 text-[11px] text-white shadow-md"
              >
                <p class="font-bold tabular-nums">{{ formatCurrencyVnd(pt.displayAmt) }}</p>
                <p class="text-[10px] text-slate-300 tabular-nums">
                  {{ formatAxisLabel(pt.ky) }} · {{ pt.displayCnt }} lượt mua
                </p>
              </div>
            </div>
          </div>

          <!-- X-Axis Labels -->
          <div
            class="mt-2.5 flex px-2 sm:px-4"
            :class="[showAllPoints ? 'gap-2' : 'gap-3 sm:gap-5', points.length <= 4 ? 'justify-around' : 'justify-between']"
          >
            <div
              v-for="pt in points"
              :key="`x-${pt.ky}`"
              class="flex-1 max-w-[96px] text-center"
            >
              <p class="text-[11px] font-semibold text-navy tabular-nums" :class="showAllPoints ? 'whitespace-nowrap' : 'truncate'">
                {{ formatAxisLabel(pt.ky) }}
              </p>
              <p class="text-[10.5px] text-slate-400 tabular-nums">{{ pt.displayCnt }} lượt</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
