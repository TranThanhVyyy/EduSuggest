<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Coins,
  ReceiptText,
  RefreshCw,
  ShieldAlert,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import PaginationControls from '@/components/reviewer/PaginationControls.vue'
import RevenueTrendChart from '@/components/shared/RevenueTrendChart.vue'
import {
  adminActivateReconciliation,
  adminCreateExceptionRefund,
  adminExecuteExceptionRefund,
  adminVerifyExceptionRefund,
  commerceErrorMessage,
  fetchAdminCommerceOverview,
  fetchAdminIncidents,
  fetchAdminOrders,
  fetchAdminReconciliationQueue,
  formatCurrencyVnd,
  generateIdempotencyKey,
} from '@/service/commerceApiService'
import {
  activateAdminRevenuePolicy,
  createAdminRevenuePolicy,
  fetchAdminRevenueAnalytics,
  fetchAdminRevenuePolicies,
  fetchAdminRevenueReconciliation,
} from '@/service/revenueSharingApiService'

const activeTab = ref('revenue')
const loading = ref(true)
const errorMessage = ref('')
const actionMessage = ref('')
const busyPaymentId = ref(null)

const overview = ref(null)
const revenue = ref(null)
const revenueError = ref('')
const ordersData = ref({ items: [], total: 0, page: 1, totalPages: 0 })
const orderStatusFilter = ref('')
const orderSearch = ref('')
const appliedOrderSearch = ref('')
const ordersLoading = ref(false)
const ordersError = ref('')
let orderRequest = 0

const orderStatusLabels = {
  PENDING: 'Chờ thanh toán',
  PAID: 'Đã thanh toán',
  CAPTURED_UNAPPLIED: 'Đã thu tiền, chờ xử lý',
  FAILED: 'Không thành công',
  CANCELLED: 'Đã hủy',
  EXPIRED: 'Hết hạn',
  REFUNDED: 'Đã hoàn tiền',
  PARTIALLY_REFUNDED: 'Đã hoàn một phần',
}

const refundStatusLabels = {
  PENDING_REVIEW: 'Chờ xác minh',
  VERIFIED: 'Đã xác minh',
  REFUND_PENDING: 'Đang chờ hoàn tiền',
  REFUNDED: 'Đã hoàn tiền',
  REFUND_FAILED: 'Hoàn tiền thất bại',
  UNKNOWN: 'Chưa rõ kết quả',
  REJECTED: 'Đã từ chối',
}

const incidentLabels = {
  DUPLICATE_CHARGE: 'Thu tiền trùng',
  CHARGED_NO_ACCESS: 'Đã thu tiền nhưng chưa có quyền học',
  WRONG_AMOUNT: 'Sai số tiền',
  CANCELLED_OR_EXPIRED_CHARGED: 'Thu tiền sau khi đơn hủy hoặc hết hạn',
  OTHER_PAYMENT_ERROR: 'Lỗi thanh toán khác',
}
const incidentStatusLabels = {
  OPEN: 'Mới tiếp nhận',
  IN_REVIEW: 'Đang xử lý',
  RESOLVED: 'Đã xử lý',
  DISMISSED: 'Đã bác bỏ',
}
const policyStatusLabels = {
  DRAFT: 'Bản nháp',
  ACTIVE: 'Đang áp dụng',
  RETIRED: 'Đã ngừng áp dụng',
}
const reconciliationItems = ref([])
const incidents = ref([])

// GĐ7.5B Revenue Sharing & Commission Policies
const revenueEnv = ref('SANDBOX')
const policies = ref([])
const revRecon = ref(null)
const policySubmitting = ref(false)
const policyActivatingId = ref(null)
const policyForm = ref({
  tyLeNhaPhatTrien: 80,
  tyLeChuyenGia: 5,
  tyLeNenTang: 15,
  ngayHieuLuc: '',
  ghiChu: '',
  kichHoatNgay: false,
})

const ORDER_PAGE_SIZE = 10

function paginateList(getItems, pageSize = 5) {
  const page = ref(1)
  const total = computed(() => getItems().length)
  const pages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
  const offset = computed(() => (Math.min(page.value, pages.value) - 1) * pageSize)
  const items = computed(() => getItems().slice(offset.value, offset.value + pageSize))
  watch(pages, (count) => { page.value = Math.min(page.value, count) })
  return reactive({ page, total, pages, offset, items })
}

const rankedCourses = paginateList(() => revenue.value?.khoaHocBanChay || [])
const reconciliation = paginateList(() => reconciliationItems.value)
const incidentPage = paginateList(() => incidents.value)
const policyPage = paginateList(() => policies.value)
const expertPage = paginateList(() => revRecon.value?.hoaHongTheoChuyenGia || [])
const unmatchedCourses = paginateList(() => revRecon.value?.khoaHocKhongCoChuyenGia || [])
const missingOrderRows = computed(() =>
  Math.max(0, Math.min(ORDER_PAGE_SIZE, ordersData.value.total) - ordersData.value.items.length),
)

