<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import {
  BookOpen,
  FileText,
  RefreshCw,
  Search,
  X,
} from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import CourseCard from '@/components/user/CourseCard.vue'
import MaterialCard from '@/components/user/MaterialCard.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import {
  fetchRecommendedCourses,
  fetchRecommendedMaterialsWithMeta,
  fetchUserCategories,
} from '@/service/userApiService'
import { COURSE_LEVEL_OPTIONS, normalizeCourseLevel } from '@/utils/courseDisplay'

const route = useRoute()
const router = useRouter()
const isMaterialView = computed(() => route.name === 'material-recommendations')

const rawItems = ref([])
const categories = ref([])
const loading = ref(true)
const error = ref('')
const isForbidden = ref(false)
const strategy = ref('none')
const hasMaterialEnrollments = ref(true)
const failedMaterialCourseCount = ref(0)

// Compact Filter states
const selectedCategory = ref('')
const selectedLevel = ref('')
const selectedMaterialType = ref('')
const searchQuery = ref('')

const levels = COURSE_LEVEL_OPTIONS

const MATERIAL_TYPE_LABELS = {
  DOCUMENT: 'Tài liệu đọc',
  PDF: 'Tệp PDF',
  SLIDE: 'Bài trình chiếu',
  CODE: 'Mã nguồn',
  EXERCISE: 'Bài tập',
  REFERENCE: 'Tài liệu tham khảo',
  VIDEO: 'Video',
}

const materialTypes = computed(() => {
  const seen = new Set(
    rawItems.value
      .map((item) => String(item.type || '').trim().toUpperCase())
      .filter(Boolean),
  )
  const ordered = ['DOCUMENT', 'PDF', 'SLIDE', 'CODE', 'EXERCISE', 'REFERENCE']
  for (const t of seen) {
    if (!ordered.includes(t)) ordered.push(t)
  }
  return ordered
    .filter((t) => seen.size === 0 || seen.has(t))
    .map((key) => ({ key, label: MATERIAL_TYPE_LABELS[key] || key }))
})

const categoryNameMap = computed(() => new Map(categories.value.map((c) => [String(c.id), c.name])))

const availableCategories = computed(() => {
  const usedIds = new Set(rawItems.value.map((item) => String(item.categoryId || '')).filter(Boolean))
  if (!usedIds.size) return categories.value
  const filtered = categories.value.filter((c) => usedIds.has(String(c.id)))
  return filtered.length ? filtered : categories.value
})

function switchTab(targetRouteName) {
  if (route.name === targetRouteName) return
  clearFilters()
  router.push({ name: targetRouteName })
}

async function loadData() {
  loading.value = true
  error.value = ''
  isForbidden.value = false
  strategy.value = 'none'
  hasMaterialEnrollments.value = true
  failedMaterialCourseCount.value = 0

  try {
    if (isMaterialView.value) {
      const courseId = route.query.course_id ? Number(route.query.course_id) : null
      const lessonId = route.query.lesson_id != null ? Number(route.query.lesson_id) : null
      const [matResult, catResult] = await Promise.allSettled([
        fetchRecommendedMaterialsWithMeta(courseId, { lessonId, limit: 12 }),
        fetchUserCategories(),
      ])
      if (catResult.status === 'fulfilled') {
        categories.value = catResult.value
      }
      if (matResult.status === 'fulfilled') {
        const names = new Map((catResult.status === 'fulfilled' ? catResult.value : categories.value).map((c) => [String(c.id), c.name]))
        rawItems.value = (matResult.value.items || []).map((item) => ({
          ...item,
          categoryName: names.get(String(item.categoryId)) || '',
        }))
        strategy.value = matResult.value.strategy || 'none'
        hasMaterialEnrollments.value = courseId != null || Boolean(matResult.value.hasEnrollments)
        failedMaterialCourseCount.value = Number(matResult.value.failedCourseCount || 0)
      } else {
        throw matResult.reason
      }
    } else {
      const [recResult, catResult] = await Promise.allSettled([
        fetchRecommendedCourses({ limit: 18 }),
        fetchUserCategories(),
      ])
      if (catResult.status === 'fulfilled') {
        categories.value = catResult.value
      }
      if (recResult.status === 'fulfilled') {
        const names = new Map((catResult.status === 'fulfilled' ? catResult.value : categories.value).map((c) => [String(c.id), c.name]))
        rawItems.value = (recResult.value.items || []).map((item) => ({
          ...item,
          category: names.get(String(item.categoryId)) || item.category,
        }))
        strategy.value = recResult.value.strategy || 'none'
      } else {
        throw recResult.reason
      }
    }
  } catch (cause) {
    rawItems.value = []
    if (cause.response?.status === 403) {
      isForbidden.value = true
      error.value = cause.response?.data?.detail || 'Bạn cần đăng ký khóa học trước khi xem tài liệu gợi ý theo khóa học này.'
    } else {
      error.value = cause.response?.data?.detail || 'Không thể tải danh sách gợi ý. Vui lòng thử lại.'
    }
  } finally {
    loading.value = false
  }
}

