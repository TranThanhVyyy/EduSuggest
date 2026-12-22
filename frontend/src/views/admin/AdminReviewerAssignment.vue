<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Eye,
  RefreshCw,
  Search,
  Users,
  X,
  XCircle,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import api from '@/service/api'
import {
  cancelAdminAssignment,
  extractApiError,
  fetchAdminAssignmentDetail,
  fetchAdminAssignments,
  fetchAdminCourses,
  fetchAdminTargetCandidates,
  fetchAdminWorkload,
  formatDateTimeVi,
  formatEligibilityReason,
  formatEligibilityReasons,
  manualAssignExpert,
} from '@/service/adminPhase3ApiService'
import { scrollPageToTop } from '@/utils/scroll'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const error = ref('')
const feedback = ref('')
const rows = ref([])
const workload = ref([])

const statusFilter = ref('')
const targetTypeFilter = ref('')
const expertFilter = ref('')
const expertMenuOpen = ref(false)
const expertSearch = ref('')
const expertPickerRef = ref(null)
const searchQuery = ref('')
const limit = 20
const offset = ref(0)

const contentTypeLabels = { COURSE: 'Khóa học', MATERIAL: 'Tài liệu' }
const expertProfileLabels = {
  VERIFIED: 'Đã xác minh',
  PENDING_VERIFICATION: 'Chờ xác minh',
  DRAFT: 'Bản nháp',
  REJECTED: 'Cần cập nhật',
}

// Detail modal
const detailOpen = ref(false)
const detailItem = ref(null)
const detailLoading = ref(false)

// Cancel modal
const cancelOpen = ref(false)
const cancelTarget = ref(null)
const cancelReason = ref('')
const cancelRequeue = ref(true)
const cancelBusy = ref(false)
const cancelError = ref('')

// Manual Exception Assignment modal (GĐ3.7)
const manualOpen = ref(false)
const manualTargetType = ref('MATERIAL')
const manualTargetId = ref('')
const manualExpertId = ref('')
const manualReason = ref('')
const manualBusy = ref(false)
const manualError = ref('')
const manualTargetsLoading = ref(false)
const manualPendingCourses = ref([])
const manualPendingMaterials = ref([])
const manualCandidatesLoading = ref(false)
const manualCandidatesData = ref(null)
const manualCandidatesError = ref('')

const manualTargetOptions = computed(() =>
  manualTargetType.value === 'COURSE' ? manualPendingCourses.value : manualPendingMaterials.value,
)

const manualEligibleCandidates = computed(() => manualCandidatesData.value?.eligibleCandidates || [])

async function loadManualTargets() {
  manualTargetsLoading.value = true
  try {
    const [coursesRes, materialsRes] = await Promise.allSettled([
      fetchAdminCourses(),
      api.get('/admin/materials', { params: { status: 'PENDING', page: 1, page_size: 100 } }),
    ])
    if (coursesRes.status === 'fulfilled' && Array.isArray(coursesRes.value)) {
      manualPendingCourses.value = coursesRes.value
        .filter((c) => c.trangThaiDuyet === 'PENDING')
        .map((c) => ({
          id: Number(c.maKhoaHoc),
          title: c.tieuDe || 'Khóa học chờ duyệt',
          category: c.tenDanhMuc || 'Chưa phân loại',
          provider: c.tenNhaCungCap || '',
        }))
    } else {
      manualPendingCourses.value = []
    }

    if (materialsRes.status === 'fulfilled') {
      const raw = materialsRes.value?.data
      const list = Array.isArray(raw) ? raw : (raw?.items || [])
      manualPendingMaterials.value = list
        .filter((m) => m.trangThaiDuyet === 'PENDING')
        .map((m) => ({
          id: Number(m.maTaiLieu),
          title: m.tieuDe || 'Tài liệu chờ duyệt',
          category: m.tenDanhMuc || 'Chưa phân loại',
          provider: m.tenNhaCungCap || '',
        }))
    } else {
      manualPendingMaterials.value = []
    }

    // Default to whichever tab actually has pending items
    if (manualPendingCourses.value.length > 0 && manualPendingMaterials.value.length === 0) {
      manualTargetType.value = 'COURSE'
    } else if (manualPendingMaterials.value.length > 0 && manualPendingCourses.value.length === 0) {
      manualTargetType.value = 'MATERIAL'
    }
  } finally {
    manualTargetsLoading.value = false
  }
}

async function loadManualCandidates() {
  manualExpertId.value = ''
  manualCandidatesData.value = null
  manualCandidatesError.value = ''
  if (!manualTargetId.value) return
  manualCandidatesLoading.value = true
  try {
    manualCandidatesData.value = await fetchAdminTargetCandidates(
      manualTargetType.value,
      Number(manualTargetId.value),
    )
    const eligible = manualCandidatesData.value?.eligibleCandidates || []
    if (eligible.length === 1) {
      manualExpertId.value = String(eligible[0].maChuyenGia)
    }
  } catch (err) {
    manualCandidatesError.value = extractApiError(err, 'Không thể kiểm tra danh sách chuyên gia phù hợp.')
  } finally {
    manualCandidatesLoading.value = false
  }
}

