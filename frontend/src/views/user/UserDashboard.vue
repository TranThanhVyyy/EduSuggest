<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertCircle,
  ArrowRight,
  Award,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  Clock,
  History,
  PlayCircle,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Star,
} from 'lucide-vue-next'
import CourseCard from '@/components/user/CourseCard.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { authState } from '@/service/authState'
import { fetchUserDashboard } from '@/service/userApiService'

const loading = ref(true)
const error = ref('')
const dashboard = ref(null)
const showAllTasks = ref(false)
const activeCourseTab = ref('ALL') // 'ALL' | 'IN_PROGRESS' | 'COMPLETED' | 'NOT_STARTED'

const DEFAULT_OTHER_TASK_COUNT = 2
const MAX_COURSE_CARDS = 4
const DONUT_RADIUS = 58
const DONUT_CIRCUMFERENCE = 2 * Math.PI * DONUT_RADIUS

const learnerName = computed(() => {
  const raw = dashboard.value?.hocVien?.hoTen || authState.user?.hoTen || authState.user?.tenTaiKhoan || ''
  return raw.trim() || 'Học viên'
})

const summary = computed(
  () =>
    dashboard.value?.tongQuanHocTap || {
      tongKhoaHocHoatDong: 0,
      soKhoaDangHoc: 0,
      soKhoaDaHoanThanh: 0,
      soKhoaChuaBatDau: 0,
      soBaiKiemTraDaDat: 0,
    },
)

const statCards = computed(() => [
  {
    key: 'ALL',
    label: 'Đã đăng ký',
    value: Number(summary.value.tongKhoaHocHoatDong || 0),
    icon: BookOpen,
    bgClass: 'bg-[#E4EDF5]',
    iconWrapClass: 'bg-white/80 text-[#112233]',
    valueClass: 'text-[#112233]',
  },
  {
    key: 'IN_PROGRESS',
    label: 'Đang học',
    value: Number(summary.value.soKhoaDangHoc || 0),
    icon: PlayCircle,
    bgClass: 'bg-[#E0F1EC]',
    iconWrapClass: 'bg-white/80 text-[#0D9488]',
    valueClass: 'text-[#0F766E]',
  },
  {
    key: 'COMPLETED',
    label: 'Hoàn thành',
    value: Number(summary.value.soKhoaDaHoanThanh || 0),
    icon: CheckCircle2,
    bgClass: 'bg-[#E3F2E7]',
    iconWrapClass: 'bg-white/80 text-[#0F766E]',
    valueClass: 'text-[#0F766E]',
  },
  {
    key: 'NOT_STARTED',
    label: 'Chưa bắt đầu',
    value: Number(summary.value.soKhoaChuaBatDau || 0),
    icon: Clock,
    bgClass: 'bg-[#FAEEDC]',
    iconWrapClass: 'bg-white/80 text-[#B45309]',
    valueClass: 'text-[#92400E]',
  },
])

const courseDistribution = computed(() => {
  const total = Number(summary.value.tongKhoaHocHoatDong || 0)
  const completed = Number(summary.value.soKhoaDaHoanThanh || 0)
  const inProgress = Number(summary.value.soKhoaDangHoc || 0)
  if (total <= 0) {
    return {
      completionRate: 0,
      completedArc: 0,
      inProgressArc: 0,
    }
  }
  const completionRate = Math.round((completed / total) * 100)
  const completedRatio = Math.min(1, completed / total)
  const inProgressRatio = Math.min(1 - completedRatio, inProgress / total)
  return {
    completionRate,
    completedArc: completedRatio * DONUT_CIRCUMFERENCE,
    inProgressArc: inProgressRatio * DONUT_CIRCUMFERENCE,
  }
})

const continueLearning = computed(() => dashboard.value?.tiepTucHocTap || null)

// Deduplicate featured continue-learning lesson from remaining actionable tasks
const otherActionableTasks = computed(() => {
  const tasks = dashboard.value?.viecCanHoanThanh || []
  const featured = continueLearning.value
  if (!featured) return tasks
  const featuredCourseId = String(featured.maKhoaHoc)
  const featuredLessonId = String(featured.maBaiHoc)
  return tasks.filter(
    (task) => !(String(task.maKhoaHoc) === featuredCourseId && String(task.maBaiHoc) === featuredLessonId),
  )
})

const visibleOtherTasks = computed(() =>
  showAllTasks.value
    ? otherActionableTasks.value
    : otherActionableTasks.value.slice(0, DEFAULT_OTHER_TASK_COUNT),
)

const remainingOtherTaskCount = computed(() =>
  Math.max(0, otherActionableTasks.value.length - DEFAULT_OTHER_TASK_COUNT),
)

const progressBuckets = computed(
  () =>
    dashboard.value?.tienDoKhoaHoc || {
      dangHoc: [],
      daHoanThanh: [],
      chuaBatDau: [],
    },
)

const courseFilterTabs = computed(() => {
  const inProgress = progressBuckets.value.dangHoc || []
  const completed = progressBuckets.value.daHoanThanh || []
  const notStarted = progressBuckets.value.chuaBatDau || []
  return [
    { key: 'ALL', label: 'Tất cả', count: inProgress.length + completed.length + notStarted.length },
    { key: 'IN_PROGRESS', label: 'Đang học', count: inProgress.length },
    { key: 'COMPLETED', label: 'Hoàn thành', count: completed.length },
    { key: 'NOT_STARTED', label: 'Chưa bắt đầu', count: notStarted.length },
  ]
})

