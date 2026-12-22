<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Ban,
  BookOpen,
  CheckCircle2,
  Clock3,
  Compass,
  PlayCircle,
  ReceiptText,
  RefreshCw,
  ShieldCheck,
  ShoppingCart,
  XCircle,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { resolveMediaUrl } from '@/service/api'
import {
  commerceErrorMessage,
  fetchOrderDetail,
  formatVnd,
  generateIdempotencyKey,
  initiatePayment,
  verifyOrderPayment,
  verifyVnpayReturn,
} from '@/service/commerceApiService'
import { fetchMyEnrollments } from '@/service/userApiService'
import {
  clearCheckoutReturnContext,
  commerceState,
  resolveSafeCheckoutReturnRoute,
  saveCheckoutReturnContext,
  syncLearnerCommerceState,
} from '@/service/commerceState'

const ALLOWED_VNPAY_PREFIXES = [
  'https://sandbox.vnpayment.vn/',
  'https://sandbox.vnpaytest.vn/',
]

const route = useRoute()
const router = useRouter()

const resolvedOrderId = ref(null)
const vnpayReturnNotice = ref('')
const vnpayCancelledByUser = ref(route.query.cancelled === '1')
const hasVnpayReturnParams = computed(() => Boolean(route.query.vnp_TxnRef || route.query.vnp_txn_ref))
const orderId = computed(() => {
  if (resolvedOrderId.value) return resolvedOrderId.value
  const n = Number(route.query.orderId)
  return Number.isInteger(n) && n > 0 ? n : null
})

const order = ref(null)
const enrollmentsMap = ref(new Map())
const loading = ref(true)
const errorMessage = ref('')
const retrying = ref(false)
const pollAttempts = ref(0)
const MAX_POLL_ATTEMPTS = 8
let pollTimer = null

const latestPayment = computed(() => order.value?.thanhToans?.[0] || null)
const needsReconciliation = computed(() => Boolean(latestPayment.value?.canDoiSoat))
const purchasedItems = computed(() => order.value?.items || [])
const isSingleCourseOrder = computed(() => purchasedItems.value.length === 1)

// Effective visual state: distinguishes authoritative PAID, entitlement finalizing, CANCELLED, FAILED, EXPIRED, PENDING
const effectiveStatus = computed(() => {
  if (!order.value) return 'UNKNOWN'
  const st = String(order.value.trangThai || '').toUpperCase()
  if (st === 'PAID') {
    if (needsReconciliation.value) return 'FINALIZING_ACCESS'
    return 'PAID'
  }
  if (st === 'CANCELLED') return 'CANCELLED'
  if (st === 'EXPIRED') return 'EXPIRED'
  if (st === 'FAILED') return 'FAILED'
  // If latest payment attempt was explicitly cancelled by user at VNPAY (response code 24) while order is still PENDING
  if (
    st === 'PENDING' &&
    (vnpayCancelledByUser.value ||
      String(latestPayment.value?.trangThai || '').toUpperCase() === 'CANCELLED' ||
      String(latestPayment.value?.maPhanHoiCong || '') === '24')
  ) {
    return 'CANCELLED'
  }
  return 'PENDING'
})

const isTerminal = computed(() =>
  ['PAID', 'CANCELLED', 'EXPIRED', 'REFUNDED', 'FAILED'].includes(effectiveStatus.value),
)

const canRetryPayment = computed(() => {
  if (!order.value || (!commerceState.mockPaymentEnabled && !commerceState.vnpaySandboxEnabled)) return false
  if (!['PENDING', 'FAILED'].includes(order.value.trangThai)) return false
  if (needsReconciliation.value) return false
  const expiry = new Date(order.value.hanThanhToan)
  return !Number.isNaN(expiry.getTime()) && expiry.getTime() > Date.now()
})

const returnDestination = computed(() => resolveSafeCheckoutReturnRoute(order.value))

const paymentMethodLabel = computed(() => {
  const gw = String(latestPayment.value?.congThanhToan || '')
  if (gw === 'VNPAY_SANDBOX' || gw === 'VNPAY_LIVE') return 'VNPAY'
  if (gw === 'MOCK_SANDBOX') return 'Thanh toán thử nghiệm'
  return 'VNPAY'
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
      hour12: false,
    })
  } catch {
    return iso
  }
}

function getCourseProgress(courseId) {
  const enr = enrollmentsMap.value.get(Number(courseId))
  return Number(enr?.tienDo || 0)
}

function hasCourseAccess(courseId) {
  return enrollmentsMap.value.has(Number(courseId)) || effectiveStatus.value === 'PAID'
}

