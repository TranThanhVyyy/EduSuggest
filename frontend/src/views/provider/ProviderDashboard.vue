<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FilePlus2,
  ImagePlus,
  Layers,
  Pencil,
  Plus,
  Send,
  TrendingUp,
  Users,
} from 'lucide-vue-next'
import { RouterLink } from 'vue-router'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import RevenueTrendChart from '@/components/shared/RevenueTrendChart.vue'
import { authState } from '@/service/authState'
import api from '@/service/api'
import { fetchProviderRevenueAnalytics } from '@/service/revenueSharingApiService'
import {
  PROVIDER_STATUS,
  PROVIDER_STATUS_LABELS,
  loadAllCategories,
  loadProviderCourses,
  providerErrorMessage,
} from '@/service/providerApiService'

const courses = ref([])
const categoryNames = ref(new Map())
const salesSummary = ref(null)
const revenueAnalytics = ref(null)
const showAllCourseMetrics = ref(false)
const loading = ref(true)
const loadError = ref('')

const providerName = computed(() => {
  const full = authState.user?.hoTen?.trim()
  if (!full) return ''
  const parts = full.split(/\s+/)
  return parts[parts.length - 1] || full
})

const pipelineItems = [
  { key: PROVIDER_STATUS.draft, label: 'Bản nháp', dotClass: 'bg-slate-400', barClass: 'bg-slate-400', query: { status: PROVIDER_STATUS.draft } },
  { key: PROVIDER_STATUS.pending, label: 'Chờ thẩm định', dotClass: 'bg-amber', barClass: 'bg-amber', query: { status: PROVIDER_STATUS.pending } },
  { key: PROVIDER_STATUS.approved, label: 'Đã xuất bản', dotClass: 'bg-teal', barClass: 'bg-teal', query: { status: PROVIDER_STATUS.approved } },
  { key: PROVIDER_STATUS.changesRequested, label: 'Cần chỉnh sửa', dotClass: 'bg-amber', barClass: 'bg-amber', query: { status: PROVIDER_STATUS.changesRequested } },
  { key: PROVIDER_STATUS.rejected, label: 'Đã từ chối', dotClass: 'bg-rose-500', barClass: 'bg-rose-500', query: { status: PROVIDER_STATUS.rejected } },
]

const publishingSteps = [
  {
    icon: ImagePlus,
    title: 'Khởi tạo thông tin & ảnh bìa 16:9',
    description: 'Hoàn thiện tiêu đề, danh mục, trình độ và ảnh bìa rõ nét.',
  },
  {
    icon: Layers,
    title: 'Xây dựng đề cương bài giảng & học liệu',
    description: 'Sắp xếp bài học theo lộ trình tiếp thu kèm tài liệu PDF/video.',
  },
  {
    icon: Send,
    title: 'Gửi Chuyên gia thẩm định học thuật',
    description: 'Theo dõi nhận xét chuyên môn, cập nhật và xuất bản tới người học.',
  },
]

const counts = computed(() => {
  const list = courses.value
  return {
    total: list.length,
    [PROVIDER_STATUS.draft]: list.filter((c) => c.status === PROVIDER_STATUS.draft).length,
    [PROVIDER_STATUS.pending]: list.filter((c) => c.status === PROVIDER_STATUS.pending).length,
    [PROVIDER_STATUS.approved]: list.filter((c) => c.status === PROVIDER_STATUS.approved).length,
    [PROVIDER_STATUS.changesRequested]: list.filter((c) => c.status === PROVIDER_STATUS.changesRequested).length,
    [PROVIDER_STATUS.rejected]: list.filter((c) => c.status === PROVIDER_STATUS.rejected).length,
  }
})