const filteredMyCourses = computed(() => {
  const inProgress = progressBuckets.value.dangHoc || []
  const completed = progressBuckets.value.daHoanThanh || []
  const notStarted = progressBuckets.value.chuaBatDau || []
  if (activeCourseTab.value === 'IN_PROGRESS') return inProgress.slice(0, MAX_COURSE_CARDS)
  if (activeCourseTab.value === 'COMPLETED') return completed.slice(0, MAX_COURSE_CARDS)
  if (activeCourseTab.value === 'NOT_STARTED') return notStarted.slice(0, MAX_COURSE_CARDS)
  return [...inProgress, ...notStarted, ...completed].slice(0, MAX_COURSE_CARDS)
})

const recommendations = computed(
  () => dashboard.value?.goiYKhoaHoc || { strategy: 'none', personalized: false, items: [] },
)
const displayedRecommendations = computed(() => (recommendations.value.items || []).slice(0, 4))

function formatSeconds(sec) {
  const total = Math.max(0, Math.floor(Number(sec || 0)))
  const hours = Math.floor(total / 3600)
  const mins = Math.floor((total % 3600) / 60)
  const rem = total % 60
  if (hours > 0) {
    return `${hours}:${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`
  }
  return `${String(mins).padStart(2, '0')}:${String(rem).padStart(2, '0')}`
}

