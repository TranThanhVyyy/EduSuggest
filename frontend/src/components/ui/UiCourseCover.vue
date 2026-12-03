<script setup>
import { computed, ref, watch } from 'vue'
import { Image } from 'lucide-vue-next'
import { resolveMediaUrl } from '@/service/api'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  source: {
    type: String,
    default: '',
  },
  alt: {
    type: String,
    default: 'Ảnh bìa khóa học',
  },
  loading: {
    type: String,
    default: 'lazy',
    validator: (value) => ['eager', 'lazy'].includes(value),
  },
})

const failed = ref(false)
const resolvedSource = computed(() => resolveMediaUrl(props.source))

watch(
  () => props.source,
  () => {
    failed.value = false
  },
)
</script>

<template>
  <div
    v-bind="$attrs"
    class="flex shrink-0 items-center justify-center overflow-hidden border border-border bg-subtle text-muted"
  >
    <img
      v-if="resolvedSource && !failed"
      :src="resolvedSource"
      :alt="alt"
      :loading="loading"
      decoding="async"
      class="h-full w-full object-cover"
      @error="failed = true"
    >
    <div v-else role="img" :aria-label="`${alt} chưa khả dụng`" class="flex h-full w-full items-center justify-center">
      <Image :size="18" aria-hidden="true" />
    </div>
  </div>
</template>
