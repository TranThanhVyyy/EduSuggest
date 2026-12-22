<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Clock,
  ExternalLink,
  FileText,
  Play,
  Save,
  Send,
  Video,
  XCircle,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import CourseReviewsPanel from '@/components/shared/CourseReviewsPanel.vue'
import CourseSimilarityPanel from '@/components/shared/CourseSimilarityPanel.vue'
import CourseToolsPanel from '@/components/shared/CourseToolsPanel.vue'
import { fetchExpertCourseSimilarity } from '@/service/learningToolApiService'
import { formatDateTimeVi } from '@/service/adminPhase3ApiService'
import {
  fetchExpertLessonQuiz,
  fetchExpertVideoStreamTicket,
} from '@/service/expertApiService'
import { openMaterialFile } from '@/service/materialFileService'
import {
  acceptMyAssignment,
  extractApiError,
  fetchMyAssignmentDetail,
  saveMyAssignmentDraft,
  startMyAssignment,
  submitMyAssignmentDecision,
} from '@/service/expertPhase3ApiService'

const route = useRoute()
const router = useRouter()
const assignmentId = computed(() => Number(route.params.assignmentId))

const loading = ref(true)
const error = ref('')
const feedback = ref('')
const detail = ref(null)
const selectedLessonIdx = ref(0)

const savingDraft = ref(false)
const lastDraftSavedAt = ref('')
const isDirty = ref(false)
const confirmOpen = ref(false)
const submitting = ref(false)
const actionBusy = ref(false)
const openingMaterialId = ref('')
const lessonVideoPreviews = reactive({})
const lessonQuizPreviews = reactive({})
const similarityLoading = ref(false)
const similarityResult = ref(null)
const similarityError = ref('')

const form = reactive({
  trangThai: 'APPROVED',
  diemKyThuat: '',
  diemNoiDung: '',
  noiDungDanhGia: '',
  ghiChu: '',
})

const DECISION_OPTIONS = [
  {
    value: 'APPROVED',
    label: 'Phê duyệt học thuật',
    hint: 'Đạt yêu cầu chuyên môn',
    icon: CheckCircle2,
    activeClass: 'border-teal bg-teal-light/40 text-navy',
    iconClass: 'text-teal',
  },
  {
    value: 'NEEDS_REVISION',
    label: 'Yêu cầu chỉnh sửa',
    hint: 'Trả lại để bổ sung',
    icon: AlertTriangle,
    activeClass: 'border-amber bg-amber-light/50 text-navy',
    iconClass: 'text-amber-dark',
  },
  {
    value: 'REJECTED',
    label: 'Từ chối nội dung',
    hint: 'Không đạt tiêu chuẩn',
    icon: XCircle,
    activeClass: 'border-danger bg-rose-50 text-navy',
    iconClass: 'text-danger',
  },
]

const canEditReview = computed(() =>
  ['ACCEPTED', 'IN_PROGRESS'].includes(detail.value?.trangThai || ''),
)
const isCourse = computed(() => detail.value?.loaiDoiTuong === 'COURSE')
const content = computed(() => detail.value?.noiDungKiemDuyet || null)
const lessonsList = computed(() => (Array.isArray(content.value?.baiHocs) ? content.value.baiHocs : []))
const activeLesson = computed(() => lessonsList.value[selectedLessonIdx.value] || null)

const avgScore = computed(() => {
  const k = form.diemKyThuat !== '' ? Number(form.diemKyThuat) : null
  const n = form.diemNoiDung !== '' ? Number(form.diemNoiDung) : null
  if (k === null && n === null) return null
  if (k !== null && n !== null) return ((k + n) / 2).toFixed(1)
  return (k ?? n).toFixed(1)
})

const ASSIGNMENT_STATUS_LABELS = {
  ASSIGNED: 'Chờ tiếp nhận',
  ACCEPTED: 'Đang kiểm duyệt',
  IN_PROGRESS: 'Đang thẩm định',
  COMPLETED: 'Đã hoàn thành',
  EXPIRED: 'Hết hạn',
  REVOKED: 'Đã thu hồi',
  REASSIGNED: 'Đã chuyển phân công',
}

function assignmentStatusLabel(st) {
  return ASSIGNMENT_STATUS_LABELS[st] || st || 'Đang xử lý'
}

function markDirty() {
  isDirty.value = true
}

