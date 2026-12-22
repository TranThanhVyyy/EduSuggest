<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import {
  ArrowLeft,
  ArrowRight,
  ChartNoAxesCombined,
  CheckCircle2,
  ChevronDown,
  Eye,
  EyeOff,
  LoaderCircle,
  PlayCircle,
  ShieldCheck,
} from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import { getRoleLandingRouteName, loginAccount, registerAccount } from '@/service/authService'
import {
  completeGoogleRegistration,
  confirmGoogleExistingLink,
  fetchGoogleAuthConfig,
  renderOfficialGoogleButton,
  requestGoogleChallenge,
  signInWithGoogleCredential,
} from '@/service/googleAuthService'

const route = useRoute()
const router = useRouter()
const isRegister = computed(() => route.name === 'register')
const passwordVisible = ref(false)
const confirmVisible = ref(false)
const showTerms = ref(false)
const submitting = ref(false)
const attempted = ref(false)
const errors = reactive({})
const message = ref('')
const successMessage = ref(false)

// Google Identity Services state (strictly activated only when Backend reports enabled + real Client ID)
const googleConfig = ref({ enabled: false, clientId: null })
const googleBtnRef = ref(null)
const googleNonce = ref('')
const googleBusy = ref(false)
const googleStep = ref('idle') // 'idle' | 'register' | 'link'
const googlePending = reactive({
  registrationToken: '',
  linkToken: '',
  email: '',
  maskedUsername: '',
  fullName: '',
  username: '',
  phone: '',
  password: '',
  agree: false,
})

const form = reactive({
  username: '',
  fullName: '',
  email: '',
  phone: '',
  password: '',
  confirmPassword: '',
  agree: false,
})

const VALUE_HIGHLIGHTS = [
  { icon: ShieldCheck, label: 'Khóa học kiểm duyệt chuyên môn' },
  { icon: PlayCircle, label: 'Video bài giảng trực tiếp & kiểm tra' },
  { icon: ChartNoAxesCombined, label: 'Gợi ý lộ trình học tập cá nhân hóa' },
]

if (route.query.authError === 'unavailable') {
  attempted.value = true
  message.value = 'Không thể xác minh phiên đăng nhập hiện tại. Vui lòng kiểm tra kết nối và thử lại.'
}

async function redirectAfterAuth(user) {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    await router.replace(redirect)
  } else {
    await router.replace({ name: getRoleLandingRouteName(user) })
  }
}

async function initGoogleButton() {
  if (!googleConfig.value.enabled || !googleConfig.value.clientId || googleStep.value !== 'idle') return
  try {
    const ch = await requestGoogleChallenge()
    googleNonce.value = ch.nonce
    await nextTick()
    if (!googleBtnRef.value) return
    await renderOfficialGoogleButton(googleBtnRef.value, {
      clientId: googleConfig.value.clientId,
      nonce: googleNonce.value,
      text: 'continue_with',
      onCredential: handleGoogleCredential,
    })
  } catch (err) {
    message.value = err?.message || 'Dịch vụ đăng nhập Google hiện tạm thời không khả dụng.'
  }
}

async function handleGoogleCredential(credential) {
  if (googleBusy.value) return
  googleBusy.value = true
  message.value = ''
  successMessage.value = false
  Object.keys(errors).forEach((k) => delete errors[k])
  try {
    const res = await signInWithGoogleCredential(credential, googleNonce.value)
    if (res.status === 'AUTHENTICATED' && res.user) {
      await redirectAfterAuth(res.user)
      return
    }
    if (res.status === 'NEEDS_REGISTRATION') {
      googlePending.registrationToken = res.registrationToken
      googlePending.email = res.email
      googlePending.fullName = res.hoTen || ''
      googlePending.username = res.tenTaiKhoanGoiY || ''
      googlePending.phone = ''
      googlePending.agree = false
      googleStep.value = 'register'
      return
    }
    if (res.status === 'NEEDS_LINK_CONFIRMATION') {
      googlePending.linkToken = res.linkToken
      googlePending.email = res.email
      googlePending.maskedUsername = res.maskedUsername || ''
      googlePending.username = ''
      googlePending.password = ''
      googleStep.value = 'link'
      return
    }
  } catch (err) {
    message.value = err?.response?.data?.detail || 'Không thể xác thực bằng Google. Vui lòng thử lại.'
    initGoogleButton()
  } finally {
    googleBusy.value = false
  }
}

async function submitGoogleRegister() {
  if (googleBusy.value) return
  Object.keys(errors).forEach((k) => delete errors[k])
  message.value = ''
  const uname = googlePending.username.trim().toLowerCase()
  if (!googlePending.fullName.trim()) errors.fullName = 'Vui lòng nhập họ và tên.'
  if (!uname || !/^[a-z0-9._-]{3,50}$/.test(uname)) {
    errors.username = 'Gồm 3–50 ký tự chữ không dấu, số, dấu chấm, gạch dưới hoặc gạch ngang.'
  }
  if (!googlePending.agree) errors.agree = 'Bạn cần đồng ý điều khoản sử dụng để tạo tài khoản.'
  if (Object.keys(errors).length > 0) return

  googleBusy.value = true
  try {
    const user = await completeGoogleRegistration({
      registrationToken: googlePending.registrationToken,
      tenTaiKhoan: uname,
      hoTen: googlePending.fullName.trim(),
      soDienThoai: googlePending.phone.trim() || null,
      dongYDieuKhoan: googlePending.agree,
    })
    await redirectAfterAuth(user)
  } catch (err) {
    message.value = err?.response?.data?.detail || 'Không thể hoàn tất đăng ký bằng Google.'
  } finally {
    googleBusy.value = false
  }
}

