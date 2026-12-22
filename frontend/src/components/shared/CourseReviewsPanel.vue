<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { MessageSquare, Star, Trash2 } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import { authState } from '@/service/authState'
import { getRoleName } from '@/service/authService'
import {
  fetchMyCourseReviewEligibility,
  fetchPublicCourseReviews,
  removeMyCourseReview,
  upsertMyCourseReview,
} from '@/service/courseReviewApiService'
import { scrollElementToTop } from '@/utils/scroll'

const panelRef = ref(null)

const props = defineProps({
  courseId: { type: [String, Number], required: true },
  readOnly: { type: Boolean, default: false },
  title: { type: String, default: 'Đánh giá khóa học' },
})

const emit = defineEmits(['updated'])

const STAR_LABELS = {
  1: 'Rất chưa hài lòng',
  2: 'Chưa hài lòng',
  3: 'Bình thường',
  4: 'Hài lòng',
  5: 'Rất hài lòng',
}

const isLearner = computed(
  () => !props.readOnly && Boolean(authState.accessToken && authState.user) && getRoleName() === 'USER',
)

const loading = ref(true)
const errorMessage = ref('')
const actionSuccess = ref('')
const actionError = ref('')

const publicData = ref(null)
const selectedStarFilter = ref(null)
const page = ref(1)

const eligibility = ref(null)
const isEditing = ref(false)
const formStars = ref(0)
const hoverStars = ref(0)
const formComment = ref('')
const submitting = ref(false)
const removing = ref(false)

const activeStarDisplay = computed(() => hoverStars.value || formStars.value)
const totalPages = computed(() => {
  const total = publicData.value?.total || 0
  const size = publicData.value?.pageSize || 10
  return Math.max(1, Math.ceil(total / size))
})