const policySum = computed(
  () =>
    Number(policyForm.value.tyLeNhaPhatTrien || 0) +
    Number(policyForm.value.tyLeChuyenGia || 0) +
    Number(policyForm.value.tyLeNenTang || 0),
)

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

async function loadAll() {
  loading.value = true
  errorMessage.value = ''
  try {
    const [ov, , , rec, inc, pols, rRec] = await Promise.all([
      fetchAdminCommerceOverview(),
      loadRevenue(),
      loadOrders(ordersData.value.page),
      fetchAdminReconciliationQueue(),
      fetchAdminIncidents(),
      fetchAdminRevenuePolicies(),
      fetchAdminRevenueReconciliation({ env: revenueEnv.value }),
    ])
    overview.value = ov
    reconciliationItems.value = rec || []
    incidents.value = inc || []
    policies.value = Array.isArray(pols) ? pols : []
    revRecon.value = rRec
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải dữ liệu thương mại.')
  } finally {
    loading.value = false
  }
}

async function loadRevenue() {
  revenueError.value = ''
  try {
    revenue.value = await fetchAdminRevenueAnalytics('ALL')
  } catch (error) {
    revenue.value = null
    revenueError.value = commerceErrorMessage(error, 'Bấm Làm mới để thử tải lại thống kê.')
  }
}

async function loadOrders(page = 1) {
  const request = ++orderRequest
  ordersLoading.value = true
  ordersError.value = ''
  try {
    const data = await fetchAdminOrders({
      page,
      pageSize: ORDER_PAGE_SIZE,
      trangThai: orderStatusFilter.value,
      q: appliedOrderSearch.value,
    })
    if (request !== orderRequest) return
    if (data.totalPages > 0 && page > data.totalPages) {
      return loadOrders(data.totalPages)
    }
    ordersData.value = data
  } catch (error) {
    if (request === orderRequest) {
      ordersError.value = commerceErrorMessage(error, 'Không thể tải danh sách đơn hàng.')
    }
  } finally {
    if (request === orderRequest) ordersLoading.value = false
  }
}

function searchOrders() {
  appliedOrderSearch.value = orderSearch.value.trim()
  return loadOrders(1)
}

async function handleActivateEntitlement(txn) {
  if (busyPaymentId.value) return
  busyPaymentId.value = txn.maThanhToan
  errorMessage.value = ''
  actionMessage.value = ''
  try {
    await adminActivateReconciliation(txn.maThanhToan, 'ADMIN xác minh chứng từ thu tiền hợp lệ và khôi phục quyền học.')
    actionMessage.value = `Đã khôi phục quyền học thành công cho đơn ${txn.maSoDonHang}.`
    await loadAll()
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể khôi phục quyền học cho giao dịch này.')
  } finally {
    busyPaymentId.value = null
  }
}

async function handleExceptionRefundStep(txn) {
  if (busyPaymentId.value) return
  busyPaymentId.value = txn.maThanhToan
  errorMessage.value = ''
  actionMessage.value = ''
  try {
    if (!txn.trangThaiHoanTien) {
      const scope = txn.trangThai === 'PAID' ? 'FULL_ORDER' : 'EXCESS_PAYMENT'
      await adminCreateExceptionRefund(
        {
          maDonHang: txn.maDonHang,
          maThanhToan: txn.maThanhToan,
          soTienHoan: String(txn.soTienDaThuThucTe || txn.soTien),
          loaiSuCo: scope === 'EXCESS_PAYMENT' ? 'DUPLICATE_CHARGE' : 'CANNOT_PROVISION_COURSE',
          phamViHoan: scope,
          lyDo: `Hoàn tiền ngoại lệ cho sự cố giao dịch ${txn.maGiaoDichNoiBo}.`,
        },
        generateIdempotencyKey(`ref-${txn.maThanhToan}`),
      )
      actionMessage.value = `Yêu cầu hoàn tiền cho giao dịch ${txn.maGiaoDichNoiBo} đang chờ xác minh.`
    } else if (txn.trangThaiHoanTien === 'PENDING_REVIEW') {
      await adminVerifyExceptionRefund(txn.maThanhToan, 'ADMIN đã xác minh bằng chứng thu tiền từ cổng thanh toán.')
      actionMessage.value = `Đã xác minh yêu cầu hoàn tiền cho giao dịch ${txn.maGiaoDichNoiBo}.`
    } else if (['VERIFIED', 'REFUND_FAILED'].includes(txn.trangThaiHoanTien)) {
      const res = await adminExecuteExceptionRefund(txn.maThanhToan, 'REFUNDED')
      actionMessage.value = `Yêu cầu hoàn tiền ${res.refundId}: ${refundStatusLabels[res.trangThai] || 'Chưa rõ kết quả'}.`
    }
    await loadAll()
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể xử lý bước hoàn tiền ngoại lệ.')
  } finally {
    busyPaymentId.value = null
  }
}

