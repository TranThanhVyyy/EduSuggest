<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  ChevronRight,
  ClipboardCheck,
  ClipboardList,
  CreditCard,
  Eye,
  GraduationCap,
  RefreshCw,
  Settings2,
  ShieldAlert,
  Tags,
  UserCog,
  Users,
} from 'lucide-vue-next'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import { authState } from '@/service/authState'
import api from '@/service/api'

const summary = ref(null)
const usersList = ref([])
const coursesList = ref([])
const categoriesList = ref([])
const commerceOverview = ref(null)
const pendingApplicationsCount = ref(0)
const queueStats = ref({ pending: 0, inProgress: 0, failed: 0 })
const loading = ref(true)
const errorMessage = ref('')

const adminShortName = computed(() => {
  const full = authState.user?.hoTen?.trim()
  if (!full) return ''
  const parts = full.split(/\s+/)
  return parts[parts.length - 1] || full
})

function formatVnd(amount) {
  const n = Number(amount || 0)
  if (!Number.isFinite(n)) return '0 ₫'
  return `${Math.round(n).toLocaleString('vi-VN')} ₫`
}

const pendingCoursesCount = computed(
  () => coursesList.value.filter((c) => c.trangThaiDuyet === 'PENDING').length,
)

const approvedVisibleCoursesCount = computed(
  () =>
    coursesList.value.filter(
      (c) => c.trangThaiDuyet === 'APPROVED' && c.trangThaiHienThi === 'VISIBLE',
    ).length,
)

const totalRevenueDisplay = computed(() => {
  const co = commerceOverview.value
  if (!co) return '—'
  const live = Number(co.tongDoanhThuThuc ?? co.liveRevenue ?? 0)
  const sandbox = Number(co.tongDoanhThuThuNghiem ?? co.sandboxRevenue ?? co.tongDoanhThu ?? 0)
  return formatVnd(live > 0 ? live : sandbox)
})

const revenueSubtitle = computed(() => {
  const co = commerceOverview.value
  if (!co) return 'Thương mại & đơn hàng'
  const paid = Number(co.soDonHangDaThanhToan ?? co.paidOrders ?? 0)
  return `${paid.toLocaleString('vi-VN')} đơn đã thanh toán`
})

const ledgerItems = computed(() => {
  const s = summary.value
  return [
    {
      key: 'users',
      label: 'Tài khoản hệ thống',
      value: s ? s.total_users.toLocaleString('vi-VN') : '—',
      sub: `${usersList.value.filter((u) => u.tenVaiTro === 'EXPERT').length} chuyên gia · ${usersList.value.filter((u) => u.tenVaiTro === 'PROVIDER').length} đối tác`,
      dotClass: 'bg-navy',
      to: { name: 'admin-users' },
    },
    {
      key: 'courses',
      label: 'Khóa học công khai',
      value: coursesList.value.length ? `${approvedVisibleCoursesCount.value}/${coursesList.value.length}` : (s ? s.total_courses.toLocaleString('vi-VN') : '—'),
      sub: `${pendingCoursesCount.value} khóa đang chờ thẩm định`,
      dotClass: 'bg-teal',
      to: { name: 'admin-courses' },
    },
    {
      key: 'revenue',
      label: 'Doanh thu ghi nhận',
      value: totalRevenueDisplay.value,
      sub: revenueSubtitle.value,
      dotClass: 'bg-amber',
      to: { name: 'admin-commerce' },
    },
    {
      key: 'completion',
      label: 'Hiệu suất học tập',
      value: s ? `${s.completion_rate}%` : '—',
      sub: s ? `${s.completed_enrollments}/${s.total_enrollments} lượt hoàn thành` : 'Tỷ lệ hoàn thành khóa',
      dotClass: 'bg-emerald-500',
      to: { name: 'admin-analytics' },
    },
  ]
})

