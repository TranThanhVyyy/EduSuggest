<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { Eye, EyeOff, RefreshCw, Search, X } from 'lucide-vue-next'
import PaginationControls from '@/components/reviewer/PaginationControls.vue'
import { formatCourseLevel } from '@/utils/courseDisplay'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import UiStatusBadge from '@/components/ui/UiStatusBadge.vue'
import UiCourseCover from '@/components/ui/UiCourseCover.vue'
import api from '@/service/api'

const courses = ref([])
const loading = ref(true)
const errorMessage = ref('')
const successMessage = ref('')
const search = ref('')
const visibilityFilter = ref('')

const confirmModal = reactive({
  open: false,
  course: null,
  nextVisibility: 'HIDDEN',
  submitting: false,
})

const filteredCourses = computed(() => {
  const q = search.value.trim().toLocaleLowerCase('vi')
  return courses.value.filter((course) => {
    if (visibilityFilter.value && course.trangThaiHienThi !== visibilityFilter.value) {
      return false
    }
    if (!q) return true
    const hay = [
      String(course.maKhoaHoc),
      course.tieuDe || '',
      course.tenDanhMuc || '',
      course.tenNhaCungCap || '',
    ]
      .join(' ')
      .toLocaleLowerCase('vi')
    return hay.includes(q)
  })
})

const publicCount = computed(() => courses.value.filter((c) => c.trangThaiHienThi === 'VISIBLE').length)
const hiddenCount = computed(() => courses.value.filter((c) => c.trangThaiHienThi !== 'VISIBLE').length)

const currentPage = ref(1)
const pageSize = ref(10)
const totalPages = computed(() => Math.max(1, Math.ceil(filteredCourses.value.length / pageSize.value)))
const paginatedCourses = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredCourses.value.slice(start, start + pageSize.value)
})
watch([search, visibilityFilter, pageSize], () => { currentPage.value = 1 })
watch(totalPages, (pages) => { if (currentPage.value > pages) currentPage.value = pages })

function formatPrice(value) {
  if (value === null || value === undefined || Number(value) <= 0) return 'Miễn phí'
  return `${new Intl.NumberFormat('vi-VN').format(Number(value))} đ`
}

async function loadCourses() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await api.get('/admin/courses')
    courses.value = (Array.isArray(data) ? data : []).filter(
      (course) => course.trangThaiDuyet === 'APPROVED',
    )
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể tải danh sách khóa học đã phê duyệt.'
  } finally {
    loading.value = false
  }
}

function askToggleVisibility(course) {
  confirmModal.course = course
  confirmModal.nextVisibility = course.trangThaiHienThi === 'VISIBLE' ? 'HIDDEN' : 'VISIBLE'
  confirmModal.submitting = false
  confirmModal.open = true
}

async function confirmToggleVisibility() {
  if (!confirmModal.course || confirmModal.submitting) return
  confirmModal.submitting = true
  errorMessage.value = ''
  successMessage.value = ''
  const target = confirmModal.course
  const next = confirmModal.nextVisibility
  try {
    const { data } = await api.patch(`/admin/courses/${target.maKhoaHoc}/visibility`, {
      trangThaiHienThi: next,
    })
    Object.assign(target, data)
    successMessage.value =
      next === 'HIDDEN'
        ? `Đã ẩn khóa học “${target.tieuDe}” khỏi danh mục công khai và hệ thống gợi ý.`
        : `Đã hiển thị công khai lại khóa học “${target.tieuDe}”.`
    confirmModal.open = false
  } catch (error) {
    errorMessage.value = error.response?.data?.detail || 'Không thể cập nhật trạng thái hiển thị khóa học.'
    confirmModal.open = false
  } finally {
    confirmModal.submitting = false
  }
}

onMounted(loadCourses)
</script>

