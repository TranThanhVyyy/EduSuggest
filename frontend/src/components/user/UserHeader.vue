<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Briefcase,
  ChevronDown,
  ChevronRight,
  Code2,
  Compass,
  Cpu,
  CreditCard,
  Database,
  Globe,
  GraduationCap,
  Heart,
  History,
  LayoutDashboard,
  LayoutGrid,
  Menu,
  MessageCircle,
  Palette,
  ReceiptText,
  Search,
  Server,
  ShoppingCart,
  UserPlus,
  UserRound,
  X,
} from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import GuideSupportModal from '@/components/user/GuideSupportModal.vue'
import { SUPPORT_CONTACT } from '@/config/supportConfig'
import { authState } from '@/service/authState'
import {
  getRoleLandingRouteName,
  getRoleName,
  loadCurrentUser,
  logoutAccount,
} from '@/service/authService'
import {
  commerceState,
  dismissCommerceToast,
  loadCommerceCapabilities,
  resetCommerceState,
  syncLearnerCommerceState,
} from '@/service/commerceState'
import { fetchUserCategories, fetchUserCourses } from '@/service/userApiService'

const route = useRoute()
const router = useRouter()

// Module-level cache for Mega Menu categories & counts (avoids repeated fetches across route changes)
let _megaCacheLoaded = false
const megaCategories = ref([])
const megaCourseCounts = ref(new Map())
const megaLoading = ref(false)

const fullName = computed(() => authState.user?.hoTen || authState.user?.tenTaiKhoan || '')
const shortName = computed(() => {
  const parts = fullName.value.trim().split(/\s+/).filter(Boolean)
  if (parts.length <= 2) return parts.join(' ')
  return parts.slice(-2).join(' ')
})
const isAuthenticated = computed(() => Boolean(authState.accessToken && authState.user))
const roleName = computed(() => getRoleName())
const ROLE_LABELS = {
  USER: 'Học viên',
  PROVIDER: 'Nhà phát triển khóa học',
  EXPERT: 'Chuyên gia kiểm duyệt',
  ADMIN: 'Quản trị viên',
}
const roleLabel = computed(() => ROLE_LABELS[roleName.value] || roleName.value)
const isLearner = computed(() => roleName.value === 'USER')
const isProvider = computed(() => roleName.value === 'PROVIDER')
const dashboardRouteName = computed(() => getRoleLandingRouteName())
const showMarketplaceActions = computed(
  () => isAuthenticated.value && isLearner.value && commerceState.marketplaceEnabled,
)

// Search bar state (syncs with current route query)
const searchScope = ref(route.name === 'material-catalog' ? 'materials' : 'courses')
const searchQuery = ref(typeof route.query.q === 'string' ? route.query.q : '')

function submitHeaderSearch() {
  const q = searchQuery.value.trim()
  const target = searchScope.value === 'materials' ? 'material-catalog' : 'course-catalog'
  mobileOpen.value = false
  router.push({ name: target, query: q ? { q } : {} })
}

function clearHeaderSearch() {
  searchQuery.value = ''
}

// Navigation active states
function isNavActive(section) {
  const name = String(route.name || '')
  if (section === 'home') return name === 'home'
  if (section === 'free-courses') return name === 'course-catalog' && route.query.price === 'free'
  if (section === 'courses') {
    return (name === 'course-catalog' && route.query.price !== 'free') || name === 'course-detail'
  }
  if (section === 'materials') return name === 'material-catalog' || name === 'material-detail'
  if (section === 'my-courses') {
    return (
      name === 'user-dashboard'
      || name === 'learning-progress'
      || name === 'learning-history'
      || name === 'learning'
    )
  }
  if (section === 'recommendations') return name.includes('recommendation')
  return false
}

const mobileOpen = ref(false)
const mobileCatsOpen = ref(false)
const accountOpen = ref(false)
const megaOpen = ref(false)
const guideOpen = ref(false)
const headerRef = ref(null)
const mobileToggleButtonRef = ref(null)
const accountContainerRef = ref(null)
const accountButtonRef = ref(null)
const megaContainerRef = ref(null)
const megaButtonRef = ref(null)
const learnerSearchOpen = ref(false)
const learnerSearchRef = ref(null)
const feedback = ref('')
let feedbackTimer = null

const initials = computed(() =>
  fullName.value
    .split(/\s+/)
    .filter(Boolean)
    .slice(-2)
    .map((part) => part[0])
    .join('')
    .toLocaleUpperCase('vi') || 'ES',
)

function getCategoryIcon(nameRaw) {
  const name = String(nameRaw || '').toLocaleLowerCase('vi')
  if (/trí tuệ nhân tạo|ai\b|machine learning|học máy|generative|nlp/.test(name)) return Cpu
  if (/dữ liệu|data|phân tích|thống kê|analytics/.test(name)) return BarChart3
  if (/cơ sở dữ liệu|database|sql|điện toán|cloud|hệ thống|mạng|bảo mật|an toàn|linux/.test(name)) return Database
  if (/devops|ci\/cd|kiểm thử|qa|iot|nhúng|blockchain/.test(name)) return Server
  if (/lập trình|code|phần mềm|web|frontend|backend|mobile|fullstack|desktop/.test(name)) return Code2
  if (/thiết kế|ui|ux|đồ họa|design/.test(name)) return Palette
  if (/kinh doanh|quản trị|marketing/.test(name)) return Briefcase
  if (/ngoại ngữ|tiếng anh|ngôn ngữ/.test(name)) return Globe
  return Compass
}

const KNOWN_CATEGORY_THUMB_IDS = new Set([
  '4', '5', '6', '7', '8', '9', '10', '11',
  '28', '29', '30', '31', '32', '33', '34', '35',
  '36', '37', '38', '39', '40', '41', '42', '43',
])

function getCategoryThumbUrl(catId) {
  const key = String(catId ?? '')
  return KNOWN_CATEGORY_THUMB_IDS.has(key) ? `/images/categories/cat-${key}.webp` : ''
}

const activeMegaGroupKey = ref('all')

const MEGA_GROUP_SPECS = [
  {
    key: 'web-software',
    title: 'Lập trình & Phần mềm',
    subtitle: 'Web, Mobile, Game, UI/UX, Giải thuật',
    icon: Code2,
    regex: /web(?!3)|frontend|backend|fullstack|mobile|desktop|lập trình|cấu trúc|thuật toán|ui\/ux|thiết kế|game/i,
  },
  {
    key: 'data-ai',
    title: 'Dữ liệu, SQL & AI',
    subtitle: 'Data, SQL, Machine Learning, Deep Learning',
    icon: Cpu,
    regex: /dữ liệu|data|sql|cơ sở dữ liệu|deep learning|computer vision|machine learning|generative|nlp|trí tuệ nhân tạo|ai\b|phân tích/i,
  },
  {
    key: 'infra-security-qa',
    title: 'Hệ thống, Cloud & Bảo mật',
    subtitle: 'DevOps, Cloud, Linux, Mạng, QA, Web3',
    icon: Server,
    regex: /devops|ci\/cd|linux|hệ điều hành|an toàn|bảo mật|kiểm thử|qa|điện toán|cloud|mạng|iot|nhúng|blockchain|web3/i,
  },
]

