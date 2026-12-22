<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Check, ExternalLink, RefreshCw, ShieldOff, X } from 'lucide-vue-next'
import EmptyState from '@/components/reviewer/EmptyState.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import api from '@/service/api'

const route = useRoute()
const activeTab = ref('applications')
const applications = ref([])
const providers = ref([])
const statusFilter = ref(['PENDING', 'APPROVED', 'REJECTED'].includes(route.query.trangThai) ? route.query.trangThai : 'PENDING')
const typeFilter = ref(['INITIAL', 'ADD_SPECIALTY'].includes(route.query.loaiDon) ? route.query.loaiDon : '')

// Per-application per-category review state: { [maDon]: { [maDanhMuc]: { decision: 'APPROVE'|'REJECT', reason: '' } } }
const reviewState = reactive({})
const revokeTarget = reactive({ providerId: null, categoryId: null, providerName: '', categoryName: '', reason: '' })

const loading = ref(false)
const busyId = ref(null)
const errorMessage = ref('')
const toastMessage = ref('')

function initReviewState(list) {
  for (const app of list) {
    if (app.trangThai !== 'PENDING') continue
    if (!reviewState[app.maDon]) reviewState[app.maDon] = {}
    for (const item of app.danhMucs || []) {
      if (!reviewState[app.maDon][item.maDanhMuc]) {
        reviewState[app.maDon][item.maDanhMuc] = { decision: 'APPROVE', reason: '' }
      }
    }
  }
}

async function loadApplications() {
  loading.value = true
  errorMessage.value = ''
  try {
    const params = {}
    if (statusFilter.value) params.status = statusFilter.value
    if (typeFilter.value) params.loaiDon = typeFilter.value
    const { data } = await api.get('/admin/provider-applications', { params })
    applications.value = Array.isArray(data) ? data : []
    initReviewState(applications.value)
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải danh sách hồ sơ.'
  } finally {
    loading.value = false
  }
}

async function loadProviderSpecialties() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await api.get('/admin/providers/specialties')
    providers.value = Array.isArray(data) ? data : []
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải danh sách quyền chuyên môn.'
  } finally {
    loading.value = false
  }
}

async function refreshCurrentTab() {
  if (activeTab.value === 'applications') {
    await loadApplications()
  } else {
    await loadProviderSpecialties()
  }
}

function setAllDecisions(app, decision) {
  if (!reviewState[app.maDon]) reviewState[app.maDon] = {}
  for (const item of app.danhMucs || []) {
    if (!reviewState[app.maDon][item.maDanhMuc]) {
      reviewState[app.maDon][item.maDanhMuc] = { decision, reason: '' }
    } else {
      reviewState[app.maDon][item.maDanhMuc].decision = decision
    }
  }
}

async function submitReview(application) {
  errorMessage.value = ''
  toastMessage.value = ''
  const items = application.danhMucs || []
  if (!items.length) {
    errorMessage.value = 'Hồ sơ này chưa có danh mục chuyên môn hợp lệ để xét duyệt.'
    return
  }

  const stateMap = reviewState[application.maDon] || {}
  const approvedCategoryIds = []
  const rejectedCategories = []

  for (const item of items) {
    const st = stateMap[item.maDanhMuc] || { decision: 'APPROVE', reason: '' }
    if (st.decision === 'APPROVE') {
      approvedCategoryIds.push(Number(item.maDanhMuc))
    } else {
      const reason = String(st.reason || '').trim()
      if (!reason) {
        errorMessage.value = `Vui lòng nhập lý do từ chối cho lĩnh vực "${item.tenDanhMuc}".`
        return
      }
      rejectedCategories.push({ maDanhMuc: Number(item.maDanhMuc), lyDoTuChoi: reason })
    }
  }

  busyId.value = application.maDon
  try {
    await api.post(`/admin/provider-applications/${application.maDon}/review`, {
      approvedCategoryIds,
      rejectedCategories,
    })
    toastMessage.value = approvedCategoryIds.length
      ? `Đã xét duyệt hồ sơ của ${application.hoTen || application.email} (duyệt ${approvedCategoryIds.length}/${items.length} lĩnh vực).`
      : `Đã từ chối toàn bộ lĩnh vực trong hồ sơ của ${application.hoTen || application.email}.`
    await loadApplications()
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể lưu quyết định xét duyệt.'
  } finally {
    busyId.value = null
  }
}

