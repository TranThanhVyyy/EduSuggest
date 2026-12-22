<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  BookOpen,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  FileText,
  RefreshCw,
  ShieldAlert,
  UserCheck,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import { formatDateTimeVi } from '@/service/adminPhase3ApiService'
import {
  extractApiError,
  fetchMyAccountabilitySummary,
  fetchMyAssignments,
  fetchMyAvailabilityRequests,
  fetchMyExpertProfile,
  formatRemainingTime,
} from '@/service/expertPhase3ApiService'
import { fetchUnreadNotificationCount } from '@/service/notificationApiService'

const loading = ref(true)
const error = ref('')
const profile = ref(null)
const assignments = ref([])
const accountability = ref(null)
const availabilityList = ref([])
const unreadCount = ref(0)

const isVerified = computed(() => (profile.value?.trangThaiHoSo || '').toUpperCase() === 'VERIFIED')
const needsPasswordChange = computed(() => Boolean(profile.value?.batBuocDoiMatKhau))

const counts = computed(() => {
  const list = assignments.value
  return {
    assigned: list.filter((a) => a.trangThai === 'ASSIGNED').length,
    accepted: list.filter((a) => a.trangThai === 'ACCEPTED').length,
    inProgress: list.filter((a) => a.trangThai === 'IN_PROGRESS').length,
    completed: list.filter((a) => a.trangThai === 'COMPLETED').length,
    overdue: list.filter((a) => a.isOverdueReview).length,
    activeLoad: list.filter((a) => ['ASSIGNED', 'ACCEPTED', 'IN_PROGRESS'].includes(a.trangThai)).length,
  }
})

const URGENT_PRIORITY = {
  ASSIGNED: 0,
  IN_PROGRESS: 1,
  ACCEPTED: 2,
}

function toMs(value) {
  if (!value) return 0
  const ms = new Date(value).getTime()
  return Number.isFinite(ms) ? ms : 0
}

const urgentTasks = computed(() => {
  return assignments.value
    .filter((a) => ['ASSIGNED', 'ACCEPTED', 'IN_PROGRESS'].includes(a.trangThai))
    .slice()
    .sort((a, b) => {
      const pa = URGENT_PRIORITY[a.trangThai] ?? 9
      const pb = URGENT_PRIORITY[b.trangThai] ?? 9
      if (pa !== pb) return pa - pb
      const timeDiff = toMs(b.ngayPhanCong) - toMs(a.ngayPhanCong)
      if (timeDiff !== 0) return timeDiff
      return Number(b.maPhanCong || 0) - Number(a.maPhanCong || 0)
    })
    .slice(0, 8)
})

const activePause = computed(() => {
  const now = Date.now()
  return availabilityList.value.find((req) => {
    if (req.trangThai !== 'APPROVED') return false
    const start = new Date(`${req.ngayBatDau}Z`).getTime()
    const end = new Date(`${req.ngayKetThuc}Z`).getTime()
    return now >= start && now < end
  })
})

const DISCIPLINE_META = {
  NORMAL: { label: 'Bình thường', tone: 'success' },
  WARNING: { label: 'Cảnh báo', tone: 'warning' },
  FINAL_WARNING: { label: 'Cảnh báo cuối', tone: 'amber' },
  LOCKED: { label: 'Đã khóa', tone: 'danger' },
}

const disciplineInfo = computed(() => {
  const key = accountability.value?.trangThaiKyLuat || 'NORMAL'
  return DISCIPLINE_META[key] || DISCIPLINE_META.NORMAL
})

const maxLoad = computed(() => Number(profile.value?.soNhiemVuToiDa || 5))
const loadPercent = computed(() => Math.min(100, Math.round((counts.value.activeLoad / Math.max(maxLoad.value, 1)) * 100)))

function statusLabel(st) {
  if (st === 'ASSIGNED') return 'Chờ tiếp nhận'
  if (st === 'ACCEPTED') return 'Đang thẩm định'
  if (st === 'IN_PROGRESS') return 'Đang thẩm định'
  if (st === 'COMPLETED') return 'Đã hoàn thành'
  return st
}