// Real actionable triage alerts (only shown when real pending work exists)
const triageItems = computed(() => {
  const items = []
  if (pendingApplicationsCount.value > 0) {
    items.push({
      key: 'apps',
      label: `${pendingApplicationsCount.value} hồ sơ đối tác chờ duyệt`,
      detail: 'Cần xác minh năng lực nhà phát triển khóa học',
      tone: 'amber',
      to: { name: 'admin-provider-applications' },
    })
  }
  if (pendingCoursesCount.value > 0) {
    items.push({
      key: 'courses',
      label: `${pendingCoursesCount.value} khóa học đang chờ kiểm duyệt`,
      detail: 'Theo dõi tiến độ phân công chuyên gia',
      tone: 'teal',
      to: { name: 'admin-review-monitor' },
    })
  }
  if (queueStats.value.failed > 0) {
    items.push({
      key: 'queue',
      label: `${queueStats.value.failed} tác vụ phân công gặp lỗi`,
      detail: 'Kiểm tra hàng đợi phân công tự động',
      tone: 'danger',
      to: { name: 'admin-review-monitor' },
    })
  }
  return items
})

// Chart 1: Real User Distribution by Role (SVG Donut)
const roleSegments = computed(() => {
  const total = usersList.value.length
  const defs = [
    { role: 'USER', label: 'Người học', color: '#0D9488', dotClass: 'bg-teal', route: 'admin-users' },
    { role: 'PROVIDER', label: 'Nhà phát triển khóa học', color: '#D97706', dotClass: 'bg-amber', route: 'admin-providers' },
    { role: 'EXPERT', label: 'Chuyên gia', color: '#112233', dotClass: 'bg-navy', route: 'admin-reviewers' },
    { role: 'ADMIN', label: 'Quản trị', color: '#94A3B8', dotClass: 'bg-slate-400', route: 'admin-dashboard' },
  ]
  const circumference = 2 * Math.PI * 50
  let cumulative = 0
  return defs.map((def) => {
    const count = usersList.value.filter((u) => u.tenVaiTro === def.role).length
    const ratio = total > 0 ? count / total : 0
    const length = ratio * circumference
    const offset = -cumulative
    cumulative += length
    return {
      ...def,
      count,
      percent: total > 0 ? Math.round(ratio * 100) : 0,
      dasharray: `${length} ${circumference}`,
      dashoffset: offset,
    }
  })
})

