<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ArrowRight,
  ArrowUpRight,
  Award,
  BarChart3,
  BookOpen,
  Briefcase,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Clock,
  Code2,
  Compass,
  Cpu,
  Database,
  FileText,
  Globe,
  GraduationCap,
  Layers,
  Lock,
  LogIn,
  Palette,
  PlayCircle,
  Search,
  Server,
  ShieldCheck,
  Sparkles,
  Star,
  UserPlus,
} from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import MaterialCard from '@/components/user/MaterialCard.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import { authState } from '@/service/authState'
import { getRoleLandingRouteName, getRoleName } from '@/service/authService'
import {
  fetchPublicCatalogSummary,
  fetchPublicMaterials,
  fetchUserCategories,
  fetchUserCourses,
} from '@/service/userApiService'
import { formatCourseLevel, normalizeCourseLevel } from '@/utils/courseDisplay'

const router = useRouter()

const isAuthenticated = computed(() => Boolean(authState.accessToken && authState.user))
const isLearner = computed(() => getRoleName() === 'USER')
const dashboardRouteName = computed(() => getRoleLandingRouteName())

const heroQuery = ref('')
const heroScope = ref('courses') // 'courses' | 'materials'

const categories = ref([])
const totalCategories = ref(null)
const categoriesLoading = ref(false)
const categoriesRequiresAuth = ref(false)

const allCourses = ref([])
const totalCourses = ref(null)
const coursesLoading = ref(false)
const coursesError = ref('')
const coursesRequiresAuth = ref(false)

const materials = ref([])
const totalMaterials = ref(null)
const materialsLoading = ref(false)
const materialsError = ref('')
const materialsRequiresAuth = ref(false)

// Featured courses interactive filter
const activeCourseFilter = ref('ALL')
const courseFilterTabs = [
  { key: 'ALL', label: 'Tất cả' },
  { key: 'FREE', label: 'Miễn phí' },
  { key: 'BEGINNER', label: 'Cơ bản' },
  { key: 'INTERMEDIATE', label: 'Trung cấp' },
  { key: 'ADVANCED', label: 'Nâng cao' },
]

function matchesCourseFilter(course, filterKey) {
  if (filterKey === 'ALL') return true
  if (filterKey === 'FREE') return Number(course.price ?? 0) === 0
  return normalizeCourseLevel(course.level) === filterKey
}

const filteredCoursesAll = computed(() =>
  allCourses.value.filter((c) => matchesCourseFilter(c, activeCourseFilter.value)),
)

const carouselCourses = computed(() => filteredCoursesAll.value.slice(0, 12))

function getCoursePublishTimestamp(course) {
  const approvedTs = course?.approvedAt ? Date.parse(course.approvedAt) : NaN
  const createdTs = course?.createdAt ? Date.parse(course.createdAt) : NaN
  if (!Number.isNaN(approvedTs) && !Number.isNaN(createdTs)) {
    return Math.max(approvedTs, createdTs)
  }
  if (!Number.isNaN(approvedTs)) return approvedTs
  if (!Number.isNaN(createdTs)) return createdTs
  return 0
}

function formatShortDate(isoValue) {
  if (!isoValue) return ''
  const parsed = new Date(isoValue)
  if (Number.isNaN(parsed.getTime())) return ''
  const dd = String(parsed.getDate()).padStart(2, '0')
  const mm = String(parsed.getMonth() + 1).padStart(2, '0')
  const yyyy = parsed.getFullYear()
  return `${dd}/${mm}/${yyyy}`
}

function formatCoursePrice(price) {
  if (price == null || Number.isNaN(Number(price))) return 'Liên hệ'
  if (Number(price) === 0) return 'Miễn phí'
  return `${new Intl.NumberFormat('vi-VN').format(Number(price))} đ`
}

function getRealProviderName(course) {
  const raw = String(course?.provider || '').trim()
  if (!raw || raw === 'Chưa có thông tin' || /^Nhà phát triển khóa học #\d+$/i.test(raw)) {
    return ''
  }
  return raw
}

function formatDurationCompact(duration) {
  const mins = Number(duration)
  if (!Number.isFinite(mins) || mins <= 0) return ''
  if (mins < 60) return `${Math.round(mins)} phút`
  const hours = mins / 60
  const formatted = Number.isInteger(hours)
    ? String(hours)
    : hours.toFixed(1).replace('.', ',')
  return `${formatted} giờ`
}

// Hero interactive newest courses showcase (4 most recently published/created public courses, NEVER sorted by ID)
const activeHeroIndex = ref(0)
const heroAutoPaused = ref(false)
let heroTimerId = null

const heroShowcaseCourses = computed(() =>
  [...allCourses.value]
    .filter((c) => c.coverImageUrl)
    .sort((a, b) => {
      const diff = getCoursePublishTimestamp(b) - getCoursePublishTimestamp(a)
      if (diff !== 0) return diff
      return String(a.title || '').localeCompare(String(b.title || ''), 'vi')
    })
    .slice(0, 4),
)

const spotlightCourse = computed(() => {
  const list = heroShowcaseCourses.value
  if (!list.length) return allCourses.value[0] || null
  return list[activeHeroIndex.value % list.length] || list[0]
})

const spotlightDateLabel = computed(() => {
  const course = spotlightCourse.value
  if (!course) return 'Đã kiểm duyệt'
  if (course.approvedAt) {
    const formatted = formatShortDate(course.approvedAt)
    return formatted ? `Công khai ${formatted}` : 'Mới công khai'
  }
  if (course.createdAt) {
    const formatted = formatShortDate(course.createdAt)
    return formatted ? `Tạo ngày ${formatted}` : 'Khóa học mới'
  }
  return 'Đã kiểm duyệt'
})

const heroUsedCourseIds = computed(() => new Set(heroShowcaseCourses.value.map((c) => String(c.id))))

function selectHeroCourse(idx) {
  activeHeroIndex.value = idx
}

// Featured courses Carousel state (responsive 4 / 3 / 2 cards + mobile horizontal swipe)
const carouselVisibleCount = ref(4)
const carouselIndex = ref(0)
const carouselPaused = ref(false)
const mobileCarouselRef = ref(null)
const prefersReducedMotion = ref(false)
let carouselTimerId = null

function updateCarouselBreakpoints() {
  if (typeof window === 'undefined') return
  const w = window.innerWidth
  if (w >= 1280) {
    carouselVisibleCount.value = 4
  } else if (w >= 1024) {
    carouselVisibleCount.value = 3
  } else if (w >= 640) {
    carouselVisibleCount.value = 2
  } else {
    carouselVisibleCount.value = 1
  }
  if (carouselIndex.value > carouselMaxIndex.value) {
    carouselIndex.value = carouselMaxIndex.value
  }
}

const carouselMaxIndex = computed(() =>
  Math.max(0, carouselCourses.value.length - carouselVisibleCount.value),
)

const carouselDotCount = computed(() => {
  if (carouselCourses.value.length <= carouselVisibleCount.value) return 0
  return carouselMaxIndex.value + 1
})

const carouselTranslatePercent = computed(() => {
  if (!carouselVisibleCount.value) return 0
  return (carouselIndex.value * 100) / carouselVisibleCount.value
})

function prevCarousel() {
  if (carouselMaxIndex.value <= 0) return
  carouselIndex.value = carouselIndex.value > 0 ? carouselIndex.value - 1 : carouselMaxIndex.value
}

function nextCarousel() {
  if (carouselMaxIndex.value <= 0) return
  carouselIndex.value = carouselIndex.value < carouselMaxIndex.value ? carouselIndex.value + 1 : 0
}

function goToCarouselSlide(idx) {
  carouselIndex.value = Math.min(Math.max(0, idx), carouselMaxIndex.value)
}

watch(activeCourseFilter, () => {
  carouselIndex.value = 0
  if (mobileCarouselRef.value) {
    mobileCarouselRef.value.scrollTo({ left: 0, behavior: prefersReducedMotion.value ? 'auto' : 'smooth' })
  }
})

function startAutoTimers() {
  stopAutoTimers()
  if (prefersReducedMotion.value) return
  heroTimerId = window.setInterval(() => {
    if (heroAutoPaused.value || heroShowcaseCourses.value.length <= 1) return
    activeHeroIndex.value = (activeHeroIndex.value + 1) % heroShowcaseCourses.value.length
  }, 5000)

  carouselTimerId = window.setInterval(() => {
    if (carouselPaused.value || carouselMaxIndex.value <= 0 || window.innerWidth < 640) return
    nextCarousel()
  }, 5500)
}

function stopAutoTimers() {
  if (heroTimerId) {
    window.clearInterval(heroTimerId)
    heroTimerId = null
  }
  if (carouselTimerId) {
    window.clearInterval(carouselTimerId)
    carouselTimerId = null
  }
}

