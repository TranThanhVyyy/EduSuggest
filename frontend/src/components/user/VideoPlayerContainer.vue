<script setup>
import { ref } from 'vue'
import { ExternalLink, RefreshCw, Video } from 'lucide-vue-next'

defineProps({
  /** 'internal' | 'youtube' | 'direct' | 'external' */
  mode: {
    type: String,
    required: true,
  },
  lessonKey: {
    type: [String, Number],
    required: true,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  error: {
    type: String,
    default: '',
  },
  streamUrl: {
    type: String,
    default: '',
  },
  directUrl: {
    type: String,
    default: '',
  },
})

const emit = defineEmits([
  'retry',
  'loadedmetadata',
  'timeupdate',
  'pause',
  'seeked',
  'ended',
  'error',
])

const videoEl = ref(null)
const ytHostEl = ref(null)

defineExpose({
  getVideoElement: () => videoEl.value,
  getYoutubeHostElement: () => ytHostEl.value,
})
</script>

<template>
  <div
    :key="`player-${mode}-${lessonKey}`"
    class="relative aspect-video w-full overflow-hidden rounded-[12px] border border-border bg-black"
    data-testid="unified-video-player"
    :data-player-mode="mode"
  >
    <!-- Unified Loading State -->
    <div
      v-if="loading"
      class="flex h-full w-full flex-col items-center justify-center gap-2.5 bg-black px-4 text-center text-xs text-slate-300"
    >
      <RefreshCw :size="20" class="animate-spin text-teal" aria-hidden="true" />
      <span>Đang tải luồng phát video bài giảng…</span>
    </div>

    <!-- Unified Error State -->
    <div
      v-else-if="error"
      class="flex h-full w-full flex-col items-center justify-center gap-3 bg-black p-6 text-center text-xs text-rose-200"
    >
      <p class="max-w-md leading-relaxed">{{ error }}</p>
      <button
        type="button"
        class="ui-button ui-button--secondary ui-button--sm inline-flex items-center gap-1.5"
        @click="emit('retry')"
      >
        <RefreshCw :size="13" aria-hidden="true" />
        <span>Thử tải lại video</span>
      </button>
    </div>

    <!-- Adapter 1: Internal Private HTML5 MP4 Video (HTTP Range 206, native controls, no learner subtitle tracks) -->
    <video
      v-else-if="mode === 'internal' && streamUrl"
      ref="videoEl"
      :src="streamUrl"
      controls
      controlslist="nodownload"
      preload="metadata"
      playsinline
      class="block h-full w-full bg-black object-contain"
      @loadedmetadata="(e) => emit('loadedmetadata', e)"
      @timeupdate="(e) => emit('timeupdate', e)"
      @pause="(e) => emit('pause', e)"
      @seeked="(e) => emit('seeked', e)"
      @ended="(e) => emit('ended', e)"
      @error="(e) => emit('error', e)"
    />

    <!-- Adapter 2: YouTube IFrame Player API Host (no overlay over native YouTube branding/controls) -->
    <div
      v-else-if="mode === 'youtube'"
      ref="ytHostEl"
      class="h-full w-full bg-black"
    />

    <!-- Adapter 3: Direct External HTML5 Video -->
    <video
      v-else-if="mode === 'direct' && directUrl"
      ref="videoEl"
      :src="directUrl"
      controls
      playsinline
      class="block h-full w-full bg-black object-contain"
      @loadedmetadata="(e) => emit('loadedmetadata', e)"
      @timeupdate="(e) => emit('timeupdate', e)"
      @pause="(e) => emit('pause', e)"
      @seeked="(e) => emit('seeked', e)"
      @ended="(e) => emit('ended', e)"
    />

    <!-- Adapter 4: External Non-Embeddable Link Fallback -->
    <div
      v-else-if="mode === 'external' && directUrl"
      class="flex h-full w-full flex-col items-center justify-center bg-black p-6 text-center text-white"
    >
      <Video :size="36" class="mb-3 text-teal" aria-hidden="true" />
      <h3 class="mb-1.5 text-sm font-semibold text-white">Video bài giảng trực tuyến</h3>
      <p class="mb-4 max-w-md text-xs text-slate-300">
        Mở liên kết nguồn bên dưới để xem video bài giảng trực tiếp tại trang phát hành.
      </p>
      <a
        :href="directUrl"
        target="_blank"
        rel="noopener noreferrer"
        class="ui-button ui-button--secondary ui-button--sm inline-flex items-center gap-1.5"
      >
        <span>Mở bài giảng tại nguồn</span>
        <ExternalLink :size="13" aria-hidden="true" />
      </a>
    </div>
  </div>
</template>
