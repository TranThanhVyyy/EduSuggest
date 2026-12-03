<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  CheckCircle2,
  CreditCard,
  Plus,
  RefreshCw,
  ShieldCheck,
  Star,
  Trash2,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { commerceErrorMessage } from '@/service/commerceApiService'
import {
  fetchMyPaymentMethods,
  linkPaymentMethod,
  removePaymentMethod,
  setDefaultPaymentMethod,
  verifyPaymentMethodVnpayReturn,
} from '@/service/paymentMethodApiService'

const ALLOWED_VNPAY_PREFIXES = [
  'https://sandbox.vnpayment.vn/',
  'https://sandbox.vnpaytest.vn/',
]

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const verifyingReturn = ref(false)
const paymentMode = ref('DISABLED')
const methods = ref([])
const errorMessage = ref('')
const statusMessage = ref('')
const infoMessage = ref('')
const busyId = ref(null)

// Explicit link-new-card modal state (consent checkbox defaults to FALSE)
const linkModalOpen = ref(false)
const consentLinkChecked = ref(false)
const selectedBank = ref('NCB')
const linking = ref(false)

// Explicit remove confirmation modal state
const removeTarget = ref(null)

const isSandbox = computed(() => paymentMode.value === 'SANDBOX')

function formatDate(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleDateString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  } catch {
    return iso
  }
}

function statusBadge(st) {
  if (st === 'ACTIVE') return { text: 'Đang hoạt động', cls: 'bg-teal/15 text-teal-dark' }
  if (st === 'REVOKING') return { text: 'Đang hủy liên kết', cls: 'bg-amber/15 text-amber-dark' }
  if (st === 'EXPIRED') return { text: 'Hết hiệu lực', cls: 'bg-slate-200 text-slate-700' }
  return { text: 'Không khả dụng', cls: 'bg-slate-200 text-slate-700' }
}

async function loadMethods() {
  loading.value = true
  errorMessage.value = ''
  try {
    const res = await fetchMyPaymentMethods()
    paymentMode.value = res?.paymentMode || 'DISABLED'
    methods.value = res?.items || []
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể tải danh sách phương thức thanh toán.')
  } finally {
    loading.value = false
  }
}

function openLinkModal() {
  consentLinkChecked.value = false
  selectedBank.value = 'NCB'
  errorMessage.value = ''
  linkModalOpen.value = true
}

async function handleLinkCard() {
  if (!consentLinkChecked.value || linking.value) return
  linking.value = true
  errorMessage.value = ''
  try {
    const res = await linkPaymentMethod({
      dongYLuuPhuongThuc: true,
      maNganHang: selectedBank.value || null,
      loaiThe: '01',
    })
    if (res?.redirectUrl && ALLOWED_VNPAY_PREFIXES.some((p) => res.redirectUrl.startsWith(p))) {
      window.location.assign(res.redirectUrl)
      return
    }
    errorMessage.value = 'Đường dẫn liên kết thẻ từ VNPAY không hợp lệ.'
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể khởi tạo liên kết thẻ qua VNPAY.')
  } finally {
    linking.value = false
  }
}

async function handleSetDefault(item) {
  if (busyId.value) return
  busyId.value = item.maPhuongThucThanhToan
  errorMessage.value = ''
  statusMessage.value = ''
  try {
    await setDefaultPaymentMethod(item.maPhuongThucThanhToan)
    statusMessage.value = `Đã đặt ${item.maNganHang || 'Thẻ'} ${item.soTheChe} làm phương thức mặc định.`
    await loadMethods()
  } catch (error) {
    errorMessage.value = commerceErrorMessage(error, 'Không thể đặt phương thức mặc định.')
  } finally {
    busyId.value = null
  }
}

async function handleConfirmRemove() {
  if (!removeTarget.value || busyId.value) return
  const target = removeTarget.value
  busyId.value = target.maPhuongThucThanhToan
  errorMessage.value = ''
  statusMessage.value = ''
  infoMessage.value = ''
  try {
    const res = await removePaymentMethod(target.maPhuongThucThanhToan)
    removeTarget.value = null
    if (res?.trangThai === 'REVOKED') {
      statusMessage.value = res?.thongDiep || 'Đã gỡ liên kết thẻ.'
      await loadMethods()
      return
    }
    if (res?.redirectUrl && ALLOWED_VNPAY_PREFIXES.some((p) => res.redirectUrl.startsWith(p))) {
      window.location.assign(res.redirectUrl)
      return
    }
    statusMessage.value = res?.thongDiep || 'Đã gửi yêu cầu gỡ liên kết thẻ.'
    await loadMethods()
  } catch (error) {
    removeTarget.value = null
    errorMessage.value = commerceErrorMessage(error, 'Không thể gỡ liên kết thẻ lúc này. Vui lòng thử lại sau.')
    await loadMethods()
  } finally {
    busyId.value = null
  }
}

