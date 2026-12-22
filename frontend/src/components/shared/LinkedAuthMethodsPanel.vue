<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { CheckCircle2, KeyRound, Link2, ShieldCheck, Unlink } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import {
  fetchLinkedAccounts,
  linkGoogleFromProfile,
  renderOfficialGoogleButton,
  requestGoogleChallenge,
  setupPasswordWithGoogle,
  unlinkGoogleFromProfile,
} from '@/service/googleAuthService'

const loading = ref(true)
const status = ref(null)
const error = ref('')
const success = ref('')

const showLinkFlow = ref(false)
const linkPassword = ref('')
const linkGoogleContainer = ref(null)
const linkNonce = ref('')
const linkBusy = ref(false)

const showUnlinkFlow = ref(false)
const unlinkPassword = ref('')
const unlinkBusy = ref(false)

const showSetupPasswordFlow = ref(false)
const setupNewPassword = ref('')
const setupConfirmPassword = ref('')
const setupGoogleContainer = ref(null)
const setupNonce = ref('')
const setupBusy = ref(false)

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleDateString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return ''
  }
}

async function loadStatus() {
  loading.value = true
  error.value = ''
  try {
    status.value = await fetchLinkedAccounts()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể tải trạng thái phương thức đăng nhập.'
  } finally {
    loading.value = false
  }
}

async function openLinkFlow() {
  error.value = ''
  success.value = ''
  showUnlinkFlow.value = false
  showSetupPasswordFlow.value = false
  showLinkFlow.value = true
  if (!status.value?.googleAuthEnabled || !status.value?.googleClientId) return
  try {
    const ch = await requestGoogleChallenge()
    linkNonce.value = ch.nonce
    await nextTick()
    await renderOfficialGoogleButton(linkGoogleContainer.value, {
      clientId: status.value.googleClientId,
      nonce: linkNonce.value,
      text: 'continue_with',
      onCredential: async (credential) => {
        if (status.value?.coMatKhau && !linkPassword.value) {
          error.value = 'Vui lòng nhập mật khẩu hiện tại trước khi xác thực với Google.'
          return
        }
        linkBusy.value = true
        error.value = ''
        try {
          status.value = await linkGoogleFromProfile({
            credential,
            nonce: linkNonce.value,
            matKhauHienTai: linkPassword.value,
          })
          showLinkFlow.value = false
          linkPassword.value = ''
          success.value = 'Đã liên kết tài khoản Google thành công.'
        } catch (err) {
          error.value = err?.response?.data?.detail || 'Không thể liên kết tài khoản Google.'
        } finally {
          linkBusy.value = false
        }
      },
    })
  } catch (err) {
    error.value = err?.message || err?.response?.data?.detail || 'Không thể khởi tạo xác thực Google.'
  }
}

async function handleUnlink() {
  error.value = ''
  success.value = ''
  if (!unlinkPassword.value) {
    error.value = 'Vui lòng nhập mật khẩu hiện tại để xác nhận hủy liên kết.'
    return
  }
  unlinkBusy.value = true
  try {
    status.value = await unlinkGoogleFromProfile(unlinkPassword.value)
    showUnlinkFlow.value = false
    unlinkPassword.value = ''
    success.value = 'Đã hủy liên kết tài khoản Google.'
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể hủy liên kết tài khoản Google.'
  } finally {
    unlinkBusy.value = false
  }
}

async function openSetupPasswordFlow() {
  error.value = ''
  success.value = ''
  showLinkFlow.value = false
  showUnlinkFlow.value = false
  showSetupPasswordFlow.value = true
  if (!status.value?.googleAuthEnabled || !status.value?.googleClientId) return
  try {
    const ch = await requestGoogleChallenge()
    setupNonce.value = ch.nonce
    await nextTick()
    await renderOfficialGoogleButton(setupGoogleContainer.value, {
      clientId: status.value.googleClientId,
      nonce: setupNonce.value,
      text: 'continue_with',
      onCredential: async (credential) => {
        if (setupNewPassword.value.length < 8) {
          error.value = 'Mật khẩu mới cần tối thiểu 8 ký tự.'
          return
        }
        if (setupNewPassword.value !== setupConfirmPassword.value) {
          error.value = 'Mật khẩu xác nhận chưa khớp.'
          return
        }
        setupBusy.value = true
        error.value = ''
        try {
          await setupPasswordWithGoogle({
            credential,
            nonce: setupNonce.value,
            matKhauMoi: setupNewPassword.value,
          })
          showSetupPasswordFlow.value = false
          setupNewPassword.value = ''
          setupConfirmPassword.value = ''
          await loadStatus()
          success.value = 'Đã thiết lập mật khẩu đăng nhập thành công.'
        } catch (err) {
          error.value = err?.response?.data?.detail || 'Không thể thiết lập mật khẩu.'
        } finally {
          setupBusy.value = false
        }
      },
    })
  } catch (err) {
    error.value = err?.message || err?.response?.data?.detail || 'Không thể khởi tạo xác thực lại với Google.'
  }
}

