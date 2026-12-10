<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  KeyRound,
  Plus,
  Save,
  Search,
  Send,
  ShieldCheck,
  Target,
  X,
} from 'lucide-vue-next'
import UiButton from '@/components/ui/UiButton.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { authState, setSession } from '@/service/authState'
import { loadCurrentUser } from '@/service/authService'
import api from '@/service/api'

const specialties = ref([])
const profileData = ref(null)
const form = reactive({
  hoTen: '',
  email: '',
  soDienThoai: '',
  primarySpecialtyId: null,
  secondarySpecialtyIds: [],
  soNamKinhNghiem: null,
  tieuSu: '',
})

const pwdForm = reactive({
  matKhauHienTai: '',
  matKhauMoi: '',
  xacNhanMatKhau: '',
})
const pwdSaving = ref(false)
const pwdError = ref('')
const pwdSuccess = ref('')

const loading = ref(true)
const saving = ref(false)
const submitting = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const specialtyQuery = ref('')
const specialtyGroup = ref('')

const user = computed(() => authState.user)
const mustChangePassword = computed(() => Boolean(user.value?.batBuocDoiMatKhau))

const groupedSpecialties = computed(() => {
  const groups = new Map()
  for (const item of specialties.value) {
    const key = item.nhomChuyenMon || 'Khác'
    if (!groups.has(key)) groups.set(key, [])
    groups.get(key).push(item)
  }
  return Array.from(groups.entries()).map(([group, items]) => ({ group, items }))
})

const specialtyGroupOptions = computed(() => groupedSpecialties.value.map(({ group }) => group))