async function openManualModal(preset = null) {
  manualTargetType.value = preset?.targetType === 'COURSE' ? 'COURSE' : 'MATERIAL'
  manualTargetId.value = ''
  manualExpertId.value = ''
  manualReason.value = ''
  manualError.value = ''
  manualCandidatesData.value = null
  manualCandidatesError.value = ''
  manualOpen.value = true
  await loadManualTargets()
  if (preset?.targetType) {
    manualTargetType.value = preset.targetType === 'COURSE' ? 'COURSE' : 'MATERIAL'
    await nextTick()
  }
  if (preset?.targetId) {
    manualTargetId.value = String(preset.targetId)
  }
}

function closeManualModal() {
  manualOpen.value = false
  if (route.query.manualType || route.query.manualTargetId) {
    router.replace({ name: 'admin-assign-reviewer' })
  }
}

watch(manualTargetType, () => {
  manualTargetId.value = ''
  manualExpertId.value = ''
  manualCandidatesData.value = null
  manualCandidatesError.value = ''
})

watch(manualTargetId, () => {
  loadManualCandidates()
})

async function submitManualAssign() {
  if (!manualTargetId.value || !manualExpertId.value) {
    manualError.value = 'Vui lòng chọn nội dung cần kiểm duyệt và chuyên gia đủ điều kiện.'
    return
  }
  if (manualReason.value.trim().length < 5) {
    manualError.value = 'Bắt buộc nhập lý do phân công thủ công (tối thiểu 5 ký tự).'
    return
  }
  manualBusy.value = true
  manualError.value = ''
  try {
    await manualAssignExpert({
      loaiDoiTuong: manualTargetType.value,
      maDoiTuong: Number(manualTargetId.value),
      maChuyenGia: Number(manualExpertId.value),
      lyDoPhanCong: manualReason.value.trim(),
    })
    closeManualModal()
    feedback.value = 'Đã hủy lệnh phân công tự động và phân công thủ công thành công.'
    await loadData()
  } catch (err) {
    manualError.value = extractApiError(err, 'Không thể phân công thủ công.')
  } finally {
    manualBusy.value = false
  }
}

const STATUS_META = {
  ASSIGNED: { label: 'Chờ tiếp nhận', tone: 'warning' },
  ACCEPTED: { label: 'Đang kiểm duyệt', tone: 'teal' },
  IN_PROGRESS: { label: 'Đang kiểm duyệt', tone: 'teal' },
  COMPLETED: { label: 'Hoàn thành', tone: 'success' },
  DECLINED: { label: 'Từ chối', tone: 'danger' },
  EXPIRED: { label: 'Hết hạn tiếp nhận', tone: 'danger' },
  CANCELLED: { label: 'Đã thu hồi', tone: 'neutral' },
}

const FILTER_STATUS_OPTIONS = [
  ['ASSIGNED', STATUS_META.ASSIGNED],
  ['IN_PROGRESS', STATUS_META.IN_PROGRESS],
  ['COMPLETED', STATUS_META.COMPLETED],
  ['DECLINED', STATUS_META.DECLINED],
  ['EXPIRED', STATUS_META.EXPIRED],
  ['CANCELLED', STATUS_META.CANCELLED],
]

const ADMIN_ASSIGNMENT_PRIORITY = {
  ASSIGNED: 0,
  IN_PROGRESS: 1,
  ACCEPTED: 2,
  EXPIRED: 3,
  DECLINED: 4,
  COMPLETED: 5,
  CANCELLED: 6,
}

const filteredRows = computed(() => {
  const q = searchQuery.value.trim().toLocaleLowerCase('vi')
  const base = !q
    ? rows.value
    : rows.value.filter((item) => {
        const hay = [
          String(item.maPhanCong),
          item.tieuDeDoiTuong || '',
          item.tenChuyenGia || '',
          item.tenDanhMuc || '',
          item.loaiDoiTuong || '',
        ]
          .join(' ')
          .toLocaleLowerCase('vi')
        return hay.includes(q)
      })
  return base.slice().sort((a, b) => {
    const oa = a.isOverdueReview ? 0 : 1
    const ob = b.isOverdueReview ? 0 : 1
    if (oa !== ob) return oa - ob
    const pa = ADMIN_ASSIGNMENT_PRIORITY[a.trangThai] ?? 9
    const pb = ADMIN_ASSIGNMENT_PRIORITY[b.trangThai] ?? 9
    if (pa !== pb) return pa - pb
    return Number(b.maPhanCong || 0) - Number(a.maPhanCong || 0)
  })
})

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [list, wl] = await Promise.all([
      fetchAdminAssignments({
        status: statusFilter.value,
        targetType: targetTypeFilter.value,
        expertId: expertFilter.value ? Number(expertFilter.value) : null,
        limit,
        offset: offset.value,
      }),
      fetchAdminWorkload(),
    ])
    rows.value = Array.isArray(list) ? list : []
    workload.value = Array.isArray(wl) ? wl : []
  } catch (err) {
    error.value = extractApiError(err, 'Không thể tải danh sách phân công kiểm duyệt.')
  } finally {
    loading.value = false
  }
}