const filteredItems = computed(() => {
  return rawItems.value.filter((item) => {
    if (selectedCategory.value) {
      const matchCatId = String(item.categoryId) === String(selectedCategory.value)
      const catLabel = item.categoryName || item.category || categoryNameMap.value.get(String(item.categoryId)) || ''
      const matchCatName = catLabel.toLowerCase() === selectedCategory.value.toLowerCase()
      if (!matchCatId && !matchCatName) return false
    }

    if (!isMaterialView.value && selectedLevel.value) {
      if (normalizeCourseLevel(item.level) !== selectedLevel.value) return false
    }

    if (isMaterialView.value && selectedMaterialType.value) {
      if (String(item.type || '').toUpperCase() !== selectedMaterialType.value.toUpperCase()) return false
    }

    if (searchQuery.value.trim()) {
      const q = searchQuery.value.trim().toLowerCase()
      const inTitle = item.title?.toLowerCase().includes(q)
      const inDesc = item.description?.toLowerCase().includes(q)
      if (!inTitle && !inDesc) return false
    }

    return true
  })
})

const hasActiveFilters = computed(() => {
  return Boolean(
    selectedCategory.value
    || (!isMaterialView.value && selectedLevel.value)
    || (isMaterialView.value && selectedMaterialType.value)
    || searchQuery.value.trim(),
  )
})

function clearFilters() {
  selectedCategory.value = ''
  selectedLevel.value = ''
  selectedMaterialType.value = ''
  searchQuery.value = ''
}

watch(() => route.fullPath, loadData)
onMounted(loadData)
</script>