function normalizeSearchValue(value) {
  return String(value || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLocaleLowerCase('vi')
    .replace(/đ/g, 'd')
}

const filteredSpecialtyGroups = computed(() => {
  const query = normalizeSearchValue(specialtyQuery.value.trim())
  return groupedSpecialties.value
    .filter(({ group }) => !specialtyGroup.value || group === specialtyGroup.value)
    .map(({ group, items }) => ({
      group,
      items: items.filter((item) => {
        if (!query) return true
        return normalizeSearchValue(`${item.tenChuyenMon} ${item.moTa || ''} ${group}`).includes(query)
      }),
    }))
    .filter(({ items }) => items.length > 0)
})

const visibleSpecialtyCount = computed(() =>
  filteredSpecialtyGroups.value.reduce((total, { items }) => total + items.length, 0),
)

const selectedPrimarySpecialty = computed(() =>
  specialties.value.find((item) => item.maChuyenMon === form.primarySpecialtyId) || null,
)

const selectedSecondarySpecialties = computed(() => {
  const selectedIds = new Set(form.secondarySpecialtyIds)
  return specialties.value.filter((item) => selectedIds.has(item.maChuyenMon))
})

const hasSpecialtyFilters = computed(() => Boolean(specialtyQuery.value || specialtyGroup.value))

function clearSpecialtyFilters() {
  specialtyQuery.value = ''
  specialtyGroup.value = ''
}

const verificationMeta = computed(() => {
  const status = profileData.value?.trangThaiHoSo || 'DRAFT'
  if (status === 'VERIFIED') {
    return {
      label: 'Đã xác minh · Đủ điều kiện kiểm duyệt',
      cls: 'border-teal/25 bg-teal/10 text-teal-dark',
      icon: ShieldCheck,
    }
  }
  if (status === 'PENDING_VERIFICATION') {
    return {
      label: 'Đang chờ Admin xác minh',
      cls: 'border-amber/25 bg-amber/10 text-amber',
      icon: Clock,
    }
  }
  if (status === 'NEEDS_UPDATE') {
    return {
      label: 'Cần bổ sung hồ sơ theo yêu cầu Admin',
      cls: 'border-danger/25 bg-danger/10 text-danger',
      icon: AlertTriangle,
    }
  }
  return {
    label: 'Bản nháp · Chưa gửi xác minh',
    cls: 'border-slate-200 bg-slate-100 text-slate-600',
    icon: CheckCircle2,
  }
})

function selectPrimary(specialtyId) {
  form.primarySpecialtyId = specialtyId
  form.secondarySpecialtyIds = form.secondarySpecialtyIds.filter((id) => id !== specialtyId)
}

function toggleSecondary(specialtyId) {
  if (specialtyId === form.primarySpecialtyId) return
  if (form.secondarySpecialtyIds.includes(specialtyId)) {
    form.secondarySpecialtyIds = form.secondarySpecialtyIds.filter((id) => id !== specialtyId)
  } else {
    form.secondarySpecialtyIds = [...form.secondarySpecialtyIds, specialtyId]
  }
}

function applyProfileResponse(data) {
  profileData.value = data
  form.hoTen = data.hoTen ?? user.value?.hoTen ?? ''
  form.email = data.email ?? user.value?.email ?? ''
  form.soDienThoai = data.soDienThoai ?? user.value?.soDienThoai ?? ''
  form.primarySpecialtyId = data.primarySpecialty?.maChuyenMon ?? null
  form.secondarySpecialtyIds = (data.secondarySpecialties || []).map((s) => s.maChuyenMon)
  form.soNamKinhNghiem = data.soNamKinhNghiem ?? null
  form.tieuSu = data.tieuSu || ''
}

async function loadProfile() {
  if (mustChangePassword.value) {
    loading.value = false
    return
  }
  loading.value = true
  errorMessage.value = ''
  try {
    const [profileRes, specialtiesRes] = await Promise.all([
      api.get('/expert/profile'),
      api.get('/expert/specialties'),
    ])
    specialties.value = specialtiesRes.data || []
    applyProfileResponse(profileRes.data)
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải hồ sơ chuyên gia.'
  } finally {
    loading.value = false
  }
}

async function submitFirstPasswordChange() {
  pwdError.value = ''
  pwdSuccess.value = ''
  if (pwdForm.matKhauMoi.length < 8) {
    pwdError.value = 'Mật khẩu mới phải có ít nhất 8 ký tự.'
    return
  }
  if (pwdForm.matKhauMoi !== pwdForm.xacNhanMatKhau) {
    pwdError.value = 'Mật khẩu xác nhận không khớp.'
    return
  }
  pwdSaving.value = true
  try {
    const newPassword = pwdForm.matKhauMoi
    const username = user.value?.tenTaiKhoan
    await api.put('/users/change-password', {
      matKhauHienTai: pwdForm.matKhauHienTai,
      matKhauMoi: newPassword,
    })
    if (username) {
      const { data: loginData } = await api.post('/auth/login', {
        tenTaiKhoan: username,
        matKhau: newPassword,
      })
      setSession({
        accessToken: loginData.access_token,
        user: loginData.user,
      })
    } else {
      await loadCurrentUser()
    }
    pwdForm.matKhauHienTai = ''
    pwdForm.matKhauMoi = ''
    pwdForm.xacNhanMatKhau = ''
    pwdSuccess.value = 'Đổi mật khẩu thành công. Bạn đã có thể hoàn thiện hồ sơ chuyên môn.'
    await loadProfile()
  } catch (error) {
    pwdError.value = error.response?.data?.detail || 'Không thể đổi mật khẩu. Kiểm tra lại mật khẩu tạm thời.'
  } finally {
    pwdSaving.value = false
  }
}

async function persistDraft() {
  const uniqueSecondaries = Array.from(new Set(form.secondarySpecialtyIds)).filter(
    (id) => id !== form.primarySpecialtyId,
  )
  const years =
    form.soNamKinhNghiem === '' || form.soNamKinhNghiem === null
      ? null
      : Number(form.soNamKinhNghiem)
  const payload = {
    hoTen: form.hoTen.trim() || undefined,
    email: form.email.trim() || null,
    soDienThoai: form.soDienThoai.trim() || null,
    primarySpecialtyId: form.primarySpecialtyId,
    secondarySpecialtyIds: uniqueSecondaries,
    soNamKinhNghiem: Number.isNaN(years) ? null : years,
    tieuSu: form.tieuSu.trim() || null,
  }
  const { data } = await api.put('/expert/profile', payload)
  applyProfileResponse(data)
  await loadCurrentUser()
  return data
}

async function saveDraft() {
  errorMessage.value = ''
  successMessage.value = ''
  saving.value = true
  try {
    await persistDraft()
    successMessage.value = 'Đã lưu nháp hồ sơ chuyên môn.'
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể lưu hồ sơ. Hãy thử lại.'
  } finally {
    saving.value = false
  }
}

async function submitForVerification() {
  errorMessage.value = ''
  successMessage.value = ''
  if (!form.primarySpecialtyId) {
    errorMessage.value = 'Vui lòng chọn đúng 1 chuyên môn chính trước khi gửi xác minh.'
    return
  }
  if (form.soNamKinhNghiem === '' || form.soNamKinhNghiem === null) {
    errorMessage.value = 'Vui lòng nhập số năm kinh nghiệm trước khi gửi xác minh.'
    return
  }
  if (!form.tieuSu.trim()) {
    errorMessage.value = 'Vui lòng mô tả kinh nghiệm kiểm duyệt trước khi gửi xác minh.'
    return
  }
  submitting.value = true
  try {
    await persistDraft()
    const { data } = await api.post('/expert/profile/submit')
    applyProfileResponse(data)
    successMessage.value = 'Đã gửi hồ sơ chuyên môn thành công. Vui lòng chờ Quản trị viên xác minh.'
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể gửi hồ sơ xác minh.'
  } finally {
    submitting.value = false
  }
}

onMounted(loadProfile)
</script>

<template>
  <div class="max-w-4xl space-y-6">
    <!-- Mandatory First-Login Password Change Gate -->
    <section
      v-if="mustChangePassword"
      class="rounded-2xl border border-amber/35 bg-surface p-6 shadow-xs"
    >
      <div class="flex items-start gap-3">
        <span class="flex size-10 shrink-0 items-center justify-center rounded-xl bg-amber/10 text-amber">
          <KeyRound :size="20" aria-hidden="true" />
        </span>
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.08em] text-amber">
            Bảo mật tài khoản · Lần đăng nhập đầu tiên
          </p>
          <h1 class="mt-1 font-display text-xl font-bold text-navy">
            Bắt buộc đổi mật khẩu trước khi tiếp tục
          </h1>
          <p class="mt-1 text-sm text-slate-600">
            Tài khoản chuyên gia của bạn đang sử dụng mật khẩu tạm thời do Quản trị viên cấp. Vui lòng đổi sang mật khẩu mới để mở khóa hồ sơ và chức năng kiểm duyệt.
          </p>
        </div>
      </div>

      <form class="mt-5 max-w-md space-y-4" @submit.prevent="submitFirstPasswordChange">
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-navy">Mật khẩu tạm thời hiện tại</label>
          <input
            v-model="pwdForm.matKhauHienTai"
            type="password"
            class="ui-input"
            required
            autocomplete="current-password"
          >
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-navy">Mật khẩu mới (tối thiểu 8 ký tự)</label>
          <input
            v-model="pwdForm.matKhauMoi"
            type="password"
            class="ui-input"
            required
            minlength="8"
            autocomplete="new-password"
          >
        </div>
        <div>
          <label class="mb-1.5 block text-xs font-semibold text-navy">Xác nhận mật khẩu mới</label>
          <input
            v-model="pwdForm.xacNhanMatKhau"
            type="password"
            class="ui-input"
            required
            minlength="8"
            autocomplete="new-password"
          >
        </div>

        <p
          v-if="pwdError"
          class="rounded-xl border border-danger/25 bg-danger/5 px-3.5 py-2.5 text-xs font-medium text-danger"
          role="alert"
        >
          {{ pwdError }}
        </p>

        <UiButton type="submit" :loading="pwdSaving">
          <KeyRound :size="15" aria-hidden="true" />
          <span>Cập nhật mật khẩu &amp; Tiếp tục</span>
        </UiButton>
      </form>
    </section>

    <!-- Main Expert Specialty & Verification Form -->
    <template v-else>
      <section class="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p class="text-xs font-semibold uppercase tracking-[0.08em] text-slate-500">
            Tài khoản chuyên gia
          </p>
          <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-navy">
            Hồ sơ &amp; Chuyên môn
          </h1>
          <p class="mt-1.5 text-sm text-slate-600">
            Chọn đúng 1 chuyên môn chính, các chuyên môn phụ và mô tả kinh nghiệm để gửi Quản trị viên xác minh.
          </p>
        </div>

        <span
          v-if="!loading"
          class="inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold"
          :class="verificationMeta.cls"
        >
          <component :is="verificationMeta.icon" :size="14" aria-hidden="true" />
          <span>{{ verificationMeta.label }}</span>
        </span>
      </section>

      <p
        v-if="pwdSuccess"
        class="rounded-xl border border-teal/25 bg-teal/5 px-4 py-3 text-xs font-medium text-teal-dark"
      >
        {{ pwdSuccess }}
      </p>

      <!-- Admin Verification Feedback Banner -->
      <div
        v-if="!loading && profileData?.ghiChuXacMinh"
        class="rounded-2xl border px-4 py-3.5 text-xs leading-relaxed"
        :class="profileData.trangThaiHoSo === 'NEEDS_UPDATE'
          ? 'border-danger/30 bg-danger/5 text-danger'
          : 'border-teal/25 bg-teal/5 text-teal-dark'"
      >
        <p class="font-semibold">Phản hồi từ Quản trị viên:</p>
        <p class="mt-1">{{ profileData.ghiChuXacMinh }}</p>
      </div>

      <section class="rounded-2xl border border-border bg-surface p-6 shadow-xs">
        <div v-if="loading" class="space-y-4">
          <UiSkeleton variant="rect" height="64px" rounded="0.75rem" />
          <UiSkeleton variant="rect" height="240px" rounded="0.75rem" />
        </div>

        <form v-else class="space-y-6" @submit.prevent="saveDraft">
          <!-- Personal & Contact Info (Editable by Expert) -->
          <div class="space-y-3 rounded-xl border border-border bg-background/70 p-4">
            <div>
              <h2 class="text-sm font-bold text-navy">Thông tin cá nhân &amp; liên hệ</h2>
              <p class="mt-0.5 text-xs text-slate-500">
                Tên đăng nhập: <strong class="font-mono text-navy">@{{ user?.tenTaiKhoan || profileData?.tenTaiKhoan || '—' }}</strong>. Vui lòng cập nhật đầy đủ thông tin cá nhân của bạn.
              </p>
            </div>
            <div class="grid gap-3.5 sm:grid-cols-3">
              <div>
                <label for="expert-fullname" class="mb-1 block text-xs font-semibold text-navy">
                  Họ và tên <span class="text-danger">*</span>
                </label>
                <input
                  id="expert-fullname"
                  v-model="form.hoTen"
                  type="text"
                  class="ui-input"
                  placeholder="Nhập họ và tên"
                  required
                >
              </div>
              <div>
                <label for="expert-email" class="mb-1 block text-xs font-semibold text-navy">
                  Email liên hệ
                </label>
                <input
                  id="expert-email"
                  v-model="form.email"
                  type="email"
                  class="ui-input"
                  placeholder="expert@example.com"
                >
              </div>
              <div>
                <label for="expert-phone" class="mb-1 block text-xs font-semibold text-navy">
                  Số điện thoại
                </label>
                <input
                  id="expert-phone"
                  v-model="form.soDienThoai"
                  type="tel"
                  class="ui-input"
                  placeholder="09xxxxxxxx"
                >
              </div>
            </div>
          </div>

          <p
            v-if="profileData?.trangThaiHoSo === 'VERIFIED'"
            class="rounded-xl border border-amber/25 bg-amber/5 px-4 py-3 text-xs leading-relaxed text-slate-700"
          >
            <strong class="font-semibold text-navy">Lưu ý xác minh lại:</strong>
            Nếu bạn thay đổi chuyên môn chính hoặc chuyên môn phụ, hồ sơ sẽ chuyển về trạng thái cần quản trị viên xác minh lại trước khi tiếp tục nhận phân công tự động.
          </p>

          <p
            v-if="profileData?.chuyenMon && !profileData?.primarySpecialty"
            class="rounded-xl border border-amber/25 bg-amber/5 px-4 py-3 text-xs leading-relaxed text-slate-700"
          >
            <strong class="font-semibold text-navy">Thông tin chuyên môn cũ:</strong> {{ profileData.chuyenMon }}.
            Hãy chọn chuyên môn chuẩn từ danh mục bên dưới và gửi hồ sơ xác minh.
          </p>

          <fieldset class="space-y-5 border-t border-border/70 pt-5">
            <div>
              <legend class="text-base font-bold text-navy">
                Chuyên môn kiểm duyệt <span class="text-danger">*</span>
              </legend>
              <p class="mt-1 max-w-3xl text-sm leading-relaxed text-slate-600">
                Chọn một chuyên môn chính làm thế mạnh ưu tiên và thêm các chuyên môn bạn có thể hỗ trợ thẩm định.
              </p>
            </div>

            <div class="grid overflow-hidden rounded-xl border border-border bg-subtle/35 md:grid-cols-[minmax(0,0.9fr)_minmax(0,1.4fr)] md:divide-x md:divide-border">
              <div class="p-4">
                <p class="flex items-center gap-2 text-xs font-semibold text-slate-500">
                  <Target :size="15" class="text-teal" aria-hidden="true" />
                  <span>Chuyên môn chính</span>
                </p>
                <p v-if="selectedPrimarySpecialty" class="mt-2 text-sm font-bold text-navy">
                  {{ selectedPrimarySpecialty.tenChuyenMon }}
                </p>
                <p v-else class="mt-2 text-sm text-slate-500">Chưa chọn chuyên môn chính</p>
              </div>

              <div class="border-t border-border p-4 md:border-t-0">
                <div class="flex items-center justify-between gap-3">
                  <p class="text-xs font-semibold text-slate-500">Chuyên môn phụ</p>
                  <span class="text-xs font-semibold tabular-nums text-navy">
                    {{ selectedSecondarySpecialties.length }} đã chọn
                  </span>
                </div>
                <div v-if="selectedSecondarySpecialties.length" class="mt-2 flex flex-wrap gap-2">
                  <span
                    v-for="item in selectedSecondarySpecialties"
                    :key="`selected-${item.maChuyenMon}`"
                    class="inline-flex min-h-8 items-center gap-1.5 rounded-full border border-navy/15 bg-surface px-2.5 py-1 text-xs font-medium text-navy"
                  >
                    <span>{{ item.tenChuyenMon }}</span>
                    <button
                      type="button"
                      class="-mr-1 inline-flex size-6 items-center justify-center rounded-full text-slate-500 hover:bg-subtle hover:text-danger focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                      :aria-label="`Bỏ chuyên môn phụ ${item.tenChuyenMon}`"
                      @click="toggleSecondary(item.maChuyenMon)"
                    >
                      <X :size="13" aria-hidden="true" />
                    </button>
                  </span>
                </div>
                <p v-else class="mt-2 text-sm text-slate-500">Chưa thêm chuyên môn phụ</p>
              </div>
            </div>

            <div class="grid gap-3 sm:grid-cols-[minmax(0,1fr)_220px]">
              <label class="relative block">
                <span class="sr-only">Tìm chuyên môn</span>
                <Search :size="17" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
                <input
                  v-model="specialtyQuery"
                  type="search"
                  class="ui-input min-h-11 pl-10"
                  placeholder="Tìm theo tên hoặc kỹ năng..."
                >
              </label>
              <label>
                <span class="sr-only">Lọc theo nhóm chuyên môn</span>
                <select v-model="specialtyGroup" class="ui-input min-h-11">
                  <option value="">Tất cả nhóm chuyên môn</option>
                  <option v-for="group in specialtyGroupOptions" :key="group" :value="group">
                    {{ group }}
                  </option>
                </select>
              </label>
            </div>

            <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
              <span>Hiển thị {{ visibleSpecialtyCount }} chuyên môn</span>
              <button
                v-if="hasSpecialtyFilters"
                type="button"
                class="font-semibold text-teal hover:text-teal-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                @click="clearSpecialtyFilters"
              >
                Xóa bộ lọc
              </button>
            </div>

            <div v-if="filteredSpecialtyGroups.length" class="space-y-5">
              <section v-for="grp in filteredSpecialtyGroups" :key="`catalog-${grp.group}`" class="space-y-2.5">
                <div class="flex items-center justify-between gap-3 border-b border-border/70 pb-2">
                  <h3 class="text-xs font-bold uppercase tracking-[0.06em] text-slate-500">{{ grp.group }}</h3>
                  <span class="text-xs tabular-nums text-slate-400">{{ grp.items.length }}</span>
                </div>

                <div class="grid gap-3 lg:grid-cols-2">
                  <article
                    v-for="item in grp.items"
                    :key="`specialty-${item.maChuyenMon}`"
                    class="flex min-h-36 flex-col rounded-xl border p-4 transition-colors duration-150"
                    :class="form.primarySpecialtyId === item.maChuyenMon
                      ? 'border-teal bg-teal/[0.04]'
                      : form.secondarySpecialtyIds.includes(item.maChuyenMon)
                        ? 'border-navy/25 bg-subtle/55'
                        : 'border-border bg-surface hover:border-slate-300'"
                  >
                    <label :for="`primary-specialty-${item.maChuyenMon}`" class="flex cursor-pointer items-start gap-3">
                      <input
                        :id="`primary-specialty-${item.maChuyenMon}`"
                        type="radio"
                        name="primarySpecialty"
                        :value="item.maChuyenMon"
                        :checked="form.primarySpecialtyId === item.maChuyenMon"
                        class="mt-0.5 size-4 shrink-0 accent-teal"
                        @change="selectPrimary(item.maChuyenMon)"
                      >
                      <span class="min-w-0">
                        <span class="block text-sm font-bold text-navy">{{ item.tenChuyenMon }}</span>
                        <span v-if="item.moTa" class="mt-1 block text-xs leading-relaxed text-slate-600">
                          {{ item.moTa }}
                        </span>
                      </span>
                    </label>

                    <button
                      type="button"
                      class="mt-auto inline-flex min-h-9 w-full items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal disabled:cursor-default"
                      :class="form.primarySpecialtyId === item.maChuyenMon
                        ? 'border-teal/25 bg-teal/10 text-teal-dark'
                        : form.secondarySpecialtyIds.includes(item.maChuyenMon)
                          ? 'border-navy/20 bg-navy text-white hover:bg-navy/90'
                          : 'border-border bg-surface text-navy hover:border-navy/30 hover:bg-subtle'"
                      :disabled="form.primarySpecialtyId === item.maChuyenMon"
                      :aria-pressed="form.secondarySpecialtyIds.includes(item.maChuyenMon)"
                      @click="toggleSecondary(item.maChuyenMon)"
                    >
                      <CheckCircle2 v-if="form.primarySpecialtyId === item.maChuyenMon" :size="14" aria-hidden="true" />
                      <X v-else-if="form.secondarySpecialtyIds.includes(item.maChuyenMon)" :size="14" aria-hidden="true" />
                      <Plus v-else :size="14" aria-hidden="true" />
                      <span v-if="form.primarySpecialtyId === item.maChuyenMon">Đang chọn làm chuyên môn chính</span>
                      <span v-else-if="form.secondarySpecialtyIds.includes(item.maChuyenMon)">Bỏ chuyên môn phụ</span>
                      <span v-else>Thêm chuyên môn phụ</span>
                    </button>
                  </article>
                </div>
              </section>
            </div>

            <div v-else class="rounded-xl border border-dashed border-border px-5 py-10 text-center">
              <Search :size="22" class="mx-auto text-slate-400" aria-hidden="true" />
              <p class="mt-3 text-sm font-semibold text-navy">Không tìm thấy chuyên môn phù hợp</p>
              <p class="mt-1 text-xs text-slate-500">Thử từ khóa khác hoặc xóa bộ lọc nhóm chuyên môn.</p>
              <button
                type="button"
                class="mt-4 text-sm font-semibold text-teal hover:text-teal-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                @click="clearSpecialtyFilters"
              >
                Xóa bộ lọc
              </button>
            </div>
          </fieldset>

          <!-- 3. Years of Experience & Bio -->
          <div class="grid gap-4 border-t border-border/70 pt-5 sm:grid-cols-3">
            <div>
              <label for="expert-years" class="mb-1.5 block text-sm font-bold text-navy">
                Số năm kinh nghiệm <span class="text-danger">*</span>
              </label>
              <input
                id="expert-years"
                v-model.number="form.soNamKinhNghiem"
                type="number"
                min="0"
                max="60"
                class="ui-input"
                placeholder="VD: 5"
              >
            </div>
            <div class="sm:col-span-2">
              <label for="expert-bio" class="mb-1.5 block text-sm font-bold text-navy">
                Mô tả kinh nghiệm &amp; học vị <span class="text-danger">*</span>
              </label>
              <textarea
                id="expert-bio"
                v-model="form.tieuSu"
                class="ui-input min-h-28 resize-y"
                rows="4"
                placeholder="Mô tả quá trình giảng dạy, dự án thực tế, chứng chỉ hoặc kinh nghiệm thẩm định học liệu..."
              />
            </div>
          </div>

          <p
            v-if="errorMessage"
            class="rounded-xl border border-danger/25 bg-danger/5 px-3.5 py-2.5 text-xs font-medium text-danger"
            role="alert"
          >
            {{ errorMessage }}
          </p>
          <p
            v-if="successMessage"
            class="rounded-xl border border-teal/25 bg-teal/5 px-3.5 py-2.5 text-xs font-medium text-teal-dark"
            role="status"
          >
            {{ successMessage }}
          </p>

          <div class="flex flex-wrap items-center justify-end gap-3 border-t border-border/70 pt-4">
            <UiButton
              type="submit"
              variant="outline"
              :loading="saving"
              :disabled="submitting"
            >
              <Save :size="15" aria-hidden="true" />
              <span>Lưu nháp</span>
            </UiButton>
            <UiButton
              type="button"
              variant="primary"
              :loading="submitting"
              :disabled="saving"
              @click="submitForVerification"
            >
              <Send :size="15" aria-hidden="true" />
              <span>Gửi hồ sơ xác minh</span>
            </UiButton>
          </div>
        </form>
      </section>
    </template>
  </div>
</template>