async function openReviewMaterial(material) {
  openingMaterialId.value = String(material.maTaiLieu)
  error.value = ''
  try {
    await openMaterialFile({
      id: material.maTaiLieu,
      fileUrl: material.duongDanTep,
      title: material.tieuDe,
    })
  } catch (err) {
    error.value = extractApiError(err, 'Không thể mở tệp. Nhiệm vụ có thể đã hết hiệu lực hoặc quyền truy cập đã thay đổi.')
  } finally {
    openingMaterialId.value = ''
  }
}

async function toggleLessonVideoPreview(lesson) {
  const id = lesson?.maBaiHoc
  if (!id) return
  if (lessonVideoPreviews[id]?.open) {
    lessonVideoPreviews[id].open = false
    return
  }
  lessonVideoPreviews[id] = { open: true, loading: true, error: '', ticket: null }
  try {
    const ticket = await fetchExpertVideoStreamTicket(id)
    lessonVideoPreviews[id] = { open: true, loading: false, error: '', ticket }
  } catch (err) {
    lessonVideoPreviews[id] = {
      open: true,
      loading: false,
      error: extractApiError(err, 'Bài học chưa có video nội bộ hoặc không thể cấp vé phát.'),
      ticket: null,
    }
  }
}

async function toggleLessonQuizPreview(lesson) {
  const id = lesson?.maBaiHoc
  const courseId = detail.value?.maDoiTuong
  if (!id || !courseId) return
  if (lessonQuizPreviews[id]?.open) {
    lessonQuizPreviews[id].open = false
    return
  }
  lessonQuizPreviews[id] = { open: true, loading: true, error: '', quiz: null }
  try {
    const quiz = await fetchExpertLessonQuiz(courseId, id)
    lessonQuizPreviews[id] = { open: true, loading: false, error: '', quiz }
  } catch (err) {
    lessonQuizPreviews[id] = {
      open: true,
      loading: false,
      error: extractApiError(err, 'Không thể tải bài kiểm tra của bài học.'),
      quiz: null,
    }
  }
}

function hydrateDraft(draft) {
  if (!draft || typeof draft !== 'object') return
  if (draft.trangThai) form.trangThai = draft.trangThai
  if (draft.diemKyThuat !== undefined && draft.diemKyThuat !== null) form.diemKyThuat = String(draft.diemKyThuat)
  if (draft.diemNoiDung !== undefined && draft.diemNoiDung !== null) form.diemNoiDung = String(draft.diemNoiDung)
  if (draft.noiDungDanhGia) form.noiDungDanhGia = draft.noiDungDanhGia
  if (draft.ghiChu) form.ghiChu = draft.ghiChu
}

async function loadDetail() {
  loading.value = true
  error.value = ''
  try {
    const data = await fetchMyAssignmentDetail(assignmentId.value)
    detail.value = data
    selectedLessonIdx.value = 0
    if (data?.banNhapDanhGia) {
      hydrateDraft(data.banNhapDanhGia)
    }
    isDirty.value = false
    if (data?.loaiDoiTuong === 'COURSE' && data?.maDoiTuong) {
      similarityLoading.value = true
      similarityError.value = ''
      fetchExpertCourseSimilarity(data.maDoiTuong)
        .then((res) => {
          similarityResult.value = res
        })
        .catch((err) => {
          similarityError.value = extractApiError(err, 'Không thể tải phân tích nội dung tương tự.')
        })
        .finally(() => {
          similarityLoading.value = false
        })
    }
  } catch (err) {
    error.value = extractApiError(err, 'Không thể tải chi tiết nhiệm vụ kiểm duyệt. Có thể nhiệm vụ đã hết hiệu lực hoặc bạn không có quyền truy cập.')
  } finally {
    loading.value = false
  }
}

async function handleAccept() {
  actionBusy.value = true
  error.value = ''
  try {
    await acceptMyAssignment(assignmentId.value)
    await startMyAssignment(assignmentId.value).catch(() => {})
    window.dispatchEvent(new CustomEvent('edusuggest:assignments-changed'))
    feedback.value = 'Đã tiếp nhận và chuyển sang trạng thái đang thẩm định.'
    await loadDetail()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể tiếp nhận nhiệm vụ.')
  } finally {
    actionBusy.value = false
  }
}

async function handleStart() {
  actionBusy.value = true
  error.value = ''
  try {
    await startMyAssignment(assignmentId.value)
    feedback.value = 'Nhiệm vụ đã chuyển sang trạng thái Đang thẩm định.'
    await loadDetail()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể bắt đầu kiểm duyệt.')
  } finally {
    actionBusy.value = false
  }
}