function stopPolling() {
  if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
}

async function refreshUserEnrollments() {
  try {
    const list = await fetchMyEnrollments()
    const map = new Map()
    for (const item of Array.isArray(list) ? list : []) {
      const cid = Number(item.maKhoaHoc ?? item.khoaHoc?.maKhoaHoc)
      if (cid) map.set(cid, item)
    }
    enrollmentsMap.value = map
  } catch {
    // Non-blocking
  }
}

async function fetchStatusFromServer({ isPoll = false, forceVerify = false } = {}) {
  let verifiedVnpayReturn = false
  if (!isPoll && hasVnpayReturnParams.value && !resolvedOrderId.value) {
    loading.value = true
    errorMessage.value = ''
    vnpayReturnNotice.value = ''
    const respCode = String(route.query.vnp_ResponseCode || route.query.vnp_response_code || '')
    if (respCode === '24') {
      vnpayCancelledByUser.value = true
    }
    try {
      const verify = await verifyVnpayReturn(route.query)
      if (!verify.signatureValid) {
        errorMessage.value = verify.thongDiep || 'Không thể xác thực dữ liệu trả về từ cổng thanh toán VNPAY.'
        loading.value = false
        return
      }
      verifiedVnpayReturn = true
      if (verify.maDonHang) {
        resolvedOrderId.value = Number(verify.maDonHang)
      }
      vnpayReturnNotice.value = verify.thongDiep || ''
    } catch (error) {
      errorMessage.value = commerceErrorMessage(error, 'Không thể xác minh kết quả thanh toán từ VNPAY.')
      loading.value = false
      return
    }
  }

  if (!orderId.value) {
    errorMessage.value = 'Không tìm thấy mã đơn hàng để kiểm tra trạng thái thanh toán.'
    loading.value = false
    return
  }

  if (!isPoll) loading.value = true
  errorMessage.value = ''

  try {
    let data = await fetchOrderDetail(orderId.value)
    // When order is still PENDING (e.g. localhost IPN unreachable), trigger server-to-server VNPay QueryDR
    if (
      data.trangThai === 'PENDING' &&
      !vnpayCancelledByUser.value &&
      (verifiedVnpayReturn || forceVerify || (!isPoll && pollAttempts.value === 0))
    ) {
      try {
        data = await verifyOrderPayment(orderId.value)
      } catch {
        // Non-blocking fallback to current authoritative DB state
      }
    }
    order.value = data

    if (data.trangThai === 'PAID') {
      stopPolling()
      clearCheckoutReturnContext()
      await Promise.allSettled([
        syncLearnerCommerceState({ force: true }),
        refreshUserEnrollments(),
      ])
      return
    }

    if (effectiveStatus.value === 'PENDING' && pollAttempts.value < MAX_POLL_ATTEMPTS) {
      pollAttempts.value += 1
      pollTimer = setTimeout(() => fetchStatusFromServer({ isPoll: true }), 2500)
    } else {
      stopPolling()
    }
  } catch (error) {
    stopPolling()
    errorMessage.value = commerceErrorMessage(error, 'Không thể kiểm tra trạng thái đơn hàng từ hệ thống.')
  } finally {
    loading.value = false
  }
}

async function handleManualRetry() {
  if (!order.value || retrying.value) return
  retrying.value = true
  errorMessage.value = ''
  try {
    const gateway = commerceState.vnpaySandboxEnabled ? 'VNPAY_SANDBOX' : 'MOCK_SANDBOX'
    const payment = await initiatePayment(
      order.value.maDonHang,
      gateway,
      generateIdempotencyKey('retry'),
      gateway === 'VNPAY_SANDBOX' ? { tongTienXacNhan: String(order.value.tongTien) } : {},
    )
    if (
      payment.congThanhToan === 'VNPAY_SANDBOX' &&
      ALLOWED_VNPAY_PREFIXES.some((prefix) => String(payment.paymentUrl || '').startsWith(prefix))
    ) {
      saveCheckoutReturnContext({
        orderId: order.value.maDonHang,
        source: returnDestination.value.source,
        courseId: purchasedItems.value[0]?.maKhoaHoc || null,
        selectedCourseIds: purchasedItems.value.map((i) => i.maKhoaHoc),
      })
      window.location.assign(payment.paymentUrl)
      return
    }
    await router.push({
      name: 'mock-payment',
      query: { txnRef: payment.maGiaoDichNoiBo, orderId: String(order.value.maDonHang) },
    })
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể khởi tạo giao dịch thanh toán mới.')
  } finally {
    retrying.value = false
  }
}

