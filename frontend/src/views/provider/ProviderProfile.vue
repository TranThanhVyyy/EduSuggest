<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { CheckCircle2, Clock, PlusCircle, Save, ShieldAlert, Upload, XCircle } from 'lucide-vue-next'
import CategoryMultiSelect from '@/components/shared/CategoryMultiSelect.vue'
import ToastMessage from '@/components/reviewer/ToastMessage.vue'
import api from '@/service/api'
import { authState } from '@/service/authState'
import { loadProviderProfile, providerErrorMessage, updateProviderProfile } from '@/service/providerApiService'

const form = reactive({
  fullName: authState.user?.hoTen || '',
  email: authState.user?.email || '',
  introduction: '',
  avatarUrl: '',
})

const specialties = reactive({
  approvedCategories: [],
  revokedCategories: [],
  pendingRequests: [],
  rejectedItems: [],
  allCategories: [],
})

const addForm = reactive({
  categoryIds: [],
  experience: '',
  reason: '',
  evidenceUrl: '',
})

const errorMessage = ref('')
const specialtyError = ref('')
const toastMessage = ref('')
const isLoading = ref(true)
const isSaving = ref(false)
const submittingSpecialty = ref(false)
const generatedObjectUrls = new Set()

const disabledCategoryInfo = computed(() => {
  const ids = []
  const labels = {}
  for (const c of specialties.approvedCategories) {
    ids.push(Number(c.maDanhMuc))
    labels[c.maDanhMuc] = 'Đã cấp quyền'
  }
  for (const req of specialties.pendingRequests) {
    for (const item of req.danhMucs || []) {
      if (item.trangThai === 'PENDING') {
        ids.push(Number(item.maDanhMuc))
        labels[item.maDanhMuc] = 'Đang chờ duyệt'
      }
    }
  }
  return { ids, labels }
})

async function loadAll() {
  isLoading.value = true
  try {
    const [profile, specRes] = await Promise.all([
      loadProviderProfile(),
      api.get('/provider/specialties'),
    ])
    form.introduction = profile.tieuSu || ''
    Object.assign(specialties, {
      approvedCategories: specRes.data?.approvedCategories || [],
      revokedCategories: specRes.data?.revokedCategories || [],
      pendingRequests: specRes.data?.pendingRequests || [],
      rejectedItems: specRes.data?.rejectedItems || [],
      allCategories: specRes.data?.allCategories || [],
    })
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể tải hồ sơ Nhà phát triển khóa học.')
  } finally {
    isLoading.value = false
  }
}

function setAvatar(event) {
  const file = event.target.files?.[0]
  if (!file) return
  const url = URL.createObjectURL(file)
  generatedObjectUrls.add(url)
  form.avatarUrl = url
}

async function save() {
  if (isSaving.value) return
  isSaving.value = true
  try {
    const saved = await updateProviderProfile({ introduction: form.introduction })
    form.introduction = saved.tieuSu || ''
    errorMessage.value = ''
    toastMessage.value = 'Đã lưu thông tin giới thiệu.'
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể lưu hồ sơ.')
  } finally {
    isSaving.value = false
  }
}

