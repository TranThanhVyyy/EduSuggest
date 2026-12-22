<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { Check, ChevronLeft, ChevronRight, ClipboardList, Eye, RefreshCw, RotateCcw, Send, UserCheck, Users, Wrench, X } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import {
  extractApiError,
  fetchAdminCourses,
  fetchAdminQueueHealth,
  fetchAdminQueueJobs,
  fetchAdminTargetCandidates,
  formatDateTimeVi,
  formatEligibilityReason,
  formatEligibilityReasons,
  manualAssignExpert,
  recoverAdminCourseQueue,
  requestAdminCourseResubmit,
  retryAdminQueueJob,
} from '@/service/adminPhase3ApiService'
import { scrollPageToTop } from '@/utils/scroll'

const QUEUE_STATUSES = [
  { key: '', label: 'Tất cả', tone: 'neutral' },
  { key: 'MISSING_QUEUE', label: 'Thiếu lệnh phân công', tone: 'danger' },
  { key: 'PENDING', label: 'Đang chờ xử lý', tone: 'warning' },
  { key: 'PROCESSING', label: 'Đang phân công', tone: 'info' },
  { key: 'RETRYING', label: 'Đang thử lại', tone: 'amber' },
  { key: 'WAITING_ELIGIBLE', label: 'Chưa có chuyên gia phù hợp', tone: 'navy' },
  { key: 'DONE', label: 'Đã xử lý lệnh', tone: 'success' },
  { key: 'FAILED', label: 'Không thể phân công', tone: 'danger' },
  { key: 'CANCELLED', label: 'Đã hủy', tone: 'neutral' },
]

const EVENT_LABELS = {
  SUBMIT: 'Gửi duyệt mới',
  RESUBMIT: 'Gửi duyệt lại',
  REASSIGN_DECLINED: 'Phân công lại sau từ chối',
  REASSIGN_EXPIRED: 'Phân công lại do quá hạn',
  REASSIGN_CANCELLED: 'Phân công lại sau thu hồi',
  ADMIN_RETRY: 'Quản trị viên kích hoạt lại',
}

const loading = ref(true)
const error = ref('')
const feedback = ref('')
const jobs = ref([])
const courses = ref([])
const queueHealth = ref(null)
const statusFilter = ref('')
const targetTypeFilter = ref('')
const limit = 10
const offset = ref(0)
let loadRequest = 0
const healthUnavailable = ref(false)
const retryBusyId = ref(null)
const actionBusyKey = ref('')
const candidateModal = ref({ open: false, loading: false, title: '', data: null, error: '' })
const manualModal = ref({
  open: false,
  loading: false,
  busy: false,
  targetType: 'MATERIAL',
  targetId: null,
  title: '',
  expertId: '',
  reason: '',
  data: null,
  error: '',
  submitError: '',
})

async function openManualAssignModal(job) {
  const targetId = job.maKhoaHoc || job.maTaiLieu
  if (!targetId) return
  manualModal.value = {
    open: true,
    loading: true,
    busy: false,
    targetType: job.loaiDoiTuong || 'MATERIAL',
    targetId: Number(targetId),
    title: job.tieuDeDoiTuong || targetTypeLabel(job.loaiDoiTuong),
    expertId: '',
    reason: '',
    data: null,
    error: '',
    submitError: '',
  }
  try {
    const res = await fetchAdminTargetCandidates(manualModal.value.targetType, manualModal.value.targetId)
    manualModal.value.data = res
    const eligible = res?.eligibleCandidates || []
    if (eligible.length === 1) {
      manualModal.value.expertId = String(eligible[0].maChuyenGia)
    }
  } catch (err) {
    manualModal.value.error = extractApiError(err, 'Không thể tải danh sách chuyên gia phù hợp.')
  } finally {
    manualModal.value.loading = false
  }
}

async function submitManualAssign() {
  if (!manualModal.value.targetId || !manualModal.value.expertId) {
    manualModal.value.submitError = 'Vui lòng chọn chuyên gia đủ điều kiện.'
    return
  }
  if (manualModal.value.reason.trim().length < 5) {
    manualModal.value.submitError = 'Bắt buộc nhập lý do phân công thủ công (tối thiểu 5 ký tự).'
    return
  }
  manualModal.value.busy = true
  manualModal.value.submitError = ''
  try {
    await manualAssignExpert({
      loaiDoiTuong: manualModal.value.targetType,
      maDoiTuong: Number(manualModal.value.targetId),
      maChuyenGia: Number(manualModal.value.expertId),
      lyDoPhanCong: manualModal.value.reason.trim(),
    })
    manualModal.value.open = false
    feedback.value = 'Đã hủy lệnh phân công tự động và phân công thủ công thành công.'
    await loadData()
  } catch (err) {
    manualModal.value.submitError = extractApiError(err, 'Không thể phân công thủ công.')
  } finally {
    manualModal.value.busy = false
  }
}

