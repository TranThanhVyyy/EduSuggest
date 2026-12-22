<script setup>
import { computed, onMounted, ref } from 'vue'
import { ArrowLeft, BookOpen, FileText, FileVideo, Pencil, RotateCcw, Send } from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import AdminModal from '@/components/admin/AdminModal.vue'
import ToastMessage from '@/components/reviewer/ToastMessage.vue'
import {
  PROVIDER_STATUS,
  PROVIDER_STATUS_LABELS,
} from '@/service/providerApiService'
import { loadProviderCourse, loadProviderReviews, mapProviderReview, providerErrorMessage, reopenProviderCourseForRevision, submitProviderCourseRecord } from '@/service/providerApiService'
import { openMaterialFile } from '@/service/materialFileService'

const route = useRoute()
const router = useRouter()
const courseId = String(route.params.id)
const loadError = ref('')
const course = ref(null)
const timeline = ref([])
const submitConfirmOpen = ref(false)
const reopenConfirmOpen = ref(false)
const modalError = ref('')
const reopenError = ref('')
const toastMessage = ref('')
const isSubmitting = ref(false)
const isReopening = ref(false)
const openingMaterialId = ref('')

async function openCourseMaterial(material) {
  openingMaterialId.value = String(material.id)
  loadError.value = ''
  try {
    await openMaterialFile({ id: material.id, fileUrl: material.fileUrl, title: material.title })
  } catch (error) {
    loadError.value = providerErrorMessage(error, 'Không thể mở tệp tài liệu.')
  } finally {
    openingMaterialId.value = ''
  }
}

async function refreshCourse() {
  try {
    course.value = await loadProviderCourse(courseId)
    const reviews = await loadProviderReviews(courseId)
    const mappedReviews = reviews.map(mapProviderReview)
    const latestReview = mappedReviews[0]
    if (latestReview) {
      course.value.reviewFeedback = latestReview.feedback
    }
    timeline.value = mappedReviews.map((review) => ({ action: review.action, detail: review.feedback, createdAt: review.createdAt }))
  } catch (error) {
    loadError.value = providerErrorMessage(error, 'Không thể tải thông tin khóa học từ hệ thống.')
  }
}

onMounted(refreshCourse)

const isEditable = computed(() => course.value && [
  PROVIDER_STATUS.draft,
  PROVIDER_STATUS.changesRequested,
].includes(course.value.status))
const isApproved = computed(() => course.value?.status === PROVIDER_STATUS.approved)
const canSubmit = computed(() => isEditable.value && Boolean(course.value?.title && course.value?.categoryId && lessonCount.value))
const hasActiveLearners = computed(() => Number(course.value?.studentCount || 0) > 0)
const lessonCount = computed(() => course.value?.lessons.length || 0)