function statusTone(st) {
  if (st === 'ASSIGNED') return 'warning'
  if (st === 'IN_PROGRESS') return 'teal'
  if (st === 'COMPLETED') return 'success'
  return 'info'
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [profRes, accRes, notifRes] = await Promise.allSettled([
      fetchMyExpertProfile(),
      fetchMyAccountabilitySummary(),
      fetchUnreadNotificationCount(),
    ])
    if (profRes.status === 'fulfilled') profile.value = profRes.value
    if (accRes.status === 'fulfilled') accountability.value = accRes.value
    if (notifRes.status === 'fulfilled') unreadCount.value = notifRes.value

    if ((profile.value?.trangThaiHoSo || '').toUpperCase() === 'VERIFIED' && !profile.value?.batBuocDoiMatKhau) {
      const [assignRes, availRes] = await Promise.allSettled([
        fetchMyAssignments({ limit: 50 }),
        fetchMyAvailabilityRequests({ limit: 20 }),
      ])
      if (assignRes.status === 'fulfilled') assignments.value = Array.isArray(assignRes.value) ? assignRes.value : []
      if (availRes.status === 'fulfilled') availabilityList.value = Array.isArray(availRes.value) ? availRes.value : []
    }
  } catch (err) {
    error.value = extractApiError(err, 'Không thể tải dữ liệu bảng điều khiển chuyên gia.')
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <section class="space-y-7">
    <!-- Clean Editorial Studio Header (no uppercase kicker) -->
    <header class="flex flex-wrap items-end justify-between gap-4 border-b border-border/80 pb-5">
      <div class="space-y-1">
        <h1 class="font-display text-2xl font-bold tracking-tight text-navy sm:text-[30px]">
          Không gian thẩm định học thuật
        </h1>
        <p class="text-sm text-slate-600">
          Quản lý hộp thư nhiệm vụ ưu tiên, theo dõi thời hạn kiểm duyệt, khối lượng công việc và trạng thái trách nhiệm.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2.5">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          :disabled="loading"
          @click="loadData"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
        <RouterLink
          :to="{ name: 'reviewer-assignments' }"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
        >
          <ClipboardCheck :size="15" aria-hidden="true" />
          <span>Tất cả nhiệm vụ</span>
        </RouterLink>
      </div>
    </header>

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />

    <div v-if="loading" class="space-y-5">
      <UiSkeleton variant="rect" height="96px" rounded="16px" />
      <div class="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div class="lg:col-span-8"><UiSkeleton variant="rect" height="280px" rounded="16px" /></div>
        <div class="lg:col-span-4"><UiSkeleton variant="rect" height="280px" rounded="16px" /></div>
      </div>
    </div>

    <!-- Unverified / Onboarding Gate -->
    <template v-else-if="!isVerified || needsPasswordChange">
      <UiAlert
        variant="warning"
        title="Hồ sơ chuyên gia chưa sẵn sàng nhận nhiệm vụ"
        :message="
          needsPasswordChange
            ? 'Bạn cần đổi mật khẩu tạm và hoàn thiện hồ sơ chuyên môn trước khi gửi Quản trị viên xác minh.'
            : 'Hồ sơ chuyên môn của bạn chưa được xác minh. Hệ thống chỉ phân công kiểm duyệt sau khi Quản trị viên xác minh hồ sơ.'
        "
      />
      <div class="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border bg-surface p-6">
        <div class="space-y-1">
          <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
            <UserCheck :size="18" class="shrink-0" aria-hidden="true" />
            Hoàn thiện hồ sơ &amp; chuyên môn
          </h2>
          <p class="text-sm text-slate-600">
            Cập nhật thông tin kinh nghiệm, chọn chuyên môn chính/phụ và gửi hồ sơ chờ Quản trị viên xác minh.
          </p>
        </div>
        <RouterLink
          :to="{ name: 'reviewer-profile' }"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-2"
        >
          <UserCheck :size="15" aria-hidden="true" />
          <span>Đi tới hồ sơ chuyên gia</span>
        </RouterLink>
      </div>
    </template>

    <!-- Verified Expert Studio -->
    <template v-else>
      <UiAlert
        v-if="activePause"
        variant="info"
        title="Bạn đang trong khoảng thời gian tạm ngừng nhận nhiệm vụ mới"
        :message="`Hiệu lực đến ${formatDateTimeVi(activePause.ngayKetThuc)}. Các nhiệm vụ đã được giao trước đó vẫn cần hoàn thành đúng hạn.`"
      />

      <!-- Unified 4-Cell Academic Status Ledger -->
      <section aria-label="Tổng quan tải kiểm duyệt" class="overflow-hidden rounded-2xl border border-border bg-surface">
        <div class="grid grid-cols-2 divide-y divide-border/70 sm:grid-cols-4 sm:divide-x sm:divide-y-0">
          <div class="p-5">
            <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
              <span class="size-2 rounded-full bg-amber" aria-hidden="true"></span>
              Chờ tiếp nhận
            </span>
            <p class="mt-2.5 text-2xl font-bold text-navy tabular-nums">{{ counts.assigned }}</p>
            <p class="mt-1 text-xs text-slate-500">Cần phản hồi trước thời hạn</p>
          </div>

          <div class="p-5">
            <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
              <span class="size-2 rounded-full bg-teal" aria-hidden="true"></span>
              Đang thẩm định
            </span>
            <p class="mt-2.5 text-2xl font-bold text-navy tabular-nums">{{ counts.accepted + counts.inProgress }}</p>
            <p class="mt-1 text-xs text-slate-500">Đang trong quá trình kiểm duyệt</p>
          </div>

          <div class="p-5">
            <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
              <span class="size-2 rounded-full bg-navy" aria-hidden="true"></span>
              Đã hoàn thành
            </span>
            <p class="mt-2.5 text-2xl font-bold text-navy tabular-nums">{{ counts.completed }}</p>
            <p class="mt-1 text-xs text-slate-500">Nhiệm vụ đã gửi quyết định</p>
          </div>

          <div class="p-5">
            <span class="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
              <span class="size-2 rounded-full" :class="counts.overdue > 0 ? 'bg-danger' : 'bg-emerald-500'" aria-hidden="true"></span>
              Quá hạn kiểm duyệt
            </span>
            <p class="mt-2.5 text-2xl font-bold tabular-nums" :class="counts.overdue > 0 ? 'text-danger' : 'text-navy'">
              {{ counts.overdue }}
            </p>
            <p class="mt-1 text-xs text-slate-500">
              {{ counts.overdue > 0 ? 'Cần ưu tiên xử lý ngay' : 'Đúng tiến độ kiểm duyệt' }}
            </p>
          </div>
        </div>
      </section>

      <!-- Asymmetric 12-Col Studio Split: Task Inbox (8) + Workload & Accountability Rail (4) -->
      <div class="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <!-- Left 8 cols: Priority Task Inbox -->
        <section class="overflow-hidden rounded-2xl border border-border bg-surface lg:col-span-8">
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-teal/5 px-6 py-4">
            <div>
              <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
                <ClipboardCheck :size="18" class="shrink-0" aria-hidden="true" />
                Hộp thư nhiệm vụ cần xử lý
              </h2>
              <p class="mt-0.5 text-xs text-slate-500">Nhiệm vụ đang mở được sắp xếp theo mức độ ưu tiên và thời hạn.</p>
            </div>
            <RouterLink :to="{ name: 'reviewer-assignments' }" class="text-xs font-semibold text-teal hover:text-teal-dark">
              Xem tất cả
            </RouterLink>
          </div>

          <div v-if="urgentTasks.length" class="divide-y divide-border/70">
            <RouterLink
              v-for="task in urgentTasks"
              :key="task.maPhanCong"
              :to="{ name: 'reviewer-assignment-detail', params: { assignmentId: task.maPhanCong } }"
              class="group flex flex-col gap-3 px-6 py-4 transition-colors hover:bg-subtle/50 sm:flex-row sm:items-center sm:justify-between"
            >
              <div class="flex min-w-0 items-start gap-3.5">
                <span class="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-canvas text-navy group-hover:border-teal/40 group-hover:text-teal">
                  <component :is="task.loaiDoiTuong === 'COURSE' ? BookOpen : FileText" :size="16" aria-hidden="true" />
                </span>
                <div class="min-w-0 space-y-1">
                  <div class="flex flex-wrap items-center gap-2">
                    <span class="rounded bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy">
                      {{ task.loaiDoiTuong === 'COURSE' ? 'Khóa học' : 'Tài liệu độc lập' }}
                    </span>
                    <UiStatusBadge :tone="statusTone(task.trangThai)" :label="statusLabel(task.trangThai)" />
                    <span v-if="task.isOverdueReview" class="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-danger">
                      <AlertTriangle :size="11" aria-hidden="true" /> Quá hạn
                    </span>
                  </div>
                  <p class="truncate text-[14px] font-semibold text-navy group-hover:text-teal">
                    {{ task.tieuDeDoiTuong || (task.loaiDoiTuong === 'COURSE' ? 'Khóa học cần kiểm duyệt' : 'Tài liệu cần kiểm duyệt') }}
                  </p>
                  <p class="flex flex-wrap items-center gap-x-2.5 text-xs text-slate-500 tabular-nums">
                    <span class="inline-flex items-center gap-1">
                      <Clock :size="12" aria-hidden="true" />
                      {{ task.trangThai === 'ASSIGNED'
                        ? `Hạn tiếp nhận: ${formatRemainingTime(task.hanTiepNhan)}`
                        : `Hạn kiểm duyệt: ${formatRemainingTime(task.hanKiemDuyet)}` }}
                    </span>
                  </p>
                </div>
              </div>

              <span class="inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy transition-colors group-hover:border-teal group-hover:text-teal shrink-0 self-start sm:self-center">
                <span>{{ task.trangThai === 'ASSIGNED' ? 'Xem & Tiếp nhận' : 'Mở phòng duyệt' }}</span>
                <ArrowRight :size="13" aria-hidden="true" />
              </span>
            </RouterLink>
          </div>

          <div v-else class="p-8">
            <UiEmptyState
              title="Hiện chưa có nhiệm vụ kiểm duyệt đang mở"
              description="Khi hệ thống tự động phân công khóa học hoặc tài liệu mới phù hợp chuyên môn của bạn, nhiệm vụ sẽ hiển thị tại đây."
            />
          </div>
        </section>

        <!-- Right 4 cols: Workload, Accountability & Availability Rail -->
        <div class="space-y-5 lg:col-span-4">
          <!-- Workload Meter -->
          <section class="rounded-2xl border border-border bg-surface p-5 space-y-3">
            <div class="-mx-5 -mt-5 flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-border bg-teal/5 px-5 py-3.5">
              <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
                <Clock :size="18" class="shrink-0" aria-hidden="true" />
                Tải công việc hiện tại
              </h2>
              <span class="text-xs font-semibold text-navy tabular-nums">{{ counts.activeLoad }} / {{ maxLoad }}</span>
            </div>
            <div class="h-2 w-full overflow-hidden rounded-full bg-subtle">
              <div
                class="h-full rounded-full transition-[width] duration-300"
                :class="loadPercent >= 80 ? 'bg-amber' : 'bg-teal'"
                :style="{ width: `${loadPercent}%` }"
              ></div>
            </div>
            <p class="text-xs text-slate-500">
              Hệ thống cân bằng tải tự động dựa trên chuyên môn chính/phụ và số nhiệm vụ đang mở.
            </p>
          </section>

          <!-- Accountability Standing -->
          <section class="rounded-2xl border border-border bg-surface p-5 space-y-3">
            <div class="-mx-5 -mt-5 flex flex-wrap items-center justify-between gap-2 rounded-t-2xl border-b border-border bg-teal/5 px-5 py-3.5">
              <h2 class="flex items-center gap-2.5 text-base font-bold leading-snug text-teal-dark">
                <ShieldAlert :size="18" class="shrink-0" aria-hidden="true" />
                Trách nhiệm & Kỷ luật
              </h2>
              <UiStatusBadge :tone="disciplineInfo.tone" :label="disciplineInfo.label" />
            </div>
            <p class="text-xs text-slate-600 tabular-nums">
              Vi phạm trong 168 giờ gần nhất:
              <strong class="text-navy">
                {{ accountability ? `${accountability.confirmedViolationsInWindow}/${accountability.lockThreshold}` : '0/4' }}
              </strong>
            </p>
            <RouterLink :to="{ name: 'reviewer-accountability' }" class="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:text-teal-dark">
              <span>Xem lịch sử trách nhiệm</span>
              <ArrowRight :size="13" aria-hidden="true" />
            </RouterLink>
          </section>

          <section class="rounded-2xl border border-border bg-surface overflow-hidden">
            <RouterLink :to="{ name: 'reviewer-notifications' }" class="flex items-center justify-between px-5 py-3.5 text-xs hover:bg-subtle/60">
              <span class="inline-flex items-center gap-2 font-semibold text-teal-dark">
                <Bell :size="15" aria-hidden="true" />
                Thông báo chưa đọc
              </span>
              <span class="rounded-full bg-subtle px-2 py-0.5 font-bold text-navy tabular-nums">{{ unreadCount }}</span>
            </RouterLink>
          </section>
        </div>
      </div>
    </template>
  </section>
</template>