async function handleCreatePolicy() {
  if (policySubmitting.value) return
  if (Math.abs(policySum.value - 100) > 0.001) {
    errorMessage.value = `Tổng tỷ lệ 3 bên phải bằng 100% (hiện tại: ${policySum.value}%).`
    return
  }
  if (!policyForm.value.ngayHieuLuc) {
    errorMessage.value = 'Vui lòng chọn thời điểm bắt đầu hiệu lực cho chính sách mới.'
    return
  }
  policySubmitting.value = true
  errorMessage.value = ''
  actionMessage.value = ''
  try {
    const created = await createAdminRevenuePolicy({
      tyLeNhaPhatTrien: policyForm.value.tyLeNhaPhatTrien,
      tyLeChuyenGia: policyForm.value.tyLeChuyenGia,
      tyLeNenTang: policyForm.value.tyLeNenTang,
      ngayHieuLuc: new Date(policyForm.value.ngayHieuLuc).toISOString(),
      ghiChu: policyForm.value.ghiChu || null,
      kichHoatNgay: Boolean(policyForm.value.kichHoatNgay),
    })
    actionMessage.value = `Đã tạo chính sách hoa hồng phiên bản ${created.phienBan}.`
    policyForm.value.ghiChu = ''
    policyForm.value.kichHoatNgay = false
    await loadAll()
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tạo chính sách hoa hồng mới.')
  } finally {
    policySubmitting.value = false
  }
}

async function handleActivatePolicy(policyId) {
  if (policyActivatingId.value) return
  policyActivatingId.value = policyId
  errorMessage.value = ''
  actionMessage.value = ''
  try {
    const updated = await activateAdminRevenuePolicy(policyId)
    actionMessage.value = `Đã kích hoạt chính sách hoa hồng phiên bản v${updated.phienBan}.`
    await loadAll()
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể kích hoạt chính sách hoa hồng.')
  } finally {
    policyActivatingId.value = null
  }
}

async function switchRevenueEnv(nextEnv) {
  revenueEnv.value = nextEnv
  try {
    revRecon.value = await fetchAdminRevenueReconciliation({ env: nextEnv })
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải dữ liệu đối soát phân chia doanh thu.')
  }
}

onMounted(() => {
  loadAll()
})
</script>

