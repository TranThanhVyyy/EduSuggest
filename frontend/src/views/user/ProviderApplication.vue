<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ArrowLeft, CheckCircle2, ExternalLink, Send } from 'lucide-vue-next'
import CategoryMultiSelect from '@/components/shared/CategoryMultiSelect.vue'
import ToastMessage from '@/components/reviewer/ToastMessage.vue'
import UiButton from '@/components/ui/UiButton.vue'
import api from '@/service/api'
import { authState } from '@/service/authState'

const profile = authState.user || {}
const categories = ref([])
const application = reactive({
  status: 'not_applied',
  submittedAt: '',
  organization: '',
  expertise: '',
  experience: '',
  introduction: '',
  reason: '',
  evidenceUrl: '',
  rejectionReason: '',
  categories: [],
})
const form = reactive({
  fullName: profile.hoTen || '',
  email: profile.email || '',
  phone: profile.soDienThoai || '',
  organization: '',
  categoryIds: [],
  experience: '',
  introduction: '',
  reason: '',
  evidenceUrl: '',
})
const errorMessage = ref('')
const toastMessage = ref('')
const loading = ref(true)
const submitting = ref(false)
const waiting = computed(() => application.status === 'pending')

function applyServerApplication(record) {
  const statusMap = { PENDING: 'pending', APPROVED: 'approved', REJECTED: 'rejected' }
  application.status = statusMap[record.trangThai] || 'not_applied'
  application.submittedAt = record.ngayGui || ''
  application.organization = record.toChuc || ''
  application.expertise = record.chuyenMon || ''
  application.experience = record.kinhNghiem || ''
  application.introduction = record.gioiThieu || ''
  application.reason = record.lyDoDangKy || ''
  application.evidenceUrl = record.linkMinhChung || ''
  application.rejectionReason = record.lyDoTuChoi || ''
  application.categories = Array.isArray(record.danhMucs) ? record.danhMucs : []
  Object.assign(form, {
    phone: profile.soDienThoai || form.phone || '',
    organization: application.organization,
    categoryIds: application.categories.map((c) => Number(c.maDanhMuc)),
    experience: application.experience,
    introduction: application.introduction,
    reason: application.reason,
    evidenceUrl: application.evidenceUrl,
  })
}

async function refreshData() {
  loading.value = true
  try {
    const [catRes, appRes] = await Promise.all([
      api.get('/categories'),
      api.get('/provider/applications/me'),
    ])
    categories.value = Array.isArray(catRes.data) ? catRes.data : []
    const apps = Array.isArray(appRes.data) ? appRes.data : []
    if (apps.length) applyServerApplication(apps[0])
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải dữ liệu hồ sơ đăng ký.'
  } finally {
    loading.value = false
  }
}

