<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  Activity,
  AlertTriangle,
  CalendarOff,
  CheckCircle2,
  ChevronRight,
  Clock,
  Layers,
  RefreshCw,
  ShieldAlert,
  UserCheck,
  Users,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import {
  extractApiError,
  fetchAdminWorkload,
  fetchExpertOverview,
  formatDateTimeVi,
} from '@/service/adminPhase3ApiService'

const loading = ref(true)
const error = ref('')
const overview = ref(null)
const workload = ref([])

const ASSIGNMENT_STATUS_LABELS = {
  ASSIGNED: { label: 'Chờ tiếp nhận', bar: 'bg-warning' },
  ACCEPTED: { label: 'Đã tiếp nhận', bar: 'bg-info' },
  IN_PROGRESS: { label: 'Đang kiểm duyệt', bar: 'bg-teal' },
  COMPLETED: { label: 'Đã hoàn thành', bar: 'bg-success' },
  DECLINED: { label: 'Chuyên gia từ chối', bar: 'bg-danger' },
  EXPIRED: { label: 'Quá hạn tiếp nhận', bar: 'bg-danger/70' },
  CANCELLED: { label: 'Đã thu hồi', bar: 'bg-slate-400' },
}

const QUEUE_STATUS_LABELS = {
  PENDING: { label: 'Chờ xử lý', bar: 'bg-warning' },
  PROCESSING: { label: 'Đang phân công', bar: 'bg-info' },
  RETRYING: { label: 'Đang thử lại', bar: 'bg-warning' },
  WAITING_ELIGIBLE: { label: 'Chờ chuyên gia phù hợp', bar: 'bg-navy' },
  DONE: { label: 'Đã phân công', bar: 'bg-success' },
  FAILED: { label: 'Không thể phân công', bar: 'bg-danger' },
  CANCELLED: { label: 'Đã hủy', bar: 'bg-slate-400' },
}

const DISCIPLINE_LABELS = {
  NORMAL: { label: 'Bình thường', tone: 'success' },
  WARNING: { label: 'Cảnh báo', tone: 'warning' },
  FINAL_WARNING: { label: 'Cảnh báo cuối', tone: 'amber' },
  LOCKED: { label: 'Đã khóa', tone: 'danger' },
}

const PROFILE_LABELS = {
  VERIFIED: { label: 'Đã xác minh', tone: 'success' },
  PENDING_VERIFICATION: { label: 'Chờ xác minh', tone: 'warning' },
  DRAFT: { label: 'Chưa hoàn thiện', tone: 'neutral' },
  REJECTED: { label: 'Cần cập nhật', tone: 'danger' },
}

const metrics = computed(() => {
  if (!overview.value) return []
  const total = Number(overview.value.totalExperts || 0)
  const verified = Number(overview.value.verifiedExperts || 0)
  const verifiedRate = total > 0 ? Math.round((verified / total) * 100) : 0
  return [
    {
      key: 'total',
      label: 'Tổng chuyên gia',
      value: total,
      detail: 'Tài khoản chuyên gia trong hệ thống',
      icon: Users,
      tone: 'bg-navy text-white',
    },
    {
      key: 'verified',
      label: 'Hồ sơ đã xác minh',
      value: verified,
      detail: `${verifiedRate}% tổng số chuyên gia`,
      icon: UserCheck,
      tone: 'bg-emerald-50 text-success',
    },
    {
      key: 'working',
      label: 'Đang nhận nhiệm vụ',
      value: Number(overview.value.activeWorkingExperts || 0),
      detail: 'Có ít nhất một nhiệm vụ đang mở',
      icon: Activity,
      tone: 'bg-sky-50 text-info',
    },
    {
      key: 'assignments',
      label: 'Nhiệm vụ đang xử lý',
      value: Number(overview.value.activeAssignments || 0),
      detail: 'Chờ nhận, đã nhận hoặc đang duyệt',
      icon: CheckCircle2,
      tone: 'bg-teal/10 text-teal-dark',
    },
  ]
})