async function openDetail(item) {
  detailOpen.value = true
  detailItem.value = item
  detailLoading.value = true
  try {
    detailItem.value = await fetchAdminAssignmentDetail(item.maPhanCong)
  } catch {
    // keep summary item if detail fails
  } finally {
    detailLoading.value = false
  }
}

function openCancel(item) {
  cancelTarget.value = item
  cancelReason.value = ''
  cancelRequeue.value = true
  cancelError.value = ''
  cancelOpen.value = true
}

async function submitCancel() {
  if (!cancelTarget.value) return
  if (cancelReason.value.trim().length < 5) {
    cancelError.value = 'Vui lòng nhập lý do thu hồi tối thiểu 5 ký tự.'
    return
  }
  cancelBusy.value = true
  cancelError.value = ''
  try {
    await cancelAdminAssignment(cancelTarget.value.maPhanCong, {
      lyDoHuy: cancelReason.value.trim(),
      requeue: cancelRequeue.value,
    })
    cancelOpen.value = false
    feedback.value = `Đã thu hồi phân công #${cancelTarget.value.maPhanCong}${cancelRequeue.value ? ' và đưa lại vào hàng đợi phân công.' : '.'}`
    await loadData()
  } catch (err) {
    cancelError.value = extractApiError(err, 'Không thể thu hồi phân công.')
  } finally {
    cancelBusy.value = false
  }
}

function canCancel(item) {
  return ['ASSIGNED', 'ACCEPTED', 'IN_PROGRESS'].includes(item.trangThai)
}

const sortedWorkload = computed(() =>
  [...workload.value].sort((a, b) => {
    const activeDiff = Number(b.activeAssignments || 0) - Number(a.activeAssignments || 0)
    if (activeDiff !== 0) return activeDiff
    const verifiedA = a.trangThaiHoSo === 'VERIFIED' ? 0 : 1
    const verifiedB = b.trangThaiHoSo === 'VERIFIED' ? 0 : 1
    if (verifiedA !== verifiedB) return verifiedA - verifiedB
    return String(a.hoTen || '').localeCompare(String(b.hoTen || ''), 'vi')
  }),
)

const filteredExperts = computed(() => {
  const q = expertSearch.value.trim().toLowerCase()
  if (!q) return sortedWorkload.value
  return sortedWorkload.value.filter((w) => String(w.hoTen || '').toLowerCase().includes(q))
})

const selectedExpert = computed(() =>
  workload.value.find((w) => String(w.maChuyenGia) === String(expertFilter.value)) || null,
)

function getExpertInitials(name) {
  const parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return 'CG'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function selectExpert(idValue) {
  expertFilter.value = idValue
  expertMenuOpen.value = false
  expertSearch.value = ''
}

function handleExpertPickerOutside(event) {
  if (expertMenuOpen.value && expertPickerRef.value && !expertPickerRef.value.contains(event.target)) {
    expertMenuOpen.value = false
  }
}

function handleExpertPickerKeydown(event) {
  if (event.key === 'Escape' && expertMenuOpen.value) {
    expertMenuOpen.value = false
  }
}

watch([statusFilter, targetTypeFilter, expertFilter], () => {
  offset.value = 0
  loadData()
})

onMounted(() => {
  loadData()
  if (route.query.manualType && route.query.manualTargetId) {
    openManualModal({
      targetType: String(route.query.manualType),
      targetId: String(route.query.manualTargetId),
    })
  }
  document.addEventListener('pointerdown', handleExpertPickerOutside)
  document.addEventListener('keydown', handleExpertPickerKeydown)
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handleExpertPickerOutside)
  document.removeEventListener('keydown', handleExpertPickerKeydown)
})
</script>