<template>
  <div class="max-w-full space-y-5 overflow-x-hidden">
    <!-- 1. COMPACT HEADER + SEGMENTED TABS -->
    <header class="flex flex-col gap-4 border-b border-border/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 class="font-display text-2xl font-bold tracking-tight text-navy sm:text-[28px]">
          {{ isMaterialView ? 'Tài liệu gợi ý cho bạn' : 'Khóa học gợi ý cho bạn' }}
        </h1>
        <p class="mt-1 text-sm text-slate-600">
          {{ isMaterialView
            ? 'Tài liệu chọn lọc từ các khóa học bạn đang theo học.'
            : 'Đề xuất dựa trên lịch sử học tập và lĩnh vực bạn quan tâm.'
          }}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <nav
          aria-label="Chuyển loại gợi ý"
          role="tablist"
          class="inline-flex rounded-xl border border-border bg-subtle/70 p-1"
        >
          <button
            type="button"
            role="tab"
            :aria-selected="!isMaterialView"
            :class="[
              'inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-all',
              !isMaterialView
                ? 'bg-navy text-white shadow-xs'
                : 'text-slate-600 hover:text-navy',
            ]"
            @click="switchTab('course-recommendations')"
          >
            <BookOpen :size="14" aria-hidden="true" />
            <span>Khóa học</span>
          </button>

          <button
            type="button"
            role="tab"
            :aria-selected="isMaterialView"
            :class="[
              'inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-all',
              isMaterialView
                ? 'bg-navy text-white shadow-xs'
                : 'text-slate-600 hover:text-navy',
            ]"
            @click="switchTab('material-recommendations')"
          >
            <FileText :size="14" aria-hidden="true" />
            <span>Tài liệu</span>
          </button>
        </nav>

        <button
          type="button"
          class="inline-flex h-9 items-center gap-1.5 rounded-xl border border-border bg-surface px-3 text-xs font-semibold text-navy transition-colors hover:bg-subtle disabled:opacity-50"
          :disabled="loading"
          aria-label="Làm mới gợi ý"
          @click="loadData"
        >
          <RefreshCw :size="13" :class="{ 'animate-spin': loading }" aria-hidden="true" />
          <span class="hidden sm:inline">Làm mới</span>
        </button>
      </div>
    </header>

    <!-- Cold-start notice (compact) -->
    <UiAlert
      v-if="!loading && !error && strategy === 'latest'"
      variant="info"
      :message="isMaterialView
        ? 'Đang hiển thị tài liệu mới cập nhật. Hãy tiếp tục học để nhận gợi ý sát nhu cầu hơn.'
        : 'Đang hiển thị khóa học mới cập nhật. Hãy đăng ký hoặc học thêm để nhận gợi ý cá nhân hóa.'
      "
    />

    <!-- 2. SINGLE-ROW COMPACT FILTER TOOLBAR -->
    <section
      v-if="!error && (loading || rawItems.length)"
      aria-label="Tìm kiếm và lọc gợi ý"
      class="flex flex-col gap-2.5 sm:flex-row sm:flex-wrap sm:items-center"
    >
      <div class="relative min-w-[220px] flex-1 sm:max-w-sm">
        <Search :size="15" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
        <input
          v-model="searchQuery"
          type="search"
          :placeholder="isMaterialView ? 'Tìm tài liệu...' : 'Tìm khóa học hoặc kỹ năng...'"
          class="ui-input h-9 pl-9 text-xs"
        >
      </div>

      <select
        v-if="!isMaterialView && availableCategories.length"
        v-model="selectedCategory"
        aria-label="Lọc theo danh mục"
        class="ui-input h-9 w-full text-xs sm:w-48"
      >
        <option value="">Tất cả danh mục</option>
        <option v-for="cat in availableCategories" :key="cat.id" :value="cat.id">
          {{ cat.name }}
        </option>
      </select>

      <select
        v-if="!isMaterialView"
        v-model="selectedLevel"
        aria-label="Lọc theo trình độ"
        class="ui-input h-9 w-full text-xs sm:w-40"
      >
        <option value="">Tất cả trình độ</option>
        <option v-for="lvl in levels" :key="lvl.code" :value="lvl.code">{{ lvl.label }}</option>
      </select>

      <select
        v-else-if="materialTypes.length"
        v-model="selectedMaterialType"
        aria-label="Lọc theo loại tài liệu"
        class="ui-input h-9 w-full text-xs sm:w-44"
      >
        <option value="">Tất cả định dạng</option>
        <option v-for="mType in materialTypes" :key="mType.key" :value="mType.key">
          {{ mType.label }}
        </option>
      </select>

      <div class="flex items-center justify-between gap-3 sm:ml-auto">
        <span v-if="!loading" class="text-xs text-slate-500 tabular-nums">
          {{ filteredItems.length }} {{ isMaterialView ? 'tài liệu' : 'khóa học' }}
        </span>
        <button
          v-if="hasActiveFilters"
          type="button"
          class="inline-flex items-center gap-1 text-xs font-semibold text-teal hover:underline"
          @click="clearFilters"
        >
          <X :size="12" aria-hidden="true" />
          <span>Xóa lọc</span>
        </button>
      </div>
    </section>

    <!-- 3. CONTENT LISTING -->
    <main aria-label="Danh sách gợi ý">
      <UiAlert
        v-if="isMaterialView && !loading && !error && failedMaterialCourseCount"
        variant="warning"
        title="Một số khóa học chưa tải được tài liệu gợi ý"
        :message="`Đã bỏ qua ${failedMaterialCourseCount} khóa học gặp sự cố; các kết quả còn lại vẫn được hiển thị.`"
        class="mb-4 max-w-2xl"
      />

      <!-- Loading State -->
      <div v-if="loading" class="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        <UiSkeleton v-for="i in 6" :key="i" variant="card" />
      </div>

      <!-- Error / 403 State -->
      <UiAlert
        v-else-if="error"
        :variant="isForbidden ? 'warning' : 'danger'"
        :title="isForbidden ? 'Chưa có quyền truy cập gợi ý theo khóa học' : 'Không thể tải gợi ý'"
        :message="error"
        class="max-w-2xl"
      >
        <div class="mt-3 flex flex-wrap items-center gap-2">
          <button
            v-if="!isForbidden"
            type="button"
            class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
            @click="loadData"
          >
            <RefreshCw :size="14" aria-hidden="true" />
            <span>Thử lại</span>
          </button>
          <RouterLink
            v-if="isForbidden && route.query.course_id"
            :to="{ name: 'course-detail', params: { id: String(route.query.course_id) } }"
            class="ui-button ui-button--primary ui-button--sm"
          >
            Xem chi tiết khóa học để đăng ký
          </RouterLink>
        </div>
      </UiAlert>

      <!-- Results Grid -->
      <div
        v-else-if="filteredItems.length"
        class="grid gap-5 md:grid-cols-2 xl:grid-cols-3"
      >
        <template v-if="isMaterialView">
          <MaterialCard
            v-for="item in filteredItems"
            :key="item.id"
            :material="item"
          />
        </template>
        <template v-else>
          <CourseCard
            v-for="item in filteredItems"
            :key="item.id"
            :course="item"
          />
        </template>
      </div>

      <!-- Empty State -->
      <UiEmptyState
        v-else
        :icon="isMaterialView ? FileText : BookOpen"
        :title="isMaterialView
          ? (!hasMaterialEnrollments ? 'Đăng ký khóa học để nhận gợi ý tài liệu' : 'Chưa có gợi ý tài liệu phù hợp')
          : 'Không tìm thấy khóa học phù hợp'"
        :description="hasActiveFilters
          ? 'Không có kết quả nào khớp với tiêu chí bạn đã chọn.'
          : (isMaterialView
            ? (!hasMaterialEnrollments
              ? 'Tài liệu đề xuất được chọn lọc từ các khóa học bạn đã đăng ký.'
              : 'Hiện chưa có tài liệu phù hợp trong các khóa học bạn đã đăng ký.')
            : 'Hiện chưa có khóa học gợi ý phù hợp.')
        "
        :action-label="hasActiveFilters ? 'Xóa bộ lọc' : (isMaterialView ? 'Xem thư viện tài liệu' : 'Khám phá tất cả khóa học')"
        :action-route="hasActiveFilters ? null : { name: isMaterialView ? 'material-catalog' : 'course-catalog' }"
        @action="clearFilters"
      />
    </main>
  </div>
</template>