function openRevoke(provider, cat) {
  revokeTarget.providerId = provider.maNhaCungCap
  revokeTarget.categoryId = cat.maDanhMuc
  revokeTarget.providerName = provider.hoTen || provider.tenTaiKhoan
  revokeTarget.categoryName = cat.tenDanhMuc
  revokeTarget.reason = ''
  errorMessage.value = ''
}

function cancelRevoke() {
  revokeTarget.providerId = null
  revokeTarget.categoryId = null
  revokeTarget.reason = ''
}

async function confirmRevoke() {
  if (!revokeTarget.reason.trim()) {
    errorMessage.value = 'Vui lòng nhập lý do thu hồi quyền chuyên môn.'
    return
  }
  busyId.value = `revoke-${revokeTarget.providerId}-${revokeTarget.categoryId}`
  errorMessage.value = ''
  try {
    const { data } = await api.post(
      `/admin/providers/${revokeTarget.providerId}/specialties/${revokeTarget.categoryId}/revoke`,
      { lyDoThuHoi: revokeTarget.reason.trim() },
    )
    const paused = data?.affectedPendingCourseIds?.length || 0
    toastMessage.value = paused
      ? `Đã thu hồi quyền "${revokeTarget.categoryName}" của ${revokeTarget.providerName} và tạm dừng ${paused} khóa đang chờ duyệt.`
      : `Đã thu hồi quyền "${revokeTarget.categoryName}" của ${revokeTarget.providerName}.`
    cancelRevoke()
    await loadProviderSpecialties()
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể thu hồi quyền chuyên môn.'
  } finally {
    busyId.value = null
  }
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? '—'
    : new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

watch([statusFilter, typeFilter], () => {
  if (activeTab.value === 'applications') loadApplications()
})
watch(activeTab, refreshCurrentTab)
onMounted(loadApplications)
</script>

<template>
  <div class="space-y-5">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-sm text-muted">Quản lý Nhà phát triển khóa học</p>
        <h1 class="mt-1 text-2xl font-bold text-navy">Xét duyệt hồ sơ &amp; Quyền chuyên môn</h1>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <div class="inline-flex rounded-xl border border-slate-200 bg-white p-1 text-xs font-semibold">
          <button
            type="button"
            :class="['rounded-lg px-3 py-1.5 transition-colors', activeTab === 'applications' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy']"
            @click="activeTab = 'applications'"
          >
            Hồ sơ xét duyệt
          </button>
          <button
            type="button"
            :class="['rounded-lg px-3 py-1.5 transition-colors', activeTab === 'permissions' ? 'bg-navy text-white' : 'text-slate-600 hover:text-navy']"
            @click="activeTab = 'permissions'"
          >
            Quyền chuyên môn đã cấp
          </button>
        </div>

        <UiButton variant="outline" size="sm" :disabled="loading" @click="refreshCurrentTab">
          <RefreshCw :size="15" aria-hidden="true" /> Làm mới
        </UiButton>
      </div>
    </section>

    <p v-if="errorMessage" class="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700" role="alert">{{ errorMessage }}</p>
    <p v-if="toastMessage" class="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800" role="status">{{ toastMessage }}</p>

    <!-- TAB 1: HỒ SƠ XÉT DUYỆT -->
    <template v-if="activeTab === 'applications'">
      <div class="flex flex-wrap items-center gap-2">
        <select v-model="statusFilter" aria-label="Lọc trạng thái hồ sơ" class="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
          <option value="PENDING">Đang chờ xét duyệt</option>
          <option value="APPROVED">Đã phê duyệt</option>
          <option value="REJECTED">Đã từ chối</option>
          <option value="">Tất cả trạng thái</option>
        </select>
        <select v-model="typeFilter" aria-label="Lọc loại hồ sơ" class="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm">
          <option value="">Tất cả loại đơn</option>
          <option value="INITIAL">Đăng ký mới</option>
          <option value="ADD_SPECIALTY">Bổ sung chuyên môn</option>
        </select>
      </div>

      <div v-if="loading && !applications.length" class="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-muted">Đang tải danh sách hồ sơ...</div>
      <EmptyState v-else-if="!applications.length" title="Không có hồ sơ" description="Không tìm thấy hồ sơ với bộ lọc đã chọn." />

      <section v-else class="space-y-4">
        <article v-for="application in applications" :key="application.maDon" class="space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <header class="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div class="flex flex-wrap items-center gap-2">
                <h2 class="font-bold text-navy">{{ application.hoTen || 'Chưa có họ tên' }}</h2>
                <span
                  :class="[
                    'rounded-full px-2.5 py-0.5 text-[11px] font-semibold',
                    application.loaiDon === 'ADD_SPECIALTY' ? 'bg-teal/10 text-teal-dark' : 'bg-navy/10 text-navy',
                  ]"
                >
                  {{ application.loaiDon === 'ADD_SPECIALTY' ? 'Bổ sung chuyên môn' : 'Đăng ký mới' }}
                </span>
              </div>
              <p class="mt-1 text-sm text-muted">{{ application.email }} · {{ application.soDienThoai || 'Chưa có số điện thoại' }}</p>
              <p class="mt-1 text-xs text-muted">Gửi lúc {{ formatDate(application.ngayGui) }} <span v-if="application.ngayXuLy">· Xử lý lúc {{ formatDate(application.ngayXuLy) }}</span></p>
            </div>
            <UiStatusBadge :tone="application.trangThai === 'APPROVED' ? 'success' : application.trangThai === 'REJECTED' ? 'danger' : 'warning'">
              {{ application.trangThai === 'PENDING' ? 'Đang chờ' : application.trangThai === 'APPROVED' ? 'Đã phê duyệt' : 'Đã từ chối' }}
            </UiStatusBadge>
          </header>

          <dl class="grid gap-3 text-sm sm:grid-cols-2">
            <div><dt class="font-semibold text-navy">Tổ chức / Đơn vị</dt><dd class="mt-1 whitespace-pre-line text-muted">{{ application.toChuc }}</dd></div>
            <div v-if="application.linkMinhChung">
              <dt class="font-semibold text-navy">Liên kết minh chứng</dt>
              <dd class="mt-1">
                <a :href="application.linkMinhChung" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-1 font-semibold text-teal hover:underline break-all">
                  <span>Mở liên kết minh chứng</span>
                  <ExternalLink :size="13" aria-hidden="true" />
                </a>
              </dd>
            </div>
            <div class="sm:col-span-2"><dt class="font-semibold text-navy">Kinh nghiệm chuyên môn</dt><dd class="mt-1 whitespace-pre-line text-muted">{{ application.kinhNghiem }}</dd></div>
            <div v-if="application.gioiThieu" class="sm:col-span-2"><dt class="font-semibold text-navy">Giới thiệu</dt><dd class="mt-1 whitespace-pre-line text-muted">{{ application.gioiThieu }}</dd></div>
            <div class="sm:col-span-2"><dt class="font-semibold text-navy">Lý do đăng ký</dt><dd class="mt-1 whitespace-pre-line text-muted">{{ application.lyDoDangKy }}</dd></div>
          </dl>

          <!-- Danh sách lĩnh vực chuyên môn trong đơn -->
          <div class="space-y-2.5 border-t border-slate-100 pt-4">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="text-xs font-bold uppercase tracking-wide text-navy">
                Danh sách lĩnh vực chuyên môn ({{ (application.danhMucs || []).length }})
              </p>
              <div v-if="application.trangThai === 'PENDING' && (application.danhMucs || []).length > 1" class="flex items-center gap-2 text-xs">
                <button type="button" class="font-semibold text-teal hover:underline" @click="setAllDecisions(application, 'APPROVE')">Chọn duyệt tất cả</button>
                <span class="text-slate-300">|</span>
                <button type="button" class="font-semibold text-red-600 hover:underline" @click="setAllDecisions(application, 'REJECT')">Chọn từ chối tất cả</button>
              </div>
            </div>

            <div v-if="!(application.danhMucs || []).length" class="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              Hồ sơ cũ không có danh sách danh mục có cấu trúc (chuyên môn khai báo: {{ application.chuyenMon || '—' }}).
            </div>

            <div v-else class="space-y-2">
              <div
                v-for="item in application.danhMucs"
                :key="item.maDanhMuc"
                class="rounded-xl border border-slate-200 bg-slate-50/60 p-3 space-y-2"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <span class="text-sm font-semibold text-navy">{{ item.tenDanhMuc }}</span>

                  <!-- Khi đang PENDING: cho phép chọn Duyệt / Từ chối từng lĩnh vực -->
                  <div v-if="application.trangThai === 'PENDING' && reviewState[application.maDon]?.[item.maDanhMuc]" class="inline-flex rounded-lg border border-slate-200 bg-white p-0.5 text-xs font-semibold">
                    <button
                      type="button"
                      :class="[
                        'inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors',
                        reviewState[application.maDon][item.maDanhMuc].decision === 'APPROVE'
                          ? 'bg-emerald-600 text-white'
                          : 'text-slate-600 hover:text-navy',
                      ]"
                      @click="reviewState[application.maDon][item.maDanhMuc].decision = 'APPROVE'"
                    >
                      <Check :size="12" aria-hidden="true" /> Cấp quyền
                    </button>
                    <button
                      type="button"
                      :class="[
                        'inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors',
                        reviewState[application.maDon][item.maDanhMuc].decision === 'REJECT'
                          ? 'bg-red-600 text-white'
                          : 'text-slate-600 hover:text-navy',
                      ]"
                      @click="reviewState[application.maDon][item.maDanhMuc].decision = 'REJECT'"
                    >
                      <X :size="12" aria-hidden="true" /> Từ chối
                    </button>
                  </div>

                  <!-- Khi đã quyết định -->
                  <span
                    v-else
                    :class="[
                      'rounded-full px-2.5 py-0.5 text-xs font-semibold',
                      item.trangThai === 'APPROVED' ? 'bg-emerald-100 text-emerald-800' : item.trangThai === 'REJECTED' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800',
                    ]"
                  >
                    {{ item.trangThai === 'APPROVED' ? 'Đã cấp quyền' : item.trangThai === 'REJECTED' ? 'Đã từ chối' : 'Chờ duyệt' }}
                  </span>
                </div>

                <input
                  v-if="application.trangThai === 'PENDING' && reviewState[application.maDon]?.[item.maDanhMuc]?.decision === 'REJECT'"
                  v-model="reviewState[application.maDon][item.maDanhMuc].reason"
                  type="text"
                  class="w-full rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs text-navy outline-none focus:border-red-400"
                  :placeholder="`Nhập lý do từ chối lĩnh vực ${item.tenDanhMuc} (bắt buộc)...`"
                >
                <p v-else-if="item.lyDoTuChoi" class="text-xs text-red-700">Lý do từ chối: {{ item.lyDoTuChoi }}</p>
              </div>
            </div>
          </div>

          <div v-if="application.trangThai === 'PENDING' && (application.danhMucs || []).length" class="flex justify-end border-t border-slate-100 pt-3">
            <UiButton
              variant="primary"
              size="sm"
              :disabled="busyId === application.maDon"
              @click="submitReview(application)"
            >
              <Check :size="15" aria-hidden="true" />
              {{ busyId === application.maDon ? 'Đang lưu quyết định...' : 'Xác nhận kết quả xét duyệt' }}
            </UiButton>
          </div>
        </article>
      </section>
    </template>

    <!-- TAB 2: QUẢN LÝ QUYỀN CHUYÊN MÔN ĐÃ CẤP -->
    <template v-else>
      <!-- Inline revoke confirmation panel -->
      <div v-if="revokeTarget.providerId" class="rounded-2xl border border-red-200 bg-red-50/70 p-4 space-y-3">
        <p class="text-sm font-bold text-navy">
          Thu hồi quyền lĩnh vực "{{ revokeTarget.categoryName }}" của {{ revokeTarget.providerName }}
        </p>
        <p class="text-xs text-slate-600">
          Các khóa học đã duyệt và quyền học của Học viên được bảo toàn. Các khóa đang chờ duyệt thuộc lĩnh vực này sẽ tự động chuyển về Cần chỉnh sửa.
        </p>
        <div class="flex flex-col gap-2 sm:flex-row">
          <input
            v-model="revokeTarget.reason"
            type="text"
            class="min-w-0 flex-1 rounded-xl border border-red-200 bg-white px-3 py-2 text-sm outline-none focus:border-red-400"
            placeholder="Nhập lý do thu hồi quyền chuyên môn (bắt buộc)..."
          >
          <UiButton variant="danger" size="sm" :disabled="Boolean(busyId)" @click="confirmRevoke">
            <ShieldOff :size="14" aria-hidden="true" /> Xác nhận thu hồi
          </UiButton>
          <UiButton variant="outline" size="sm" @click="cancelRevoke">Hủy</UiButton>
        </div>
      </div>

      <div v-if="loading && !providers.length" class="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-muted">Đang tải danh sách Nhà phát triển...</div>
      <section v-else class="space-y-3">
        <article v-for="p in providers" :key="p.maNhaCungCap" class="rounded-2xl border border-slate-200 bg-white p-5 space-y-3 shadow-sm">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 class="font-bold text-navy">{{ p.hoTen || p.tenTaiKhoan }}</h2>
              <p class="text-xs text-muted">{{ p.email }} · Đang sở hữu {{ p.soKhoaHoc }} khóa học</p>
            </div>
            <span class="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-navy">
              {{ p.approvedCategories.length }} lĩnh vực hoạt động
            </span>
          </div>

          <div class="space-y-1.5">
            <p class="text-xs font-semibold text-emerald-700">Đang được cấp quyền:</p>
            <div v-if="p.approvedCategories.length" class="flex flex-wrap gap-2">
              <span
                v-for="cat in p.approvedCategories"
                :key="cat.maDanhMuc"
                class="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800"
              >
                <span>{{ cat.tenDanhMuc }}</span>
                <button
                  type="button"
                  class="rounded-full p-0.5 text-red-600 hover:bg-red-100"
                  :title="`Thu hồi quyền ${cat.tenDanhMuc}`"
                  @click="openRevoke(p, cat)"
                >
                  <X :size="12" aria-hidden="true" />
                </button>
              </span>
            </div>
            <p v-else class="text-xs text-muted">Chưa có lĩnh vực chuyên môn nào được phê duyệt.</p>
          </div>

          <div v-if="p.revokedCategories.length" class="space-y-1 border-t border-slate-100 pt-2">
            <p class="text-xs font-semibold text-slate-500">Đã thu hồi:</p>
            <div class="flex flex-wrap gap-1.5">
              <span
                v-for="cat in p.revokedCategories"
                :key="cat.maDanhMuc"
                class="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] text-slate-600"
                :title="cat.lyDoThuHoi || ''"
              >
                {{ cat.tenDanhMuc }}
              </span>
            </div>
          </div>
        </article>
      </section>
    </template>
  </div>
</template>