function computeReadiness(course) {
  let score = 0
  if (course.title?.trim()) score += 25
  if (course.categoryId) score += 25
  if (course.coverImageUrl) score += 25
  if (
    course.status === PROVIDER_STATUS.approved ||
    (course.lessonCount ?? course.lessons?.length ?? 0) > 0 ||
    Boolean(course.description?.trim())
  ) {
    score += 25
  }
  return score
}

const recentCourses = computed(() => {
  return [...courses.value]
    .sort((a, b) => new Date(b.updatedAt || 0) - new Date(a.updatedAt || 0))
    .slice(0, 6)
    .map((course) => ({
      ...course,
      categoryName: categoryNames.value.get(String(course.categoryId)) || 'Chưa phân loại',
      readiness: computeReadiness(course),
      editable: [
        PROVIDER_STATUS.draft,
        PROVIDER_STATUS.changesRequested,
      ].includes(course.status),
    }))
})

const coursesNeedingAttention = computed(() =>
  courses.value.filter(
    (c) =>
      c.status === PROVIDER_STATUS.changesRequested ||
      (!c.coverImageUrl && c.status === PROVIDER_STATUS.draft),
  ).slice(0, 4),
)

function formatVnd(amount) {
  const n = Number(amount || 0)
  if (!Number.isFinite(n)) return '0 ₫'
  return `${Math.round(n).toLocaleString('vi-VN')} ₫`
}

function formatCoursePrice(price) {
  if (price === null || price === undefined || price === '') return 'Chưa đặt giá'
  const n = Number(price)
  if (!Number.isFinite(n) || n <= 0) return 'Miễn phí'
  return `${Math.round(n).toLocaleString('vi-VN')} ₫`
}

const analyticsSummary = computed(() => revenueAnalytics.value?.tongQuan || null)

const salesRevenueValue = computed(() => {
  if (analyticsSummary.value) return formatVnd(analyticsSummary.value.doanhThu)
  const s = salesSummary.value
  if (!s) return '0 ₫'
  const live = Number(s.doanhThuThuanLive ?? s.doanhThuLive ?? 0)
  const sandbox = Number(s.doanhThuThuanSandbox ?? s.doanhThuSandbox ?? s.doanhThuThuan ?? 0)
  return formatVnd(live > 0 ? live : sandbox)
})

const providerNetIncomeValue = computed(() => {
  if (analyticsSummary.value) return formatVnd(analyticsSummary.value.thuNhapCuaBan)
  const s = salesSummary.value
  return formatVnd(s?.thuNhapNhaPhatTrienThuan ?? 0)
})

const salesOrdersCount = computed(() => {
  if (analyticsSummary.value) return Number(analyticsSummary.value.soLuotXacNhan ?? 0)
  const s = salesSummary.value
  return Number(s?.tongLuotBan ?? 0)
})

const legacyPaidCount = computed(() => Number(analyticsSummary.value?.soLuotLichSu ?? 0))

const topRevenueCourse = computed(() => revenueAnalytics.value?.khoaHocDoanhThuCaoNhat || null)

const totalActiveStudents = computed(() =>
  courses.value.reduce((sum, c) => sum + Number(c.studentCount ?? 0), 0),
)

const analyticsByCourseMap = computed(() => {
  const map = new Map()
  for (const row of revenueAnalytics.value?.theoKhoaHoc || []) {
    map.set(String(row.ma), row)
  }
  return map
})

const courseMetricsRows = computed(() =>
  [...courses.value]
    .map((course) => {
      const a = analyticsByCourseMap.value.get(String(course.id))
      return {
        ...course,
        categoryName: categoryNames.value.get(String(course.categoryId)) || course.category || 'Chưa phân loại',
        sandboxCount: Number(a?.soLuotSandbox ?? 0),
        legacyCount: Number(a?.soLuotLichSu ?? 0),
        statRevenue: Number(a?.gross ?? 0),
        statProviderShare: Number(a?.provider ?? 0),
      }
    })
    .sort((a, b) => (
      b.statRevenue - a.statRevenue
      || (b.sandboxCount + b.legacyCount) - (a.sandboxCount + a.legacyCount)
      || Number(b.studentCount || 0) - Number(a.studentCount || 0)
      || Number(a.id) - Number(b.id)
    )),
)

