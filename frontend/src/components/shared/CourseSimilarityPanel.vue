<script setup>
import { computed } from 'vue'
import { AlertTriangle, CheckCircle2, ExternalLink, Info, Loader2, Sparkles } from 'lucide-vue-next'

const props = defineProps({
  result: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  title: { type: String, default: 'Kiểm tra độ tương đồng nội dung (TF-IDF & Cosine)' },
})

const levelStyle = computed(() => {
  const lvl = props.result?.warningLevel || 'NONE'
  if (lvl === 'DUPLICATE_REVIEW') {
    return {
      border: 'border-red-300 bg-red-50/70',
      badge: 'bg-red-100 text-red-800 border-red-200',
      label: 'Cần xem xét trùng lặp (≥ 90%)',
      icon: AlertTriangle,
    }
  }
  if (lvl === 'HIGH') {
    return {
      border: 'border-amber-300 bg-amber-50/70',
      badge: 'bg-amber-100 text-amber-900 border-amber-200',
      label: 'Tương đồng cao (75% – 89%)',
      icon: AlertTriangle,
    }
  }
  if (lvl === 'RELATED') {
    return {
      border: 'border-teal/40 bg-teal/5',
      badge: 'bg-teal/15 text-teal-dark border-teal/30',
      label: 'Nội dung liên quan (60% – 74%)',
      icon: Info,
    }
  }
  return {
    border: 'border-border bg-surface',
    badge: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    label: 'Chưa phát hiện tương đồng cao',
    icon: CheckCircle2,
  }
})
</script>

<template>
  <section
    :class="['min-w-0 overflow-hidden rounded-xl border p-4 space-y-3 text-xs transition-colors', levelStyle.border]"
    aria-label="Cảnh báo khóa học có nội dung tương tự"
  >
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2 font-bold text-navy">
        <Sparkles :size="15" class="text-teal shrink-0" aria-hidden="true" />
        <span>{{ title }}</span>
      </div>
      <span
        v-if="loading"
        class="inline-flex items-center gap-1.5 rounded-full bg-subtle px-2.5 py-0.5 text-[11px] font-medium text-slate-600"
      >
        <Loader2 :size="12" class="animate-spin" />
        <span>Đang kiểm tra nội dung...</span>
      </span>
      <span
        v-else-if="result"
        :class="['inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold', levelStyle.badge]"
      >
        <component :is="levelStyle.icon" :size="12" />
        <span>{{ levelStyle.label }}</span>
      </span>
    </div>

    <p v-if="error" class="text-danger">{{ error }}</p>

    <template v-else-if="result">
      <p class="text-slate-700 leading-relaxed">
        {{ result.warningMessage }}
        <span v-if="result.maxScorePercent > 0" class="font-semibold text-navy">
          (Điểm cao nhất: {{ result.maxScorePercent }}%)
        </span>
      </p>

      <div v-if="result.matches?.length" class="space-y-2">
        <article
          v-for="m in result.matches"
          :key="m.maKhoaHoc"
          class="min-w-0 rounded-lg border border-border bg-surface p-3 space-y-1.5"
        >
          <div class="flex flex-wrap items-start justify-between gap-2">
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="font-bold text-navy break-words">#{{ m.maKhoaHoc }} — {{ m.tieuDe }}</span>
                <span v-if="m.isOwnCourse" class="rounded bg-subtle px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                  Khóa của bạn
                </span>
                <span v-else-if="!m.isPublic && m.trangThaiDuyet" class="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-600">
                  {{ m.trangThaiDuyet }}
                </span>
              </div>
              <p class="mt-0.5 text-[11px] text-slate-500">
                <span v-if="m.tenDanhMuc">{{ m.tenDanhMuc }}</span>
                <span v-if="m.trinhDo"> • {{ m.trinhDo }}</span>
                <span> • {{ m.soBaiHoc }} bài học</span>
              </p>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <span class="rounded-md bg-navy px-2 py-0.5 text-[11px] font-bold text-white tabular-nums">
                {{ m.scorePercent }}%
              </span>
              <a
                v-if="m.publicUrl"
                :href="m.publicUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex items-center gap-1 text-[11px] font-semibold text-teal hover:underline"
              >
                <span>Xem khóa</span>
                <ExternalLink :size="11" />
              </a>
            </div>
          </div>

          <div v-if="m.matchedComponents?.length" class="flex flex-wrap gap-1.5 pt-0.5">
            <span
              v-for="comp in m.matchedComponents"
              :key="comp.field"
              class="rounded bg-canvas border border-border px-2 py-0.5 text-[10px] text-slate-700"
            >
              {{ comp.label }}: <strong>{{ comp.scorePercent }}%</strong>
            </span>
          </div>

          <p v-if="m.sharedKeywords?.length" class="text-[11px] text-slate-500">
            Từ khóa chung nổi bật: <span class="font-medium text-slate-700">{{ m.sharedKeywords.join(', ') }}</span>
          </p>
        </article>
      </div>

      <p
        v-if="result.hiddenSimilarCount > 0"
        class="rounded-md border border-border bg-canvas px-3 py-2 text-[11px] text-slate-600"
      >
        Hệ thống ghi nhận thêm <strong>{{ result.hiddenSimilarCount }}</strong> khóa học chưa công khai của đơn vị khác có nội dung liên quan (chi tiết riêng tư được bảo vệ; Chuyên gia kiểm duyệt sẽ rà soát khi gửi duyệt).
      </p>

      <p class="text-[11px] text-slate-500">
        Chỉ số tương đồng chỉ mang tính tham khảo học thuật, không phải kết luận đạo văn và không chặn lưu bản nháp.
      </p>
    </template>
  </section>
</template>