function goToReturnSource() {
  router.push(returnDestination.value.to)
}

onMounted(() => {
  fetchStatusFromServer()
})

onBeforeUnmount(() => {
  stopPolling()
})
</script>

<template>
  <div class="mx-auto max-w-2xl space-y-6 py-2">
    <UiAlert
      v-if="errorMessage"
      variant="danger"
      title="Không thể xác minh kết quả thanh toán"
      :message="errorMessage"
    >
      <div class="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          @click="fetchStatusFromServer()"
        >
          <RefreshCw :size="13" aria-hidden="true" />
          <span>Kiểm tra lại</span>
        </button>
        <button
          type="button"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
          @click="goToReturnSource"
        >
          <ArrowLeft :size="13" aria-hidden="true" />
          <span>{{ returnDestination.label }}</span>
        </button>
      </div>
    </UiAlert>

    <UiSkeleton v-if="loading" variant="detail" :lines="6" />

    <section
      v-else-if="order"
      class="overflow-hidden rounded-2xl border border-border bg-surface shadow-sm"
    >
      <!-- Status Hero Band -->
      <div
        class="flex flex-col items-center px-6 py-8 text-center sm:px-10"
        :class="
          effectiveStatus === 'PAID'
            ? 'bg-teal-light/25 border-b border-teal/20'
            : effectiveStatus === 'FINALIZING_ACCESS'
              ? 'bg-amber-light/35 border-b border-amber/25'
              : effectiveStatus === 'PENDING'
                ? 'bg-subtle/70 border-b border-border/80'
                : effectiveStatus === 'FAILED'
                  ? 'bg-rose-50/70 border-b border-rose-200/80'
                  : 'bg-canvas border-b border-border/80'
        "
      >
        <!-- Animated Success Checkmark -->
        <div
          v-if="effectiveStatus === 'PAID'"
          class="payment-check-badge flex size-16 items-center justify-center rounded-full bg-teal text-white shadow-sm"
        >
          <CheckCircle2 :size="34" aria-hidden="true" />
        </div>
        <div
          v-else-if="effectiveStatus === 'FINALIZING_ACCESS'"
          class="flex size-15 items-center justify-center rounded-full bg-amber/15 text-amber-dark"
        >
          <ShieldCheck :size="30" aria-hidden="true" />
        </div>
        <div
          v-else-if="effectiveStatus === 'PENDING'"
          class="flex size-15 items-center justify-center rounded-full bg-navy/10 text-navy"
        >
          <Clock3 :size="30" class="animate-pulse" aria-hidden="true" />
        </div>
        <div
          v-else-if="effectiveStatus === 'FAILED'"
          class="flex size-15 items-center justify-center rounded-full bg-rose-100 text-danger"
        >
          <XCircle :size="30" aria-hidden="true" />
        </div>
        <div
          v-else
          class="flex size-15 items-center justify-center rounded-full bg-slate-200/80 text-slate-600"
        >
          <Ban :size="28" aria-hidden="true" />
        </div>

        <h1 class="mt-4 font-display text-2xl font-bold tracking-tight text-navy sm:text-[26px]">
          <template v-if="effectiveStatus === 'PAID'">Thanh toán thành công!</template>
          <template v-else-if="effectiveStatus === 'FINALIZING_ACCESS'">Đang hoàn tất quyền học</template>
          <template v-else-if="effectiveStatus === 'PENDING'">Đang xác minh thanh toán</template>
          <template v-else-if="effectiveStatus === 'CANCELLED'">Bạn đã hủy thanh toán</template>
          <template v-else-if="effectiveStatus === 'EXPIRED'">Đơn hàng đã hết hạn thanh toán</template>
          <template v-else>Thanh toán chưa thành công</template>
        </h1>

        <p class="mt-2 max-w-md text-sm leading-relaxed text-slate-600">
          <template v-if="effectiveStatus === 'PAID'">
            Đơn hàng đã được xác nhận và quyền truy cập khóa học đã được mở trong tài khoản của bạn.
          </template>
          <template v-else-if="effectiveStatus === 'FINALIZING_ACCESS'">
            Giao dịch đã được ghi nhận thành công. Hệ thống đang hoàn tất cấp quyền học — vui lòng kiểm tra lại sau ít giây hoặc liên hệ hỗ trợ.
          </template>
          <template v-else-if="effectiveStatus === 'PENDING'">
            Hệ thống đang chờ xác nhận cuối cùng từ VNPAY. Vui lòng không thanh toán lại để tránh phát sinh giao dịch trùng lặp.
          </template>
          <template v-else-if="effectiveStatus === 'CANCELLED'">
            Giao dịch đã được hủy và chưa thu tiền. Các khóa học trong giỏ hàng của bạn vẫn được giữ nguyên.
          </template>
          <template v-else-if="effectiveStatus === 'EXPIRED'">
            Thời hạn thanh toán cho đơn hàng này đã kết thúc. Bạn có thể quay lại để tiếp tục mua khóa học.
          </template>
          <template v-else>
            {{ vnpayReturnNotice || 'Giao dịch không thể hoàn tất tại cổng thanh toán. Bạn có thể thử thanh toán lại hoặc quay về giỏ hàng.' }}
          </template>
        </p>

        <!-- Primary Action Bar for Paid / Cancelled / Pending -->
        <div class="mt-6 flex flex-wrap items-center justify-center gap-3">
          <template v-if="effectiveStatus === 'PAID'">
            <RouterLink
              v-if="isSingleCourseOrder"
              :to="{ name: 'learning', params: { courseId: purchasedItems[0].maKhoaHoc } }"
              class="ui-button ui-button--secondary inline-flex items-center gap-2 px-6"
            >
              <PlayCircle :size="17" aria-hidden="true" />
              <span>{{ getCourseProgress(purchasedItems[0].maKhoaHoc) > 0 ? 'Tiếp tục học' : 'Bắt đầu học ngay' }}</span>
            </RouterLink>
            <RouterLink
              v-else
              :to="{ name: 'user-dashboard' }"
              class="ui-button ui-button--secondary inline-flex items-center gap-2 px-6"
            >
              <BookOpen :size="17" aria-hidden="true" />
              <span>Đến khóa học của tôi</span>
            </RouterLink>
          </template>

          <template v-else-if="effectiveStatus === 'CANCELLED'">
            <button
              type="button"
              class="ui-button ui-button--primary inline-flex items-center gap-2 px-5"
              @click="goToReturnSource"
            >
              <ShoppingCart v-if="returnDestination.source === 'CART'" :size="16" aria-hidden="true" />
              <ArrowLeft v-else :size="16" aria-hidden="true" />
              <span>{{ returnDestination.label }}</span>
            </button>
            <button
              v-if="canRetryPayment"
              type="button"
              class="ui-button ui-button--outline inline-flex items-center gap-1.5"
              :disabled="retrying"
              @click="handleManualRetry"
            >
              <RefreshCw :size="14" :class="retrying ? 'animate-spin' : ''" aria-hidden="true" />
              <span>Thanh toán lại</span>
            </button>
          </template>

          <template v-else-if="effectiveStatus === 'FAILED'">
            <button
              v-if="canRetryPayment"
              type="button"
              class="ui-button ui-button--primary inline-flex items-center gap-2 px-5"
              :disabled="retrying"
              @click="handleManualRetry"
            >
              <RefreshCw :size="15" :class="retrying ? 'animate-spin' : ''" aria-hidden="true" />
              <span>{{ retrying ? 'Đang kết nối VNPAY…' : 'Thử thanh toán lại' }}</span>
            </button>
            <button
              type="button"
              class="ui-button ui-button--outline inline-flex items-center gap-1.5"
              @click="goToReturnSource"
            >
              <ArrowLeft :size="14" aria-hidden="true" />
              <span>{{ returnDestination.label }}</span>
            </button>
          </template>

          <template v-else-if="effectiveStatus === 'EXPIRED'">
            <button
              type="button"
              class="ui-button ui-button--primary inline-flex items-center gap-2 px-5"
              @click="goToReturnSource"
            >
              <ShoppingCart v-if="returnDestination.source === 'CART'" :size="16" aria-hidden="true" />
              <ArrowLeft v-else :size="16" aria-hidden="true" />
              <span>{{ returnDestination.label }}</span>
            </button>
          </template>

          <template v-else>
            <button
              type="button"
              class="ui-button ui-button--primary inline-flex items-center gap-1.5"
              @click="fetchStatusFromServer({ forceVerify: true })"
            >
              <RefreshCw :size="14" aria-hidden="true" />
              <span>Kiểm tra lại trạng thái</span>
            </button>
            <button
              type="button"
              class="ui-button ui-button--outline inline-flex items-center gap-1.5"
              @click="goToReturnSource"
            >
              <ArrowLeft :size="14" aria-hidden="true" />
              <span>{{ returnDestination.label }}</span>
            </button>
          </template>
        </div>
      </div>

      <!-- Receipt Summary & Purchased Courses -->
      <div class="p-6 sm:p-8 space-y-6">
        <dl class="grid grid-cols-2 gap-4 rounded-xl border border-border/80 bg-canvas p-4 text-xs sm:grid-cols-4">
          <div>
            <dt class="text-slate-500">Tổng số tiền</dt>
            <dd class="mt-1 text-sm font-bold text-navy tabular-nums">{{ formatVnd(order.tongTien) }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Mã đơn hàng</dt>
            <dd class="mt-1 font-mono font-semibold text-navy truncate">{{ order.maSoDonHang }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Phương thức</dt>
            <dd class="mt-1 font-semibold text-navy">{{ paymentMethodLabel }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Thời gian</dt>
            <dd class="mt-1 font-medium text-ink tabular-nums">{{ formatDateTime(order.ngayThanhToan || order.ngayTao) }}</dd>
          </div>
        </dl>

        <!-- Course List -->
        <div v-if="purchasedItems.length" class="space-y-3">
          <h2 class="text-xs font-bold uppercase tracking-wider text-slate-500">
            {{ effectiveStatus === 'PAID' ? 'Khóa học đã mở quyền học' : 'Khóa học trong đơn hàng' }} ({{ purchasedItems.length }})
          </h2>
          <ul class="divide-y divide-border/70 rounded-xl border border-border overflow-hidden">
            <li
              v-for="item in purchasedItems"
              :key="item.maChiTietDonHang || item.maKhoaHoc"
              class="flex flex-col gap-3 bg-surface p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div class="flex min-w-0 items-center gap-3.5">
                <div class="h-12 w-20 shrink-0 overflow-hidden rounded-lg border border-border bg-canvas flex items-center justify-center">
                  <img
                    v-if="item.hinhAnh"
                    :src="resolveMediaUrl(item.hinhAnh)"
                    :alt="item.tieuDeSnapshot"
                    class="size-full object-cover"
                  />
                  <BookOpen v-else :size="16" class="text-slate-400" aria-hidden="true" />
                </div>
                <div class="min-w-0 space-y-1">
                  <p class="truncate text-sm font-semibold text-navy">{{ item.tieuDeSnapshot }}</p>
                  <div class="flex flex-wrap items-center gap-2 text-xs">
                    <span class="font-semibold text-slate-600 tabular-nums">{{ formatVnd(item.giaTaiThoiDiemMua) }}</span>
                    <span
                      v-if="effectiveStatus === 'PAID' && hasCourseAccess(item.maKhoaHoc)"
                      class="inline-flex items-center gap-1 rounded-full bg-teal-light/60 px-2 py-0.5 text-[11px] font-semibold text-teal-dark"
                    >
                      <CheckCircle2 :size="11" aria-hidden="true" />
                      Đã mở quyền học
                    </span>
                  </div>
                </div>
              </div>

              <RouterLink
                v-if="effectiveStatus === 'PAID' && !isSingleCourseOrder"
                :to="{ name: 'learning', params: { courseId: item.maKhoaHoc } }"
                class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 shrink-0 self-start sm:self-center"
              >
                <PlayCircle :size="14" class="text-teal" aria-hidden="true" />
                <span>{{ getCourseProgress(item.maKhoaHoc) > 0 ? 'Tiếp tục học' : 'Bắt đầu học' }}</span>
              </RouterLink>
            </li>
          </ul>
        </div>

        <!-- Secondary Footer Actions -->
        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border/80 pt-5 text-xs">
          <RouterLink
            :to="{ name: 'order-detail', params: { id: order.maDonHang } }"
            class="inline-flex items-center gap-1.5 font-semibold text-navy hover:text-teal"
          >
            <ReceiptText :size="14" aria-hidden="true" />
            <span>Xem chi tiết đơn hàng</span>
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog' }"
            class="inline-flex items-center gap-1.5 font-semibold text-slate-600 hover:text-navy"
          >
            <Compass :size="14" aria-hidden="true" />
            <span>Tiếp tục khám phá khóa học</span>
            <ArrowRight :size="13" aria-hidden="true" />
          </RouterLink>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.payment-check-badge {
  animation: payment-pop 380ms cubic-bezier(0.23, 1, 0.32, 1) both;
}

@keyframes payment-pop {
  0% {
    transform: scale(0.82);
    opacity: 0;
  }
  100% {
    transform: scale(1);
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .payment-check-badge {
    animation: none;
  }
}
</style>