const attentionItems = computed(() => {
  if (!overview.value) return []
  return [
    {
      key: 'verification',
      label: 'Hồ sơ chờ xác minh',
      detail: 'Kiểm tra thông tin và chuyên môn',
      count: Number(overview.value.pendingVerificationExperts || 0),
      icon: UserCheck,
      route: { name: 'admin-reviewers' },
      tone: 'warning',
    },
    {
      key: 'overdue',
      label: 'Nhiệm vụ quá hạn',
      detail: 'Vượt hạn tiếp nhận hoặc kiểm duyệt',
      count: Number(overview.value.overdueAssignments || 0),
      icon: AlertTriangle,
      route: { name: 'admin-assign-reviewer' },
      tone: 'danger',
    },
    {
      key: 'violations',
      label: 'Vi phạm chờ xem xét',
      detail: 'Cần quyết định xử lý kỷ luật',
      count: Number(overview.value.pendingViolations || 0),
      icon: ShieldAlert,
      route: { name: 'admin-accountability' },
      tone: 'warning',
    },
    {
      key: 'availability',
      label: 'Yêu cầu tạm ngừng',
      detail: 'Đang chờ quản trị viên phê duyệt',
      count: Number(overview.value.pendingAvailabilityRequests || 0),
      icon: CalendarOff,
      route: { name: 'admin-availability' },
      tone: 'info',
    },
  ]
})

const assignmentRows = computed(() => buildDistributionRows(
  overview.value?.assignmentStatusBreakdown,
  ASSIGNMENT_STATUS_LABELS,
))

const queueRows = computed(() => buildDistributionRows(
  overview.value?.queueStatusBreakdown,
  QUEUE_STATUS_LABELS,
))

const disciplineRows = computed(() => {
  const map = overview.value?.disciplineLevelBreakdown || {}
  return Object.entries(DISCIPLINE_LABELS).map(([key, meta]) => ({
    key,
    ...meta,
    count: Number(map[key] || 0),
  }))
})

const workloadRows = computed(() => workload.value
  .map((item) => {
    const active = Number(item.activeAssignments || 0)
    const maximum = Number(item.maxAssignments || 0)
    const percentage = maximum > 0 ? Math.min(100, Math.round((active / maximum) * 100)) : 0
    const isLocked = item.trangThaiTaiKhoan === 'LOCKED'
    const profile = PROFILE_LABELS[item.trangThaiHoSo] || { label: 'Chưa xác định', tone: 'neutral' }
    return {
      ...item,
      active,
      maximum,
      percentage,
      statusLabel: isLocked ? 'Đã khóa' : profile.label,
      statusTone: isLocked ? 'danger' : profile.tone,
    }
  })
  .sort((a, b) => b.percentage - a.percentage || b.active - a.active))

const workloadCapacity = computed(() => workloadRows.value.reduce(
  (totals, item) => ({
    active: totals.active + item.active,
    maximum: totals.maximum + item.maximum,
  }),
  { active: 0, maximum: 0 },
))

function buildDistributionRows(source, labels) {
  const map = source || {}
  const total = Object.values(map).reduce((sum, value) => sum + Number(value || 0), 0)
  return Object.entries(labels)
    .map(([key, meta]) => {
      const count = Number(map[key] || 0)
      return {
        key,
        ...meta,
        count,
        percentage: total > 0 ? Math.round((count / total) * 100) : 0,
      }
    })
    .filter((item) => item.count > 0)
}

async function loadData() {
  loading.value = true
  error.value = ''
  const [overviewResult, workloadResult] = await Promise.allSettled([
    fetchExpertOverview(),
    fetchAdminWorkload(),
  ])

  if (overviewResult.status === 'fulfilled') {
    overview.value = overviewResult.value
  } else {
    overview.value = null
    error.value = extractApiError(overviewResult.reason, 'Không thể tải số liệu tổng quan chuyên gia.')
  }

  if (workloadResult.status === 'fulfilled') {
    workload.value = Array.isArray(workloadResult.value) ? workloadResult.value : []
  } else {
    workload.value = []
    if (!error.value) {
      error.value = extractApiError(
        workloadResult.reason,
        'Đã tải số liệu tổng quan nhưng chưa thể tải phân bố công việc. Hãy thử làm mới trang.',
      )
    }
  }
  loading.value = false
}

