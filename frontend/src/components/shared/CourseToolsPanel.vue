<script setup>
import { onMounted, ref, watch } from 'vue'
import { Check, Copy, ExternalLink, Terminal, Wrench } from 'lucide-vue-next'
import {
  fetchExpertCourseTools,
  fetchPublicCourseTools,
} from '@/service/learningToolApiService'

const props = defineProps({
  courseId: { type: [Number, String], required: true },
  mode: { type: String, default: 'public' }, // 'public' | 'expert'
  title: { type: String, default: 'Công cụ hỗ trợ học tập' },
})

const loading = ref(false)
const tools = ref([])
const copiedId = ref(null)

async function load() {
  if (!props.courseId) return
  loading.value = true
  try {
    tools.value =
      props.mode === 'expert'
        ? await fetchExpertCourseTools(props.courseId)
        : await fetchPublicCourseTools(props.courseId)
  } catch {
    tools.value = []
  } finally {
    loading.value = false
  }
}

async function copyCommand(item) {
  if (!item?.lenhCaiDat) return
  try {
    await navigator.clipboard.writeText(item.lenhCaiDat)
    copiedId.value = item.maLienKet
    setTimeout(() => {
      if (copiedId.value === item.maLienKet) copiedId.value = null
    }, 1800)
  } catch {
    copiedId.value = null
  }
}

onMounted(load)
watch(() => props.courseId, load)
</script>

<template>
  <section
    v-if="!loading && tools.length > 0"
    class="rounded-xl border border-border bg-surface p-4 sm:p-5 space-y-3.5"
  >
    <div class="flex items-center justify-between gap-2 border-b border-border/70 pb-2.5">
      <div class="flex items-center gap-2">
        <Wrench :size="16" class="text-teal" aria-hidden="true" />
        <h3 class="text-sm font-bold text-navy">{{ title }} ({{ tools.length }})</h3>
      </div>
      <span class="text-[11px] text-muted">Cài đặt trên máy cá nhân từ nguồn chính thức</span>
    </div>

    <div class="grid gap-3 sm:grid-cols-2">
      <article
        v-for="item in tools"
        :key="item.maLienKet"
        class="min-w-0 overflow-hidden rounded-lg border border-border bg-canvas p-3.5 space-y-2"
      >
        <div class="flex flex-wrap items-center justify-between gap-1.5">
          <div class="flex items-center gap-2 min-w-0">
            <span class="text-xs font-bold text-navy truncate">{{ item.tenCongCu }}</span>
            <span
              v-if="item.phienBanYeuCau"
              class="rounded bg-subtle px-1.5 py-0.5 text-[10px] font-medium text-slate-600"
            >
              {{ item.phienBanYeuCau }}
            </span>
          </div>
          <span
            :class="
              item.mucDoYeuCau === 'REQUIRED'
                ? 'bg-teal/15 text-teal-dark border-teal/30'
                : 'bg-slate-100 text-slate-600 border-border'
            "
            class="rounded-full border px-2 py-0.5 text-[10px] font-semibold"
          >
            {{ item.mucDoYeuCau === 'REQUIRED' ? 'Bắt buộc' : 'Khuyến nghị' }}
          </span>
        </div>

        <p v-if="item.tieuDeBaiHoc" class="text-[11px] font-medium text-teal-dark">
          Áp dụng cho bài: {{ item.tieuDeBaiHoc }}
        </p>

        <p v-if="item.mucDichSuDung || item.moTaCongCu" class="text-xs text-slate-600 leading-relaxed">
          {{ item.mucDichSuDung || item.moTaCongCu }}
        </p>

        <p
          v-if="item.huongDanRieng || item.huongDanCaiDatChung"
          class="text-[11px] text-slate-500 leading-relaxed"
        >
          <strong>Hướng dẫn:</strong> {{ item.huongDanRieng || item.huongDanCaiDatChung }}
        </p>

        <div
          v-if="item.lenhCaiDat"
          class="flex min-w-0 items-center justify-between gap-2 rounded-md border border-border bg-navy px-2.5 py-1.5 text-[11px] font-mono text-slate-100"
        >
          <span class="flex min-w-0 flex-1 items-center gap-1.5">
            <Terminal :size="12" class="shrink-0 text-teal-light" aria-hidden="true" />
            <code class="min-w-0 truncate">{{ item.lenhCaiDat }}</code>
          </span>
          <button
            type="button"
            class="inline-flex shrink-0 items-center gap-1 rounded bg-white/10 px-2 py-0.5 text-[10px] font-sans font-semibold text-white hover:bg-white/20"
            @click="copyCommand(item)"
          >
            <Check v-if="copiedId === item.maLienKet" :size="11" />
            <Copy v-else :size="11" />
            <span>{{ copiedId === item.maLienKet ? 'Đã chép' : 'Sao chép' }}</span>
          </button>
        </div>

        <div class="flex flex-wrap items-center gap-3 pt-0.5 text-[11px]">
          <a
            v-if="item.duongDanTaiXuong"
            :href="item.duongDanTaiXuong"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex items-center gap-1 font-semibold text-teal hover:underline"
          >
            <span>Tải xuống chính thức</span>
            <ExternalLink :size="11" />
          </a>
          <a
            v-if="item.trangChuChinhThuc && item.trangChuChinhThuc !== item.duongDanTaiXuong"
            :href="item.trangChuChinhThuc"
            target="_blank"
            rel="noopener noreferrer"
            class="inline-flex items-center gap-1 font-medium text-slate-600 hover:text-navy hover:underline"
          >
            <span>Trang chủ</span>
            <ExternalLink :size="11" />
          </a>
        </div>
      </article>
    </div>
  </section>
</template>
