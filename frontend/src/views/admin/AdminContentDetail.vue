<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ArrowLeft, BookOpen, CheckCircle2, Clock, Eye, EyeOff, FileText, Layers, User } from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import api from '@/service/api'
import { formatDateTimeVi } from '@/service/adminPhase3ApiService'
import { formatCourseLevel } from '@/utils/courseDisplay'

const route = useRoute()
const resource = computed(() => route.meta.adminResource)
const course = ref(null)
const loading = ref(false)
const busyVisibility = ref(false)
const errorMessage = ref('')
const feedbackMessage = ref('')

const ASSIGNMENT_STATUS_LABELS = {
  ASSIGNED: 'Chờ tiếp nhận',
  ACCEPTED: 'Đang kiểm duyệt',
  IN_PROGRESS: 'Đang kiểm duyệt',
  COMPLETED: 'Hoàn thành',
  DECLINED: 'Từ chối',
  EXPIRED: 'Hết hạn tiếp nhận',
  CANCELLED: 'Đã thu hồi',
}

function formatPrice(value) {
  if (value === null || value === undefined || Number(value) <= 0) return 'Miễn phí'
  return `${new Intl.NumberFormat('vi-VN').format(Number(value))} đ`
}

async function loadCourse() {
  course.value = null
  errorMessage.value = ''
  feedbackMessage.value = ''
  if (resource.value !== 'courses') {
    errorMessage.value = 'Hiện chỉ hỗ trợ xem chi tiết khóa học tại trang này.'
    return
  }
  loading.value = true
  try {
    const { data } = await api.get(`/admin/courses/${route.params.id}`)
    course.value = data
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải thông tin chi tiết khóa học.'
  } finally {
    loading.value = false
  }
}

async function toggleVisibility() {
  if (!course.value || course.value.trangThaiDuyet !== 'APPROVED' || busyVisibility.value) return
  const next = course.value.trangThaiHienThi === 'VISIBLE' ? 'HIDDEN' : 'VISIBLE'
  const confirmed = window.confirm(
    next === 'HIDDEN'
      ? `Ẩn khóa học “${course.value.tieuDe}” khỏi danh mục công khai và gợi ý?`
      : `Hiển thị công khai lại khóa học “${course.value.tieuDe}”?`,
  )
  if (!confirmed) return
  busyVisibility.value = true
  errorMessage.value = ''
  feedbackMessage.value = ''
  try {
    const { data } = await api.patch(`/admin/courses/${course.value.maKhoaHoc}/visibility`, {
      trangThaiHienThi: next,
    })
    course.value.trangThaiHienThi = data.trangThaiHienThi
    feedbackMessage.value =
      next === 'HIDDEN'
        ? 'Đã ẩn khóa học khỏi danh mục công khai và hệ thống gợi ý.'
        : 'Đã hiển thị công khai lại khóa học.'
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể cập nhật trạng thái hiển thị.'
  } finally {
    busyVisibility.value = false
  }
}

watch(() => [route.params.id, resource.value], loadCourse, { immediate: true })
</script>