const currentPage = computed(() => Math.floor(offset.value / limit) + 1)
const courseById = computed(() => new Map(courses.value.map((course) => [Number(course.maKhoaHoc), course])))
const showMissingQueue = computed(
  () =>
    (!targetTypeFilter.value || targetTypeFilter.value === 'COURSE') &&
    (!statusFilter.value || statusFilter.value === 'MISSING_QUEUE'),
)
const missingQueueCourses = computed(() => {
  if (!showMissingQueue.value) return []
  return courses.value
    .filter(
      (course) =>
        course.trangThaiDuyet === 'PENDING' &&
        !course.trangThaiHangDoi &&
        !course.chuyenGiaPhanCong &&
        Boolean(course.lyDoChuaPhanCong),
    )
    .sort((a, b) => Number(a.maKhoaHoc) - Number(b.maKhoaHoc))
})
const QUEUE_STATUS_PRIORITY = {
  WAITING_ELIGIBLE: 0,
  FAILED: 1,
  RETRYING: 2,
  PENDING: 3,
  PROCESSING: 4,
  DONE: 5,
  CANCELLED: 6,
}
const visibleJobs = computed(() => {
  if (statusFilter.value === 'MISSING_QUEUE') return []
  return [...jobs.value.slice(0, limit)].sort((a, b) => {
    const pDiff = (QUEUE_STATUS_PRIORITY[a?.trangThai] ?? 7) - (QUEUE_STATUS_PRIORITY[b?.trangThai] ?? 7)
    if (pDiff !== 0) return pDiff
    const tDiff = new Date(b?.ngayTao || 0).getTime() - new Date(a?.ngayTao || 0).getTime()
    if (tDiff !== 0) return tDiff
    return Number(b?.maCongViec || 0) - Number(a?.maCongViec || 0)
  })
})
const hasNextPage = computed(() => jobs.value.length > limit)
const hasResults = computed(() => visibleJobs.value.length > 0 || missingQueueCourses.value.length > 0)

function statusMeta(status) {
  return QUEUE_STATUSES.find((s) => s.key === status) || { label: 'Không xác định', tone: 'neutral' }
}

function targetTypeLabel(type) {
  if (type === 'COURSE') return 'Khóa học'
  if (type === 'MATERIAL') return 'Tài liệu'
  return 'Nội dung'
}

function eventLabel(eventType) {
  return EVENT_LABELS[eventType] || 'Yêu cầu phân công'
}

function formatPrice(value) {
  if (value === null || value === undefined || Number(value) <= 0) return 'Miễn phí'
  return `${new Intl.NumberFormat('vi-VN').format(Number(value))} đ`
}

function canRetry(job) {
  return ['WAITING_ELIGIBLE', 'FAILED', 'RETRYING'].includes(job.trangThai)
}

function courseForJob(job) {
  if (job.loaiDoiTuong !== 'COURSE' || !job.maKhoaHoc) return null
  return courseById.value.get(Number(job.maKhoaHoc)) || null
}

function assignedExpertLabel(job) {
  const course = courseForJob(job)
  if (course?.chuyenGiaPhanCong && Number(course.soVongKiemDuyetHienTai) === Number(job.soVongKiemDuyet)) {
    return course.chuyenGiaPhanCong
  }
  if (job.trangThai === 'DONE') return 'Xem lịch sử phân công'
  return '—'
}

async function loadData() {
  const request = ++loadRequest
  loading.value = true
  error.value = ''
  try {
    const missingOnly = statusFilter.value === 'MISSING_QUEUE'
    const [queueResult, courseResult, healthResult] = await Promise.allSettled([
      missingOnly ? Promise.resolve([]) : fetchAdminQueueJobs({
        status: statusFilter.value,
        targetType: targetTypeFilter.value,
        limit: limit + 1,
        offset: offset.value,
      }),
      fetchAdminCourses(),
      fetchAdminQueueHealth(),
    ])
    if (request !== loadRequest) return
    jobs.value = queueResult.status === 'fulfilled' && Array.isArray(queueResult.value) ? queueResult.value : []
    courses.value = courseResult.status === 'fulfilled' && Array.isArray(courseResult.value) ? courseResult.value : []
    queueHealth.value = healthResult.status === 'fulfilled' ? healthResult.value : null
    healthUnavailable.value = healthResult.status === 'rejected'

    if (!missingOnly && queueResult.status === 'fulfilled' && !jobs.value.length && offset.value > 0) {
      offset.value = Math.max(0, offset.value - limit)
      return loadData()
    }

    if (queueResult.status === 'rejected' && courseResult.status === 'rejected') {
      throw queueResult.reason
    }
    if (queueResult.status === 'rejected') {
      error.value = extractApiError(
        queueResult.reason,
        'Không thể tải các yêu cầu đang nằm trong hàng đợi. Danh sách thiếu lệnh phân công vẫn được hiển thị.',
      )
    } else if (courseResult.status === 'rejected') {
      error.value = extractApiError(
        courseResult.reason,
        'Không thể đối chiếu các khóa học đang thiếu lệnh phân công. Các yêu cầu đã có trong hàng đợi vẫn được hiển thị.',
      )
    }
  } catch (err) {
    if (request !== loadRequest) return
    error.value = extractApiError(err, 'Không thể tải danh sách hàng đợi phân công.')
  } finally {
    if (request === loadRequest) loading.value = false
  }
}