<template>
  <main class="space-y-6">
    <header class="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.08em] text-teal">Quản lý nội dung</p>
        <h1 class="mt-1 font-display text-2xl font-bold tracking-tight text-navy">Trạng thái hiển thị khóa học</h1>
        <p class="mt-1 text-sm text-slate-600">
          Chỉ khóa học đã được chuyên gia phê duyệt mới được phép công khai. Ẩn khóa học không làm mất bài học, đơn hàng hoặc quyền học của học viên đã mua.
        </p>
      </div>
      <button
        type="button"
        class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
        :disabled="loading"
        @click="loadCourses"
      >
        <RefreshCw :size="14" :class="{ 'animate-spin': loading }" aria-hidden="true" />
        <span>Làm mới</span>
      </button>
    </header>

    <UiAlert v-if="errorMessage" variant="danger" :message="errorMessage" dismissible @dismiss="errorMessage = ''" />
    <UiAlert v-if="successMessage" variant="success" :message="successMessage" dismissible @dismiss="successMessage = ''" />

    <!-- Filter bar -->
    <div class="flex flex-col justify-between gap-3 rounded-2xl border border-border bg-surface px-4 py-3.5 sm:flex-row sm:items-center">
      <div class="flex flex-1 flex-wrap items-center gap-3">
        <div class="relative min-w-[220px] max-w-sm flex-1">
          <Search :size="15" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <input
            v-model="search"
            type="search"
            placeholder="Tìm theo tên khóa học, mã, danh mục, nhà phát triển khóa học..."
            class="ui-input h-9 pl-9 text-xs"
          >
        </div>

        <div class="flex flex-wrap gap-1.5" role="tablist" aria-label="Lọc trạng thái hiển thị">
          <button
            type="button"
            class="rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors"
            :class="visibilityFilter === '' ? 'border-navy bg-navy text-white' : 'border-border bg-surface text-slate-600 hover:bg-subtle'"
            @click="visibilityFilter = ''"
          >
            Tất cả ({{ courses.length }})
          </button>
          <button
            type="button"
            class="rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors"
            :class="visibilityFilter === 'VISIBLE' ? 'border-teal bg-teal text-white' : 'border-border bg-surface text-slate-600 hover:bg-subtle'"
            @click="visibilityFilter = 'VISIBLE'"
          >
            Đang công khai ({{ publicCount }})
          </button>
          <button
            type="button"
            class="rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors"
            :class="visibilityFilter === 'HIDDEN' ? 'border-amber bg-amber text-white' : 'border-border bg-surface text-slate-600 hover:bg-subtle'"
            @click="visibilityFilter = 'HIDDEN'"
          >
            Đã ẩn ({{ hiddenCount }})
          </button>
        </div>
      </div>

      <span class="text-xs text-slate-500 tabular-nums">
        {{ filteredCourses.length }} khóa học đã duyệt
      </span>
    </div>

    <div v-if="loading" class="rounded-2xl border border-border bg-surface p-5">
      <UiSkeleton variant="table" :lines="6" />
    </div>

    <div v-else-if="!filteredCourses.length" class="rounded-2xl border border-border bg-surface p-6">
      <UiEmptyState
        title="Không có khóa học phù hợp"
        description="Thay đổi từ khóa hoặc bộ lọc trạng thái hiển thị để xem các khóa học đã phê duyệt."
      />
    </div>

    <div v-else class="overflow-hidden rounded-2xl border border-border bg-surface shadow-xs">
      <div class="overflow-x-auto">
        <table class="w-full min-w-[760px] text-left text-sm">
          <thead class="border-b border-border/80 bg-background text-[11px] font-semibold uppercase tracking-[0.06em] text-slate-500">
            <tr>
              <th class="px-5 py-3">Khóa học</th>
              <th class="px-5 py-3">Thông tin</th>
              <th class="px-5 py-3">Hiển thị</th>
              <th class="px-5 py-3 text-right">Thao tác</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-border/60">
            <tr
              v-for="course in paginatedCourses"
              :key="course.maKhoaHoc"
              class="align-middle transition-colors hover:bg-background/70"
            >
              <td class="px-5 py-3.5 max-w-md">
                <div class="flex items-start gap-3">
                  <UiCourseCover
                    :source="course.hinhAnh"
                    :alt="`Ảnh bìa ${course.tieuDe || 'khóa học'}`"
                    class="h-11 w-16 rounded-lg"
                  />
                  <div class="min-w-0">
                    <div v-if="course.tenDanhMuc" class="flex items-center gap-1.5">
                      <span class="rounded bg-subtle px-1.5 py-0.5 text-[11px] font-medium text-teal-dark">
                        {{ course.tenDanhMuc }}
                      </span>
                    </div>
                    <p class="mt-0.5 font-semibold text-navy line-clamp-2">{{ course.tieuDe || `Khóa học #${course.maKhoaHoc}` }}</p>
                    <p v-if="course.tenNhaCungCap" class="mt-0.5 text-xs text-slate-500">
                      Nhà phát triển khóa học: {{ course.tenNhaCungCap }}
                    </p>
                  </div>
                </div>
              </td>
              <td class="px-5 py-3.5 text-xs text-slate-600 whitespace-nowrap">
                <p class="font-semibold text-navy tabular-nums">{{ formatPrice(course.gia) }}</p>
                <p class="mt-0.5">
                  {{ course.soLuongBaiHoc ?? 0 }} bài học
                  <span v-if="course.trinhDo"> · {{ formatCourseLevel(course.trinhDo) }}</span>
                </p>
              </td>
              <td class="px-5 py-3.5 whitespace-nowrap">
                <UiStatusBadge :tone="course.trangThaiHienThi === 'VISIBLE' ? 'success' : 'neutral'">
                  {{ course.trangThaiHienThi === 'VISIBLE' ? 'Đang công khai' : 'Đã ẩn' }}
                </UiStatusBadge>
              </td>
              <td class="px-5 py-3.5 text-right whitespace-nowrap">
                <div class="inline-flex items-center gap-2">
                  <RouterLink
                    :to="{ name: 'admin-course-detail', params: { id: course.maKhoaHoc } }"
                    class="inline-flex h-8 items-center gap-1 rounded-lg border border-border bg-surface px-2.5 text-xs font-semibold text-navy hover:bg-subtle"
                  >
                    <Eye :size="13" aria-hidden="true" />
                    <span>Chi tiết</span>
                  </RouterLink>
                  <button
                    type="button"
                    class="inline-flex h-8 items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold transition-colors"
                    :class="course.trangThaiHienThi === 'VISIBLE'
                      ? 'border-amber/40 bg-amber/5 text-amber-dark hover:bg-amber/10'
                      : 'border-teal/40 bg-teal/5 text-teal-dark hover:bg-teal/10'"
                    @click="askToggleVisibility(course)"
                  >
                    <EyeOff v-if="course.trangThaiHienThi === 'VISIBLE'" :size="13" aria-hidden="true" />
                    <Eye v-else :size="13" aria-hidden="true" />
                    <span>{{ course.trangThaiHienThi === 'VISIBLE' ? 'Ẩn khóa học' : 'Hiển thị lại' }}</span>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 px-4 py-2">
        <select v-model.number="pageSize" aria-label="Số dòng mỗi trang" class="ui-input h-8 w-24 text-xs">
          <option :value="10">10 / trang</option>
          <option :value="20">20 / trang</option>
          <option :value="50">50 / trang</option>
        </select>
        <PaginationControls
          v-model="currentPage"
          :total-pages="totalPages"
          :total-items="filteredCourses.length"
        />
      </div>
    </div>

    <!-- Confirm Visibility Toggle Modal -->
    <Transition name="es-fade">
      <div
        v-if="confirmModal.open && confirmModal.course"
        class="fixed inset-0 z-50 flex items-center justify-center bg-navy/45 p-4 backdrop-blur-[2px]"
        @click.self="confirmModal.open = false"
      >
        <section class="w-full max-w-md rounded-2xl border border-border bg-surface p-6 shadow-2xl space-y-4" role="dialog" aria-modal="true">
          <header class="flex items-start justify-between gap-3">
            <h2 class="font-display text-lg font-bold text-navy">
              {{ confirmModal.nextVisibility === 'HIDDEN' ? 'Xác nhận ẩn khóa học' : 'Xác nhận hiển thị công khai' }}
            </h2>
            <button type="button" class="rounded-lg p-1 text-slate-400 hover:bg-subtle hover:text-navy" @click="confirmModal.open = false">
              <X :size="18" aria-hidden="true" />
            </button>
          </header>
          <p class="text-sm leading-relaxed text-slate-600">
            <template v-if="confirmModal.nextVisibility === 'HIDDEN'">
              Khóa học <strong class="text-navy">{{ confirmModal.course.tieuDe }}</strong> sẽ không còn hiển thị trên danh mục công khai, tìm kiếm và hệ thống gợi ý. Học viên đã đăng ký vẫn giữ nguyên quyền học và toàn bộ dữ liệu đơn hàng được bảo toàn.
            </template>
            <template v-else>
              Khóa học đã được phê duyệt <strong class="text-navy">{{ confirmModal.course.tieuDe }}</strong> sẽ được hiển thị công khai trở lại cho người học tìm kiếm và đăng ký.
            </template>
          </p>
          <footer class="flex justify-end gap-2 border-t border-border/70 pt-4">
            <button type="button" class="ui-button ui-button--outline ui-button--sm" :disabled="confirmModal.submitting" @click="confirmModal.open = false">
              Hủy
            </button>
            <UiButton size="sm" :loading="confirmModal.submitting" @click="confirmToggleVisibility">
              {{ confirmModal.nextVisibility === 'HIDDEN' ? 'Xác nhận ẩn' : 'Hiển thị công khai' }}
            </UiButton>
          </footer>
        </section>
      </div>
    </Transition>
  </main>
</template>
