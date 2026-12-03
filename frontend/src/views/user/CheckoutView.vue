<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowLeft,
  Clock3,
  CreditCard,
  GraduationCap,
  Lock,
  RefreshCw,
  ShieldCheck,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { resolveMediaUrl } from '@/service/api'
import {
  commerceErrorMessage,
  createOrder,
  formatVnd,
  generateIdempotencyKey,
  initiatePayment,
  previewOrder,
} from '@/service/commerceApiService'
import { fetchMyPaymentMethods } from '@/service/paymentMethodApiService'
import {
  commerceState,
  loadCommerceCapabilities,
  saveCheckoutReturnContext,
} from '@/service/commerceState'

const route = useRoute()
const router = useRouter()

const source = computed(() =>
  String(route.query.source || 'CART').toUpperCase() === 'BUY_NOW' ? 'BUY_NOW' : 'CART',
)
const buyNowCourseId = computed(() => {
  const n = Number(route.query.courseId)
  return Number.isInteger(n) && n > 0 ? n : null
})
const selectedCourseIds = computed(() => {
  const raw = String(route.query.courseIds || '').trim()
  if (!raw) return null
  const ids = raw
    .split(',')
    .map((x) => Number(x.trim()))
    .filter((n) => Number.isInteger(n) && n > 0)
  return ids.length ? ids : null
})

const preview = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const priceChangedNotice = ref('')
const submitting = ref(false)
const redirectingToGateway = ref(false)
const paymentMethod = ref('')

// GĐ6.5H.1 Saved Payment Methods & Explicit Consent (BOTH checkboxes default FALSE!)
const savedMethods = ref([])
const selectedSavedMethodId = ref(null) // null = new/other payment method
const savePaymentMethodConsent = ref(false) // default UNCHECKED
const quickPayOrderConsent = ref(false) // default UNCHECKED

const activeSavedMethods = computed(() =>
  savedMethods.value.filter((m) => m.trangThai === 'ACTIVE'),
)
const selectedSavedMethod = computed(() =>
  activeSavedMethods.value.find((m) => m.maPhuongThucThanhToan === selectedSavedMethodId.value) || null,
)
const isUsingSavedMethod = computed(() => Boolean(selectedSavedMethod.value && paymentMethod.value === 'VNPAY_SANDBOX'))

// Reset per-order consent whenever user switches method or total changes
watch([selectedSavedMethodId, paymentMethod, () => preview.value?.tongTien], () => {
  quickPayOrderConsent.value = false
})

const ALLOWED_VNPAY_SANDBOX_PREFIXES = [
  'https://sandbox.vnpayment.vn/',
  'https://sandbox.vnpaytest.vn/',
]

function isAllowedVnPaySandboxUrl(url) {
  return (
    typeof url === 'string'
    && ALLOWED_VNPAY_SANDBOX_PREFIXES.some((prefix) => url.startsWith(prefix))
  )
}

const availablePaymentMethods = computed(() => {
  const list = []
  if (commerceState.mockPaymentEnabled) {
    list.push({
      code: 'MOCK_SANDBOX',
      title: 'Thanh toán mô phỏng (Sandbox)',
      badge: 'Nội bộ kiểm thử',
      description: 'Dành riêng cho môi trường kiểm thử — không thu tiền thật, không yêu cầu thông tin thẻ ngân hàng hay CVV.',
    })
  }
  if (commerceState.vnpaySandboxEnabled) {
    list.push({
      code: 'VNPAY_SANDBOX',
      title: 'Thanh toán qua VNPAY',
      badge: '',
      description: 'Chuyển hướng sang cổng thanh toán VNPAY để hoàn tất đơn hàng.',
    })
  }
  return list
})

const hasAvailablePaymentMethod = computed(() => availablePaymentMethods.value.length > 0)

// Stable Idempotency-Keys per checkout intent (reused on retry of the same request!)
const orderIdemKey = ref(generateIdempotencyKey('ord'))
const paymentIdemKey = ref(generateIdempotencyKey('pay'))
const createdOrder = ref(null)

function buildOrderPayload({ includeConfirmedTotal = false } = {}) {
  const payload = { nguonTao: source.value }
  if (source.value === 'BUY_NOW') {
    payload.maKhoaHoc = buyNowCourseId.value
  } else if (selectedCourseIds.value) {
    payload.courseIds = selectedCourseIds.value
  }
  if (includeConfirmedTotal && preview.value?.tongTien) {
    payload.tongTienXacNhan = String(preview.value.tongTien)
  }
  return payload
}