const visibleCourseMetricsRows = computed(() =>
  showAllCourseMetrics.value ? courseMetricsRows.value : courseMetricsRows.value.slice(0, 5),
)

const totalCourseSandbox = computed(() =>
  courseMetricsRows.value.reduce((sum, r) => sum + r.sandboxCount, 0),
)
const totalCourseLegacy = computed(() =>
  courseMetricsRows.value.reduce((sum, r) => sum + r.legacyCount, 0),
)
const totalCourseStatRevenue = computed(() =>
  courseMetricsRows.value.reduce((sum, r) => sum + r.statRevenue, 0),
)
const totalCourseProviderShare = computed(() =>
  courseMetricsRows.value.reduce((sum, r) => sum + r.statProviderShare, 0),
)

async function loadData() {
  loading.value = true
  loadError.value = ''
  const [coursesRes, categoriesRes, salesRes, analyticsRes] = await Promise.allSettled([
    loadProviderCourses(),
    loadAllCategories(),
    api.get('/provider/sales/summary'),
    fetchProviderRevenueAnalytics('ALL'),
  ])
  if (coursesRes.status === 'fulfilled') {
    courses.value = coursesRes.value
  } else {
    loadError.value = providerErrorMessage(coursesRes.reason, 'Không thể tải danh sách khóa học.')
  }
  if (categoriesRes.status === 'fulfilled') {
    categoryNames.value = new Map(categoriesRes.value.map((c) => [String(c.id), c.name]))
  }
  if (salesRes.status === 'fulfilled') {
    salesSummary.value = salesRes.value.data || null
  }
  if (analyticsRes.status === 'fulfilled') {
    revenueAnalytics.value = analyticsRes.value || null
  }
  loading.value = false
}

onMounted(loadData)

function statusShare(key) {
  if (!counts.value.total) return 0
  return Math.round((counts.value[key] / counts.value.total) * 100)
}

function statusTone(status) {
  if (status === PROVIDER_STATUS.approved) return 'success'
  if (status === PROVIDER_STATUS.pending) return 'warning'
  if ([PROVIDER_STATUS.rejected, PROVIDER_STATUS.changesRequested].includes(status)) return 'danger'
  return 'neutral'
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? '—'
    : new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium' }).format(date)
}
</script>

