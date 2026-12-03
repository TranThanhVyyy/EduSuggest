<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, Eye, RefreshCw, RotateCcw } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import {
  extractApiError,
  fetchAdminCourses,
  fetchAdminQueueJobs,
  formatDateTimeVi,
  retryAdminQueueJob,
} from '@/service/adminPhase3ApiService'

const QUEUE_STATUSES = [
  { key: '', label: 'Tất cả', tone: 'neutral' },
  { key: 'MISSING_QUEUE', label: 'Thiếu lệnh phân công', tone: 'danger' },
  { key: 'PENDING', label: 'Đang chờ xử lý', tone: 'warning' },
  { key: 'PROCESSING', label: 'Đang phân công', tone: 'info' },
  { key: 'RETRYING', label: 'Đang thử lại', tone: 'amber' },
  { key: 'WAITING_ELIGIBLE', label: 'Chưa có chuyên gia phù hợp', tone: 'navy' },
  { key: 'DONE', label: 'Đã phân công', tone: 'success' },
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
const statusFilter = ref('')
const targetTypeFilter = ref('')
const limit = 25
const offset = ref(0)
const retryBusyId = ref(null)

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
const visibleJobs = computed(() => (statusFilter.value === 'MISSING_QUEUE' ? [] : jobs.value))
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

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const queueStatus = statusFilter.value === 'MISSING_QUEUE' ? '' : statusFilter.value
    const [queueResult, courseResult] = await Promise.allSettled([
      fetchAdminQueueJobs({
        status: queueStatus,
        targetType: targetTypeFilter.value,
        limit,
        offset: offset.value,
      }),
      fetchAdminCourses(),
    ])
    jobs.value = queueResult.status === 'fulfilled' && Array.isArray(queueResult.value) ? queueResult.value : []
    courses.value = courseResult.status === 'fulfilled' && Array.isArray(courseResult.value) ? courseResult.value : []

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
    error.value = extractApiError(err, 'Không thể tải danh sách hàng đợi phân công.')
  } finally {
    loading.value = false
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
        <p class="text-xs font-semibold uppercase tracking-wider text-teal">Điều phối kiểm duyệt tự động</p>
        <h1 class="mt-1 text-2xl font-bold tracking-tight text-navy">Hàng đợi phân công kiểm duyệt</h1>
        <p class="mt-1 text-sm text-muted">
          Theo dõi các khóa học và tài liệu đang chờ phân công chuyên gia, nguyên nhân chờ và kích hoạt thử lại khi đủ điều kiện.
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

    <!-- Status Pills + Target Filter -->
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap gap-1.5" role="tablist" aria-label="Lọc trạng thái hàng đợi">
        <button
          v-for="st in QUEUE_STATUSES"
          :key="st.key || 'ALL'"
          type="button"
          role="tab"
          :aria-selected="statusFilter === st.key"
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
                    <p class="mt-1 text-[11px] text-muted">Vòng kiểm duyệt {{ course.soVongKiemDuyetHienTai || 0 }}</p>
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
              </td>
              <td class="px-4 py-3 text-muted">Chưa lên lịch</td>
              <td class="px-4 py-3 text-muted">Chưa phân công</td>
              <td class="px-4 py-3 text-right">
                <RouterLink
                  :to="{ name: 'admin-course-detail', params: { id: course.maKhoaHoc } }"
                  class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-2.5 py-1.5 font-semibold text-navy hover:bg-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                >
                  <Eye :size="13" aria-hidden="true" />
                  <span>Xem chi tiết</span>
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div v-if="!loading && visibleJobs.length" class="overflow-x-auto rounded-xl border border-border bg-surface">
      <table class="min-w-full divide-y divide-border text-left text-xs">
        <thead class="bg-subtle/70 text-[11px] font-semibold uppercase tracking-wider text-muted">
          <tr>
            <th class="px-4 py-3">Nội dung chờ phân công</th>
            <th class="px-4 py-3">Nguồn yêu cầu</th>
            <th class="px-4 py-3">Trạng thái</th>
            <th class="px-4 py-3">Chuyên gia phụ trách</th>
            <th class="px-4 py-3">Số lần thử</th>
            <th class="px-4 py-3">Lần thử tiếp theo</th>
            <th class="px-4 py-3">Lý do chờ / Ghi chú</th>
            <th class="px-4 py-3 text-right">Thao tác</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-border/70">
          <tr v-for="job in visibleJobs" :key="job.maCongViec" class="hover:bg-subtle/40">
            <td class="px-4 py-3 max-w-sm">
              <div class="flex min-w-0 items-center gap-3">
                <UiCourseCover
                  :source="courseForJob(job)?.hinhAnh"
                  :alt="`Ảnh bìa ${job.tieuDeDoiTuong || 'khóa học'}`"
                  class="h-12 w-20 rounded-lg"
                />
                <div class="min-w-0">
                  <div class="flex flex-wrap items-center gap-1.5">
                    <span class="rounded bg-subtle px-1.5 py-0.5 text-[10px] font-semibold text-navy">
                      {{ targetTypeLabel(job.loaiDoiTuong) }}
                    </span>
                    <span v-if="job.tenDanhMuc" class="text-[11px] font-medium text-teal-dark">{{ job.tenDanhMuc }}</span>
                  </div>
                  <p class="mt-1 line-clamp-2 font-semibold text-navy">{{ job.tieuDeDoiTuong || 'Nội dung chưa có tên' }}</p>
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
              <span class="rounded bg-subtle px-2 py-0.5 text-[11px] font-medium text-navy">
                {{ eventLabel(job.loaiSuKien) }}
              </span>
              <p class="mt-1 text-[11px] text-muted">Vòng kiểm duyệt {{ job.soVongKiemDuyet }}</p>
              <p class="mt-1 text-[11px] text-muted">Gửi lúc {{ formatDateTimeVi(job.ngayTao) }}</p>
            </td>

            <td class="px-4 py-3">
              <UiStatusBadge :tone="statusMeta(job.trangThai).tone" :label="statusMeta(job.trangThai).label" />
            </td>

            <td class="px-4 py-3 text-ink">
              {{ courseForJob(job)?.chuyenGiaPhanCong || 'Chưa phân công' }}
            </td>

            <td class="px-4 py-3 font-semibold text-navy tabular-nums">
              {{ job.soLanThu }} / {{ job.soLanThuToiDa }}
            </td>

            <td class="px-4 py-3 tabular-nums text-ink">
              {{ formatDateTimeVi(job.thoiDiemChayTiepTheo) }}
            </td>

            <td class="px-4 py-3 max-w-xs">
              <p v-if="job.lyDoCho" class="font-medium text-amber-dark">{{ job.lyDoCho }}</p>
              <p v-if="job.loiGanNhat" class="text-danger">{{ job.loiGanNhat }}</p>
              <span v-if="!job.lyDoCho && !job.loiGanNhat" class="text-muted">—</span>
            </td>

            <td class="px-4 py-3 text-right">
              <div class="inline-flex items-center gap-1.5">
                <RouterLink
                  v-if="job.loaiDoiTuong === 'COURSE' && job.maKhoaHoc"
                  :to="{ name: 'admin-course-detail', params: { id: job.maKhoaHoc } }"
                  class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-navy hover:bg-subtle"
                >
                  <Eye :size="13" aria-hidden="true" />
                  <span>Xem chi tiết</span>
                </RouterLink>
                <button
                  v-if="canRetry(job)"
                  type="button"
                  class="inline-flex items-center gap-1 rounded-lg bg-teal px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-dark disabled:opacity-50"
                  :disabled="retryBusyId === job.maCongViec"
                  @click="handleRetry(job)"
                >
                  <RotateCcw :size="13" aria-hidden="true" />
                  <span>{{ retryBusyId === job.maCongViec ? 'Đang gửi...' : 'Thử phân công lại' }}</span>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="!loading && statusFilter !== 'MISSING_QUEUE' && visibleJobs.length" class="flex items-center justify-between">
      <p class="text-xs text-muted tabular-nums">
        Trang {{ currentPage }} · Hiển thị {{ visibleJobs.length }} yêu cầu
      </p>
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="offset === 0"
          @click="offset = Math.max(0, offset - limit); loadData()"
        >
          <ChevronLeft :size="14" aria-hidden="true" />
          <span>Trang trước</span>
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="visibleJobs.length < limit"
          @click="offset += limit; loadData()"
        >
          <span>Trang sau</span>
          <ChevronRight :size="14" aria-hidden="true" />
        </button>
      </div>
    </div>
  </section>
</template>