<template>
  <section class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
      <div>
        <p class="text-xs font-semibold uppercase tracking-wider text-teal">Kiểm duyệt tự động</p>
        <h1 class="mt-1 text-2xl font-bold tracking-tight text-navy">Quản lý phân công kiểm duyệt</h1>
        <p class="mt-1 text-sm text-muted">
          Giám sát phân công tự động và thủ công theo phân tầng chuyên môn, cân tải xoay vòng và hạn xử lý của từng chuyên gia.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="rounded-lg border border-teal/40 bg-teal/5 px-3 py-2 text-xs font-semibold text-teal-dark hover:bg-teal/10"
          @click="openManualModal"
        >
          Phân công thủ công (ngoại lệ)
        </button>
        <RouterLink
          :to="{ name: 'admin-review-monitor' }"
          class="rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-navy hover:bg-subtle"
        >
          Mở hàng đợi phân công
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

    <UiAlert
      variant="info"
      title="Phân công tự động là quy trình chính"
      message="Hệ thống tự phân công theo chuyên môn và số nhiệm vụ đang xử lý. Khi phân công thủ công, chuyên gia vẫn phải được xác minh, phù hợp chuyên môn, còn khả năng nhận việc, không tạm ngừng và không có xung đột lợi ích."
    />

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />
    <UiAlert v-if="feedback" variant="success" :message="feedback" dismissible @dismiss="feedback = ''" />

    <!-- Filters -->
    <div class="grid grid-cols-1 gap-3 rounded-xl border border-border bg-surface p-4 sm:grid-cols-2 lg:grid-cols-4">
      <label class="relative block">
        <span class="sr-only">Tìm kiếm phân công</span>
        <Search :size="15" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
        <input
          v-model="searchQuery"
          type="search"
          placeholder="Tìm theo tiêu đề, danh mục, chuyên gia..."
          class="w-full rounded-lg border border-border bg-canvas py-2 pl-9 pr-3 text-xs text-ink focus:border-teal focus:outline-none"
        />
      </label>

      <select
        v-model="statusFilter"
        aria-label="Lọc theo trạng thái phân công"
        class="rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-ink focus:border-teal focus:outline-none"
      >
        <option value="">Tất cả trạng thái</option>
        <option v-for="[key, meta] in FILTER_STATUS_OPTIONS" :key="key" :value="key">{{ meta.label }}</option>
      </select>

      <select
        v-model="targetTypeFilter"
        aria-label="Lọc theo loại nội dung"
        class="rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-ink focus:border-teal focus:outline-none"
      >
        <option value="">Tất cả loại nội dung</option>
        <option value="COURSE">Khóa học</option>
        <option value="MATERIAL">Tài liệu</option>
      </select>

      <div ref="expertPickerRef" class="relative">
        <button
          type="button"
          class="flex w-full items-center justify-between gap-2 rounded-lg border border-border bg-canvas px-3 py-2 text-left text-xs text-ink transition-colors hover:border-slate-300 focus:border-teal focus:outline-none"
          :aria-expanded="expertMenuOpen"
          aria-haspopup="listbox"
          aria-label="Lọc theo chuyên gia"
          @click="expertMenuOpen = !expertMenuOpen"
        >
          <span class="flex min-w-0 items-center gap-2">
            <Users :size="14" class="shrink-0 text-slate-400" aria-hidden="true" />
            <span class="truncate font-medium" :class="selectedExpert ? 'text-navy' : 'text-ink'">
              {{ selectedExpert ? selectedExpert.hoTen : 'Tất cả chuyên gia' }}
            </span>
            <span
              v-if="selectedExpert"
              class="shrink-0 rounded-full px-1.5 py-0.5 text-[10px] font-bold tabular-nums"
              :class="Number(selectedExpert.activeAssignments || 0) > 0 ? 'bg-teal/15 text-teal-dark' : 'bg-subtle text-muted'"
            >
              {{ selectedExpert.activeAssignments }}/{{ selectedExpert.maxAssignments }}
            </span>
          </span>
          <ChevronDown
            :size="14"
            class="shrink-0 text-slate-400 transition-transform duration-150"
            :class="expertMenuOpen ? 'rotate-180' : ''"
            aria-hidden="true"
          />
        </button>

        <Transition name="es-popover">
          <div
            v-if="expertMenuOpen"
            class="absolute right-0 top-full z-40 mt-1.5 w-full min-w-[280px] origin-top rounded-xl border border-border bg-surface shadow-xl"
            role="listbox"
            aria-label="Danh sách chuyên gia"
          >
            <div class="border-b border-border/80 p-2.5">
              <div class="relative">
                <Search :size="13" class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
                <input
                  v-model="expertSearch"
                  type="search"
                  placeholder="Tìm tên chuyên gia..."
                  class="w-full rounded-lg border border-border bg-canvas py-1.5 pl-8 pr-2.5 text-xs text-ink focus:border-teal focus:outline-none"
                />
              </div>
            </div>

            <div class="max-h-64 overflow-y-auto p-1.5 space-y-0.5">
              <button
                type="button"
                class="flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition-colors"
                :class="!expertFilter ? 'bg-teal/10 font-semibold text-teal-dark' : 'text-navy hover:bg-subtle'"
                @click="selectExpert('')"
              >
                <span>Tất cả chuyên gia ({{ workload.length }})</span>
                <Check v-if="!expertFilter" :size="14" class="shrink-0 text-teal" aria-hidden="true" />
              </button>

              <p
                v-if="filteredExperts.length === 0"
                class="px-2.5 py-4 text-center text-xs text-muted"
              >
                Không tìm thấy chuyên gia phù hợp.
              </p>

              <button
                v-for="w in filteredExperts"
                :key="w.maChuyenGia"
                type="button"
                class="flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs transition-colors"
                :class="String(expertFilter) === String(w.maChuyenGia) ? 'bg-teal/10 text-teal-dark' : 'text-navy hover:bg-subtle'"
                @click="selectExpert(String(w.maChuyenGia))"
              >
                <span class="flex min-w-0 items-center gap-2">
                  <span
                    class="flex size-6 shrink-0 items-center justify-center rounded-full text-[10px] font-bold"
                    :class="Number(w.activeAssignments || 0) > 0 ? 'bg-navy text-white' : 'bg-subtle text-slate-600'"
                    aria-hidden="true"
                  >
                    {{ getExpertInitials(w.hoTen) }}
                  </span>
                  <span class="truncate font-medium">{{ w.hoTen || 'Chuyên gia kiểm duyệt' }}</span>
                </span>

                <span class="flex shrink-0 items-center gap-1.5">
                  <span
                    class="rounded-full px-2 py-0.5 text-[10px] font-semibold tabular-nums"
                    :class="
                      Number(w.activeAssignments || 0) >= Number(w.maxAssignments || 5)
                        ? 'bg-amber/15 text-amber-dark'
                        : Number(w.activeAssignments || 0) > 0
                          ? 'bg-teal/15 text-teal-dark'
                          : 'bg-subtle text-muted'
                    "
                  >
                    {{ w.activeAssignments }}/{{ w.maxAssignments }}
                  </span>
                  <Check
                    v-if="String(expertFilter) === String(w.maChuyenGia)"
                    :size="14"
                    class="text-teal"
                    aria-hidden="true"
                  />
                </span>
              </button>
            </div>
          </div>
        </Transition>
      </div>
    </div>

    <!-- Assignments Table -->
    <UiSkeleton v-if="loading" variant="table" :lines="6" />

    <UiEmptyState
      v-else-if="filteredRows.length === 0"
      title="Chưa có bản ghi phân công phù hợp"
      description="Thay đổi bộ lọc hoặc kiểm tra hàng đợi phân công để xem các nội dung đang chờ xử lý."
    />

    <div v-else class="overflow-x-auto rounded-xl border border-border bg-surface">
      <table class="min-w-full divide-y divide-border text-left text-xs">
        <thead class="bg-subtle/70 text-[11px] font-semibold uppercase tracking-wider text-muted">
          <tr>
            <th class="px-4 py-3">Nội dung</th>
            <th class="px-4 py-3">Chuyên gia</th>
            <th class="px-4 py-3">Phương thức</th>
            <th class="px-4 py-3">Thời hạn / Hoàn thành</th>
            <th class="px-4 py-3">Trạng thái</th>
            <th class="px-4 py-3 text-right">Thao tác</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-border/70">
          <tr v-for="item in filteredRows" :key="item.maPhanCong" class="hover:bg-subtle/40">
            <td class="px-4 py-3">
              <div class="flex items-center gap-1.5">
                <span class="rounded bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy">
                  {{ contentTypeLabels[item.loaiDoiTuong] || 'Nội dung' }}
                </span>
              </div>
              <p class="mt-1 max-w-xs truncate font-semibold text-navy">
                {{ item.tieuDeDoiTuong || 'Nội dung kiểm duyệt' }}
              </p>
              <p class="text-[11px] text-muted">{{ item.tenDanhMuc || 'Chưa phân loại' }}</p>
            </td>

            <td class="px-4 py-3">
              <p class="font-semibold text-navy">{{ item.tenChuyenGia || 'Chuyên gia kiểm duyệt' }}</p>
            </td>

            <td class="px-4 py-3">
              <span class="inline-block whitespace-nowrap rounded border border-border px-2 py-0.5 text-[11px] font-semibold text-navy">
                {{ item.phuongThucPhanCong === 'MANUAL' ? 'Thủ công' : 'Tự động' }}
              </span>
            </td>

            <td class="px-4 py-3 tabular-nums">
              <template v-if="item.trangThai === 'COMPLETED'">
                <p class="text-muted">Giao lúc: {{ formatDateTimeVi(item.ngayPhanCong) }}</p>
                <p class="font-medium text-teal-dark">Hoàn thành: {{ formatDateTimeVi(item.ngayHoanThanh) }}</p>
              </template>
              <template v-else>
                <p class="text-ink">Hạn nhận: {{ formatDateTimeVi(item.hanTiepNhan) }}</p>
                <p class="text-muted">Hạn duyệt: {{ formatDateTimeVi(item.hanKiemDuyet) }}</p>
                <p v-if="item.isOverdueReview" class="mt-0.5 inline-flex items-center gap-1 font-semibold text-danger">
                  <AlertTriangle :size="12" aria-hidden="true" />
                  <span>Quá hạn kiểm duyệt</span>
                </p>
              </template>
            </td>

            <td class="px-4 py-3">
              <UiStatusBadge
                :tone="STATUS_META[item.trangThai]?.tone || 'neutral'"
                :label="STATUS_META[item.trangThai]?.label || item.trangThai"
              />
            </td>

            <td class="px-4 py-3 text-right">
              <div class="inline-flex items-center gap-1.5">
                <button
                  type="button"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-border bg-surface px-2.5 py-1.5 text-xs font-semibold text-navy hover:bg-subtle"
                  @click="openDetail(item)"
                >
                  <Eye :size="13" aria-hidden="true" />
                  <span>Chi tiết</span>
                </button>
                <button
                  v-if="canCancel(item)"
                  type="button"
                  class="inline-flex items-center gap-1 whitespace-nowrap rounded-lg border border-danger/30 bg-danger/5 px-2.5 py-1.5 text-xs font-semibold text-danger hover:bg-danger/10"
                  @click="openCancel(item)"
                >
                  <XCircle :size="13" aria-hidden="true" />
                  <span>Thu hồi</span>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination -->
    <div class="flex items-center justify-between">
      <p class="text-xs text-muted tabular-nums">
        Hiển thị {{ filteredRows.length }} bản ghi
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
          :disabled="rows.length < limit"
          @click="offset += limit; loadData(); scrollPageToTop()"
        >
          <span>Trang sau</span>
          <ChevronRight :size="14" aria-hidden="true" />
        </button>
      </div>
    </div>

    <!-- Detail Modal -->
    <div v-if="detailOpen && detailItem" class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-[2px]">
      <div class="w-full max-w-2xl rounded-2xl border border-border bg-surface p-6 shadow-2xl" role="dialog" aria-modal="true" aria-label="Chi tiết phân công">
        <div class="flex items-start justify-between gap-3 border-b border-border pb-3">
          <div>
            <p class="text-xs font-semibold uppercase tracking-wider text-teal">Chi tiết phân công</p>
            <h2 class="mt-0.5 text-lg font-bold text-navy">{{ detailItem.tieuDeDoiTuong || (contentTypeLabels[detailItem.loaiDoiTuong] || 'Nội dung kiểm duyệt') }}</h2>
          </div>
          <button type="button" class="rounded-lg p-1.5 text-muted hover:bg-subtle" aria-label="Đóng" @click="detailOpen = false">
            <X :size="18" aria-hidden="true" />
          </button>
        </div>

        <div v-if="detailLoading" class="py-6">
          <UiSkeleton variant="text" :lines="4" />
        </div>
        <div v-else class="mt-4 space-y-4 text-xs">
          <div class="grid grid-cols-2 gap-3 rounded-lg bg-subtle/60 p-3.5 sm:grid-cols-3">
            <div><span class="text-muted">Chuyên gia:</span><p class="font-semibold text-navy">{{ detailItem.tenChuyenGia || 'Chuyên gia kiểm duyệt' }}</p></div>
            <div><span class="text-muted">Trạng thái:</span><p class="mt-0.5"><UiStatusBadge :tone="STATUS_META[detailItem.trangThai]?.tone || 'neutral'" :label="STATUS_META[detailItem.trangThai]?.label || detailItem.trangThai" /></p></div>
            <div><span class="text-muted">Phương thức:</span><p class="font-semibold text-navy">{{ detailItem.phuongThucPhanCong === 'MANUAL' ? 'Thủ công' : 'Tự động' }}</p></div>
            <div><span class="text-muted">Ngày phân công:</span><p class="font-medium text-ink tabular-nums">{{ formatDateTimeVi(detailItem.ngayPhanCong) }}</p></div>
            <template v-if="detailItem.trangThai === 'COMPLETED'">
              <div><span class="text-muted">Hoàn thành lúc:</span><p class="font-medium text-teal-dark tabular-nums">{{ formatDateTimeVi(detailItem.ngayHoanThanh) }}</p></div>
            </template>
            <template v-else>
              <div><span class="text-muted">Hạn tiếp nhận:</span><p class="font-medium text-ink tabular-nums">{{ formatDateTimeVi(detailItem.hanTiepNhan) }}</p></div>
              <div><span class="text-muted">Hạn kiểm duyệt:</span><p class="font-medium text-ink tabular-nums">{{ formatDateTimeVi(detailItem.hanKiemDuyet) }}</p></div>
            </template>
          </div>

          <div v-if="detailItem.lyDoPhanCong">
            <p class="font-semibold text-navy">Lý do phân công</p>
            <p class="mt-1 rounded-lg border border-border bg-canvas p-3 text-slate-700">{{ detailItem.lyDoPhanCong }}</p>
          </div>

          <div v-if="detailItem.lyDoTuChoi || detailItem.lyDoHuy" class="rounded-lg border border-danger/20 bg-danger/5 p-3 text-danger">
            <p v-if="detailItem.lyDoTuChoi"><strong>Lý do từ chối ({{ detailItem.maLyDoTuChoi }}):</strong> {{ detailItem.lyDoTuChoi }}</p>
            <p v-if="detailItem.lyDoHuy"><strong>Lý do thu hồi:</strong> {{ detailItem.lyDoHuy }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Cancel / Revoke Confirmation Modal -->
    <div v-if="cancelOpen && cancelTarget" class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-[2px]">
      <div class="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-2xl" role="dialog" aria-modal="true" aria-label="Thu hồi nhiệm vụ kiểm duyệt">
        <h2 class="text-base font-bold text-navy">Thu hồi nhiệm vụ kiểm duyệt</h2>
        <p class="mt-1 text-xs leading-relaxed text-muted">
          Bản lưu tạm đánh giá (nếu có) sẽ được bảo toàn. Bắt buộc nhập lý do thu hồi để lưu vết quản trị.
        </p>

        <UiAlert v-if="cancelError" class="mt-3" variant="danger" :message="cancelError" />

        <div class="mt-4 space-y-3">
          <label class="block text-xs font-semibold text-navy">
            Lý do thu hồi <span class="text-danger">*</span>
            <textarea
              v-model="cancelReason"
              rows="3"
              placeholder="Nhập lý do thu hồi tối thiểu 5 ký tự..."
              class="mt-1.5 w-full rounded-lg border border-border bg-canvas p-2.5 text-xs text-ink focus:border-teal focus:outline-none"
            />
          </label>

          <label class="flex items-center gap-2 text-xs text-ink">
            <input v-model="cancelRequeue" type="checkbox" class="size-4 rounded border-border text-teal focus:ring-teal" />
            <span>Đưa nội dung trở lại hàng đợi phân công tự động</span>
          </label>
        </div>

        <div class="mt-5 flex justify-end gap-2">
          <button
            type="button"
            class="rounded-lg border border-border px-3.5 py-2 text-xs font-semibold text-navy hover:bg-subtle"
            :disabled="cancelBusy"
            @click="cancelOpen = false"
          >
            Hủy bỏ
          </button>
          <button
            type="button"
            class="rounded-lg bg-danger px-4 py-2 text-xs font-semibold text-white hover:bg-danger/90 disabled:opacity-50"
            :disabled="cancelBusy"
            @click="submitCancel"
          >
            {{ cancelBusy ? 'Đang xử lý...' : 'Xác nhận thu hồi' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Manual Exception Assignment Modal (GĐ3.7) -->
    <div
      v-if="manualOpen"
      class="fixed inset-0 z-50 flex items-center justify-center bg-navy/40 p-4 backdrop-blur-[2px]"
      @click.self="closeManualModal"
    >
      <div class="w-full max-w-xl rounded-2xl border border-border bg-surface p-6 shadow-2xl" role="dialog" aria-modal="true" aria-label="Phân công thủ công ngoại lệ">
        <div class="flex items-start justify-between gap-3 border-b border-border/80 pb-3.5">
          <div>
            <h2 class="text-base font-bold text-navy">Phân công thủ công (Ngoại lệ)</h2>
            <p class="mt-1 text-xs leading-relaxed text-muted">
              Chọn nội dung chờ kiểm duyệt — hệ thống sẽ tự lọc chuyên gia đủ điều kiện và tự động hủy lệnh phân công tự động đang chờ khi xác nhận.
            </p>
          </div>
          <button
            type="button"
            class="rounded-lg p-1 text-muted hover:bg-subtle hover:text-navy"
            aria-label="Đóng"
            @click="closeManualModal"
          >
            <X :size="16" aria-hidden="true" />
          </button>
        </div>

        <UiAlert v-if="manualError" class="mt-3" variant="danger" :message="manualError" />

        <div class="mt-4 max-h-[68vh] space-y-4 overflow-y-auto pr-1 text-xs">
          <!-- Step 1: Content Type & Pending Content Picker -->
          <div class="space-y-2.5">
            <div class="flex items-center justify-between gap-2">
              <span class="font-semibold text-navy">1. Chọn nội dung cần kiểm duyệt <span class="text-danger">*</span></span>
              <div class="inline-flex rounded-lg border border-border bg-canvas p-0.5">
                <button
                  type="button"
                  class="rounded-md px-2.5 py-1 text-[11px] font-semibold transition-colors"
                  :class="manualTargetType === 'COURSE' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy'"
                  @click="manualTargetType = 'COURSE'"
                >
                  Khóa học ({{ manualPendingCourses.length }})
                </button>
                <button
                  type="button"
                  class="rounded-md px-2.5 py-1 text-[11px] font-semibold transition-colors"
                  :class="manualTargetType === 'MATERIAL' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy'"
                  @click="manualTargetType = 'MATERIAL'"
                >
                  Tài liệu ({{ manualPendingMaterials.length }})
                </button>
              </div>
            </div>

            <div v-if="manualTargetsLoading" class="rounded-lg border border-border bg-canvas px-3 py-2.5 text-muted">
              Đang tải danh sách nội dung chờ kiểm duyệt...
            </div>
            <div
              v-else-if="manualTargetOptions.length === 0"
              class="rounded-lg border border-border bg-subtle/50 px-3 py-3 text-muted"
            >
              Hiện không có {{ manualTargetType === 'COURSE' ? 'khóa học' : 'tài liệu' }} nào đang chờ kiểm duyệt.
            </div>
            <select
              v-else
              v-model="manualTargetId"
              aria-label="Chọn nội dung chờ kiểm duyệt"
              class="w-full rounded-lg border border-border bg-canvas px-3 py-2.5 text-xs text-navy focus:border-teal focus:outline-none"
            >
              <option value="">-- Chọn {{ manualTargetType === 'COURSE' ? 'khóa học' : 'tài liệu' }} chờ duyệt --</option>
              <option v-for="opt in manualTargetOptions" :key="opt.id" :value="String(opt.id)">
                {{ opt.title }} · {{ opt.category }}
              </option>
            </select>
          </div>

          <!-- Step 2: Auto-Filtered Eligible Experts -->
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="font-semibold text-navy">2. Chọn chuyên gia đủ điều kiện <span class="text-danger">*</span></span>
              <span v-if="manualCandidatesData" class="text-[11px] font-semibold text-teal-dark tabular-nums">
                {{ manualCandidatesData.eligibleCount || 0 }} phù hợp
              </span>
            </div>

            <div v-if="!manualTargetId" class="rounded-lg border border-dashed border-border bg-canvas px-3 py-3 text-muted">
              Hãy chọn nội dung ở bước 1 để hệ thống tự kiểm tra chuyên gia phù hợp chuyên môn và còn trống tải.
            </div>

            <UiSkeleton v-else-if="manualCandidatesLoading" variant="text" :lines="3" />

            <UiAlert v-else-if="manualCandidatesError" variant="danger" :message="manualCandidatesError" />

            <template v-else-if="manualCandidatesData">
              <div
                v-if="manualCandidatesData.targetError"
                class="rounded-lg border border-amber/30 bg-amber/10 px-3 py-2.5 text-amber-dark"
              >
                {{ formatEligibilityReason(manualCandidatesData.targetError) }}
              </div>

              <div v-if="manualEligibleCandidates.length > 0" class="max-h-48 space-y-1.5 overflow-y-auto">
                <button
                  v-for="cand in manualEligibleCandidates"
                  :key="cand.maChuyenGia"
                  type="button"
                  class="flex w-full items-center justify-between gap-3 rounded-xl border px-3 py-2.5 text-left transition-colors"
                  :class="
                    String(manualExpertId) === String(cand.maChuyenGia)
                      ? 'border-teal bg-teal/[0.06]'
                      : 'border-border bg-canvas hover:border-slate-300'
                  "
                  @click="manualExpertId = String(cand.maChuyenGia)"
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
                    v-if="String(manualExpertId) === String(cand.maChuyenGia)"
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

              <details v-if="manualCandidatesData.excludedSample?.length" class="rounded-lg border border-border/70 bg-subtle/40 px-3 py-2">
                <summary class="cursor-pointer font-semibold text-slate-600">
                  Xem lý do không đủ điều kiện ({{ manualCandidatesData.excludedCount }})
                </summary>
                <ul class="mt-2 max-h-32 space-y-1 overflow-y-auto text-[11px] text-muted">
                  <li v-for="ex in manualCandidatesData.excludedSample" :key="ex.maChuyenGia">
                    <strong class="text-ink">{{ ex.hoTen }}:</strong> {{ formatEligibilityReasons(ex.reasons) }}
                  </li>
                </ul>
              </details>
            </template>
          </div>

          <!-- Step 3: Reason -->
          <label class="block font-semibold text-navy">
            3. Lý do phân công thủ công <span class="text-danger">*</span>
            <textarea
              v-model="manualReason"
              rows="2"
              placeholder="Ghi rõ lý do ngoại lệ (tối thiểu 5 ký tự)..."
              class="mt-1.5 w-full rounded-lg border border-border bg-canvas p-2.5 text-xs font-normal text-ink focus:border-teal focus:outline-none"
            />
          </label>
        </div>

        <div class="mt-5 flex justify-end gap-2 border-t border-border/70 pt-3.5">
          <button type="button" class="rounded-lg border border-border px-3.5 py-2 text-xs font-semibold text-navy hover:bg-subtle" :disabled="manualBusy" @click="closeManualModal">
            Hủy bỏ
          </button>
          <button
            type="button"
            class="rounded-lg bg-teal px-4 py-2 text-xs font-semibold text-white hover:bg-teal-dark disabled:opacity-50"
            :disabled="manualBusy || !manualTargetId || !manualExpertId"
            @click="submitManualAssign"
          >
            {{ manualBusy ? 'Đang phân công...' : 'Xác nhận phân công' }}
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
