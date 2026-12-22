<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ArrowUpRight, MessageSquare, RefreshCw, Star, Trash2 } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import {
  deleteProviderCourseReviewReply,
  fetchProviderCourseReviews,
  replyProviderCourseReview,
} from '@/service/courseReviewApiService'

const loading = ref(true)
const errorMessage = ref('')
const successMessage = ref('')
const data = ref({
  diemDanhGiaTrungBinh: null,
  tongSoDanhGia: 0,
  danhSachKhoaHoc: [],
  total: 0,
  page: 1,
  pageSize: 20,
  items: [],
})

const courseFilter = ref('')
const starFilter = ref('')
const replyDrafts = reactive({})
const openReplyId = ref(null)
const busyId = ref(null)

function getInitials(name) {
  const parts = String(name || '')
    .trim()
    .split(/\s+/)
    .filter(Boolean)
  if (!parts.length) return 'HV'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

function formatDate(iso) {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleDateString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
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
    if (courseFilter.value) params.courseId = Number(courseFilter.value)
    if (starFilter.value) params.star = Number(starFilter.value)
    data.value = await fetchProviderCourseReviews(params)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể tải danh sách đánh giá khóa học.'
  } finally {
    loading.value = false
  }
}

function toggleReplyBox(item) {
  if (openReplyId.value === item.maDanhGia) {
    openReplyId.value = null
    return
  }
  replyDrafts[item.maDanhGia] = item.phanHoiNhaPhatTrien || ''
  openReplyId.value = item.maDanhGia
}

async function saveReply(item) {
  const text = (replyDrafts[item.maDanhGia] || '').trim()
  if (!text) {
    errorMessage.value = 'Vui lòng nhập nội dung phản hồi.'
    return
  }
  busyId.value = item.maDanhGia
  errorMessage.value = ''
  successMessage.value = ''
  try {
    await replyProviderCourseReview(item.maDanhGia, text)
    openReplyId.value = null
    successMessage.value = 'Đã lưu phản hồi gửi tới học viên.'
    await loadReviews(data.value.page)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể gửi phản hồi.'
  } finally {
    busyId.value = null
  }
}