function formatDate(value) {
  if (!value) return 'Chưa có dữ liệu'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? 'Chưa có dữ liệu' : new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

function formatPrice(value) {
  if (value === null || value === undefined || value === '') return 'Chưa đặt giá'
  const n = Number(value)
  if (!Number.isFinite(n) || n <= 0) return 'Miễn phí'
  return `${Math.round(n).toLocaleString('vi-VN')} ₫`
}

function statusClass(status) {
  if (status === PROVIDER_STATUS.approved) return 'bg-accent/10 text-accent'
  if (status === PROVIDER_STATUS.pending) return 'bg-primary/10 text-primary'
  if ([PROVIDER_STATUS.rejected, PROVIDER_STATUS.changesRequested].includes(status)) return 'bg-slate-100 text-navy'
  return 'bg-background text-muted'
}

async function confirmSubmit() {
  if (isSubmitting.value) return
  isSubmitting.value = true
  modalError.value = ''
  try {
    await submitProviderCourseRecord(courseId)
    await refreshCourse()
    toastMessage.value = 'Đã gửi khóa học và cập nhật trạng thái mới nhất.'
    submitConfirmOpen.value = false
  } catch (error) {
    modalError.value = providerErrorMessage(error, 'Không thể gửi kiểm duyệt.')
  } finally {
    isSubmitting.value = false
  }
}

async function confirmReopen() {
  if (isReopening.value) return
  isReopening.value = true
  reopenError.value = ''
  try {
    await reopenProviderCourseForRevision(courseId)
    await refreshCourse()
    toastMessage.value = 'Đã mở lại khóa học để cập nhật và tạm ngừng đăng ký/mua mới.'
    reopenConfirmOpen.value = false
  } catch (error) {
    reopenError.value = providerErrorMessage(error, 'Không thể mở lại khóa học để cập nhật.')
  } finally {
    isReopening.value = false
  }
}
</script>

<template>
  <div v-if="loadError" class="rounded-2xl border border-slate-200 bg-white p-6">
    <h2 class="text-xl font-bold text-navy">Không tìm thấy khóa học</h2>
    <p class="mt-2 text-sm text-muted">{{ loadError }}</p>
    <RouterLink :to="{ name: 'provider-courses' }" class="mt-4 inline-flex text-sm font-semibold text-primary hover:underline">Quay lại danh sách</RouterLink>
  </div>
  <div v-else-if="course" class="space-y-5">
    <section class="flex flex-wrap items-start justify-between gap-4">
      <div class="flex min-w-0 items-start gap-4">
        <img v-if="course.coverImageUrl" :src="course.coverImageUrl" :alt="`Ảnh đại diện ${course.title}`" class="size-20 shrink-0 rounded-xl object-cover sm:size-28">
        <span v-else class="flex size-20 shrink-0 items-center justify-center rounded-xl bg-white text-muted sm:size-28"><BookOpen :size="28" aria-hidden="true" /></span>
        <div class="min-w-0">
          <p class="text-xs font-semibold uppercase tracking-wide text-muted">{{ course.category || 'Chưa chọn danh mục' }} · {{ course.id }}</p>
          <h2 class="mt-2 text-2xl font-bold tracking-tight text-navy">{{ course.title || 'Khóa học chưa đặt tên' }}</h2>
          <p class="mt-2 max-w-3xl text-sm leading-6 text-muted">{{ course.shortDescription || course.description }}</p>
          <span class="mt-3 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold" :class="statusClass(course.status)">{{ PROVIDER_STATUS_LABELS[course.status] || 'Chưa xác định' }}</span>
        </div>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink :to="{ name: 'provider-courses' }" class="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-navy hover:bg-background"><ArrowLeft :size="15" aria-hidden="true" /> Danh sách</RouterLink>
        <RouterLink v-if="isEditable" :to="{ name: 'provider-course-edit', params: { id: course.id } }" class="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-navy hover:bg-background"><Pencil :size="15" aria-hidden="true" /> Chỉnh sửa</RouterLink>
        <button v-if="isEditable" type="button" class="inline-flex items-center gap-2 rounded-xl bg-primary px-3 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50" :disabled="!canSubmit" @click="submitConfirmOpen = true"><Send :size="15" aria-hidden="true" /> Gửi kiểm duyệt</button>
        <button v-if="isApproved" type="button" class="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-navy hover:bg-background" @click="reopenError = ''; reopenConfirmOpen = true"><RotateCcw :size="15" aria-hidden="true" /> Mở lại để cập nhật</button>
      </div>
    </section>

    <section class="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
      <article class="rounded-xl border border-slate-200 bg-white p-4"><p class="text-xs text-muted">Học phí</p><p class="mt-1 text-sm font-bold text-navy tabular-nums">{{ formatPrice(course.price) }}</p></article>
      <article class="rounded-xl border border-slate-200 bg-white p-4">
        <p class="text-xs text-muted">{{ Number(course.price || 0) > 0 ? 'Lượt mua' : 'Học viên' }}</p>
        <p class="mt-1 text-sm font-bold text-teal-dark tabular-nums">
          {{ Number(course.price || 0) > 0 ? `${(course.buyerCount ?? 0).toLocaleString('vi-VN')} lượt mua` : `${(course.studentCount ?? 0).toLocaleString('vi-VN')} học viên` }}
        </p>
      </article>
      <article class="rounded-xl border border-slate-200 bg-white p-4"><p class="text-xs text-muted">Nội dung</p><p class="mt-1 text-sm font-semibold text-navy tabular-nums">{{ lessonCount }} bài học</p></article>
      <article class="rounded-xl border border-slate-200 bg-white p-4"><p class="text-xs text-muted">Trạng thái hiển thị</p><p class="mt-1 text-sm font-semibold text-navy">{{ course.status === PROVIDER_STATUS.approved ? (course.visibility ? (course.visibility === 'VISIBLE' ? 'Đang hiển thị' : 'Đã ẩn') : 'Chưa có dữ liệu') : 'Chưa công khai' }}</p></article>
      <article class="rounded-xl border border-slate-200 bg-white p-4"><p class="text-xs text-muted">Tạo ngày</p><p class="mt-1 text-sm font-semibold text-navy tabular-nums">{{ formatDate(course.createdAt) }}</p></article>
    </section>

    <section class="grid gap-5 xl:grid-cols-[minmax(0,1.4fr)_minmax(280px,0.6fr)]">
      <div class="space-y-5">
        <article class="rounded-2xl border border-border bg-surface p-5 sm:p-6">
          <h3 class="text-lg font-bold text-navy">Thông tin khóa học</h3>
          <p class="mt-3 whitespace-pre-line break-words text-sm leading-6 text-muted">{{ course.description || 'Chưa có mô tả chi tiết.' }}</p>
          <dl class="mt-5 grid gap-x-8 md:grid-cols-2">
            <div class="min-w-0 border-t border-border py-4">
              <dt class="text-sm font-semibold text-navy">Mục tiêu</dt>
              <dd class="mt-1.5 max-w-prose whitespace-pre-line break-words text-sm leading-6 text-muted">{{ course.objectives || 'Chưa có dữ liệu.' }}</dd>
            </div>
            <div class="min-w-0 border-t border-border py-4">
              <dt class="text-sm font-semibold text-navy">Đối tượng học viên</dt>
              <dd class="mt-1.5 max-w-prose whitespace-pre-line break-words text-sm leading-6 text-muted">{{ course.audience || 'Chưa có dữ liệu.' }}</dd>
            </div>
            <div class="min-w-0 border-t border-border py-4 md:pb-0">
              <dt class="text-sm font-semibold text-navy">Kiến thức đầu vào</dt>
              <dd class="mt-1.5 max-w-prose whitespace-pre-line break-words text-sm leading-6 text-muted">{{ course.prerequisites || 'Chưa có dữ liệu.' }}</dd>
            </div>
            <div class="min-w-0 border-t border-border pt-4">
              <dt class="text-sm font-semibold text-navy">Kết quả đạt được</dt>
              <dd class="mt-1.5 max-w-prose whitespace-pre-line break-words text-sm leading-6 text-muted">{{ course.outcomes || 'Chưa có dữ liệu.' }}</dd>
            </div>
          </dl>
        </article>

        <article class="rounded-2xl border border-slate-200 bg-white p-5">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div><h3 class="text-lg font-bold text-navy">Bài học</h3><p class="mt-1 text-xs text-muted">{{ course.estimatedDuration || 'Chưa có thời lượng dự kiến' }}</p></div>
            <RouterLink :to="{ name: 'provider-lessons', params: { id: course.id } }" class="text-sm font-semibold text-primary hover:underline">Quản lý bài học</RouterLink>
          </div>
          <div v-if="course.lessons.length" class="mt-4 space-y-3">
            <details v-for="(lesson, index) in course.lessons" :key="lesson.id" class="rounded-xl border border-slate-200 p-4" :open="index === 0">
              <summary class="cursor-pointer font-semibold text-navy">{{ index + 1 }}. {{ lesson.title }}</summary>
              <p class="mt-2 whitespace-pre-line text-sm leading-6 text-navy">{{ lesson.content || 'Chưa có nội dung văn bản.' }}</p>
              <a v-if="lesson.video?.url" :href="lesson.video.url" target="_blank" rel="noopener noreferrer" class="mt-2 inline-flex items-center gap-2 text-xs font-semibold text-primary hover:underline"><FileVideo :size="14" aria-hidden="true" /> Mở video</a>
              <span class="mt-2 block text-xs text-muted">{{ lesson.duration || 'Chưa có thời lượng' }}</span>
            </details>
          </div>
          <p v-else class="mt-4 rounded-xl border border-dashed border-slate-200 p-4 text-sm text-muted">Khóa học chưa có bài học.</p>
        </article>

        <article class="rounded-2xl border border-slate-200 bg-white p-5">
          <div class="flex items-center justify-between gap-3">
            <div><h3 class="text-lg font-bold text-navy">Tài liệu đính kèm</h3></div>
            <RouterLink :to="{ name: 'provider-materials', params: { id: course.id } }" class="text-sm font-semibold text-primary hover:underline">Quản lý tài liệu</RouterLink>
          </div>
          <ul v-if="course.materials.length" class="mt-4 divide-y divide-slate-100">
            <li v-for="material in course.materials" :key="material.id" class="flex flex-wrap items-center justify-between gap-2 py-3">
              <span class="flex min-w-0 items-center gap-2"><FileText :size="16" class="shrink-0 text-muted" aria-hidden="true" /><span class="truncate text-sm font-semibold text-navy">{{ material.title }}</span></span>
              <button v-if="material.fileUrl" type="button" class="text-xs font-semibold text-primary hover:underline" @click="openCourseMaterial(material)">{{ openingMaterialId === String(material.id) ? 'Đang mở…' : 'Mở tệp' }}</button>
              <span v-else class="text-xs text-muted">Chưa có tệp xem trước</span>
            </li>
          </ul>
          <p v-else class="mt-4 text-sm text-muted">Chưa có tài liệu đính kèm.</p>
        </article>
      </div>

      <aside class="space-y-5">
        <article class="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 class="font-bold text-navy">Tiến trình kiểm duyệt</h3>
          <p class="mt-1 text-xs text-muted">Chuyên gia phụ trách: {{ course.reviewerName || 'Chưa phân công' }}</p>
          <ol class="mt-4 space-y-4">
            <li v-for="(entry, index) in timeline" :key="`${entry.action}-${index}`" class="flex gap-3">
              <span class="mt-1 size-2.5 shrink-0 rounded-full" :class="index === timeline.length - 1 ? 'bg-primary' : 'bg-slate-300'"></span>
              <div><p class="text-sm font-semibold text-navy">{{ entry.action }}</p><p v-if="entry.detail" class="mt-1 text-xs text-muted">{{ entry.detail }}</p><p class="mt-1 text-xs text-muted">{{ formatDate(entry.createdAt) }}</p></div>
            </li>
          </ol>
          <p v-if="!timeline.length" class="mt-4 text-sm text-muted">Chưa có lịch sử kiểm duyệt.</p>
        </article>

        <article v-if="[PROVIDER_STATUS.rejected, PROVIDER_STATUS.changesRequested].includes(course.status)" class="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 class="font-bold text-navy">Phản hồi chuyên gia</h3>
          <p class="mt-2 whitespace-pre-line text-sm leading-6 text-muted">{{ course.reviewFeedback || 'Chưa có nhận xét cho khóa học này.' }}</p>
          <RouterLink :to="{ name: 'provider-course-feedback', params: { id: course.id } }" class="mt-3 inline-flex text-sm font-semibold text-primary hover:underline">Xem phản hồi</RouterLink>
        </article>

        <article class="rounded-2xl border border-primary/15 bg-primary/5 p-5">
          <h3 class="font-bold text-navy">Quản lý nội dung</h3>
          <div class="mt-3 flex flex-wrap gap-2">
            <RouterLink :to="{ name: 'provider-videos', params: { id: course.id } }" class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-navy hover:bg-background">Video</RouterLink>
            <RouterLink :to="{ name: 'provider-materials', params: { id: course.id } }" class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-navy hover:bg-background">Tài liệu</RouterLink>
            <RouterLink :to="{ name: 'provider-reviews' }" class="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-navy hover:bg-background">Theo dõi kiểm duyệt</RouterLink>
          </div>
          <p class="mt-3 text-xs leading-5 text-muted">Khóa học chỉ hiển thị công khai sau khi được Chuyên gia phê duyệt và Quản trị viên kích hoạt hiển thị.</p>
        </article>
      </aside>
    </section>

    <AdminModal
      :open="submitConfirmOpen"
      mode="confirm"
      title="Xác nhận gửi kiểm duyệt"
      :description="course.title"
      confirm-label="Gửi kiểm duyệt"
      :error="modalError"
      @close="submitConfirmOpen = false"
      @confirm="confirmSubmit"
    >
      <p>Khóa học sẽ được chuyển sang trạng thái chờ kiểm duyệt. Nhà phát triển khóa học không thể tự phê duyệt hoặc công khai nội dung.</p>
    </AdminModal>
    <AdminModal
      :open="reopenConfirmOpen"
      mode="confirm"
      title="Mở lại khóa học để cập nhật"
      :description="course.title"
      confirm-label="Mở lại để chỉnh sửa"
      :confirm-disabled="hasActiveLearners || isReopening"
      :error="reopenError"
      @close="reopenConfirmOpen = false"
      @confirm="confirmReopen"
    >
      <template v-if="hasActiveLearners">
        <p class="font-semibold text-amber-900">
          Không thể mở lại khóa học đã có {{ course.studentCount }} học viên đang theo học.
        </p>
        <p class="mt-1.5 text-slate-700">
          Theo quy định bảo toàn dữ liệu, hệ thống không cho phép chỉnh sửa trực tiếp khóa học đã có học viên để tránh ảnh hưởng quyền học, lịch sử học tập và không hiển thị nội dung chưa kiểm duyệt. Vui lòng tạo khóa học mới nếu bạn muốn phát hành phiên bản cập nhật.
        </p>
      </template>
      <p v-else>Khóa học sẽ tạm ẩn khỏi danh mục công khai (tạm ngừng đăng ký và mua mới) và chuyển sang trạng thái cần chỉnh sửa để bạn cập nhật nội dung, sau đó gửi Chuyên gia kiểm duyệt lại và Quản trị viên công khai lại. Chỉ áp dụng an toàn khi khóa học chưa có học viên đang theo học hoặc đơn hàng chưa hết hạn.</p>
    </AdminModal>
    <ToastMessage :message="toastMessage" @close="toastMessage = ''" />
  </div>
</template>
