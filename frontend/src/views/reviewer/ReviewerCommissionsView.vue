<script setup>
import { onMounted, ref, watch } from 'vue'
import { Coins, ReceiptText, RefreshCw, ShieldCheck } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { commerceErrorMessage, formatVnd } from '@/service/commerceApiService'
import {
  fetchExpertCommissionByCourse,
  fetchExpertCommissionLedger,
  fetchExpertCommissionSummary,
} from '@/service/revenueSharingApiService'

const env = ref('SANDBOX')
const dateFrom = ref('')
const dateTo = ref('')
const loading = ref(true)
const errorMessage = ref('')

const summary = ref(null)
const byCourse = ref([])
const ledgerData = ref({ total: 0, page: 1, pageSize: 20, items: [] })

function buildParams() {
  const params = { env: env.value }
  if (dateFrom.value) params.from = `${dateFrom.value}T00:00:00`
  if (dateTo.value) params.to = `${dateTo.value}T23:59:59`
  return params
}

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

async function loadData(page = 1) {
  loading.value = true
  errorMessage.value = ''
  try {
    const params = buildParams()
    const [sum, courses, ledger] = await Promise.all([
      fetchExpertCommissionSummary(params),
      fetchExpertCommissionByCourse(params),
      fetchExpertCommissionLedger({ ...params, page, pageSize: 20 }),
    ])
    summary.value = sum
    byCourse.value = Array.isArray(courses) ? courses : []
    ledgerData.value = ledger || { total: 0, page: 1, pageSize: 20, items: [] }
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải dữ liệu thu nhập kiểm duyệt.')
  } finally {
    loading.value = false
  }
}

watch(env, () => {
  loadData(1)
})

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
        <div
          class="inline-flex rounded-xl border border-border bg-subtle/70 p-1"
          role="group"
          aria-label="Môi trường thanh toán"
        >
          <button
            type="button"
            :class="[
              'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
              env === 'SANDBOX' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy',
            ]"
            @click="env = 'SANDBOX'"
          >
            Thử nghiệm (SANDBOX)
          </button>
          <button
            type="button"
            :class="[
              'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
              env === 'LIVE' ? 'bg-teal-dark text-white' : 'text-slate-600 hover:text-navy',
            ]"
            @click="env = 'LIVE'"
          >
            Giao dịch thực (LIVE)
          </button>
        </div>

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

    <!-- Environment Notice -->
    <div
      :class="[
        'flex items-start gap-3 rounded-xl border px-4 py-3 text-xs',
        env === 'SANDBOX'
          ? 'border-amber/40 bg-amber/10 text-amber-dark'
          : 'border-teal/30 bg-teal/5 text-teal-dark',
      ]"
    >
      <ShieldCheck :size="16" class="mt-0.5 shrink-0" aria-hidden="true" />
      <p>
        {{
          summary?.ghiChuMoiTruong ||
          'Số liệu môi trường thử nghiệm (VNPAY Sandbox) chỉ phục vụ kiểm chứng nghiệp vụ, không phải số dư tiền thật và không thể rút.'
        }}
      </p>
    </div>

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
            {{ formatVnd(summary.tongHoaHongThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Ghi nhận gộp: {{ formatVnd(summary.tongHoaHongGop) }}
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
            {{ formatVnd(summary.dieuChinhHoanTien) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ summary.soButToanDieuChinh }} bút toán đảo ngược
          </p>
        </article>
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
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ formatVnd(c.doanhThuCoSo) }}</td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ c.tyLeApDungGanNhat }}%</td>
                <td class="py-3 pr-4 tabular-nums text-amber-dark">{{ formatVnd(c.dieuChinhHoanTien) }}</td>
                <td class="py-3 text-right font-bold text-teal-dark tabular-nums">
                  {{ formatVnd(c.hoaHongThuan) }}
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
                <td class="py-3 pr-4 tabular-nums text-slate-700">{{ formatVnd(row.soTienCoSo) }}</td>
                <td
                  :class="[
                    'py-3 pr-4 text-right font-bold tabular-nums',
                    Number(row.soTienPhanChia) >= 0 ? 'text-teal-dark' : 'text-amber-dark',
                  ]"
                >
                  {{ formatVnd(row.soTienPhanChia) }}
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
