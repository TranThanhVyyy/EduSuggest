<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { BarChart3, ReceiptText, RefreshCw, ShieldCheck } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import {
  commerceErrorMessage,
  fetchProviderSalesItems,
  fetchProviderSalesSummary,
  formatVnd,
} from '@/service/commerceApiService'

const env = ref('SANDBOX')
const summary = ref(null)
const items = ref([])
const loading = ref(true)
const errorMessage = ref('')

const maxDaily = computed(() => {
  const list = summary.value?.chuoiDoanhThuTheoNgay || []
  return Math.max(1, ...list.map((d) => Number(d.doanhThuThuan || 0)))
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
    const [sum, list] = await Promise.all([
      fetchProviderSalesSummary(env.value),
      fetchProviderSalesItems(env.value),
    ])
    summary.value = sum
    items.value = list || []
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải báo cáo doanh thu bán hàng.')
  } finally {
    loading.value = false
  }
}

watch(env, () => {
  loadSales()
})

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
          Theo dõi doanh thu bán hàng, cơ cấu phân chia 3 bên và lượt mua cho các khóa học của bạn.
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
          @click="loadSales"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="errorMessage" variant="danger" title="Không thể tải dữ liệu" :message="errorMessage" />

    <div v-if="loading && !summary" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <UiSkeleton v-for="i in 4" :key="i" variant="card" />
    </div>

    <template v-else-if="summary">
      <section class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Doanh thu thuần</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ formatVnd(summary.doanhThuThuan) }}</p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Gộp: {{ formatVnd(summary.doanhThuGhiNhan) }} · Hoàn: {{ formatVnd(summary.hoanTienSuCo) }}
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Thu nhập Nhà phát triển (sau M4)</p>
          <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">
            {{ formatVnd(summary.thuNhapNhaPhatTrienThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ summary.soMucSauM4 }} mục áp dụng phân chia · {{ summary.soMucTruocM4 }} mục trước M4
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Hoa hồng chuyên gia &amp; Nền tảng</p>
          <p class="mt-2 text-lg font-bold text-navy tabular-nums">
            CG: {{ formatVnd(summary.hoaHongChuyenGiaThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            EduSuggest-UTE: {{ formatVnd(summary.phiNenTangThuan) }}
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Tổng lượt bán hợp lệ</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ summary.tongLuotBan }}</p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Trước M4 (không hồi tố): {{ formatVnd(summary.doanhThuTruocM4) }}
          </p>
        </article>
      </section>

      <div
        :class="[
          'flex items-start gap-3 rounded-xl border px-4 py-3 text-xs',
          env === 'SANDBOX'
            ? 'border-amber/40 bg-amber/10 text-amber-dark'
            : 'border-border/80 bg-subtle/60 text-slate-600',
        ]"
      >
        <ShieldCheck :size="16" class="mt-0.5 shrink-0" aria-hidden="true" />
        <p>{{ summary.ghiChuPayout }}</p>
      </div>

      <div class="grid gap-6 lg:grid-cols-12">
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-6">
          <div class="flex items-center gap-2">
            <BarChart3 :size="16" class="text-teal" aria-hidden="true" />
            <h2 class="font-display text-base font-bold text-navy">Xu hướng doanh thu theo ngày</h2>
          </div>
          <p v-if="!summary.chuoiDoanhThuTheoNgay.length" class="py-4 text-sm text-muted">
            Chưa có giao dịch bán hàng nào được ghi nhận trên môi trường này.
          </p>
          <ul v-else class="space-y-3">
            <li v-for="pt in summary.chuoiDoanhThuTheoNgay" :key="pt.ngay" class="space-y-1">
              <div class="flex justify-between text-xs">
                <span class="font-medium text-navy tabular-nums">{{ pt.ngay }}</span>
                <span class="font-semibold text-navy tabular-nums">{{ formatVnd(pt.doanhThuThuan) }}</span>
              </div>
              <div class="h-2 w-full overflow-hidden rounded-full bg-subtle">
                <div
                  class="h-full rounded-full bg-teal"
                  :style="{ width: `${Math.max(4, Math.round((Number(pt.doanhThuThuan) / maxDaily) * 100))}%` }"
                />
              </div>
            </li>
          </ul>
        </section>

        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-6">
          <h2 class="font-display text-base font-bold text-navy">Hiệu quả theo khóa học</h2>
          <p v-if="!summary.hieuQuaTheoKhoaHoc.length" class="py-4 text-sm text-muted">
            Chưa có khóa học nào phát sinh lượt mua.
          </p>
          <ul v-else class="divide-y divide-border/70">
            <li
              v-for="c in summary.hieuQuaTheoKhoaHoc"
              :key="c.maKhoaHoc"
              class="flex items-center justify-between gap-3 py-3 text-sm"
            >
              <div class="min-w-0">
                <p class="truncate font-semibold text-navy">{{ c.tieuDe }}</p>
                <p class="text-xs text-muted tabular-nums">{{ c.soLuotBan }} lượt bán</p>
              </div>
              <span class="shrink-0 font-bold text-navy tabular-nums">{{ formatVnd(c.doanhThuThuan) }}</span>
            </li>
          </ul>
        </section>
      </div>

      <!-- Sales History Table with 3-Party Split Breakdown -->
      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
        <h2 class="font-display text-base font-bold text-navy">Lịch sử bán hàng &amp; Phân chia ({{ items.length }})</h2>
        <UiEmptyState
          v-if="!items.length"
          :icon="ReceiptText"
          title="Chưa có giao dịch bán hàng"
          description="Khi học viên thanh toán thành công khóa học của bạn, giao dịch và cơ cấu phân chia sẽ hiển thị tại đây."
        />
        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead>
              <tr class="border-b border-border text-xs text-muted">
                <th class="pb-2.5 pr-4 font-semibold">Mã đơn</th>
                <th class="pb-2.5 pr-4 font-semibold">Khóa học</th>
                <th class="pb-2.5 pr-4 font-semibold">Giá bán</th>
                <th class="pb-2.5 pr-4 font-semibold">Thu nhập NPH</th>
                <th class="pb-2.5 pr-4 font-semibold">Hoa hồng CG</th>
                <th class="pb-2.5 pr-4 font-semibold">Nền tảng</th>
                <th class="pb-2.5 pr-4 font-semibold">Chính sách</th>
                <th class="pb-2.5 font-semibold">Thời gian</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border/70">
              <tr v-for="row in items" :key="row.maChiTietDonHang">
                <td class="py-3 pr-4 font-semibold text-navy tabular-nums">{{ row.maSoDonHang }}</td>
                <td class="py-3 pr-4 font-medium text-navy">{{ row.tieuDeSnapshot }}</td>
                <td class="py-3 pr-4 font-bold text-navy tabular-nums">{{ formatVnd(row.giaTaiThoiDiemMua) }}</td>
                <td class="py-3 pr-4 font-semibold text-teal-dark tabular-nums">
                  {{ row.coPhanChiaM4 ? formatVnd(row.thuNhapNhaPhatTrien) : '—' }}
                </td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">
                  <template v-if="row.coPhanChiaM4">
                    {{ formatVnd(row.hoaHongChuyenGia) }}
                    <span
                      v-if="row.lyDoKhongCoChuyenGia === 'NO_ELIGIBLE_EXPERT'"
                      class="block text-[11px] text-amber-dark"
                    >
                      Chưa có CG đủ ĐK
                    </span>
                  </template>
                  <template v-else>—</template>
                </td>
                <td class="py-3 pr-4 tabular-nums text-slate-700">
                  {{ row.coPhanChiaM4 ? formatVnd(row.phiNenTang) : '—' }}
                </td>
                <td class="py-3 pr-4">
                  <span
                    v-if="row.coPhanChiaM4"
                    class="inline-flex rounded-full bg-teal/10 px-2 py-0.5 text-[11px] font-semibold text-teal-dark tabular-nums"
                  >
                    v{{ row.phienBanChinhSach }}
                  </span>
                  <span
                    v-else
                    class="inline-flex rounded-full bg-subtle px-2 py-0.5 text-[11px] font-semibold text-muted"
                  >
                    Trước M4
                  </span>
                </td>
                <td class="py-3 text-muted tabular-nums">{{ formatDateTime(row.ngayThanhToan || row.ngayTao) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>