// Categories sorting & expansion (1 compact row x 5 cols = 5 default on desktop)
const DEFAULT_VISIBLE_CATEGORIES = 5
const categoriesExpanded = ref(false)

// Visual theme & local 3D Isometric WebP illustration per real category ID
const CATEGORY_CARD_THEMES = {
  '6':  { bg: '#E0F4F1', border: '#C2E5DF' }, // Cơ sở dữ liệu & SQL
  '9':  { bg: '#E3F0FB', border: '#C5DFF5' }, // DevOps & CI/CD
  '8':  { bg: '#E6F5EE', border: '#C5E7D7' }, // Khoa học dữ liệu
  '7':  { bg: '#EDE9FE', border: '#D7CEFC' }, // Lập trình Mobile
  '4':  { bg: '#E0F2FE', border: '#BAE2FC' }, // Web Frontend
  '10': { bg: '#E2ECF5', border: '#C6D9EC' }, // An toàn thông tin
  '39': { bg: '#E6F4F1', border: '#C4E4DD' }, // Cấu trúc dữ liệu & Giải thuật
  '34': { bg: '#ECE8FE', border: '#D5CBFC' }, // Deep Learning & Computer Vision
  '36': { bg: '#E1F2FE', border: '#BFDFFA' }, // Điện toán đám mây
  '29': { bg: '#E3F3EF', border: '#C2E3DA' }, // Fullstack Development
  '35': { bg: '#F0EBFE', border: '#DAD0FC' }, // Generative AI & NLP
  '38': { bg: '#E6ECEF', border: '#CBD8E0' }, // Hệ điều hành & Linux
  '43': { bg: '#FEF3DF', border: '#F8DFB1' }, // Blockchain & Web3
  '42': { bg: '#E2F4EA', border: '#C0E5D1' }, // IoT & Hệ thống nhúng
  '11': { bg: '#E3F5EE', border: '#C1E6D7' }, // Kiểm thử phần mềm & QA
  '40': { bg: '#E5EEF8', border: '#C6DAF0' }, // Kiến trúc & Thiết kế phần mềm
  '28': { bg: '#E1F3F2', border: '#BFE4E2' }, // Lập trình căn bản
  '31': { bg: '#E6ECF5', border: '#CAD7E9' }, // Lập trình Desktop
  '30': { bg: '#F3E8FF', border: '#DFC6FD' }, // Lập trình Game
  '33': { bg: '#E3F2FA', border: '#C0E0F2' }, // Machine Learning
  '37': { bg: '#E2F1F8', border: '#C1DFEE' }, // Mạng máy tính
  '32': { bg: '#FEF4E2', border: '#F8DFB4' }, // Phân tích dữ liệu
  '41': { bg: '#FCEBF3', border: '#F4CEE1' }, // Thiết kế UI/UX
  '5':  { bg: '#E4EDF5', border: '#C6D8E8' }, // Web Backend
}

function getCategoryVisual(category) {
  const id = String(category?.id ?? '')
  const theme = CATEGORY_CARD_THEMES[id]
  if (theme) {
    return {
      image: `/images/categories/cat-${id}.webp`,
      bg: theme.bg,
      border: theme.border,
    }
  }
  return {
    image: '',
    bg: '#EAF4F1',
    border: '#CBE0D9',
  }
}

const courseCountByCategory = computed(() => {
  const counts = new Map()
  for (const c of allCourses.value) {
    if (c.categoryId != null) {
      const key = String(c.categoryId)
      counts.set(key, (counts.get(key) || 0) + 1)
    }
  }
  return counts
})

const sortedCategories = computed(() => {
  const counts = courseCountByCategory.value
  return [...categories.value].sort((a, b) => {
    const countDiff = (counts.get(String(b.id)) || 0) - (counts.get(String(a.id)) || 0)
    if (countDiff !== 0) return countDiff
    return String(a.name || '').localeCompare(String(b.name || ''), 'vi')
  })
})

const visibleCategories = computed(() =>
  categoriesExpanded.value
    ? sortedCategories.value
    : sortedCategories.value.slice(0, DEFAULT_VISIBLE_CATEGORIES),
)

const hasMoreCategories = computed(
  () => sortedCategories.value.length > DEFAULT_VISIBLE_CATEGORIES,
)

const hiddenCategoryCount = computed(() =>
  Math.max(0, sortedCategories.value.length - DEFAULT_VISIBLE_CATEGORIES),
)

// Career orientation groups (computed dynamically from real categories & courses)
const CAREER_TRACK_SPECS = [
  {
    key: 'web-fullstack',
    title: 'Phát triển Web & Fullstack',
    description:
      'Xây dựng giao diện hiện đại, API backend, cơ sở dữ liệu và ứng dụng đa nền tảng với các khóa học thực hành.',
    icon: Code2,
    accentClass: 'bg-teal/10 text-teal-dark',
    pattern: 'web',
    regex: /web|frontend|backend|fullstack|mobile|ui\/ux|sql|cơ sở dữ liệu|lập trình căn bản|desktop/i,
  },
  {
    key: 'data-ai',
    title: 'Dữ liệu & Trí tuệ nhân tạo',
    description:
      'Phân tích dữ liệu, xây dựng mô hình học máy, xử lý ngôn ngữ tự nhiên và trực quan hóa dữ liệu chuyên sâu.',
    icon: Cpu,
    accentClass: 'bg-amber/10 text-amber-dark',
    pattern: 'ai',
    regex: /dữ liệu|data|machine learning|generative ai|nlp|trí tuệ nhân tạo|ai\b|học máy|phân tích/i,
  },
  {
    key: 'systems-devops-qa',
    title: 'Hệ thống, DevOps & Kiểm thử',
    description:
      'Vận hành hạ tầng Linux, tự động hóa CI/CD, điện toán đám mây, an toàn thông tin và kiểm thử phần mềm chuyên nghiệp.',
    icon: Server,
    accentClass: 'bg-navy/10 text-navy',
    pattern: 'sys',
    regex: /devops|ci\/cd|linux|hệ điều hành|kiểm thử|qa|an toàn thông tin|điện toán đám mây|mạng|iot|nhúng|blockchain/i,
  },
]

const careerGroups = computed(() => {
  const counts = courseCountByCategory.value
  const usedIds = new Set(heroUsedCourseIds.value)
  return CAREER_TRACK_SPECS.map((spec) => {
    const matchedCats = sortedCategories.value.filter((cat) => spec.regex.test(cat.name || ''))
    const matchedCatIds = new Set(matchedCats.map((cat) => String(cat.id)))
    const matchedCourses = allCourses.value.filter((c) => matchedCatIds.has(String(c.categoryId)))
    const topCategory = matchedCats[0] || null
    const freshWithCover = matchedCourses.filter((c) => c.coverImageUrl && !usedIds.has(String(c.id)))
    const primaryBanner = freshWithCover[0] || matchedCourses.find((c) => c.coverImageUrl) || null
    if (primaryBanner) usedIds.add(String(primaryBanner.id))

    return {
      ...spec,
      courseCount: matchedCourses.length,
      categoryTags: matchedCats.slice(0, 4).map((c) => ({
        id: c.id,
        name: c.name,
        count: counts.get(String(c.id)) || 0,
      })),
      targetQuery: topCategory ? { category_id: topCategory.id } : {},
      bannerCover: primaryBanner ? { id: primaryBanner.id, title: primaryBanner.title, url: primaryBanner.coverImageUrl } : null,
    }
  })
})

// Distinct real course visuals for the Editorial "Học đúng hướng" section (never reused from Hero or Career Bento)
const editorialVisuals = computed(() => {
  const used = new Set(heroUsedCourseIds.value)
  for (const g of careerGroups.value) {
    if (g.bannerCover?.id != null) used.add(String(g.bannerCover.id))
  }
  return allCourses.value
    .filter((c) => c.coverImageUrl && !used.has(String(c.id)))
    .slice(0, 2)
})

const platformHighlights = [
  {
    icon: Sparkles,
    title: 'Khám phá khóa học phù hợp với định hướng cá nhân',
    description:
      'Tìm kiếm nhanh theo lĩnh vực, trình độ và nhận gợi ý cá nhân hóa sau khi đăng nhập tài khoản học viên.',
  },
  {
    icon: ShieldCheck,
    title: 'Nội dung được kiểm duyệt bởi Chuyên gia',
    description:
      'Mỗi khóa học và tài liệu học tập đều qua thẩm định học thuật độc lập trước khi xuất bản công khai.',
  },
  {
    icon: PlayCircle,
    title: 'Học tập linh hoạt với video, tài liệu và bài kiểm tra',
    description:
      'Kết hợp video bài giảng, học liệu đính kèm và bài kiểm tra kiến thức đối với các khóa học có hỗ trợ.',
  },
  {
    icon: Award,
    title: 'Phát triển kiến thức từ nền tảng đến chuyên sâu',
    description:
      'Cấu trúc khóa học phân rõ trình độ Cơ bản, Trung cấp, Nâng cao từ các Nhà phát triển đã được phê duyệt chuyên môn.',
  },
]