const groupedMegaCategories = computed(() => {
  const assigned = new Set()
  const groups = MEGA_GROUP_SPECS.map((spec) => {
    const items = megaCategories.value
      .filter((cat) => !assigned.has(cat.id) && spec.regex.test(cat.name || ''))
      .map((cat) => {
        assigned.add(cat.id)
        return {
          ...cat,
          count: megaCourseCounts.value.get(String(cat.id)) ?? 0,
        }
      })
      .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'vi'))
    return {
      key: spec.key,
      title: spec.title,
      subtitle: spec.subtitle,
      icon: spec.icon,
      items,
    }
  })

  const remaining = megaCategories.value
    .filter((cat) => !assigned.has(cat.id))
    .map((cat) => ({
      ...cat,
      count: megaCourseCounts.value.get(String(cat.id)) ?? 0,
    }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'vi'))

  if (remaining.length) {
    groups[groups.length - 1].items.push(...remaining)
  }
  return groups.filter((g) => g.items.length > 0)
})

const allMegaCategoryItems = computed(() =>
  megaCategories.value
    .map((cat) => ({
      ...cat,
      count: megaCourseCounts.value.get(String(cat.id)) ?? 0,
    }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'vi')),
)

const activeMegaGroup = computed(() => {
  if (activeMegaGroupKey.value === 'all') {
    return {
      key: 'all',
      title: 'Tất cả lĩnh vực đào tạo',
      subtitle: 'Chọn nhanh một lĩnh vực để lọc danh sách khóa học công khai phù hợp.',
      items: allMegaCategoryItems.value,
    }
  }
  return (
    groupedMegaCategories.value.find((g) => g.key === activeMegaGroupKey.value) || {
      key: 'all',
      title: 'Tất cả lĩnh vực đào tạo',
      subtitle: 'Chọn nhanh một lĩnh vực để lọc danh sách khóa học công khai phù hợp.',
      items: allMegaCategoryItems.value,
    }
  )
})

async function ensureMegaMenuData() {
  if (_megaCacheLoaded && megaCategories.value.length) return
  megaLoading.value = true
  try {
    const [catsRes, coursesRes] = await Promise.allSettled([
      fetchUserCategories(),
      fetchUserCourses(),
    ])
    if (catsRes.status === 'fulfilled') {
      megaCategories.value = catsRes.value || []
      _megaCacheLoaded = true
    }
    if (coursesRes.status === 'fulfilled') {
      const counts = new Map()
      for (const c of coursesRes.value || []) {
        if (c.categoryId != null) {
          const key = String(c.categoryId)
          counts.set(key, (counts.get(key) || 0) + 1)
        }
      }
      megaCourseCounts.value = counts
    }
  } finally {
    megaLoading.value = false
  }
}

function toggleMegaMenu() {
  megaOpen.value = !megaOpen.value
  if (megaOpen.value) {
    accountOpen.value = false
    ensureMegaMenuData()
  }
}

function selectMegaCategory(catId) {
  megaOpen.value = false
  mobileOpen.value = false
  router.push({ name: 'course-catalog', query: { category_id: catId } })
}

async function goToAboutSection() {
  mobileOpen.value = false
  megaOpen.value = false
  if (route.name !== 'home') {
    await router.push({ name: 'home' })
    await nextTick()
  }
  setTimeout(() => {
    const el = document.getElementById('why-edusuggest-heading')
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, 80)
}

function openGuideModal() {
  mobileOpen.value = false
  megaOpen.value = false
  guideOpen.value = true
}

watch(() => route.fullPath, () => {
  accountOpen.value = false
  mobileOpen.value = false
  megaOpen.value = false
  if (route.name === 'material-catalog') searchScope.value = 'materials'
  else if (route.name === 'course-catalog') searchScope.value = 'courses'
  searchQuery.value = typeof route.query.q === 'string' ? route.query.q : ''
})

function handleDocumentPointerDown(event) {
  const target = event.target
  if (accountOpen.value && accountContainerRef.value && !accountContainerRef.value.contains(target)) {
    accountOpen.value = false
  }
  if (megaOpen.value && megaContainerRef.value && !megaContainerRef.value.contains(target)) {
    megaOpen.value = false
  }
  if (learnerSearchOpen.value && learnerSearchRef.value && !learnerSearchRef.value.contains(target)) {
    learnerSearchOpen.value = false
  }
  if (mobileOpen.value && headerRef.value && !headerRef.value.contains(target)) {
    mobileOpen.value = false
  }
}

function handleDocumentKeydown(event) {
  if (event.key !== 'Escape') return
  if (megaOpen.value) {
    megaOpen.value = false
    megaButtonRef.value?.focus()
    return
  }
  if (learnerSearchOpen.value) {
    learnerSearchOpen.value = false
    return
  }
  if (accountOpen.value) {
    accountOpen.value = false
    accountButtonRef.value?.focus()
    return
  }
  if (mobileOpen.value) {
    mobileOpen.value = false
    mobileToggleButtonRef.value?.focus()
  }
}

onMounted(async () => {
  document.addEventListener('pointerdown', handleDocumentPointerDown)
  document.addEventListener('keydown', handleDocumentKeydown)
  loadCommerceCapabilities()
  ensureMegaMenuData()
  if (!authState.accessToken || authState.user) {
    if (isAuthenticated.value && isLearner.value) {
      syncLearnerCommerceState()
    }
    return
  }
  try {
    await loadCurrentUser()
    if (isAuthenticated.value && isLearner.value) {
      syncLearnerCommerceState()
    }
  } catch {
    // Keep public navigation intact if session is unavailable
  }
})

function dismissFeedback() {
  if (feedbackTimer) {
    clearTimeout(feedbackTimer)
    feedbackTimer = null
  }
  feedback.value = ''
}

function showFeedback(message) {
  if (feedbackTimer) {
    clearTimeout(feedbackTimer)
    feedbackTimer = null
  }
  feedback.value = message
  feedbackTimer = setTimeout(() => {
    feedback.value = ''
    feedbackTimer = null
  }, 3800)
}

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', handleDocumentPointerDown)
  document.removeEventListener('keydown', handleDocumentKeydown)
  if (feedbackTimer) {
    clearTimeout(feedbackTimer)
    feedbackTimer = null
  }
})