async function handleDeleteReply(item) {
  busyId.value = item.maDanhGia
  errorMessage.value = ''
  successMessage.value = ''
  try {
    await deleteProviderCourseReviewReply(item.maDanhGia)
    successMessage.value = 'Đã gỡ phản hồi của bạn.'
    await loadReviews(data.value.page)
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể gỡ phản hồi.'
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
        <h1 class="ui-page-title text-navy">Đánh giá học viên</h1>
        <p class="text-sm text-slate-600">
          Theo dõi nhận xét thực tế và phản hồi học viên trên các khóa học thuộc sở hữu của bạn.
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

    <!-- KPI Cards -->
    <section class="grid gap-4 sm:grid-cols-2">
      <article class="rounded-2xl border border-border bg-surface p-5">
        <p class="text-xs font-semibold text-muted">Điểm đánh giá trung bình</p>
        <p class="mt-2 text-2xl font-bold text-navy tabular-nums">
          {{ data.diemDanhGiaTrungBinh != null ? `${data.diemDanhGiaTrungBinh} / 5` : 'Chưa có đánh giá' }}
        </p>
      </article>
      <article class="rounded-2xl border border-border bg-surface p-5">
        <p class="text-xs font-semibold text-muted">Tổng số đánh giá công khai</p>
        <p class="mt-2 text-2xl font-bold text-teal-dark tabular-nums">{{ data.tongSoDanhGia }}</p>
      </article>
    </section>

    <!-- Filters -->
    <section class="flex flex-wrap items-end gap-3 rounded-2xl border border-border bg-surface p-4">
      <div class="min-w-[200px] flex-1">
        <label for="prov-rev-course" class="block text-xs font-semibold text-muted">Khóa học</label>
        <select
          id="prov-rev-course"
          v-model="courseFilter"
          class="mt-1 w-full rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
          @change="loadReviews(1)"
        >
          <option value="">Tất cả khóa học</option>
          <option v-for="c in data.danhSachKhoaHoc" :key="c.maKhoaHoc" :value="c.maKhoaHoc">
            {{ c.tieuDe }}
          </option>
        </select>
      </div>
      <div>
        <label for="prov-rev-star" class="block text-xs font-semibold text-muted">Số sao</label>
        <select
          id="prov-rev-star"
          v-model="starFilter"
          class="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-navy"
          @change="loadReviews(1)"
        >
          <option value="">Tất cả</option>
          <option v-for="s in [5, 4, 3, 2, 1]" :key="s" :value="s">{{ s }} sao</option>
        </select>
      </div>
    </section>

    <!-- List -->
    <section v-if="!loading && !data.items.length" class="rounded-2xl border border-border bg-surface p-5 sm:p-6">
      <UiEmptyState
        :icon="MessageSquare"
        title="Chưa có đánh giá nào"
        description="Khi học viên hoàn thành ít nhất 30% khóa học và gửi đánh giá, nhận xét sẽ hiển thị tại đây để bạn phản hồi."
      />
    </section>

    <ul v-else class="space-y-4">
      <li
        v-for="item in data.items"
        :key="item.maDanhGia"
        class="rounded-2xl border border-border bg-surface p-4 sm:p-5 transition-colors duration-150 hover:border-slate-300/90 space-y-4"
      >
        <!-- Course Header with Cover & Direct Link -->
        <div class="flex flex-col gap-3 border-b border-border/70 pb-3.5 sm:flex-row sm:items-center sm:justify-between">
          <RouterLink
            :to="{ name: 'provider-course-detail', params: { id: item.maKhoaHoc } }"
            class="group flex min-w-0 items-center gap-3.5 rounded-xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal"
          >
            <UiCourseCover
              :source="item.anhBiaKhoaHoc"
              :alt="item.tieuDeKhoaHoc || 'Ảnh bìa khóa học'"
              class="h-14 w-24 sm:h-16 sm:w-28 rounded-xl shadow-xs transition-transform duration-200 group-hover:scale-[1.02]"
            />
            <div class="min-w-0 flex-1 space-y-1">
              <p class="line-clamp-1 text-sm sm:text-[15px] font-bold text-navy transition-colors group-hover:text-teal">
                {{ item.tieuDeKhoaHoc }}
              </p>
              <span class="inline-flex items-center gap-1 text-xs font-medium text-teal-dark">
                <span>Xem chi tiết khóa học</span>
                <ArrowUpRight
                  :size="13"
                  class="transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                  aria-hidden="true"
                />
              </span>
            </div>
          </RouterLink>

          <div class="flex shrink-0 items-center gap-2 self-start sm:self-center">
            <div class="inline-flex items-center gap-1.5 rounded-full bg-amber/10 px-3 py-1">
              <div class="flex items-center gap-0.5">
                <Star
                  v-for="s in 5"
                  :key="s"
                  :size="14"
                  :class="s <= item.soSao ? 'fill-amber text-amber' : 'text-slate-300'"
                  aria-hidden="true"
                />
              </div>
              <span class="text-xs font-bold text-amber-dark tabular-nums">{{ item.soSao }}.0</span>
            </div>
          </div>
        </div>

        <!-- Learner Review Content -->
        <div class="space-y-3">
          <div class="flex items-center gap-2.5">
            <div
              class="flex size-8 shrink-0 items-center justify-center rounded-full bg-subtle text-xs font-bold text-navy"
              aria-hidden="true"
            >
              {{ getInitials(item.tenHienThiHocVien) }}
            </div>
            <div class="min-w-0">
              <p class="truncate text-xs font-semibold text-navy">{{ item.tenHienThiHocVien }}</p>
              <p class="text-[11px] text-muted tabular-nums">Đánh giá ngày {{ formatDate(item.ngayTao) }}</p>
            </div>
          </div>

          <p v-if="item.noiDung" class="whitespace-pre-line text-sm leading-relaxed text-slate-700">
            {{ item.noiDung }}
          </p>
          <p v-else class="text-xs italic text-muted">Học viên chỉ chấm số sao, không kèm nhận xét.</p>
        </div>

        <!-- Existing Provider Reply -->
        <div
          v-if="item.phanHoiNhaPhatTrien && openReplyId !== item.maDanhGia"
          class="rounded-xl border border-teal/20 border-l-3 border-l-teal bg-teal/[0.04] px-4 py-3 text-xs space-y-1"
        >
          <p class="font-semibold text-teal-dark">Phản hồi của bạn · {{ formatDate(item.ngayPhanHoi) }}</p>
          <p class="whitespace-pre-line leading-relaxed text-slate-700">{{ item.phanHoiNhaPhatTrien }}</p>
        </div>

        <!-- Reply Editor -->
        <div v-if="openReplyId === item.maDanhGia" class="space-y-2.5 pt-1">
          <textarea
            v-model="replyDrafts[item.maDanhGia]"
            rows="3"
            maxlength="2000"
            placeholder="Nhập phản hồi lịch sự, mang tính xây dựng gửi tới học viên..."
            class="w-full rounded-xl border border-border bg-canvas p-3 text-xs text-navy focus:border-teal focus:outline-none"
          />
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="ui-button ui-button--primary ui-button--sm"
              :disabled="busyId === item.maDanhGia"
              @click="saveReply(item)"
            >
              Lưu phản hồi
            </button>
            <button
              type="button"
              class="ui-button ui-button--outline ui-button--sm"
              @click="openReplyId = null"
            >
              Hủy
            </button>
          </div>
        </div>

        <!-- Actions -->
        <div v-else class="flex flex-wrap items-center justify-between gap-2 pt-0.5">
          <div class="flex flex-wrap items-center gap-2">
            <button
              type="button"
              class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
              @click="toggleReplyBox(item)"
            >
              <MessageSquare :size="13" aria-hidden="true" />
              <span>{{ item.phanHoiNhaPhatTrien ? 'Sửa phản hồi' : 'Phản hồi' }}</span>
            </button>
            <button
              v-if="item.phanHoiNhaPhatTrien"
              type="button"
              class="ui-button ui-button--outline ui-button--sm text-danger border-danger/30 inline-flex items-center gap-1"
              :disabled="busyId === item.maDanhGia"
              @click="handleDeleteReply(item)"
            >
              <Trash2 :size="12" aria-hidden="true" />
              <span>Gỡ phản hồi</span>
            </button>
          </div>

          <RouterLink
            :to="{ name: 'provider-course-detail', params: { id: item.maKhoaHoc } }"
            class="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-600 transition-colors hover:bg-subtle hover:text-navy"
          >
            <span>Mở khóa học</span>
            <ArrowUpRight :size="13" aria-hidden="true" />
          </RouterLink>
        </div>
      </li>
    </ul>
  </div>
</template>