// Chart 2: Real Course Distribution by Category (Top 6 Horizontal Bars)
const categoryBars = computed(() => {
  const nameById = new Map(categoriesList.value.map((c) => [String(c.maDanhMuc), c.tenDanhMuc]))
  const countMap = new Map()
  for (const course of coursesList.value) {
    const key = course.maDanhMuc != null ? String(course.maDanhMuc) : 'none'
    countMap.set(key, (countMap.get(key) || 0) + 1)
  }
  const items = Array.from(countMap.entries())
    .map(([key, count]) => ({
      id: key,
      name: key === 'none' ? 'Chưa phân loại' : (nameById.get(key) || `Danh mục #${key}`),
      count,
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 6)
  const max = items[0]?.count || 1
  return items.map((item) => ({
    ...item,
    widthPercent: Math.max(8, Math.round((item.count / max) * 100)),
  }))
})

const courseStatusBreakdown = computed(() => {
  const list = coursesList.value
  const total = list.length || 1
  return [
    { label: 'Đã duyệt', count: list.filter((c) => c.trangThaiDuyet === 'APPROVED').length, dotClass: 'bg-teal', barClass: 'bg-teal' },
    { label: 'Chờ duyệt', count: list.filter((c) => c.trangThaiDuyet === 'PENDING').length, dotClass: 'bg-amber', barClass: 'bg-amber' },
    { label: 'Bản nháp', count: list.filter((c) => !c.trangThaiDuyet || c.trangThaiDuyet === 'DRAFT').length, dotClass: 'bg-slate-400', barClass: 'bg-slate-400' },
    {
      label: 'Cần sửa / Từ chối',
      count: list.filter((c) => ['REJECTED', 'NEEDS_REVISION'].includes(c.trangThaiDuyet)).length,
      dotClass: 'bg-rose-500',
      barClass: 'bg-rose-500',
    },
  ].map((s) => ({ ...s, share: Math.round((s.count / total) * 100) }))
})

const operationDirectory = [
  {
    title: 'Thương mại & Doanh thu',
    description: 'Theo dõi đơn hàng, giao dịch VNPAY và đối soát doanh thu.',
    route: 'admin-commerce',
    icon: CreditCard,
  },
  {
    title: 'Phân công & Hàng đợi kiểm duyệt',
    description: 'Giám sát phân công chuyên gia tự động và điều phối thủ công.',
    route: 'admin-review-monitor',
    icon: ClipboardCheck,
  },
  {
    title: 'Kỷ luật & Trách nhiệm chuyên gia',
    description: 'Theo dõi vi phạm SLA, cảnh báo và trạng thái tạm khóa tài khoản.',
    route: 'admin-accountability',
    icon: ShieldAlert,
  },
  {
    title: 'Hồ sơ nhà phát triển khóa học',
    description: 'Xét duyệt yêu cầu nâng cấp đối tác đào tạo mới.',
    route: 'admin-provider-applications',
    icon: ClipboardList,
  },
  {
    title: 'Kiểm soát hiển thị công khai',
    description: 'Quản lý trạng thái VISIBLE/HIDDEN cho nội dung đã được thẩm định.',
    route: 'admin-visibility',
    icon: Eye,
  },
  {
    title: 'Danh mục & Chuyên môn',
    description: 'Chuẩn hóa 24 danh mục đào tạo và ánh xạ chuyên môn kiểm duyệt.',
    route: 'admin-categories',
    icon: Tags,
  },
  {
    title: 'Cấu hình phân công tự động',
    description: 'Tinh chỉnh trọng số chuyên môn, tải tối đa và ngưỡng SLA.',
    route: 'admin-assignment-config',
    icon: Settings2,
  },
]

async function fetchSummary() {
  loading.value = true
  errorMessage.value = ''
  const [summaryRes, usersRes, coursesRes, categoriesRes, commerceRes, appsRes, queueRes] =
    await Promise.allSettled([
      api.get('/admin/analytics/summary'),
      api.get('/admin/users'),
      api.get('/admin/courses'),
      api.get('/admin/categories'),
      api.get('/admin/commerce/overview'),
      api.get('/admin/provider-applications'),
      api.get('/admin/assignment-queue', { params: { limit: 50 } }),
    ])

  if (summaryRes.status === 'fulfilled') {
    summary.value = summaryRes.value.data
  } else {
    errorMessage.value =
      summaryRes.reason?.response?.data?.detail || 'Không thể tải dữ liệu thống kê từ máy chủ.'
  }

  if (usersRes.status === 'fulfilled') usersList.value = usersRes.value.data || []
  if (coursesRes.status === 'fulfilled') coursesList.value = coursesRes.value.data || []
  if (categoriesRes.status === 'fulfilled') categoriesList.value = categoriesRes.value.data || []
  if (commerceRes.status === 'fulfilled') commerceOverview.value = commerceRes.value.data || null

  if (appsRes.status === 'fulfilled') {
    const apps = Array.isArray(appsRes.value.data) ? appsRes.value.data : appsRes.value.data?.items || []
    pendingApplicationsCount.value = apps.filter((a) => (a.trangThai || '').toUpperCase() === 'PENDING').length
  }

  if (queueRes.status === 'fulfilled') {
    const q = Array.isArray(queueRes.value.data) ? queueRes.value.data : queueRes.value.data?.items || []
    queueStats.value = {
      pending: q.filter((j) => j.trangThai === 'PENDING').length,
      inProgress: q.filter((j) => j.trangThai === 'PROCESSING').length,
      failed: q.filter((j) => ['FAILED', 'DEAD_LETTER'].includes(j.trangThai)).length,
    }
  }

  loading.value = false
}

onMounted(fetchSummary)
</script>

<template>
  <div class="space-y-7">
    <!-- Command Header (no uppercase kicker) -->
    <header class="flex flex-col gap-4 border-b border-border/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1">
        <h1 class="font-display text-2xl font-bold tracking-tight text-navy sm:text-[30px]">
          {{ adminShortName ? `Trung tâm điều hành · ${adminShortName}` : 'Trung tâm điều hành hệ thống' }}
        </h1>
        <p class="text-sm text-slate-600">
          Theo dõi sức khỏe nền tảng, kiểm soát chất lượng đào tạo, điều phối chuyên gia và vận hành thương mại.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5 shrink-0">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          :disabled="loading"
          @click="fetchSummary"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
        <RouterLink
          :to="{ name: 'admin-commerce' }"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
        >
          <BarChart3 :size="15" aria-hidden="true" />
          <span>Doanh thu & Đơn hàng</span>
        </RouterLink>
      </div>
    </header>

    <UiAlert v-if="errorMessage" variant="danger" title="Không thể tải dữ liệu điều hành" :message="errorMessage" />

    <!-- Real Action Triage Strip (only renders when real items need attention) -->
    <section
      v-if="!loading && triageItems.length"
      aria-label="Hạng mục cần xử lý ưu tiên"
      class="grid grid-cols-1 gap-3 md:grid-cols-3"
    >
      <RouterLink
        v-for="item in triageItems"
        :key="item.key"
        :to="item.to"
        class="group flex items-center justify-between gap-3 rounded-xl border px-4 py-3 transition-colors duration-150"
        :class="
          item.tone === 'danger'
            ? 'border-rose-200 bg-rose-50/70 hover:bg-rose-50'
            : item.tone === 'amber'
              ? 'border-amber-200 bg-amber-50/70 hover:bg-amber-50'
              : 'border-teal/25 bg-teal-light/30 hover:bg-teal-light/50'
        "
      >
        <div class="min-w-0">
          <p class="flex items-center gap-1.5 text-[13px] font-semibold text-navy">
            <AlertTriangle :size="14" class="shrink-0 text-amber-dark" aria-hidden="true" />
            <span class="truncate">{{ item.label }}</span>
          </p>
          <p class="mt-0.5 truncate text-xs text-slate-600">{{ item.detail }}</p>
        </div>
        <ArrowUpRight :size="15" class="shrink-0 text-slate-500 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-navy" aria-hidden="true" />
      </RouterLink>
    </section>

    <!-- Unified Editorial Metric Ledger -->
    <section
      aria-label="Chỉ số cốt lõi hệ thống"
      class="overflow-hidden rounded-2xl border border-border bg-surface"
    >
      <div v-if="loading" class="grid grid-cols-2 divide-x divide-border/70 sm:grid-cols-4">
        <div v-for="i in 4" :key="i" class="p-5">
          <UiSkeleton variant="text" :lines="2" />
        </div>
      </div>

      <div v-else class="grid grid-cols-2 divide-y divide-border/70 sm:grid-cols-4 sm:divide-x sm:divide-y-0">
        <RouterLink
          v-for="item in ledgerItems"
          :key="item.key"
          :to="item.to"
          class="group flex flex-col justify-between p-5 transition-colors duration-150 hover:bg-subtle/60"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
              <span class="size-2 rounded-full" :class="item.dotClass" aria-hidden="true"></span>
              {{ item.label }}
            </span>
            <ChevronRight :size="14" class="text-slate-300 transition-colors group-hover:text-teal" aria-hidden="true" />
          </div>
          <p class="mt-3 text-2xl font-bold tracking-tight text-navy tabular-nums sm:text-[26px]">
            {{ item.value }}
          </p>
          <p class="mt-1 truncate text-xs text-slate-500">{{ item.sub }}</p>
        </RouterLink>
      </div>
    </section>

    <!-- Asymmetric 12-Col Bento Operations Grid -->
    <div class="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <!-- Left 8 cols: Category Distribution + Review Pipeline -->
      <div class="space-y-6 lg:col-span-8">
        <!-- Course Publishing & Review Pipeline -->
        <section class="rounded-2xl border border-border bg-surface p-6">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 class="text-[15px] font-bold text-navy">Trạng thái xuất bản & kiểm duyệt khóa học</h2>
              <p class="mt-0.5 text-xs text-slate-500">
                Phân bổ thực tế theo vòng đời học thuật trên cơ sở dữ liệu chính thức.
              </p>
            </div>
            <RouterLink
              :to="{ name: 'admin-courses' }"
              class="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:text-teal-dark"
            >
              <span>Xem tất cả khóa học</span>
              <ChevronRight :size="14" aria-hidden="true" />
            </RouterLink>
          </div>

          <div class="mt-4 flex h-2.5 w-full overflow-hidden rounded-full bg-subtle" role="presentation">
            <span
              v-for="seg in courseStatusBreakdown"
              :key="`bar-${seg.label}`"
              class="h-full transition-[width] duration-300"
              :class="seg.barClass"
              :style="{ width: `${seg.share}%` }"
            ></span>
          </div>

          <div class="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div
              v-for="seg in courseStatusBreakdown"
              :key="seg.label"
              class="rounded-xl border border-border/70 bg-canvas/70 px-3.5 py-2.5"
            >
              <span class="inline-flex items-center gap-1.5 text-xs text-slate-600">
                <span class="size-2 rounded-full" :class="seg.dotClass"></span>
                {{ seg.label }}
              </span>
              <p class="mt-1 text-lg font-bold text-navy tabular-nums">{{ seg.count }}</p>
            </div>
          </div>
        </section>

        <!-- Top 6 Categories Horizontal Bar Chart -->
        <section class="rounded-2xl border border-border bg-surface p-6">
          <div class="flex items-center justify-between gap-3">
            <div>
              <h2 class="text-[15px] font-bold text-navy">Phân bổ khóa học theo danh mục dẫn đầu</h2>
              <p class="mt-0.5 text-xs text-slate-500">Top 6 nhóm ngành có số lượng khóa học cao nhất.</p>
            </div>
            <RouterLink
              :to="{ name: 'admin-categories' }"
              class="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:text-teal-dark"
            >
              <span>Quản lý danh mục</span>
              <ChevronRight :size="14" aria-hidden="true" />
            </RouterLink>
          </div>

          <div v-if="loading" class="mt-5 space-y-3">
            <UiSkeleton v-for="i in 5" :key="i" variant="rect" height="26px" rounded="8px" />
          </div>

          <div v-else-if="categoryBars.length" class="mt-5 space-y-3.5">
            <div v-for="bar in categoryBars" :key="bar.id" class="space-y-1.5">
              <div class="flex items-center justify-between text-xs">
                <span class="font-medium text-navy truncate pr-3">{{ bar.name }}</span>
                <span class="font-semibold text-slate-600 tabular-nums shrink-0">{{ bar.count }} khóa học</span>
              </div>
              <div class="h-2 w-full overflow-hidden rounded-full bg-subtle">
                <div
                  class="h-full rounded-full bg-navy/85 transition-[width] duration-300"
                  :style="{ width: `${bar.widthPercent}%` }"
                ></div>
              </div>
            </div>
          </div>
          <p v-else class="mt-4 text-xs text-slate-500">Chưa có dữ liệu phân bổ danh mục.</p>
        </section>
      </div>

      <!-- Right 4 cols: Role Architecture Donut + Assignment Queue Pulse -->
      <div class="space-y-6 lg:col-span-4">
        <section class="rounded-2xl border border-border bg-surface p-6">
          <h2 class="text-[15px] font-bold text-navy">Cơ cấu tài khoản theo vai trò</h2>
          <p class="mt-0.5 text-xs text-slate-500">Phân tách rõ quyền của người học, nhà phát triển khóa học, chuyên gia và quản trị viên.</p>

          <div class="mt-5 flex items-center justify-center">
            <div class="relative size-36">
              <svg viewBox="0 0 120 120" class="size-full -rotate-90" aria-hidden="true">
                <circle cx="60" cy="60" r="50" fill="none" stroke="#F1F5F4" stroke-width="12" />
                <circle
                  v-for="seg in roleSegments"
                  :key="seg.role"
                  cx="60"
                  cy="60"
                  r="50"
                  fill="none"
                  :stroke="seg.color"
                  stroke-width="12"
                  :stroke-dasharray="seg.dasharray"
                  :stroke-dashoffset="seg.dashoffset"
                />
              </svg>
              <div class="absolute inset-0 flex flex-col items-center justify-center text-center">
                <span class="text-xl font-bold text-navy tabular-nums">{{ usersList.length }}</span>
                <span class="text-[11px] text-slate-500">Tài khoản</span>
              </div>
            </div>
          </div>

          <div class="mt-5 divide-y divide-border/60">
            <RouterLink
              v-for="seg in roleSegments"
              :key="`leg-${seg.role}`"
              :to="{ name: seg.route }"
              class="flex items-center justify-between py-2 text-xs transition-colors hover:text-teal"
            >
              <span class="inline-flex items-center gap-2 font-medium text-navy">
                <span class="size-2.5 rounded-full" :class="seg.dotClass"></span>
                {{ seg.label }}
              </span>
              <span class="font-semibold text-slate-600 tabular-nums">
                {{ seg.count }} <span class="font-normal text-slate-400">({{ seg.percent }}%)</span>
              </span>
            </RouterLink>
          </div>
        </section>

        <!-- Assignment Queue Health -->
        <section class="rounded-2xl border border-border bg-surface p-5 space-y-3">
          <div class="flex items-center justify-between">
            <h2 class="text-sm font-bold text-navy">Hàng đợi phân công tự động</h2>
            <RouterLink :to="{ name: 'admin-review-monitor' }" class="text-xs font-semibold text-teal hover:text-teal-dark">
              Giám sát
            </RouterLink>
          </div>
          <div class="grid grid-cols-3 gap-2 text-center">
            <div class="rounded-lg bg-canvas px-2 py-2.5 border border-border/60">
              <p class="text-base font-bold text-navy tabular-nums">{{ queueStats.pending }}</p>
              <p class="text-[11px] text-slate-500">Đang chờ</p>
            </div>
            <div class="rounded-lg bg-canvas px-2 py-2.5 border border-border/60">
              <p class="text-base font-bold text-teal tabular-nums">{{ queueStats.inProgress }}</p>
              <p class="text-[11px] text-slate-500">Đang xử lý</p>
            </div>
            <div class="rounded-lg bg-canvas px-2 py-2.5 border border-border/60">
              <p class="text-base font-bold tabular-nums" :class="queueStats.failed > 0 ? 'text-danger' : 'text-slate-700'">
                {{ queueStats.failed }}
              </p>
              <p class="text-[11px] text-slate-500">Lỗi</p>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- Operations Directory (hairline-divided, clean high-density grid) -->
    <section class="rounded-2xl border border-border bg-surface overflow-hidden">
      <div class="border-b border-border/70 px-6 py-4">
        <h2 class="text-[15px] font-bold text-navy">Danh mục phân hệ điều hành</h2>
        <p class="mt-0.5 text-xs text-slate-500">Truy cập nhanh các khu vực quản trị chuyên sâu của EduSuggest-UTE.</p>
      </div>
      <div class="grid grid-cols-1 divide-y divide-border/70 md:grid-cols-2 md:divide-x md:divide-y">
        <RouterLink
          v-for="op in operationDirectory"
          :key="op.route"
          :to="{ name: op.route }"
          class="group flex items-start gap-3.5 px-6 py-4 transition-colors duration-150 hover:bg-subtle/60"
        >
          <span class="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-canvas text-navy transition-colors group-hover:border-teal/40 group-hover:text-teal">
            <component :is="op.icon" :size="17" aria-hidden="true" />
          </span>
          <div class="min-w-0 flex-1">
            <p class="flex items-center justify-between gap-2 text-[13.5px] font-semibold text-navy group-hover:text-teal">
              <span>{{ op.title }}</span>
              <ChevronRight :size="14" class="text-slate-300 group-hover:text-teal shrink-0" aria-hidden="true" />
            </p>
            <p class="mt-0.5 text-xs leading-relaxed text-slate-500">{{ op.description }}</p>
          </div>
        </RouterLink>
      </div>
    </section>
  </div>
</template>