async function handleRecoverCourse(course) {
  if (actionBusyKey.value) return
  if (!window.confirm(`Xác nhận khôi phục lệnh phân công cho khóa học "${course.tieuDe}"?`)) {
    return
  }
  actionBusyKey.value = `recover-${course.maKhoaHoc}`
  error.value = ''
  feedback.value = ''
  try {
    await recoverAdminCourseQueue(course.maKhoaHoc)
    feedback.value = `Đã khôi phục lệnh phân công cho khóa học #${course.maKhoaHoc} vào hàng đợi.`
    await loadData()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể khôi phục lệnh phân công cho khóa học.')
  } finally {
    actionBusyKey.value = ''
  }
}

async function handleRequestResubmit(course) {
  if (actionBusyKey.value) return
  if (!window.confirm(`Chuyển khóa học "${course.tieuDe}" sang trạng thái cần chỉnh sửa và thông báo Nhà phát triển khóa học gửi duyệt lại?`)) {
    return
  }
  actionBusyKey.value = `resubmit-${course.maKhoaHoc}`
  error.value = ''
  feedback.value = ''
  try {
    await requestAdminCourseResubmit(course.maKhoaHoc)
    feedback.value = `Đã chuyển khóa học #${course.maKhoaHoc} sang yêu cầu gửi duyệt lại và thông báo Nhà phát triển khóa học.`
    await loadData()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể gửi yêu cầu nộp duyệt lại.')
  } finally {
    actionBusyKey.value = ''
  }
}

async function openCandidatePreview(targetType, targetId, title) {
  candidateModal.value = { open: true, loading: true, title: title || `Nội dung #${targetId}`, data: null, error: '' }
  const preview = candidateModal.value
  try {
    preview.data = await fetchAdminTargetCandidates(targetType, targetId)
  } catch (err) {
    preview.error = extractApiError(err, 'Không thể tải danh sách chuyên gia phù hợp.')
  } finally {
    preview.loading = false
  }
}

async function handleRetry(job) {
  if (retryBusyId.value) return
  retryBusyId.value = job.maCongViec
  error.value = ''
  feedback.value = ''
  try {
    await retryAdminQueueJob(job.maCongViec)
    feedback.value = 'Đã kích hoạt thử phân công lại cho nội dung đã chọn.'
    await loadData()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể thử phân công lại nội dung đã chọn.')
  } finally {
    retryBusyId.value = null
  }
}

watch([statusFilter, targetTypeFilter], () => {
  offset.value = 0
  loadData()
})

onMounted(loadData)
</script>

