<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { Bell, Check, CheckCheck, ChevronLeft, ChevronRight, RefreshCw } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import {
  extractApiError,
  fetchNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from '@/service/notificationApiService'
import { formatDateTimeVi } from '@/service/adminPhase3ApiService'
import { scrollPageToTop } from '@/utils/scroll'

const props = defineProps({
  role: {
    type: String,
    default: 'ADMIN',
  },
})

const router = useRouter()
const filterTab = ref('all') // 'all' | 'unread' | 'read'
const sourceFilter = ref('')
let loadRequest = 0
const limit = 20
const offset = ref(0)
const total = ref(0)
const unreadCount = ref(0)
const items = ref([])
const loading = ref(false)
const error = ref('')
const feedback = ref('')
const busyId = ref(null)
const busyAll = ref(false)

const currentPage = computed(() => Math.floor(offset.value / limit) + 1)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit)))
const sortedItems = computed(() =>
  [...items.value].sort((a, b) => {
    const readDiff = Number(Boolean(a?.daDoc)) - Number(Boolean(b?.daDoc))
    if (readDiff !== 0) return readDiff
    const timeDiff = new Date(b?.ngayTao || 0).getTime() - new Date(a?.ngayTao || 0).getTime()
    if (timeDiff !== 0) return timeDiff
    return Number(b?.maThongBao || 0) - Number(a?.maThongBao || 0)
  }),
)