function formatDate(iso) {
  if (!iso) return ''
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

function starPercent(starVal) {
  const total = publicData.value?.soLuotDanhGia || 0
  if (!total) return 0
  const count = publicData.value?.phanBoSao?.[String(starVal)] || 0
  return Math.round((count / total) * 100)
}

async function loadReviews() {
  if (!props.courseId) return
  loading.value = true
  errorMessage.value = ''
  try {
    const params = { page: page.value, pageSize: 10 }
    if (selectedStarFilter.value) params.star = selectedStarFilter.value
    const [pub, elig] = await Promise.all([
      fetchPublicCourseReviews(props.courseId, params),
      isLearner.value ? fetchMyCourseReviewEligibility(props.courseId).catch(() => null) : Promise.resolve(null),
    ])
    publicData.value = pub
    eligibility.value = elig
    if (elig?.danhGiaCuaToi && elig.danhGiaCuaToi.trangThai === 'VISIBLE' && !isEditing.value) {
      formStars.value = elig.danhGiaCuaToi.soSao
      formComment.value = elig.danhGiaCuaToi.noiDung || ''
    } else if (!elig?.danhGiaCuaToi || elig.danhGiaCuaToi.trangThai === 'REMOVED') {
      if (!isEditing.value) {
        formStars.value = 0
        formComment.value = ''
      }
    }
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể tải danh sách đánh giá khóa học.'
  } finally {
    loading.value = false
  }
}

function startEdit() {
  actionSuccess.value = ''
  actionError.value = ''
  const mine = eligibility.value?.danhGiaCuaToi
  formStars.value = mine?.soSao || 0
  formComment.value = mine?.noiDung || ''
  isEditing.value = true
}

function cancelEdit() {
  isEditing.value = false
  actionError.value = ''
}

async function submitReview() {
  if (submitting.value) return
  actionSuccess.value = ''
  actionError.value = ''
  if (formStars.value < 1 || formStars.value > 5) {
    actionError.value = 'Vui lòng chọn số sao từ 1 đến 5.'
    return
  }
  submitting.value = true
  try {
    await upsertMyCourseReview(props.courseId, {
      soSao: formStars.value,
      noiDung: formComment.value.trim() || null,
    })
    isEditing.value = false
    actionSuccess.value = 'Đã lưu đánh giá khóa học của bạn.'
    await loadReviews()
    emit('updated', {
      rating: publicData.value?.diemDanhGiaTrungBinh ?? null,
      reviewCount: publicData.value?.soLuotDanhGia || 0,
    })
  } catch (err) {
    actionError.value = err?.response?.data?.detail || 'Không thể gửi đánh giá lúc này.'
  } finally {
    submitting.value = false
  }
}

async function handleRemove() {
  if (removing.value) return
  actionSuccess.value = ''
  actionError.value = ''
  removing.value = true
  try {
    await removeMyCourseReview(props.courseId)
    isEditing.value = false
    formStars.value = 0
    formComment.value = ''
    actionSuccess.value = 'Đã gỡ đánh giá của bạn khỏi khóa học.'
    await loadReviews()
    emit('updated', {
      rating: publicData.value?.diemDanhGiaTrungBinh ?? null,
      reviewCount: publicData.value?.soLuotDanhGia || 0,
    })
  } catch (err) {
    actionError.value = err?.response?.data?.detail || 'Không thể gỡ đánh giá lúc này.'
  } finally {
    removing.value = false
  }
}

function selectFilter(starVal) {
  selectedStarFilter.value = selectedStarFilter.value === starVal ? null : starVal
  page.value = 1
  loadReviews()
}

function goPage(next) {
  if (next < 1 || next > totalPages.value) return
  page.value = next
  loadReviews()
  scrollElementToTop(panelRef.value)
}

watch(
  () => props.courseId,
  () => {
    page.value = 1
    selectedStarFilter.value = null
    isEditing.value = false
    loadReviews()
  },
)

onMounted(() => {
  loadReviews()
})
</script>

<template>
  <section
    ref="panelRef"
    aria-label="Đánh giá khóa học"
    class="scroll-mt-24 rounded-2xl border border-border bg-surface p-5 sm:p-6 space-y-6"
  >
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 pb-4">
      <div class="space-y-0.5">
        <h2 class="font-display text-base sm:text-lg font-bold text-navy">{{ title }}</h2>
        <p class="text-xs text-muted">
          Đánh giá thực tế từ học viên đã hoàn thành tối thiểu 30% nội dung khóa học.
        </p>
      </div>
      <span
        v-if="publicData && publicData.soLuotDanhGia > 0"
        class="inline-flex items-center gap-1.5 rounded-full bg-amber/15 px-3 py-1 text-xs font-bold text-amber-dark tabular-nums"
      >
        <Star :size="14" class="fill-amber text-amber" aria-hidden="true" />
        <span>{{ publicData.diemDanhGiaTrungBinh }} / 5</span>
        <span class="font-normal">({{ publicData.soLuotDanhGia }} đánh giá)</span>
      </span>
      <span
        v-else-if="publicData"
        class="rounded-full bg-subtle px-3 py-1 text-xs font-medium text-muted"
      >
        Chưa có đánh giá
      </span>
    </div>

    <UiAlert v-if="errorMessage" variant="danger" :message="errorMessage" />
    <UiAlert v-if="actionSuccess" variant="success" :message="actionSuccess" />
    <UiAlert v-if="actionError" variant="danger" :message="actionError" />

    <!-- Summary & Star Distribution -->
    <div v-if="publicData" class="grid gap-5 sm:grid-cols-12 items-center">
      <div class="sm:col-span-4 rounded-xl border border-border/80 bg-canvas p-4 text-center space-y-1.5">
        <template v-if="publicData.soLuotDanhGia > 0">
          <p class="text-3xl font-bold text-navy tabular-nums">
            {{ publicData.diemDanhGiaTrungBinh }}
          </p>
          <div class="flex items-center justify-center gap-1" aria-hidden="true">
            <Star
              v-for="s in 5"
              :key="s"
              :size="15"
              :class="
                s <= Math.round(publicData.diemDanhGiaTrungBinh || 0)
                  ? 'fill-amber text-amber'
                  : 'text-slate-300'
              "
            />
          </div>
          <p class="text-xs text-muted tabular-nums">{{ publicData.soLuotDanhGia }} lượt đánh giá công khai</p>
        </template>
        <template v-else>
          <p class="text-sm font-semibold text-navy">Chưa có đánh giá</p>
          <p class="text-xs text-muted">
            Điểm đánh giá sẽ hiển thị khi có học viên đủ điều kiện gửi nhận xét.
          </p>
        </template>
      </div>

      <div class="sm:col-span-8 space-y-2">
        <button
          v-for="s in [5, 4, 3, 2, 1]"
          :key="s"
          type="button"
          :aria-pressed="selectedStarFilter === s"
          class="flex w-full items-center gap-2.5 rounded-lg px-2 py-1 text-xs transition-colors hover:bg-subtle focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal/40"
          :class="selectedStarFilter === s ? 'bg-teal/10 font-semibold text-navy' : 'text-slate-600'"
          @click="selectFilter(s)"
        >
          <span class="w-12 shrink-0 text-left tabular-nums">{{ s }} sao</span>
          <div class="h-2 flex-1 overflow-hidden rounded-full bg-subtle">
            <div class="h-full rounded-full bg-amber transition-all" :style="{ width: `${starPercent(s)}%` }" />
          </div>
          <span class="w-10 shrink-0 text-right tabular-nums text-muted">
            {{ publicData.phanBoSao?.[String(s)] || 0 }}
          </span>
        </button>
      </div>
    </div>

    <!-- Learner Own Review & Eligibility Box -->
    <div
      v-if="isLearner && eligibility"
      class="rounded-xl border border-border bg-canvas p-4 sm:p-5 space-y-4"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="text-sm font-bold text-navy">Đánh giá của bạn</h3>
        <span class="text-xs font-medium text-slate-600 tabular-nums">
          Tiến độ hợp lệ: {{ eligibility.soBaiHocHoanThanh }}/{{ eligibility.tongSoBaiHoc }} bài ({{
            eligibility.phanTramHoanThanh
          }}%)
        </span>
      </div>

      <!-- Existing VISIBLE review view -->
      <div
        v-if="eligibility.danhGiaCuaToi && eligibility.danhGiaCuaToi.trangThai === 'VISIBLE' && !isEditing"
        class="space-y-3"
      >
        <div class="flex items-center gap-2">
          <div class="flex items-center gap-0.5" aria-hidden="true">
            <Star
              v-for="s in 5"
              :key="s"
              :size="15"
              :class="s <= eligibility.danhGiaCuaToi.soSao ? 'fill-amber text-amber' : 'text-slate-300'"
            />
          </div>
          <span class="text-xs font-semibold text-navy">
            {{ STAR_LABELS[eligibility.danhGiaCuaToi.soSao] }}
          </span>
          <span class="text-xs text-muted">· {{ formatDate(eligibility.danhGiaCuaToi.ngayCapNhat) }}</span>
        </div>
        <p v-if="eligibility.danhGiaCuaToi.noiDung" class="whitespace-pre-line text-sm text-slate-700">
          {{ eligibility.danhGiaCuaToi.noiDung }}
        </p>
        <div class="flex flex-wrap items-center gap-2">
          <button
            v-if="eligibility.coTheChinhSua"
            type="button"
            class="ui-button ui-button--outline ui-button--sm"
            @click="startEdit"
          >
            Chỉnh sửa đánh giá
          </button>
          <button
            v-if="eligibility.coTheGo"
            type="button"
            class="ui-button ui-button--outline ui-button--sm text-danger border-danger/30 hover:bg-danger/5 inline-flex items-center gap-1"
            :disabled="removing"
            @click="handleRemove"
          >
            <Trash2 :size="13" aria-hidden="true" />
            <span>{{ removing ? 'Đang gỡ...' : 'Gỡ đánh giá' }}</span>
          </button>
        </div>
        <p v-if="!eligibility.coTheChinhSua && eligibility.lyDoChuaDuDieuKien" class="text-xs text-amber-dark">
          {{ eligibility.lyDoChuaDuDieuKien }}
        </p>
      </div>

      <!-- Inline Create / Edit Form -->
      <form
        v-else-if="eligibility.coTheTaoMoi || (eligibility.coTheChinhSua && isEditing)"
        class="space-y-4"
        @submit.prevent="submitReview"
      >
        <div class="space-y-1.5">
          <p class="text-xs font-semibold text-navy">Chọn mức độ hài lòng (bắt buộc)</p>
          <div class="flex flex-wrap items-center gap-2" role="radiogroup" aria-label="Chọn số sao đánh giá">
            <button
              v-for="s in 5"
              :key="s"
              type="button"
              role="radio"
              :aria-checked="formStars === s"
              :aria-label="`${s} sao - ${STAR_LABELS[s]}`"
              class="rounded-lg p-1.5 transition-transform hover:scale-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
              @mouseenter="hoverStars = s"
              @mouseleave="hoverStars = 0"
              @click="formStars = s"
            >
              <Star
                :size="24"
                :class="s <= activeStarDisplay ? 'fill-amber text-amber' : 'text-slate-300'"
                aria-hidden="true"
              />
            </button>
            <span v-if="activeStarDisplay" class="text-xs font-semibold text-navy">
              {{ activeStarDisplay }}/5 — {{ STAR_LABELS[activeStarDisplay] }}
            </span>
          </div>
        </div>

        <div class="space-y-1.5">
          <label :for="`review-comment-${courseId}`" class="block text-xs font-semibold text-navy">
            Nhận xét của bạn (không bắt buộc, tối đa 2.000 ký tự)
          </label>
          <textarea
            :id="`review-comment-${courseId}`"
            v-model="formComment"
            rows="3"
            maxlength="2000"
            placeholder="Chia sẻ cảm nhận thực tế về chất lượng bài giảng, ví dụ minh họa hoặc bài thực hành..."
            class="w-full rounded-xl border border-border bg-surface p-3 text-sm text-navy focus:border-teal focus:outline-none"
          />
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button
            type="submit"
            class="ui-button ui-button--primary ui-button--sm"
            :disabled="submitting || formStars < 1"
          >
            {{ submitting ? 'Đang gửi...' : isEditing ? 'Cập nhật đánh giá' : 'Gửi đánh giá' }}
          </button>
          <button
            v-if="isEditing"
            type="button"
            class="ui-button ui-button--outline ui-button--sm"
            @click="cancelEdit"
          >
            Hủy
          </button>
        </div>
      </form>

      <!-- Not eligible explanation -->
      <div v-else class="space-y-2 text-xs text-slate-600">
        <p>{{ eligibility.lyDoChuaDuDieuKien }}</p>
        <div v-if="eligibility.tongSoBaiHoc > 0" class="h-2 w-full max-w-xs overflow-hidden rounded-full bg-subtle">
          <div
            class="h-full rounded-full bg-teal"
            :style="{ width: `${Math.min(100, eligibility.phanTramHoanThanh)}%` }"
          />
        </div>
      </div>
    </div>

    <!-- Star Filter Chips -->
    <div v-if="selectedStarFilter" class="flex items-center gap-2 text-xs">
      <span class="text-muted">Đang lọc:</span>
      <span class="rounded-full bg-teal/10 px-2.5 py-0.5 font-semibold text-teal-dark">
        {{ selectedStarFilter }} sao
      </span>
      <button type="button" class="text-teal hover:underline" @click="selectFilter(selectedStarFilter)">
        Xem tất cả
      </button>
    </div>

    <!-- Public Review List -->
    <div v-if="loading && !publicData" class="py-4 text-xs text-muted">Đang tải đánh giá...</div>
    <p v-else-if="!publicData?.items?.length" class="py-4 text-sm text-muted">
      {{ selectedStarFilter ? `Chưa có đánh giá ${selectedStarFilter} sao nào.` : 'Chưa có nhận xét nào được hiển thị.' }}
    </p>
    <ul v-else class="divide-y divide-border/70">
      <li v-for="item in publicData.items" :key="item.maDanhGia" class="py-4 space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <span class="text-sm font-bold text-navy">{{ item.tenHienThiHocVien }}</span>
            <div class="flex items-center gap-0.5" aria-hidden="true">
              <Star
                v-for="s in 5"
                :key="s"
                :size="13"
                :class="s <= item.soSao ? 'fill-amber text-amber' : 'text-slate-300'"
              />
            </div>
          </div>
          <span class="text-xs text-muted tabular-nums">{{ formatDate(item.ngayTao) }}</span>
        </div>

        <p v-if="item.noiDung" class="whitespace-pre-line text-sm leading-relaxed text-slate-700">
          {{ item.noiDung }}
        </p>

        <div
          v-if="item.phanHoiNhaPhatTrien"
          class="ml-3 rounded-xl border-l-2 border-teal bg-subtle/60 px-3.5 py-2.5 text-xs space-y-1"
        >
          <div class="flex items-center gap-1.5 font-semibold text-teal-dark">
            <MessageSquare :size="12" aria-hidden="true" />
            <span>Phản hồi từ Nhà phát triển khóa học</span>
            <span v-if="item.ngayPhanHoi" class="font-normal text-muted">
              · {{ formatDate(item.ngayPhanHoi) }}
            </span>
          </div>
          <p class="whitespace-pre-line text-slate-700">{{ item.phanHoiNhaPhatTrien }}</p>
        </div>
      </li>
    </ul>

    <!-- Pagination -->
    <div v-if="totalPages > 1" class="flex items-center justify-end gap-2 pt-2 text-xs">
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm"
        :disabled="page <= 1"
        @click="goPage(page - 1)"
      >
        Trang trước
      </button>
      <span class="text-muted tabular-nums">Trang {{ page }} / {{ totalPages }}</span>
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm"
        :disabled="page >= totalPages"
        @click="goPage(page + 1)"
      >
        Trang sau
      </button>
    </div>
  </section>
</template>