<template>
  <section class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-navy">Hàng đợi phân công</h1>
        <p class="mt-1 text-sm text-muted">
          Theo dõi lệnh phân công khóa học và tài liệu, kiểm tra nguyên nhân chờ và thử lại khi đủ điều kiện.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <RouterLink
          :to="{ name: 'admin-assign-reviewer' }"
          class="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-navy hover:bg-subtle"
        >
          Danh sách phân công
        </RouterLink>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy/90"
          :disabled="loading"
          @click="loadData"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />
    <UiAlert v-if="feedback" variant="success" :message="feedback" dismissible @dismiss="feedback = ''" />
    <UiAlert v-if="healthUnavailable" variant="warning" message="Chưa tải được trạng thái hệ thống phân công. Bấm Làm mới để thử lại." />

    <!-- Real Queue Health & Worker Runtime Summary -->
    <section
      v-if="queueHealth"
      aria-label="Tổng quan hàng đợi và trạng thái tiến trình phân công"
      class="overflow-hidden rounded-xl border border-border bg-surface"
    >
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-teal/5 px-5 py-3">
        <h2 class="flex items-center gap-2.5 text-base font-bold text-teal-dark">
          <ClipboardList :size="18" aria-hidden="true" />
          Tình trạng phân công
        </h2>
        <UiStatusBadge
          :tone="!queueHealth.autoAssignmentWorkflowEnabled ? 'neutral' : queueHealth.worker?.workerRunning ? 'success' : 'warning'"
          :label="!queueHealth.autoAssignmentWorkflowEnabled ? 'Đã tắt phân công tự động' : queueHealth.worker?.workerRunning ? 'Phân công tự động đang chạy' : 'Tiến trình phân công chưa sẵn sàng'"
        />
      </div>

      <dl class="grid grid-cols-2 gap-px bg-border lg:grid-cols-4">
        <div class="bg-surface px-4 py-3 sm:px-5">
          <dt class="text-xs font-semibold text-muted">Lệnh đang mở</dt>
          <dd class="mt-1 text-2xl font-bold text-navy tabular-nums">{{ queueHealth.totalOpen }}</dd>
        </div>
        <div class="bg-surface px-4 py-3 sm:px-5">
          <dt class="text-xs font-semibold text-muted">Cần can thiệp</dt>
          <dd class="mt-1 text-2xl font-bold tabular-nums" :class="queueHealth.needsIntervention > 0 ? 'text-amber-dark' : 'text-navy'">
            {{ queueHealth.needsIntervention }}
          </dd>
        </div>
        <div class="bg-surface px-4 py-3 sm:px-5">
          <dt class="text-xs font-semibold text-muted">Lệnh đã xử lý</dt>
          <dd class="mt-1 text-2xl font-bold text-teal-dark tabular-nums">{{ queueHealth.done }}</dd>
        </div>
        <div class="bg-surface px-4 py-3 sm:px-5">
          <dt class="text-xs font-semibold text-muted">Chuyên gia đủ điều kiện</dt>
          <dd class="mt-1 text-2xl font-bold text-navy tabular-nums">{{ queueHealth.verifiedEligibleExperts }}</dd>
        </div>
      </dl>
      <details class="border-t border-border bg-background/60 px-5">
        <summary class="cursor-pointer py-3 text-sm font-semibold text-teal-dark">Chi tiết vận hành</summary>
        <dl class="grid grid-cols-2 gap-3 pb-3 text-xs sm:grid-cols-4">
          <div><dt class="text-muted">Thiếu lệnh phân công</dt><dd class="mt-1 font-semibold text-navy">{{ queueHealth.missingQueueTotal }}</dd></div>
          <div><dt class="text-muted">Đang xử lý</dt><dd class="mt-1 font-semibold text-navy">{{ queueHealth.processing }}</dd></div>
          <div><dt class="text-muted">Chờ chuyên gia phù hợp</dt><dd class="mt-1 font-semibold text-navy">{{ queueHealth.waitingEligible }}</dd></div>
          <div><dt class="text-muted">Đang thử lại</dt><dd class="mt-1 font-semibold text-navy">{{ queueHealth.retrying }}</dd></div>
        </dl>
        <p v-if="queueHealth.worker?.workerId || queueHealth.worker?.lastHeartbeatAt" class="break-words border-t border-border py-3 text-xs leading-relaxed text-muted">
          <span v-if="queueHealth.worker?.workerId">{{ queueHealth.worker.workerId }}<span v-if="queueHealth.worker.workerPid"> (mã tiến trình {{ queueHealth.worker.workerPid }})</span></span>
          <span v-if="queueHealth.worker?.lastHeartbeatAt" class="block">Tín hiệu gần nhất: {{ formatDateTimeVi(queueHealth.worker.lastHeartbeatAt) }}</span>
        </p>
      </details>
    </section>

    <!-- Status Pills + Target Filter -->
    <div class="flex flex-wrap items-end justify-between gap-3 rounded-xl border border-border bg-surface p-4">
      <div class="flex flex-wrap gap-1.5" role="group" aria-label="Lọc trạng thái hàng đợi">
        <button
          v-for="st in QUEUE_STATUSES"
          :key="st.key || 'ALL'"
          type="button"
          :aria-pressed="statusFilter === st.key"
          class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors"
          :class="
            statusFilter === st.key
              ? 'border-navy bg-navy text-white'
              : 'border-border bg-surface text-slate-600 hover:bg-subtle hover:text-navy'
          "
          @click="statusFilter = st.key"
        >
          {{ st.label }}
        </button>
      </div>

      <select
        v-model="targetTypeFilter"
        aria-label="Lọc loại nội dung"
        class="rounded-lg border border-border bg-surface px-3 py-1.5 text-xs text-ink focus:border-teal focus:outline-none"
      >
        <option value="">Tất cả loại nội dung</option>
        <option value="COURSE">Khóa học</option>
        <option value="MATERIAL">Tài liệu</option>
      </select>
    </div>

    <UiSkeleton v-if="loading" variant="table" :lines="6" />

    <UiEmptyState
      v-else-if="!hasResults"
      title="Chưa có yêu cầu nào trong hàng đợi"
      description="Hiện chưa có khóa học hoặc tài liệu nào đang nằm trong hàng đợi khớp với bộ lọc đã chọn."
    />

    <section
      v-if="!loading && missingQueueCourses.length"
      aria-labelledby="missing-queue-title"
      class="overflow-hidden rounded-xl border border-border bg-surface"
    >
      <div class="overflow-x-auto">
        <table class="min-w-[980px] w-full divide-y divide-border text-left text-xs">
          <caption id="missing-queue-title" class="sr-only">Nội dung chưa có lệnh phân công</caption>
          <thead class="bg-subtle/70 text-[11px] font-semibold uppercase tracking-wider text-muted">
            <tr>
              <th class="px-4 py-3 sm:px-5">Khóa học</th>
              <th class="px-4 py-3">Nhà phát triển khóa học và danh mục</th>
              <th class="px-4 py-3">Thời điểm gửi</th>
              <th class="px-4 py-3">Trạng thái và lý do</th>
              <th class="px-4 py-3">Lần xử lý tiếp theo</th>
              <th class="px-4 py-3">Chuyên gia phụ trách</th>
              <th class="px-4 py-3 text-right">Thao tác</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-border/70">
            <tr v-for="course in missingQueueCourses" :key="course.maKhoaHoc" class="hover:bg-subtle/40">
              <td class="max-w-sm px-4 py-3 sm:px-5">
                <div class="flex min-w-0 items-center gap-3">
                  <UiCourseCover
                    :source="course.hinhAnh"
                    :alt="`Ảnh bìa ${course.tieuDe || 'khóa học'}`"
                    class="h-12 w-20 rounded-lg"
                  />
                  <div class="min-w-0">
                    <p class="line-clamp-2 font-semibold leading-snug text-navy">
                      {{ course.tieuDe || 'Khóa học chưa có tên' }}
                    </p>
                  </div>
                </div>
              </td>
              <td class="max-w-xs px-4 py-3">
                <p class="font-medium text-ink">{{ course.tenNhaCungCap || 'Chưa có thông tin nhà phát triển khóa học' }}</p>
                <p class="mt-1 text-[11px] text-muted">{{ course.tenDanhMuc || 'Chưa phân loại' }}</p>
              </td>
              <td class="px-4 py-3 font-medium text-muted">Chưa ghi nhận</td>
              <td class="max-w-sm px-4 py-3">
                <UiStatusBadge tone="danger" label="Thiếu lệnh phân công" />
                <p class="mt-1.5 leading-relaxed text-slate-600">{{ course.lyDoChuaPhanCong }}</p>
                <p class="mt-1 text-[11px] text-muted">
                  <template v-if="Number(course.soVongKiemDuyetHienTai || 0) >= 1">
                    Người xử lý: <strong class="text-navy">Quản trị viên</strong> · Có thể khôi phục tự động: <strong class="text-teal-dark">Có</strong>
                  </template>
                  <template v-else>
                    Người xử lý: <strong class="text-navy">Nhà phát triển khóa học</strong> · Có thể khôi phục tự động: <strong class="text-danger">Không</strong>
                  </template>
                </p>
              </td>
              <td class="px-4 py-3 text-muted">Chưa lên lịch</td>
              <td class="px-4 py-3 text-muted">Chưa phân công</td>
              <td class="px-4 py-3 text-right whitespace-nowrap">
                <div class="inline-flex items-center justify-end gap-1.5">
                  <button
                    v-if="Number(course.soVongKiemDuyetHienTai || 0) >= 1"
                    type="button"
                    class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg bg-teal px-2.5 py-1.5 font-semibold text-white hover:bg-teal-dark disabled:opacity-50"
                    :disabled="actionBusyKey === `recover-${course.maKhoaHoc}`"
                    @click="handleRecoverCourse(course)"
                  >
                    <Wrench :size="13" class="shrink-0" aria-hidden="true" />
                    <span>Khôi phục lệnh</span>
                  </button>
                  <button
                    v-else
                    type="button"
                    class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg bg-amber px-2.5 py-1.5 font-semibold text-white hover:bg-amber-dark disabled:opacity-50"
                    :disabled="actionBusyKey === `resubmit-${course.maKhoaHoc}`"
                    @click="handleRequestResubmit(course)"
                  >
                    <Send :size="13" class="shrink-0" aria-hidden="true" />
                    <span>Yêu cầu gửi duyệt lại</span>
                  </button>
                  <RouterLink
                    :to="{ name: 'admin-course-detail', params: { id: course.maKhoaHoc } }"
                    class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface px-2.5 py-1.5 font-semibold text-navy hover:bg-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                  >
                    <Eye :size="13" class="shrink-0" aria-hidden="true" />
                    <span>Xem chi tiết</span>
                  </RouterLink>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="!loading && visibleJobs.length" class="min-w-0 overflow-hidden rounded-xl border border-border bg-surface">
      <h2 class="border-b border-border bg-teal/5 px-4 py-3 text-sm font-bold text-teal-dark">Danh sách lệnh phân công</h2>
      <div class="overflow-x-auto">
      <table class="w-full min-w-[66rem] divide-y divide-border text-left text-xs">
        <thead class="bg-subtle/70 text-[11px] font-semibold uppercase tracking-wider text-muted">
          <tr>
            <th class="px-4 py-3">Nội dung</th>
            <th class="px-4 py-3">Nguồn yêu cầu</th>
            <th class="px-4 py-3">Trạng thái lệnh</th>
            <th class="px-4 py-3">Chuyên gia phụ trách</th>
            <th class="px-4 py-3 text-right">Thao tác</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-border/70">
          <tr v-for="job in visibleJobs" :key="job.maCongViec" class="hover:bg-subtle/40">
            <td class="px-4 py-3 max-w-sm">
              <div class="flex min-w-0 items-start gap-3">
                <UiCourseCover
                  :source="courseForJob(job)?.hinhAnh"
                  :alt="`Ảnh bìa ${job.tieuDeDoiTuong || 'khóa học'}`"
                  class="h-12 w-16 shrink-0 rounded-lg"
                />
                <div class="min-w-0">
                  <div class="flex flex-wrap items-center gap-1.5">
                    <span class="rounded bg-subtle px-1.5 py-0.5 text-[10px] font-semibold text-navy">
                      {{ targetTypeLabel(job.loaiDoiTuong) }}
                    </span>
                    <span v-if="job.tenDanhMuc" class="text-[11px] font-medium text-teal-dark">{{ job.tenDanhMuc }}</span>
                  </div>
                  <p class="mt-1 break-words font-semibold text-navy">{{ job.tieuDeDoiTuong || 'Nội dung chưa có tên' }}</p>
                  <p v-if="job.tenNhaCungCap || job.soLuongBaiHoc !== null" class="mt-0.5 text-[11px] text-muted">
                    <span v-if="job.tenNhaCungCap">{{ job.tenNhaCungCap }}</span>
                    <span v-if="job.tenNhaCungCap && job.soLuongBaiHoc !== null"> · </span>
                    <span v-if="job.soLuongBaiHoc !== null">{{ job.soLuongBaiHoc }} bài học</span>
                    <span v-if="job.gia !== null && job.gia !== undefined"> · {{ formatPrice(job.gia) }}</span>
                  </p>
                </div>
              </div>
            </td>

            <td class="px-4 py-3">
              <span class="inline-block rounded bg-subtle px-2 py-0.5 text-[11px] font-medium text-navy">
                {{ eventLabel(job.loaiSuKien) }}
              </span>
              <p class="mt-1 text-[11px] text-muted">Gửi lúc {{ formatDateTimeVi(job.ngayTao) }}</p>
            </td>

            <td class="px-4 py-3">
              <UiStatusBadge :tone="statusMeta(job.trangThai).tone" :label="statusMeta(job.trangThai).label" />
              <details v-if="job.lyDoCho || job.loiGanNhat || canRetry(job)" class="mt-2 max-w-52">
                <summary class="cursor-pointer font-semibold text-teal-dark">Chi tiết xử lý lệnh</summary>
                <p v-if="job.lyDoCho" class="mt-1 break-words text-muted">
                  {{
                    String(job.lyDoCho)
                      .replace(/^MANUAL_ASSIGNED_BY_ADMIN.*$/i, 'Đã hủy lệnh tự động để chuyển sang phân công thủ công.')
                      .replace(/No eligible expert matches the target category and constraints\.?/gi, 'Hiện chưa có chuyên gia phù hợp chuyên môn hoặc còn trống tải để phân công tự động.')
                  }}
                </p>
                <p v-if="job.loiGanNhat" class="mt-1 break-words text-danger">{{ job.loiGanNhat }}</p>
                <p v-if="['RETRYING', 'FAILED'].includes(job.trangThai)" class="mt-1 tabular-nums text-muted">
                  Lượt thử lại đã dùng: {{ job.soLanThu }}/{{ job.soLanThuToiDa }}
                </p>
                <p v-if="job.trangThai === 'RETRYING'" class="mt-1 text-muted">
                  Dự kiến chạy lại: {{ formatDateTimeVi(job.thoiDiemChayTiepTheo) }}
                </p>
              </details>
            </td>

            <td class="px-4 py-3 text-ink">
              <RouterLink
                v-if="assignedExpertLabel(job) === 'Xem lịch sử phân công'"
                :to="{ name: 'admin-assign-reviewer' }"
                class="font-semibold text-teal-dark hover:underline"
              >Xem lịch sử phân công</RouterLink>
              <span v-else>{{ assignedExpertLabel(job) }}</span>
            </td>

            <td class="px-4 py-3 text-right whitespace-nowrap">
              <div class="inline-flex items-center justify-end gap-1.5">
                <RouterLink
                  v-if="job.loaiDoiTuong === 'COURSE' && job.maKhoaHoc"
                  :to="{ name: 'admin-course-detail', params: { id: job.maKhoaHoc } }"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-navy hover:bg-subtle"
                >
                  <Eye :size="13" class="shrink-0" aria-hidden="true" />
                  <span>Xem chi tiết</span>
                </RouterLink>
                <button
                  v-if="!['DONE', 'CANCELLED'].includes(job.trangThai) && (job.maKhoaHoc || job.maTaiLieu)"
                  type="button"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-navy hover:bg-subtle"
                  @click="openCandidatePreview(job.loaiDoiTuong, job.maKhoaHoc || job.maTaiLieu, job.tieuDeDoiTuong)"
                >
                  <Users :size="13" class="shrink-0" aria-hidden="true" />
                  <span>Xem ứng viên</span>
                </button>
                <button
                  v-if="!['DONE', 'CANCELLED'].includes(job.trangThai) && (job.maKhoaHoc || job.maTaiLieu)"
                  type="button"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-teal/40 bg-teal/5 px-2.5 py-1.5 text-xs font-semibold text-teal-dark hover:bg-teal/10"
                  @click="openManualAssignModal(job)"
                >
                  <UserCheck :size="13" class="shrink-0" aria-hidden="true" />
                  <span>Phân công thủ công</span>
                </button>
                <button
                  v-if="canRetry(job)"
                  type="button"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg bg-teal px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-dark disabled:opacity-50"
                  :disabled="retryBusyId === job.maCongViec"
                  @click="handleRetry(job)"
                >
                  <RotateCcw :size="13" class="shrink-0" aria-hidden="true" />
                  <span>{{ retryBusyId === job.maCongViec ? 'Đang gửi...' : 'Thử phân công lại' }}</span>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
      </div>
    </section>

    <div v-if="!loading && statusFilter !== 'MISSING_QUEUE' && (offset > 0 || hasNextPage)" class="flex flex-wrap items-center justify-between gap-3">
      <p class="text-xs text-muted tabular-nums">
        Trang {{ currentPage }} · Hiển thị {{ visibleJobs.length }} yêu cầu
      </p>
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="offset === 0"
          @click="offset = Math.max(0, offset - limit); loadData(); scrollPageToTop()"
        >
          <ChevronLeft :size="14" aria-hidden="true" />
          <span>Trang trước</span>
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="!hasNextPage"
          @click="offset += limit; loadData(); scrollPageToTop()"
        >
          <span>Trang sau</span>
          <ChevronRight :size="14" aria-hidden="true" />
        </button>
      </div>
    </div>

    <!-- Eligible Experts Preview Modal -->
    <div
      v-if="candidateModal.open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Danh sách chuyên gia phù hợp"
      @click.self="candidateModal.open = false"
    >
      <div class="w-full max-w-2xl rounded-xl border border-border bg-surface p-5 shadow-xl">
        <div class="flex items-start justify-between gap-3 border-b border-border pb-3">
          <div>
            <h2 class="text-base font-bold text-navy">Chuyên gia phù hợp</h2>
            <p class="mt-0.5 text-xs text-muted">{{ candidateModal.title }}</p>
          </div>
          <button
            type="button"
            class="rounded-lg p-1 text-muted hover:bg-subtle hover:text-navy"
            aria-label="Đóng"
            @click="candidateModal.open = false"
          >
            <X :size="16" aria-hidden="true" />
          </button>
        </div>

        <div class="mt-4 max-h-[60vh] space-y-4 overflow-y-auto text-xs">
          <UiSkeleton v-if="candidateModal.loading" variant="table" :lines="4" />
          <UiAlert v-else-if="candidateModal.error" variant="danger" :message="candidateModal.error" />
          <template v-else-if="candidateModal.data">
            <div v-if="candidateModal.data.targetError" class="rounded-lg border border-amber/30 bg-amber/10 p-3 text-amber-dark">
              Trạng thái đối tượng: {{ formatEligibilityReason(candidateModal.data.targetError) }}
            </div>

            <div>
              <p class="font-semibold text-navy">
                Đủ điều kiện ({{ candidateModal.data.eligibleCount }})
              </p>
              <ul v-if="candidateModal.data.eligibleCandidates?.length" class="mt-2 divide-y divide-border/70 rounded-lg border border-border">
                <li
                  v-for="cand in candidateModal.data.eligibleCandidates"
                  :key="cand.maChuyenGia"
                  class="flex items-center justify-between gap-3 px-3 py-2"
                >
                  <div>
                    <p class="font-semibold text-navy">{{ cand.hoTen }}</p>
                    <p class="text-[11px] text-muted">
                      {{ cand.matchedSpecialtyName }} ({{ cand.matchType === 'PRIMARY' ? 'Chuyên môn chính' : 'Chuyên môn phụ' }})
                      · Tải: {{ cand.activeAssignments }}/{{ cand.maxAssignments }}
                    </p>
                  </div>
                  <span class="rounded bg-teal/15 px-2 py-0.5 font-semibold text-teal-dark tabular-nums">
                    {{ cand.activeAssignments }}/{{ cand.maxAssignments }} nhiệm vụ
                  </span>
                </li>
              </ul>
              <p v-else class="mt-1.5 text-muted">Hiện chưa có chuyên gia nào đủ điều kiện cho danh mục này.</p>
            </div>

            <div v-if="candidateModal.data.excludedSample?.length">
              <p class="font-semibold text-navy">
                Chuyên gia không đủ điều kiện ({{ candidateModal.data.excludedCount }})
              </p>
              <ul class="mt-2 space-y-1 text-[11px] text-muted">
                <li v-for="ex in candidateModal.data.excludedSample" :key="ex.maChuyenGia">
                  <strong class="text-ink">{{ ex.hoTen }}:</strong> {{ formatEligibilityReasons(ex.reasons) }}
                </li>
              </ul>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- In-Place Manual Assignment Modal -->
    <div
      v-if="manualModal.open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-label="Phân công thủ công ngoại lệ"
      @click.self="manualModal.open = false"
    >
      <div class="w-full max-w-xl rounded-2xl border border-border bg-surface p-6 shadow-2xl">
        <div class="flex items-start justify-between gap-3 border-b border-border/80 pb-3.5">
          <div class="min-w-0">
            <span class="inline-block rounded bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy">
              {{ targetTypeLabel(manualModal.targetType) }}
            </span>
            <h2 class="mt-1 text-base font-bold text-navy">Phân công thủ công (Ngoại lệ)</h2>
            <p class="mt-0.5 line-clamp-2 text-xs font-medium text-slate-600">{{ manualModal.title }}</p>
            <p class="mt-1 text-[11px] text-muted">
              Khi xác nhận, lệnh phân công tự động đang chờ trong hàng đợi sẽ được tự động hủy.
            </p>
          </div>
          <button
            type="button"
            class="rounded-lg p-1 text-muted hover:bg-subtle hover:text-navy"
            aria-label="Đóng"
            @click="manualModal.open = false"
          >
            <X :size="16" aria-hidden="true" />
          </button>
        </div>

        <UiAlert v-if="manualModal.submitError" class="mt-3" variant="danger" :message="manualModal.submitError" />

        <div class="mt-4 max-h-[62vh] space-y-4 overflow-y-auto pr-1 text-xs">
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="font-semibold text-navy">Chọn chuyên gia đủ điều kiện <span class="text-danger">*</span></span>
              <span v-if="manualModal.data" class="text-[11px] font-semibold text-teal-dark tabular-nums">
                {{ manualModal.data.eligibleCount || 0 }} phù hợp
              </span>
            </div>

            <UiSkeleton v-if="manualModal.loading" variant="text" :lines="3" />
            <UiAlert v-else-if="manualModal.error" variant="danger" :message="manualModal.error" />

            <template v-else-if="manualModal.data">
              <div
                v-if="manualModal.data.targetError"
                class="rounded-lg border border-amber/30 bg-amber/10 px-3 py-2.5 text-amber-dark"
              >
                {{ formatEligibilityReason(manualModal.data.targetError) }}
              </div>

              <div v-if="manualModal.data.eligibleCandidates?.length" class="max-h-48 space-y-1.5 overflow-y-auto">
                <button
                  v-for="cand in manualModal.data.eligibleCandidates"
                  :key="cand.maChuyenGia"
                  type="button"
                  class="flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2.5 text-left transition-colors"
                  :class="
                    String(manualModal.expertId) === String(cand.maChuyenGia)
                      ? 'border-teal bg-teal/[0.06]'
                      : 'border-border bg-canvas hover:border-slate-300'
                  "
                  @click="manualModal.expertId = String(cand.maChuyenGia)"
                >
                  <div class="min-w-0 flex-1">
                    <div class="flex items-center gap-2">
                      <span class="truncate font-semibold text-navy">{{ cand.hoTen }}</span>
                      <span
                        class="shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold"
                        :class="cand.matchType === 'PRIMARY' ? 'bg-teal/15 text-teal-dark' : 'bg-subtle text-slate-600'"
                      >
                        {{ cand.matchType === 'PRIMARY' ? 'Chuyên môn chính' : 'Chuyên môn phụ' }}
                      </span>
                    </div>
                    <p class="mt-0.5 truncate text-[11px] text-muted">
                      {{ cand.matchedSpecialtyName }} · Đang xử lý {{ cand.activeAssignments }}/{{ cand.maxAssignments }} nhiệm vụ
                    </p>
                  </div>
                  <Check
                    v-if="String(manualModal.expertId) === String(cand.maChuyenGia)"
                    :size="16"
                    class="shrink-0 text-teal"
                    aria-hidden="true"
                  />
                </button>
              </div>

              <div v-else class="rounded-lg border border-amber/30 bg-amber/10 px-3 py-2.5 text-amber-dark">
                <p class="font-semibold">Hiện chưa có chuyên gia nào đủ điều kiện cho nội dung này.</p>
                <p class="mt-0.5 text-[11px]">
                  Các chuyên gia cùng chuyên môn có thể đang đủ tải hoặc chưa được xác minh hồ sơ.
                </p>
              </div>

              <details v-if="manualModal.data.excludedSample?.length" class="rounded-lg border border-border/70 bg-subtle/40 px-3 py-2">
                <summary class="cursor-pointer font-semibold text-slate-600">
                  Xem lý do không đủ điều kiện ({{ manualModal.data.excludedCount }})
                </summary>
                <ul class="mt-2 max-h-32 space-y-1 overflow-y-auto text-[11px] text-muted">
                  <li v-for="ex in manualModal.data.excludedSample" :key="ex.maChuyenGia">
                    <strong class="text-ink">{{ ex.hoTen }}:</strong> {{ formatEligibilityReasons(ex.reasons) }}
                  </li>
                </ul>
              </details>
            </template>
          </div>

          <label class="block font-semibold text-navy">
            Lý do phân công thủ công <span class="text-danger">*</span>
            <textarea
              v-model="manualModal.reason"
              rows="2"
              placeholder="Ghi rõ lý do ngoại lệ (tối thiểu 5 ký tự)..."
              class="mt-1.5 w-full rounded-lg border border-border bg-canvas p-2.5 text-xs font-normal text-ink focus:border-teal focus:outline-none"
            />
          </label>
        </div>

        <div class="mt-5 flex justify-end gap-2 border-t border-border/70 pt-3.5">
          <button
            type="button"
            class="rounded-lg border border-border px-3.5 py-2 text-xs font-semibold text-navy hover:bg-subtle"
            :disabled="manualModal.busy"
            @click="manualModal.open = false"
          >
            Hủy bỏ
          </button>
          <button
            type="button"
            class="rounded-lg bg-teal px-4 py-2 text-xs font-semibold text-white hover:bg-teal-dark disabled:opacity-50"
            :disabled="manualModal.busy || !manualModal.expertId"
            @click="submitManualAssign"
          >
            {{ manualModal.busy ? 'Đang phân công...' : 'Xác nhận phân công' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