async function endSession() {
  accountOpen.value = false
  mobileOpen.value = false
  resetCommerceState()
  try {
    await logoutAccount()
    showFeedback('Bạn đã đăng xuất khỏi tài khoản.')
    await router.replace({ name: 'home' })
  } catch {
    showFeedback('Phiên đăng nhập trên trình duyệt đã được đóng.')
    await router.replace({ name: 'home' })
  }
}
</script>

<template>
  <header
    ref="headerRef"
    class="sticky top-0 z-40 shadow-[0_2px_12px_-6px_rgba(17,34,51,0.1)]"
  >
    <!-- TIER 1: Public White Bar (Guest) OR Streamlined Single-Tier Learner Workspace Header (Authenticated) -->
    <div class="border-b border-border bg-white text-[#112233]">
      <div
        :class="[
          'mx-auto flex max-w-7xl items-center justify-between gap-2.5 px-3 sm:gap-4 sm:px-6 lg:px-8',
          isAuthenticated ? 'h-[62px] lg:h-[70px]' : 'h-[60px] sm:h-16',
        ]"
      >
        <!-- Left: Mobile Hamburger + Brand Logo -->
        <div class="flex min-w-0 shrink items-center gap-2 sm:shrink-0">
          <button
            ref="mobileToggleButtonRef"
            type="button"
            class="flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-white text-[#112233] transition-colors duration-150 hover:bg-subtle active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40 lg:hidden"
            aria-label="Mở menu điều hướng"
            :aria-expanded="mobileOpen"
            @click="mobileOpen = !mobileOpen"
          >
            <Menu v-if="!mobileOpen" :size="18" aria-hidden="true" />
            <X v-else :size="18" aria-hidden="true" />
          </button>

          <RouterLink
            :to="{ name: 'home' }"
            class="flex min-w-0 shrink items-center gap-2 rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40 sm:shrink-0"
            aria-label="EduSuggest-UTE trang chủ"
          >
            <span class="flex size-8 shrink-0 items-center justify-center rounded-lg bg-[#112233] text-white sm:size-9">
              <GraduationCap :size="18" aria-hidden="true" />
            </span>
            <span class="truncate text-sm font-bold tracking-[-0.02em] text-[#112233] sm:text-lg">
              Edu<span class="text-[#0D9488]">Suggest-UTE</span>
            </span>
          </RouterLink>
        </div>

        <!-- Center (Guest): Commercial Search Bar (Desktop & Tablet) -->
        <form
          v-if="!isAuthenticated"
          class="hidden min-w-0 flex-1 max-w-xl items-center rounded-xl border border-border bg-background/70 px-1.5 py-1 transition-colors duration-150 md:flex focus-within:border-[#0D9488] focus-within:bg-white focus-within:ring-2 focus-within:ring-[#0D9488]/15"
          role="search"
          @submit.prevent="submitHeaderSearch"
        >
          <select
            v-model="searchScope"
            aria-label="Phạm vi tìm kiếm"
            class="h-8 rounded-lg bg-transparent px-2 text-xs font-semibold text-[#112233] outline-none cursor-pointer"
          >
            <option value="courses">Khóa học</option>
            <option value="materials">Tài liệu</option>
          </select>
          <span class="mx-1 h-4 w-px bg-border" aria-hidden="true" />
          <div class="relative flex min-w-0 flex-1 items-center">
            <Search :size="15" class="pointer-events-none absolute left-2.5 text-slate-400" aria-hidden="true" />
            <input
              v-model="searchQuery"
              type="text"
              placeholder="Bạn muốn khám phá bài học gì hôm nay..."
              aria-label="Tìm kiếm khóa học hoặc tài liệu học tập"
              class="h-8 w-full min-w-0 bg-transparent pl-8 pr-7 text-sm text-[#112233] placeholder:text-slate-400 outline-none"
            >
            <button
              v-if="searchQuery"
              type="button"
              class="absolute right-1.5 flex size-5 items-center justify-center rounded-full text-slate-400 hover:bg-subtle hover:text-[#112233]"
              aria-label="Xóa từ khóa tìm kiếm"
              @click="clearHeaderSearch"
            >
              <X :size="13" aria-hidden="true" />
            </button>
          </div>
          <button
            type="submit"
            class="ml-1 inline-flex h-8 shrink-0 items-center justify-center rounded-lg bg-[#0D9488] px-3.5 text-xs font-semibold text-white transition-colors duration-150 hover:bg-[#0F766E] active:scale-[0.98]"
          >
            Tìm kiếm
          </button>
        </form>

        <!-- Center (Authenticated Learner): Streamlined Single-Tier Primary Navigation -->
        <nav
          v-else-if="isLearner"
          class="hidden items-center gap-0.5 lg:flex"
          aria-label="Điều hướng học viên"
        >
          <RouterLink
            :to="{ name: 'home' }"
            :aria-current="route.name === 'home' ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              route.name === 'home'
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Trang chủ
          </RouterLink>
          <RouterLink
            :to="{ name: 'user-dashboard' }"
            :aria-current="route.name === 'user-dashboard' ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              route.name === 'user-dashboard'
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Tổng quan
          </RouterLink>
          <RouterLink
            :to="{ name: 'learning-progress' }"
            :aria-current="['learning-progress', 'learning-history', 'learning'].includes(String(route.name)) ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              ['learning-progress', 'learning-history', 'learning'].includes(String(route.name))
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Khóa học của tôi
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog' }"
            :aria-current="route.name === 'course-catalog' || route.name === 'course-detail' ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              route.name === 'course-catalog' || route.name === 'course-detail'
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Khóa học
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-recommendations' }"
            :aria-current="isNavActive('recommendations') ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              isNavActive('recommendations')
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Gợi ý cho bạn
          </RouterLink>
          <RouterLink
            :to="{ name: 'material-catalog' }"
            :aria-current="isNavActive('materials') ? 'page' : undefined"
            :class="[
              'whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 xl:px-3 xl:text-[13.5px]',
              isNavActive('materials')
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle hover:text-[#0D9488]',
            ]"
          >
            Tài liệu học tập
          </RouterLink>
        </nav>

        <!-- Center (Authenticated Non-Learner visiting public pages) -->
        <nav
          v-else
          class="hidden items-center gap-1 lg:flex"
          aria-label="Điều hướng chính"
        >
          <RouterLink
            :to="{ name: 'home' }"
            class="whitespace-nowrap rounded-lg px-3 py-2 text-[13.5px] font-medium text-[#112233] transition-colors duration-150 hover:bg-subtle hover:text-[#0D9488]"
          >
            Trang chủ
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog' }"
            class="whitespace-nowrap rounded-lg px-3 py-2 text-[13.5px] font-medium text-[#112233] transition-colors duration-150 hover:bg-subtle hover:text-[#0D9488]"
          >
            Khám phá khóa học
          </RouterLink>
          <RouterLink
            :to="{ name: 'material-catalog' }"
            class="whitespace-nowrap rounded-lg px-3 py-2 text-[13.5px] font-medium text-[#112233] transition-colors duration-150 hover:bg-subtle hover:text-[#0D9488]"
          >
            Tài liệu học tập
          </RouterLink>
        </nav>

        <!-- Right: Cart + Auth CTAs or Authenticated Controls -->
        <div class="flex shrink-0 items-center gap-1.5 sm:gap-2">
          <!-- Guest Cart Icon (routes to /cart -> existing auth guard) -->
          <RouterLink
            v-if="!isAuthenticated"
            :to="{ name: 'cart' }"
            class="relative flex size-9 items-center justify-center rounded-lg text-slate-600 transition-colors duration-150 hover:bg-subtle hover:text-[#112233]"
            aria-label="Giỏ hàng"
            title="Giỏ hàng"
          >
            <ShoppingCart :size="18" aria-hidden="true" />
          </RouterLink>

          <template v-if="!isAuthenticated">
            <RouterLink
              :to="{ name: 'login' }"
              class="inline-flex h-9 items-center justify-center rounded-lg border border-border bg-white px-3 text-xs font-semibold text-[#112233] transition-colors duration-150 hover:bg-subtle active:scale-[0.98] sm:px-3.5 sm:text-sm"
            >
              Đăng nhập
            </RouterLink>
            <RouterLink
              :to="{ name: 'register' }"
              class="hidden h-9 items-center justify-center rounded-lg bg-[#112233] px-3.5 text-xs font-semibold text-white transition-colors duration-150 hover:bg-[#1a334d] active:scale-[0.98] sm:inline-flex sm:text-sm"
            >
              Đăng ký
            </RouterLink>
          </template>

          <template v-else>
            <!-- Compact Search Popover Trigger for Authenticated Header -->
            <div ref="learnerSearchRef" class="relative">
              <button
                type="button"
                class="flex size-9 items-center justify-center rounded-lg text-slate-600 transition-colors duration-150 hover:bg-subtle hover:text-[#112233] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40"
                :class="learnerSearchOpen ? 'bg-subtle text-[#0D9488]' : ''"
                aria-label="Tìm kiếm khóa học hoặc tài liệu"
                :aria-expanded="learnerSearchOpen"
                title="Tìm kiếm"
                @click="learnerSearchOpen = !learnerSearchOpen"
              >
                <Search :size="18" aria-hidden="true" />
              </button>

              <Transition name="es-header-popover">
                <form
                  v-if="learnerSearchOpen"
                  class="absolute right-0 top-full z-40 mt-2.5 flex w-[min(calc(100vw-1.5rem),22rem)] items-center gap-1.5 rounded-xl border border-border bg-white p-2 shadow-[0_18px_36px_-14px_rgba(17,34,51,0.24)]"
                  role="search"
                  @submit.prevent="submitHeaderSearch(); learnerSearchOpen = false"
                >
                  <select
                    v-model="searchScope"
                    aria-label="Phạm vi tìm kiếm"
                    class="h-8 rounded-lg bg-subtle px-2 text-xs font-semibold text-[#112233] outline-none"
                  >
                    <option value="courses">Khóa học</option>
                    <option value="materials">Tài liệu</option>
                  </select>
                  <input
                    v-model="searchQuery"
                    type="search"
                    placeholder="Tìm khóa học, tài liệu..."
                    aria-label="Nhập từ khóa tìm kiếm"
                    class="h-8 min-w-0 flex-1 bg-transparent px-1.5 text-sm text-[#112233] placeholder:text-slate-400 outline-none"
                  >
                  <button
                    type="submit"
                    class="inline-flex h-8 shrink-0 items-center justify-center rounded-lg bg-[#0D9488] px-3 text-xs font-semibold text-white transition-colors hover:bg-[#0F766E]"
                  >
                    Tìm
                  </button>
                </form>
              </Transition>
            </div>

            <RouterLink
              v-if="!isLearner"
              :to="{ name: dashboardRouteName }"
              class="hidden h-9 items-center gap-1.5 rounded-lg border border-border bg-white px-3 text-xs font-semibold text-[#112233] transition-colors duration-150 hover:bg-subtle active:scale-[0.98] xl:inline-flex"
            >
              <LayoutDashboard :size="14" aria-hidden="true" />
              <span>Không gian quản lý</span>
            </RouterLink>

            <template v-if="showMarketplaceActions">
              <RouterLink
                :to="{ name: 'wishlist' }"
                :aria-current="route.name === 'wishlist' ? 'page' : undefined"
                :class="[
                  'relative hidden size-9 items-center justify-center rounded-lg transition-colors duration-150 hover:bg-subtle hover:text-[#112233] min-[360px]:flex',
                  route.name === 'wishlist' ? 'bg-subtle text-[#0D9488]' : 'text-slate-600',
                ]"
                :aria-label="`Danh sách yêu thích (${commerceState.wishlistCount} khóa học)`"
                title="Danh sách yêu thích"
              >
                <Heart :size="18" :fill="route.name === 'wishlist' ? 'currentColor' : 'none'" aria-hidden="true" />
                <span
                  v-if="commerceState.wishlistCount > 0"
                  class="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-[#112233] px-1 text-[10px] font-bold leading-none text-white ring-2 ring-white tabular-nums"
                >
                  {{ commerceState.wishlistCount > 99 ? '99+' : commerceState.wishlistCount }}
                </span>
              </RouterLink>

              <RouterLink
                :to="{ name: 'cart' }"
                :aria-current="route.name === 'cart' ? 'page' : undefined"
                :class="[
                  'relative flex size-9 items-center justify-center rounded-lg transition-colors duration-150 hover:bg-subtle hover:text-[#112233]',
                  route.name === 'cart' ? 'bg-subtle text-[#0D9488]' : 'text-slate-600',
                ]"
                :aria-label="`Giỏ hàng (${commerceState.cartCount} khóa học)`"
                title="Giỏ hàng"
              >
                <ShoppingCart :size="18" aria-hidden="true" />
                <span
                  v-if="commerceState.cartCount > 0"
                  class="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-[#0D9488] px-1 text-[10px] font-bold leading-none text-white ring-2 ring-white tabular-nums"
                >
                  {{ commerceState.cartCount > 99 ? '99+' : commerceState.cartCount }}
                </span>
              </RouterLink>
            </template>

            <!-- Account Dropdown (Preserved 100%) -->
            <div ref="accountContainerRef" class="relative">
              <button
                ref="accountButtonRef"
                type="button"
                class="flex items-center gap-2 rounded-xl border border-transparent px-1.5 py-1 transition-colors duration-150 hover:border-border hover:bg-subtle/60 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40"
                aria-label="Mở menu tài khoản"
                :aria-expanded="accountOpen"
                @click="accountOpen = !accountOpen; megaOpen = false"
              >
                <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-[#112233] text-xs font-semibold text-white">
                  {{ initials }}
                </span>
                <span
                  class="hidden max-w-[120px] truncate text-sm font-semibold text-[#112233] sm:block"
                  :title="fullName"
                >
                  {{ shortName }}
                </span>
                <ChevronDown
                  :class="[
                    'hidden shrink-0 text-slate-500 transition-transform duration-200 sm:block',
                    accountOpen ? 'rotate-180 text-[#112233]' : '',
                  ]"
                  :size="14"
                  aria-hidden="true"
                />
              </button>

              <Transition name="es-header-popover">
                <div
                  v-if="accountOpen"
                  class="absolute right-0 top-11 z-50 w-max min-w-[272px] max-w-[calc(100vw-1.5rem)] origin-top-right rounded-xl border border-border/90 bg-surface p-2 shadow-[0_14px_32px_-8px_rgba(17,34,51,0.14),0_2px_6px_-1px_rgba(17,34,51,0.06)]"
                >
                  <p class="border-b border-border/80 px-3 py-2 text-xs text-muted">
                    {{ fullName }} · <strong class="text-navy">{{ roleLabel }}</strong>
                  </p>

                  <RouterLink
                    :to="{ name: dashboardRouteName }"
                    class="mt-1 flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium text-navy transition-colors duration-150 hover:bg-subtle"
                    @click="accountOpen = false"
                  >
                    <LayoutDashboard :size="15" class="shrink-0" aria-hidden="true" />
                    <span class="sm:whitespace-nowrap">{{ isLearner ? 'Không gian học tập' : 'Không gian quản lý' }}</span>
                  </RouterLink>

                  <template v-if="isLearner">
                    <RouterLink
                      :to="{ name: 'user-profile' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <UserRound :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="sm:whitespace-nowrap">Hồ sơ cá nhân</span>
                    </RouterLink>
                    <RouterLink
                      :to="{ name: 'learning-progress' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <BookOpen :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="sm:whitespace-nowrap">Khóa học của tôi</span>
                    </RouterLink>
                    <RouterLink
                      :to="{ name: 'learning-history' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <History :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="sm:whitespace-nowrap">Lịch sử học tập</span>
                    </RouterLink>
                    <RouterLink
                      v-if="commerceState.marketplaceEnabled"
                      :to="{ name: 'wishlist' }"
                      class="flex items-center justify-between gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <span class="flex min-w-0 items-center gap-2.5">
                        <Heart :size="15" class="shrink-0" aria-hidden="true" />
                        <span class="sm:whitespace-nowrap">Danh sách yêu thích</span>
                      </span>
                      <span
                        v-if="commerceState.wishlistCount > 0"
                        class="shrink-0 rounded-full bg-subtle px-2 py-0.5 text-[11px] font-semibold text-navy tabular-nums"
                      >
                        {{ commerceState.wishlistCount }}
                      </span>
                    </RouterLink>
                    <RouterLink
                      v-if="commerceState.marketplaceEnabled"
                      :to="{ name: 'cart' }"
                      class="flex items-center justify-between gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <span class="flex min-w-0 items-center gap-2.5">
                        <ShoppingCart :size="15" class="shrink-0" aria-hidden="true" />
                        <span class="sm:whitespace-nowrap">Giỏ hàng</span>
                      </span>
                      <span
                        v-if="commerceState.cartCount > 0"
                        class="shrink-0 rounded-full bg-teal/15 px-2 py-0.5 text-[11px] font-semibold text-teal-dark tabular-nums"
                      >
                        {{ commerceState.cartCount }}
                      </span>
                    </RouterLink>
                    <RouterLink
                      v-if="commerceState.marketplaceEnabled"
                      :to="{ name: 'order-history' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <ReceiptText :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="sm:whitespace-nowrap">Lịch sử mua hàng</span>
                    </RouterLink>
                    <RouterLink
                      v-if="commerceState.marketplaceEnabled"
                      :to="{ name: 'saved-payment-methods' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <CreditCard :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="sm:whitespace-nowrap">Phương thức thanh toán</span>
                    </RouterLink>
                    <RouterLink
                      :to="{ name: 'provider-application' }"
                      class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false"
                    >
                      <UserPlus :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="whitespace-nowrap">Hợp tác cùng EduSuggest-UTE</span>
                    </RouterLink>
                    <button
                      type="button"
                      class="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                      @click="accountOpen = false; openGuideModal()"
                    >
                      <HelpCircle :size="15" class="shrink-0" aria-hidden="true" />
                      <span class="whitespace-nowrap">Hướng dẫn &amp; Hỗ trợ</span>
                    </button>
                  </template>

                  <RouterLink
                    v-else-if="isProvider"
                    :to="{ name: 'provider-dashboard' }"
                    class="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-navy transition-colors duration-150 hover:bg-subtle"
                    @click="accountOpen = false"
                  >
                    <GraduationCap :size="15" class="shrink-0" aria-hidden="true" />
                    <span class="sm:whitespace-nowrap">Quản lý khóa học</span>
                  </RouterLink>

                  <button
                    type="button"
                    class="mt-1 w-full rounded-lg border-t border-border/80 px-3 py-2 text-left text-sm text-muted transition-colors duration-150 hover:bg-subtle hover:text-navy sm:whitespace-nowrap"
                    @click="endSession"
                  >
                    Đăng xuất
                  </button>
                </div>
              </Transition>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- TIER 2: Teal Pastel Commercial Navigation & Mega Menu Bar (Public Guest Only) -->
    <div v-if="!isAuthenticated" class="hidden border-b border-[#CDE0DA] bg-[#E4F0EC] text-[#112233] lg:block">
      <div class="relative mx-auto flex h-11 max-w-7xl items-center justify-between gap-4 px-6 lg:px-8">
        <!-- Left: Mega Menu Trigger + Primary Navigation Links -->
        <div class="flex min-w-0 items-center gap-1">
          <!-- Mega Menu Container -->
          <div ref="megaContainerRef" class="static">
            <button
              ref="megaButtonRef"
              type="button"
              :aria-expanded="megaOpen"
              aria-haspopup="true"
              class="inline-flex h-8 items-center gap-2 rounded-lg bg-[#0D9488] px-3 text-xs font-semibold text-white transition-colors duration-150 hover:bg-[#0F766E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40"
              @click="toggleMegaMenu"
            >
              <LayoutGrid :size="14" aria-hidden="true" />
              <span class="whitespace-nowrap">Danh mục khóa học</span>
              <ChevronDown
                :size="13"
                class="transition-transform duration-150"
                :class="megaOpen ? 'rotate-180' : ''"
                aria-hidden="true"
              />
            </button>

            <!-- Mega Menu Panel (Modern Two-Pane Layout with 3D Mini-Thumbnails) -->
            <Transition name="es-header-popover">
              <div
                v-if="megaOpen"
                class="absolute left-6 right-6 top-full z-40 mt-2 overflow-hidden rounded-2xl border border-[#CBE0D9] bg-white text-[#112233] shadow-[0_24px_48px_-18px_rgba(17,34,51,0.26)] lg:left-8 lg:right-8"
                role="region"
                aria-label="Danh mục khóa học công khai"
              >
                <div v-if="megaLoading && !megaCategories.length" class="p-8 text-center text-xs text-slate-500">
                  Đang tải danh mục khóa học...
                </div>

                <div v-else class="grid lg:grid-cols-12">
                  <!-- Left Navigation Rail: Domain Groups -->
                  <div class="border-b border-[#DCECE7] bg-[#F3F9F7] p-3.5 lg:col-span-3 lg:border-b-0 lg:border-r">
                    <p class="px-2.5 pb-2 text-[10.5px] font-bold uppercase tracking-[0.12em] text-slate-500">
                      Nhóm lĩnh vực
                    </p>
                    <div class="space-y-1">
                      <button
                        type="button"
                        :class="[
                          'group flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2.5 text-left transition-all duration-150',
                          activeMegaGroupKey === 'all'
                            ? 'bg-white text-[#0D9488] shadow-[0_2px_8px_-4px_rgba(17,34,51,0.16)] ring-1 ring-[#0D9488]/25'
                            : 'text-[#112233] hover:bg-white/75',
                        ]"
                        @mouseenter="activeMegaGroupKey = 'all'"
                        @focus="activeMegaGroupKey = 'all'"
                        @click="activeMegaGroupKey = 'all'"
                      >
                        <span class="flex min-w-0 items-center gap-2.5">
                          <span
                            :class="[
                              'flex size-7 shrink-0 items-center justify-center rounded-lg transition-colors',
                              activeMegaGroupKey === 'all'
                                ? 'bg-[#0D9488] text-white'
                                : 'bg-[#E4F0EC] text-[#0D9488]',
                            ]"
                          >
                            <LayoutGrid :size="14" aria-hidden="true" />
                          </span>
                          <span class="min-w-0">
                            <span class="block truncate text-xs font-bold">Tất cả lĩnh vực</span>
                            <span class="block truncate text-[10.5px] text-slate-500">Toàn bộ danh mục công khai</span>
                          </span>
                        </span>
                        <span class="shrink-0 rounded-full bg-[#E4F0EC] px-2 py-0.5 text-[10.5px] font-bold text-[#0F766E] tabular-nums">
                          {{ megaCategories.length }}
                        </span>
                      </button>

                      <button
                        v-for="group in groupedMegaCategories"
                        :key="group.key"
                        type="button"
                        :class="[
                          'group flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2.5 text-left transition-all duration-150',
                          activeMegaGroupKey === group.key
                            ? 'bg-white text-[#0D9488] shadow-[0_2px_8px_-4px_rgba(17,34,51,0.16)] ring-1 ring-[#0D9488]/25'
                            : 'text-[#112233] hover:bg-white/75',
                        ]"
                        @mouseenter="activeMegaGroupKey = group.key"
                        @focus="activeMegaGroupKey = group.key"
                        @click="activeMegaGroupKey = group.key"
                      >
                        <span class="flex min-w-0 items-center gap-2.5">
                          <span
                            :class="[
                              'flex size-7 shrink-0 items-center justify-center rounded-lg transition-colors',
                              activeMegaGroupKey === group.key
                                ? 'bg-[#0D9488] text-white'
                                : 'bg-[#E4F0EC] text-[#0D9488]',
                            ]"
                          >
                            <component :is="group.icon" :size="14" aria-hidden="true" />
                          </span>
                          <span class="min-w-0">
                            <span class="block truncate text-xs font-bold">{{ group.title }}</span>
                            <span class="block truncate text-[10.5px] text-slate-500">{{ group.subtitle }}</span>
                          </span>
                        </span>
                        <span class="shrink-0 rounded-full bg-[#E4F0EC] px-2 py-0.5 text-[10.5px] font-bold text-[#0F766E] tabular-nums">
                          {{ group.items.length }}
                        </span>
                      </button>
                    </div>
                  </div>

                  <!-- Right Pane: Crisp Balanced Category Grid -->
                  <div class="p-4 lg:col-span-9 lg:p-5">
                    <div class="mb-3.5 flex items-end justify-between gap-3 border-b border-border/70 pb-2.5">
                      <div>
                        <h3 class="text-sm font-bold text-[#112233]">
                          {{ activeMegaGroup.title }}
                        </h3>
                        <p class="mt-0.5 text-[11.5px] text-slate-500">
                          {{ activeMegaGroup.subtitle }}
                        </p>
                      </div>
                      <span class="shrink-0 rounded-full bg-[#F1F6F5] px-2.5 py-0.5 text-[11px] font-semibold text-slate-600 tabular-nums">
                        {{ activeMegaGroup.items.length }} lĩnh vực
                      </span>
                    </div>

                    <div
                      :class="[
                        'grid gap-2',
                        activeMegaGroupKey === 'all' ? 'grid-cols-2 xl:grid-cols-3' : 'grid-cols-2',
                      ]"
                    >
                      <button
                        v-for="cat in activeMegaGroup.items"
                        :key="cat.id"
                        type="button"
                        class="group flex w-full items-center justify-between gap-2.5 rounded-xl border border-transparent bg-[#F8FBFA] px-2.5 py-2 text-left transition-all duration-150 hover:border-[#0D9488]/35 hover:bg-white hover:shadow-[0_4px_12px_-6px_rgba(17,34,51,0.16)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0D9488]/40"
                        @click="selectMegaCategory(cat.id)"
                      >
                        <span class="flex min-w-0 items-center gap-2.5">
                          <span class="flex h-8 w-10 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-black/5 bg-[#E4F0EC]">
                            <img
                              v-if="getCategoryThumbUrl(cat.id)"
                              :src="getCategoryThumbUrl(cat.id)"
                              :alt="cat.name"
                              width="40"
                              height="30"
                              loading="lazy"
                              decoding="async"
                              class="size-full object-cover transition-transform duration-200 group-hover:scale-105"
                            >
                            <component
                              v-else
                              :is="getCategoryIcon(cat.name)"
                              :size="15"
                              class="text-[#0D9488]"
                              aria-hidden="true"
                            />
                          </span>
                          <span class="truncate text-xs font-semibold text-[#112233] transition-colors group-hover:text-[#0D9488]">
                            {{ cat.name }}
                          </span>
                        </span>
                        <span class="shrink-0 rounded-full bg-white px-2 py-0.5 text-[10.5px] font-semibold text-slate-500 ring-1 ring-border/80 transition-colors tabular-nums group-hover:bg-[#0D9488] group-hover:text-white group-hover:ring-[#0D9488]">
                          {{ cat.count }}
                        </span>
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Clean Footer Bar -->
                <div class="flex items-center justify-between border-t border-[#DCECE7] bg-[#F8FBFA] px-5 py-3 text-xs">
                  <span class="text-slate-500">
                    Hiển thị <strong class="font-semibold text-[#112233]">{{ megaCategories.length }}</strong> lĩnh vực đào tạo công khai trên EduSuggest-UTE.
                  </span>
                  <div class="flex items-center gap-4">
                    <RouterLink
                      :to="{ name: 'course-catalog', query: { price: 'free' } }"
                      class="font-semibold text-slate-600 transition-colors hover:text-[#0D9488]"
                      @click="megaOpen = false"
                    >
                      Khóa học miễn phí
                    </RouterLink>
                    <RouterLink
                      :to="{ name: 'course-catalog' }"
                      class="inline-flex items-center gap-1 font-semibold text-[#0D9488] hover:text-[#0F766E]"
                      @click="megaOpen = false"
                    >
                      <span>Xem tất cả khóa học</span>
                      <ArrowRight :size="13" aria-hidden="true" />
                    </RouterLink>
                  </div>
                </div>
              </div>
            </Transition>
          </div>

          <!-- Horizontal Nav Links -->
          <nav class="ml-2 flex items-center gap-0.5" aria-label="Điều hướng chính">
            <RouterLink
              :to="{ name: 'home' }"
              :aria-current="isNavActive('home') ? 'page' : undefined"
              :class="[
                'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                isNavActive('home')
                  ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                  : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
              ]"
            >
              Trang chủ
            </RouterLink>
            <RouterLink
              :to="{ name: 'course-catalog' }"
              :aria-current="isNavActive('courses') ? 'page' : undefined"
              :class="[
                'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                isNavActive('courses')
                  ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                  : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
              ]"
            >
              Khóa học
            </RouterLink>
            <RouterLink
              :to="{ name: 'course-catalog', query: { price: 'free' } }"
              :aria-current="isNavActive('free-courses') ? 'page' : undefined"
              :class="[
                'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                isNavActive('free-courses')
                  ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                  : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
              ]"
            >
              Khóa học miễn phí
            </RouterLink>
            <RouterLink
              :to="{ name: 'material-catalog' }"
              :aria-current="isNavActive('materials') ? 'page' : undefined"
              :class="[
                'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                isNavActive('materials')
                  ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                  : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
              ]"
            >
              Tài liệu học tập
            </RouterLink>
            <template v-if="isAuthenticated && isLearner">
              <RouterLink
                :to="{ name: 'user-dashboard' }"
                :aria-current="isNavActive('my-courses') ? 'page' : undefined"
                :class="[
                  'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                  isNavActive('my-courses')
                    ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                    : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
                ]"
              >
                Học tập của tôi
              </RouterLink>
              <RouterLink
                :to="{ name: 'course-recommendations' }"
                :aria-current="isNavActive('recommendations') ? 'page' : undefined"
                :class="[
                  'whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors duration-150',
                  isNavActive('recommendations')
                    ? 'bg-white/90 font-semibold text-[#0D9488] shadow-[0_1px_2px_rgba(17,34,51,0.06)]'
                    : 'text-[#112233] hover:bg-white/60 hover:text-[#0D9488]',
                ]"
              >
                Gợi ý
              </RouterLink>
            </template>
            <button
              type="button"
              class="hidden whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium text-[#112233] transition-colors duration-150 hover:bg-white/60 hover:text-[#0D9488] xl:inline-flex"
              @click="goToAboutSection"
            >
              Giới thiệu
            </button>
            <button
              type="button"
              class="whitespace-nowrap rounded-lg px-2.5 py-1.5 text-xs font-medium text-[#112233] transition-colors duration-150 hover:bg-white/60 hover:text-[#0D9488]"
              @click="openGuideModal"
            >
              Hướng dẫn
            </button>
          </nav>
        </div>

        <!-- Right: Official Zalo Support Link -->
        <a
          :href="SUPPORT_CONTACT.zaloUrl"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-2.5 py-1 text-xs font-medium text-[#112233] transition-colors duration-150 hover:bg-white/65 hover:text-[#0D9488]"
          :title="`Liên hệ Zalo hỗ trợ ${SUPPORT_CONTACT.name} (${SUPPORT_CONTACT.phoneDisplay})`"
        >
          <MessageCircle :size="14" class="text-[#0D9488]" aria-hidden="true" />
          <span class="text-[#112233]/80">Zalo hỗ trợ:</span>
          <strong class="font-semibold text-[#112233] tabular-nums">{{ SUPPORT_CONTACT.phoneDisplay }}</strong>
        </a>
      </div>
    </div>

    <!-- Mobile & Tablet Navigation Drawer -->
    <Transition name="es-mobile-nav">
      <div v-if="mobileOpen" class="border-b border-border bg-white px-4 py-4 shadow-md lg:hidden">
        <!-- Mobile Search -->
        <form
          class="mb-3 flex items-center gap-1.5 rounded-xl border border-border bg-background/70 p-1.5"
          role="search"
          @submit.prevent="submitHeaderSearch"
        >
          <select
            v-model="searchScope"
            aria-label="Phạm vi tìm kiếm"
            class="h-8 rounded-lg bg-white px-2 text-xs font-semibold text-[#112233] outline-none"
          >
            <option value="courses">Khóa học</option>
            <option value="materials">Tài liệu</option>
          </select>
          <input
            v-model="searchQuery"
            type="text"
            placeholder="Tìm khóa học, tài liệu..."
            aria-label="Tìm kiếm trên di động"
            class="h-8 min-w-0 flex-1 bg-transparent px-2 text-sm text-[#112233] outline-none"
          >
          <button
            type="submit"
            class="inline-flex h-8 shrink-0 items-center justify-center rounded-lg bg-[#0D9488] px-3 text-xs font-semibold text-white"
          >
            Tìm
          </button>
        </form>

        <!-- Mobile Categories Accordion -->
        <div class="mb-3 rounded-xl border border-border/80 bg-background/40">
          <button
            type="button"
            class="flex w-full items-center justify-between px-3 py-2.5 text-sm font-semibold text-[#112233]"
            :aria-expanded="mobileCatsOpen"
            @click="mobileCatsOpen = !mobileCatsOpen; ensureMegaMenuData()"
          >
            <span class="inline-flex items-center gap-2">
              <LayoutGrid :size="15" class="text-[#0D9488]" aria-hidden="true" />
              <span>Danh mục khóa học ({{ megaCategories.length }})</span>
            </span>
            <ChevronDown :size="15" class="transition-transform duration-150" :class="mobileCatsOpen ? 'rotate-180' : ''" aria-hidden="true" />
          </button>
          <div v-if="mobileCatsOpen" class="max-h-56 overflow-y-auto border-t border-border/70 p-2 grid grid-cols-1 gap-1 sm:grid-cols-2">
            <button
              v-for="cat in megaCategories"
              :key="`mob-cat-${cat.id}`"
              type="button"
              class="flex items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-[#112233] hover:bg-white"
              @click="selectMegaCategory(cat.id)"
            >
              <span class="truncate">{{ cat.name }}</span>
              <ChevronRight :size="13" class="shrink-0 text-slate-400" aria-hidden="true" />
            </button>
          </div>
        </div>

        <nav v-if="isAuthenticated && isLearner" class="grid grid-cols-2 gap-2" aria-label="Menu di động học viên">
          <RouterLink
            :to="{ name: 'home' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              route.name === 'home' ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]' : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Trang chủ
          </RouterLink>
          <RouterLink
            :to="{ name: 'user-dashboard' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              route.name === 'user-dashboard' ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]' : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Tổng quan
          </RouterLink>
          <RouterLink
            :to="{ name: 'learning-progress' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              ['learning-progress', 'learning-history', 'learning'].includes(String(route.name))
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Khóa học của tôi
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              route.name === 'course-catalog' || route.name === 'course-detail'
                ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]'
                : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Khóa học
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-recommendations' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              isNavActive('recommendations') ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]' : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Gợi ý cho bạn
          </RouterLink>
          <RouterLink
            :to="{ name: 'material-catalog' }"
            :class="[
              'flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium',
              isNavActive('materials') ? 'bg-[#E0F1EC] font-semibold text-[#0F766E]' : 'text-[#112233] hover:bg-subtle',
            ]"
            @click="mobileOpen = false"
          >
            Tài liệu học tập
          </RouterLink>
        </nav>

        <nav v-else class="grid grid-cols-2 gap-2" aria-label="Menu di động">
          <RouterLink
            :to="{ name: 'home' }"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Trang chủ
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog' }"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Khóa học
          </RouterLink>
          <RouterLink
            :to="{ name: 'course-catalog', query: { price: 'free' } }"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Khóa học miễn phí
          </RouterLink>
          <RouterLink
            :to="{ name: 'material-catalog' }"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Tài liệu học tập
          </RouterLink>
          <button
            type="button"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-left text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="goToAboutSection"
          >
            Giới thiệu
          </button>
          <button
            type="button"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-left text-sm font-medium text-[#112233] hover:bg-subtle"
            @click="openGuideModal"
          >
            Hướng dẫn
          </button>
          <RouterLink
            v-if="isAuthenticated && !isLearner"
            :to="{ name: dashboardRouteName }"
            class="flex min-h-[40px] items-center rounded-lg px-3 py-2 text-sm font-semibold text-[#0D9488] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Không gian quản lý
          </RouterLink>
        </nav>

        <!-- Mobile Zalo Support Link -->
        <a
          :href="SUPPORT_CONTACT.zaloUrl"
          target="_blank"
          rel="noopener noreferrer"
          class="mt-3 flex items-center justify-between rounded-xl border border-teal/25 bg-teal/[0.06] px-3.5 py-2.5 text-xs font-semibold text-[#112233]"
        >
          <span class="inline-flex items-center gap-2">
            <MessageCircle :size="15" class="text-[#0D9488]" aria-hidden="true" />
            <span>Zalo hỗ trợ ({{ SUPPORT_CONTACT.name }})</span>
          </span>
          <span class="tabular-nums text-[#0D9488]">{{ SUPPORT_CONTACT.phoneDisplay }}</span>
        </a>

        <div v-if="!isAuthenticated" class="mt-3 flex gap-2 border-t border-border pt-3">
          <RouterLink
            :to="{ name: 'login' }"
            class="flex h-9 flex-1 items-center justify-center rounded-lg border border-border bg-white text-sm font-semibold text-[#112233] hover:bg-subtle"
            @click="mobileOpen = false"
          >
            Đăng nhập
          </RouterLink>
          <RouterLink
            :to="{ name: 'register' }"
            class="flex h-9 flex-1 items-center justify-center rounded-lg bg-[#112233] text-sm font-semibold text-white hover:bg-[#1a334d]"
            @click="mobileOpen = false"
          >
            Đăng ký
          </RouterLink>
        </div>
      </div>
    </Transition>

    <GuideSupportModal :open="guideOpen" @close="guideOpen = false" />

    <Transition name="es-toast">
      <div
        v-if="feedback || commerceState.toastMessage"
        class="fixed bottom-4 left-4 z-50 flex max-w-sm items-center gap-3 rounded-xl border border-border bg-surface px-4 py-3 text-sm text-navy shadow-[0_14px_32px_-8px_rgba(17,34,51,0.16)]"
        role="status"
        aria-live="polite"
        aria-atomic="true"
      >
        <span class="leading-snug">{{ feedback || commerceState.toastMessage }}</span>
        <button
          type="button"
          class="shrink-0 font-semibold text-teal hover:underline"
          @click="feedback ? dismissFeedback() : dismissCommerceToast()"
        >
          Đóng
        </button>
      </div>
    </Transition>
  </header>
</template>

<style scoped>
.es-header-popover-enter-active,
.es-header-popover-leave-active {
  transition:
    opacity 160ms cubic-bezier(0.23, 1, 0.32, 1),
    transform 160ms cubic-bezier(0.23, 1, 0.32, 1);
}

.es-header-popover-enter-from,
.es-header-popover-leave-to {
  opacity: 0;
  transform: scale(0.98) translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
  .es-header-popover-enter-active,
  .es-header-popover-leave-active {
    transition: opacity 100ms linear;
  }

  .es-header-popover-enter-from,
  .es-header-popover-leave-to {
    transform: none;
  }
}
</style>