async function submitGoogleLinkConfirm() {
  if (googleBusy.value) return
  Object.keys(errors).forEach((k) => delete errors[k])
  message.value = ''
  if (!googlePending.username.trim()) errors.username = 'Vui lòng nhập tên tài khoản hiện tại.'
  if (!googlePending.password) errors.password = 'Vui lòng nhập mật khẩu hiện tại.'
  if (Object.keys(errors).length > 0) return

  googleBusy.value = true
  try {
    const user = await confirmGoogleExistingLink({
      linkToken: googlePending.linkToken,
      tenTaiKhoan: googlePending.username.trim().toLowerCase(),
      matKhau: googlePending.password,
    })
    await redirectAfterAuth(user)
  } catch (err) {
    message.value = err?.response?.data?.detail || 'Không thể xác thực và liên kết tài khoản.'
  } finally {
    googleBusy.value = false
  }
}

function handleGoogleUnconfiguredClick() {
  message.value = 'Đăng nhập bằng Google hiện chưa được kích hoạt. Vui lòng cấu hình Google Client ID trong tệp .env của máy chủ.'
  successMessage.value = false
}

function resetGoogleFlow() {
  googleStep.value = 'idle'
  message.value = ''
  Object.keys(errors).forEach((k) => delete errors[k])
  nextTick(() => initGoogleButton())
}

onMounted(async () => {
  googleConfig.value = await fetchGoogleAuthConfig()
  if (googleConfig.value.enabled) {
    await initGoogleButton()
  }
})

watch(
  () => route.name,
  (name, previousName) => {
    const justRegistered = previousName === 'register' && name === 'login' && successMessage.value
    Object.keys(errors).forEach((key) => delete errors[key])
    form.fullName = ''
    form.email = ''
    form.phone = ''
    form.password = ''
    form.confirmPassword = ''
    form.agree = false
    showTerms.value = false
    googleStep.value = 'idle'
    if (justRegistered) {
      nextTick(() => initGoogleButton())
      return
    }

    form.username = ''
    attempted.value = false
    message.value = ''
    successMessage.value = false
    passwordVisible.value = false
    confirmVisible.value = false
    nextTick(() => initGoogleButton())
  },
)

function clearFieldError(field) {
  if (errors[field]) delete errors[field]
}

function validate() {
  Object.keys(errors).forEach((key) => delete errors[key])
  message.value = ''
  successMessage.value = false

  const username = form.username.trim()
  if (!username) errors.username = 'Vui lòng nhập tên tài khoản.'
  else if (!/^[A-Za-z0-9._-]{3,50}$/.test(username)) {
    errors.username = 'Gồm 3–50 ký tự chữ không dấu, số, dấu chấm, gạch dưới hoặc gạch ngang.'
  }

  if (isRegister.value) {
    if (!form.fullName.trim()) errors.fullName = 'Vui lòng nhập họ và tên.'
    else if (form.fullName.trim().length > 255) errors.fullName = 'Họ và tên tối đa 255 ký tự.'

    if (!form.email.trim()) errors.email = 'Vui lòng nhập địa chỉ email.'
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      errors.email = 'Địa chỉ email chưa đúng định dạng.'
    }

    if (form.phone.trim().length > 20) errors.phone = 'Số điện thoại tối đa 20 ký tự.'
  }

  if (!form.password) errors.password = 'Vui lòng nhập mật khẩu.'
  else if (isRegister.value && form.password.length < 8) {
    errors.password = 'Mật khẩu cần tối thiểu 8 ký tự.'
  } else if (form.password.length > 128) {
    errors.password = 'Mật khẩu tối đa 128 ký tự.'
  }

  if (isRegister.value && form.password !== form.confirmPassword) {
    errors.confirmPassword = 'Mật khẩu xác nhận chưa khớp.'
  }
  if (isRegister.value && !form.agree) {
    errors.agree = 'Bạn cần đồng ý điều khoản sử dụng để tiếp tục.'
  }
  return Object.keys(errors).length === 0
}

function displayApiError(error) {
  const status = error.response?.status
  const detail = error.response?.data?.detail
  if (status === 401) {
    message.value = 'Tên tài khoản hoặc mật khẩu không chính xác.'
    return
  }
  if (status === 409) {
    const conflict = String(detail || '').toLowerCase()
    if (conflict.includes('username') || conflict.includes('tài khoản')) {
      errors.username = 'Tên tài khoản này đã được sử dụng.'
    } else if (conflict.includes('email')) {
      errors.email = 'Email này đã được đăng ký.'
    } else {
      message.value = 'Tên tài khoản hoặc email đã được sử dụng.'
    }
    return
  }
  if (status === 422 && Array.isArray(detail)) {
    const messages = {
      tenTaiKhoan: 'Tên tài khoản không hợp lệ (3–50 ký tự chữ không dấu, số, ., _, -).',
      hoTen: 'Họ và tên không hợp lệ.',
      email: 'Địa chỉ email chưa đúng định dạng.',
      soDienThoai: 'Số điện thoại tối đa 20 ký tự.',
      matKhau: 'Mật khẩu cần tối thiểu 8 ký tự.',
    }
    const fieldNames = {
      tenTaiKhoan: 'username',
      hoTen: 'fullName',
      soDienThoai: 'phone',
      matKhau: 'password',
    }
    let mappedError = false
    for (const issue of detail) {
      const field = issue.loc?.[issue.loc.length - 1]
      if (messages[field]) {
        errors[fieldNames[field] || field] = messages[field]
        mappedError = true
      }
    }
    if (!mappedError) message.value = 'Vui lòng kiểm tra lại thông tin đã nhập.'
    return
  }
  if (status === 503) {
    message.value = 'Dịch vụ xác thực tạm thời chưa sẵn sàng. Vui lòng thử lại sau.'
    return
  }
  message.value = 'Không thể kết nối máy chủ. Vui lòng thử lại.'
}