async function handleVnpayReturnIfPresent() {
  const q = route.query || {}
  if (q.linkCancelled === '1') {
    infoMessage.value = 'Bạn đã hủy thao tác thêm phương thức thanh toán tại cổng VNPAY.'
    await router.replace({ name: 'saved-payment-methods' })
    return
  }
  if (q.removeCancelled === '1') {
    infoMessage.value = 'Bạn đã hủy thao tác gỡ liên kết phương thức thanh toán tại cổng VNPAY.'
    await router.replace({ name: 'saved-payment-methods' })
    return
  }
  if (q.vnp_command || q.vnp_secure_hash || q.vnp_txn_ref) {
    verifyingReturn.value = true
    errorMessage.value = ''
    statusMessage.value = ''
    infoMessage.value = ''
    try {
      const res = await verifyPaymentMethodVnpayReturn(q)
      if (!res?.signatureValid) {
        errorMessage.value = res?.thongDiep || 'Không thể xác thực phản hồi từ cổng VNPAY.'
      } else if (res.outcome === 'LINKED' || res.outcome === 'REMOVED') {
        statusMessage.value = res.thongDiep
      } else if (res.outcome === 'CANCELLED') {
        infoMessage.value = res.thongDiep
      } else {
        errorMessage.value = res?.thongDiep || 'Thao tác tại cổng VNPAY chưa hoàn tất.'
      }
    } catch (error) {
      errorMessage.value = commerceErrorMessage(error, 'Không thể xác minh kết quả từ cổng VNPAY.')
    } finally {
      verifyingReturn.value = false
      await router.replace({ name: 'saved-payment-methods' })
    }
  }
}