<template>
  <main class="max-w-5xl space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <RouterLink
        :to="{ name: resource === 'courses' ? 'admin-courses' : 'admin-dashboard' }"
        class="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-dark hover:underline"
      >
        <ArrowLeft :size="15" aria-hidden="true" />
        <span>Quay lại danh sách</span>
      </RouterLink>

      <UiButton
        v-if="course && course.trangThaiDuyet === 'APPROVED'"
        size="sm"
        variant="outline"
        :loading="busyVisibility"
        @click="toggleVisibility"
      >
        <EyeOff v-if="course.trangThaiHienThi === 'VISIBLE'" :size="14" aria-hidden="true" />
        <Eye v-else :size="14" aria-hidden="true" />
        <span>{{ course.trangThaiHienThi === 'VISIBLE' ? 'Ẩn khóa học' : 'Hiển thị công khai' }}</span>
      </UiButton>
    </div>

    <UiAlert v-if="errorMessage" variant="danger" :message="errorMessage" dismissible @dismiss="errorMessage = ''" />
    <UiAlert v-if="feedbackMessage" variant="success" :message="feedbackMessage" dismissible @dismiss="feedbackMessage = ''" />

    <div v-if="loading" class="rounded-2xl border border-border bg-surface p-6">
      <UiSkeleton variant="rect" height="220px" rounded="0.75rem" />
    </div>

    <template v-else-if="course">
      <!-- Summary Header Card -->
      <section class="rounded-2xl border border-border bg-surface p-6 shadow-xs">
        <div class="flex flex-col gap-5 sm:flex-row">
          <UiCourseCover
            :source="course.hinhAnh"
            :alt="`Ảnh bìa ${course.tieuDe || 'khóa học'}`"
            loading="eager"
            class="h-36 w-full rounded-xl sm:w-56"
          />
          <div class="min-w-0 flex-1 space-y-3">
            <div class="flex flex-wrap items-center gap-2">
              <span class="rounded-md bg-subtle px-2 py-0.5 font-mono text-xs font-semibold text-navy">
                Chi tiết khóa học
              </span>
              <UiStatusBadge :status="course.trangThaiDuyet" />
              <UiStatusBadge :tone="course.trangThaiHienThi === 'VISIBLE' ? 'success' : 'neutral'">
                {{ course.trangThaiHienThi === 'VISIBLE' ? 'Đang công khai' : 'Đã ẩn' }}
              </UiStatusBadge>
            </div>
            <h1 class="font-display text-2xl font-bold tracking-tight text-navy">
              {{ course.tieuDe || 'Chưa có tiêu đề' }}
            </h1>
            <p class="whitespace-pre-line text-sm leading-relaxed text-slate-600">
              {{ course.moTa || 'Chưa có mô tả chi tiết.' }}
            </p>
          </div>
        </div>

        <dl class="mt-6 grid gap-4 border-t border-border/80 pt-5 text-xs sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <dt class="text-slate-500">Danh mục</dt>
            <dd class="mt-1 font-semibold text-navy">{{ course.tenDanhMuc || `Danh mục #${course.maDanhMuc || '—'}` }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Nhà phát triển khóa học</dt>
            <dd class="mt-1 font-semibold text-navy">{{ course.tenNhaCungCap || '—' }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Học phí / Trình độ</dt>
            <dd class="mt-1 font-semibold text-navy">{{ formatPrice(course.gia) }} · {{ formatCourseLevel(course.trinhDo) }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Quy mô &amp; Thời lượng</dt>
            <dd class="mt-1 font-semibold text-navy">
              {{ course.soLuongBaiHoc ?? 0 }} bài học
              <span v-if="course.thoiLuong"> · {{ course.thoiLuong }} phút</span>
            </dd>
          </div>
          <div>
            <dt class="text-slate-500">Ngày tạo</dt>
            <dd class="mt-1 font-medium text-ink tabular-nums">{{ formatDateTimeVi(course.ngayTao) }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Cập nhật gần nhất</dt>
            <dd class="mt-1 font-medium text-ink tabular-nums">{{ formatDateTimeVi(course.ngayCapNhat) }}</dd>
          </div>
          <div>
            <dt class="text-slate-500">Chuyên gia phụ trách</dt>
            <dd class="mt-1 font-semibold text-navy">{{ course.chuyenGiaPhanCong || 'Chưa phân công' }}</dd>
          </div>
          <div v-if="course.lyDoChuaPhanCong">
            <dt class="text-slate-500">Lý do chưa phân công</dt>
            <dd class="mt-1 font-medium text-amber-dark">{{ course.lyDoChuaPhanCong }}</dd>
          </div>
        </dl>
      </section>

      <!-- Lessons & Materials -->
      <section class="rounded-2xl border border-border bg-surface p-6 shadow-xs space-y-4">
        <div class="flex items-center gap-2">
          <BookOpen :size="17" class="text-teal" aria-hidden="true" />
          <h2 class="font-display text-base font-bold text-navy">
            Nội dung chương trình học ({{ course.baiHocs?.length || 0 }} bài học)
          </h2>
        </div>

        <p v-if="!course.baiHocs?.length" class="text-sm text-slate-500">
          Khóa học hiện chưa có bài học nào.
        </p>

        <ol v-else class="divide-y divide-border/70 rounded-xl border border-border">
          <li v-for="(lesson, idx) in course.baiHocs" :key="lesson.maBaiHoc" class="p-4 space-y-2">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <p class="text-sm font-semibold text-navy">
                {{ idx + 1 }}. {{ lesson.tieuDe || `Bài học #${lesson.maBaiHoc}` }}
              </p>
              <span v-if="lesson.thoiLuong" class="inline-flex items-center gap-1 text-xs text-slate-500">
                <Clock :size="12" aria-hidden="true" />
                <span>{{ lesson.thoiLuong }} phút</span>
              </span>
            </div>
            <div v-if="lesson.taiLieus?.length" class="flex flex-wrap gap-2 pt-1">
              <span
                v-for="mat in lesson.taiLieus"
                :key="mat.maTaiLieu"
                class="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-2.5 py-1 text-xs text-slate-700"
              >
                <FileText :size="12" class="text-teal" aria-hidden="true" />
                <span>{{ mat.tieuDe || `Tài liệu #${mat.maTaiLieu}` }}</span>
                <span class="text-[10px] text-slate-400">({{ mat.loai || 'Tài liệu' }})</span>
              </span>
            </div>
          </li>
        </ol>
      </section>

      <!-- Review & Assignment History -->
      <div class="grid gap-6 lg:grid-cols-2">
        <section class="rounded-2xl border border-border bg-surface p-6 shadow-xs space-y-3">
          <div class="flex items-center gap-2">
            <CheckCircle2 :size="17" class="text-teal" aria-hidden="true" />
            <h2 class="font-display text-base font-bold text-navy">
              Lịch sử đánh giá kiểm duyệt ({{ course.lichSuDanhGia?.length || 0 }})
            </h2>
          </div>
          <p v-if="!course.lichSuDanhGia?.length" class="text-xs text-slate-500">
            Chưa có lượt đánh giá nào từ chuyên gia.
          </p>
          <ul v-else class="space-y-3">
            <li
              v-for="rev in course.lichSuDanhGia"
              :key="rev.maDanhGia"
              class="rounded-xl border border-border bg-background/60 p-3.5 text-xs space-y-1.5"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="font-semibold text-navy">{{ rev.tenChuyenGia || `Chuyên gia #${rev.maChuyenGia}` }}</span>
                <UiStatusBadge :status="rev.trangThai" />
              </div>
              <p v-if="rev.noiDungDanhGia" class="text-slate-700">{{ rev.noiDungDanhGia }}</p>
              <p v-if="rev.ghiChu" class="text-slate-500">Ghi chú: {{ rev.ghiChu }}</p>
              <p class="text-[11px] text-slate-400 tabular-nums">{{ formatDateTimeVi(rev.ngayTao) }}</p>
            </li>
          </ul>
        </section>

        <section class="rounded-2xl border border-border bg-surface p-6 shadow-xs space-y-3">
          <div class="flex items-center gap-2">
            <Layers :size="17" class="text-teal" aria-hidden="true" />
            <h2 class="font-display text-base font-bold text-navy">
              Lịch sử phân công ({{ course.lichSuPhanCong?.length || 0 }})
            </h2>
          </div>
          <p v-if="!course.lichSuPhanCong?.length" class="text-xs text-slate-500">
            Chưa có lượt phân công chuyên gia nào được ghi nhận.
          </p>
          <ul v-else class="space-y-3">
            <li
              v-for="pc in course.lichSuPhanCong"
              :key="pc.maPhanCong"
              class="rounded-xl border border-border bg-background/60 p-3.5 text-xs space-y-1"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="inline-flex items-center gap-1 font-semibold text-navy">
                  <User :size="12" aria-hidden="true" />
                  <span>{{ pc.tenChuyenGia || `Chuyên gia #${pc.maChuyenGia}` }}</span>
                </span>
                <span class="rounded bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy">
                  {{ ASSIGNMENT_STATUS_LABELS[pc.trangThai] || 'Chưa xác định' }}
                </span>
              </div>
              <p class="text-[11px] text-slate-500 tabular-nums">
                Phân công lúc {{ formatDateTimeVi(pc.ngayPhanCong) }}
              </p>
              <p v-if="pc.lyDoTuChoi" class="text-danger">Lý do từ chối: {{ pc.lyDoTuChoi }}</p>
              <p v-if="pc.lyDoHuy" class="text-danger">Lý do thu hồi: {{ pc.lyDoHuy }}</p>
            </li>
          </ul>
        </section>
      </div>
    </template>
  </main>
</template>