async function submit() {
  if (submitting.value) return
  attempted.value = true
  message.value = ''
  successMessage.value = false
  if (!validate()) return

  submitting.value = true
  try {
    if (isRegister.value) {
      const createdUser = await registerAccount(form)
      form.username = createdUser.tenTaiKhoan
      message.value = 'Tạo tài khoản thành công. Vui lòng đăng nhập.'
      successMessage.value = true
      form.password = ''
      form.confirmPassword = ''
      await router.replace({ name: 'login' })
      return
    }

    const user = await loginAccount(form.username.trim(), form.password)
    await redirectAfterAuth(user)
  } catch (error) {
    displayApiError(error)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div
    class="auth-v4-root relative min-h-screen overflow-x-clip bg-[#060E17] text-white selection:bg-[#2DD4BF]/25 selection:text-[#CCFBF1] lg:grid lg:h-dvh lg:min-h-0 lg:grid-cols-[46%_54%] lg:overflow-hidden"
  >
    <!-- Ultra-Modern Architectural Ambient Backdrop (Subtle Masked Grid + Soft Teal Aura) -->
    <div class="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      <!-- Base deep gradient -->
      <div
        class="absolute inset-0"
        style="background: radial-gradient(ellipse 80% 70% at 18% 12%, rgba(13, 148, 136, 0.16) 0%, transparent 60%), radial-gradient(ellipse 65% 65% at 82% 84%, rgba(45, 212, 191, 0.13) 0%, transparent 58%), linear-gradient(145deg, #060E17 0%, #091523 52%, #071924 100%);"
      />
      <!-- Fine architectural grid with soft radial fade -->
      <div class="auth-v4-grid absolute inset-0" />
      <!-- Subtle diagonal light beam -->
      <svg class="absolute inset-0 h-full w-full opacity-80" viewBox="0 0 1440 900" fill="none" preserveAspectRatio="xMidYMid slice">
        <defs>
          <linearGradient id="v4Beam" x1="0%" y1="100%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#0D9488" stop-opacity="0" />
            <stop offset="45%" stop-color="#2DD4BF" stop-opacity="0.32" />
            <stop offset="100%" stop-color="#2DD4BF" stop-opacity="0" />
          </linearGradient>
        </defs>
        <path d="M -80 740 Q 420 420 1520 80" stroke="url(#v4Beam)" stroke-width="1.25" />
        <circle cx="520" cy="402" r="3.5" fill="#2DD4BF" fill-opacity="0.75" />
        <circle cx="520" cy="402" r="14" stroke="#2DD4BF" stroke-opacity="0.22" stroke-width="1" />
      </svg>
    </div>

    <!-- LEFT 46%: EDITORIAL BRAND ZONE (Desktop Only) -->
    <aside class="relative z-10 hidden h-full min-h-0 lg:flex" aria-label="Thương hiệu EduSuggest-UTE">
      <div class="relative flex h-full w-full flex-col justify-between px-10 py-9 xl:px-14 xl:py-11">
        <!-- Top-Left Brand Lockup (Links to Home) -->
        <RouterLink
          :to="{ name: 'home' }"
          aria-label="Về trang chủ EduSuggest-UTE"
          class="inline-flex w-fit items-center gap-3 rounded-xl transition-opacity duration-150 hover:opacity-85 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/60 focus-visible:ring-offset-2 focus-visible:ring-offset-[#060E17]"
        >
          <svg class="size-8 shrink-0" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <rect x="1" y="1" width="30" height="30" rx="9" fill="#0D9488" />
            <path d="M9.5 13L16 9.6L22.5 13L16 16.4L9.5 13Z" fill="#FFFFFF" />
            <path d="M11 16.6V20.2C11 21.1 13.1 22.4 16 22.4C18.9 22.4 21 21.1 21 20.2V16.6L16 19.2L11 16.6Z" fill="#CCFBF1" />
          </svg>
          <span class="text-[16px] font-semibold tracking-[-0.02em] text-white">EduSuggest-UTE</span>
        </RouterLink>

        <!-- Center/Bottom Editorial Copy + Clean Single-Line Value List -->
        <div class="my-auto max-w-[440px] space-y-6">
          <div class="space-y-4">
            <h1 class="font-display text-[42px] font-semibold leading-[1.06] tracking-[-0.035em] text-white xl:text-[50px]">
              Học đúng hướng.<br />
              <span class="bg-gradient-to-r from-[#5EEAD4] via-[#2DD4BF] to-[#0D9488] bg-clip-text text-transparent">
                Tiến xa hơn.
              </span>
            </h1>
            <p class="max-w-[38ch] text-[15px] leading-[1.65] text-slate-400">
              Nền tảng học tập trực tuyến với khóa học chất lượng và lộ trình phù hợp dành riêng cho bạn.
            </p>
          </div>

          <ul class="space-y-2.5 pt-2" aria-label="Giá trị cốt lõi của EduSuggest-UTE">
            <li
              v-for="item in VALUE_HIGHLIGHTS"
              :key="item.label"
              class="flex items-center gap-3 text-[13.5px] text-slate-300"
            >
              <span class="flex size-7 shrink-0 items-center justify-center rounded-lg border border-white/[0.08] bg-white/[0.04] text-[#2DD4BF]">
                <component :is="item.icon" :size="14" aria-hidden="true" />
              </span>
              <span>{{ item.label }}</span>
            </li>
          </ul>
        </div>

        <!-- Minimal Footer -->
        <div class="flex items-center justify-between border-t border-white/[0.08] pt-5 text-[12.5px] text-slate-500">
          <span>© EduSuggest-UTE</span>
          <span>Nền tảng học tập trực tuyến</span>
        </div>
      </div>
    </aside>

    <!-- RIGHT 54%: SLEEK OBSIDIAN GLASS AUTH WORKSPACE -->
    <main class="relative z-10 flex min-h-screen flex-col justify-center px-4 py-6 sm:px-6 lg:h-full lg:min-h-0 lg:overflow-y-auto lg:px-10 lg:py-6 xl:px-14">
      <!-- Compact Mobile Brand Header (Links to Home) -->
      <header class="mx-auto mb-5 flex w-full max-w-[460px] items-center justify-between lg:hidden">
        <RouterLink
          :to="{ name: 'home' }"
          aria-label="Về trang chủ EduSuggest-UTE"
          class="inline-flex items-center gap-2.5 rounded-xl transition-opacity duration-150 hover:opacity-85 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/50"
        >
          <svg class="size-8 shrink-0" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <rect x="1" y="1" width="30" height="30" rx="9" fill="#0D9488" />
            <path d="M9.5 13L16 9.6L22.5 13L16 16.4L9.5 13Z" fill="#FFFFFF" />
            <path d="M11 16.6V20.2C11 21.1 13.1 22.4 16 22.4C18.9 22.4 21 21.1 21 20.2V16.6L16 19.2L11 16.6Z" fill="#CCFBF1" />
          </svg>
          <span class="text-[15.5px] font-semibold tracking-[-0.015em] text-white">EduSuggest-UTE</span>
        </RouterLink>
      </header>

      <!-- Centered Obsidian Glass Auth Card -->
      <div
        class="mx-auto my-auto w-full transition-[max-width] duration-200 ease-out"
        :class="isRegister ? 'max-w-[500px]' : 'max-w-[430px]'"
      >
        <div class="auth-v4-card rounded-[22px] border border-white/[0.1] bg-[#0B1724]/80 p-6 backdrop-blur-2xl sm:p-8">
          <Transition name="auth-fade" mode="out-in">
            <!-- GOOGLE STEP A: First-Time Registration Confirmation -->
            <div v-if="googleStep === 'register'" key="google-register">
              <button
                type="button"
                class="mb-4 inline-flex items-center gap-1.5 text-[13px] font-medium text-slate-400 transition-colors hover:text-white"
                @click="resetGoogleFlow"
              >
                <ArrowLeft :size="15" aria-hidden="true" />
                <span>Quay lại</span>
              </button>

              <div class="mb-5 space-y-1">
                <h2 class="font-display text-[25px] font-semibold leading-[1.2] tracking-[-0.025em] text-white">
                  Hoàn tất đăng ký
                </h2>
                <p class="text-[13.5px] text-slate-400">
                  Xác nhận thông tin học viên liên kết với <strong class="font-medium text-white">{{ googlePending.email }}</strong>.
                </p>
              </div>

              <div v-if="message" role="alert" class="mb-4 rounded-[10px] border border-red-400/30 bg-red-500/10 px-3.5 py-2.5 text-[13px] text-red-200">
                {{ message }}
              </div>

              <form class="space-y-3" novalidate @submit.prevent="submitGoogleRegister">
                <div class="grid gap-3 sm:grid-cols-2">
                  <div class="space-y-1">
                    <label for="g-fullname" class="block text-[13px] font-medium text-slate-300">Họ và tên</label>
                    <input id="g-fullname" v-model="googlePending.fullName" type="text" class="auth-v4-input" :class="errors.fullName ? 'auth-v4-input--error' : ''" />
                    <p v-if="errors.fullName" class="text-[12px] text-red-400">{{ errors.fullName }}</p>
                  </div>

                  <div class="space-y-1">
                    <label for="g-username" class="block text-[13px] font-medium text-slate-300">Tên tài khoản</label>
                    <input id="g-username" v-model="googlePending.username" type="text" autocapitalize="none" spellcheck="false" class="auth-v4-input" :class="errors.username ? 'auth-v4-input--error' : ''" />
                    <p v-if="errors.username" class="text-[12px] text-red-400">{{ errors.username }}</p>
                  </div>
                </div>

                <div class="space-y-1">
                  <label for="g-phone" class="block text-[13px] font-medium text-slate-300">
                    Số điện thoại <span class="font-normal text-slate-500">(tùy chọn)</span>
                  </label>
                  <input id="g-phone" v-model="googlePending.phone" type="tel" spellcheck="false" placeholder="0901234567" class="auth-v4-input" />
                </div>

                <div class="space-y-2 pt-0.5">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <label class="inline-flex items-center gap-2 text-[13px] text-slate-300 cursor-pointer">
                      <input v-model="googlePending.agree" type="checkbox" class="size-4 rounded border-white/20 bg-white/5 accent-[#2DD4BF]" />
                      <span>Tôi đồng ý với điều khoản sử dụng</span>
                    </label>
                    <button
                      type="button"
                      class="inline-flex items-center gap-1 text-[12.5px] font-medium text-[#2DD4BF] hover:text-[#5EEAD4]"
                      @click="showTerms = !showTerms"
                    >
                      <span>Xem điều khoản</span>
                      <ChevronDown :size="13" :class="showTerms ? 'rotate-180' : ''" aria-hidden="true" />
                    </button>
                  </div>
                  <div v-if="showTerms" class="rounded-[10px] border border-white/[0.08] bg-white/[0.03] p-3 text-[12.5px] leading-relaxed text-slate-300 space-y-1">
                    <p class="font-medium text-white">Quy định tài khoản học viên EduSuggest-UTE</p>
                    <p>1. Tài khoản được cấp quyền Học viên mặc định; không bắt buộc tạo mật khẩu nếu chỉ đăng nhập qua Google.</p>
                    <p>2. Học viên cam kết bảo mật tài khoản và không chia sẻ trái phép học liệu nội bộ.</p>
                  </div>
                  <p v-if="errors.agree" class="text-[12px] text-red-400">{{ errors.agree }}</p>
                </div>

                <button
                  type="submit"
                  :disabled="googleBusy"
                  class="auth-v4-submit mt-1 flex h-[44px] w-full items-center justify-center gap-2 rounded-[10px] bg-white px-5 text-[14.5px] font-semibold text-[#060E17] hover:bg-slate-100 active:scale-[0.985] disabled:opacity-60"
                >
                  <LoaderCircle v-if="googleBusy" :size="17" class="animate-spin" aria-hidden="true" />
                  <span>{{ googleBusy ? 'Đang tạo tài khoản…' : 'Hoàn tất đăng ký' }}</span>
                  <ArrowRight v-if="!googleBusy" :size="15" aria-hidden="true" />
                </button>
              </form>
            </div>

            <!-- GOOGLE STEP B: Existing Account Explicit Link Confirmation -->
            <div v-else-if="googleStep === 'link'" key="google-link">
              <button
                type="button"
                class="mb-4 inline-flex items-center gap-1.5 text-[13px] font-medium text-slate-400 transition-colors hover:text-white"
                @click="resetGoogleFlow"
              >
                <ArrowLeft :size="15" aria-hidden="true" />
                <span>Quay lại</span>
              </button>

              <div class="mb-5 space-y-2">
                <span class="inline-flex items-center gap-1.5 rounded-full border border-[#2DD4BF]/25 bg-[#2DD4BF]/10 px-3 py-1 text-[12px] font-medium text-[#5EEAD4]">
                  <ShieldCheck :size="13" aria-hidden="true" />
                  <span>Xác minh chủ sở hữu tài khoản</span>
                </span>
                <h2 class="font-display text-[25px] font-semibold leading-[1.2] tracking-[-0.025em] text-white">
                  Liên kết với Google
                </h2>
                <p class="text-[13.5px] leading-relaxed text-slate-400">
                  Email <strong class="font-medium text-white">{{ googlePending.email }}</strong> đã tồn tại trên EduSuggest-UTE
                  <span v-if="googlePending.maskedUsername"> (tài khoản {{ googlePending.maskedUsername }})</span>.
                  Nhập mật khẩu tài khoản hiện tại để xác nhận liên kết và bảo toàn toàn bộ dữ liệu.
                </p>
              </div>

              <div v-if="message" role="alert" class="mb-4 rounded-[10px] border border-red-400/30 bg-red-500/10 px-3.5 py-2.5 text-[13px] text-red-200">
                {{ message }}
              </div>

              <form class="space-y-3" novalidate @submit.prevent="submitGoogleLinkConfirm">
                <div class="space-y-1">
                  <label for="gl-username" class="block text-[13px] font-medium text-slate-300">Tên tài khoản hiện tại</label>
                  <input id="gl-username" v-model="googlePending.username" type="text" autocapitalize="none" spellcheck="false" placeholder="Nhập tên tài khoản" class="auth-v4-input" :class="errors.username ? 'auth-v4-input--error' : ''" />
                  <p v-if="errors.username" class="text-[12px] text-red-400">{{ errors.username }}</p>
                </div>

                <div class="space-y-1">
                  <label for="gl-password" class="block text-[13px] font-medium text-slate-300">Mật khẩu hiện tại</label>
                  <input id="gl-password" v-model="googlePending.password" type="password" autocomplete="current-password" placeholder="Nhập mật khẩu" class="auth-v4-input" :class="errors.password ? 'auth-v4-input--error' : ''" />
                  <p v-if="errors.password" class="text-[12px] text-red-400">{{ errors.password }}</p>
                </div>

                <button
                  type="submit"
                  :disabled="googleBusy"
                  class="auth-v4-submit mt-1 flex h-[44px] w-full items-center justify-center gap-2 rounded-[10px] bg-white px-5 text-[14.5px] font-semibold text-[#060E17] hover:bg-slate-100 active:scale-[0.985] disabled:opacity-60"
                >
                  <LoaderCircle v-if="googleBusy" :size="17" class="animate-spin" aria-hidden="true" />
                  <span>{{ googleBusy ? 'Đang xác minh…' : 'Xác nhận và liên kết Google' }}</span>
                  <ArrowRight v-if="!googleBusy" :size="15" aria-hidden="true" />
                </button>
              </form>
            </div>

            <!-- STANDARD LOGIN / REGISTER PANEL -->
            <div v-else :key="isRegister ? 'register' : 'login'">
              <!-- Title & Short Description -->
              <div class="mb-5 space-y-1">
                <h2 class="font-display text-[26px] font-semibold leading-[1.18] tracking-[-0.025em] text-white sm:text-[28px]">
                  {{ isRegister ? 'Tạo tài khoản' : 'Đăng nhập' }}
                </h2>
                <p class="text-[13.5px] leading-snug text-slate-400">
                  {{
                    isRegister
                      ? 'Đăng ký tài khoản học viên EduSuggest-UTE.'
                      : 'Chào mừng trở lại. Tiếp tục lộ trình học tập của bạn.'
                  }}
                </p>
              </div>

              <!-- Alert / Success Banner -->
              <div
                v-if="message"
                role="alert"
                class="mb-4 flex items-start gap-2 rounded-[10px] border px-3.5 py-2.5 text-[13px] leading-snug"
                :class="
                  successMessage
                    ? 'border-[#2DD4BF]/30 bg-[#2DD4BF]/10 text-[#99F6E4]'
                    : 'border-red-400/30 bg-red-500/10 text-red-200'
                "
              >
                <CheckCircle2 v-if="successMessage" :size="15" class="mt-0.5 shrink-0" aria-hidden="true" />
                <span>{{ message }}</span>
              </div>

              <!-- Auth Form -->
              <form class="space-y-3" novalidate @submit.prevent="submit">
                <!-- REGISTER: 2-col Full Name + Username -->
                <div v-if="isRegister" class="grid gap-3 sm:grid-cols-2">
                  <div class="space-y-1">
                    <label for="auth-fullname" class="block text-[13px] font-medium text-slate-300">
                      Họ và tên
                    </label>
                    <input
                      id="auth-fullname"
                      v-model="form.fullName"
                      type="text"
                      autocomplete="name"
                      spellcheck="false"
                      placeholder="Nguyễn Minh Anh"
                      :aria-invalid="Boolean(errors.fullName)"
                      class="auth-v4-input"
                      :class="errors.fullName ? 'auth-v4-input--error' : ''"
                      @input="clearFieldError('fullName')"
                    />
                    <p v-if="errors.fullName" class="text-[12px] text-red-400">{{ errors.fullName }}</p>
                  </div>

                  <div class="space-y-1">
                    <label for="register-username" class="block text-[13px] font-medium text-slate-300">
                      Tên tài khoản
                    </label>
                    <input
                      id="register-username"
                      v-model="form.username"
                      name="register_username"
                      type="text"
                      autocomplete="off"
                      autocapitalize="none"
                      spellcheck="false"
                      placeholder="minhanhute"
                      :aria-invalid="Boolean(errors.username)"
                      class="auth-v4-input"
                      :class="errors.username ? 'auth-v4-input--error' : ''"
                      @input="clearFieldError('username')"
                    />
                    <p v-if="errors.username" class="text-[12px] text-red-400">{{ errors.username }}</p>
                  </div>
                </div>

                <!-- LOGIN: Username -->
                <div v-else class="space-y-1">
                  <label for="auth-username" class="block text-[13px] font-medium text-slate-300">
                    Tên tài khoản
                  </label>
                  <input
                    id="auth-username"
                    v-model="form.username"
                    type="text"
                    autocomplete="username"
                    autocapitalize="none"
                    spellcheck="false"
                    placeholder="Nhập tên tài khoản"
                    :aria-invalid="Boolean(errors.username)"
                    class="auth-v4-input"
                    :class="errors.username ? 'auth-v4-input--error' : ''"
                    @input="clearFieldError('username')"
                  />
                  <p v-if="errors.username" class="text-[12px] text-red-400">{{ errors.username }}</p>
                </div>

                <!-- REGISTER: 2-col Email + Phone -->
                <div v-if="isRegister" class="grid gap-3 sm:grid-cols-2">
                  <div class="space-y-1">
                    <label for="auth-email" class="block text-[13px] font-medium text-slate-300">
                      Email
                    </label>
                    <input
                      id="auth-email"
                      v-model="form.email"
                      type="email"
                      autocomplete="email"
                      spellcheck="false"
                      placeholder="ute@gmail.com"
                      :aria-invalid="Boolean(errors.email)"
                      class="auth-v4-input"
                      :class="errors.email ? 'auth-v4-input--error' : ''"
                      @input="clearFieldError('email')"
                    />
                    <p v-if="errors.email" class="text-[12px] text-red-400">{{ errors.email }}</p>
                  </div>

                  <div class="space-y-1">
                    <label for="auth-phone" class="block text-[13px] font-medium text-slate-300">
                      Số điện thoại <span class="font-normal text-slate-500">(tùy chọn)</span>
                    </label>
                    <input
                      id="auth-phone"
                      v-model="form.phone"
                      type="tel"
                      autocomplete="tel"
                      spellcheck="false"
                      placeholder="0901234567"
                      :aria-invalid="Boolean(errors.phone)"
                      class="auth-v4-input"
                      :class="errors.phone ? 'auth-v4-input--error' : ''"
                      @input="clearFieldError('phone')"
                    />
                    <p v-if="errors.phone" class="text-[12px] text-red-400">{{ errors.phone }}</p>
                  </div>
                </div>

                <!-- Password (+ Confirm Password on Register) -->
                <div :class="isRegister ? 'grid gap-3 sm:grid-cols-2' : ''">
                  <div class="space-y-1">
                    <label for="auth-password" class="block text-[13px] font-medium text-slate-300">
                      Mật khẩu
                    </label>
                    <div class="relative">
                      <input
                        id="auth-password"
                        v-model="form.password"
                        :type="passwordVisible ? 'text' : 'password'"
                        :autocomplete="isRegister ? 'new-password' : 'current-password'"
                        :placeholder="isRegister ? 'Tối thiểu 8 ký tự' : 'Nhập mật khẩu'"
                        :aria-invalid="Boolean(errors.password)"
                        class="auth-v4-input pr-11"
                        :class="errors.password ? 'auth-v4-input--error' : ''"
                        @input="clearFieldError('password')"
                      />
                      <button
                        type="button"
                        class="absolute right-1.5 top-1/2 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-white/[0.08] hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/50"
                        :aria-label="passwordVisible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'"
                        @click="passwordVisible = !passwordVisible"
                      >
                        <EyeOff v-if="passwordVisible" :size="16" aria-hidden="true" />
                        <Eye v-else :size="16" aria-hidden="true" />
                      </button>
                    </div>
                    <p v-if="errors.password" class="text-[12px] text-red-400">{{ errors.password }}</p>
                  </div>

                  <div v-if="isRegister" class="space-y-1">
                    <label for="auth-confirm-password" class="block text-[13px] font-medium text-slate-300">
                      Xác nhận mật khẩu
                    </label>
                    <div class="relative">
                      <input
                        id="auth-confirm-password"
                        v-model="form.confirmPassword"
                        :type="confirmVisible ? 'text' : 'password'"
                        autocomplete="new-password"
                        placeholder="Nhập lại mật khẩu"
                        :aria-invalid="Boolean(errors.confirmPassword)"
                        class="auth-v4-input pr-11"
                        :class="errors.confirmPassword ? 'auth-v4-input--error' : ''"
                        @input="clearFieldError('confirmPassword')"
                      />
                      <button
                        type="button"
                        class="absolute right-1.5 top-1/2 flex size-8 -translate-y-1/2 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-white/[0.08] hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/50"
                        :aria-label="confirmVisible ? 'Ẩn mật khẩu xác nhận' : 'Hiện mật khẩu xác nhận'"
                        @click="confirmVisible = !confirmVisible"
                      >
                        <EyeOff v-if="confirmVisible" :size="16" aria-hidden="true" />
                        <Eye v-else :size="16" aria-hidden="true" />
                      </button>
                    </div>
                    <p v-if="errors.confirmPassword" class="text-[12px] text-red-400">{{ errors.confirmPassword }}</p>
                  </div>
                </div>

                <!-- Register Terms Disclosure -->
                <div v-if="isRegister" class="space-y-1.5 pt-0.5">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <label class="inline-flex items-center gap-2 text-[13px] text-slate-300 cursor-pointer">
                      <input
                        v-model="form.agree"
                        type="checkbox"
                        class="size-4 rounded border-white/20 bg-white/5 accent-[#2DD4BF] focus:ring-2 focus:ring-[#2DD4BF]/30"
                        @change="clearFieldError('agree')"
                      />
                      <span>Tôi đồng ý với điều khoản sử dụng</span>
                    </label>

                    <button
                      type="button"
                      class="inline-flex items-center gap-1 text-[12.5px] font-medium text-[#2DD4BF] transition-colors hover:text-[#5EEAD4] rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/40"
                      :aria-expanded="showTerms"
                      @click="showTerms = !showTerms"
                    >
                      <span>Xem điều khoản</span>
                      <ChevronDown
                        :size="13"
                        class="transition-transform duration-150"
                        :class="showTerms ? 'rotate-180' : ''"
                        aria-hidden="true"
                      />
                    </button>
                  </div>

                  <div
                    v-if="showTerms"
                    class="rounded-[10px] border border-white/[0.08] bg-white/[0.03] p-3 text-[12.5px] leading-relaxed text-slate-300 space-y-1"
                  >
                    <p class="font-medium text-white">Quy định tài khoản học viên EduSuggest-UTE</p>
                    <p>1. Tài khoản đăng ký mới được cấp vai trò Học viên để học khóa học, làm bài kiểm tra và đánh giá khóa học sau khi đạt đủ tiến độ.</p>
                    <p>2. Học viên cam kết bảo mật thông tin đăng nhập và không chia sẻ trái phép học liệu trả phí hoặc video bài giảng nội bộ.</p>
                  </div>

                  <p v-if="errors.agree" class="text-[12px] text-red-400">{{ errors.agree }}</p>
                </div>

                <!-- Primary CTA (High-Contrast Crisp White — Vercel/Linear Aesthetic) -->
                <button
                  type="submit"
                  :disabled="submitting"
                  class="auth-v4-submit mt-1.5 flex h-[44px] w-full items-center justify-center gap-2 rounded-[10px] bg-white px-5 text-[14.5px] font-semibold text-[#060E17] hover:bg-slate-100 active:scale-[0.985] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0B1724] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  <LoaderCircle v-if="submitting" :size="17" class="animate-spin" aria-hidden="true" />
                  <span>
                    {{
                      submitting
                        ? isRegister
                          ? 'Đang tạo tài khoản…'
                          : 'Đang đăng nhập…'
                        : isRegister
                          ? 'Tạo tài khoản'
                          : 'Đăng nhập'
                    }}
                  </span>
                  <ArrowRight v-if="!submitting" :size="15" aria-hidden="true" />
                </button>
              </form>

              <!-- Official Google (Gmail) Sign-In below Primary CTA -->
              <div class="mt-4 space-y-3">
                <div class="relative flex items-center">
                  <div class="flex-1 border-t border-white/[0.09]" />
                  <span class="px-3 text-[12px] text-slate-500">
                    {{ isRegister ? 'Hoặc đăng ký bằng Gmail' : 'Hoặc đăng nhập bằng Gmail' }}
                  </span>
                  <div class="flex-1 border-t border-white/[0.09]" />
                </div>

                <!-- Live official GIS rendered button when configured -->
                <div
                  v-if="googleConfig.enabled && googleConfig.clientId"
                  ref="googleBtnRef"
                  class="flex min-h-[42px] w-full justify-center"
                  :class="googleBusy ? 'pointer-events-none opacity-60' : ''"
                />

                <!-- Sleek Dark-Glass Google Button when Client ID is not yet configured -->
                <button
                  v-else
                  type="button"
                  class="flex h-[42px] w-full items-center justify-center gap-2.5 rounded-[10px] border border-white/[0.12] bg-white/[0.04] px-4 text-[13.5px] font-medium text-white transition-[background-color,border-color,transform] duration-150 hover:border-white/[0.22] hover:bg-white/[0.08] active:scale-[0.985] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2DD4BF]/50"
                  @click="handleGoogleUnconfiguredClick"
                >
                  <svg class="size-[16px] shrink-0" viewBox="0 0 24 24" aria-hidden="true">
                    <path fill="#4285F4" d="M23.49 12.27c0-.79-.07-1.54-.2-2.27H12v4.3h6.44a5.5 5.5 0 0 1-2.39 3.61v3h3.87c2.26-2.08 3.57-5.15 3.57-8.64Z" />
                    <path fill="#34A853" d="M12 24c3.24 0 5.95-1.07 7.93-2.91l-3.87-3c-1.07.72-2.44 1.15-4.06 1.15-3.12 0-5.77-2.11-6.72-4.95H1.28v3.1A12 12 0 0 0 12 24Z" />
                    <path fill="#FBBC05" d="M5.28 14.29A7.2 7.2 0 0 1 4.9 12c0-.79.14-1.56.38-2.29v-3.1H1.28A12 12 0 0 0 0 12c0 1.94.46 3.77 1.28 5.39l4-3.1Z" />
                    <path fill="#EA4335" d="M12 4.76c1.76 0 3.34.61 4.59 1.79l3.44-3.44C17.95 1.19 15.24 0 12 0A12 12 0 0 0 1.28 6.61l4 3.1c.95-2.84 3.6-4.95 6.72-4.95Z" />
                  </svg>
                  <span>Tiếp tục với Google</span>
                </button>
              </div>

              <!-- Footer Switch Link -->
              <p class="mt-5 text-center text-[13px] text-slate-400">
                <template v-if="isRegister">
                  Đã có tài khoản?
                  <RouterLink
                    :to="{ name: 'login' }"
                    class="font-medium text-[#2DD4BF] underline-offset-4 hover:text-[#5EEAD4] hover:underline"
                  >
                    Đăng nhập
                  </RouterLink>
                </template>
                <template v-else>
                  Chưa có tài khoản?
                  <RouterLink
                    :to="{ name: 'register' }"
                    class="font-medium text-[#2DD4BF] underline-offset-4 hover:text-[#5EEAD4] hover:underline"
                  >
                    Đăng ký ngay
                  </RouterLink>
                </template>
              </p>
            </div>
          </Transition>
        </div>
      </div>

      <!-- Quiet Mobile Footer -->
      <footer class="mt-5 text-center text-[12.5px] text-slate-500 lg:hidden">
        © EduSuggest-UTE
      </footer>
    </main>
  </div>
</template>

<style scoped>
.auth-v4-grid {
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.035) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.035) 1px, transparent 1px);
  background-size: 56px 56px;
  mask-image: radial-gradient(ellipse 75% 75% at 50% 45%, #000 25%, transparent 100%);
  -webkit-mask-image: radial-gradient(ellipse 75% 75% at 50% 45%, #000 25%, transparent 100%);
}

.auth-v4-card {
  color-scheme: dark;
  box-shadow:
    0 32px 72px -20px rgba(0, 0, 0, 0.72),
    0 0 0 1px rgba(255, 255, 255, 0.04),
    inset 0 1px 0 0 rgba(255, 255, 255, 0.12);
}

.auth-v4-input {
  color-scheme: dark;
  width: 100%;
  height: 42px;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background-color: rgba(255, 255, 255, 0.04);
  padding-left: 12px;
  padding-right: 12px;
  font-size: 14px;
  color: #F8FAFC;
  caret-color: #2DD4BF;
  transition: background-color 160ms cubic-bezier(0.23, 1, 0.32, 1),
    border-color 160ms cubic-bezier(0.23, 1, 0.32, 1),
    box-shadow 160ms cubic-bezier(0.23, 1, 0.32, 1);
}

.auth-v4-input::placeholder {
  color: #64748B;
}

.auth-v4-input:hover:not(:focus) {
  border-color: rgba(255, 255, 255, 0.18);
  background-color: rgba(255, 255, 255, 0.06);
}

.auth-v4-input:focus {
  outline: none;
  background-color: rgba(255, 255, 255, 0.07);
  border-color: #2DD4BF;
  box-shadow: 0 0 0 3px rgba(45, 212, 191, 0.16);
}

/* Harmonize Chrome Autofill & spellcheck on dark glass surface */
.auth-v4-input:-webkit-autofill,
.auth-v4-input:-webkit-autofill:hover,
.auth-v4-input:-webkit-autofill:focus,
.auth-v4-input:-webkit-autofill:active {
  color: #F8FAFC !important;
  -webkit-text-fill-color: #F8FAFC !important;
  caret-color: #2DD4BF;
  -webkit-box-shadow: 0 0 0 1000px #0F1E2E inset !important;
  box-shadow: 0 0 0 1000px #0F1E2E inset !important;
  transition: background-color 9999s ease-in-out 0s;
}

.auth-v4-input::spelling-error,
.auth-v4-input::grammar-error {
  color: #F8FAFC;
  text-decoration: none;
}

.auth-v4-input--error {
  border-color: rgba(248, 113, 113, 0.75);
  background-color: rgba(239, 68, 68, 0.07);
}

.auth-v4-input--error:focus {
  border-color: #F87171;
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.18);
}

.auth-v4-submit {
  transition: background-color 160ms cubic-bezier(0.23, 1, 0.32, 1),
    transform 140ms cubic-bezier(0.23, 1, 0.32, 1);
}

.auth-fade-enter-active,
.auth-fade-leave-active {
  transition: opacity 190ms cubic-bezier(0.23, 1, 0.32, 1);
}

.auth-fade-enter-from,
.auth-fade-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .auth-v4-input,
  .auth-v4-submit,
  .auth-fade-enter-active,
  .auth-fade-leave-active {
    transition: none;
  }
}
</style>
