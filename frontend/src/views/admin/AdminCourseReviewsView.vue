<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ArrowUpRight, Eye, EyeOff, MessageSquare, RefreshCw, Star } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import {
  fetchAdminCourseReviews,
  hideAdminCourseReview,
  restoreAdminCourseReview,
} from '@/service/courseReviewApiService'

const loading = ref(true)
const errorMessage = ref('')
const successMessage = ref('')
const data = ref({ total: 0, page: 1, pageSize: 20, items: [] })

const statusFilter = ref('')
const starFilter = ref('')
const searchQuery = ref('')
const hideReasons = reactive({})
const hidingId = ref(null)
const busyId = ref(null)

function formatDateTime(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return iso
  }
}

async function loadReviews(page = 1) {
  loading.value = true
  errorMessage.value = ''
  try {
    const params = { page, pageSize: 20 }
    if (statusFilter.value) params.status = statusFilter.value
    if (starFilter.value) params.star = Number(starFilter.value)
    if (searchQuery.value.trim()) params.q = searchQuery.value.trim()
    data.value = await fetchAdminCourseReviews(params)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể tải danh sách đánh giá khóa học.'
  } finally {
    loading.value = false
  }
}

async function confirmHide(item) {
  const reason = (hideReasons[item.maDanhGia] || '').trim()
  if (!reason) {
    errorMessage.value = 'Bắt buộc nhập lý do vi phạm khi ẩn đánh giá.'
    return
  }
  busyId.value = item.maDanhGia
  errorMessage.value = ''
  successMessage.value = ''
  try {
    await hideAdminCourseReview(item.maDanhGia, reason)
    hidingId.value = null
    successMessage.value = `Đã ẩn đánh giá #${item.maDanhGia} và loại khỏi thống kê công khai.`
    await loadReviews(data.value.page)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể ẩn đánh giá.'
  } finally {
    busyId.value = null
  }
}

async function handleRestore(item) {
  busyId.value = item.maDanhGia
  errorMessage.value = ''
  successMessage.value = ''
  try {
    await restoreAdminCourseReview(item.maDanhGia)
    successMessage.value = `Đã khôi phục hiển thị đánh giá #${item.maDanhGia}.`
    await loadReviews(data.value.page)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể khôi phục đánh giá.'
  } finally {
    busyId.value = null
  }
}

onMounted(() => {
  loadReviews(1)
})
</script>