onMounted(() => {
  loadStatus()
})
</script>

<template>
  <section class="border-t border-border pt-6 space-y-4" aria-labelledby="linked-methods-heading">
    <div>
      <p class="ui-eyebrow">Bảo mật đăng nhập</p>
      <h2 id="linked-methods-heading" class="mt-2 text-lg font-medium text-navy">
        Phương thức đăng nhập
      </h2>
      <p class="mt-1 text-sm text-muted">
        Quản lý liên kết tài khoản Google và phương thức truy cập tài khoản EduSuggest-UTE của bạn.
      </p>
    </div>

    <UiAlert v-if="error" variant="danger" :message="error" />
    <UiAlert v-if="success" variant="success" :message="success" />

    <div v-if="loading" class="rounded-xl border border-border bg-subtle/40 p-4 text-xs text-muted">
      Đang tải trạng thái phương thức đăng nhập…
    </div>

    <div v-else-if="status" class="space-y-3">
      <!-- Google Account Row -->
      <div class="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-surface p-4">
        <div class="min-w-0 space-y-1">
          <div class="flex items-center gap-2">
            <span class="text-sm font-semibold text-navy">Tài khoản Google</span>
            <span
              class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold"
              :class="status.google?.daLienKet ? 'bg-teal/10 text-teal-dark' : 'bg-subtle text-slate-600'"
            >
              <CheckCircle2 v-if="status.google?.daLienKet" :size="12" aria-hidden="true" />
              <span>{{ status.google?.daLienKet ? 'Đã liên kết' : 'Chưa liên kết' }}</span>
            </span>
          </div>

          <p v-if="status.google?.daLienKet" class="text-xs text-muted">
            Email liên kết: <strong class="text-ink">{{ status.google.emailLienKet }}</strong>
            <span v-if="status.google.ngayLienKet"> • Liên kết lúc {{ formatDate(status.google.ngayLienKet) }}</span>
          </p>
          <p v-else-if="status.googleAuthEnabled" class="text-xs text-muted">
            Liên kết Google để đăng nhập nhanh và an toàn mà không ảnh hưởng dữ liệu hiện tại.
          </p>
          <p v-else class="text-xs text-muted">
            Tính năng đăng nhập Google chưa được kích hoạt trên máy chủ.
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button
            v-if="!status.google?.daLienKet && status.googleAuthEnabled"
            type="button"
            class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
            @click="openLinkFlow"
          >
            <Link2 :size="14" aria-hidden="true" />
            <span>Liên kết Google</span>
          </button>

          <button
            v-if="status.google?.daLienKet"
            type="button"
            :disabled="!status.coMatKhau"
            :title="!status.coMatKhau ? 'Cần thiết lập mật khẩu trước khi hủy liên kết Google' : 'Hủy liên kết Google'"
            class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 disabled:cursor-not-allowed disabled:opacity-50"
            @click="showUnlinkFlow = !showUnlinkFlow; showLinkFlow = false; showSetupPasswordFlow = false"
          >
            <Unlink :size="14" aria-hidden="true" />
            <span>Hủy liên kết Google</span>
          </button>
        </div>
      </div>

      <!-- Password Status Row for Passwordless Google Accounts -->
      <div
        v-if="!status.coMatKhau"
        class="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-amber/30 bg-amber-light/35 p-4"
      >
        <div class="space-y-0.5">
          <p class="flex items-center gap-1.5 text-sm font-semibold text-navy">
            <ShieldCheck :size="15" class="text-amber-dark" aria-hidden="true" />
            <span>Chưa thiết lập mật khẩu đăng nhập</span>
          </p>
          <p class="text-xs text-slate-600">
            Bạn đang dùng Google làm phương thức đăng nhập duy nhất. Thiết lập mật khẩu nếu muốn đăng nhập bằng tên tài khoản hoặc hủy liên kết Google.
          </p>
        </div>

        <button
          v-if="status.googleAuthEnabled"
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          @click="openSetupPasswordFlow"
        >
          <KeyRound :size="14" aria-hidden="true" />
          <span>Thiết lập mật khẩu</span>
        </button>
      </div>

      <!-- Inline Link Google Re-auth Box -->
      <div v-if="showLinkFlow" class="rounded-xl border border-border bg-canvas p-4 space-y-3">
        <p class="text-xs font-semibold text-navy">Xác thực tài khoản trước khi liên kết Google</p>
        <div v-if="status.coMatKhau" class="max-w-sm space-y-1">
          <label for="link-google-pwd" class="block text-xs font-medium text-slate-700">
            Mật khẩu hiện tại
          </label>
          <input
            id="link-google-pwd"
            v-model="linkPassword"
            type="password"
            autocomplete="current-password"
            placeholder="Nhập mật khẩu hiện tại"
            class="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-teal focus:outline-none"
          />
        </div>
        <div ref="linkGoogleContainer" class="min-h-[44px]" />
        <p v-if="linkBusy" class="text-xs text-muted">Đang xác minh và liên kết với Google…</p>
      </div>

      <!-- Inline Unlink Google Confirmation Box -->
      <div v-if="showUnlinkFlow && status.coMatKhau" class="rounded-xl border border-border bg-canvas p-4 space-y-3">
        <p class="text-xs font-semibold text-navy">Xác nhận hủy liên kết tài khoản Google</p>
        <div class="max-w-sm space-y-1">
          <label for="unlink-google-pwd" class="block text-xs font-medium text-slate-700">
            Nhập mật khẩu hiện tại để xác nhận
          </label>
          <input
            id="unlink-google-pwd"
            v-model="unlinkPassword"
            type="password"
            autocomplete="current-password"
            placeholder="Mật khẩu hiện tại"
            class="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-teal focus:outline-none"
          />
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            :disabled="unlinkBusy"
            class="ui-button ui-button--primary ui-button--sm"
            @click="handleUnlink"
          >
            {{ unlinkBusy ? 'Đang xử lý…' : 'Xác nhận hủy liên kết' }}
          </button>
          <button
            type="button"
            class="ui-button ui-button--outline ui-button--sm"
            @click="showUnlinkFlow = false; unlinkPassword = ''"
          >
            Hủy
          </button>
        </div>
      </div>

      <!-- Inline Setup Password Box (for passwordless Google users) -->
      <div v-if="showSetupPasswordFlow && !status.coMatKhau" class="rounded-xl border border-border bg-canvas p-4 space-y-3">
        <p class="text-xs font-semibold text-navy">Thiết lập mật khẩu mới (cần xác thực lại bằng Google)</p>
        <div class="grid max-w-lg gap-3 sm:grid-cols-2">
          <div class="space-y-1">
            <label for="setup-pwd-new" class="block text-xs font-medium text-slate-700">Mật khẩu mới</label>
            <input
              id="setup-pwd-new"
              v-model="setupNewPassword"
              type="password"
              autocomplete="new-password"
              placeholder="Tối thiểu 8 ký tự"
              class="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-teal focus:outline-none"
            />
          </div>
          <div class="space-y-1">
            <label for="setup-pwd-confirm" class="block text-xs font-medium text-slate-700">Xác nhận mật khẩu</label>
            <input
              id="setup-pwd-confirm"
              v-model="setupConfirmPassword"
              type="password"
              autocomplete="new-password"
              placeholder="Nhập lại mật khẩu"
              class="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-teal focus:outline-none"
            />
          </div>
        </div>
        <div ref="setupGoogleContainer" class="min-h-[44px]" />
        <p v-if="setupBusy" class="text-xs text-muted">Đang xác thực lại Google và lưu mật khẩu…</p>
      </div>
    </div>
  </section>
</template>
