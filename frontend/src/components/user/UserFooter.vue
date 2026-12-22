<script setup>
import { computed, ref } from 'vue'
import { ExternalLink, GraduationCap, MessageCircle } from 'lucide-vue-next'
import GuideSupportModal from '@/components/user/GuideSupportModal.vue'
import { SUPPORT_CONTACT } from '@/config/supportConfig'
import { authState } from '@/service/authState'
import { getRoleLandingRouteName } from '@/service/authService'

const isAuthenticated = computed(() => Boolean(authState.accessToken && authState.user))
const dashboardRouteName = computed(() => getRoleLandingRouteName())
const guideOpen = ref(false)
</script>

<template>
  <footer class="mt-auto border-t border-border bg-subtle/60">
    <div class="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 md:grid-cols-2 lg:grid-cols-4 lg:px-8">
      <div>
        <RouterLink :to="{ name: 'home' }" class="inline-flex items-center gap-2" aria-label="EduSuggest-UTE trang chủ">
          <span class="flex size-7 items-center justify-center rounded-md bg-navy text-white">
            <GraduationCap :size="15" aria-hidden="true" />
          </span>
          <span class="text-base font-bold text-navy">Edu<span class="text-teal">Suggest-UTE</span></span>
        </RouterLink>
        <p class="mt-2 max-w-xs text-xs leading-5 text-muted">
          Nền tảng học tập công nghệ với khóa học được Chuyên gia kiểm duyệt, thư viện tài liệu mở và gợi ý cá nhân hóa.
        </p>
      </div>

      <div>
        <h2 class="text-xs font-bold text-navy">Khám phá</h2>
        <ul class="mt-2 space-y-1.5 text-xs text-muted">
          <li><RouterLink :to="{ name: 'home' }" class="transition-colors hover:text-teal">Trang chủ</RouterLink></li>
          <li><RouterLink :to="{ name: 'course-catalog' }" class="transition-colors hover:text-teal">Khóa học</RouterLink></li>
          <li><RouterLink :to="{ name: 'course-catalog', query: { price: 'free' } }" class="transition-colors hover:text-teal">Khóa học miễn phí</RouterLink></li>
          <li><RouterLink :to="{ name: 'material-catalog' }" class="transition-colors hover:text-teal">Tài liệu học tập</RouterLink></li>
        </ul>
      </div>

      <div>
        <h2 class="text-xs font-bold text-navy">Tài khoản &amp; Hướng dẫn</h2>
        <ul class="mt-2 space-y-1.5 text-xs text-muted">
          <template v-if="!isAuthenticated">
            <li><RouterLink :to="{ name: 'login' }" class="transition-colors hover:text-teal">Đăng nhập</RouterLink></li>
            <li><RouterLink :to="{ name: 'register' }" class="transition-colors hover:text-teal">Đăng ký tài khoản</RouterLink></li>
          </template>
          <template v-else>
            <li><RouterLink :to="{ name: dashboardRouteName }" class="transition-colors hover:text-teal">Khóa học của tôi</RouterLink></li>
            <li><RouterLink :to="{ name: 'learning-progress' }" class="transition-colors hover:text-teal">Tiến độ học tập</RouterLink></li>
            <li><RouterLink :to="{ name: 'user-profile' }" class="transition-colors hover:text-teal">Hồ sơ cá nhân</RouterLink></li>
          </template>
          <li>
            <button type="button" class="transition-colors hover:text-teal" @click="guideOpen = true">
              Hướng dẫn &amp; Câu hỏi thường gặp
            </button>
          </li>
        </ul>
      </div>

      <div>
        <h2 class="text-xs font-bold text-navy">Hỗ trợ học viên</h2>
        <div class="mt-2 space-y-1.5 text-xs text-muted">
          <p>Phụ trách: <strong class="font-semibold text-navy">{{ SUPPORT_CONTACT.name }}</strong></p>
          <p>
            Zalo:
            <a
              :href="SUPPORT_CONTACT.zaloUrl"
              target="_blank"
              rel="noopener noreferrer"
              class="inline-flex items-center gap-1 font-semibold text-teal hover:text-teal-dark hover:underline tabular-nums"
            >
              <MessageCircle :size="13" aria-hidden="true" />
              <span>{{ SUPPORT_CONTACT.phoneDisplay }}</span>
              <ExternalLink :size="11" aria-hidden="true" />
            </a>
          </p>
        </div>
      </div>
    </div>

    <div class="border-t border-border/70 px-4 py-2.5 text-center text-[11px] text-muted">
      © {{ new Date().getFullYear() }} EduSuggest-UTE · Nền tảng gợi ý khóa học và tài liệu học tập
    </div>

    <GuideSupportModal :open="guideOpen" @close="guideOpen = false" />
  </footer>
</template>
