<script setup>
import { onMounted, ref } from 'vue'
import { Coins, ReceiptText, RefreshCw } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import RevenueTrendChart from '@/components/shared/RevenueTrendChart.vue'
import { commerceErrorMessage, formatCurrencyVnd } from '@/service/commerceApiService'
import {
  fetchExpertCommissionByCourse,
  fetchExpertCommissionLedger,
  fetchExpertCommissionSummary,
  fetchExpertRevenueAnalytics,
} from '@/service/revenueSharingApiService'

const COMMISSION_ENV = 'SANDBOX'
const dateFrom = ref('')
const dateTo = ref('')
const loading = ref(true)
const errorMessage = ref('')

const summary = ref(null)
const analytics = ref(null)
const byCourse = ref([])
const ledgerData = ref({ total: 0, page: 1, pageSize: 20, items: [] })

function buildParams() {
  const params = { env: COMMISSION_ENV }
  if (dateFrom.value) params.from = `${dateFrom.value}T00:00:00`
  if (dateTo.value) params.to = `${dateTo.value}T23:59:59`
  return params
}

import { formatDateTimeVi } from '@/service/adminPhase3ApiService'

function formatDateTime(iso) {
  return formatDateTimeVi(iso)
}

async function loadData(page = 1) {
  loading.value = true
  errorMessage.value = ''
  try {
    const params = buildParams()
    const [sum, courses, ledger, an] = await Promise.all([
      fetchExpertCommissionSummary(params),
      fetchExpertCommissionByCourse(params),
      fetchExpertCommissionLedger({ ...params, page, pageSize: 20 }),
      fetchExpertRevenueAnalytics('ALL').catch(() => null),
    ])
    summary.value = sum
    byCourse.value = Array.isArray(courses) ? courses : []
    ledgerData.value = ledger || { total: 0, page: 1, pageSize: 20, items: [] }
    analytics.value = an
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải dữ liệu thu nhập kiểm duyệt.')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData(1)
})
</script>