<template>
  <div class="space-y-8">
    <header class="flex flex-col gap-4 border-b border-border/80 pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1.5">
        <h1 class="ui-page-title text-navy">Quản lý Thương mại &amp; Doanh thu</h1>
        <p class="text-sm text-slate-600">
          Xem doanh thu tổng hợp và xử lý đơn hàng, đối soát, hoàn tiền.
        </p>
      </div>
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 active:scale-[0.97]"
        :disabled="loading"
        @click="loadAll"
      >
        <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
        <span>Làm mới</span>
      </button>
    </header>

    <UiAlert v-if="actionMessage" variant="success" :message="actionMessage" />
    <UiAlert v-if="errorMessage" variant="danger" title="Lỗi thao tác" :message="errorMessage" />

    <!-- KPI Ledger -->
    <div v-if="loading && !overview" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <UiSkeleton v-for="i in 4" :key="i" variant="card" />
    </div>

    <section v-else-if="overview" aria-label="Tóm tắt thương mại" class="grid overflow-hidden rounded-2xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-4 gap-px">
      <article class="min-w-0 bg-subtle p-5">
        <h2 class="text-sm font-semibold text-navy">Doanh thu tổng hợp</h2>
        <template v-if="revenue">
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ formatCurrencyVnd(revenue.tongQuan.doanhThu) }}</p>
          <p class="mt-1 text-xs text-muted tabular-nums">{{ revenue.tongQuan.soLuot }} lượt · Có dữ liệu lịch sử ước tính</p>
        </template>
        <p v-else class="mt-2 text-sm text-muted">{{ loading ? 'Đang tải thống kê…' : 'Chưa tải được thống kê' }}</p>
      </article>
      <article class="min-w-0 bg-surface p-5">
        <h2 class="text-sm font-semibold text-navy">Đơn đã thanh toán</h2>
        <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">{{ overview.donThanhCong }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Trung bình {{ formatCurrencyVnd(overview.giaTriDonTrungBinh) }}/đơn · {{ overview.donChuaHoanTat }} đơn chờ xử lý
        </p>
      </article>
      <article class="min-w-0 bg-surface p-5">
        <h2 class="text-sm font-semibold text-navy">Giao dịch cần đối soát</h2>
        <p class="mt-2 text-2xl font-bold text-amber-dark tabular-nums">{{ overview.giaoDichCanDoiSoat }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Thu dư chờ hoàn: {{ formatCurrencyVnd(overview.tienThuDuChoHoan) }}
        </p>
      </article>
      <article class="min-w-0 bg-surface p-5">
        <h2 class="text-sm font-semibold text-navy">Sự cố chưa xử lý</h2>
        <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ overview.suCoChuaXuLy }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Tiền hoàn đã xác nhận: {{ formatCurrencyVnd(overview.tienDaHoanXacNhan) }}
        </p>
      </article>
    </section>

    <!-- Workspace Tabs -->
    <div class="flex flex-wrap items-center gap-2 border-b border-border/80 pb-3" role="tablist">
      <button
        v-for="tab in [
          { id: 'revenue', label: 'Doanh thu & Phân tích', icon: BarChart3 },
          { id: 'revenue-sharing', label: 'Phân chia & Chính sách', icon: Coins },
          { id: 'orders', label: `Đơn hàng (${ordersData.total})`, icon: ReceiptText },
          { id: 'reconciliation', label: `Đối soát & Hoàn tiền (${reconciliationItems.length})`, icon: ShieldAlert },
          { id: 'incidents', label: `Báo cáo sự cố (${incidents.length})`, icon: AlertTriangle },
        ]"
        :key="tab.id"
        type="button"
        role="tab"
        :aria-selected="activeTab === tab.id"
        :class="[
          'inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors active:scale-[0.97]',
          activeTab === tab.id
            ? 'bg-navy text-white'
            : 'border border-border bg-surface text-slate-600 hover:border-teal/40 hover:text-navy',
        ]"
        @click="activeTab = tab.id"
      >
        <component :is="tab.icon" :size="14" aria-hidden="true" />
        <span>{{ tab.label }}</span>
      </button>
    </div>

    <!-- TAB 1: Revenue Dashboard -->
    <UiAlert v-if="activeTab === 'revenue' && revenueError" variant="danger" title="Không thể tải thống kê tổng hợp" :message="revenueError" />
    <div v-else-if="activeTab === 'revenue' && revenue" class="grid min-w-0 gap-6">
      <RevenueTrendChart
        class="min-w-0"
        title="Giá trị tổng hợp theo thời gian"
        subtitle="Các mốc có số liệu được xếp từ cũ đến mới, gồm phần lịch sử ước tính."
        :series="revenue.bieuDo"
        show-all-points
      />

      <section class="min-w-0 rounded-2xl border border-border bg-surface p-4 sm:p-6">
        <h2 class="border-b border-border pb-3 text-base font-bold text-navy">Khóa học có doanh thu cao nhất</h2>
        <p v-if="!revenue.khoaHocBanChay.length" class="py-6 text-sm text-muted">
          Chưa có dữ liệu thống kê theo khóa học.
        </p>
        <ol v-else :start="rankedCourses.offset + 1" class="divide-y divide-border/70" :class="{ 'min-h-60': rankedCourses.pages > 1 }">
          <li v-for="(c, index) in rankedCourses.items" :key="c.ma" class="flex items-start gap-3 py-3 text-sm">
            <span
              aria-hidden="true"
              class="inline-flex size-7 shrink-0 items-center justify-center rounded-md text-xs font-bold tabular-nums"
              :class="rankedCourses.offset + index === 0 ? 'bg-navy text-white' : 'bg-subtle text-navy'"
            >
              {{ rankedCourses.offset + index + 1 }}
            </span>
            <div class="min-w-0 flex-1">
              <p class="break-words font-semibold leading-snug text-navy">{{ c.ten }}</p>
              <p class="text-xs text-muted tabular-nums">{{ c.soLuot }} lượt</p>
            </div>
            <span class="shrink-0 font-bold text-navy tabular-nums">{{ formatCurrencyVnd(c.gross) }}</span>
          </li>
        </ol>
        <PaginationControls v-if="rankedCourses.pages > 1" v-model="rankedCourses.page" :total-pages="rankedCourses.pages" :total-items="rankedCourses.total" />
      </section>
    </div>

    <!-- TAB 2: Orders Table -->
    <section v-else-if="activeTab === 'orders'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <h2 class="text-base font-bold text-navy">Danh sách đơn hàng</h2>
      <div class="flex flex-wrap items-center gap-3">
        <input
          v-model="orderSearch"
          type="search"
          placeholder="Tìm theo mã đơn hàng hoặc người mua…"
          aria-label="Tìm đơn hàng"
          class="ui-input min-w-0 basis-full sm:basis-56 sm:flex-1"
          @keyup.enter="searchOrders"
        >
        <select
          v-model="orderStatusFilter"
          aria-label="Trạng thái đơn hàng"
          class="ui-input w-full sm:w-auto"
          @change="searchOrders"
        >
          <option value="">Tất cả trạng thái</option>
          <option v-for="(label, status) in orderStatusLabels" :key="status" :value="status">{{ label }}</option>
        </select>
        <button type="button" class="ui-button ui-button--outline ui-button--sm" @click="searchOrders">Tìm đơn hàng</button>
      </div>

      <UiAlert v-if="ordersError" variant="danger" title="Không thể tải đơn hàng" :message="ordersError" />
      <p v-if="ordersLoading" class="text-sm text-muted" :class="{ 'sr-only': ordersData.items.length }" role="status">Đang tải đơn hàng…</p>
      <UiEmptyState
        v-if="!ordersLoading && !ordersError && !ordersData.items.length"
        :icon="ReceiptText"
        title="Không có đơn hàng phù hợp"
        description="Thử đổi từ khóa hoặc chọn trạng thái khác."
      />
      <div v-else-if="ordersData.items.length" class="min-w-0 overflow-x-auto" :aria-busy="ordersLoading">
        <table class="w-full min-w-[42rem] table-fixed text-left text-xs sm:text-sm">
          <colgroup>
            <col class="w-[27%]"><col><col class="w-[16%]"><col class="w-[21%]"><col class="w-[20%]">
          </colgroup>
          <thead>
            <tr class="border-b border-border text-xs text-muted">
              <th class="pb-2.5 pr-4 font-semibold">Mã đơn</th>
              <th class="pb-2.5 pr-4 font-semibold">Người mua</th>
              <th class="pb-2.5 pr-4 font-semibold">Tổng tiền</th>
              <th class="pb-2.5 pr-4 font-semibold">Trạng thái</th>
              <th class="pb-2.5 font-semibold">Ngày tạo</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-border/70">
            <tr v-for="o in ordersData.items" :key="o.maDonHang" class="h-16">
              <td class="truncate pr-3 font-semibold text-navy tabular-nums" :title="o.maSoDonHang">{{ o.maSoDonHang }}</td>
              <td class="truncate pr-3 text-slate-700" :title="o.tenNguoiMua">{{ o.tenNguoiMua || `Người mua #${o.maNguoiDung}` }}</td>
              <td class="pr-3 font-bold text-navy tabular-nums">{{ formatCurrencyVnd(o.tongTien) }}</td>
              <td class="pr-3">
                <span class="font-semibold text-navy">{{ orderStatusLabels[o.trangThai] || 'Chưa xác định' }}</span>
                <span v-if="o.canDoiSoat" class="ml-1.5 rounded bg-amber/15 px-1.5 py-0.5 text-[11px] font-semibold text-amber-dark">Đối soát</span>
              </td>
              <td class="text-muted tabular-nums">{{ formatDateTime(o.ngayTao) }}</td>
            </tr>
            <tr v-for="slot in missingOrderRows" :key="`empty-${slot}`" class="h-16 border-transparent" aria-hidden="true"><td colspan="5"></td></tr>
          </tbody>
        </table>
      </div>
      <PaginationControls
        v-if="ordersData.totalPages > 1"
        :model-value="ordersData.page"
        :total-pages="ordersData.totalPages"
        :total-items="ordersData.total"
        @update:model-value="loadOrders"
      />
    </section>

    <!-- TAB 3: Reconciliation & Exception Refund Workspace -->
    <section v-else-if="activeTab === 'reconciliation'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <h2 class="text-base font-bold text-navy">Giao dịch cần đối soát</h2>
      <UiEmptyState
        v-if="!reconciliationItems.length"
        :icon="CheckCircle2"
        title="Không có giao dịch cần đối soát"
        description="Mọi giao dịch thanh toán hiện đều nhất quán và không có khoản thu dư chờ xử lý."
      />
      <ul v-else class="space-y-4" :class="{ 'h-96 overflow-y-auto': reconciliation.pages > 1 }">
        <li
          v-for="txn in reconciliation.items"
          :key="txn.maThanhToan"
          class="rounded-xl border border-border p-4 space-y-3"
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="space-y-1">
              <p class="text-sm font-bold text-navy tabular-nums">
                {{ txn.maSoDonHang }} · {{ txn.maGiaoDichNoiBo }}
              </p>
              <p class="text-xs text-slate-600">
                Cổng: <strong>{{ txn.congThanhToan?.startsWith('VNPAY') ? 'VNPAY' : 'Cổng nội bộ' }}</strong> · Số tiền đã ghi nhận: <strong class="tabular-nums">{{ formatCurrencyVnd(txn.soTienDaThuThucTe) }}</strong> · Lý do: {{ txn.lyDoDoiSoat || 'Cần kiểm tra' }}
              </p>
              <p v-if="txn.trangThaiHoanTien" class="text-xs font-semibold text-teal-dark">
                Trạng thái hoàn tiền ngoại lệ: {{ refundStatusLabels[txn.trangThaiHoanTien] || 'Chưa xác định' }}
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <button
                v-if="txn.canDoiSoat && txn.daThuTien && !txn.trangThaiHoanTien"
                type="button"
                class="ui-button ui-button--outline ui-button--sm active:scale-[0.97]"
                :disabled="busyPaymentId === txn.maThanhToan"
                @click="handleActivateEntitlement(txn)"
              >
                Khôi phục quyền học
              </button>
              <button
                v-if="txn.daThuTien && (!txn.trangThaiHoanTien || ['PENDING_REVIEW', 'VERIFIED', 'REFUND_FAILED'].includes(txn.trangThaiHoanTien))"
                type="button"
                class="ui-button ui-button--primary ui-button--sm active:scale-[0.97]"
                :disabled="busyPaymentId === txn.maThanhToan"
                @click="handleExceptionRefundStep(txn)"
              >
                <template v-if="!txn.trangThaiHoanTien">Tạo hoàn tiền ngoại lệ</template>
                <template v-else-if="txn.trangThaiHoanTien === 'PENDING_REVIEW'">Xác minh hoàn tiền</template>
                <template v-else>Thực thi hoàn tiền</template>
              </button>
            </div>
          </div>
        </li>
      </ul>
      <PaginationControls v-if="reconciliation.pages > 1" v-model="reconciliation.page" :total-pages="reconciliation.pages" :total-items="reconciliation.total" />
    </section>

    <!-- TAB 4: User Payment Incidents -->
    <section v-else-if="activeTab === 'incidents'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <h2 class="text-base font-bold text-navy">Báo cáo sự cố thanh toán</h2>
      <UiEmptyState
        v-if="!incidents.length"
        :icon="AlertTriangle"
        title="Chưa có báo cáo sự cố thanh toán nào"
        description="Khi người học gửi báo cáo sự cố từ Chi tiết đơn hàng, hồ sơ sẽ xuất hiện tại đây."
      />
      <ul v-else class="divide-y divide-border/70" :class="{ 'h-96 overflow-y-auto': incidentPage.pages > 1 }">
        <li v-for="inc in incidentPage.items" :key="inc.maSuCo" class="space-y-1 break-words py-3.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p class="text-sm font-bold text-navy tabular-nums">{{ inc.maSuCo }} · {{ inc.maSoDonHang }}</p>
            <span class="rounded-full bg-amber/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-dark">
              {{ incidentLabels[inc.loaiSuCo] || 'Sự cố thanh toán' }} · {{ incidentStatusLabels[inc.trangThai] || 'Chưa xác định' }}
            </span>
          </div>
          <p class="text-sm text-slate-700">{{ inc.moTa }}</p>
          <p class="text-xs text-muted tabular-nums">{{ inc.tenNguoiBaoCao || 'Người dùng báo cáo' }} · {{ formatDateTime(inc.ngayBaoCao) }}</p>
        </li>
      </ul>
      <PaginationControls v-if="incidentPage.pages > 1" v-model="incidentPage.page" :total-pages="incidentPage.pages" :total-items="incidentPage.total" />
    </section>

    <!-- TAB 5: GĐ7.5B Revenue Sharing Policies & 3-Party Reconciliation -->
    <div v-else-if="activeTab === 'revenue-sharing'" class="space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-surface p-4">
        <div class="space-y-0.5">
          <p class="text-sm font-bold text-navy">Đối soát phân chia doanh thu 3 bên</p>
          <p class="text-xs text-slate-600">
            Theo dõi cơ cấu phân chia doanh thu giữa Nhà phát triển khóa học, Chuyên gia kiểm duyệt và nền tảng EduSuggest-UTE. Không áp dụng hồi tố cho giao dịch trước khi chính sách có hiệu lực.
          </p>
        </div>
      </div>

      <section v-if="revRecon" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Nhà phát triển khóa học (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">
            {{ formatCurrencyVnd(revRecon.phanNhaPhatTrienThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Đơn sau M4: {{ revRecon.soDonSauM4 }} · Trước M4: {{ revRecon.soDonTruocM4 }}
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Chuyên gia kiểm duyệt (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ formatCurrencyVnd(revRecon.phanChuyenGiaThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ revRecon.hoaHongTheoChuyenGia?.length || 0 }} chuyên gia phát sinh hoa hồng
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Nền tảng EduSuggest-UTE (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ formatCurrencyVnd(revRecon.phanNenTangThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Điều chỉnh hoàn tiền: {{ formatCurrencyVnd(revRecon.tongDieuChinhHoanTien) }}
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Chênh lệch đối soát (sau M4)</p>
          <p
            :class="[
              'mt-2 text-2xl font-bold tabular-nums',
              Number(revRecon.chenhLechDoiSoat) === 0 ? 'text-teal-dark' : 'text-amber-dark',
            ]"
          >
            {{ formatCurrencyVnd(revRecon.chenhLechDoiSoat) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Đơn đã thanh toán sau khi áp dụng chính sách: {{ formatCurrencyVnd(revRecon.tongDoanhThuSauM4) }}
          </p>
        </article>
      </section>

      <div class="grid gap-6 lg:grid-cols-12">
        <!-- Policy Management -->
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-7">
          <h2 class="font-display text-base font-bold text-navy">
            Phiên bản chính sách hoa hồng ({{ policies.length }})
          </h2>
          <div class="overflow-x-auto" :class="{ 'h-72 overflow-y-auto': policyPage.pages > 1 }">
            <table class="w-full min-w-[30rem] table-fixed text-left text-xs">
              <thead>
                <tr class="border-b border-border text-muted">
                  <th class="pb-2 pr-3 font-semibold">Phiên bản</th>
                  <th class="pb-2 pr-3 font-semibold" title="Nhà phát triển khóa học, chuyên gia và nền tảng">Tỷ lệ ba bên</th>
                  <th class="pb-2 pr-3 font-semibold">Ngày hiệu lực</th>
                  <th class="pb-2 pr-3 font-semibold">Trạng thái</th>
                  <th class="pb-2 font-semibold">Thao tác</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-border/70">
                <tr v-for="pol in policyPage.items" :key="pol.maChinhSach">
                  <td class="py-2.5 pr-3 font-bold text-navy tabular-nums">v{{ pol.phienBan }}</td>
                  <td class="py-2.5 pr-3 tabular-nums text-navy">
                    {{ pol.tyLeNhaPhatTrien }}% / {{ pol.tyLeChuyenGia }}% / {{ pol.tyLeNenTang }}%
                  </td>
                  <td class="py-2.5 pr-3 tabular-nums text-slate-600">{{ formatDateTime(pol.ngayHieuLuc) }}</td>
                  <td class="py-2.5 pr-3">
                    <span
                      :class="[
                        'inline-flex rounded-full px-2 py-0.5 text-[11px] font-semibold',
                        pol.trangThai === 'ACTIVE'
                          ? 'bg-teal/10 text-teal-dark'
                          : pol.trangThai === 'DRAFT'
                            ? 'bg-amber/15 text-amber-dark'
                            : 'bg-subtle text-muted',
                      ]"
                    >
                      {{ policyStatusLabels[pol.trangThai] || 'Chưa xác định' }}
                    </span>
                  </td>
                  <td class="py-2.5">
                    <button
                      v-if="pol.coTheKichHoat"
                      type="button"
                      class="ui-button ui-button--outline ui-button--sm"
                      :disabled="policyActivatingId === pol.maChinhSach"
                      @click="handleActivatePolicy(pol.maChinhSach)"
                    >
                      Kích hoạt
                    </button>
                    <span v-else class="text-muted tabular-nums">{{ pol.soButToanDaApDung }} bút toán</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <PaginationControls v-if="policyPage.pages > 1" v-model="policyPage.page" :total-pages="policyPage.pages" :total-items="policyPage.total" />
        </section>

        <!-- Create Future Policy Form -->
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-5">
          <h2 class="font-display text-base font-bold text-navy">Tạo chính sách mới (tương lai)</h2>
          <form class="space-y-3" @submit.prevent="handleCreatePolicy">
            <div class="grid grid-cols-3 gap-2">
              <div>
                <label class="block text-[11px] font-semibold text-muted">Nhà phát triển (%)</label>
                <input
                  v-model.number="policyForm.tyLeNhaPhatTrien"
                  type="number"
                  step="0.5"
                  min="0"
                  max="100"
                  class="mt-1 w-full rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs tabular-nums"
                />
              </div>
              <div>
                <label class="block text-[11px] font-semibold text-muted">Chuyên gia (%)</label>
                <input
                  v-model.number="policyForm.tyLeChuyenGia"
                  type="number"
                  step="0.5"
                  min="0"
                  max="100"
                  class="mt-1 w-full rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs tabular-nums"
                />
              </div>
              <div>
                <label class="block text-[11px] font-semibold text-muted">Nền tảng (%)</label>
                <input
                  v-model.number="policyForm.tyLeNenTang"
                  type="number"
                  step="0.5"
                  min="0"
                  max="100"
                  class="mt-1 w-full rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs tabular-nums"
                />
              </div>
            </div>
            <p
              :class="[
                'text-xs font-semibold tabular-nums',
                Math.abs(policySum - 100) < 0.001 ? 'text-teal-dark' : 'text-amber-dark',
              ]"
            >
              Tổng tỷ lệ: {{ policySum }}% (bắt buộc = 100%)
            </p>
            <div>
              <label class="block text-[11px] font-semibold text-muted">Thời điểm bắt đầu hiệu lực</label>
              <input
                v-model="policyForm.ngayHieuLuc"
                type="datetime-local"
                class="mt-1 w-full rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label class="block text-[11px] font-semibold text-muted">Ghi chú chính sách</label>
              <input
                v-model="policyForm.ghiChu"
                type="text"
                placeholder="Ví dụ: Điều chỉnh tỷ lệ quý tới..."
                class="mt-1 w-full rounded-lg border border-border bg-background px-2.5 py-1.5 text-xs"
              />
            </div>
            <label class="flex items-center gap-2 text-xs text-slate-700">
              <input v-model="policyForm.kichHoatNgay" type="checkbox" class="rounded border-border" />
              <span>Kích hoạt ngay (chỉ áp dụng cho giao dịch tương lai)</span>
            </label>
            <button
              type="submit"
              class="ui-button ui-button--primary ui-button--sm w-full"
              :disabled="policySubmitting || Math.abs(policySum - 100) > 0.001"
            >
              {{ policySubmitting ? 'Đang lưu...' : 'Tạo phiên bản chính sách' }}
            </button>
          </form>
        </section>
      </div>

      <!-- Per-Expert Commission Breakdown & NO_ELIGIBLE_EXPERT Courses -->
      <div v-if="revRecon" class="grid gap-6 lg:grid-cols-12">
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-6">
          <h2 class="font-display text-base font-bold text-navy">
            Hoa hồng theo chuyên gia ({{ revRecon.hoaHongTheoChuyenGia?.length || 0 }})
          </h2>
          <p v-if="!revRecon.hoaHongTheoChuyenGia?.length" class="py-4 text-sm text-muted">
            Chưa có chuyên gia nào phát sinh hoa hồng.
          </p>
          <div v-else class="overflow-x-auto" :class="{ 'h-72 overflow-y-auto': expertPage.pages > 1 }">
            <table class="w-full min-w-[22rem] table-fixed text-left text-xs">
              <thead>
                <tr class="border-b border-border text-muted">
                  <th class="pb-2 pr-3 font-semibold">Chuyên gia</th>
                  <th class="pb-2 pr-3 font-semibold">Khóa / Lượt</th>
                  <th class="pb-2 font-semibold text-right">Hoa hồng thuần</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-border/70">
                <tr v-for="exp in expertPage.items" :key="exp.maNguoiDung">
                  <td class="py-2.5 pr-3">
                    <p class="font-semibold text-navy">{{ exp.hoTen }}</p>
                    <p class="break-all text-[11px] text-muted">{{ exp.email }}</p>
                  </td>
                  <td class="py-2.5 pr-3 tabular-nums text-slate-700">
                    {{ exp.soKhoaHoc }} khóa · {{ exp.soLuotBan }} lượt
                  </td>
                  <td class="py-2.5 text-right font-bold text-teal-dark tabular-nums">
                    {{ formatCurrencyVnd(exp.hoaHongThuan) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <PaginationControls v-if="expertPage.pages > 1" v-model="expertPage.page" :total-pages="expertPage.pages" :total-items="expertPage.total" />
        </section>

        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-6">
          <h2 class="font-display text-base font-bold text-navy">
            Khóa chưa có chuyên gia đủ điều kiện ({{ revRecon.khoaHocKhongCoChuyenGia?.length || 0 }})
          </h2>
          <p v-if="!revRecon.khoaHocKhongCoChuyenGia?.length" class="py-4 text-sm text-muted">
            Không có giao dịch nào thiếu căn cứ chuyên gia hưởng hoa hồng trên môi trường này.
          </p>
          <ul v-else class="divide-y divide-border/70" :class="{ 'h-72 overflow-y-auto': unmatchedCourses.pages > 1 }">
            <li v-for="nc in unmatchedCourses.items" :key="nc.maKhoaHoc" class="py-3 text-xs space-y-1">
              <div class="flex items-start justify-between gap-2">
                <p class="min-w-0 break-words font-semibold text-navy">{{ nc.tieuDeKhoaHoc }}</p>
                <span class="shrink-0 font-bold text-navy tabular-nums">{{ formatCurrencyVnd(nc.tongDoanhThuCoSo) }}</span>
              </div>
              <p class="text-slate-600">{{ nc.lyDo }}</p>
            </li>
          </ul>
          <PaginationControls v-if="unmatchedCourses.pages > 1" v-model="unmatchedCourses.page" :total-pages="unmatchedCourses.pages" :total-items="unmatchedCourses.total" />
        </section>
      </div>
    </div>
  </div>
</template>