onMounted(loadData)
</script>

<template>
  <section class="space-y-6 pb-6">
    <header class="flex flex-col gap-5 border-b border-border pb-6 xl:flex-row xl:items-end xl:justify-between">
      <div class="min-w-0">
        <h1 class="text-2xl font-bold tracking-tight text-navy sm:text-3xl">Điều hành đội ngũ chuyên gia</h1>
        <p class="mt-2 max-w-3xl text-sm leading-relaxed text-muted sm:text-base">
          Theo dõi năng lực xử lý, nhiệm vụ kiểm duyệt và các việc quản trị cần giải quyết.
        </p>
        <p v-if="overview?.evaluatedAt" class="mt-2 text-xs tabular-nums text-muted">
          Dữ liệu cập nhật lúc {{ formatDateTimeVi(overview.evaluatedAt) }}
        </p>
      </div>

      <div class="flex flex-col gap-2 sm:flex-row">
        <button
          type="button"
          class="inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-border bg-surface px-4 text-sm font-semibold text-navy transition-colors hover:bg-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal disabled:cursor-not-allowed disabled:opacity-60"
          :disabled="loading"
          @click="loadData"
        >
          <RefreshCw :size="16" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>{{ loading ? 'Đang cập nhật' : 'Làm mới dữ liệu' }}</span>
        </button>
        <RouterLink
          :to="{ name: 'admin-reviewers' }"
          class="inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-navy px-4 text-sm font-semibold text-white transition-colors hover:bg-navy/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal focus-visible:ring-offset-2"
        >
          <Users :size="16" aria-hidden="true" />
          <span>Quản lý hồ sơ</span>
        </RouterLink>
      </div>
    </header>

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />

    <template v-if="loading">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <UiSkeleton v-for="i in 4" :key="i" variant="rect" height="132px" rounded="14px" />
      </div>
      <div class="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(320px,0.75fr)]">
        <UiSkeleton variant="rect" height="480px" rounded="14px" />
        <UiSkeleton variant="rect" height="480px" rounded="14px" />
      </div>
    </template>

    <UiEmptyState
      v-else-if="!overview"
      title="Chưa tải được tổng quan chuyên gia"
      description="Kết nối dữ liệu chưa sẵn sàng. Hãy thử tải lại để tiếp tục điều hành."
      action-label="Tải lại dữ liệu"
      @action="loadData"
    />

    <template v-else>
      <section aria-labelledby="overview-metrics-title">
        <h2 id="overview-metrics-title" class="sr-only">Chỉ số điều hành chính</h2>
        <div class="grid overflow-hidden rounded-xl border border-border bg-surface sm:grid-cols-2 xl:grid-cols-4">
          <article
            v-for="(metric, index) in metrics"
            :key="metric.key"
            class="flex min-h-32 flex-col justify-between gap-4 p-5 sm:p-6"
            :class="[
              index > 0 ? 'border-t border-border sm:border-l sm:border-t-0' : '',
              index === 2 ? 'sm:border-l-0 sm:border-t xl:border-l xl:border-t-0' : '',
            ]"
          >
            <div class="flex items-start justify-between gap-4">
              <p class="text-sm font-semibold text-muted">{{ metric.label }}</p>
              <span class="flex size-9 shrink-0 items-center justify-center rounded-lg" :class="metric.tone">
                <component :is="metric.icon" :size="18" aria-hidden="true" />
              </span>
            </div>
            <div>
              <p class="text-3xl font-bold tracking-tight text-navy tabular-nums">{{ metric.value }}</p>
              <p class="mt-1 text-xs leading-relaxed text-muted">{{ metric.detail }}</p>
            </div>
          </article>
        </div>
      </section>

      <div class="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(320px,0.75fr)]">
        <section class="min-w-0 rounded-xl border border-border bg-surface" aria-labelledby="workload-title">
          <div class="flex flex-col gap-3 border-b border-border px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
            <div>
              <h2 id="workload-title" class="text-lg font-bold text-navy">Tải công việc của chuyên gia</h2>
              <p class="mt-1 text-sm text-muted">
                {{ workloadCapacity.active }}/{{ workloadCapacity.maximum }} vị trí xử lý đang được sử dụng
              </p>
            </div>
            <RouterLink
              :to="{ name: 'admin-assign-reviewer' }"
              class="inline-flex min-h-11 items-center gap-1 self-start text-sm font-semibold text-teal-dark underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
            >
              <span>Xem phân công</span>
              <ChevronRight :size="16" aria-hidden="true" />
            </RouterLink>
          </div>

          <UiEmptyState
            v-if="workloadRows.length === 0"
            class="m-5 sm:m-6"
            title="Chưa có dữ liệu tải công việc"
            description="Danh sách sẽ xuất hiện khi hệ thống có tài khoản chuyên gia."
          />

          <div v-else class="max-h-[520px] overflow-y-auto">
            <div
              v-for="item in workloadRows"
              :key="item.maChuyenGia"
              class="grid gap-3 border-b border-border/70 px-5 py-4 last:border-b-0 sm:grid-cols-[minmax(0,1fr)_auto_110px] sm:items-center sm:px-6"
            >
              <div class="min-w-0">
                <p class="truncate text-sm font-semibold text-navy">
                  {{ item.hoTen || 'Chuyên gia chưa cập nhật họ tên' }}
                </p>
                <p class="mt-1 text-xs text-muted">Khả năng tiếp nhận {{ item.maximum }} nhiệm vụ cùng lúc</p>
              </div>
              <UiStatusBadge :tone="item.statusTone" :label="item.statusLabel" />
              <div class="min-w-0">
                <div class="flex items-center justify-between text-xs font-semibold text-navy tabular-nums">
                  <span>{{ item.active }}/{{ item.maximum }}</span>
                  <span>{{ item.percentage }}%</span>
                </div>
                <div class="mt-2 h-1.5 overflow-hidden rounded-full bg-subtle" aria-hidden="true">
                  <div
                    class="h-full rounded-full transition-[width] duration-200"
                    :class="item.percentage >= 100 ? 'bg-danger' : item.percentage >= 80 ? 'bg-warning' : 'bg-teal'"
                    :style="{ width: `${item.percentage}%` }"
                  />
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="rounded-xl border border-border bg-surface" aria-labelledby="attention-title">
          <div class="border-b border-border px-5 py-5">
            <h2 id="attention-title" class="text-lg font-bold text-navy">Việc cần xử lý</h2>
            <p class="mt-1 text-sm text-muted">Các nhóm công việc cần quyết định của quản trị viên</p>
          </div>

          <div class="divide-y divide-border/70 px-5">
            <RouterLink
              v-for="item in attentionItems"
              :key="item.key"
              :to="item.route"
              class="group flex min-h-24 items-center gap-3 py-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-teal"
            >
              <span class="flex size-10 shrink-0 items-center justify-center rounded-lg bg-subtle text-navy transition-colors group-hover:bg-teal/10 group-hover:text-teal-dark">
                <component :is="item.icon" :size="18" aria-hidden="true" />
              </span>
              <span class="min-w-0 flex-1">
                <span class="block text-sm font-semibold text-navy">{{ item.label }}</span>
                <span class="mt-1 block text-xs leading-relaxed text-muted">{{ item.detail }}</span>
              </span>
              <span class="flex items-center gap-2">
                <UiStatusBadge :tone="item.count > 0 ? item.tone : 'neutral'" :label="String(item.count)" />
                <ChevronRight :size="16" class="text-muted transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
              </span>
            </RouterLink>
          </div>
        </section>
      </div>

      <div class="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <section class="rounded-xl border border-border bg-surface p-5 sm:p-6" aria-labelledby="assignment-status-title">
          <div class="flex items-start justify-between gap-4">
            <div>
              <h2 id="assignment-status-title" class="text-lg font-bold text-navy">Trạng thái nhiệm vụ</h2>
              <p class="mt-1 text-sm text-muted">Phân bố các nhiệm vụ kiểm duyệt đã ghi nhận</p>
            </div>
            <Clock :size="20" class="shrink-0 text-muted" aria-hidden="true" />
          </div>

          <UiEmptyState
            v-if="assignmentRows.length === 0"
            class="mt-5"
            title="Chưa phát sinh nhiệm vụ"
            description="Phân bố trạng thái sẽ xuất hiện sau khi có nhiệm vụ kiểm duyệt."
          />
          <div v-else class="mt-6 space-y-5">
            <div v-for="row in assignmentRows" :key="row.key">
              <div class="flex items-center justify-between gap-4 text-sm">
                <span class="font-medium text-ink">{{ row.label }}</span>
                <span class="font-semibold text-navy tabular-nums">{{ row.count }} · {{ row.percentage }}%</span>
              </div>
              <div class="mt-2 h-2 overflow-hidden rounded-full bg-subtle" aria-hidden="true">
                <div class="h-full rounded-full" :class="row.bar" :style="{ width: `${row.percentage}%` }" />
              </div>
            </div>
          </div>
        </section>

        <section class="rounded-xl border border-border bg-surface p-5 sm:p-6" aria-labelledby="queue-status-title">
          <div class="flex items-start justify-between gap-4">
            <div>
              <h2 id="queue-status-title" class="text-lg font-bold text-navy">Trạng thái hàng đợi</h2>
              <p class="mt-1 text-sm text-muted">Các yêu cầu phân công tự động đã được ghi nhận</p>
            </div>
            <Layers :size="20" class="shrink-0 text-muted" aria-hidden="true" />
          </div>

          <UiEmptyState
            v-if="queueRows.length === 0"
            class="mt-5"
            title="Hàng đợi chưa có yêu cầu"
            description="Chưa có lệnh phân công nào để tổng hợp trạng thái."
            action-label="Kiểm tra hàng đợi"
            :action-route="{ name: 'admin-review-monitor' }"
          />
          <div v-else class="mt-6 space-y-5">
            <div v-for="row in queueRows" :key="row.key">
              <div class="flex items-center justify-between gap-4 text-sm">
                <span class="font-medium text-ink">{{ row.label }}</span>
                <span class="font-semibold text-navy tabular-nums">{{ row.count }} · {{ row.percentage }}%</span>
              </div>
              <div class="mt-2 h-2 overflow-hidden rounded-full bg-subtle" aria-hidden="true">
                <div class="h-full rounded-full" :class="row.bar" :style="{ width: `${row.percentage}%` }" />
              </div>
            </div>
          </div>
        </section>
      </div>

      <section class="rounded-xl border border-border bg-surface" aria-labelledby="discipline-title">
        <div class="flex flex-col gap-3 border-b border-border px-5 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <h2 id="discipline-title" class="text-lg font-bold text-navy">Tình trạng kỷ luật</h2>
            <p class="mt-1 text-sm text-muted">Mức cảnh báo được tính trong 7 ngày gần nhất</p>
          </div>
          <div class="flex flex-wrap gap-x-5 gap-y-2 text-sm font-semibold">
            <RouterLink :to="{ name: 'admin-accountability' }" class="min-h-11 content-center text-teal-dark underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal">
              Xử lý kỷ luật
            </RouterLink>
            <RouterLink :to="{ name: 'admin-assignment-config' }" class="min-h-11 content-center text-navy underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal">
              Cấu hình phân công
            </RouterLink>
          </div>
        </div>

        <dl class="grid sm:grid-cols-2 xl:grid-cols-4">
          <div
            v-for="(item, index) in disciplineRows"
            :key="item.key"
            class="flex min-h-24 items-center justify-between gap-4 p-5 sm:p-6"
            :class="[
              index > 0 ? 'border-t border-border sm:border-l sm:border-t-0' : '',
              index === 2 ? 'sm:border-l-0 sm:border-t xl:border-l xl:border-t-0' : '',
            ]"
          >
            <dt><UiStatusBadge :tone="item.tone" :label="item.label" /></dt>
            <dd class="text-2xl font-bold text-navy tabular-nums">{{ item.count }}</dd>
          </div>
        </dl>
      </section>
    </template>
  </section>
</template>