function getCategoryIcon(category) {
  const name = String(category?.name || '').toLocaleLowerCase('vi')
  if (/trí tuệ nhân tạo|ai\b|machine learning|học máy|deep learning|generative/.test(name)) return Cpu
  if (/dữ liệu|data|phân tích|thống kê|analytics/.test(name)) return BarChart3
  if (/cơ sở dữ liệu|database|sql|điện toán|cloud|hệ thống|mạng|bảo mật|an toàn/.test(name)) return Database
  if (/lập trình|code|phần mềm|web|frontend|backend|mobile|python|java|fullstack/.test(name)) return Code2
  if (/thiết kế|ui|ux|đồ họa|sáng tạo|design/.test(name)) return Palette
  if (/kinh doanh|quản trị|marketing|tài chính|kế toán|khởi nghiệp/.test(name)) return Briefcase
  if (/ngoại ngữ|tiếng anh|ngôn ngữ|giao tiếp|ielts|toeic/.test(name)) return Globe
  if (/kỹ năng|học thuật|toán|khoa học|giáo dục/.test(name)) return BookOpen
  return Compass
}

function submitHeroSearch() {
  const q = heroQuery.value.trim()
  const target = heroScope.value === 'materials' ? 'material-catalog' : 'course-catalog'
  router.push({ name: target, query: q ? { q } : {} })
}

async function loadPublicContent() {
  categoriesLoading.value = true
  coursesLoading.value = true
  materialsLoading.value = true
  coursesError.value = ''
  materialsError.value = ''
  categoriesRequiresAuth.value = false
  coursesRequiresAuth.value = false
  materialsRequiresAuth.value = false

  const [catRes, courseRes, matRes, summaryRes] = await Promise.allSettled([
    fetchUserCategories(),
    fetchUserCourses(),
    fetchPublicMaterials({ page: 1, pageSize: 4 }),
    fetchPublicCatalogSummary(),
  ])
  const summary = summaryRes.status === 'fulfilled' ? summaryRes.value : null

  const catNames = new Map()
  if (catRes.status === 'fulfilled') {
    categories.value = catRes.value
    totalCategories.value = summary ? summary.totalCategories : catRes.value.length
    for (const c of catRes.value) catNames.set(String(c.id), c.name)
  } else {
    const status = catRes.reason?.response?.status
    if (status === 401 || status === 403) categoriesRequiresAuth.value = true
    totalCategories.value = null
    categories.value = []
  }
  categoriesLoading.value = false

  if (courseRes.status === 'fulfilled') {
    const mapped = courseRes.value.map((c) => ({
      ...c,
      category: catNames.get(String(c.categoryId)) || c.category,
    }))
    allCourses.value = mapped
    totalCourses.value = summary ? summary.visibleCourses : mapped.length
  } else {
    const status = courseRes.reason?.response?.status
    if (status === 401 || status === 403) {
      coursesRequiresAuth.value = true
    } else {
      coursesError.value = courseRes.reason?.response?.data?.detail || 'Không thể tải danh sách khóa học.'
    }
    allCourses.value = []
    totalCourses.value = null
  }
  coursesLoading.value = false

  if (matRes.status === 'fulfilled') {
    const items = matRes.value?.items || []
    totalMaterials.value = summary ? summary.visibleMaterials : Number(matRes.value?.total ?? items.length)
    materials.value = items.slice(0, 4).map((m) => ({
      ...m,
      categoryName: m.categoryName || catNames.get(String(m.categoryId)) || '',
    }))
  } else {
    const status = matRes.reason?.response?.status
    if (status === 401 || status === 403) {
      materialsRequiresAuth.value = true
    } else {
      materialsError.value = matRes.reason?.response?.data?.detail || 'Không thể tải danh sách tài liệu học tập.'
    }
    totalMaterials.value = null
    materials.value = []
  }
  materialsLoading.value = false
}

onMounted(() => {
  prefersReducedMotion.value =
    typeof window !== 'undefined' &&
    window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  updateCarouselBreakpoints()
  window.addEventListener('resize', updateCarouselBreakpoints, { passive: true })
  loadPublicContent()
  startAutoTimers()
})

onBeforeUnmount(() => {
  stopAutoTimers()
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', updateCarouselBreakpoints)
  }
})
</script>