<template>
  <div class="space-y-6">
    <header class="flex flex-col gap-4 border-b border-border/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div class="space-y-1">
        <h1 class="ui-page-title text-navy">Quản lý đánh giá khóa học</h1>
        <p class="text-sm text-slate-600">
          Kiểm duyệt nội dung vi phạm quy định cộng đồng. Không ẩn đánh giá chỉ vì điểm thấp và không chỉnh sửa số sao của học viên.
        </p>
      </div>
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
        :disabled="loading"
        @click="loadReviews(1)"
      >
        <RefreshCw :size="14" :class="loading ? 'animate-spin' : ''" aria-hidden="true" />
        <span>Làm mới</span>
      </button>
    </header>

    <UiAlert v-if="successMessage" variant="success" :message="successMessage" />
    <UiAlert v-if="errorMessage" variant="danger" :message="errorMessage" />

    <!-- Filters -->
    <section class="flex flex-wrap items-end gap-3 rounded-2xl border border-border bg-surface p-4">
      <div class="min-w-[200px] flex-1">
        <label for="adm-rev-q" class="block text-xs font-semibold text-muted">Tìm kiếm</label>
        <input
          id="adm-rev-q"
          v-model="searchQuery"
          type="text"
          placeholder="Tên khóa học, học viên, nội dung..."
          class="mt-1 w-full rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
          @keyup.enter="loadReviews(1)"
        />
      </div>
      <div>
        <label for="adm-rev-status" class="block text-xs font-semibold text-muted">Trạng thái</label>
        <select
          id="adm-rev-status"
          v-model="statusFilter"
          class="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
          @change="loadReviews(1)"
        >
          <option value="">Tất cả</option>
          <option value="VISIBLE">Đang hiển thị</option>
          <option value="HIDDEN">Đã ẩn kiểm duyệt</option>
          <option value="REMOVED">Học viên đã gỡ</option>
        </select>
      </div>
      <div>
        <label for="adm-rev-star" class="block text-xs font-semibold text-muted">Số sao</label>
        <select
          id="adm-rev-star"
          v-model="starFilter"
          class="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
          @change="loadReviews(1)"
        >
          <option value="">Tất cả</option>
          <option v-for="s in [5, 4, 3, 2, 1]" :key="s" :value="s">{{ s }} sao</option>
        </select>
      </div>
      <button type="button" class="ui-button ui-button--primary ui-button--sm" @click="loadReviews(1)">
        Tìm kiếm
      </button>
    </section>

    <section class="rounded-2xl border border-border bg-surface p-5 sm:p-6">
      <UiEmptyState
        v-if="!loading && !data.items.length"
        :icon="MessageSquare"
        title="Chưa có đánh giá khóa học nào"
        description="Khi học viên gửi đánh giá khóa học trên EduSuggest-UTE, danh sách kiểm duyệt sẽ hiển thị tại đây."
      />

      <ul v-else class="divide-y divide-border/70">
        <li v-for="item in data.items" :key="item.maDanhGia" class="py-4 space-y-3">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <RouterLink
              :to="{ name: 'admin-course-detail', params: { id: item.maKhoaHoc } }"
              class="group flex min-w-0 items-center gap-3 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal"
            >
              <UiCourseCover
                :source="item.anhBiaKhoaHoc"
                :alt="item.tieuDeKhoaHoc || 'Ảnh bìa khóa học'"
                class="h-12 w-20 shrink-0 rounded-lg shadow-xs transition-transform duration-200 group-hover:scale-[1.02]"
              />
              <div class="min-w-0">
                <p class="inline-flex items-center gap-1 text-sm font-bold text-navy transition-colors group-hover:text-teal">
                  <span class="truncate">{{ item.tieuDeKhoaHoc }}</span>
                  <ArrowUpRight :size="13" class="shrink-0" aria-hidden="true" />
                </p>
                <p class="text-xs text-muted">
                  {{ item.tenHienThiHocVien }} · {{ formatDateTime(item.ngayTao) }}
                </p>
              </div>
            </RouterLink>
            <div class="flex items-center gap-2">
              <div class="flex items-center gap-0.5">
                <Star
                  v-for="s in 5"
                  :key="s"
                  :size="13"
                  :class="s <= item.soSao ? 'fill-amber text-amber' : 'text-slate-300'"
                  aria-hidden="true"
                />
              </div>
              <span
                :class="[
                  'rounded-full px-2.5 py-0.5 text-[11px] font-semibold',
                  item.trangThai === 'VISIBLE'
                    ? 'bg-teal/10 text-teal-dark'
                    : item.trangThai === 'HIDDEN'
                      ? 'bg-amber/15 text-amber-dark'
                      : 'bg-subtle text-muted',
                ]"
              >
                {{
                  item.trangThai === 'VISIBLE'
                    ? 'Đang hiển thị'
                    : item.trangThai === 'HIDDEN'
                      ? 'Đã ẩn kiểm duyệt'
                      : 'Đã gỡ'
                }}
              </span>
            </div>
          </div>

          <p v-if="item.noiDung" class="whitespace-pre-line text-sm text-slate-700">{{ item.noiDung }}</p>
          <p v-if="item.phanHoiNhaPhatTrien" class="rounded-lg bg-subtle/60 px-3 py-2 text-xs text-slate-700">
            <strong>Phản hồi NPH:</strong> {{ item.phanHoiNhaPhatTrien }}
          </p>
          <p v-if="item.lyDoAn" class="text-xs text-amber-dark">
            <strong>Lý do ẩn:</strong> {{ item.lyDoAn }}
            <span v-if="item.tenNguoiXuLy"> (bởi {{ item.tenNguoiXuLy }} · {{ formatDateTime(item.ngayXuLy) }})</span>
          </p>

          <div v-if="hidingId === item.maDanhGia" class="space-y-2 pt-1">
            <input
              v-model="hideReasons[item.maDanhGia]"
              type="text"
              maxlength="500"
              placeholder="Nhập lý do vi phạm quy định nội dung (bắt buộc)..."
              class="w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-navy"
            />
            <div class="flex items-center gap-2">
              <button
                type="button"
                class="ui-button ui-button--primary ui-button--sm"
                :disabled="busyId === item.maDanhGia"
                @click="confirmHide(item)"
              >
                Xác nhận ẩn
              </button>
              <button
                type="button"
                class="ui-button ui-button--outline ui-button--sm"
                @click="hidingId = null"
              >
                Hủy
              </button>
            </div>
          </div>

          <div v-else class="flex flex-wrap items-center gap-2 pt-1">
            <button
              v-if="item.trangThai === 'VISIBLE'"
              type="button"
              class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1"
              @click="hidingId = item.maDanhGia"
            >
              <EyeOff :size="13" aria-hidden="true" />
              <span>Ẩn đánh giá vi phạm</span>
            </button>
            <button
              v-if="item.trangThai === 'HIDDEN'"
              type="button"
              class="ui-button ui-button--outline ui-button--sm text-teal-dark border-teal/40 inline-flex items-center gap-1"
              :disabled="busyId === item.maDanhGia"
              @click="handleRestore(item)"
            >
              <Eye :size="13" aria-hidden="true" />
              <span>Khôi phục hiển thị</span>
            </button>
          </div>
        </li>
      </ul>
    </section>
  </div>
</template>