async function submitAdditionalSpecialty() {
  specialtyError.value = ''
  if (!addForm.categoryIds.length) {
    specialtyError.value = 'Vui lòng chọn ít nhất một lĩnh vực chuyên môn muốn đăng ký bổ sung.'
    return
  }
  if (!addForm.experience.trim() || !addForm.reason.trim()) {
    specialtyError.value = 'Vui lòng nhập đầy đủ kinh nghiệm và lý do đăng ký bổ sung.'
    return
  }
  submittingSpecialty.value = true
  try {
    await api.post('/provider/specialties/requests', {
      maDanhMucs: addForm.categoryIds.map((id) => Number(id)),
      kinhNghiem: addForm.experience.trim(),
      lyDoDangKy: addForm.reason.trim(),
      linkMinhChung: addForm.evidenceUrl.trim() || null,
    })
    addForm.categoryIds = []
    addForm.experience = ''
    addForm.reason = ''
    addForm.evidenceUrl = ''
    toastMessage.value = 'Đã gửi yêu cầu bổ sung lĩnh vực chuyên môn chờ Quản trị viên xét duyệt.'
    await loadAll()
  } catch (error) {
    specialtyError.value = providerErrorMessage(error, 'Không thể gửi yêu cầu bổ sung chuyên môn.')
  } finally {
    submittingSpecialty.value = false
  }
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? '—'
    : new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

onMounted(loadAll)
onBeforeUnmount(() => generatedObjectUrls.forEach((url) => URL.revokeObjectURL(url)))
</script>

<template>
  <div class="mx-auto max-w-4xl space-y-6">
    <section>
      <h2 class="text-2xl font-bold tracking-tight text-navy">Hồ sơ Nhà phát triển khóa học</h2>
      <p class="mt-1.5 text-sm text-muted">Quản lý thông tin giới thiệu và các lĩnh vực chuyên môn được cấp quyền phát triển khóa học.</p>
    </section>

    <p v-if="isLoading" class="rounded-xl border border-slate-200 bg-white p-4 text-sm text-muted" role="status">Đang tải hồ sơ…</p>

    <template v-else>
      <!-- 1. Thông tin cơ bản -->
      <form class="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6" @submit.prevent="save">
        <div class="flex flex-wrap items-center gap-4 border-b border-slate-100 pb-5">
          <img v-if="form.avatarUrl" :src="form.avatarUrl" alt="Ảnh đại diện Nhà phát triển khóa học" class="size-16 rounded-full object-cover">
          <span v-else class="flex size-16 items-center justify-center rounded-full bg-teal/10 text-lg font-bold text-teal">{{ form.fullName.split(' ').slice(-1)[0]?.[0] || 'N' }}</span>
          <label class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-navy hover:bg-background">
            <Upload :size="14" aria-hidden="true" /> Xem trước ảnh đại diện
            <input type="file" accept="image/*" class="sr-only" @change="setAvatar">
          </label>
          <span class="text-xs text-muted">Ảnh đại diện hiện chỉ hỗ trợ xem trước trên phiên làm việc.</span>
        </div>

        <div class="mt-5 grid gap-4 sm:grid-cols-2">
          <label class="text-sm font-semibold text-navy">Họ tên
            <input :value="form.fullName" disabled class="mt-1.5 w-full rounded-xl border border-slate-200 bg-background px-3 py-2.5 text-sm font-normal text-muted">
          </label>
          <label class="text-sm font-semibold text-navy">Email
            <input :value="form.email" disabled class="mt-1.5 w-full rounded-xl border border-slate-200 bg-background px-3 py-2.5 text-sm font-normal text-muted">
          </label>
          <label class="text-sm font-semibold text-navy sm:col-span-2">Giới thiệu bản thân
            <textarea v-model="form.introduction" rows="3" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15"></textarea>
          </label>
        </div>

        <p v-if="errorMessage" class="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">{{ errorMessage }}</p>
        <button type="submit" :disabled="isSaving" class="mt-4 inline-flex items-center gap-2 rounded-xl bg-navy px-4 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50">
          <Save :size="15" aria-hidden="true" /> {{ isSaving ? 'Đang lưu…' : 'Lưu giới thiệu' }}
        </button>
      </form>

      <!-- 2. Quản lý lĩnh vực chuyên môn -->
      <section class="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 space-y-5">
        <div>
          <h3 class="text-lg font-bold text-navy">Lĩnh vực chuyên môn được cấp quyền</h3>
          <p class="mt-1 text-xs text-muted">
            Bạn chỉ có thể tạo mới, chỉnh sửa và gửi duyệt khóa học trong các lĩnh vực đã được Quản trị viên phê duyệt.
          </p>
        </div>

        <!-- Đã phê duyệt -->
        <div class="space-y-2">
          <p class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-700">
            <CheckCircle2 :size="14" aria-hidden="true" /> Đã phê duyệt ({{ specialties.approvedCategories.length }})
          </p>
          <div v-if="specialties.approvedCategories.length" class="flex flex-wrap gap-2">
            <span
              v-for="cat in specialties.approvedCategories"
              :key="cat.maDanhMuc"
              class="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800"
            >
              <CheckCircle2 :size="12" aria-hidden="true" />
              <span>{{ cat.tenDanhMuc }}</span>
            </span>
          </div>
          <p v-else class="rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900">
            Tài khoản của bạn chưa có lĩnh vực chuyên môn nào được phê duyệt. Hãy gửi yêu cầu bổ sung bên dưới để mở quyền tạo và cập nhật khóa học.
          </p>
        </div>

        <!-- Đang chờ xét duyệt -->
        <div v-if="specialties.pendingRequests.length" class="space-y-2 border-t border-slate-100 pt-4">
          <p class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-amber-700">
            <Clock :size="14" aria-hidden="true" /> Yêu cầu đang chờ xét duyệt ({{ specialties.pendingRequests.length }})
          </p>
          <div class="space-y-2">
            <article v-for="req in specialties.pendingRequests" :key="req.maDon" class="rounded-xl border border-amber-200 bg-amber-50/40 p-3 text-xs space-y-1.5">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex flex-wrap gap-1.5">
                  <span v-for="it in req.danhMucs" :key="it.maDanhMuc" class="rounded-full bg-white border border-amber-200 px-2.5 py-0.5 font-semibold text-navy">
                    {{ it.tenDanhMuc }}
                  </span>
                </div>
                <span class="text-[11px] text-muted">Gửi lúc {{ formatDate(req.ngayGui) }}</span>
              </div>
              <p class="text-slate-600">{{ req.kinhNghiem }}</p>
            </article>
          </div>
        </div>

        <!-- Bị từ chối -->
        <div v-if="specialties.rejectedItems.length" class="space-y-2 border-t border-slate-100 pt-4">
          <p class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-red-700">
            <XCircle :size="14" aria-hidden="true" /> Lĩnh vực bị từ chối ({{ specialties.rejectedItems.length }})
          </p>
          <div class="space-y-1.5">
            <div v-for="(item, idx) in specialties.rejectedItems" :key="`${item.maDon}-${item.maDanhMuc}-${idx}`" class="rounded-xl border border-red-200 bg-red-50/50 p-3 text-xs">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-navy">{{ item.tenDanhMuc }}</span>
                <span class="text-[11px] text-muted">{{ formatDate(item.ngayXuLy) }}</span>
              </div>
              <p v-if="item.lyDoTuChoi" class="mt-1 text-red-800">Lý do: {{ item.lyDoTuChoi }}</p>
            </div>
          </div>
        </div>

        <!-- Đã thu hồi -->
        <div v-if="specialties.revokedCategories.length" class="space-y-2 border-t border-slate-100 pt-4">
          <p class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-600">
            <ShieldAlert :size="14" aria-hidden="true" /> Lĩnh vực đã thu hồi quyền ({{ specialties.revokedCategories.length }})
          </p>
          <div class="space-y-1.5">
            <div v-for="item in specialties.revokedCategories" :key="item.maDanhMuc" class="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-navy">{{ item.tenDanhMuc }}</span>
                <span class="text-[11px] text-muted">Thu hồi lúc {{ formatDate(item.ngayThuHoi) }}</span>
              </div>
              <p v-if="item.lyDoThuHoi" class="mt-1 text-slate-600">Lý do: {{ item.lyDoThuHoi }}</p>
            </div>
          </div>
        </div>

        <!-- Form đăng ký bổ sung chuyên môn -->
        <form class="space-y-3 border-t border-slate-200 pt-5" @submit.prevent="submitAdditionalSpecialty">
          <h4 class="flex items-center gap-1.5 text-sm font-bold text-navy">
            <PlusCircle :size="16" class="text-teal" aria-hidden="true" /> Đăng ký bổ sung lĩnh vực chuyên môn
          </h4>
          <p class="text-xs text-muted">
            Bạn có thể đăng ký thêm lĩnh vực mới hoặc đăng ký lại lĩnh vực từng bị từ chối/thu hồi sau khi bổ sung minh chứng.
          </p>

          <div class="space-y-3">
            <div>
              <span class="mb-1.5 block text-xs font-semibold text-navy">Chọn lĩnh vực muốn bổ sung *</span>
              <CategoryMultiSelect
                v-model="addForm.categoryIds"
                :options="specialties.allCategories"
                :disabled-ids="disabledCategoryInfo.ids"
                :disabled-labels="disabledCategoryInfo.labels"
                placeholder="Tìm và chọn lĩnh vực cần bổ sung..."
              />
            </div>

            <label class="block text-xs font-semibold text-navy">Kinh nghiệm phù hợp với lĩnh vực mới *
              <textarea v-model="addForm.experience" required rows="3" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15" placeholder="Mô tả kinh nghiệm thực tế, dự án hoặc chứng chỉ trong lĩnh vực đăng ký thêm"></textarea>
            </label>

            <label class="block text-xs font-semibold text-navy">Lý do & kế hoạch xây dựng khóa học *
              <textarea v-model="addForm.reason" required rows="2" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15" placeholder="Nêu dự kiến khóa học bạn muốn phát triển trong lĩnh vực này"></textarea>
            </label>

            <label class="block text-xs font-semibold text-navy">Liên kết minh chứng (HTTPS — tùy chọn)
              <input v-model="addForm.evidenceUrl" type="url" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15" placeholder="https://...">
            </label>
          </div>

          <p v-if="specialtyError" class="rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700" role="alert">{{ specialtyError }}</p>
          <button
            type="submit"
            :disabled="submittingSpecialty"
            class="inline-flex items-center gap-2 rounded-xl bg-teal px-4 py-2.5 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50"
          >
            <PlusCircle :size="14" aria-hidden="true" /> {{ submittingSpecialty ? 'Đang gửi yêu cầu…' : 'Gửi yêu cầu bổ sung chuyên môn' }}
          </button>
        </form>
      </section>
    </template>

    <ToastMessage :message="toastMessage" @close="toastMessage = ''" />
  </div>
</template>