<template>
  <div class="space-y-7">
    <!-- Studio Header -->
    <header class="flex flex-col gap-4 border-b border-border/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1">
        <h1 class="font-display text-2xl font-bold tracking-tight text-navy sm:text-[30px]">
          {{ providerName ? `Tổng quan nhà phát triển khóa học · ${providerName}` : 'Tổng quan nhà phát triển khóa học' }}
        </h1>
        <p v-if="!loading && !loadError" class="text-sm text-slate-600">
          <template v-if="counts.total > 0">
            Đang quản lý <strong class="font-semibold text-navy">{{ counts.total }} khóa học</strong>
            <span v-if="counts[PROVIDER_STATUS.approved]"> · {{ counts[PROVIDER_STATUS.approved] }} đã xuất bản</span>
            <span v-if="counts[PROVIDER_STATUS.pending]"> · {{ counts[PROVIDER_STATUS.pending] }} chờ thẩm định</span>
            <span v-if="counts[PROVIDER_STATUS.changesRequested]"> · {{ counts[PROVIDER_STATUS.changesRequested] }} cần chỉnh sửa</span>
            <span v-if="counts[PROVIDER_STATUS.rejected]"> · {{ counts[PROVIDER_STATUS.rejected] }} đã từ chối</span>.
          </template>
          <template v-else>
            Bắt đầu biên soạn khóa học đầu tiên với trình dựng đề cương, học liệu và xem trước trực tiếp.
          </template>
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5 shrink-0">
        <RouterLink
          :to="{ name: 'provider-materials-manage', query: { create: '1' } }"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
        >
          <FilePlus2 :size="15" class="text-teal" aria-hidden="true" />
          <span>Thêm học liệu</span>
        </RouterLink>
        <RouterLink
          :to="{ name: 'provider-course-create' }"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
        >
          <Plus :size="15" aria-hidden="true" />
          <span>Tạo khóa học mới</span>
        </RouterLink>
      </div>
    </header>

    <UiAlert v-if="loadError" variant="danger" title="Không thể tải dữ liệu khóa học" :message="loadError" />

    <!-- Publishing Pipeline Ledger (Balanced 5-Column Strip) -->
    <section
      aria-label="Tiến độ xuất bản khóa học"
      class="overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(17,34,51,0.04)]"
    >
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border/70 bg-background/50 px-5 py-3.5">
        <div class="flex items-center gap-2.5">
          <span class="text-xs font-bold uppercase tracking-[0.06em] text-navy">Vòng đời xuất bản</span>
          <span class="text-xs text-slate-300" aria-hidden="true">·</span>
          <span class="text-xs font-medium text-slate-500 tabular-nums">
            {{ loading ? 'Đang tải…' : `${counts.total} khóa học` }}
          </span>
        </div>

        <div class="flex items-center gap-3">
          <span v-if="!loading && counts.total" class="hidden text-[11px] font-medium text-slate-500 sm:inline tabular-nums">
            Tỷ lệ xuất bản: <strong class="text-teal-dark">{{ statusShare(PROVIDER_STATUS.approved) }}%</strong>
          </span>
          <div class="flex h-2 w-36 overflow-hidden rounded-full bg-subtle sm:w-44" role="presentation" aria-hidden="true">
            <span
              v-for="item in pipelineItems"
              :key="`bar-${item.key}`"
              class="h-full transition-[width] duration-300"
              :class="item.barClass"
              :style="{ width: `${statusShare(item.key)}%` }"
            ></span>
          </div>
        </div>
      </div>

      <div class="grid grid-cols-2 gap-px bg-border/60 sm:grid-cols-3 lg:grid-cols-5">
        <RouterLink
          v-for="item in pipelineItems"
          :key="item.key"
          :to="{ name: 'provider-courses', query: item.query }"
          class="group relative flex flex-col justify-between bg-surface px-5 py-4 transition-colors duration-150 hover:bg-subtle/50"
        >
          <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600 group-hover:text-navy">
            <span class="size-2 shrink-0 rounded-full" :class="item.dotClass" aria-hidden="true"></span>
            <span class="truncate">{{ item.label }}</span>
          </span>

          <div class="mt-3 flex items-baseline justify-between gap-2">
            <span
              class="font-display text-2xl font-bold tracking-tight tabular-nums"
              :class="counts[item.key] > 0 ? 'text-navy' : 'text-slate-400'"
            >
              {{ counts[item.key] }}
            </span>
            <span
              class="rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums"
              :class="counts[item.key] > 0 ? 'bg-subtle text-navy' : 'text-slate-400'"
            >
              {{ statusShare(item.key) }}%
            </span>
          </div>

          <div class="mt-3 h-1 w-full overflow-hidden rounded-full bg-subtle/80" aria-hidden="true">
            <span
              class="block h-full rounded-full transition-[width] duration-300"
              :class="item.barClass"
              :style="{ width: `${statusShare(item.key)}%` }"
            ></span>
          </div>
        </RouterLink>
      </div>
    </section>

    <!-- Asymmetric 12-Col Studio Workspace -->
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <!-- Left 8 cols: Course Studio List with Readiness Meter -->
      <section class="rounded-2xl border border-border bg-surface overflow-hidden lg:col-span-8">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-teal/5 px-6 py-4">
          <div class="min-w-0">
            <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
              <BookOpen :size="18" class="shrink-0" aria-hidden="true" />
              Khóa học gần đây
            </h2>
            <p class="mt-0.5 text-xs text-slate-500">Theo dõi trạng thái kiểm duyệt, mức độ hoàn thiện và mở nhanh trình biên soạn.</p>
          </div>
          <RouterLink
            :to="{ name: 'provider-courses' }"
            class="inline-flex items-center gap-1 text-xs font-semibold text-teal-dark hover:underline"
          >
            <span>Tất cả khóa học</span>
            <ChevronRight :size="14" aria-hidden="true" />
          </RouterLink>
        </div>

        <div v-if="loading" class="p-6 space-y-3">
          <UiSkeleton v-for="i in 4" :key="i" variant="rect" height="68px" rounded="12px" />
        </div>

        <div v-else-if="recentCourses.length" class="divide-y divide-border/70">
          <div
            v-for="course in recentCourses"
            :key="course.id"
            class="flex flex-col gap-4 px-6 py-4 transition-colors hover:bg-subtle/40 sm:flex-row sm:items-center sm:justify-between"
          >
            <div class="flex min-w-0 items-center gap-3.5">
              <div class="h-14 w-24 shrink-0 overflow-hidden rounded-lg border border-border bg-canvas flex items-center justify-center">
                <img
                  v-if="course.coverImageUrl"
                  :src="course.coverImageUrl"
                  :alt="course.title"
                  class="size-full object-cover"
                />
                <BookOpen v-else :size="18" class="text-slate-400" aria-hidden="true" />
              </div>

              <div class="min-w-0 flex-1 space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                  <RouterLink
                    :to="{ name: 'provider-course-detail', params: { id: course.id } }"
                    class="truncate text-[14px] font-semibold text-navy hover:text-teal"
                  >
                    {{ course.title }}
                  </RouterLink>
                  <UiStatusBadge :tone="statusTone(course.status)" :label="PROVIDER_STATUS_LABELS[course.status] || 'Chưa xác định'" />
                </div>

                <div class="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                  <span>{{ course.categoryName }}</span>
                  <span>·</span>
                  <span class="font-semibold text-navy tabular-nums">{{ formatCoursePrice(course.price) }}</span>
                  <span>·</span>
                  <span class="inline-flex items-center gap-1 font-medium text-teal-dark tabular-nums">
                    <Users :size="12" aria-hidden="true" />
                    <span v-if="Number(course.price || 0) > 0">{{ (course.buyerCount ?? 0).toLocaleString('vi-VN') }} lượt mua</span>
                    <span v-else>{{ (course.studentCount ?? 0).toLocaleString('vi-VN') }} học viên</span>
                  </span>
                  <span>·</span>
                  <span class="tabular-nums">{{ course.lessonCount ?? 0 }} bài học</span>
                  <span>·</span>
                  <span>Cập nhật {{ formatDate(course.updatedAt) }}</span>
                </div>
              </div>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <RouterLink
                v-if="course.editable"
                :to="{ name: 'provider-course-edit', params: { id: course.id } }"
                class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
              >
                <Pencil :size="13" aria-hidden="true" />
                <span>Biên soạn</span>
              </RouterLink>
              <RouterLink
                :to="{ name: 'provider-course-detail', params: { id: course.id } }"
                class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-600 hover:bg-subtle hover:text-navy"
              >
                <span>Chi tiết</span>
                <ArrowRight :size="13" aria-hidden="true" />
              </RouterLink>
            </div>
          </div>
        </div>

        <div v-else class="px-6 py-12 text-center space-y-3">
          <p class="text-sm font-semibold text-navy">Bạn chưa có khóa học nào</p>
          <p class="mx-auto max-w-md text-xs text-slate-500">
            Tạo khóa học đầu tiên, thêm đề cương bài học và gửi Chuyên gia thẩm định để xuất bản tới học viên EduSuggest-UTE.
          </p>
          <RouterLink :to="{ name: 'provider-course-create' }" class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5">
            <Plus :size="14" aria-hidden="true" />
            <span>Tạo khóa học đầu tiên</span>
          </RouterLink>
        </div>
      </section>

      <!-- Right 4 cols: Sales Snapshot + Actionable Attention + 3-Step Guide -->
      <div class="space-y-6 lg:col-span-4">
        <!-- Sales Snapshot -->
        <section class="rounded-2xl border border-border bg-surface p-5 space-y-3">
          <div class="-mx-5 -mt-5 flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-border bg-teal/5 px-5 py-3.5">
            <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
              <TrendingUp :size="18" class="shrink-0" aria-hidden="true" />
              Doanh số khóa học
            </h2>
            <RouterLink :to="{ name: 'provider-sales' }" class="text-xs font-semibold text-teal hover:text-teal-dark">
              Chi tiết
            </RouterLink>
          </div>
          <p class="text-2xl font-bold tracking-tight text-navy tabular-nums">{{ salesRevenueValue }}</p>
          <p class="text-xs font-semibold text-teal-dark tabular-nums">
            Phần doanh thu của bạn: {{ providerNetIncomeValue }}
          </p>
          <p class="text-xs text-slate-500 tabular-nums">
            {{ (salesOrdersCount + legacyPaidCount).toLocaleString('vi-VN') }} lượt mua · {{ totalActiveStudents.toLocaleString('vi-VN') }} học viên đang học.
          </p>
          <div v-if="topRevenueCourse" class="rounded-xl border border-border/70 bg-background/60 px-3 py-2 text-xs">
            <p class="text-[11px] font-semibold text-muted">Khóa học doanh thu cao nhất</p>
            <p class="mt-0.5 truncate font-semibold text-navy">{{ topRevenueCourse.ten }}</p>
            <p class="mt-0.5 text-[11px] text-teal-dark tabular-nums">
              {{ formatVnd(topRevenueCourse.gross) }} · {{ topRevenueCourse.soLuot }} lượt
            </p>
          </div>
        </section>

        <!-- Needs Attention -->
        <section
          v-if="coursesNeedingAttention.length"
          class="rounded-2xl border border-amber-200 bg-amber-50/50 p-5 space-y-3"
        >
          <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-amber-dark">
            <AlertCircle :size="18" class="shrink-0" aria-hidden="true" />
            <span>Cần hoàn thiện trước khi gửi duyệt</span>
          </h2>
          <div class="divide-y divide-amber-200/70">
            <RouterLink
              v-for="c in coursesNeedingAttention"
              :key="`att-${c.id}`"
              :to="{ name: 'provider-course-edit', params: { id: c.id } }"
              class="flex items-center justify-between gap-2 py-2.5 text-xs hover:text-teal"
            >
              <div class="min-w-0">
                <p class="truncate font-semibold text-navy">{{ c.title }}</p>
                <p class="text-slate-600">
                  {{ c.status === PROVIDER_STATUS.changesRequested ? 'Có nhận xét cần chỉnh sửa' : 'Chưa có ảnh bìa 16:9' }}
                </p>
              </div>
              <ChevronRight :size="14" class="shrink-0 text-amber-dark" aria-hidden="true" />
            </RouterLink>
          </div>
        </section>

        <!-- 3-Step Studio Workflow -->
        <section class="rounded-2xl border border-border bg-surface p-5 space-y-3.5">
          <h2 class="-mx-5 -mt-5 flex items-center gap-2.5 rounded-t-2xl border-b border-border bg-teal/5 px-5 py-3.5 text-base font-bold leading-snug text-teal-dark">
            <Layers :size="18" class="shrink-0" aria-hidden="true" />
            Quy trình xuất bản
          </h2>
          <ol class="space-y-3">
            <li v-for="(s, idx) in publishingSteps" :key="s.title" class="flex items-start gap-3">
              <span class="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-subtle text-[11px] font-bold text-navy tabular-nums">
                {{ idx + 1 }}
              </span>
              <div class="min-w-0">
                <p class="text-xs font-semibold text-navy">{{ s.title }}</p>
                <p class="mt-0.5 text-[11.5px] leading-relaxed text-slate-500">{{ s.description }}</p>
              </div>
            </li>
          </ol>
        </section>
      </div>
    </div>

    <!-- Unified Revenue Trend Chart -->
    <RevenueTrendChart
      v-if="!loading && revenueAnalytics"
      title="Biểu đồ doanh thu theo thời gian"
      subtitle="Tổng hợp doanh thu khóa học của bạn theo ngày, tháng và năm."
      :series="revenueAnalytics.bieuDo"
      accent-header
    />

    <section
      v-if="!loading && courseMetricsRows.length"
      class="overflow-hidden rounded-2xl border border-border bg-surface shadow-[0_1px_2px_rgba(17,34,51,0.04)]"
    >
      <!-- Header -->
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-teal/5 px-6 py-4">
        <div>
          <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
            <TrendingUp :size="18" class="shrink-0" aria-hidden="true" />
            Doanh thu theo khóa học
          </h2>
          <p class="mt-0.5 text-xs text-slate-500">
            Xếp hạng đóng góp doanh thu và phần thu nhập (80%) của từng khóa học.
          </p>
        </div>
        <RouterLink
          :to="{ name: 'provider-sales' }"
          class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-teal transition-colors hover:bg-teal/5 hover:text-teal-dark"
        >
          <span>Chi tiết doanh thu</span>
          <ChevronRight :size="14" aria-hidden="true" />
        </RouterLink>
      </div>

      <!-- Unified Totals Strip (Always Visible) -->
      <div class="grid grid-cols-1 divide-y divide-border/70 border-y border-border/70 bg-background/50 sm:grid-cols-3 sm:divide-x sm:divide-y-0">
        <div class="px-6 py-3.5">
          <p class="text-[11px] font-medium text-slate-500">Tổng doanh thu ({{ courseMetricsRows.length }} khóa)</p>
          <p class="mt-1 text-lg font-bold tracking-tight text-navy tabular-nums">
            {{ formatVnd(totalCourseStatRevenue) }}
          </p>
        </div>
        <div class="px-6 py-3.5">
          <p class="text-[11px] font-medium text-slate-500">Thu nhập của bạn (80%)</p>
          <p class="mt-1 text-lg font-bold tracking-tight text-teal-dark tabular-nums">
            {{ formatVnd(totalCourseProviderShare) }}
          </p>
        </div>
        <div class="px-6 py-3.5">
          <p class="text-[11px] font-medium text-slate-500">Tổng lượt mua</p>
          <p class="mt-1 text-lg font-bold tracking-tight text-navy tabular-nums">
            {{ (totalCourseSandbox + totalCourseLegacy).toLocaleString('vi-VN') }}
            <span class="ml-1 text-xs font-medium text-slate-500">· {{ totalActiveStudents.toLocaleString('vi-VN') }} học viên</span>
          </p>
        </div>
      </div>

      <!-- Course Revenue Leaderboard Rows -->
      <div class="divide-y divide-border/60">
        <div
          v-for="(row, idx) in visibleCourseMetricsRows"
          :key="`metric-${row.id}`"
          class="group grid grid-cols-1 items-center gap-3 px-6 py-3.5 transition-colors hover:bg-subtle/40 md:grid-cols-[minmax(0,1.4fr)_minmax(140px,0.7fr)_auto]"
        >
          <!-- Course Identity -->
          <div class="flex min-w-0 items-center gap-3">
            <span
              class="flex size-6 shrink-0 items-center justify-center rounded-md text-[11px] font-bold tabular-nums"
              :class="idx < 3 && row.statRevenue > 0 ? 'bg-navy text-white' : 'bg-subtle text-slate-500'"
            >
              {{ idx + 1 }}
            </span>
            <div class="min-w-0 flex-1">
              <RouterLink
                :to="{ name: 'provider-course-detail', params: { id: row.id } }"
                class="block truncate text-[13.5px] font-semibold text-navy transition-colors group-hover:text-teal"
              >
                {{ row.title }}
              </RouterLink>
              <p class="mt-0.5 truncate text-[11.5px] text-slate-500 tabular-nums">
                <span>{{ row.categoryName }}</span>
                <span class="mx-1.5 text-slate-300">·</span>
                <span>{{ formatCoursePrice(row.price) }}</span>
                <span class="mx-1.5 text-slate-300">·</span>
                <span>{{ (row.studentCount ?? 0).toLocaleString('vi-VN') }} học viên</span>
              </p>
            </div>
          </div>

          <!-- Revenue Contribution Bar -->
          <div class="hidden md:block">
            <div class="flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
              <span>{{ (row.sandboxCount + row.legacyCount).toLocaleString('vi-VN') }} lượt mua</span>
              <span>
                {{ totalCourseStatRevenue > 0 ? Math.round((row.statRevenue / totalCourseStatRevenue) * 100) : 0 }}%
              </span>
            </div>
            <div class="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-subtle">
              <div
                class="h-full rounded-full transition-[width] duration-300"
                :class="row.statRevenue > 0 ? 'bg-teal' : 'bg-transparent'"
                :style="{
                  width: totalCourseStatRevenue > 0 && row.statRevenue > 0
                    ? `${Math.max(4, Math.round((row.statRevenue / totalCourseStatRevenue) * 100))}%`
                    : '0%',
                }"
              />
            </div>
          </div>

          <!-- Right-Aligned Financial Figures -->
          <div class="flex items-baseline justify-between gap-5 md:justify-end">
            <span class="text-xs text-slate-500 tabular-nums md:hidden">
              {{ (row.sandboxCount + row.legacyCount).toLocaleString('vi-VN') }} lượt mua
            </span>
            <div class="flex items-baseline gap-4 text-right tabular-nums">
              <div class="min-w-[96px]">
                <p
                  class="whitespace-nowrap text-[13.5px] font-bold"
                  :class="row.statRevenue > 0 ? 'text-navy' : 'text-slate-400'"
                >
                  {{ formatVnd(row.statRevenue) }}
                </p>
                <p class="text-[10.5px] text-slate-400">Doanh thu</p>
              </div>
              <div class="min-w-[96px]">
                <p
                  class="whitespace-nowrap text-[13.5px] font-bold"
                  :class="row.statProviderShare > 0 ? 'text-teal-dark' : 'text-slate-400'"
                >
                  {{ formatVnd(row.statProviderShare) }}
                </p>
                <p class="text-[10.5px] text-slate-400">Thu nhập 80%</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Full-width Seamless Expand/Collapse Bar -->
      <button
        v-if="courseMetricsRows.length > 5"
        type="button"
        class="flex w-full items-center justify-center gap-1.5 border-t border-border/70 bg-background/40 px-6 py-3 text-xs font-semibold text-slate-600 transition-colors hover:bg-subtle/70 hover:text-navy"
        @click="showAllCourseMetrics = !showAllCourseMetrics"
      >
        <span>
          {{ showAllCourseMetrics ? 'Thu gọn danh sách' : `Xem thêm ${courseMetricsRows.length - 5} khóa học còn lại` }}
        </span>
        <ChevronDown
          :size="14"
          class="transition-transform duration-200"
          :class="showAllCourseMetrics ? 'rotate-180' : ''"
          aria-hidden="true"
        />
      </button>
    </section>
  </div>
</template>