function formatNotificationBody(text) {
  return String(text || '')
    .replace(/\bMATERIAL\s*#\d+\b/g, 'Tài liệu')
    .replace(/\bCOURSE\s*#\d+\b/g, 'Khóa học')
    .replace(/\s*\(vòng\s*\d+\)/gi, '')
    .replace(/\s*vòng\s*\d+/gi, '')
    .replace(
      /No eligible expert matches the target category and constraints\.?/gi,
      'Hiện chưa có chuyên gia phù hợp chuyên môn hoặc còn trống tải để phân công tự động.',
    )
    .replace(/\bAPPROVED\b/g, 'Phê duyệt học thuật')
    .replace(/\bNEEDS_REVISION\b/g, 'Yêu cầu chỉnh sửa')
    .replace(/\bREJECTED\b/g, 'Từ chối nội dung')
}

function resolveTargetRoute(item) {
  const type = String(item?.loaiThongBao || '').toUpperCase()
  if (props.role === 'ADMIN') {
    if (type === 'EXPERT_PROFILE_SUBMITTED') return { name: 'admin-reviewers' }
    if (type === 'PROVIDER_APPLICATION_SUBMITTED') {
      const { loaiDon, trangThai } = item.duLieuLienKet || {}
      return { name: 'admin-provider-applications', query: { loaiDon, trangThai } }
    }
    if (type.startsWith('ACCOUNTABILITY_') || type.includes('VIOLATION') || type.includes('LOCK')) {
      return { name: 'admin-accountability' }
    }
    if (type.startsWith('ASSIGNMENT_') || type.includes('QUEUE') || type.includes('REASSIGN')) {
      return { name: 'admin-assign-reviewer' }
    }
  } else if (props.role === 'EXPERT') {
    const pcId = item?.duLieuLienKet?.maPhanCong
    if (type.startsWith('ASSIGNMENT_') && pcId) {
      return { name: 'reviewer-assignment-detail', params: { assignmentId: String(pcId) } }
    }
    if (type.startsWith('ASSIGNMENT_')) return { name: 'reviewer-assignments' }
    if (type.startsWith('ACCOUNTABILITY_') || type.includes('VIOLATION') || type.includes('LOCK')) {
      return { name: 'reviewer-accountability' }
    }
  }
  return null
}

async function loadData() {
  const request = ++loadRequest
  loading.value = true
  error.value = ''
  try {
    const isRead = filterTab.value === 'all' ? null : filterTab.value === 'read'
    const source = props.role === 'ADMIN' ? sourceFilter.value : ''
    const res = await fetchNotifications({ isRead, limit, offset: offset.value, source })
    if (request !== loadRequest) return
    items.value = Array.isArray(res?.items) ? res.items : []
    total.value = Number(res?.total || 0)
    unreadCount.value = Number(res?.unreadCount || 0)
  } catch (err) {
    if (request === loadRequest) error.value = extractApiError(err, 'Không thể tải trung tâm thông báo.')
  } finally {
    if (request === loadRequest) loading.value = false
  }
}

async function handleMarkRead(item) {
  if (item.daDoc || busyId.value === item.maThongBao) return
  busyId.value = item.maThongBao
  feedback.value = ''
  try {
    const updated = await markNotificationRead(item.maThongBao)
    item.daDoc = true
    item.ngayDoc = updated?.ngayDoc || new Date().toISOString()
    unreadCount.value = Math.max(0, unreadCount.value - 1)
  } catch (err) {
    error.value = extractApiError(err, 'Không thể đánh dấu đã đọc.')
  } finally {
    busyId.value = null
  }
}

async function handleMarkAllRead() {
  if (busyAll.value || unreadCount.value === 0) return
  busyAll.value = true
  feedback.value = ''
  try {
    const count = await markAllNotificationsRead()
    feedback.value = `Đã đánh dấu ${count} thông báo là đã đọc.`
    await loadData()
  } catch (err) {
    error.value = extractApiError(err, 'Không thể đánh dấu tất cả thông báo đã đọc.')
  } finally {
    busyAll.value = false
  }
}

function navigateToResource(item) {
  const target = resolveTargetRoute(item)
  if (!item.daDoc) handleMarkRead(item)
  if (target) router.push(target)
}

watch([filterTab, sourceFilter], () => {
  offset.value = 0
  loadData()
})

onMounted(loadData)
</script>

<template>
  <section class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
      <div>
        <p class="text-xs font-semibold uppercase tracking-wider text-teal">Trung tâm thông báo</p>
        <h1 class="mt-1 text-2xl font-bold tracking-tight text-navy">Thông báo hệ thống</h1>
        <p class="mt-1 text-sm text-muted">
          {{ role === 'ADMIN' ? 'Theo dõi hồ sơ chờ xác minh, yêu cầu đăng ký, cảnh báo phân công và kỷ luật.' : 'Theo dõi cảnh báo phân công và sự kiện kỷ luật.' }}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface px-3 py-2 text-xs font-semibold text-navy transition-colors hover:bg-subtle"
          :disabled="loading"
          @click="loadData"
        >
          <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
          <span>Làm mới</span>
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-navy/90 disabled:opacity-50"
          :disabled="busyAll || unreadCount === 0"
          @click="handleMarkAllRead"
        >
          <CheckCheck :size="14" aria-hidden="true" />
          <span>Đánh dấu tất cả đã đọc ({{ unreadCount }})</span>
        </button>
      </div>
    </header>

    <UiAlert v-if="error" variant="danger" :message="error" dismissible @dismiss="error = ''" />
    <UiAlert v-if="feedback" variant="success" :message="feedback" dismissible @dismiss="feedback = ''" />

    <div class="flex flex-wrap items-end justify-between gap-x-5 gap-y-3 rounded-xl border border-border bg-surface p-3.5" role="group" aria-label="Lọc thông báo">
      <div class="grid w-full gap-3 sm:w-auto sm:grid-flow-col">
        <label v-if="role === 'ADMIN'" class="grid gap-1.5">
          <span class="text-xs font-semibold text-teal-dark">Nguồn thông báo</span>
          <select v-model="sourceFilter" class="ui-input min-h-10 w-full sm:w-56">
            <option value="">Tất cả nguồn</option>
            <option value="provider">Nhà phát triển khóa học</option>
            <option value="expert">Chuyên gia kiểm duyệt</option>
            <option value="system">Hệ thống</option>
          </select>
        </label>
        <div class="grid gap-1.5">
          <span class="text-xs font-semibold text-teal-dark">Trạng thái đọc</span>
          <div
            class="inline-flex min-h-10 items-center rounded-xl border border-border bg-background p-1"
            role="tablist"
            aria-label="Trạng thái đọc"
          >
            <button
              v-for="opt in [
                { value: 'all', label: 'Tất cả' },
                { value: 'read', label: 'Đã đọc' },
                { value: 'unread', label: 'Chưa đọc' },
              ]"
              :key="opt.value"
              type="button"
              role="tab"
              :aria-selected="filterTab === opt.value"
              :class="[
                'rounded-lg px-3 py-1.5 text-xs font-semibold whitespace-nowrap transition-colors outline-none',
                filterTab === opt.value
                  ? 'bg-navy text-white shadow-xs'
                  : 'text-slate-600 hover:text-navy',
              ]"
              @click="filterTab = opt.value"
            >
              {{ opt.label }}
            </button>
          </div>
        </div>
      </div>
      <p class="pb-1 text-xs text-muted tabular-nums" role="status">
        {{ loading ? 'Đang tải thông báo…' : `Hiển thị ${items.length} / ${total} thông báo` }}
      </p>
    </div>

    <UiSkeleton v-if="loading" variant="table" :lines="6" />

    <UiEmptyState
      v-else-if="items.length === 0"
      :icon="Bell"
      title="Chưa có thông báo phù hợp"
      :description="sourceFilter ? 'Thử chọn nguồn hoặc trạng thái đọc khác.' : filterTab === 'unread' ? 'Bạn đã đọc hết toàn bộ thông báo hiện tại.' : 'Các thông báo mới từ hệ thống sẽ xuất hiện tại đây.'"
    />

    <div v-else class="overflow-hidden rounded-xl border border-border bg-surface divide-y divide-border/80">
      <article
        v-for="item in sortedItems"
        :key="item.maThongBao"
        class="flex flex-col gap-3 p-4 transition-colors sm:flex-row sm:items-start sm:justify-between"
        :class="item.daDoc ? 'bg-surface' : 'bg-teal/[0.03]'"
      >
        <div class="min-w-0 flex-1 space-y-1">
          <div class="flex flex-wrap items-center gap-2">
            <span
              class="size-2 shrink-0 rounded-full"
              :class="item.daDoc ? 'bg-slate-300' : 'bg-teal'"
              aria-hidden="true"
            />
            <h2 class="text-sm font-bold text-navy">{{ item.tieuDe }}</h2>
            <UiStatusBadge
              :tone="item.daDoc ? 'neutral' : 'teal'"
              :label="item.daDoc ? 'Đã đọc' : 'Chưa đọc'"
            />
            <span v-if="['EXPERT_PROFILE_SUBMITTED', 'PROVIDER_APPLICATION_SUBMITTED'].includes(item.loaiThongBao)" class="rounded bg-subtle px-1.5 py-0.5 text-[11px] text-muted">
              {{ item.loaiThongBao === 'EXPERT_PROFILE_SUBMITTED' ? 'Xác minh chuyên gia' : item.duLieuLienKet?.loaiDon === 'ADD_SPECIALTY' ? 'Bổ sung lĩnh vực' : 'Đăng ký nhà phát triển khóa học' }}
            </span>
          </div>
          <p class="text-sm leading-relaxed text-slate-600">{{ formatNotificationBody(item.noiDung) }}</p>
          <p class="text-xs text-muted tabular-nums">
            Tạo lúc: {{ formatDateTimeVi(item.ngayTao) }}
            <span v-if="item.ngayDoc"> · Đọc lúc: {{ formatDateTimeVi(item.ngayDoc) }}</span>
          </p>
        </div>

        <div class="flex shrink-0 items-center gap-2">
          <button
            v-if="resolveTargetRoute(item)"
            type="button"
            class="rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy transition-colors hover:bg-subtle"
            @click="navigateToResource(item)"
          >
            Mở liên kết
          </button>
          <button
            v-if="!item.daDoc"
            type="button"
            class="inline-flex items-center gap-1 rounded-lg bg-teal px-3 py-1.5 text-xs font-semibold text-white transition-colors hover:bg-teal-dark disabled:opacity-50"
            :disabled="busyId === item.maThongBao"
            @click="handleMarkRead(item)"
          >
            <Check :size="13" aria-hidden="true" />
            <span>Đã đọc</span>
          </button>
        </div>
      </article>
    </div>

    <!-- Pagination -->
    <div v-if="total > limit" class="flex items-center justify-between border-t border-border pt-4">
      <p class="text-xs text-muted tabular-nums">
        Trang {{ currentPage }} / {{ totalPages }}
      </p>
      <div class="flex items-center gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="offset === 0"
          @click="offset = Math.max(0, offset - limit); loadData(); scrollPageToTop()"
        >
          <ChevronLeft :size="14" aria-hidden="true" />
          <span>Trước</span>
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1 rounded-lg border border-border bg-surface px-3 py-1.5 text-xs font-semibold text-navy disabled:opacity-40"
          :disabled="offset + limit >= total"
          @click="offset = offset + limit; loadData(); scrollPageToTop()"
        >
          <span>Sau</span>
          <ChevronRight :size="14" aria-hidden="true" />
        </button>
      </div>
    </div>
  </section>
</template>