async function loadPreview() {
  loading.value = true
  errorMessage.value = ''
  priceChangedNotice.value = ''
  try {
    // Always force-refresh capabilities on Checkout to prevent stale provider cache
    await loadCommerceCapabilities(true)
    if (!availablePaymentMethods.value.some((m) => m.code === paymentMethod.value)) {
      paymentMethod.value = availablePaymentMethods.value[0]?.code || ''
    }
    const [prevRes, pmRes] = await Promise.allSettled([
      previewOrder(buildOrderPayload()),
      commerceState.vnpaySandboxEnabled ? fetchMyPaymentMethods() : Promise.resolve({ items: [] }),
    ])
    if (prevRes.status === 'rejected') throw prevRes.reason
    preview.value = prevRes.value
    if (pmRes.status === 'fulfilled' && Array.isArray(pmRes.value?.items)) {
      savedMethods.value = pmRes.value.items
      const activeList = savedMethods.value.filter((m) => m.trangThai === 'ACTIVE')
      const defaultMethod = activeList.find((m) => m.laMacDinh) || activeList[0] || null
      selectedSavedMethodId.value = defaultMethod ? defaultMethod.maPhuongThucThanhToan : null
    } else {
      savedMethods.value = []
      selectedSavedMethodId.value = null
    }
    savePaymentMethodConsent.value = false
    quickPayOrderConsent.value = false
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải thông tin đơn hàng để thanh toán.')
  } finally {
    loading.value = false
  }
}

async function handleConfirmAndPay() {
  if (submitting.value || !preview.value || !hasAvailablePaymentMethod.value || !paymentMethod.value) return
  if (!availablePaymentMethods.value.some((m) => m.code === paymentMethod.value)) {
    errorMessage.value = 'Phương thức thanh toán đã chọn hiện không khả dụng. Vui lòng tải lại trang.'
    return
  }
  if (isUsingSavedMethod.value && !quickPayOrderConsent.value) {
    errorMessage.value = 'Vui lòng tích chọn xác nhận thanh toán cho đơn hàng và số tiền này trước khi tiếp tục.'
    return
  }
  submitting.value = true
  errorMessage.value = ''
  priceChangedNotice.value = ''

  try {
    let order = createdOrder.value
    if (!order) {
      order = await createOrder(
        buildOrderPayload({ includeConfirmedTotal: true }),
        orderIdemKey.value,
      )
      createdOrder.value = order
    }

    const extraPayPayload = {}
    if (paymentMethod.value === 'VNPAY_SANDBOX') {
      extraPayPayload.tongTienXacNhan = String(order.tongTien)
      if (isUsingSavedMethod.value && selectedSavedMethod.value) {
        extraPayPayload.maPhuongThuc = selectedSavedMethod.value.maPhuongThucThanhToan
        extraPayPayload.xacNhanThanhToan = true
      } else if (savePaymentMethodConsent.value) {
        extraPayPayload.savePaymentMethod = true
        extraPayPayload.xacNhanThanhToan = true
      }
    }

    const payment = await initiatePayment(
      order.maDonHang,
      paymentMethod.value,
      paymentIdemKey.value,
      extraPayPayload,
    )

    if (payment.congThanhToan === 'VNPAY_SANDBOX') {
      if (!isAllowedVnPaySandboxUrl(payment.paymentUrl)) {
        errorMessage.value = 'Liên kết cổng thanh toán VNPAY không hợp lệ. Vui lòng thử lại.'
        return
      }
      saveCheckoutReturnContext({
        orderId: order.maDonHang,
        source: source.value,
        courseId: buyNowCourseId.value,
        selectedCourseIds: selectedCourseIds.value || (preview.value?.items || []).map((i) => i.maKhoaHoc),
      })
      redirectingToGateway.value = true
      window.location.assign(payment.paymentUrl)
      return
    }

    if (payment.congThanhToan === 'MOCK_SANDBOX' && commerceState.mockPaymentEnabled) {
      await router.push({
        name: 'mock-payment',
        query: { txnRef: payment.maGiaoDichNoiBo, orderId: String(order.maDonHang) },
      })
      return
    }

    errorMessage.value = 'Phương thức thanh toán trả về từ hệ thống hiện không khả dụng.'
  } catch (error) {
    if (error?.response?.status === 409) {
      // Price changed between preview and create -> refresh preview & require explicit re-confirmation
      priceChangedNotice.value = commerceErrorMessage(
        error,
        'Giá khóa học vừa thay đổi. Hệ thống đã tải lại giá mới — vui lòng kiểm tra và xác nhận lại.',
      )
      createdOrder.value = null
      orderIdemKey.value = generateIdempotencyKey('ord')
      paymentIdemKey.value = generateIdempotencyKey('pay')
      await loadPreview()
    } else {
      errorMessage.value = commerceErrorMessage(error, 'Không thể khởi tạo giao dịch thanh toán.')
    }
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadPreview()
})
</script>