<template>
  <div class="space-y-10 sm:space-y-12">
    <!-- 1. ASYMMETRIC EDITORIAL HERO SECTION WITH LAYERED DEPTH -->
    <section class="relative overflow-hidden rounded-3xl border border-border/90 bg-surface px-5 py-8 shadow-[0_1px_2px_rgba(17,34,51,0.04),0_16px_36px_-22px_rgba(17,34,51,0.14)] sm:px-8 sm:py-10 lg:px-11 lg:py-12">
      <!-- Controlled multi-layer architectural tech backdrop (subtle teal glow + grid + connecting lines) -->
      <div class="es-hero-ambient pointer-events-none absolute inset-0" aria-hidden="true" />
      <div class="es-hero-tech-bg pointer-events-none absolute inset-y-0 right-0 w-full lg:w-[54%]" aria-hidden="true" />
      <svg
        class="pointer-events-none absolute -right-8 -top-8 hidden h-[360px] w-[420px] text-teal/[0.13] lg:block"
        viewBox="0 0 420 360"
        fill="none"
        aria-hidden="true"
      >
        <path d="M40 60 L180 60 L240 120 L380 120" stroke="currentColor" stroke-width="1" />
        <path d="M90 280 L210 280 L260 220 L390 220" stroke="currentColor" stroke-width="1" stroke-dasharray="4 4" />
        <circle cx="180" cy="60" r="3.5" fill="currentColor" />
        <circle cx="240" cy="120" r="3.5" fill="currentColor" />
        <circle cx="210" cy="280" r="3" fill="currentColor" />
        <circle cx="260" cy="220" r="3" fill="currentColor" />
      </svg>

      <div class="relative z-10 grid gap-8 lg:grid-cols-12 lg:items-center">
        <!-- Left 7 cols: Value Proposition, Search & Primary CTAs -->
        <div class="min-w-0 space-y-5 lg:col-span-7">
          <div class="space-y-3">
            <h1 class="ui-display-title text-[2rem] leading-[1.13] tracking-[-0.025em] text-navy sm:text-4xl lg:text-[2.85rem] break-words">
              Chọn đúng hướng đi.
              <span class="block text-teal">
                Làm chủ công nghệ.
              </span>
            </h1>

            <p class="max-w-xl text-sm sm:text-[15.5px] leading-relaxed text-slate-600">
              Khám phá kiến thức phù hợp, phát triển kỹ năng thực tiễn và xây dựng nền tảng vững chắc cho tương lai công nghệ của bạn.
            </p>
          </div>

          <!-- Compact Quick-Search Bar (harmonized with Header search) -->
          <form
            class="flex min-w-0 max-w-lg flex-col gap-1.5 rounded-xl border border-border bg-surface p-1.5 shadow-xs transition-colors duration-200 sm:flex-row sm:items-center focus-within:border-teal focus-within:ring-2 focus-within:ring-teal/15"
            role="search"
            @submit.prevent="submitHeroSearch"
          >
            <div class="flex items-center gap-1 rounded-lg bg-subtle p-0.5 shrink-0">
              <button
                type="button"
                :aria-pressed="heroScope === 'courses'"
                :class="[
                  'flex-1 sm:flex-none rounded-md px-2.5 py-1 text-xs font-semibold transition-colors duration-150 active:scale-[0.98]',
                  heroScope === 'courses' ? 'bg-navy text-white shadow-xs' : 'text-slate-600 hover:text-navy',
                ]"
                @click="heroScope = 'courses'"
              >
                Khóa học
              </button>
              <button
                type="button"
                :aria-pressed="heroScope === 'materials'"
                :class="[
                  'flex-1 sm:flex-none rounded-md px-2.5 py-1 text-xs font-semibold transition-colors duration-150 active:scale-[0.98]',
                  heroScope === 'materials' ? 'bg-navy text-white shadow-xs' : 'text-slate-600 hover:text-navy',
                ]"
                @click="heroScope = 'materials'"
              >
                Tài liệu
              </button>
            </div>

            <label class="relative min-w-0 flex-1">
              <Search :size="15" class="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
              <input
                v-model="heroQuery"
                type="search"
                placeholder="Tìm nhanh Python, Vue, SQL, AI..."
                aria-label="Tìm kiếm nhanh khóa học hoặc tài liệu"
                class="w-full min-w-0 bg-transparent py-1.5 pl-8 pr-2 text-sm text-navy placeholder:text-muted outline-none"
              >
            </label>

            <button type="submit" class="ui-button ui-button--primary ui-button--sm shrink-0 rounded-lg active:scale-[0.98]">
              Tìm
            </button>
          </form>

          <!-- Primary & Secondary CTAs -->
          <div class="flex flex-wrap items-center gap-3">
            <RouterLink
              :to="{ name: 'course-catalog' }"
              class="ui-button ui-button--primary group inline-flex items-center gap-2 active:scale-[0.98]"
            >
              <span>Khám phá khóa học</span>
              <ArrowRight :size="15" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
            </RouterLink>

            <RouterLink
              v-if="!isAuthenticated"
              :to="{ name: 'register' }"
              class="ui-button ui-button--outline inline-flex items-center gap-2 active:scale-[0.98]"
            >
              <UserPlus :size="15" class="text-teal" aria-hidden="true" />
              <span>Đăng ký tài khoản</span>
            </RouterLink>

            <RouterLink
              v-else
              :to="{ name: dashboardRouteName }"
              class="ui-button ui-button--outline inline-flex items-center gap-2 active:scale-[0.98]"
            >
              <span>{{ isLearner ? 'Học tập của tôi' : 'Không gian làm việc' }}</span>
              <ArrowUpRight :size="15" class="text-teal" aria-hidden="true" />
            </RouterLink>
          </div>

          <!-- Hero Value Pillars -->
          <div class="mt-7 flex flex-wrap items-center gap-2.5 border-t border-border/70 pt-6">
            <span class="inline-flex items-center gap-2 rounded-full border border-[#D5E7E1] bg-[#F4FAF8] px-3 py-1.5 text-xs font-semibold text-navy shadow-[0_1px_2px_rgba(17,34,51,0.04)] sm:text-[13px]">
              <span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-[#0D9488]/12 text-teal">
                <Award :size="13" aria-hidden="true" />
              </span>
              <span>Kiểm duyệt chuyên môn</span>
            </span>
            <span class="inline-flex items-center gap-2 rounded-full border border-[#D5E7E1] bg-[#F4FAF8] px-3 py-1.5 text-xs font-semibold text-navy shadow-[0_1px_2px_rgba(17,34,51,0.04)] sm:text-[13px]">
              <span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-[#0D9488]/12 text-teal">
                <Compass :size="13" aria-hidden="true" />
              </span>
              <span>Gợi ý phù hợp</span>
            </span>
            <span class="inline-flex items-center gap-2 rounded-full border border-[#D5E7E1] bg-[#F4FAF8] px-3 py-1.5 text-xs font-semibold text-navy shadow-[0_1px_2px_rgba(17,34,51,0.04)] sm:text-[13px]">
              <span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-[#0D9488]/12 text-teal">
                <PlayCircle :size="13" aria-hidden="true" />
              </span>
              <span>Học tập linh hoạt</span>
            </span>
          </div>
        </div>

        <!-- Right 5 cols: Layered Interactive Newest Courses Showcase (Real API Courses) -->
        <aside
          aria-label="Khóa học mới nhất trên EduSuggest-UTE"
          class="relative min-w-0 lg:col-span-5"
          @mouseenter="heroAutoPaused = true"
          @mouseleave="heroAutoPaused = false"
          @focusin="heroAutoPaused = true"
          @focusout="heroAutoPaused = false"
        >
          <!-- Subtle layered back-plate for depth -->
          <div
            class="pointer-events-none absolute -bottom-2.5 -right-2.5 hidden h-full w-full rounded-2xl border border-teal/20 bg-teal/[0.06] sm:block"
            aria-hidden="true"
          />

          <div class="relative rounded-2xl border border-navy/20 bg-navy p-4 text-white shadow-[0_14px_32px_-16px_rgba(17,34,51,0.45)]">
            <!-- Top Studio Header -->
            <div class="flex items-center justify-between gap-2 pb-3 border-b border-white/10">
              <div class="flex items-center gap-1.5" aria-hidden="true">
                <span class="size-2.5 rounded-full bg-white/25" />
                <span class="size-2.5 rounded-full bg-white/25" />
                <span class="size-2.5 rounded-full bg-teal" />
              </div>
              <span class="font-mono text-[11px] font-semibold text-slate-200">Khóa học mới nhất</span>
              <span class="rounded-md bg-teal/20 px-2 py-0.5 text-[10.5px] font-semibold text-teal-light tabular-nums">
                {{ spotlightDateLabel }}
              </span>
            </div>

            <!-- Main Course Spotlight (16:9 cover preserved cleanly) -->
            <RouterLink
              v-if="spotlightCourse"
              :to="{ name: 'course-detail', params: { id: spotlightCourse.id } }"
              class="group mt-3.5 block overflow-hidden rounded-xl border border-white/10 bg-white/[0.05] transition-transform duration-200 hover:-translate-y-0.5"
            >
              <div class="relative aspect-video w-full overflow-hidden bg-slate-900">
                <img
                  v-if="spotlightCourse.coverImageUrl"
                  :key="spotlightCourse.id"
                  :src="spotlightCourse.coverImageUrl"
                  :alt="spotlightCourse.title"
                  class="size-full object-cover object-center transition-transform duration-300 group-hover:scale-[1.03]"
                  fetchpriority="high"
                  decoding="async"
                >
                <div class="absolute inset-0 bg-gradient-to-t from-navy/92 via-navy/25 to-transparent" />
                <div class="absolute inset-x-3.5 bottom-3 flex items-end justify-between gap-3">
                  <div class="min-w-0 space-y-1">
                    <div class="flex flex-wrap items-center gap-1.5">
                      <span class="inline-block rounded-md bg-amber px-2 py-0.5 text-[10.5px] font-bold text-navy">
                        {{ spotlightCourse.category || 'Công nghệ' }}
                      </span>
                      <span
                        v-if="spotlightCourse.level"
                        class="inline-block rounded-md bg-white/15 px-2 py-0.5 text-[10.5px] font-medium text-white"
                      >
                        {{ formatCourseLevel(spotlightCourse.level) }}
                      </span>
                    </div>
                    <p class="line-clamp-2 text-[14.5px] font-bold leading-snug text-white">
                      {{ spotlightCourse.title }}
                    </p>
                  </div>
                  <span class="flex size-8 shrink-0 items-center justify-center rounded-lg bg-white/15 text-white transition-transform duration-200 group-hover:translate-x-0.5 group-hover:bg-teal">
                    <ArrowUpRight :size="15" aria-hidden="true" />
                  </span>
                </div>
              </div>
            </RouterLink>

            <div v-else-if="coursesLoading" class="mt-3.5">
              <UiSkeleton variant="rect" height="176px" rounded="0.75rem" />
            </div>

            <!-- Interactive Newest Course Thumbnail Strip (Up to 4 courses) -->
            <div v-if="heroShowcaseCourses.length > 1" class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
              <button
                v-for="(item, idx) in heroShowcaseCourses"
                :key="`hero-pick-${item.id}`"
                type="button"
                :aria-pressed="activeHeroIndex === idx"
                :title="item.title"
                :class="[
                  'group flex flex-col overflow-hidden rounded-lg border text-left transition-colors duration-150',
                  activeHeroIndex === idx
                    ? 'border-teal bg-white/12 ring-1 ring-teal/50'
                    : 'border-white/10 bg-white/[0.04] hover:border-white/25 hover:bg-white/[0.08]',
                ]"
                @click="selectHeroCourse(idx)"
              >
                <div class="aspect-video w-full overflow-hidden bg-slate-900">
                  <img
                    :src="item.coverImageUrl"
                    :alt="item.title"
                    class="size-full object-cover object-center"
                    decoding="async"
                  >
                </div>
                <span class="line-clamp-1 px-1.5 py-1 text-[10px] font-medium text-slate-200">
                  {{ item.title }}
                </span>
              </button>
            </div>
          </div>
        </aside>
      </div>
    </section>

    <!-- 2. FEATURED COURSES UNIFIED SECTION (Header + Filters + Carousel + Controls) -->
    <section
      aria-labelledby="featured-courses-heading"
      class="overflow-hidden rounded-[20px] border border-[#C6E1D9]/85 bg-surface shadow-[0_12px_30px_-22px_rgba(17,34,51,0.18)]"
      @mouseenter="carouselPaused = true"
      @mouseleave="carouselPaused = false"
      @focusin="carouselPaused = true"
      @focusout="carouselPaused = false"
    >
      <!-- Top Band: Compact Teal Pastel Header & 5 Pill Filters -->
      <div class="es-featured-header-bg relative overflow-hidden border-b border-[#CBE0D9]/75 px-5 py-5 sm:px-7 sm:py-6">
        <!-- Decorative Corner Curves (Top-Left) -->
        <svg
          class="pointer-events-none absolute -left-8 -top-8 h-36 w-40 text-teal sm:h-44 sm:w-48"
          viewBox="0 0 220 190"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M0 150 C55 142 108 98 148 0"
            stroke="currentColor"
            stroke-opacity="0.2"
            stroke-width="1.5"
          />
          <path
            d="M0 112 C42 106 82 72 112 0"
            stroke="currentColor"
            stroke-opacity="0.14"
            stroke-width="1.25"
          />
          <circle cx="28" cy="24" r="68" fill="currentColor" fill-opacity="0.06" />
        </svg>

        <!-- Decorative Corner Curves (Bottom-Right) -->
        <svg
          class="pointer-events-none absolute -bottom-8 -right-8 h-36 w-40 text-teal sm:h-44 sm:w-48"
          viewBox="0 0 220 190"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M220 40 C165 48 112 92 72 190"
            stroke="currentColor"
            stroke-opacity="0.2"
            stroke-width="1.5"
          />
          <path
            d="M220 78 C178 84 138 118 108 190"
            stroke="currentColor"
            stroke-opacity="0.14"
            stroke-width="1.25"
          />
          <circle cx="192" cy="166" r="68" fill="currentColor" fill-opacity="0.06" />
        </svg>

        <div class="relative z-10 mx-auto flex max-w-2xl flex-col items-center text-center">
          <!-- Brand Eyebrow with Graduation Cap & Flanking Lines -->
          <div class="inline-flex items-center gap-2.5">
            <span class="h-px w-8 bg-teal/45 sm:w-11" aria-hidden="true" />
            <span class="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-[0.14em] text-teal-dark">
              <GraduationCap :size="14" class="shrink-0 text-teal" aria-hidden="true" />
              <span>EduSuggest-UTE</span>
            </span>
            <span class="h-px w-8 bg-teal/45 sm:w-11" aria-hidden="true" />
          </div>

          <h2
            id="featured-courses-heading"
            class="mt-1.5 text-[1.65rem] font-extrabold leading-tight tracking-[-0.025em] text-navy sm:text-[2.1rem] lg:text-[2.35rem]"
          >
            Khóa học nổi bật
          </h2>

          <p class="mt-1.5 max-w-xl text-sm leading-relaxed text-slate-600">
            Lọc nhanh theo học phí và trình độ để khám phá các khóa học đã được kiểm duyệt chuyên môn.
          </p>

          <!-- 5 Pill Filter Buttons (Centered, Exact Existing Filter Logic) -->
          <div
            class="mt-4 flex flex-wrap items-center justify-center gap-2"
            role="tablist"
            aria-label="Lọc khóa học nổi bật"
          >
            <button
              v-for="tab in courseFilterTabs"
              :key="tab.key"
              type="button"
              role="tab"
              :aria-selected="activeCourseFilter === tab.key"
              :class="[
                'rounded-full border px-4 py-1.5 text-xs font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal/40 active:scale-[0.98] sm:px-4.5 sm:text-[13px]',
                activeCourseFilter === tab.key
                  ? 'border-teal bg-navy text-white shadow-[0_6px_14px_-8px_rgba(17,34,51,0.45)] ring-1 ring-teal/35'
                  : 'border-[#CBE0D9] bg-white text-navy shadow-[0_1px_2px_rgba(17,34,51,0.06)] hover:border-teal/60 hover:bg-white/95 hover:text-teal-dark',
              ]"
              @click="activeCourseFilter = tab.key"
            >
              {{ tab.label }}
            </button>
          </div>
        </div>
      </div>

      <!-- Bottom Band: Carousel & Controls inside Same Content Container -->
      <div class="bg-white px-5 py-5 sm:px-7 sm:py-6">
        <!-- Loading Skeleton -->
        <div v-if="coursesLoading" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          <UiSkeleton v-for="i in 4" :key="i" variant="card" />
        </div>

        <UiAlert
          v-else-if="coursesError"
          variant="danger"
          title="Không thể tải khóa học"
          :message="coursesError"
        />

        <div
          v-else-if="coursesRequiresAuth"
          class="rounded-xl border border-dashed border-border bg-subtle/50 p-6 text-center space-y-3"
        >
          <p class="inline-flex items-center gap-2 text-sm font-semibold text-navy">
            <Lock :size="16" class="text-slate-500" aria-hidden="true" />
            <span>Đăng nhập để duyệt danh sách khóa học công khai</span>
          </p>
          <div v-if="!isAuthenticated" class="flex flex-wrap justify-center gap-2 pt-1">
            <RouterLink :to="{ name: 'login' }" class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5">
              <LogIn :size="14" aria-hidden="true" />
              <span>Đăng nhập</span>
            </RouterLink>
            <RouterLink :to="{ name: 'register' }" class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5">
              <UserPlus :size="14" aria-hidden="true" />
              <span>Đăng ký</span>
            </RouterLink>
          </div>
        </div>

        <!-- Carousel Track + Unified Bottom Control Bar -->
        <div v-else-if="carouselCourses.length" class="space-y-4">
          <!-- Mobile Horizontal Swipe Track (< sm) -->
          <div
            ref="mobileCarouselRef"
            class="es-hide-scrollbar flex snap-x snap-mandatory items-stretch gap-3.5 overflow-x-auto pb-1 sm:hidden"
          >
            <RouterLink
              v-for="course in carouselCourses"
              :key="`mob-${course.id}`"
              :to="{ name: 'course-detail', params: { id: course.id } }"
              class="group flex w-[82%] shrink-0 snap-start flex-col overflow-hidden rounded-xl border border-border/90 bg-white transition-colors duration-200 hover:border-teal/50"
            >
              <div class="relative aspect-video w-full shrink-0 overflow-hidden bg-subtle">
                <img
                  v-if="course.coverImageUrl"
                  :src="course.coverImageUrl"
                  :alt="course.title"
                  width="640"
                  height="360"
                  loading="lazy"
                  decoding="async"
                  class="size-full object-cover object-center transition-transform duration-300 group-hover:scale-[1.03]"
                >
                <div v-else class="flex size-full items-center justify-center bg-navy text-white/70">
                  <BookOpen :size="24" aria-hidden="true" />
                </div>
                <span
                  v-if="course.level"
                  class="absolute right-2.5 top-2.5 rounded-md bg-navy/85 px-2 py-0.5 text-[10.5px] font-semibold text-white"
                >
                  {{ formatCourseLevel(course.level) }}
                </span>
              </div>

              <div class="flex flex-1 flex-col p-3.5">
                <p class="truncate text-[11px] font-semibold text-teal-dark">
                  {{ course.category || 'Công nghệ thông tin' }}
                </p>
                <h3 class="mt-1 line-clamp-2 min-h-[2.5rem] text-[14px] font-bold leading-snug text-navy transition-colors duration-150 group-hover:text-teal">
                  {{ course.title }}
                </h3>
                <p v-if="getRealProviderName(course)" class="mt-1 truncate text-xs text-slate-500">
                  {{ getRealProviderName(course) }}
                </p>

                <!-- Real Duration & Rating Metadata -->
                <div class="mb-3 mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11.5px] text-slate-500">
                  <span v-if="formatDurationCompact(course.duration)" class="inline-flex items-center gap-1 tabular-nums">
                    <Clock :size="12" class="shrink-0 text-slate-400" aria-hidden="true" />
                    <span>{{ formatDurationCompact(course.duration) }}</span>
                  </span>
                  <span
                    v-if="course.reviewCount > 0 && course.rating != null"
                    class="inline-flex items-center gap-1 font-semibold text-amber-dark tabular-nums"
                  >
                    <Star :size="12" class="shrink-0 fill-amber text-amber" aria-hidden="true" />
                    <span>{{ course.rating.toFixed(1) }}</span>
                    <span class="font-normal text-slate-400">({{ course.reviewCount }})</span>
                  </span>
                  <span v-else class="inline-flex items-center gap-1 text-slate-400">
                    <Star :size="12" class="shrink-0" aria-hidden="true" />
                    <span>Chưa có đánh giá</span>
                  </span>
                </div>

                <div class="mt-auto flex items-center justify-between border-t border-border/70 pt-2.5">
                  <span
                    :class="[
                      'text-[15px] font-bold tabular-nums',
                      Number(course.price ?? 0) === 0 ? 'text-teal-dark' : 'text-navy',
                    ]"
                  >
                    {{ formatCoursePrice(course.price) }}
                  </span>
                  <span class="inline-flex items-center gap-0.5 text-xs font-semibold text-teal">
                    <span>Xem</span>
                    <ChevronRight :size="14" aria-hidden="true" />
                  </span>
                </div>
              </div>
            </RouterLink>
          </div>

          <!-- Desktop & Tablet Smooth Carousel (>= sm, strictly contained inside edges) -->
          <div class="hidden overflow-hidden -mx-2 sm:block">
            <div
              class="es-carousel-track flex items-stretch"
              :style="{ transform: `translate3d(-${carouselTranslatePercent}%, 0, 0)` }"
            >
              <div
                v-for="course in carouselCourses"
                :key="`desk-${course.id}`"
                class="flex shrink-0 px-2"
                :style="{ width: `${100 / carouselVisibleCount}%` }"
              >
                <RouterLink
                  :to="{ name: 'course-detail', params: { id: course.id } }"
                  class="group flex w-full flex-col overflow-hidden rounded-xl border border-border/90 bg-white transition-[border-color,box-shadow] duration-200 hover:border-teal/55 hover:shadow-[0_8px_20px_-14px_rgba(17,34,51,0.22)]"
                >
                  <div class="relative aspect-video w-full shrink-0 overflow-hidden bg-subtle">
                    <img
                      v-if="course.coverImageUrl"
                      :src="course.coverImageUrl"
                      :alt="course.title"
                      width="640"
                      height="360"
                      loading="lazy"
                      decoding="async"
                      class="size-full object-cover object-center transition-transform duration-300 group-hover:scale-[1.03]"
                    >
                    <div v-else class="flex size-full items-center justify-center bg-navy text-white/70">
                      <BookOpen :size="24" aria-hidden="true" />
                    </div>
                    <span
                      v-if="course.level"
                      class="absolute right-2.5 top-2.5 rounded-md bg-navy/85 px-2 py-0.5 text-[10.5px] font-semibold text-white"
                    >
                      {{ formatCourseLevel(course.level) }}
                    </span>
                  </div>

                  <div class="flex flex-1 flex-col p-3.5">
                    <p class="truncate text-[11px] font-semibold text-teal-dark">
                      {{ course.category || 'Công nghệ thông tin' }}
                    </p>
                    <h3 class="mt-1 line-clamp-2 min-h-[2.5rem] text-[14px] font-bold leading-snug text-navy transition-colors duration-150 group-hover:text-teal">
                      {{ course.title }}
                    </h3>
                    <p v-if="getRealProviderName(course)" class="mt-1 truncate text-xs text-slate-500">
                      {{ getRealProviderName(course) }}
                    </p>

                    <!-- Real Duration & Rating Metadata -->
                    <div class="mb-3 mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11.5px] text-slate-500">
                      <span v-if="formatDurationCompact(course.duration)" class="inline-flex items-center gap-1 tabular-nums">
                        <Clock :size="12" class="shrink-0 text-slate-400" aria-hidden="true" />
                        <span>{{ formatDurationCompact(course.duration) }}</span>
                      </span>
                      <span
                        v-if="course.reviewCount > 0 && course.rating != null"
                        class="inline-flex items-center gap-1 font-semibold text-amber-dark tabular-nums"
                      >
                        <Star :size="12" class="shrink-0 fill-amber text-amber" aria-hidden="true" />
                        <span>{{ course.rating.toFixed(1) }}</span>
                        <span class="font-normal text-slate-400">({{ course.reviewCount }})</span>
                      </span>
                      <span v-else class="inline-flex items-center gap-1 text-slate-400">
                        <Star :size="12" class="shrink-0" aria-hidden="true" />
                        <span>Chưa có đánh giá</span>
                      </span>
                    </div>

                    <div class="mt-auto flex items-center justify-between border-t border-border/70 pt-2.5">
                      <span
                        :class="[
                          'text-[15px] font-bold tabular-nums',
                          Number(course.price ?? 0) === 0 ? 'text-teal-dark' : 'text-navy',
                        ]"
                      >
                        {{ formatCoursePrice(course.price) }}
                      </span>
                      <span class="inline-flex items-center gap-0.5 text-xs font-semibold text-teal transition-transform duration-150 group-hover:translate-x-0.5">
                        <span>Xem</span>
                        <ChevronRight :size="14" aria-hidden="true" />
                      </span>
                    </div>
                  </div>
                </RouterLink>
              </div>
            </div>
          </div>

          <!-- Unified Bottom Control Bar: Arrows Left | Pagination Center | View All Right -->
          <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border/70 pt-3.5">
            <!-- Left: Prev / Next Arrows (hidden on mobile swipe, shown on >= sm) -->
            <div class="hidden items-center gap-2 sm:flex">
              <button
                type="button"
                aria-label="Khóa học trước"
                :disabled="carouselMaxIndex <= 0"
                class="flex size-9 items-center justify-center rounded-full border border-border bg-white text-navy transition-colors duration-150 hover:border-teal hover:bg-teal/[0.04] hover:text-teal disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal/40 active:scale-95"
                @click="prevCarousel"
              >
                <ChevronLeft :size="17" aria-hidden="true" />
              </button>
              <button
                type="button"
                aria-label="Khóa học tiếp theo"
                :disabled="carouselMaxIndex <= 0"
                class="flex size-9 items-center justify-center rounded-full border border-border bg-white text-navy transition-colors duration-150 hover:border-teal hover:bg-teal/[0.04] hover:text-teal disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal/40 active:scale-95"
                @click="nextCarousel"
              >
                <ChevronRight :size="17" aria-hidden="true" />
              </button>
            </div>

            <!-- Center: Pagination Dots -->
            <div
              v-if="carouselDotCount > 1"
              class="hidden items-center justify-center gap-1.5 sm:flex"
              role="tablist"
              aria-label="Vị trí trình chiếu khóa học nổi bật"
            >
              <button
                v-for="dotIdx in carouselDotCount"
                :key="`dot-${dotIdx}`"
                type="button"
                :aria-label="`Chuyển đến vị trí ${dotIdx}`"
                :aria-selected="carouselIndex === dotIdx - 1"
                :class="[
                  'h-2 rounded-full transition-all duration-200',
                  carouselIndex === dotIdx - 1
                    ? 'w-6 bg-teal'
                    : 'w-2 bg-slate-300 hover:bg-slate-400',
                ]"
                @click="goToCarouselSlide(dotIdx - 1)"
              />
            </div>

            <!-- Mobile Swipe Hint (left side on mobile) -->
            <span class="text-xs text-slate-500 sm:hidden">
              Vuốt ngang để xem thêm
            </span>

            <!-- Right: View All Courses Link -->
            <RouterLink
              :to="{ name: 'course-catalog' }"
              class="group inline-flex items-center gap-1.5 text-xs font-semibold text-teal hover:text-teal-dark sm:text-sm"
            >
              <span>Xem tất cả khóa học</span>
              <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
            </RouterLink>
          </div>
        </div>

        <UiEmptyState
          v-else
          :icon="BookOpen"
          title="Chưa có khóa học phù hợp bộ lọc"
          description="Thử chuyển sang bộ lọc khác hoặc xem toàn bộ danh sách khóa học công khai."
        />
      </div>
    </section>

    <!-- 3. EDITORIAL BRAND INTRODUCTION BANNER (Navy Contrast Rhythm) -->
    <section
      aria-labelledby="brand-intro-heading"
      class="rounded-2xl border-x-[5px] border-[#0D9488] bg-[#112233] px-6 py-7 text-center sm:px-9 sm:py-8"
    >
      <span class="mx-auto mb-3 block h-0.5 w-12 rounded-full bg-[#0D9488]" aria-hidden="true" />
      <h2
        id="brand-intro-heading"
        class="text-xl font-bold tracking-tight text-white sm:text-[26px]"
      >
        EduSuggest-UTE — Học đúng hướng, vững tương lai
      </h2>
      <p class="mx-auto mt-2.5 max-w-3xl text-[15px] leading-relaxed text-slate-300 sm:text-base">
        Khám phá kiến thức công nghệ được kiểm duyệt chuyên môn, phát triển kỹ năng thực tiễn và lựa chọn khóa học phù hợp với định hướng của bạn.
      </p>
    </section>

    <!-- 4. CAREER ORIENTATION BENTO GRID (Neutral Band) -->
    <section
      aria-labelledby="career-tracks-heading"
      class="rounded-3xl border border-border/80 bg-subtle/55 p-5 sm:p-7 space-y-5"
    >
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div class="max-w-2xl">
          <h2 id="career-tracks-heading" class="ui-section-title">Khám phá theo định hướng của bạn</h2>
          <p class="mt-1 text-sm text-slate-600">
            Nhóm các lĩnh vực liên quan giúp bạn định hình hướng học tập phù hợp từ danh mục khóa học hiện có trên EduSuggest-UTE.
          </p>
        </div>
        <RouterLink
          :to="{ name: 'course-catalog' }"
          class="group inline-flex items-center gap-1 text-xs sm:text-sm font-semibold text-teal hover:text-teal-dark"
        >
          <span>Xem toàn bộ danh mục</span>
          <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
        </RouterLink>
      </div>

      <div class="grid gap-5 lg:grid-cols-3">
        <article
          v-for="group in careerGroups"
          :key="group.key"
          class="es-hover-lift group relative flex flex-col justify-between overflow-hidden rounded-2xl border border-border bg-surface shadow-xs transition-[transform,border-color,box-shadow] duration-200 hover:border-teal/45 hover:shadow-md"
        >
          <!-- Domain Visual Banner (Distinct Real WebP Cover per Group, Lazy Loaded) -->
          <div class="relative aspect-[16/8] w-full overflow-hidden bg-navy">
            <img
              v-if="group.bannerCover"
              :src="group.bannerCover.url"
              :alt="group.title"
              loading="lazy"
              decoding="async"
              class="size-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
            >
            <div class="absolute inset-0 bg-gradient-to-t from-navy/85 via-navy/25 to-transparent" />
            <div class="absolute inset-x-4 bottom-3 flex items-center justify-between gap-2">
              <span class="inline-flex size-9 items-center justify-center rounded-xl bg-surface/95 text-navy shadow-xs">
                <component :is="group.icon" :size="17" class="text-teal" aria-hidden="true" />
              </span>
              <span class="rounded-full bg-surface/95 px-2.5 py-1 text-xs font-semibold text-navy tabular-nums shadow-xs">
                {{ coursesLoading ? '…' : `${group.courseCount} khóa học` }}
              </span>
            </div>
          </div>

          <div class="flex flex-1 flex-col justify-between p-5">
            <div class="space-y-3">
              <div>
                <h3 class="text-base font-bold tracking-tight text-navy transition-colors duration-150 group-hover:text-teal">
                  {{ group.title }}
                </h3>
                <p class="mt-1.5 text-sm leading-relaxed text-slate-600">
                  {{ group.description }}
                </p>
              </div>

              <!-- Matched Real Category Chips -->
              <div v-if="group.categoryTags.length" class="flex flex-wrap gap-1.5 pt-0.5">
                <RouterLink
                  v-for="tag in group.categoryTags"
                  :key="`tag-${group.key}-${tag.id}`"
                  :to="{ name: 'course-catalog', query: { category_id: tag.id } }"
                  class="rounded-lg border border-border/80 bg-background px-2.5 py-0.5 text-[11.5px] font-medium text-slate-600 transition-colors duration-150 hover:border-teal/40 hover:text-teal-dark"
                >
                  {{ tag.name }}
                </RouterLink>
              </div>
            </div>

            <div class="mt-5 border-t border-border/70 pt-3.5">
              <RouterLink
                :to="{ name: 'course-catalog', query: group.targetQuery }"
                class="inline-flex items-center gap-1.5 text-xs font-semibold text-teal hover:text-teal-dark"
              >
                <span>Khám phá nhóm khóa học này</span>
                <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
              </RouterLink>
            </div>
          </div>
        </article>
      </div>
    </section>

    <!-- 5. EXPLORE BY FIELD / CATEGORIES (Clean Surface Band) -->
    <section aria-labelledby="categories-heading" class="space-y-4">
      <div class="flex flex-wrap items-end justify-between gap-3 border-b border-border/70 pb-3">
        <div>
          <h2 id="categories-heading" class="ui-section-title">Khám phá theo lĩnh vực</h2>
          <p class="mt-1 text-sm text-slate-600">
            Chọn danh mục chuyên môn từ hệ thống để lọc nhanh các khóa học công khai.
          </p>
        </div>

        <RouterLink
          :to="{ name: 'course-catalog' }"
          class="group inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-teal transition-colors duration-150 hover:bg-teal/5 hover:text-teal-dark sm:text-sm"
        >
          <span>Tất cả khóa học</span>
          <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
        </RouterLink>
      </div>

      <div v-if="categoriesLoading" class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <UiSkeleton v-for="i in 5" :key="i" variant="rect" height="175px" rounded="1rem" />
      </div>

      <div v-else-if="sortedCategories.length" class="space-y-4">
        <TransitionGroup
          name="es-cat-grid"
          tag="div"
          id="homepage-categories-grid"
          class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5 sm:gap-3.5"
        >
          <RouterLink
            v-for="cat in visibleCategories"
            :key="cat.id"
            :to="{ name: 'course-catalog', query: { category_id: cat.id } }"
            :title="cat.name"
            :style="{
              backgroundColor: getCategoryVisual(cat).bg,
              borderColor: getCategoryVisual(cat).border,
            }"
            class="es-hover-lift group flex h-full flex-col overflow-hidden rounded-2xl border shadow-[0_2px_10px_-6px_rgba(17,34,51,0.14)] transition-[transform,box-shadow,border-color] duration-200 hover:border-teal/55 hover:shadow-[0_14px_26px_-16px_rgba(17,34,51,0.24)] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal"
          >
            <!-- Top 4:3 3D Isometric Illustration (~62% of card area) -->
            <div class="relative aspect-[4/3] w-full shrink-0 overflow-hidden">
              <img
                v-if="getCategoryVisual(cat).image"
                :src="getCategoryVisual(cat).image"
                :alt="cat.name"
                width="640"
                height="480"
                loading="lazy"
                decoding="async"
                class="size-full object-cover object-center transition-transform duration-300 ease-out group-hover:scale-[1.04]"
              >
              <div
                v-else
                class="flex size-full items-center justify-center text-teal"
              >
                <component :is="getCategoryIcon(cat)" :size="36" aria-hidden="true" />
              </div>
            </div>

            <!-- Bottom Clean Info Footer: Title, Real Course Count & Arrow -->
            <div class="flex flex-1 items-center justify-between gap-2 border-t border-white/60 bg-white/82 px-3 py-2.5 sm:px-3.5 sm:py-3">
              <div class="min-w-0">
                <span class="line-clamp-1 text-[13px] font-bold leading-snug text-navy transition-colors duration-150 group-hover:text-teal sm:text-[14px]">
                  {{ cat.name }}
                </span>
                <span v-if="totalCourses !== null" class="mt-0.5 block text-[11.5px] font-medium text-slate-500 tabular-nums sm:text-xs">
                  {{ courseCountByCategory.get(String(cat.id)) ?? 0 }} khóa học
                </span>
              </div>
              <span class="flex size-7 shrink-0 items-center justify-center rounded-full bg-white/90 text-slate-500 shadow-xs transition-[transform,background-color,color] duration-200 group-hover:translate-x-0.5 group-hover:bg-teal group-hover:text-white">
                <ChevronRight :size="14" aria-hidden="true" />
              </span>
            </div>
          </RouterLink>
        </TransitionGroup>

        <div v-if="hasMoreCategories" class="flex justify-center">
          <button
            type="button"
            class="inline-flex items-center gap-1.5 rounded-xl border border-border bg-surface px-4 py-2 text-xs font-semibold text-navy transition-colors duration-150 hover:border-teal/40 hover:bg-subtle hover:text-teal active:scale-[0.98]"
            aria-controls="homepage-categories-grid"
            :aria-expanded="categoriesExpanded"
            @click="categoriesExpanded = !categoriesExpanded"
          >
            <span>{{ categoriesExpanded ? 'Thu gọn' : `Xem thêm lĩnh vực (${hiddenCategoryCount})` }}</span>
            <ChevronUp v-if="categoriesExpanded" :size="15" aria-hidden="true" />
            <ChevronDown v-else :size="15" aria-hidden="true" />
          </button>
        </div>
      </div>

      <UiEmptyState
        v-else
        :icon="Layers"
        title="Chưa có lĩnh vực học tập"
        description="Hệ thống chưa có danh mục công khai nào để hiển thị."
      />
    </section>

    <!-- 6. PUBLIC LEARNING MATERIALS (Neutral Band) -->
    <section
      aria-labelledby="public-materials-heading"
      class="rounded-3xl border border-border/80 bg-subtle/60 p-5 sm:p-7 space-y-4"
    >
      <div class="flex flex-wrap items-end justify-between gap-3 border-b border-border/80 pb-3">
        <div>
          <h2 id="public-materials-heading" class="ui-section-title">Tài liệu học tập nổi bật</h2>
          <p class="mt-1 text-sm text-slate-600">
            Giáo trình, slide, bài tập và tài liệu tham khảo công khai để bạn tra cứu linh hoạt.
          </p>
        </div>

        <RouterLink
          :to="{ name: 'material-catalog' }"
          class="group inline-flex items-center gap-1 text-xs sm:text-sm font-semibold text-teal hover:text-teal-dark"
        >
          <span>Khám phá tất cả tài liệu</span>
          <ArrowRight :size="14" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
        </RouterLink>
      </div>

      <div v-if="materialsLoading" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <UiSkeleton v-for="i in 4" :key="i" variant="card" />
      </div>

      <UiAlert
        v-else-if="materialsError"
        variant="danger"
        title="Không thể tải tài liệu học tập"
        :message="materialsError"
      />

      <div v-else-if="materials.length" class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MaterialCard v-for="mat in materials" :key="mat.id" :material="mat" />
      </div>

      <UiEmptyState
        v-else
        :icon="FileText"
        title="Chưa có tài liệu công khai"
        description="Hiện chưa có tài liệu học tập nào được xuất bản hiển thị công khai."
      />
    </section>

    <!-- 7. EDITORIAL 2-COLUMN PLATFORM INTRODUCTION -->
    <section
      aria-labelledby="why-edusuggest-heading"
      class="overflow-hidden rounded-3xl border border-border/80 bg-surface p-6 sm:p-8 lg:p-10"
    >
      <div class="grid gap-8 lg:grid-cols-12 lg:items-center">
        <!-- Left 5 cols: Layered Real Learning Visuals + Live Catalog Proof -->
        <div class="space-y-4 lg:col-span-5">
          <div class="grid grid-cols-12 gap-3">
            <div
              v-if="editorialVisuals[0]"
              class="col-span-12 overflow-hidden rounded-2xl border border-border/80 bg-navy"
            >
              <img
                :src="editorialVisuals[0].coverImageUrl"
                :alt="editorialVisuals[0].title"
                loading="lazy"
                decoding="async"
                class="aspect-[16/10] w-full object-cover"
              >
            </div>
            <div
              v-if="editorialVisuals[1]"
              class="col-span-7 overflow-hidden rounded-2xl border border-border/80 bg-navy"
            >
              <img
                :src="editorialVisuals[1].coverImageUrl"
                :alt="editorialVisuals[1].title"
                loading="lazy"
                decoding="async"
                class="aspect-[16/11] w-full object-cover"
              >
            </div>
            <div class="col-span-5 flex flex-col justify-between rounded-2xl border border-teal/20 bg-teal/[0.06] p-4">
              <span class="inline-flex size-8 items-center justify-center rounded-lg bg-teal text-white">
                <ShieldCheck :size="16" aria-hidden="true" />
              </span>
              <div class="mt-3 space-y-1">
                <p class="font-display text-xl font-bold text-navy tabular-nums">
                  {{ totalCourses === null ? '—' : totalCourses }}
                </p>
                <p class="text-[11.5px] leading-snug text-slate-600">
                  Khóa học &amp; {{ totalMaterials === null ? '—' : totalMaterials }} tài liệu đã qua thẩm định chuyên môn
                </p>
              </div>
            </div>
          </div>
        </div>

        <!-- Right 7 cols: Editorial Value Narrative -->
        <div class="space-y-6 lg:col-span-7">
          <div class="space-y-2">
            <h2 id="why-edusuggest-heading" class="ui-section-title text-2xl sm:text-[1.75rem]">
              Học đúng hướng với EduSuggest-UTE
            </h2>
            <p class="max-w-xl text-sm sm:text-[15px] leading-relaxed text-slate-600">
              Nền tảng học thuật công nghệ tập trung vào chất lượng nội dung, sự minh bạch trong kiểm duyệt và trải nghiệm tự học bền vững.
            </p>
          </div>

          <ul class="divide-y divide-border/70 border-t border-border/70">
            <li
              v-for="item in platformHighlights"
              :key="item.title"
              class="flex items-start gap-3.5 py-3.5 first:pt-4 last:pb-0"
            >
              <span class="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-teal/10 text-teal">
                <component :is="item.icon" :size="16" aria-hidden="true" />
              </span>
              <div class="min-w-0">
                <h3 class="text-sm sm:text-[15px] font-bold text-navy">{{ item.title }}</h3>
                <p class="mt-0.5 text-xs sm:text-sm leading-relaxed text-slate-600">{{ item.description }}</p>
              </div>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <!-- 8. CALL TO ACTION – Editorial Deep Navy Banner -->
    <section>
      <div class="es-dot-grid relative overflow-hidden rounded-3xl border border-navy/15 bg-navy p-6 sm:p-9 text-white shadow-sm">
        <svg
          class="pointer-events-none absolute -right-10 -bottom-10 h-56 w-56 text-teal/15"
          viewBox="0 0 220 220"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="110" cy="110" r="88" stroke="currentColor" stroke-width="1.2" />
          <circle cx="110" cy="110" r="54" stroke="currentColor" stroke-width="1.2" stroke-dasharray="5 5" />
          <path d="M22 110H198M110 22V198" stroke="currentColor" stroke-width="1" />
        </svg>

        <div class="relative z-10 flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div class="max-w-2xl space-y-2">
            <h2 class="font-display text-xl sm:text-2xl lg:text-[1.75rem] font-semibold tracking-tight text-white">
              Mỗi bước học hôm nay, một cơ hội cho ngày mai.
            </h2>
            <p class="text-sm sm:text-[15px] leading-relaxed text-slate-300">
              Bắt đầu khám phá thế giới công nghệ và xây dựng hành trình học tập phù hợp với bạn cùng EduSuggest-UTE.
            </p>
          </div>

          <div class="flex flex-col gap-2.5 sm:flex-row sm:items-center shrink-0">
            <RouterLink
              :to="isAuthenticated ? { name: dashboardRouteName } : { name: 'register' }"
              class="ui-button ui-button--accent group inline-flex items-center justify-center gap-2 active:scale-[0.98]"
            >
              <span>{{ isAuthenticated && isLearner ? 'Học tập của tôi' : 'Bắt đầu học tập' }}</span>
              <ArrowRight :size="15" class="transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden="true" />
            </RouterLink>
            <RouterLink
              :to="{ name: 'course-catalog' }"
              class="ui-button border border-white/25 bg-white/10 text-white hover:bg-white/20 inline-flex items-center justify-center gap-2 active:scale-[0.98]"
            >
              <BookOpen :size="15" aria-hidden="true" />
              <span>Khám phá khóa học</span>
            </RouterLink>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.es-hero-ambient {
  background:
    radial-gradient(620px circle at 88% 12%, rgba(13, 148, 136, 0.09), transparent 62%),
    radial-gradient(420px circle at 92% 92%, rgba(217, 119, 6, 0.05), transparent 60%);
}