function formatDateTime(iso) {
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

function formatShortHistoryTime(timestamp) {
  if (!timestamp) return ''
  try {
    const dt = new Date(timestamp)
    const now = new Date()
    const isToday =
      dt.getFullYear() === now.getFullYear() &&
      dt.getMonth() === now.getMonth() &&
      dt.getDate() === now.getDate()
    const hh = String(dt.getHours()).padStart(2, '0')
    const mm = String(dt.getMinutes()).padStart(2, '0')
    if (isToday) return `${hh}:${mm}`
    const dd = String(dt.getDate()).padStart(2, '0')
    const mo = String(dt.getMonth() + 1).padStart(2, '0')
    return `${hh}:${mm} · ${dd}/${mo}`
  } catch {
    return ''
  }
}

function compactTaskMeta(task) {
  if (task.loai === 'QUIZ_FAILED' && task.diemGanNhat !== null) {
    return `Chưa đạt ${task.diemGanNhat}%`
  }
  if (task.loai === 'QUIZ_READY') {
    return 'Cần làm quiz'
  }
  if (task.loai === 'VIDEO_IN_PROGRESS' && task.viTriXemCuoiGiay > 0) {
    const dur = task.thoiLuongVideoGiay ? `/${formatSeconds(task.thoiLuongVideoGiay)}` : ''
    return `${formatSeconds(task.viTriXemCuoiGiay)}${dur}`
  }
  if (task.loai === 'QUIZ_UNAVAILABLE') {
    return 'Chờ duyệt đề'
  }
  return 'Chưa xong'
}

function taskVisual(type) {
  if (type === 'QUIZ_FAILED') {
    return {
      icon: AlertCircle,
      boxClass: 'bg-rose-50 text-rose-600',
      badgeLabel: 'Chưa đạt kiểm tra',
      badgeClass: 'bg-rose-50 text-rose-700',
    }
  }
  if (type === 'QUIZ_READY') {
    return {
      icon: ClipboardCheck,
      boxClass: 'bg-[#FAEEDC] text-[#B45309]',
      badgeLabel: 'Cần làm bài kiểm tra',
      badgeClass: 'bg-[#FAEEDC] text-[#92400E]',
    }
  }
  if (type === 'VIDEO_IN_PROGRESS') {
    return {
      icon: PlayCircle,
      boxClass: 'bg-[#E0F1EC] text-[#0D9488]',
      badgeLabel: 'Đang xem dở',
      badgeClass: 'bg-[#E0F1EC] text-[#0F766E]',
    }
  }
  if (type === 'QUIZ_UNAVAILABLE') {
    return {
      icon: AlertCircle,
      boxClass: 'bg-slate-100 text-slate-600',
      badgeLabel: 'Đề chờ duyệt',
      badgeClass: 'bg-slate-100 text-slate-600',
    }
  }
  return {
    icon: BookOpen,
    boxClass: 'bg-[#E4EDF5] text-[#112233]',
    badgeLabel: 'Chưa hoàn thành',
    badgeClass: 'bg-[#E4EDF5] text-[#112233]',
  }
}

function taskSubtitle(task) {
  if (task.loai === 'QUIZ_FAILED' && task.diemGanNhat !== null) {
    return `Điểm gần nhất ${task.diemGanNhat}% (yêu cầu ≥ ${task.diemDatPhanTram}%) • ${task.tieuDeKhoaHoc}`
  }
  if (task.loai === 'QUIZ_READY') {
    return `Sẵn sàng làm bài kiểm tra • ${task.tieuDeKhoaHoc}`
  }
  if (task.loai === 'VIDEO_IN_PROGRESS' && task.viTriXemCuoiGiay > 0) {
    const dur = task.thoiLuongVideoGiay ? ` / ${formatSeconds(task.thoiLuongVideoGiay)}` : ''
    return `Video đã lưu tại ${formatSeconds(task.viTriXemCuoiGiay)}${dur} • ${task.tieuDeKhoaHoc}`
  }
  if (task.loai === 'QUIZ_UNAVAILABLE') {
    return `Đề kiểm tra đang chờ duyệt • ${task.tieuDeKhoaHoc}`
  }
  return `${task.trangThai || 'Cần hoàn thành'} • ${task.tieuDeKhoaHoc}`
}

function courseCardMeta(item) {
  if (item.daHoanThanh) {
    return {
      statusLabel: 'Hoàn thành',
      badgeClass: 'bg-[#E3F2E7] text-[#0F766E]',
      actionLabel: 'Xem lại khóa học',
      actionIcon: RotateCcw,
      actionClass: 'border border-border bg-white text-[#112233] hover:border-[#0D9488] hover:text-[#0D9488]',
    }
  }
  if (item.soBaiDaHoanThanh > 0 || item.phanTramTienDo > 0 || item.lanHocGanNhat) {
    return {
      statusLabel: 'Đang học',
      badgeClass: 'bg-[#E0F1EC] text-[#0F766E]',
      actionLabel: 'Tiếp tục học',
      actionIcon: PlayCircle,
      actionClass: 'bg-[#0D9488] text-white hover:bg-[#0F766E]',
    }
  }
  return {
    statusLabel: 'Chưa bắt đầu',
    badgeClass: 'bg-[#FAEEDC] text-[#92400E]',
    actionLabel: 'Bắt đầu học',
    actionIcon: ArrowRight,
    actionClass: 'bg-[#112233] text-white hover:bg-[#1a334d]',
  }
}

function courseLearningRoute(item) {
  if (item.baiHocTiepTheo?.maBaiHoc) {
    return {
      name: 'learning',
      params: { courseId: item.maKhoaHoc },
      query: { lessonId: item.baiHocTiepTheo.maBaiHoc },
    }
  }
  return {
    name: 'learning',
    params: { courseId: item.maKhoaHoc },
  }
}

const REASON_LABEL_MAP = {
  INTEREST_CATEGORY: 'Phù hợp với lĩnh vực bạn quan tâm',
  CATEGORY_MATCH: 'Phù hợp với lĩnh vực bạn quan tâm',
  SAME_CATEGORY: 'Phù hợp với lĩnh vực bạn quan tâm',
  SIMILAR_TO_ENROLLED: 'Liên quan đến khóa học bạn đã học',
  SIMILAR_COURSE: 'Liên quan đến khóa học bạn đã học',
  HISTORY_MATCH: 'Liên quan đến khóa học bạn đã học',
  USER_PREFERENCE: 'Phù hợp với sở thích học tập',
  LEVEL_MATCH: 'Phù hợp với sở thích học tập',
}

function getNaturalRecommendationReason(course) {
  const codes = Array.isArray(course?.reasonCodes) ? course.reasonCodes : []
  for (const code of codes) {
    const key = String(code || '').toUpperCase()
    if (REASON_LABEL_MAP[key]) return REASON_LABEL_MAP[key]
  }
  return ''
}

function selectStatCard(filterKey) {
  activeCourseTab.value = filterKey
  const el = document.getElementById('my-courses-heading')
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function loadDashboard() {
  loading.value = true
  error.value = ''
  try {
    dashboard.value = await fetchUserDashboard()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể tải dữ liệu bảng điều khiển học tập lúc này.'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadDashboard()
})
</script>

<template>
  <div class="mx-auto max-w-7xl space-y-7 pb-10">
    <!-- 1. PERSONALIZED WELCOME BANNER — KHÁM PHÁ KHÓA HỌC MỚI -->
    <section
      aria-label="Chào mừng học viên"
      class="relative overflow-hidden rounded-2xl bg-[#112233] text-white shadow-[0_18px_36px_-22px_rgba(17,34,51,0.45)] lg:min-h-[296px]"
    >
      <!-- Right Photographic Realistic Workspace Image (Blended smoothly into Deep Navy) -->
      <div class="pointer-events-none absolute inset-0" aria-hidden="true">
        <img
          src="/images/dashboard/welcome-workspace.webp"
          alt=""
          width="1280"
          height="720"
          fetchpriority="high"
          decoding="async"
          class="h-full w-full object-cover object-right opacity-35 sm:opacity-65 lg:opacity-100"
        >
        <div
          class="absolute inset-0"
          style="background: linear-gradient(90deg, #112233 0%, #112233 36%, rgba(17, 34, 51, 0.92) 52%, rgba(17, 34, 51, 0.34) 74%, rgba(17, 34, 51, 0.08) 100%);"
        />
        <!-- Subtle Teal Curved Accent at Bottom-Left -->
        <svg
          class="absolute -bottom-6 -left-6 h-36 w-72 text-[#0D9488]"
          viewBox="0 0 300 140"
          fill="none"
        >
          <path
            d="M0 140 C70 95 140 82 280 140 Z"
            fill="currentColor"
            fill-opacity="0.2"
          />
          <path
            d="M0 105 C65 72 145 78 250 140"
            stroke="currentColor"
            stroke-opacity="0.35"
            stroke-width="1.5"
          />
        </svg>
      </div>

      <!-- Left Personalized Content (Real Vue HTML — Never Hardcoded) -->
      <div class="relative z-10 flex min-h-[260px] flex-col justify-center px-6 py-8 sm:px-9 sm:py-10 lg:min-h-[296px] lg:max-w-[56%] lg:px-11">
        <div class="inline-flex items-center gap-3">
          <span class="text-[11px] font-bold uppercase tracking-[0.16em] text-[#5EEAD4]">
            KHÁM PHÁ KHÓA HỌC MỚI
          </span>
          <span class="h-px w-10 bg-[#14B8A6]/65" aria-hidden="true" />
        </div>

        <h1 class="mt-3 font-display text-2xl font-extrabold leading-tight tracking-[-0.02em] text-white sm:text-3xl lg:text-[2.2rem]">
          Xin chào, {{ learnerName }}!
        </h1>

        <p class="mt-3 max-w-md text-sm leading-relaxed text-slate-200/95 sm:text-[15px]">
          Khám phá những khóa học mới, cập nhật kiến thức và phát triển thêm kỹ năng theo định hướng của bạn.
        </p>

        <div class="mt-6 flex flex-wrap items-center gap-3">
          <RouterLink
            :to="{ name: 'course-catalog', query: { sort: 'newest' } }"
            class="group inline-flex items-center gap-2 rounded-xl bg-[#0D9488] px-5 py-2.5 text-sm font-semibold text-white shadow-[0_8px_20px_-8px_rgba(13,148,136,0.65)] transition-[background-color,transform] duration-150 hover:bg-[#0F766E] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#5EEAD4] focus-visible:ring-offset-2 focus-visible:ring-offset-[#112233]"
          >
            <span>Khám phá khóa học mới</span>
            <ArrowRight :size="16" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
          </RouterLink>
        </div>
      </div>
    </section>

    <!-- Loading Skeleton -->
    <div v-if="loading" class="space-y-6" role="status" aria-label="Đang tải tổng quan học tập">
      <div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <UiSkeleton v-for="i in 4" :key="i" variant="rect" height="104px" rounded="1rem" />
      </div>
      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,65fr)_minmax(0,35fr)]">
        <UiSkeleton variant="card" height="270px" />
        <UiSkeleton variant="card" height="270px" />
      </div>
      <UiSkeleton variant="card" height="220px" />
    </div>

    <!-- Error State -->
    <UiAlert
      v-else-if="error"
      variant="danger"
      title="Không thể tải tổng quan học tập"
      :message="error"
    >
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm mt-3 inline-flex items-center gap-1.5"
        @click="loadDashboard"
      >
        <RefreshCw :size="14" aria-hidden="true" />
        <span>Thử lại</span>
      </button>
    </UiAlert>

    <template v-else-if="dashboard">
      <!-- 2. FOUR VISUAL LEARNING STAT CARDS -->
      <section aria-label="Thống kê học tập">
        <div class="grid grid-cols-2 gap-3.5 sm:gap-4 lg:grid-cols-4">
          <button
            v-for="card in statCards"
            :key="card.key"
            type="button"
            :class="[
              'group flex items-center justify-between gap-3 rounded-2xl p-4 text-left transition-[transform,box-shadow] duration-200 hover:-translate-y-0.5 hover:shadow-[0_10px_22px_-14px_rgba(17,34,51,0.22)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] sm:p-5',
              card.bgClass,
            ]"
            @click="selectStatCard(card.key)"
          >
            <div class="min-w-0">
              <p class="text-xs font-semibold text-slate-600 sm:text-[13px]">
                {{ card.label }}
              </p>
              <p :class="['mt-1.5 text-2xl font-extrabold leading-none tracking-[-0.02em] tabular-nums sm:text-[32px]', card.valueClass]">
                {{ card.value }}
              </p>
            </div>
            <span
              :class="[
                'flex size-11 shrink-0 items-center justify-center rounded-xl shadow-xs transition-transform duration-200 group-hover:scale-105',
                card.iconWrapClass,
              ]"
            >
              <component :is="card.icon" :size="20" aria-hidden="true" />
            </span>
          </button>
        </div>
      </section>

      <!-- 3. UNIFIED LEARNING OVERVIEW: CONTINUE LEARNING (+ MERGED TASKS) | PROGRESS DONUT -->
      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,65fr)_minmax(0,35fr)]">
        <!-- Left (65%): Tiếp tục học (Featured Recent Incomplete Lesson + Merged Việc cần hoàn thành) -->
        <section aria-labelledby="continue-learning-heading" class="flex min-w-0 flex-col">
          <div class="mb-3 flex min-h-[34px] flex-wrap items-center justify-between gap-2">
            <h2 id="continue-learning-heading" class="text-[18px] font-bold leading-none text-[#112233]">
              Tiếp tục học
            </h2>
            <div class="flex flex-wrap items-center gap-2 sm:gap-3">
              <RouterLink
                :to="{ name: 'learning-history' }"
                class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border bg-white px-3 text-xs font-semibold text-[#112233] transition-colors duration-150 hover:border-[#0D9488]/50 hover:bg-[#F4FAF8] hover:text-[#0D9488] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40 active:scale-[0.98]"
              >
                <History :size="14" class="shrink-0 text-[#0D9488]" aria-hidden="true" />
                <span>Lịch sử học tập</span>
              </RouterLink>
              <RouterLink
                :to="{ name: 'learning-progress' }"
                class="inline-flex h-8 items-center gap-1 rounded-md px-1 text-xs font-semibold text-[#0D9488] transition-colors hover:text-[#0F766E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40 sm:text-[13px]"
              >
                <span>Xem khóa học của tôi</span>
                <ArrowRight :size="13" aria-hidden="true" />
              </RouterLink>
            </div>
          </div>

          <article
            v-if="continueLearning"
            class="flex flex-1 flex-col justify-between rounded-2xl border border-[#CBE0D9] bg-white p-5 shadow-[0_10px_28px_-18px_rgba(17,34,51,0.18)] sm:p-6"
          >
            <!-- Featured Recent Incomplete Lesson (Primary Visual Focal Point) -->
            <div class="flex flex-col gap-5 sm:flex-row sm:items-stretch">
              <!-- Prominent 16:9 Course Cover -->
              <div class="relative aspect-video w-full shrink-0 overflow-hidden rounded-xl border border-border/80 bg-[#112233] shadow-xs sm:w-[256px] sm:self-center">
                <img
                  v-if="continueLearning.coverImageUrl"
                  :src="continueLearning.coverImageUrl"
                  :alt="continueLearning.tieuDeKhoaHoc"
                  width="512"
                  height="288"
                  loading="lazy"
                  decoding="async"
                  class="size-full object-cover"
                >
                <div v-else class="flex size-full items-center justify-center text-white/80">
                  <BookOpen :size="30" aria-hidden="true" />
                </div>
              </div>

              <!-- Dominant Lesson Title + Progress Bar Paired Directly With Teal CTA -->
              <div class="flex min-w-0 flex-1 flex-col justify-between gap-4">
                <div>
                  <p
                    class="truncate text-xs font-semibold text-[#0D9488]"
                    :title="continueLearning.tieuDeKhoaHoc"
                  >
                    {{ continueLearning.tieuDeKhoaHoc }}
                  </p>

                  <h3
                    class="mt-1 line-clamp-2 text-[19px] font-extrabold leading-snug tracking-[-0.015em] text-[#112233] sm:text-[21px]"
                    :title="continueLearning.tieuDeBaiHoc"
                  >
                    {{ continueLearning.tieuDeBaiHoc }}
                  </h3>

                  <!-- Secondary Video Watch Metadata -->
                  <p class="mt-1.5 inline-flex items-center gap-1.5 text-[11.5px] text-slate-400">
                    <Clock :size="12" class="shrink-0" aria-hidden="true" />
                    <span
                      v-if="continueLearning.coVideo && continueLearning.viTriXemCuoiGiay > 0"
                      class="tabular-nums"
                    >
                      Đã xem {{ formatSeconds(continueLearning.viTriXemCuoiGiay) }}<template v-if="continueLearning.thoiLuongVideoGiay"> / {{ formatSeconds(continueLearning.thoiLuongVideoGiay) }}</template>
                    </span>
                    <span
                      v-else-if="continueLearning.dangChoKiemTra"
                      class="font-medium text-[#B45309]"
                    >
                      Chờ làm bài kiểm tra
                    </span>
                    <span v-else-if="continueLearning.lanHocGanNhat" class="tabular-nums">
                      Hoạt động {{ formatShortHistoryTime(continueLearning.lanHocGanNhat) }}
                    </span>
                    <span v-else>Sẵn sàng học</span>
                  </p>
                </div>

                <!-- Progress Bar Paired Directly Beside Teal Primary CTA -->
                <div class="flex flex-col gap-3 border-t border-border/70 pt-3.5 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <div class="min-w-0 flex-1 space-y-1.5">
                    <div class="flex items-center justify-between gap-2 text-xs tabular-nums">
                      <span class="text-slate-500">
                        Hoàn thành <strong class="font-semibold text-[#112233]">{{ continueLearning.soBaiDaHoanThanh }}/{{ continueLearning.tongSoBaiHoc }}</strong> bài
                      </span>
                      <span class="font-bold text-[#0F766E]">
                        {{ continueLearning.phanTramTienDo }}%
                      </span>
                    </div>
                    <div
                      class="h-2 w-full overflow-hidden rounded-full bg-slate-100"
                      role="progressbar"
                      aria-label="Tiến độ hoàn thành khóa học"
                      :aria-valuenow="continueLearning.phanTramTienDo"
                      aria-valuemin="0"
                      aria-valuemax="100"
                    >
                      <div
                        class="h-full rounded-full bg-[#0D9488] transition-[width] duration-300 ease-out"
                        :style="{ width: `${continueLearning.phanTramTienDo}%` }"
                      />
                    </div>
                  </div>

                  <RouterLink
                    :to="{
                      name: 'learning',
                      params: { courseId: continueLearning.maKhoaHoc },
                      query: { lessonId: continueLearning.maBaiHoc },
                    }"
                    class="group inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl bg-[#0D9488] px-5 py-2.5 text-[13.5px] font-semibold text-white shadow-[0_8px_18px_-8px_rgba(13,148,136,0.65)] transition-[background-color,transform] duration-150 hover:bg-[#0F766E] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488] focus-visible:ring-offset-2"
                  >
                    <span>{{ continueLearning.daBatDauHoc ? 'Tiếp tục học' : 'Bắt đầu học' }}</span>
                    <ArrowRight :size="15" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
                  </RouterLink>
                </div>
              </div>
            </div>

            <!-- Compact Subordinate "Việc cần hoàn thành khác" (Recessed clean panel, 2-line scannable rows) -->
            <div
              v-if="otherActionableTasks.length"
              class="mt-5 rounded-xl border border-border/65 bg-[#F8FAFA] p-3.5"
            >
              <div class="mb-2 flex items-center justify-between gap-2 px-1">
                <span class="text-[11px] font-bold uppercase tracking-[0.07em] text-slate-500">
                  Việc cần hoàn thành khác
                </span>
                <button
                  v-if="remainingOtherTaskCount > 0"
                  type="button"
                  class="text-xs font-semibold text-[#0D9488] transition-colors hover:text-[#0F766E]"
                  @click="showAllTasks = !showAllTasks"
                >
                  {{ showAllTasks ? 'Thu gọn' : `Còn ${remainingOtherTaskCount} việc · Xem thêm` }}
                </button>
              </div>

              <ul class="divide-y divide-border/55">
                <li
                  v-for="(task, idx) in visibleOtherTasks"
                  :key="`${task.loai}-${task.maBaiHoc}-${idx}`"
                  class="py-1 first:pt-0 last:pb-0"
                >
                  <RouterLink
                    v-if="task.coTheThucHien"
                    :to="{
                      name: 'learning',
                      params: { courseId: task.maKhoaHoc },
                      query: { lessonId: task.maBaiHoc },
                    }"
                    :title="`${task.tieuDeMucTieu || task.tieuDeBaiHoc} — ${task.tieuDeKhoaHoc}`"
                    class="group flex items-center justify-between gap-3 rounded-lg px-2 py-2 transition-colors hover:bg-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40"
                  >
                    <div class="flex min-w-0 items-center gap-2.5">
                      <span
                        class="flex size-7 shrink-0 items-center justify-center rounded-lg"
                        :class="taskVisual(task.loai).boxClass"
                      >
                        <component :is="taskVisual(task.loai).icon" :size="14" aria-hidden="true" />
                      </span>
                      <div class="min-w-0">
                        <p class="truncate text-[13px] font-semibold leading-snug text-[#112233] transition-colors group-hover:text-[#0D9488]">
                          {{ task.tieuDeMucTieu || task.tieuDeBaiHoc }}
                        </p>
                        <p class="truncate text-[11.5px] text-slate-500">
                          {{ task.tieuDeKhoaHoc }}
                        </p>
                      </div>
                    </div>
                    <div class="flex shrink-0 items-center gap-2">
                      <span class="rounded-md bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-600 ring-1 ring-border/75 tabular-nums">
                        {{ compactTaskMeta(task) }}
                      </span>
                      <ChevronRight :size="14" class="text-slate-400 transition-transform group-hover:translate-x-0.5 group-hover:text-[#0D9488]" aria-hidden="true" />
                    </div>
                  </RouterLink>

                  <div
                    v-else
                    :title="`${task.tieuDeMucTieu || task.tieuDeBaiHoc} — ${task.tieuDeKhoaHoc}`"
                    class="flex items-center justify-between gap-3 rounded-lg px-2 py-2"
                  >
                    <div class="flex min-w-0 items-center gap-2.5">
                      <span
                        class="flex size-7 shrink-0 items-center justify-center rounded-lg"
                        :class="taskVisual(task.loai).boxClass"
                      >
                        <component :is="taskVisual(task.loai).icon" :size="14" aria-hidden="true" />
                      </span>
                      <div class="min-w-0">
                        <p class="truncate text-[13px] font-semibold leading-snug text-[#112233]">
                          {{ task.tieuDeMucTieu || task.tieuDeBaiHoc }}
                        </p>
                        <p class="truncate text-[11.5px] text-slate-500">
                          {{ task.tieuDeKhoaHoc }}
                        </p>
                      </div>
                    </div>
                    <span class="shrink-0 rounded-md bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-500 ring-1 ring-border/75">
                      {{ compactTaskMeta(task) }}
                    </span>
                  </div>
                </li>
              </ul>
            </div>
          </article>

          <div
            v-else
            class="flex flex-1 items-center justify-center rounded-2xl border border-border bg-white p-6"
          >
            <UiEmptyState
              :icon="BookOpen"
              :title="summary.soKhoaDaHoanThanh > 0 ? 'Bạn đã hoàn thành toàn bộ khóa học hiện tại' : 'Chưa có bài học đang dở'"
              :description="
                summary.soKhoaDaHoanThanh > 0
                  ? 'Khám phá thêm khóa học mới trong thư viện để tiếp tục mở rộng kỹ năng.'
                  : 'Chọn một khóa học trong thư viện EduSuggest-UTE để bắt đầu hành trình học tập.'
              "
              action-label="Khám phá khóa học"
              :action-route="{ name: 'course-catalog', query: { sort: 'newest' } }"
            />
          </div>
        </section>

        <!-- Right (35%): Tiến độ của bạn (Balanced Donut Chart + Recessed Breakdown Panel) -->
        <section aria-labelledby="progress-overview-heading" class="flex min-w-0 flex-col">
          <div class="mb-3 flex min-h-[34px] items-center justify-between gap-2">
            <h2 id="progress-overview-heading" class="text-[18px] font-bold leading-none text-[#112233]">
              Tiến độ của bạn
            </h2>
          </div>

          <div class="flex flex-col justify-center gap-6 rounded-2xl border border-border bg-white p-5 shadow-[0_2px_10px_-6px_rgba(17,34,51,0.08)] sm:p-6">
            <!-- Prominent Centered Donut Chart + Summary Caption -->
            <div class="flex flex-col items-center text-center">
              <div class="relative flex size-[164px] items-center justify-center">
                <svg class="-rotate-90 size-full" viewBox="0 0 148 148" aria-hidden="true">
                  <circle
                    cx="74"
                    cy="74"
                    :r="DONUT_RADIUS"
                    fill="none"
                    stroke="#E2E8F0"
                    stroke-width="15"
                  />
                  <circle
                    v-if="courseDistribution.inProgressArc > 0"
                    cx="74"
                    cy="74"
                    :r="DONUT_RADIUS"
                    fill="none"
                    stroke="#7CC4BC"
                    stroke-width="15"
                    :stroke-dasharray="`${courseDistribution.inProgressArc} ${DONUT_CIRCUMFERENCE}`"
                    :stroke-dashoffset="-courseDistribution.completedArc"
                  />
                  <circle
                    v-if="courseDistribution.completedArc > 0"
                    cx="74"
                    cy="74"
                    :r="DONUT_RADIUS"
                    fill="none"
                    stroke="#0D9488"
                    stroke-width="15"
                    stroke-linecap="round"
                    :stroke-dasharray="`${courseDistribution.completedArc} ${DONUT_CIRCUMFERENCE}`"
                  />
                </svg>
                <div class="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span class="text-[28px] font-extrabold leading-none tracking-[-0.025em] text-[#112233] tabular-nums">
                    {{ courseDistribution.completionRate }}%
                  </span>
                  <span class="mt-1 text-xs font-medium text-slate-500">
                    Hoàn thành
                  </span>
                </div>
              </div>

              <p class="mt-3 text-xs font-medium text-slate-500 tabular-nums">
                Đã hoàn thành <strong class="font-semibold text-[#112233]">{{ summary.soKhoaDaHoanThanh }}/{{ summary.tongKhoaHocHoatDong }}</strong> khóa học
              </p>
            </div>

            <!-- Recessed Clean Breakdown Panel -->
            <ul class="space-y-2.5 rounded-xl border border-border/65 bg-[#F8FAFA] p-4 text-[13px]">
              <li class="flex items-center justify-between gap-2">
                <span class="inline-flex items-center gap-2 text-slate-600">
                  <span class="size-2.5 shrink-0 rounded-full bg-[#0D9488]" aria-hidden="true" />
                  <span>Đã hoàn thành</span>
                </span>
                <strong class="font-bold text-[#112233] tabular-nums">{{ summary.soKhoaDaHoanThanh }}</strong>
              </li>
              <li class="flex items-center justify-between gap-2">
                <span class="inline-flex items-center gap-2 text-slate-600">
                  <span class="size-2.5 shrink-0 rounded-full bg-[#7CC4BC]" aria-hidden="true" />
                  <span>Đang học</span>
                </span>
                <strong class="font-bold text-[#112233] tabular-nums">{{ summary.soKhoaDangHoc }}</strong>
              </li>
              <li class="flex items-center justify-between gap-2">
                <span class="inline-flex items-center gap-2 text-slate-600">
                  <span class="size-2.5 shrink-0 rounded-full bg-[#E2E8F0] ring-1 ring-slate-300" aria-hidden="true" />
                  <span>Chưa bắt đầu</span>
                </span>
                <strong class="font-bold text-[#112233] tabular-nums">{{ summary.soKhoaChuaBatDau }}</strong>
              </li>
              <li class="flex items-center justify-between gap-2 border-t border-border/70 pt-2.5">
                <span class="inline-flex items-center gap-2 font-semibold text-[#112233]">
                  <Award :size="14" class="shrink-0 text-[#0D9488]" aria-hidden="true" />
                  <span>Bài kiểm tra đã đạt</span>
                </span>
                <strong class="rounded-full bg-[#E0F1EC] px-2.5 py-0.5 text-xs font-bold text-[#0F766E] tabular-nums">
                  {{ summary.soBaiKiemTraDaDat }}
                </strong>
              </li>
            </ul>
          </div>
        </section>
      </div>

      <!-- 5. KHÓA HỌC CỦA TÔI (Visual 16:9 Course Cards + Interactive Status Filters) -->
      <section aria-labelledby="my-courses-heading" class="space-y-4">
        <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 id="my-courses-heading" class="text-[18px] font-bold text-[#112233]">
              Khóa học của tôi
            </h2>
            <p class="mt-0.5 text-xs text-slate-500 sm:text-[13px]">
              Theo dõi tiến độ và quay lại bài học gần nhất theo từng khóa học đã đăng ký.
            </p>
          </div>

          <RouterLink
            :to="{ name: 'learning-progress' }"
            class="group inline-flex items-center gap-1 text-xs font-semibold text-[#0D9488] hover:text-[#0F766E] sm:text-[13.5px]"
          >
            <span>Xem tất cả khóa học của tôi</span>
            <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
          </RouterLink>
        </div>

        <!-- Status Filter Pills -->
        <div class="flex flex-wrap items-center gap-2" role="tablist" aria-label="Lọc khóa học của tôi">
          <button
            v-for="tab in courseFilterTabs"
            :key="tab.key"
            type="button"
            role="tab"
            :aria-selected="activeCourseTab === tab.key"
            :class="[
              'inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition-all duration-150',
              activeCourseTab === tab.key
                ? 'border-[#0D9488] bg-[#112233] text-white'
                : 'border-border bg-white text-slate-600 hover:border-[#0D9488]/45 hover:text-[#112233]',
            ]"
            @click="activeCourseTab = tab.key"
          >
            <span>{{ tab.label }}</span>
            <span
              :class="[
                'rounded-full px-1.5 py-0.2 text-[10.5px] tabular-nums',
                activeCourseTab === tab.key ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-500',
              ]"
            >
              {{ tab.count }}
            </span>
          </button>
        </div>

        <!-- Course Progress Cards Grid (3-4 cols on Desktop) -->
        <div
          v-if="filteredMyCourses.length"
          class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
        >
          <article
            v-for="item in filteredMyCourses"
            :key="item.maKhoaHoc"
            class="group flex h-full flex-col overflow-hidden rounded-2xl border border-border bg-white shadow-[0_2px_10px_-6px_rgba(17,34,51,0.08)] transition-[transform,border-color,box-shadow] duration-200 hover:-translate-y-0.5 hover:border-[#0D9488]/45 hover:shadow-[0_12px_24px_-16px_rgba(17,34,51,0.2)]"
          >
            <!-- 16:9 Cover Image -->
            <div class="relative aspect-video w-full shrink-0 overflow-hidden bg-[#112233]">
              <img
                v-if="item.coverImageUrl"
                :src="item.coverImageUrl"
                :alt="item.tieuDe"
                width="640"
                height="360"
                loading="lazy"
                decoding="async"
                class="size-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
              >
              <div v-else class="flex size-full items-center justify-center text-white/75">
                <BookOpen :size="26" aria-hidden="true" />
              </div>
              <span
                class="absolute left-2.5 top-2.5 rounded-full px-2.5 py-0.5 text-[10.5px] font-bold shadow-xs"
                :class="courseCardMeta(item).badgeClass"
              >
                {{ courseCardMeta(item).statusLabel }}
              </span>
            </div>

            <!-- Card Body -->
            <div class="flex flex-1 flex-col p-4">
              <h3 class="line-clamp-2 min-h-[2.6rem] text-[14.5px] font-bold leading-snug text-[#112233] transition-colors group-hover:text-[#0D9488]">
                {{ item.tieuDe }}
              </h3>

              <!-- Progress Bar -->
              <div class="mt-3 space-y-1.5">
                <div class="flex items-center justify-between text-xs tabular-nums">
                  <span class="text-slate-500">
                    {{ item.soBaiDaHoanThanh }}/{{ item.tongSoBaiHoc }} bài học
                  </span>
                  <span class="font-bold text-[#112233]">
                    {{ item.phanTramTienDo }}%
                  </span>
                </div>
                <div class="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    class="h-full rounded-full bg-[#0D9488] transition-[width] duration-300"
                    :style="{ width: `${item.phanTramTienDo}%` }"
                  />
                </div>
              </div>

              <!-- Status-Specific Action Button -->
              <div class="mt-auto pt-4">
                <RouterLink
                  :to="courseLearningRoute(item)"
                  :class="[
                    'inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors duration-150 active:scale-[0.98]',
                    courseCardMeta(item).actionClass,
                  ]"
                >
                  <component :is="courseCardMeta(item).actionIcon" :size="14" aria-hidden="true" />
                  <span>{{ courseCardMeta(item).actionLabel }}</span>
                </RouterLink>
              </div>
            </div>
          </article>
        </div>

        <div v-else class="rounded-2xl border border-border bg-white p-6">
          <UiEmptyState
            :icon="BookOpen"
            :title="activeCourseTab === 'ALL' ? 'Bạn chưa đăng ký khóa học nào' : 'Không có khóa học nào ở trạng thái này'"
            :description="
              activeCourseTab === 'ALL'
                ? 'Khám phá thư viện khóa học công khai để bắt đầu học tập trên EduSuggest-UTE.'
                : 'Chọn bộ lọc khác hoặc xem toàn bộ danh sách khóa học của bạn.'
            "
            :action-label="activeCourseTab === 'ALL' ? 'Khám phá khóa học' : undefined"
            :action-route="activeCourseTab === 'ALL' ? { name: 'course-catalog', query: { sort: 'newest' } } : undefined"
          />
        </div>
      </section>

      <!-- 6. GỢI Ý DÀNH RIÊNG CHO BẠN (Real TF-IDF & Cosine Similarity Recommendations) -->
      <section aria-labelledby="dashboard-rec-heading" class="space-y-4">
        <div class="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div class="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.12em] text-[#0D9488]">
              <Sparkles :size="13" aria-hidden="true" />
              <span>Cá nhân hóa cho bạn</span>
            </div>
            <h2 id="dashboard-rec-heading" class="mt-1 text-[18px] font-bold text-[#112233] sm:text-[20px]">
              Gợi ý dành riêng cho bạn
            </h2>
            <p class="mt-0.5 text-xs text-slate-500 sm:text-[13.5px]">
              Khám phá những khóa học phù hợp với sở thích và hành trình học tập của bạn.
            </p>
          </div>

          <RouterLink
            :to="{ name: 'course-recommendations' }"
            class="group inline-flex shrink-0 items-center gap-1 text-xs font-semibold text-[#0D9488] hover:text-[#0F766E] sm:text-[13.5px]"
          >
            <span>Xem tất cả gợi ý</span>
            <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
          </RouterLink>
        </div>

        <div
          v-if="displayedRecommendations.length"
          class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div
            v-for="course in displayedRecommendations"
            :key="course.id"
            class="flex flex-col gap-1.5"
          >
            <p
              v-if="getNaturalRecommendationReason(course)"
              class="inline-flex w-fit items-center gap-1 rounded-full bg-[#E0F1EC] px-2.5 py-0.5 text-[11px] font-semibold text-[#0F766E]"
            >
              <Sparkles :size="11" class="shrink-0" aria-hidden="true" />
              <span>{{ getNaturalRecommendationReason(course) }}</span>
            </p>
            <CourseCard :course="course" class="flex-1" />
          </div>
        </div>

        <div v-else class="rounded-2xl border border-border bg-white p-6">
          <UiEmptyState
            :icon="Star"
            title="Chưa có gợi ý khóa học mới"
            description="Hệ thống sẽ tự động cập nhật đề xuất dựa trên lĩnh vực và khóa học bạn quan tâm."
            action-label="Xem trang gợi ý"
            :action-route="{ name: 'course-recommendations' }"
          />
        </div>
      </section>
    </template>
  </div>
</template>
