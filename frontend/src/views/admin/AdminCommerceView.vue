<script setup>
import { computed, onMounted, ref } from 'vue'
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
  fetchAdminRevenueDashboard,
  formatCurrencyVnd,
  formatVnd,
  generateIdempotencyKey,
} from '@/service/commerceApiService'
import {
  activateAdminRevenuePolicy,
  createAdminRevenuePolicy,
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
const ordersData = ref({ items: [], total: 0, page: 1, totalPages: 0 })
const orderStatusFilter = ref('')
const orderSearch = ref('')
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

const policySum = computed(
  () =>
    Number(policyForm.value.tyLeNhaPhatTrien || 0) +
    Number(policyForm.value.tyLeChuyenGia || 0) +
    Number(policyForm.value.tyLeNenTang || 0),
)

const maxDailyRevenue = computed(() => {
  const list = revenue.value?.chuoiDoanhThuTheoNgay || []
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

async function loadAll() {
  loading.value = true
  errorMessage.value = ''
  try {
    const [ov, rev, ords, rec, inc, pols, rRec] = await Promise.all([
      fetchAdminCommerceOverview(),
      fetchAdminRevenueDashboard(),
      fetchAdminOrders({ page: 1, pageSize: 20, trangThai: orderStatusFilter.value, q: orderSearch.value }),
      fetchAdminReconciliationQueue(),
      fetchAdminIncidents(),
      fetchAdminRevenuePolicies(),
      fetchAdminRevenueReconciliation({ env: revenueEnv.value }),
    ])
    overview.value = ov
    revenue.value = rev
    ordersData.value = ords
    reconciliationItems.value = rec || []
    incidents.value = inc || []
    policies.value = Array.isArray(pols) ? pols : []
    revRecon.value = rRec
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải dữ liệu thương mại ADMIN.')
  } finally {
    loading.value = false
  }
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
      actionMessage.value = `Đã tạo yêu cầu hoàn tiền ngoại lệ (PENDING_REVIEW) cho giao dịch ${txn.maGiaoDichNoiBo}.`
    } else if (txn.trangThaiHoanTien === 'PENDING_REVIEW') {
      await adminVerifyExceptionRefund(txn.maThanhToan, 'ADMIN đã xác minh bằng chứng thu tiền từ cổng thanh toán.')
      actionMessage.value = `Đã xác minh hoàn tiền (VERIFIED) cho giao dịch ${txn.maGiaoDichNoiBo}.`
    } else if (['VERIFIED', 'REFUND_FAILED'].includes(txn.trangThaiHoanTien)) {
      const res = await adminExecuteExceptionRefund(txn.maThanhToan, 'REFUNDED')
      actionMessage.value = `Hoàn tiền ${res.refundId} hoàn tất với trạng thái ${res.trangThai}.`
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
    actionMessage.value = `Đã tạo chính sách hoa hồng phiên bản v${created.phienBan} (${created.trangThai}).`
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
          Theo dõi doanh thu hợp lệ, đơn hàng, đối soát thanh toán bất thường và xử lý hoàn tiền ngoại lệ.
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

    <section v-else-if="overview" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <article class="rounded-2xl border border-border bg-surface p-5">
        <div class="flex items-center justify-between gap-2">
          <p class="text-xs font-semibold text-muted">Doanh thu ròng mô phỏng (Sandbox)</p>
          <span class="rounded-full bg-amber/15 px-2 py-0.5 text-[10px] font-bold text-amber-dark">SANDBOX</span>
        </div>
        <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ formatCurrencyVnd(overview.doanhThuThuanSandbox ?? overview.doanhThuThuanHopLe) }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Ghi nhận: {{ formatCurrencyVnd(overview.doanhThuSandbox ?? overview.doanhThuGhiNhan) }} · Hoàn: {{ formatCurrencyVnd(overview.hoanTienSandbox ?? overview.hoanTienSuCo) }}
        </p>
        <p class="mt-1 text-[11px] font-medium text-teal-dark tabular-nums">
          Doanh thu thực (Live): {{ formatCurrencyVnd(overview.doanhThuThuanLive ?? 0) }}
        </p>
      </article>
      <article class="rounded-2xl border border-border bg-surface p-5">
        <p class="text-xs font-semibold text-muted">Đơn hàng thành công</p>
        <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">{{ overview.donThanhCong }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Giá trị TB/đơn: {{ formatCurrencyVnd(overview.giaTriDonTrungBinh) }} · Chờ xử lý: {{ overview.donChuaHoanTat }}
        </p>
      </article>
      <article class="rounded-2xl border border-border bg-surface p-5">
        <p class="text-xs font-semibold text-muted">Đối soát &amp; Tiền thu dư</p>
        <p class="mt-2 text-2xl font-bold text-amber-dark tabular-nums">{{ overview.giaoDichCanDoiSoat }}</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Thu dư chờ hoàn: {{ formatCurrencyVnd(overview.tienThuDuChoHoan) }}
        </p>
      </article>
      <article class="rounded-2xl border border-border bg-surface p-5">
        <p class="text-xs font-semibold text-muted">Sự cố &amp; Hoàn tiền ngoại lệ</p>
        <p class="mt-2 text-2xl font-bold text-navy tabular-nums">{{ overview.suCoChuaXuLy }} sự cố</p>
        <p class="mt-1 text-xs text-slate-600 tabular-nums">
          Đã hoàn xác nhận: {{ formatCurrencyVnd(overview.tienDaHoanXacNhan) }}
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
    <div v-if="activeTab === 'revenue' && revenue" class="grid gap-6 lg:grid-cols-12">
      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-7">
        <h2 class="font-display text-base font-bold text-navy">Doanh thu thuần theo ngày</h2>
        <p class="text-xs text-muted">{{ revenue.ghiChuChinhSach }}</p>
        <div v-if="!revenue.chuoiDoanhThuTheoNgay.length" class="py-6 text-sm text-muted">
          Chưa có giao dịch thanh toán thành công nào để vẽ biểu đồ.
        </div>
        <ul v-else class="space-y-3">
          <li v-for="pt in revenue.chuoiDoanhThuTheoNgay" :key="pt.ngay" class="space-y-1">
            <div class="flex items-center justify-between text-xs">
              <span class="font-medium text-navy tabular-nums">{{ pt.ngay }}</span>
              <span class="font-semibold text-navy tabular-nums">
                {{ formatVnd(pt.doanhThuThuan) }} ({{ pt.soDonThanhCong }} đơn)
              </span>
            </div>
            <div class="h-2 w-full overflow-hidden rounded-full bg-subtle">
              <div
                class="h-full rounded-full bg-teal"
                :style="{ width: `${Math.max(4, Math.round((Number(pt.doanhThuThuan) / maxDailyRevenue) * 100))}%` }"
              />
            </div>
          </li>
        </ul>
      </section>

      <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-5">
        <h2 class="font-display text-base font-bold text-navy">Top khóa học bán chạy</h2>
        <p v-if="!revenue.topKhoaHoc.length" class="py-6 text-sm text-muted">
          Chưa có khóa học nào phát sinh doanh thu.
        </p>
        <ul v-else class="divide-y divide-border/70">
          <li v-for="c in revenue.topKhoaHoc" :key="c.maKhoaHoc" class="flex items-center justify-between gap-3 py-3 text-sm">
            <div class="min-w-0">
              <p class="truncate font-semibold text-navy">{{ c.tieuDe }}</p>
              <p class="text-xs text-muted tabular-nums">{{ c.soLuotBan }} lượt bán</p>
            </div>
            <span class="shrink-0 font-bold text-navy tabular-nums">{{ formatVnd(c.doanhThuThuan) }}</span>
          </li>
        </ul>
      </section>
    </div>

    <!-- TAB 2: Orders Table -->
    <section v-else-if="activeTab === 'orders'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <div class="flex flex-wrap items-center gap-3">
        <input
          v-model="orderSearch"
          type="search"
          placeholder="Tìm theo mã đơn hàng hoặc người mua…"
          class="h-9 min-w-[220px] flex-1 rounded-lg border border-border bg-subtle/60 px-3 text-sm text-navy outline-none focus:border-teal focus:bg-surface"
          @keyup.enter="loadAll"
        >
        <select
          v-model="orderStatusFilter"
          class="h-9 rounded-lg border border-border bg-surface px-3 text-xs font-semibold text-navy outline-none"
          @change="loadAll"
        >
          <option value="">Tất cả trạng thái</option>
          <option value="PAID">PAID</option>
          <option value="PENDING">Chờ xử lý</option>
          <option value="FAILED">Không thành công</option>
          <option value="CANCELLED">Đã hủy</option>
          <option value="EXPIRED">EXPIRED</option>
          <option value="REFUNDED">REFUNDED</option>
        </select>
      </div>

      <UiEmptyState
        v-if="!ordersData.items.length"
        :icon="ReceiptText"
        title="Không có đơn hàng phù hợp"
        description="Các đơn hàng phát sinh trên Marketplace sẽ hiển thị tại đây."
      />
      <div v-else class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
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
            <tr v-for="o in ordersData.items" :key="o.maDonHang">
              <td class="py-3 pr-4 font-semibold text-navy tabular-nums">{{ o.maSoDonHang }}</td>
              <td class="py-3 pr-4 text-slate-700">{{ o.tenNguoiMua || `User #${o.maNguoiDung}` }}</td>
              <td class="py-3 pr-4 font-bold text-navy tabular-nums">{{ formatVnd(o.tongTien) }}</td>
              <td class="py-3 pr-4">
                <span class="font-semibold text-navy">{{ o.trangThai }}</span>
                <span v-if="o.canDoiSoat" class="ml-1.5 rounded bg-amber/15 px-1.5 py-0.5 text-[11px] font-semibold text-amber-dark">Đối soát</span>
              </td>
              <td class="py-3 text-muted tabular-nums">{{ formatDateTime(o.ngayTao) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- TAB 3: Reconciliation & Exception Refund Workspace -->
    <section v-else-if="activeTab === 'reconciliation'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <UiEmptyState
        v-if="!reconciliationItems.length"
        :icon="CheckCircle2"
        title="Không có giao dịch cần đối soát"
        description="Mọi giao dịch thanh toán hiện đều nhất quán và không có khoản thu dư chờ xử lý."
      />
      <ul v-else class="space-y-4">
        <li
          v-for="txn in reconciliationItems"
          :key="txn.maThanhToan"
          class="rounded-xl border border-border p-4 space-y-3"
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div class="space-y-1">
              <p class="text-sm font-bold text-navy tabular-nums">
                {{ txn.maSoDonHang }} · {{ txn.maGiaoDichNoiBo }}
              </p>
              <p class="text-xs text-slate-600">
                Cổng: <strong>{{ txn.congThanhToan }}</strong> · Thu thực tế: <strong class="tabular-nums">{{ formatVnd(txn.soTienDaThuThucTe) }}</strong> · Lý do: {{ txn.lyDoDoiSoat || 'Cần kiểm tra' }}
              </p>
              <p v-if="txn.trangThaiHoanTien" class="text-xs font-semibold text-teal-dark">
                Trạng thái hoàn tiền ngoại lệ: {{ txn.trangThaiHoanTien }}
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
                v-if="txn.daThuTien && txn.trangThaiHoanTien !== 'REFUNDED' && txn.trangThaiHoanTien !== 'UNKNOWN'"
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
    </section>

    <!-- TAB 4: User Payment Incidents -->
    <section v-else-if="activeTab === 'incidents'" class="rounded-2xl border border-border bg-surface p-6 space-y-4">
      <UiEmptyState
        v-if="!incidents.length"
        :icon="AlertTriangle"
        title="Chưa có báo cáo sự cố thanh toán nào"
        description="Khi người học gửi báo cáo sự cố từ Chi tiết đơn hàng, hồ sơ sẽ xuất hiện tại đây."
      />
      <ul v-else class="divide-y divide-border/70">
        <li v-for="inc in incidents" :key="inc.maSuCo" class="py-3.5 space-y-1">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <p class="text-sm font-bold text-navy tabular-nums">{{ inc.maSuCo }} · {{ inc.maSoDonHang }}</p>
            <span class="rounded-full bg-amber/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-dark">
              {{ inc.loaiSuCo }} · {{ inc.trangThai }}
            </span>
          </div>
          <p class="text-sm text-slate-700">{{ inc.moTa }}</p>
          <p class="text-xs text-muted tabular-nums">Người báo cáo #{{ inc.maNguoiBaoCao }} · {{ formatDateTime(inc.ngayBaoCao) }}</p>
        </li>
      </ul>
    </section>

    <!-- TAB 5: GĐ7.5B Revenue Sharing Policies & 3-Party Reconciliation -->
    <div v-else-if="activeTab === 'revenue-sharing'" class="space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-surface p-4">
        <div class="space-y-0.5">
          <p class="text-sm font-bold text-navy">Đối soát phân chia doanh thu 3 bên</p>
          <p class="text-xs text-slate-600">
            Tách biệt hoàn toàn dữ liệu thử nghiệm VNPAY Sandbox và giao dịch thực LIVE. Không hồi tố giao dịch trước M4.
          </p>
        </div>
        <div class="inline-flex rounded-xl border border-border bg-subtle/70 p-1">
          <button
            type="button"
            :class="[
              'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
              revenueEnv === 'SANDBOX' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy',
            ]"
            @click="switchRevenueEnv('SANDBOX')"
          >
            Thử nghiệm (SANDBOX)
          </button>
          <button
            type="button"
            :class="[
              'rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors',
              revenueEnv === 'LIVE' ? 'bg-teal-dark text-white' : 'text-slate-600 hover:text-navy',
            ]"
            @click="switchRevenueEnv('LIVE')"
          >
            Giao dịch thực (LIVE)
          </button>
        </div>
      </div>

      <section v-if="revRecon" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Nhà phát triển khóa học (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">
            {{ formatVnd(revRecon.phanNhaPhatTrienThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Đơn sau M4: {{ revRecon.soDonSauM4 }} · Trước M4: {{ revRecon.soDonTruocM4 }}
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Chuyên gia kiểm duyệt (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ formatVnd(revRecon.phanChuyenGiaThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            {{ revRecon.hoaHongTheoChuyenGia?.length || 0 }} chuyên gia phát sinh hoa hồng
          </p>
        </article>
        <article class="rounded-2xl border border-border bg-surface p-5">
          <p class="text-xs font-semibold text-muted">Nền tảng EduSuggest-UTE (thuần)</p>
          <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
            {{ formatVnd(revRecon.phanNenTangThuan) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Điều chỉnh hoàn tiền: {{ formatVnd(revRecon.tongDieuChinhHoanTien) }}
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
            {{ formatVnd(revRecon.chenhLechDoiSoat) }}
          </p>
          <p class="mt-1 text-xs text-slate-600 tabular-nums">
            Đơn PAID sau M4: {{ formatVnd(revRecon.tongDoanhThuSauM4) }}
          </p>
        </article>
      </section>

      <div class="grid gap-6 lg:grid-cols-12">
        <!-- Policy Management -->
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-7">
          <h2 class="font-display text-base font-bold text-navy">
            Phiên bản chính sách hoa hồng ({{ policies.length }})
          </h2>
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead>
                <tr class="border-b border-border text-muted">
                  <th class="pb-2 pr-3 font-semibold">Phiên bản</th>
                  <th class="pb-2 pr-3 font-semibold">NPH / CG / Nền tảng</th>
                  <th class="pb-2 pr-3 font-semibold">Ngày hiệu lực</th>
                  <th class="pb-2 pr-3 font-semibold">Trạng thái</th>
                  <th class="pb-2 font-semibold">Thao tác</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-border/70">
                <tr v-for="pol in policies" :key="pol.maChinhSach">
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
                      {{ pol.trangThai }}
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
            Chưa có chuyên gia nào phát sinh hoa hồng trên môi trường này.
          </p>
          <div v-else class="overflow-x-auto">
            <table class="w-full text-left text-xs">
              <thead>
                <tr class="border-b border-border text-muted">
                  <th class="pb-2 pr-3 font-semibold">Chuyên gia</th>
                  <th class="pb-2 pr-3 font-semibold">Khóa / Lượt</th>
                  <th class="pb-2 font-semibold text-right">Hoa hồng thuần</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-border/70">
                <tr v-for="exp in revRecon.hoaHongTheoChuyenGia" :key="exp.maNguoiDung">
                  <td class="py-2.5 pr-3">
                    <p class="font-semibold text-navy">{{ exp.hoTen }}</p>
                    <p class="text-[11px] text-muted">{{ exp.email }}</p>
                  </td>
                  <td class="py-2.5 pr-3 tabular-nums text-slate-700">
                    {{ exp.soKhoaHoc }} khóa · {{ exp.soLuotBan }} lượt
                  </td>
                  <td class="py-2.5 text-right font-bold text-teal-dark tabular-nums">
                    {{ formatVnd(exp.hoaHongThuan) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4 lg:col-span-6">
          <h2 class="font-display text-base font-bold text-navy">
            Khóa chưa có chuyên gia đủ điều kiện ({{ revRecon.khoaHocKhongCoChuyenGia?.length || 0 }})
          </h2>
          <p v-if="!revRecon.khoaHocKhongCoChuyenGia?.length" class="py-4 text-sm text-muted">
            Không có giao dịch nào thiếu căn cứ chuyên gia hưởng hoa hồng trên môi trường này.
          </p>
          <ul v-else class="divide-y divide-border/70">
            <li v-for="nc in revRecon.khoaHocKhongCoChuyenGia" :key="nc.maKhoaHoc" class="py-3 text-xs space-y-1">
              <div class="flex items-center justify-between gap-2">
                <p class="font-semibold text-navy">#{{ nc.maKhoaHoc }} · {{ nc.tieuDeKhoaHoc }}</p>
                <span class="font-bold text-navy tabular-nums">{{ formatVnd(nc.tongDoanhThuCoSo) }}</span>
              </div>
              <p class="text-slate-600">{{ nc.lyDo }}</p>
            </li>
          </ul>
        </section>
      </div>
    </div>
  </div>
</template>
