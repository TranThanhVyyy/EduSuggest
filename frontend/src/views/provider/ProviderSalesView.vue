<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ReceiptText, RefreshCw } from 'lucide-vue-next'
import PaginationControls from '@/components/reviewer/PaginationControls.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import RevenueTrendChart from '@/components/shared/RevenueTrendChart.vue'
import {
  commerceErrorMessage,
  formatCurrencyVnd,
} from '@/service/commerceApiService'
import { fetchProviderRevenueAnalytics } from '@/service/revenueSharingApiService'

const analytics = ref(null)
const loading = ref(true)
const errorMessage = ref('')

const summary = computed(() => analytics.value?.tongQuan || null)
const courses = computed(() => analytics.value?.theoKhoaHoc || [])
const items = computed(() => analytics.value?.lichSu || [])
const historyPageSize = 10
const historyPage = ref(1)
const historyPageCount = computed(() => Math.max(1, Math.ceil(items.value.length / historyPageSize)))
const visibleHistory = computed(() => {
  const start = (historyPage.value - 1) * historyPageSize
  return items.value.slice(start, start + historyPageSize)
})
const historyRowCount = computed(() => Math.min(historyPageSize, items.value.length))

watch(historyPageCount, (pageCount) => {
  historyPage.value = Math.min(historyPage.value, pageCount)
})

function formatDateTime(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}

async function loadSales() {
  loading.value = true
  errorMessage.value = ''
  try {
    analytics.value = await fetchProviderRevenueAnalytics('ALL')
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải báo cáo doanh thu bán hàng.')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadSales()
})
</script>

<template>
  <div class="space-y-8">
    <header class="flex flex-col gap-4 border-b border-border/80 pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1.5">
        <h1 class="ui-page-title text-navy">Doanh thu &amp; Bán hàng</h1>
        <p class="text-sm text-slate-600">
          Theo dõi doanh thu bán hàng, thu nhập thực nhận và lượt mua cho các khóa học của bạn.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 active:scale-[0.97]"
          :disabled="loading"
          @click="loadSales"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="errorMessage" variant="danger" title="Không thể tải dữ liệu" :message="errorMessage" />

    <div v-if="loading && !summary" class="grid gap-4 sm:grid-cols-3">
      <UiSkeleton v-for="i in 3" :key="i" variant="card" />
    </div>

    <template v-else-if="summary">
      <section class="grid gap-4 sm:grid-cols-3">
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Doanh thu thuần</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ formatCurrencyVnd(summary.doanhThu) }}</p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Gộp: {{ formatCurrencyVnd(summary.doanhThu) }} · Hoàn: 0 ₫
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Thu nhập của bạn (80%)</p>
          <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">
            {{ formatCurrencyVnd(summary.thuNhapCuaBan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ summary.soLuot }} đơn hàng đã ghi nhận thu nhập
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Tổng lượt bán hợp lệ</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ summary.soLuot }}</p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ courses.length }} khóa học phát sinh doanh thu
          </p>
        </article>
      </section>

      <RevenueTrendChart
        title="Biểu đồ doanh thu theo thời gian"
        subtitle="Tổng hợp doanh thu khóa học của bạn theo ngày, tháng và năm."
        :series="analytics.bieuDo"
      />

      <!-- Sales History Table (Provider-only private revenue view) -->
      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <h2 class="font-display text-base font-bold text-navy">Lịch sử bán hàng ({{ items.length }})</h2>
        <UiEmptyState
          v-if="!items.length"
          :icon="ReceiptText"
          title="Chưa có giao dịch bán hàng"
          description="Khi học viên thanh toán thành công khóa học của bạn, giao dịch và thu nhập của bạn sẽ hiển thị tại đây."
        />
        <div v-else class="overflow-x-auto">
          <table class="w-full min-w-[48rem] table-fixed text-left text-xs sm:text-sm">
            <colgroup>
              <col class="w-[27%]" />
              <col />
              <col class="w-32" />
              <col class="w-40" />
            </colgroup>
            <thead>
              <tr class="border-b border-border text-xs text-muted">
                <th class="pb-2.5 pr-4 font-semibold">Mã đơn</th>
                <th class="pb-2.5 pr-4 font-semibold">Khóa học</th>
                <th class="whitespace-nowrap pb-2.5 pr-4 font-semibold">Giá bán</th>
                <th class="whitespace-nowrap pb-2.5 font-semibold">Thời gian</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border/70">
              <tr v-for="(row, i) in visibleHistory" :key="`${row.maThamChieu}-${historyPage}-${i}`" class="h-12">
                <td class="truncate pr-4 font-semibold text-navy tabular-nums" :title="row.maThamChieu">{{ row.maThamChieu }}</td>
                <td class="pr-4 font-medium text-navy">
                  <span class="line-clamp-2 leading-5" :title="row.tieuDe">{{ row.tieuDe }}</span>
                </td>
                <td class="whitespace-nowrap pr-4 font-bold text-navy tabular-nums">{{ formatCurrencyVnd(row.giaBan) }}</td>
                <td class="whitespace-nowrap text-muted tabular-nums">{{ formatDateTime(row.thoiGian) }}</td>
              </tr>
              <tr
                v-for="slot in historyRowCount - visibleHistory.length"
                :key="`empty-${slot}`"
                class="h-12 border-transparent"
                aria-hidden="true"
              >
                <td colspan="4"></td>
              </tr>
            </tbody>
          </table>
        </div>
        <PaginationControls
          v-if="historyPageCount > 1"
          v-model="historyPage"
          :total-pages="historyPageCount"
          :total-items="items.length"
        />
      </section>
    </template>
  </div>
</template>