async function handleSaveDraft() {
  if (savingDraft.value || !canEditReview.value) return
  savingDraft.value = true
  error.value = ''
  try {
    await saveMyAssignmentDraft(assignmentId.value, {
      trangThai: form.trangThai,
      diemKyThuat: form.diemKyThuat !== '' ? Number(form.diemKyThuat) : null,
      diemNoiDung: form.diemNoiDung !== '' ? Number(form.diemNoiDung) : null,
      noiDungDanhGia: form.noiDungDanhGia,
      ghiChu: form.ghiChu,
      savedAt: new Date().toISOString(),
    })
    isDirty.value = false
    lastDraftSavedAt.value = formatDateTimeVi(new Date().toISOString())
    feedback.value = 'Đã lưu tạm nội dung nhận xét thành công.'
  } catch (err) {
    error.value = extractApiError(err, 'Không thể lưu tạm nội dung.')
  } finally {
    savingDraft.value = false
  }
}

function requestDecisionSubmit() {
  error.value = ''
  const hasNote = form.ghiChu.trim().length > 0 || form.noiDungDanhGia.trim().length > 0
  if (form.trangThai !== 'APPROVED' && !hasNote) {
    error.value = 'Bắt buộc nhập nhận xét hoặc ghi chú khi từ chối hoặc yêu cầu chỉnh sửa.'
    return
  }
  confirmOpen.value = true
}

async function confirmDecisionSubmit() {
  if (submitting.value) return
  submitting.value = true
  error.value = ''
  try {
    await submitMyAssignmentDecision(assignmentId.value, {
      trangThai: form.trangThai,
      noiDungDanhGia: form.noiDungDanhGia.trim() || null,
      ghiChu: form.ghiChu.trim() || null,
      diemKyThuat: form.diemKyThuat !== '' ? Number(form.diemKyThuat) : null,
      diemNoiDung: form.diemNoiDung !== '' ? Number(form.diemNoiDung) : null,
    })
    isDirty.value = false
    confirmOpen.value = false
    feedback.value = 'Đã gửi quyết định kiểm duyệt chính thức thành công.'
    await loadDetail()
  } catch (err) {
    confirmOpen.value = false
    error.value = extractApiError(err, 'Không thể gửi quyết định kiểm duyệt.')
  } finally {
    submitting.value = false
  }
}

function beforeUnloadHandler(e) {
  if (isDirty.value) {
    e.preventDefault()
    e.returnValue = ''
  }
}

onBeforeRouteLeave(() => {
  if (isDirty.value) {
    return window.confirm('Bạn có nội dung nhận xét chưa lưu tạm. Bạn chắc chắn muốn rời trang?')
  }
  return true
})

onMounted(() => {
  loadDetail()
  window.addEventListener('beforeunload', beforeUnloadHandler)
})
onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', beforeUnloadHandler)
})
</script>