onMounted(async () => {
  await handleVnpayReturnIfPresent()
  await loadMethods()
})
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-6 py-2">
    <header class="flex flex-col gap-4 border-b border-border/80 pb-6 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1.5">
        <h1 class="ui-page-title text-navy">Phương thức thanh toán</h1>
        <p class="text-sm text-slate-600">
          Quản lý phương thức thanh toán đã liên kết qua VNPAY.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 active:scale-[0.97]"
          :disabled="loading"
          @click="loadMethods"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
        <button
          v-if="paymentMode === 'SANDBOX' || paymentMode === 'LIVE'"
          type="button"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5 active:scale-[0.97]"
          @click="openLinkModal"
        >
          <Plus :size="15" aria-hidden="true" />
          <span>Thêm phương thức thanh toán</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="verifyingReturn" variant="info" message="Đang xác minh kết quả từ cổng VNPAY..." />
    <UiAlert v-if="statusMessage" variant="success" :message="statusMessage" />
    <UiAlert v-if="infoMessage" variant="info" :message="infoMessage" />
    <UiAlert v-if="errorMessage" variant="danger" title="Không thể thực hiện" :message="errorMessage" />

    <div v-if="loading" class="grid gap-4 sm:grid-cols-2">
      <UiSkeleton v-for="i in 2" :key="i" variant="card" />
    </div>

    <UiEmptyState
      v-else-if="!methods.length"
      :icon="CreditCard"
      title="Chưa có thẻ nào được liên kết"
      description="Bạn có thể chọn 'Lưu phương thức thanh toán cho lần mua sau' khi thanh toán khóa học, hoặc liên kết thẻ trước qua VNPAY."
    >
      <button
        v-if="paymentMode === 'SANDBOX' || paymentMode === 'LIVE'"
        type="button"
        class="ui-button ui-button--primary ui-button--sm mt-4 inline-flex items-center gap-1.5 active:scale-[0.97]"
        @click="openLinkModal"
      >
        <Plus :size="15" aria-hidden="true" />
        <span>Thêm phương thức thanh toán</span>
      </button>
    </UiEmptyState>

    <section v-else class="grid gap-4 sm:grid-cols-2">
      <article
        v-for="item in methods"
        :key="item.maPhuongThucThanhToan"
        :class="[
          'flex flex-col justify-between gap-4 rounded-2xl border bg-surface p-5 transition-colors',
          item.laMacDinh && item.trangThai === 'ACTIVE' ? 'border-teal' : 'border-border',
        ]"
      >
        <div class="space-y-3">
          <div class="flex items-start justify-between gap-2">
            <div class="flex items-center gap-2.5">
              <span class="flex size-10 items-center justify-center rounded-xl bg-navy/5 text-navy">
                <CreditCard :size="20" aria-hidden="true" />
              </span>
              <div>
                <p class="text-sm font-bold text-navy">
                  {{ item.maNganHang || 'VNPAY' }} {{ item.soTheChe }}
                </p>
                <p class="text-xs text-muted">
                  {{ item.loaiThe === '02' ? 'Thẻ quốc tế' : 'Thẻ nội địa' }} · Liên kết {{ formatDate(item.ngayTao) }}
                </p>
              </div>
            </div>
            <span
              :class="['rounded-full px-2.5 py-0.5 text-[11px] font-semibold', statusBadge(item.trangThai).cls]"
            >
              {{ statusBadge(item.trangThai).text }}
            </span>
          </div>

          <div v-if="item.laMacDinh && item.trangThai === 'ACTIVE'" class="flex flex-wrap items-center gap-2">
            <span
              class="inline-flex items-center gap-1 rounded-full bg-teal/15 px-2.5 py-0.5 text-[11px] font-semibold text-teal-dark"
            >
              <CheckCircle2 :size="12" aria-hidden="true" />
              <span>Phương thức mặc định</span>
            </span>
          </div>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-3">
          <button
            v-if="item.trangThai === 'ACTIVE' && !item.laMacDinh"
            type="button"
            class="inline-flex items-center gap-1 rounded-lg border border-border px-3 py-1.5 text-xs font-semibold text-navy transition-colors hover:border-teal/50 hover:text-teal-dark active:scale-[0.97]"
            :disabled="busyId === item.maPhuongThucThanhToan"
            @click="handleSetDefault(item)"
          >
            <Star :size="13" aria-hidden="true" />
            <span>Đặt mặc định</span>
          </button>
          <span v-else class="text-xs text-muted">
            {{ item.trangThai === 'REVOKING' ? 'Đang chờ VNPAY xác nhận gỡ liên kết' : '' }}
          </span>

          <button
            type="button"
            class="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold text-red-700 transition-colors hover:bg-red-50 active:scale-[0.97]"
            :disabled="busyId === item.maPhuongThucThanhToan"
            @click="removeTarget = item"
          >
            <Trash2 :size="13" aria-hidden="true" />
            <span>{{ item.trangThai === 'REVOKING' ? 'Tiếp tục gỡ liên kết' : 'Gỡ liên kết' }}</span>
          </button>
        </div>
      </article>
    </section>

    <!-- Modal: Link New Card (Consent defaults to FALSE) -->
    <div
      v-if="linkModalOpen"
      class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Liên kết phương thức thanh toán mới"
    >
      <div class="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-xl space-y-4">
        <h2 class="font-display text-lg font-bold text-navy">Liên kết thẻ qua VNPAY</h2>
        <p class="text-xs leading-relaxed text-slate-600">
          Bạn sẽ được chuyển sang cổng VNPAY để liên kết thẻ. Thao tác này không phát sinh khoản thu.
        </p>

        <div class="space-y-1.5">
          <label class="block text-xs font-semibold text-navy" for="link-bank">Ngân hàng</label>
          <select
            id="link-bank"
            v-model="selectedBank"
            class="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-navy focus:border-teal focus:outline-none"
          >
            <option value="NCB">Ngân hàng NCB</option>
            <option value="">Chọn trực tiếp trên cổng VNPAY</option>
          </select>
        </div>

        <label class="flex cursor-pointer items-start gap-2.5 rounded-xl border border-border bg-subtle/50 p-3 text-xs text-slate-700">
          <input
            v-model="consentLinkChecked"
            type="checkbox"
            class="mt-0.5 size-4 rounded border-border text-teal focus:ring-teal"
          >
          <span>
            Tôi đồng ý lưu phương thức thanh toán cho các lần mua sau trên EduSuggest-UTE.
          </span>
        </label>

        <div class="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            class="ui-button ui-button--outline ui-button--sm active:scale-[0.97]"
            :disabled="linking"
            @click="linkModalOpen = false"
          >
            Đóng
          </button>
          <button
            type="button"
            class="ui-button ui-button--primary ui-button--sm active:scale-[0.97]"
            :disabled="!consentLinkChecked || linking"
            @click="handleLinkCard"
          >
            {{ linking ? 'Đang chuyển hướng...' : 'Tiếp tục sang VNPAY' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Modal: Confirm Remove Card -->
    <div
      v-if="removeTarget"
      class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-label="Xác nhận gỡ liên kết phương thức thanh toán"
    >
      <div class="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-xl space-y-4">
        <h2 class="font-display text-lg font-bold text-navy">Gỡ liên kết thẻ?</h2>
        <p class="text-sm leading-relaxed text-slate-600">
          Thẻ này sẽ không còn được sử dụng cho các lần thanh toán tiếp theo. Khóa học đã mua và lịch sử giao dịch không bị ảnh hưởng.
        </p>
        <div class="flex items-center gap-2.5 rounded-xl border border-border/80 bg-subtle/60 px-3.5 py-2.5 text-xs font-semibold text-navy tabular-nums">
          <CreditCard :size="15" class="shrink-0 text-teal" aria-hidden="true" />
          <span>{{ removeTarget.maNganHang || 'VNPAY' }} {{ removeTarget.soTheChe }}</span>
        </div>
        <div class="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            class="ui-button ui-button--outline ui-button--sm active:scale-[0.97]"
            :disabled="busyId !== null"
            @click="removeTarget = null"
          >
            Quay lại
          </button>
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-red-700 disabled:opacity-60 active:scale-[0.97]"
            :disabled="busyId !== null"
            @click="handleConfirmRemove"
          >
            <RefreshCw v-if="busyId !== null" :size="13" class="animate-spin" aria-hidden="true" />
            <span>{{ busyId !== null ? 'Đang gỡ liên kết...' : 'Gỡ liên kết' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
