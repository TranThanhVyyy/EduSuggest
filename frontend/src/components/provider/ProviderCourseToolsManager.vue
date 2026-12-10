<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { Plus, Trash2, Wrench } from 'lucide-vue-next'
import {
  attachProviderCourseTool,
  deleteProviderCourseTool,
  fetchProviderAvailableTools,
  fetchProviderCourseTools,
} from '@/service/learningToolApiService'

const props = defineProps({
  courseId: { type: [Number, String], required: true },
  lessons: { type: Array, default: () => [] },
})

const catalog = ref([])
const links = ref([])
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const feedback = ref('')

const form = reactive({
  maCongCu: '',
  maBaiHoc: '',
  phienBanYeuCau: '',
  mucDichSuDung: '',
  mucDoYeuCau: 'REQUIRED',
  huongDanRieng: '',
  lenhCaiDat: '',
})

async function loadData() {
  if (!props.courseId) return
  loading.value = true
  error.value = ''
  try {
    const [cat, cur] = await Promise.all([
      fetchProviderAvailableTools(),
      fetchProviderCourseTools(props.courseId),
    ])
    catalog.value = cat
    links.value = cur
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể tải danh sách công cụ học tập.'
  } finally {
    loading.value = false
  }
}

async function handleAttach() {
  if (!form.maCongCu || saving.value) return
  saving.value = true
  error.value = ''
  feedback.value = ''
  try {
    await attachProviderCourseTool(props.courseId, {
      maCongCu: Number(form.maCongCu),
      maBaiHoc: form.maBaiHoc ? Number(form.maBaiHoc) : null,
      phienBanYeuCau: form.phienBanYeuCau.trim() || null,
      mucDichSuDung: form.mucDichSuDung.trim() || null,
      mucDoYeuCau: form.mucDoYeuCau,
      huongDanRieng: form.huongDanRieng.trim() || null,
      lenhCaiDat: form.lenhCaiDat.trim() || null,
    })
    form.maCongCu = ''
    form.maBaiHoc = ''
    form.phienBanYeuCau = ''
    form.mucDichSuDung = ''
    form.huongDanRieng = ''
    form.lenhCaiDat = ''
    feedback.value = 'Đã gắn công cụ học tập thành công.'
    await loadData()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể gắn công cụ học tập.'
  } finally {
    saving.value = false
  }
}

async function handleRemove(linkId) {
  error.value = ''
  feedback.value = ''
  try {
    await deleteProviderCourseTool(props.courseId, linkId)
    feedback.value = 'Đã gỡ liên kết công cụ.'
    await loadData()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể gỡ công cụ.'
  }
}

onMounted(loadData)
watch(() => props.courseId, loadData)
</script>

<template>
  <section class="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
    <div class="flex items-center justify-between gap-2 border-b border-slate-200 pb-3">
      <div class="flex items-center gap-2">
        <Wrench :size="17" class="text-teal" />
        <h2 class="text-base font-bold text-slate-900">Công cụ hỗ trợ học tập ({{ links.length }})</h2>
      </div>
      <span class="text-xs text-slate-500">Chọn từ danh mục dùng chung của EduSuggest-UTE</span>
    </div>

    <p v-if="error" class="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{{ error }}</p>
    <p v-if="feedback" class="rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-700">{{ feedback }}</p>

    <form class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs" @submit.prevent="handleAttach">
      <label class="block font-semibold text-slate-700">
        Công cụ <span class="text-red-600">*</span>
        <select v-model="form.maCongCu" required class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs">
          <option value="">-- Chọn công cụ --</option>
          <option v-for="t in catalog" :key="t.maCongCu" :value="t.maCongCu">{{ t.tenCongCu }}</option>
        </select>
      </label>
      <label class="block font-semibold text-slate-700">
        Phạm vi gắn
        <select v-model="form.maBaiHoc" class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs">
          <option value="">Toàn khóa học</option>
          <option v-for="l in lessons" :key="l.id || l.maBaiHoc" :value="l.id || l.maBaiHoc">
            Bài {{ l.order || l.thuTu }}: {{ l.title || l.tieuDe }}
          </option>
        </select>
      </label>
      <label class="block font-semibold text-slate-700">
        Mức độ
        <select v-model="form.mucDoYeuCau" class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs">
          <option value="REQUIRED">Bắt buộc (REQUIRED)</option>
          <option value="RECOMMENDED">Khuyến nghị (RECOMMENDED)</option>
        </select>
      </label>
      <label class="block font-semibold text-slate-700">
        Phiên bản yêu cầu
        <input v-model="form.phienBanYeuCau" class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" placeholder="VD: Python 3.11 trở lên" />
      </label>
      <label class="block font-semibold text-slate-700">
        Mục đích sử dụng
        <input v-model="form.mucDichSuDung" class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" placeholder="VD: Chạy bài tập thực hành" />
      </label>
      <label class="block font-semibold text-slate-700">
        Lệnh cài đặt (nếu có)
        <input v-model="form.lenhCaiDat" class="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs font-mono" placeholder="VD: winget install Python.Python.3.11" />
      </label>
      <div class="sm:col-span-2 lg:col-span-3 flex items-center justify-between gap-2">
        <input v-model="form.huongDanRieng" class="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs" placeholder="Hướng dẫn cài đặt riêng cho khóa học / bài học (tùy chọn)..." />
        <button type="submit" :disabled="saving || !form.maCongCu" class="inline-flex items-center gap-1 rounded-lg bg-primary px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50">
          <Plus :size="14" />
          <span>{{ saving ? 'Đang gắn...' : 'Gắn công cụ' }}</span>
        </button>
      </div>
    </form>

    <div v-if="!loading && links.length" class="space-y-2 pt-2">
      <div
        v-for="item in links"
        :key="item.maLienKet"
        class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
      >
        <div>
          <span class="font-bold text-slate-900">{{ item.tenCongCu }}</span>
          <span v-if="item.phienBanYeuCau" class="ml-1.5 text-slate-500">({{ item.phienBanYeuCau }})</span>
          <span class="ml-2 rounded-full bg-white px-2 py-0.5 text-[10px] font-semibold border border-slate-200">
            {{ item.mucDoYeuCau === 'REQUIRED' ? 'Bắt buộc' : 'Khuyến nghị' }}
          </span>
          <span v-if="item.tieuDeBaiHoc" class="ml-2 text-[11px] text-teal-dark">• Bài: {{ item.tieuDeBaiHoc }}</span>
          <p v-if="item.mucDichSuDung" class="text-[11px] text-slate-600 mt-0.5">{{ item.mucDichSuDung }}</p>
        </div>
        <button type="button" class="rounded border border-slate-300 p-1 text-slate-600 hover:border-red-400 hover:text-red-600" title="Gỡ công cụ" @click="handleRemove(item.maLienKet)">
          <Trash2 :size="13" />
        </button>
      </div>
    </div>
  </section>
</template>