function formatDate(value) {
  if (!value) return 'Chưa có dữ liệu'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Chưa có dữ liệu'
    : new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

function categoryStatusLabel(status) {
  if (status === 'APPROVED') return 'Đã duyệt'
  if (status === 'REJECTED') return 'Từ chối'
  return 'Chờ duyệt'
}

async function submit() {
  errorMessage.value = ''
  if (!form.categoryIds.length) {
    errorMessage.value = 'Vui lòng chọn ít nhất một lĩnh vực chuyên môn.'
    return
  }
  submitting.value = true
  try {
    const { data } = await api.post('/provider/applications', {
      soDienThoai: form.phone,
      toChuc: form.organization,
      maDanhMucs: form.categoryIds.map((id) => Number(id)),
      kinhNghiem: form.experience,
      gioiThieu: form.introduction || null,
      lyDoDangKy: form.reason,
      linkMinhChung: form.evidenceUrl.trim() || null,
    })
    applyServerApplication(data)
    toastMessage.value = 'Hồ sơ của bạn đã được gửi và đang chờ Quản trị viên xét duyệt.'
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể gửi hồ sơ đăng ký.'
  } finally {
    submitting.value = false
  }
}

onMounted(refreshData)
</script>

<template>
  <div class="mx-auto max-w-5xl space-y-5">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-sm text-muted">Tài khoản Học viên · vai trò hiện tại được giữ nguyên trong thời gian xét duyệt</p>
        <h1 class="mt-1 text-2xl font-bold text-navy">Trở thành Nhà phát triển khóa học</h1>
        <p class="mt-2 max-w-2xl text-sm leading-6 text-muted">
          Đăng ký các lĩnh vực chuyên môn phù hợp với năng lực thực tế của bạn để xây dựng và xuất bản khóa học trên EduSuggest-UTE.
        </p>
      </div>
      <RouterLink :to="{ name: 'user-profile' }" class="inline-flex items-center gap-2 text-sm font-semibold text-primary hover:underline">
        <ArrowLeft :size="15" aria-hidden="true" /> Hồ sơ cá nhân
      </RouterLink>
    </section>

    <div class="grid gap-5 lg:grid-cols-[minmax(0,1.3fr)_minmax(260px,0.7fr)]">
      <form class="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6" @submit.prevent="submit">
        <p class="rounded-xl border border-teal/20 bg-teal/5 p-3 text-xs leading-5 text-slate-700">
          Hồ sơ của bạn sẽ được xét duyệt trước khi cấp quyền phát triển khóa học. Bạn chỉ có thể tạo khóa học trong các lĩnh vực chuyên môn đã được phê duyệt.
        </p>

        <div class="grid gap-4 sm:grid-cols-2">
          <label class="text-sm font-semibold text-navy">Họ tên
            <input :value="form.fullName" disabled class="mt-1.5 w-full rounded-xl border border-slate-200 bg-background px-3 py-2.5 text-sm text-muted">
          </label>
          <label class="text-sm font-semibold text-navy">Email
            <input :value="form.email" disabled class="mt-1.5 w-full rounded-xl border border-slate-200 bg-background px-3 py-2.5 text-sm text-muted">
          </label>
          <label class="text-sm font-semibold text-navy">Số điện thoại *
            <input v-model="form.phone" required type="tel" :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted">
          </label>
          <label class="text-sm font-semibold text-navy">Tổ chức / đơn vị *
            <input v-model="form.organization" required :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted">
          </label>

          <div class="sm:col-span-2 space-y-1.5">
            <span class="block text-sm font-semibold text-navy">Lĩnh vực chuyên môn *</span>
            <CategoryMultiSelect
              v-model="form.categoryIds"
              :options="categories"
              :disabled="waiting || loading"
              placeholder="Tìm và chọn một hoặc nhiều lĩnh vực chuyên môn..."
            />
            <p class="text-xs text-muted">Chọn chính xác các lĩnh vực bạn có năng lực giảng dạy thực tế.</p>
          </div>

          <label class="text-sm font-semibold text-navy sm:col-span-2">Kinh nghiệm chuyên môn *
            <textarea v-model="form.experience" required rows="3" :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted" placeholder="Mô tả kinh nghiệm giảng dạy, dự án thực tế hoặc chứng chỉ liên quan đến các lĩnh vực đã chọn"></textarea>
          </label>

          <label class="text-sm font-semibold text-navy sm:col-span-2">Liên kết minh chứng (CV / Chứng chỉ / Portfolio — tùy chọn)
            <input v-model="form.evidenceUrl" type="url" :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted" placeholder="https://...">
          </label>

          <label class="text-sm font-semibold text-navy sm:col-span-2">Giới thiệu bản thân
            <textarea v-model="form.introduction" rows="3" :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted"></textarea>
          </label>

          <label class="text-sm font-semibold text-navy sm:col-span-2">Lý do đăng ký trở thành Nhà phát triển khóa học *
            <textarea v-model="form.reason" required rows="3" :disabled="waiting" class="mt-1.5 w-full rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-normal outline-none focus:border-teal focus:ring-2 focus:ring-teal/15 disabled:cursor-not-allowed disabled:bg-background disabled:text-muted"></textarea>
          </label>
        </div>

        <p v-if="errorMessage" class="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">{{ errorMessage }}</p>
        <UiButton type="submit" :disabled="waiting || loading" :loading="submitting">
          <Send :size="15" aria-hidden="true" /> {{ waiting ? 'Đang chờ xét duyệt' : submitting ? 'Đang gửi...' : 'Gửi hồ sơ xét duyệt' }}
        </UiButton>
      </form>

      <aside class="space-y-4">
        <article class="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 class="font-bold text-navy">Quy trình xét duyệt</h2>
          <ol class="mt-4 space-y-3 text-sm text-muted">
            <li class="flex gap-2"><span class="flex size-6 shrink-0 items-center justify-center rounded-full bg-teal/10 text-xs font-bold text-teal">1</span>Chọn các lĩnh vực chuyên môn và gửi hồ sơ từ tài khoản hiện tại.</li>
            <li class="flex gap-2"><span class="flex size-6 shrink-0 items-center justify-center rounded-full bg-teal/10 text-xs font-bold text-teal">2</span>Quản trị viên xem xét năng lực và phê duyệt từng lĩnh vực phù hợp.</li>
            <li class="flex gap-2"><span class="flex size-6 shrink-0 items-center justify-center rounded-full bg-teal/10 text-xs font-bold text-teal">3</span>Tài khoản được cấp quyền Nhà phát triển khóa học cho đúng các lĩnh vực đã duyệt.</li>
          </ol>
          <p class="mt-4 rounded-xl bg-background p-3 text-xs leading-5 text-muted">Không tạo tài khoản mới. Vai trò hiện tại được giữ nguyên trong thời gian chờ duyệt.</p>
        </article>

        <article class="rounded-2xl border border-teal/20 bg-teal/5 p-5 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="font-bold text-navy">Trạng thái hồ sơ</h2>
            <CheckCircle2 :size="19" class="text-teal" aria-hidden="true" />
          </div>
          <p class="text-sm font-semibold text-navy">
            {{ loading ? 'Đang tải...' : application.status === 'pending' ? 'Đang chờ xét duyệt' : application.status === 'approved' ? 'Đã được phê duyệt' : application.status === 'rejected' ? 'Bị từ chối' : 'Chưa đăng ký' }}
          </p>
          <p class="text-xs text-muted">Thời gian gửi: {{ formatDate(application.submittedAt) }}</p>

          <div v-if="application.categories.length" class="space-y-1.5 pt-1">
            <p class="text-xs font-semibold text-navy">Lĩnh vực đã đăng ký:</p>
            <div v-for="cat in application.categories" :key="cat.maDanhMuc" class="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs">
              <div class="flex items-center justify-between gap-2">
                <span class="font-medium text-navy">{{ cat.tenDanhMuc }}</span>
                <span :class="cat.trangThai === 'APPROVED' ? 'text-emerald-700 font-semibold' : cat.trangThai === 'REJECTED' ? 'text-red-700 font-semibold' : 'text-amber-700 font-semibold'">
                  {{ categoryStatusLabel(cat.trangThai) }}
                </span>
              </div>
              <p v-if="cat.lyDoTuChoi" class="mt-1 text-[11px] text-red-700">Lý do: {{ cat.lyDoTuChoi }}</p>
            </div>
          </div>

          <a
            v-if="application.evidenceUrl"
            :href="application.evidenceUrl"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline"
          >
            <span>Xem liên kết minh chứng</span>
            <ExternalLink :size="12" aria-hidden="true" />
          </a>

          <p v-if="application.status === 'rejected' && application.rejectionReason" class="whitespace-pre-line text-xs text-red-700">
            {{ application.rejectionReason }}
          </p>
        </article>
      </aside>
    </div>
    <ToastMessage :message="toastMessage" @close="toastMessage = ''" />
  </div>
</template>