<template>
  <div class="space-y-8">
    <div class="space-y-2 border-b border-border/80 pb-6">
      <RouterLink
        :to="source === 'CART' ? { name: 'cart' } : (buyNowCourseId ? { name: 'course-detail', params: { id: buyNowCourseId } } : { name: 'course-catalog' })"
        class="inline-flex items-center gap-1.5 text-xs font-semibold text-teal hover:underline"
      >
        <ArrowLeft :size="14" aria-hidden="true" />
        <span>{{ source === 'CART' ? 'Quay lại giỏ hàng' : 'Quay lại khóa học' }}</span>
      </RouterLink>
      <h1 class="ui-page-title text-navy">Xác nhận &amp; thanh toán</h1>
      <p class="text-sm text-slate-600">
        Kiểm tra danh sách khóa học và tổng học phí trước khi chuyển sang cổng thanh toán VNPAY.
      </p>
    </div>

    <UiAlert
      v-if="priceChangedNotice"
      variant="warning"
      title="Học phí đã thay đổi — cần xác nhận lại"
      :message="priceChangedNotice"
    />

    <UiAlert
      v-if="errorMessage"
      variant="danger"
      title="Không thể tiến hành thanh toán"
      :message="errorMessage"
    >
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm mt-3 inline-flex items-center gap-1.5"
        @click="loadPreview"
      >
        <RefreshCw :size="13" aria-hidden="true" />
        <span>Tải lại thông tin</span>
      </button>
    </UiAlert>

    <div v-if="loading" class="grid gap-6 lg:grid-cols-12" role="status" aria-label="Đang chuẩn bị đơn hàng">
      <div class="space-y-4 lg:col-span-8">
        <UiSkeleton variant="detail" :lines="4" />
      </div>
      <div class="lg:col-span-4">
        <UiSkeleton variant="card" />
      </div>
    </div>

    <div v-else-if="preview" class="grid items-start gap-6 lg:grid-cols-12">
      <!-- Left: Order Items + Payment Method -->
      <div class="space-y-6 lg:col-span-8">
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
          <div class="flex items-center justify-between border-b border-border/80 pb-3">
            <h2 class="font-display text-base font-bold text-navy sm:text-lg">
              Khóa học trong đơn ({{ preview.tongSoLuong }})
            </h2>
            <span class="inline-flex items-center gap-1.5 text-xs font-medium text-muted">
              <Clock3 :size="14" class="text-teal" aria-hidden="true" />
              <span>Giữ giá trong {{ preview.thoiHanThanhToanPhut }} phút</span>
            </span>
          </div>

          <ul class="divide-y divide-border/70">
            <li
              v-for="item in preview.items"
              :key="item.maKhoaHoc"
              class="flex items-center justify-between gap-4 py-3.5"
            >
              <div class="flex min-w-0 items-center gap-3">
                <div class="h-14 w-24 shrink-0 overflow-hidden rounded-lg border border-border/70 bg-subtle">
                  <img
                    v-if="item.hinhAnh"
                    :src="resolveMediaUrl(item.hinhAnh)"
                    :alt="item.tieuDe"
                    class="h-full w-full object-cover"
                  >
                  <div v-else class="flex h-full w-full items-center justify-center text-navy/35">
                    <GraduationCap :size="20" aria-hidden="true" />
                  </div>
                </div>
                <div class="min-w-0">
                  <p class="line-clamp-2 text-sm font-semibold text-navy">{{ item.tieuDe }}</p>
                  <p v-if="item.tenNhaCungCap" class="mt-0.5 text-xs text-muted">{{ item.tenNhaCungCap }}</p>
                  <span
                    v-if="item.muaLaiSauHoanTien"
                    class="mt-1 inline-block rounded bg-teal/10 px-2 py-0.5 text-[11px] font-semibold text-teal-dark"
                  >
                    Mua lại — giữ nguyên tiến độ học cũ
                  </span>
                </div>
              </div>
              <p class="shrink-0 text-sm font-bold text-navy tabular-nums">
                {{ formatVnd(item.giaHienTai) }}
              </p>
            </li>
          </ul>
        </section>

        <!-- Payment Method Selection -->
        <section class="rounded-2xl border border-border bg-surface p-6 space-y-4">
          <div class="flex items-center justify-between gap-2">
            <h2 class="font-display text-base font-bold text-navy sm:text-lg">Phương thức thanh toán</h2>
            <RouterLink
              v-if="commerceState.vnpaySandboxEnabled"
              :to="{ name: 'saved-payment-methods' }"
              class="text-xs font-semibold text-teal hover:underline"
            >
              Quản lý thẻ đã lưu
            </RouterLink>
          </div>

          <div v-if="hasAvailablePaymentMethod" class="space-y-3" role="radiogroup" aria-label="Chọn phương thức thanh toán">
            <!-- Saved Payment Methods (Quick Checkout — 2nd purchase onward) -->
            <template v-if="commerceState.vnpaySandboxEnabled && activeSavedMethods.length">
              <label
                v-for="saved in activeSavedMethods"
                :key="`saved-${saved.maPhuongThucThanhToan}`"
                :class="[
                  'flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition-[border-color,background-color] duration-150',
                  paymentMethod === 'VNPAY_SANDBOX' && selectedSavedMethodId === saved.maPhuongThucThanhToan
                    ? 'border-teal bg-teal/[0.04]'
                    : 'border-border bg-surface hover:border-teal/40',
                ]"
              >
                <input
                  type="radio"
                  name="checkout-payment-choice"
                  :checked="paymentMethod === 'VNPAY_SANDBOX' && selectedSavedMethodId === saved.maPhuongThucThanhToan"
                  class="mt-1 size-4 text-teal focus:ring-teal"
                  @change="paymentMethod = 'VNPAY_SANDBOX'; selectedSavedMethodId = saved.maPhuongThucThanhToan"
                >
                <div class="min-w-0 flex-1 space-y-1">
                  <div class="flex flex-wrap items-center gap-2">
                    <CreditCard :size="15" class="text-navy" aria-hidden="true" />
                    <p class="text-sm font-semibold text-navy">
                      {{ saved.maNganHang || 'VNPAY' }} {{ saved.soTheChe }}
                    </p>
                    <span
                      v-if="saved.laMacDinh"
                      class="rounded-full bg-teal/15 px-2 py-0.5 text-[11px] font-semibold text-teal-dark"
                    >
                      Phương thức mặc định
                    </span>
                  </div>
                  <p class="text-xs leading-relaxed text-slate-600">
                    Thanh toán nhanh bằng thẻ đã liên kết qua VNPAY.
                  </p>
                </div>
              </label>
            </template>

            <!-- Standard / Other Payment Methods -->
            <label
              v-for="method in availablePaymentMethods"
              :key="method.code"
              :class="[
                'flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition-[border-color,background-color] duration-150',
                paymentMethod === method.code && (!isUsingSavedMethod || method.code !== 'VNPAY_SANDBOX')
                  ? 'border-teal bg-teal/[0.04]'
                  : 'border-border bg-surface hover:border-teal/40',
              ]"
            >
              <input
                type="radio"
                name="checkout-payment-choice"
                :value="method.code"
                :checked="paymentMethod === method.code && (method.code !== 'VNPAY_SANDBOX' || selectedSavedMethodId === null)"
                class="mt-1 size-4 text-teal focus:ring-teal"
                @change="paymentMethod = method.code; selectedSavedMethodId = null"
              >
              <div class="min-w-0 flex-1 space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                  <p class="text-sm font-semibold text-navy">
                    {{ method.code === 'VNPAY_SANDBOX' && activeSavedMethods.length ? 'Sử dụng phương thức thanh toán khác (VNPAY)' : method.title }}
                  </p>
                  <span
                    v-if="method.badge"
                    class="rounded-full bg-amber/15 px-2 py-0.5 text-[11px] font-semibold text-amber-dark"
                  >
                    {{ method.badge }}
                  </span>
                </div>
                <p class="text-xs leading-relaxed text-slate-600">{{ method.description }}</p>

                <!-- First-time / New-card Save Payment Method Consent (DEFAULT UNCHECKED) -->
                <label
                  v-if="method.code === 'VNPAY_SANDBOX' && paymentMethod === 'VNPAY_SANDBOX' && selectedSavedMethodId === null"
                  class="mt-3 flex cursor-pointer items-start gap-2.5 rounded-lg border border-border/80 bg-subtle/60 p-3 text-xs text-slate-700"
                  @click.stop
                >
                  <input
                    v-model="savePaymentMethodConsent"
                    type="checkbox"
                    class="mt-0.5 size-4 rounded border-border text-teal focus:ring-teal"
                  >
                  <span>
                    <strong class="text-navy">Lưu phương thức thanh toán cho lần mua sau</strong> — Thông tin thẻ được nhập trực tiếp tại cổng VNPAY và không tự động trừ tiền.
                  </span>
                </label>
              </div>
            </label>

            <!-- Explicit Per-Order Confirmation Checkbox for Quick Checkout (DEFAULT UNCHECKED) -->
            <label
              v-if="isUsingSavedMethod && preview"
              class="flex cursor-pointer items-start gap-2.5 rounded-xl border border-teal/40 bg-teal/[0.05] p-3.5 text-xs text-slate-700"
            >
              <input
                v-model="quickPayOrderConsent"
                type="checkbox"
                class="mt-0.5 size-4 rounded border-border text-teal focus:ring-teal"
              >
              <span>
                Tôi xác nhận thanh toán <strong class="text-navy tabular-nums">{{ formatVnd(preview.tongTien) }}</strong> cho đơn hàng này bằng thẻ <strong class="text-navy">{{ selectedSavedMethod?.maNganHang || 'VNPAY' }} {{ selectedSavedMethod?.soTheChe }}</strong>.
              </span>
            </label>
          </div>

          <div
            v-else
            class="flex items-start gap-3 rounded-xl border border-amber/35 bg-amber/10 p-4 text-xs leading-relaxed text-amber-dark"
            role="status"
          >
            <AlertTriangle :size="16" class="mt-0.5 shrink-0" aria-hidden="true" />
            <div class="space-y-1">
              <p class="font-semibold text-navy">Cổng thanh toán trực tuyến chưa được kích hoạt</p>
              <p class="text-slate-700">
                Hệ thống chính thức hiện chưa kích hoạt cổng thanh toán trực tuyến nên chưa thể hoàn tất giao dịch lúc này. Bạn vẫn có thể lưu khóa học vào Danh sách yêu thích hoặc Giỏ hàng.
              </p>
            </div>
          </div>
        </section>
      </div>

      <!-- Right: Sticky Confirmation Summary -->
      <aside class="lg:sticky lg:top-24 lg:col-span-4">
        <div class="rounded-2xl border border-border bg-surface p-6 space-y-5">
          <h2 class="font-display text-lg font-bold text-navy">Tổng thanh toán</h2>

          <dl class="space-y-3 border-y border-border/80 py-4 text-sm">
            <div class="flex items-center justify-between">
              <dt class="text-slate-600">Số lượng khóa học</dt>
              <dd class="font-semibold text-navy tabular-nums">{{ preview.tongSoLuong }}</dd>
            </div>
            <div class="flex items-center justify-between">
              <dt class="text-slate-600">Hạn thanh toán</dt>
              <dd class="font-semibold text-navy tabular-nums">{{ preview.thoiHanThanhToanPhut }} phút</dd>
            </div>
            <div class="flex items-baseline justify-between pt-2 border-t border-border/60">
              <dt class="font-semibold text-navy">Tổng cộng (VND)</dt>
              <dd class="text-2xl font-bold text-navy tabular-nums">
                {{ formatVnd(preview.tongTien) }}
              </dd>
            </div>
          </dl>

          <button
            type="button"
            class="ui-button ui-button--primary w-full inline-flex items-center justify-center gap-2 active:scale-[0.98]"
            :disabled="submitting || redirectingToGateway || !hasAvailablePaymentMethod || !paymentMethod"
            @click="handleConfirmAndPay"
          >
            <RefreshCw v-if="submitting || redirectingToGateway" :size="16" class="animate-spin" aria-hidden="true" />
            <Lock v-else :size="15" aria-hidden="true" />
            <span>
              {{ !hasAvailablePaymentMethod ? 'Chưa mở cổng thanh toán' : (redirectingToGateway ? 'Đang chuyển hướng sang VNPAY…' : (submitting ? 'Đang khởi tạo giao dịch…' : 'Xác nhận & Thanh toán')) }}
            </span>
          </button>

          <div v-if="commerceState.vnpaySandboxEnabled || commerceState.paymentMode === 'SANDBOX'" class="flex items-center gap-2 text-xs text-muted">
            <ShieldCheck :size="15" class="shrink-0 text-teal" aria-hidden="true" />
            <span>Giao dịch thử nghiệm qua VNPAY — không thu tiền thật.</span>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>