<template>
  <section class="space-y-6">
    <!-- Top Academic Review Studio Bar (no uppercase kicker) -->
    <header class="flex flex-wrap items-center justify-between gap-4 border-b border-border/80 pb-4">
      <div class="flex min-w-0 items-center gap-3">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5 shrink-0"
          @click="router.push({ name: 'reviewer-assignments' })"
        >
          <ArrowLeft :size="14" aria-hidden="true" />
          <span>Hộp thư</span>
        </button>
        <div class="min-w-0">
          <h1 class="truncate font-display text-xl font-bold tracking-tight text-navy sm:text-2xl">
            {{ detail?.tieuDeDoiTuong || (isCourse ? 'Khóa học cần kiểm duyệt' : 'Tài liệu cần kiểm duyệt') }}
          </h1>
          <div v-if="detail" class="mt-0.5 flex flex-wrap items-center gap-x-2.5 text-xs text-slate-500 tabular-nums">
            <span class="font-semibold text-navy">{{ isCourse ? 'Khóa học' : 'Tài liệu độc lập' }}</span>
            <span>·</span>
            <span v-if="detail.trangThai === 'COMPLETED'" class="inline-flex items-center gap-1 text-emerald-700 font-medium">
              <CheckCircle2 :size="12" aria-hidden="true" />
              Hoàn thành lúc: {{ formatDateTimeVi(detail.ngayHoanThanh) }}
            </span>
            <span v-else class="inline-flex items-center gap-1">
              <Clock :size="12" aria-hidden="true" />
              Hạn duyệt: {{ formatDateTimeVi(detail.hanKiemDuyet) }}
            </span>
          </div>
        </div>
      </div>

      <div v-if="detail" class="flex flex-wrap items-center gap-2 shrink-0">
        <UiStatusBadge
          :tone="detail.trangThai === 'COMPLETED' ? 'success' : detail.trangThai === 'IN_PROGRESS' ? 'teal' : detail.trangThai === 'ASSIGNED' ? 'warning' : 'info'"
          :label="assignmentStatusLabel(detail.trangThai)"
        />
        <button
          v-if="detail.trangThai === 'ASSIGNED' && detail.allowedActions?.includes('accept')"
          type="button"
          class="ui-button ui-button--secondary ui-button--sm inline-flex items-center gap-1.5"
          :disabled="actionBusy"
          @click="handleAccept"
        >
          <CheckCircle2 :size="14" aria-hidden="true" />
          <span>Tiếp nhận nhiệm vụ</span>
        </button>
        <button
          v-if="detail.trangThai === 'ACCEPTED' && detail.allowedActions?.includes('start')"
          type="button"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
          :disabled="actionBusy"
          @click="handleStart"
        >
          <Play :size="14" aria-hidden="true" />
          <span>Bắt đầu kiểm duyệt</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />
    <UiAlert v-if="feedback" variant="success" :message="feedback" dismissible @dismiss="feedback = ''" />

    <UiSkeleton v-if="loading" variant="table" :lines="6" />

    <template v-else-if="detail">
      <UiAlert
        v-if="detail.trangThai === 'ASSIGNED'"
        variant="info"
        title="Nội dung chi tiết chỉ mở sau khi bạn tiếp nhận nhiệm vụ"
        :message="`Hạn tiếp nhận: ${formatDateTimeVi(detail.hanTiepNhan)}. Vui lòng bấm Tiếp nhận để mở khóa bài học, tài liệu và phiếu đánh giá.`"
      />

      <!-- Multi-Pane Review Studio (7 + 5 cols on desktop) -->
      <div class="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
        <!-- Left 7 cols: Focused Academic Reader + Interactive Lesson Outline -->
        <div class="space-y-5 lg:col-span-7">
          <section class="rounded-2xl border border-border bg-surface p-6 space-y-5">
            <div class="flex items-center justify-between border-b border-border/70 pb-3.5">
              <div class="flex items-center gap-2">
                <component :is="isCourse ? BookOpen : FileText" :size="17" class="text-teal" aria-hidden="true" />
                <h2 class="text-[15px] font-bold text-navy">
                  {{ isCourse ? 'Nội dung khóa học & Đề cương bài giảng' : 'Nội dung tài liệu độc lập' }}
                </h2>
              </div>
              <span v-if="isCourse && lessonsList.length" class="text-xs font-medium text-slate-500 tabular-nums">
                {{ lessonsList.length }} bài học
              </span>
            </div>

            <!-- SLA Metadata Strip -->
            <div class="grid grid-cols-1 gap-3 rounded-xl border border-border/70 bg-canvas p-3.5 text-xs sm:grid-cols-3">
              <div>
                <span class="text-slate-500">Đối tượng</span>
                <p class="mt-0.5 font-semibold text-navy">{{ isCourse ? 'Khóa học' : 'Tài liệu độc lập' }}</p>
              </div>
              <template v-if="detail.trangThai === 'COMPLETED'">
                <div>
                  <span class="text-slate-500">Đã giao lúc</span>
                  <p class="mt-0.5 font-medium text-ink tabular-nums">{{ formatDateTimeVi(detail.ngayPhanCong) }}</p>
                </div>
                <div>
                  <span class="text-slate-500">Hoàn thành lúc</span>
                  <p class="mt-0.5 font-medium text-emerald-700 tabular-nums">{{ formatDateTimeVi(detail.ngayHoanThanh) }}</p>
                </div>
              </template>
              <template v-else>
                <div>
                  <span class="text-slate-500">Hạn tiếp nhận</span>
                  <p class="mt-0.5 font-medium text-ink tabular-nums">{{ formatDateTimeVi(detail.hanTiepNhan) }}</p>
                </div>
                <div>
                  <span class="text-slate-500">Hạn kiểm duyệt</span>
                  <p class="mt-0.5 font-medium text-ink tabular-nums">{{ formatDateTimeVi(detail.hanKiemDuyet) }}</p>
                </div>
              </template>
            </div>

            <div v-if="content" class="space-y-5">
              <!-- Course / Material Description (comfortable 68ch reading measure) -->
              <div v-if="content.moTa" class="space-y-1.5">
                <h3 class="text-xs font-semibold text-slate-500">Mô tả tổng quan</h3>
                <p class="max-w-[68ch] whitespace-pre-line text-sm leading-relaxed text-slate-700">{{ content.moTa }}</p>
              </div>

              <!-- Course Lessons (with Protected Video Preview, WebVTT Subtitles & M2 Quiz Inspector) -->
              <div v-if="isCourse && Array.isArray(content.baiHocs)" class="space-y-2.5">
                <p class="text-xs font-semibold text-muted uppercase">Danh sách bài học ({{ content.baiHocs.length }})</p>
                <div
                  v-for="(lesson, idx) in content.baiHocs"
                  :key="lesson.maBaiHoc || idx"
                  class="rounded-lg border border-border bg-canvas p-3.5 space-y-2"
                >
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <p class="text-xs font-bold text-navy">{{ idx + 1 }}. {{ lesson.tieuDe || 'Bài học' }}</p>
                    <div v-if="lesson.maBaiHoc" class="flex flex-wrap items-center gap-1.5">
                      <button
                        v-if="String(lesson.duongDanVideo || '').startsWith('private://videos/')"
                        type="button"
                        class="inline-flex items-center gap-1 rounded-md border border-teal/30 bg-teal/5 px-2 py-1 text-[11px] font-semibold text-teal hover:bg-teal/10"
                        @click="toggleLessonVideoPreview(lesson)"
                      >
                        <Video :size="12" />
                        <span>{{ lessonVideoPreviews[lesson.maBaiHoc]?.open ? 'Ẩn video' : 'Xem video' }}</span>
                      </button>
                      <button
                        type="button"
                        class="inline-flex items-center gap-1 rounded-md border border-border bg-surface px-2 py-1 text-[11px] font-semibold text-navy hover:border-teal hover:text-teal"
                        @click="toggleLessonQuizPreview(lesson)"
                      >
                        <ClipboardList :size="12" />
                        <span>{{ lessonQuizPreviews[lesson.maBaiHoc]?.open ? 'Ẩn bài kiểm tra' : 'Xem bài kiểm tra' }}</span>
                      </button>
                    </div>
                  </div>
                  <p v-if="lesson.noiDung" class="text-xs leading-relaxed text-slate-600 whitespace-pre-line">{{ lesson.noiDung }}</p>

                  <!-- Expert Inline Video Preview -->
                  <div v-if="lesson.maBaiHoc && lessonVideoPreviews[lesson.maBaiHoc]?.open" class="rounded-lg border border-border bg-surface p-2.5 space-y-2">
                    <p v-if="lessonVideoPreviews[lesson.maBaiHoc].loading" class="text-[11px] text-muted">Đang tải luồng video bảo vệ...</p>
                    <p v-else-if="lessonVideoPreviews[lesson.maBaiHoc].error" class="text-[11px] text-danger">{{ lessonVideoPreviews[lesson.maBaiHoc].error }}</p>
                    <template v-else-if="lessonVideoPreviews[lesson.maBaiHoc].ticket">
                      <video
                        :src="lessonVideoPreviews[lesson.maBaiHoc].ticket.streamUrl"
                        controls
                        preload="metadata"
                        controlsList="nodownload"
                        class="w-full max-h-64 rounded bg-black"
                      >
                        <track
                          v-for="sub in (lessonVideoPreviews[lesson.maBaiHoc].ticket.subtitles || [])"
                          :key="sub.lang"
                          kind="subtitles"
                          :src="sub.url"
                          :srclang="sub.lang"
                          :label="sub.label"
                        />
                      </video>
                      <div class="flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                        <span v-if="lessonVideoPreviews[lesson.maBaiHoc].ticket.durationSec">Thời lượng: <strong>{{ Math.round(lessonVideoPreviews[lesson.maBaiHoc].ticket.durationSec) }}s</strong></span>
                        <span v-if="lessonVideoPreviews[lesson.maBaiHoc].ticket.attribution?.nguon">• Nguồn: {{ lessonVideoPreviews[lesson.maBaiHoc].ticket.attribution.nguon }}</span>
                        <span v-if="lessonVideoPreviews[lesson.maBaiHoc].ticket.attribution?.giayPhep">• Giấy phép: {{ lessonVideoPreviews[lesson.maBaiHoc].ticket.attribution.giayPhep }}</span>
                        <span v-if="(lessonVideoPreviews[lesson.maBaiHoc].ticket.subtitles || []).length">• Phụ đề: {{ lessonVideoPreviews[lesson.maBaiHoc].ticket.subtitles.map((s) => s.label).join(', ') }}</span>
                      </div>
                    </template>
                  </div>

                  <!-- Expert Inline M2 Quiz Inspector -->
                  <div v-if="lesson.maBaiHoc && lessonQuizPreviews[lesson.maBaiHoc]?.open" class="rounded-lg border border-border bg-surface p-3 space-y-2.5 text-xs">
                    <p v-if="lessonQuizPreviews[lesson.maBaiHoc].loading" class="text-[11px] text-muted">Đang tải bộ câu hỏi kiểm tra...</p>
                    <p v-else-if="lessonQuizPreviews[lesson.maBaiHoc].error" class="text-[11px] text-danger">{{ lessonQuizPreviews[lesson.maBaiHoc].error }}</p>
                    <p v-else-if="!lessonQuizPreviews[lesson.maBaiHoc].quiz" class="text-[11px] text-muted">Bài học này chưa có bài kiểm tra kiến thức M2.</p>
                    <template v-else>
                      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 pb-2">
                        <span class="font-bold text-navy">{{ lessonQuizPreviews[lesson.maBaiHoc].quiz.tieuDe }}</span>
                        <span class="rounded-full bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy">
                          v{{ lessonQuizPreviews[lesson.maBaiHoc].quiz.phienBan }} • {{ lessonQuizPreviews[lesson.maBaiHoc].quiz.trangThai }} • Đạt ≥ {{ lessonQuizPreviews[lesson.maBaiHoc].quiz.diemDatToiThieu }}%
                        </span>
                      </div>
                      <div
                        v-for="(q, qIdx) in (lessonQuizPreviews[lesson.maBaiHoc].quiz.cauHois || [])"
                        :key="q.maCauHoi || qIdx"
                        class="rounded-md border border-border/70 bg-canvas p-2.5 space-y-1.5"
                      >
                        <p class="font-semibold text-navy">Câu {{ qIdx + 1 }}: {{ q.noiDung }}</p>
                        <ul class="space-y-1 pl-1">
                          <li
                            v-for="opt in (q.luaChons || [])"
                            :key="opt.maLuaChon"
                            :class="opt.laDapAnDung ? 'font-semibold text-teal' : 'text-slate-600'"
                            class="text-[11px]"
                          >
                            {{ opt.laDapAnDung ? '✓' : '•' }} {{ opt.noiDung }}
                          </li>
                        </ul>
                        <p v-if="q.giaiThich" class="text-[11px] italic text-slate-500">Giải thích: {{ q.giaiThich }}</p>
                      </div>
                    </template>
                  </div>
                </div>
              </div>

              <CourseSimilarityPanel
                v-if="isCourse && (similarityLoading || similarityResult || similarityError)"
                :loading="similarityLoading"
                :result="similarityResult"
                :error="similarityError"
                title="Kiểm tra khóa học trùng lặp"
                subtitle="Đối chiếu nội dung với các khóa học khác cùng Nhà phát triển để hỗ trợ kiểm duyệt."
              />

              <CourseToolsPanel
                v-if="isCourse && detail?.maDoiTuong"
                :course-id="detail.maDoiTuong"
                mode="expert"
                title="Công cụ hỗ trợ học tập cần kiểm duyệt"
              />

              <!-- Course Protected Materials -->
              <div v-if="isCourse && Array.isArray(content.taiLieus) && content.taiLieus.length" class="space-y-2.5">
                <h3 class="text-xs font-semibold text-slate-500">Tệp học liệu đính kèm ({{ content.taiLieus.length }})</h3>
                <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <button
                    v-for="material in content.taiLieus"
                    :key="material.maTaiLieu"
                    type="button"
                    :disabled="openingMaterialId === String(material.maTaiLieu)"
                    class="flex items-center justify-between gap-2 rounded-xl border border-border bg-canvas px-3.5 py-2.5 text-left text-xs font-semibold text-navy transition-colors hover:border-teal hover:text-teal disabled:opacity-60"
                    @click="openReviewMaterial(material)"
                  >
                    <span class="truncate">{{ material.tieuDe || 'Tài liệu đính kèm' }}</span>
                    <ExternalLink :size="13" class="shrink-0" aria-hidden="true" />
                  </button>
                </div>
              </div>

              <!-- Standalone Material File -->
              <div v-if="!isCourse && content.duongDanTep" class="flex items-center justify-between gap-3 rounded-xl border border-border bg-canvas p-4 text-xs">
                <div>
                  <p class="font-semibold text-navy">Tệp tài liệu cần thẩm định</p>
                  <p class="mt-0.5 text-slate-500">Mở qua liên kết ủy quyền an toàn của EduSuggest-UTE.</p>
                </div>
                <button
                  type="button"
                  :disabled="openingMaterialId === String(content.maTaiLieu)"
                  class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
                  @click="openReviewMaterial(content)"
                >
                  <ExternalLink :size="13" aria-hidden="true" />
                  <span>{{ openingMaterialId === String(content.maTaiLieu) ? 'Đang mở…' : 'Mở tệp' }}</span>
                </button>
              </div>
            </div>
          </section>

          <!-- Read-only Learner Reviews Reference (strictly separate from DanhGiaChuyenGia) -->
          <CourseReviewsPanel
            v-if="isCourse && detail?.maDoiTuong"
            :course-id="detail.maDoiTuong"
            :read-only="true"
            title="Đánh giá công khai từ học viên (tham khảo)"
          />
        </div>

        <!-- Right 5 cols: Sticky Academic Evaluation & Decision Dock -->
        <aside class="lg:sticky lg:top-6 lg:col-span-5">
          <section class="rounded-2xl border border-border bg-surface p-6 space-y-5">
            <div class="flex items-center justify-between border-b border-border/70 pb-3.5">
              <div>
                <h2 class="text-[15px] font-bold text-navy">Phiếu thẩm định chuyên môn</h2>
                <p v-if="avgScore !== null" class="mt-0.5 text-xs text-slate-500 tabular-nums">
                  Điểm trung bình dự kiến: <strong class="text-teal">{{ avgScore }} / 10</strong>
                </p>
              </div>
              <span v-if="lastDraftSavedAt" class="rounded-full bg-teal-light/60 px-2.5 py-1 text-[11px] font-semibold text-teal-dark">
                Đã lưu {{ lastDraftSavedAt }}
              </span>
              <span v-else-if="isDirty" class="rounded-full bg-amber-light px-2.5 py-1 text-[11px] font-semibold text-amber-dark">
                Chưa lưu tạm
              </span>
            </div>

            <div v-if="detail.trangThai === 'COMPLETED'" class="space-y-3 text-xs">
              <UiAlert variant="success" title="Nhiệm vụ đã hoàn thành" message="Kết quả kiểm duyệt đã được ghi nhận và khóa chỉnh sửa." />
              <div v-if="detail.ketQuaDanhGia" class="rounded-xl border border-border bg-canvas p-4 space-y-2">
                <p class="flex items-center gap-2">
                  <strong class="text-navy">Quyết định:</strong>
                  <UiStatusBadge
                    :tone="detail.ketQuaDanhGia.trangThai === 'APPROVED' ? 'success' : detail.ketQuaDanhGia.trangThai === 'NEEDS_REVISION' ? 'warning' : 'danger'"
                    :label="detail.ketQuaDanhGia.trangThai === 'APPROVED' ? 'Phê duyệt học thuật' : detail.ketQuaDanhGia.trangThai === 'NEEDS_REVISION' ? 'Yêu cầu chỉnh sửa' : detail.ketQuaDanhGia.trangThai === 'REJECTED' ? 'Từ chối nội dung' : detail.ketQuaDanhGia.trangThai"
                  />
                </p>
                <p v-if="detail.ketQuaDanhGia.noiDungDanhGia"><strong class="text-navy">Nhận xét:</strong> {{ detail.ketQuaDanhGia.noiDungDanhGia }}</p>
                <p v-if="detail.ketQuaDanhGia.ghiChu"><strong class="text-navy">Ghi chú gửi đối tác:</strong> {{ detail.ketQuaDanhGia.ghiChu }}</p>
              </div>
            </div>

            <form v-else-if="canEditReview" class="space-y-4 text-xs" @submit.prevent="requestDecisionSubmit">
              <!-- Tactile 3-Way Decision Selector -->
              <fieldset class="space-y-2">
                <legend class="font-semibold text-navy">Quyết định kiểm duyệt <span class="text-danger">*</span></legend>
                <div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
                  <button
                    v-for="opt in DECISION_OPTIONS"
                    :key="opt.value"
                    type="button"
                    class="flex flex-col items-start gap-1 rounded-xl border p-3 text-left transition-all"
                    :class="
                      form.trangThai === opt.value
                        ? opt.activeClass
                        : 'border-border bg-canvas/70 text-slate-600 hover:bg-subtle'
                    "
                    @click="form.trangThai = opt.value; markDirty()"
                  >
                    <component :is="opt.icon" :size="15" :class="opt.iconClass" aria-hidden="true" />
                    <span class="text-[12px] font-bold leading-tight">{{ opt.label }}</span>
                    <span class="text-[11px] opacity-80">{{ opt.hint }}</span>
                  </button>
                </div>
              </fieldset>

              <!-- Rubric Score Pair -->
              <div class="grid grid-cols-2 gap-3">
                <label class="block font-semibold text-navy">
                  Điểm kỹ thuật (0–10)
                  <input
                    v-model="form.diemKyThuat"
                    type="number"
                    step="0.5"
                    min="0"
                    max="10"
                    placeholder="VD: 8.5"
                    class="mt-1.5 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs tabular-nums focus:border-teal focus:outline-none"
                    @input="markDirty"
                  />
                </label>
                <label class="block font-semibold text-navy">
                  Điểm nội dung (0–10)
                  <input
                    v-model="form.diemNoiDung"
                    type="number"
                    step="0.5"
                    min="0"
                    max="10"
                    placeholder="VD: 9.0"
                    class="mt-1.5 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs tabular-nums focus:border-teal focus:outline-none"
                    @input="markDirty"
                  />
                </label>
              </div>

              <label class="block font-semibold text-navy">
                Nhận xét chuyên môn chi tiết
                <textarea
                  v-model="form.noiDungDanhGia"
                  rows="4"
                  placeholder="Đánh giá tính chính xác học thuật, cấu trúc bài giảng, chất lượng học liệu..."
                  class="mt-1.5 w-full rounded-lg border border-border bg-canvas p-3 text-xs leading-relaxed text-ink focus:border-teal focus:outline-none"
                  @input="markDirty"
                />
              </label>

              <label class="block font-semibold text-navy">
                Ghi chú gửi Nhà phát triển khóa học <span v-if="form.trangThai !== 'APPROVED'" class="text-danger">*</span>
                <textarea
                  v-model="form.ghiChu"
                  rows="3"
                  placeholder="Bắt buộc nêu rõ các mục cần bổ sung/sửa nếu yêu cầu chỉnh sửa hoặc từ chối..."
                  class="mt-1.5 w-full rounded-lg border border-border bg-canvas p-3 text-xs leading-relaxed text-ink focus:border-teal focus:outline-none"
                  @input="markDirty"
                />
              </label>

              <p class="rounded-lg bg-subtle/70 px-3 py-2 text-[11px] leading-relaxed text-slate-600">
                Phê duyệt học thuật xác nhận đạt chất lượng chuyên môn; quyền bật hiển thị công khai thuộc phạm vi quản trị hiển thị.
              </p>

              <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
                <button
                  type="button"
                  class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
                  :disabled="savingDraft"
                  @click="handleSaveDraft"
                >
                  <Save :size="14" aria-hidden="true" />
                  <span>{{ savingDraft ? 'Đang lưu...' : 'Lưu tạm' }}</span>
                </button>

                <button
                  type="submit"
                  class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
                  :disabled="submitting"
                >
                  <Send :size="14" aria-hidden="true" />
                  <span>Gửi quyết định chính thức</span>
                </button>
              </div>
            </form>

            <p v-else class="text-xs text-slate-500">
              Nhiệm vụ ở trạng thái <strong>{{ detail.trangThai }}</strong> không cho phép chỉnh sửa biểu mẫu đánh giá.
            </p>
          </section>
        </aside>
      </div>
    </template>

    <!-- Confirm Decision Modal -->
    <div v-if="confirmOpen" class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-[2px]">
      <div class="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-2xl" role="dialog" aria-modal="true" aria-label="Xác nhận gửi quyết định kiểm duyệt">
        <h2 class="text-base font-bold text-navy">Xác nhận gửi quyết định chính thức</h2>
        <p class="mt-2 text-xs leading-relaxed text-slate-600">
          Quyết định: <strong class="text-navy">{{ form.trangThai === 'APPROVED' ? 'Phê duyệt học thuật' : form.trangThai === 'NEEDS_REVISION' ? 'Yêu cầu chỉnh sửa' : 'Từ chối nội dung' }}</strong>. Sau khi gửi, nhiệm vụ sẽ hoàn tất và không thể chỉnh sửa lại.
        </p>
        <div class="mt-5 flex justify-end gap-2">
          <button type="button" class="ui-button ui-button--outline ui-button--sm" :disabled="submitting" @click="confirmOpen = false">
            Xem lại
          </button>
          <button type="button" class="ui-button ui-button--secondary ui-button--sm" :disabled="submitting" @click="confirmDecisionSubmit">
            {{ submitting ? 'Đang gửi...' : 'Xác nhận gửi' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