.es-hero-tech-bg {
  background-image:
    radial-gradient(rgba(17, 34, 51, 0.11) 1px, transparent 1px),
    linear-gradient(135deg, rgba(13, 148, 136, 0.04) 0%, transparent 65%);
  background-size: 20px 20px, 100% 100%;
  mask-image: linear-gradient(to left, rgba(0, 0, 0, 0.85), transparent);
  -webkit-mask-image: linear-gradient(to left, rgba(0, 0, 0, 0.85), transparent);
}

.es-featured-header-bg {
  background:
    radial-gradient(460px circle at 12% 10%, rgba(13, 148, 136, 0.11), transparent 62%),
    radial-gradient(460px circle at 88% 92%, rgba(13, 148, 136, 0.1), transparent 62%),
    linear-gradient(135deg, #e2f1ec 0%, #ecf6f3 50%, #dff0ea 100%);
}

.es-hover-lift:hover {
  transform: translateY(-2px);
}

.es-carousel-track {
  transition: transform 380ms cubic-bezier(0.23, 1, 0.32, 1);
  will-change: transform;
}

.es-hide-scrollbar {
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.es-hide-scrollbar::-webkit-scrollbar {
  display: none;
}

.es-cat-grid-enter-active,
.es-cat-grid-leave-active,
.es-course-fade-enter-active,
.es-course-fade-leave-active {
  transition: opacity 180ms cubic-bezier(0.23, 1, 0.32, 1), transform 180ms cubic-bezier(0.23, 1, 0.32, 1);
}

.es-cat-grid-enter-from,
.es-cat-grid-leave-to,
.es-course-fade-enter-from,
.es-course-fade-leave-to {
  opacity: 0;
  transform: translateY(4px);
}

@media (prefers-reduced-motion: reduce) {
  .es-hover-lift:hover {
    transform: none;
  }

  .es-carousel-track {
    transition: none;
  }

  .es-cat-grid-enter-active,
  .es-cat-grid-leave-active,
  .es-course-fade-enter-active,
  .es-course-fade-leave-active {
    transition: none;
  }

  .es-cat-grid-enter-from,
  .es-cat-grid-leave-to,
  .es-course-fade-enter-from,
  .es-course-fade-leave-to {
    transform: none;
  }
}
</style>