<template>
  <div class="space-y-8">
    <header class="flex flex-col gap-4 border-b border-border/80 pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1.5">
        <h1 class="ui-page-title text-navy">Thu nhập kiểm duyệt</h1>
        <p class="text-sm text-slate-600">
          Theo dõi hoa hồng phát sinh từ các khóa học bạn đã phê duyệt hợp lệ trên EduSuggest-UTE.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 active:scale-[0.97]"
          :disabled="loading"
          @click="loadData(1)"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
      </div>
    </header>

    <!-- Date Filter -->
    <section class="flex flex-wrap items-end gap-3 rounded-2xl border border-border bg-surface p-4">
      <div>
        <label for="comm-from" class="block text-xs font-semibold text-muted">Từ ngày</label>
        <input
          id="comm-from"
          v-model="dateFrom"
          type="date"
          class="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
        />
      </div>
      <div>
        <label for="comm-to" class="block text-xs font-semibold text-muted">Đến ngày</label>
        <input
          id="comm-to"
          v-model="dateTo"
          type="date"
          class="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
        />
      </div>
      <button
        type="button"
        class="ui-button ui-button--primary ui-button--sm"
        :disabled="loading"
        @click="loadData(1)"
      >
        Lọc thời gian
      </button>
      <button
        v-if="dateFrom || dateTo"
        type="button"
        class="ui-button ui-button--outline ui-button--sm"
        @click="
          dateFrom = '';
          dateTo = '';
          loadData(1)
        "
      >
        Xóa bộ lọc
      </button>
    </section>

    <UiAlert v-if="errorMessage" variant="danger" title="Không thể tải dữ liệu" :message="errorMessage" />

    <div v-if="loading && !summary" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <UiSkeleton v-for="i in 4" :key="i" variant="card" />
    </div>

    <template v-else-if="summary">
      <!-- 4 KPI Cards -->
      <section class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Tổng hoa hồng thuần</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ formatCurrencyVnd(summary.tongHoaHongThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Ghi nhận gộp: {{ formatCurrencyVnd(summary.tongHoaHongGop) }}
          </p>
        </article>

        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Khóa học phát sinh doanh thu</p>
          <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">
            {{ summary.soKhoaHocPhatSinhDoanhThu }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Đang hưởng quyền: {{ summary.soKhoaHocDangHuongQuyen }} khóa
          </p>
        </article>

        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Lượt bán hợp lệ</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ summary.soLuotBanHopLe }}
          </p>
          <p class="mt-1 text-xs text-slate-600">Đơn hàng đã thanh toán sau M4</p>
        </article>

        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Điều chỉnh hoàn tiền</p>
          <p class="mt-2 text-2xl font-bold text-amber-dark tabular-nums">
            {{ formatCurrencyVnd(summary.dieuChinhHoanTien) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ summary.soButToanDieuChinh }} bút toán đảo ngược
          </p>
        </article>
      </section>

      <!-- Unified Expert Analytics Summary & Chart -->
      <section v-if="analytics" class="space-y-4">
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <article class="rounded-2xl border border-border bg-surface p-5">
            <p class="text-xs font-semibold text-muted">Khóa học đã kiểm duyệt</p>
            <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ analytics.tongQuan.soKhoaHocDaKiemDuyet }}</p>
            <p class="mt-1 text-xs text-slate-600 tabular-nums">
              Đủ điều kiện hoa hồng: {{ analytics.tongQuan.soKhoaHocDuDieuKienHoaHong }} khóa
            </p>
          </article>
          <article class="rounded-2xl border border-border bg-surface p-5">
            <p class="text-xs font-semibold text-muted">Lượt mua khóa đủ điều kiện</p>
            <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">{{ analytics.tongQuan.soLuotMuaDuDieuKien }}</p>
            <p class="mt-1 text-xs text-slate-600">Theo số liệu tổng hợp</p>
          </article>
          <article class="rounded-2xl border border-border bg-surface p-5">
            <p class="text-xs font-semibold text-muted">Hoa hồng đã xác nhận</p>
            <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ formatCurrencyVnd(analytics.tongQuan.hoaHongXacNhan) }}</p>
            <p class="mt-1 text-xs text-slate-600">Theo bản ghi phân chia doanh thu</p>
          </article>
          <article class="rounded-2xl border border-border bg-surface p-5">
            <p class="text-xs font-semibold text-muted">Hoa hồng quy đổi lịch sử</p>
            <p class="mt-2 text-2xl font-bold text-slate-700 tabular-nums">{{ formatCurrencyVnd(analytics.tongQuan.hoaHongLichSu) }}</p>
            <p class="mt-1 text-xs text-slate-500">Chỉ ghi nhận khi có quyền hưởng hợp lệ</p>
          </article>
        </div>

        <RevenueTrendChart
          title="Biểu đồ thu nhập kiểm duyệt theo thời gian"
          subtitle="Chỉ tính trên các khóa học có quyền hưởng hoa hồng hợp lệ."
          :series="analytics.bieuDo"
          empty-text="Chưa phát sinh hoa hồng trong số liệu tổng hợp."
        />
      </section>

      <!-- By-Course Earnings Table -->
      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <div class="flex items-center gap-2">
          <Coins :size="16" class="text-teal" aria-hidden="true" />
          <h2 class="font-display text-base font-bold text-navy">
            Thu nhập theo khóa học ({{ byCourse.length }})
          </h2>
        </div>

        <UiEmptyState
          v-if="!byCourse.length"
          :icon="Coins"
          title="Chưa có hoa hồng phát sinh"
          description="Khi khóa học bạn đã phê duyệt hợp lệ phát sinh lượt mua trên môi trường này, hoa hồng sẽ tự động hiển thị tại đây."
        />

        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr class="border-b border-border text-xs text-muted">
                <th class="pb-2.5 pr-4 font-semibold">Khóa học</th>
                <th class="pb-2.5 pr-4 font-semibold">Lượt bán</th>
                <th class="pb-2.5 pr-4 font-semibold">Doanh thu cơ sở</th>
                <th class="pb-2.5 pr-4 font-semibold">Tỷ lệ</th>
                <th class="pb-2.5 pr-4 font-semibold">Điều chỉnh hoàn</th>
                <th class="pb-2.5 font-semibold text-right">Hoa hồng thuần</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border/70">
              <tr v-for="c in byCourse" :key="c.maKhoaHoc">
                <td class="py-3 pr-4 font-medium text-navy">{{ c.tieuDeKhoaHoc }}</td>
                <td class="py-3 pr-4 tabular-nums text-navy">{{ c.soLuotBanHopLe }}</td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ formatCurrencyVnd(c.doanhThuCoSo) }}</td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ c.tyLeApDungGanNhat }}%</td>
                <td class="py-3 pr-4 tabular-nums text-amber-dark">{{ formatCurrencyVnd(c.dieuChinhHoanTien) }}</td>
                <td class="py-3 text-right font-bold text-teal-dark tabular-nums">
                  {{ formatCurrencyVnd(c.hoaHongThuan) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Immutable Ledger Table -->
      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <div class="flex items-center gap-2">
          <ReceiptText :size="16" class="text-teal" aria-hidden="true" />
          <h2 class="font-display text-base font-bold text-navy">
            Lịch sử ghi nhận &amp; điều chỉnh ({{ ledgerData.total }})
          </h2>
        </div>

        <UiEmptyState
          v-if="!ledgerData.items.length"
          :icon="ReceiptText"
          title="Chưa có bút toán sổ cái"
          description="Sổ cái hoa hồng bất biến sẽ ghi nhận chi tiết từng đơn hàng hợp lệ và các bút toán hoàn tiền nếu có."
        />

        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr class="border-b border-border text-xs text-muted">
                <th class="pb-2.5 pr-4 font-semibold">Mã đơn</th>
                <th class="pb-2.5 pr-4 font-semibold">Khóa học</th>
                <th class="pb-2.5 pr-4 font-semibold">Loại bút toán</th>
                <th class="pb-2.5 pr-4 font-semibold">Chính sách</th>
                <th class="pb-2.5 pr-4 font-semibold">Giá cơ sở</th>
                <th class="pb-2.5 pr-4 font-semibold text-right">Hoa hồng</th>
                <th class="pb-2.5 font-semibold">Thời gian</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border/70">
              <tr v-for="row in ledgerData.items" :key="row.maPhanChia">
                <td class="py-3 pr-4 font-semibold text-navy tabular-nums">{{ row.maSoDonHang }}</td>
                <td class="py-3 pr-4 font-medium text-navy">{{ row.tieuDeKhoaHoc }}</td>
                <td class="py-3 pr-4">
                  <span
                    :class="[
                      'inline-flex rounded-full px-2 py-0.5 text-[11px] font-semibold',
                      row.loaiButToan === 'SALE_RECOGNITION'
                        ? 'bg-teal/10 text-teal-dark'
                        : 'bg-amber/15 text-amber-dark',
                    ]"
                  >
                    {{ row.loaiButToan === 'SALE_RECOGNITION' ? 'Ghi nhận bán hàng' : 'Điều chỉnh hoàn tiền' }}
                  </span>
                </td>
                <td class="py-3 pr-4 tabular-nums text-slate-600">
                  v{{ row.phienBanChinhSach }} ({{ row.tyLeApDung }}%)
                </td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ formatCurrencyVnd(row.soTienCoSo) }}</td>
                <td
                  :class="[
                    'py-3 pr-4 text-right font-bold tabular-nums',
                    Number(row.soTienPhanChia) >= 0 ? 'text-teal-dark' : 'text-amber-dark',
                  ]"
                >
                  {{ formatCurrencyVnd(row.soTienPhanChia) }}
                </td>
                <td class="py-3 text-muted tabular-nums">{{ formatDateTime(row.ngayTao) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>
