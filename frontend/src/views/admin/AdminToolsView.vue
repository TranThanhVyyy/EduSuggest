<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ExternalLink, Pencil, Plus, Power, Search, Trash2, Wrench } from 'lucide-vue-next'
import PaginationControls from '@/components/reviewer/PaginationControls.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import {
  createAdminTool,
  deleteAdminTool,
  fetchAdminTools,
  updateAdminTool,
  updateAdminToolStatus,
} from '@/service/learningToolApiService'

const tools = ref([])
const loading = ref(true)
const query = ref('')
const error = ref('')
const feedback = ref('')
const saving = ref(false)
const editingId = ref(null)
const currentPage = ref(1)
const pageSize = ref(10)
const totalPages = computed(() => Math.max(1, Math.ceil(tools.value.length / pageSize.value)))
const paginatedTools = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return tools.value.slice(start, start + pageSize.value)
})
watch([tools, pageSize], () => {
  if (currentPage.value > totalPages.value) currentPage.value = totalPages.value
})

const form = reactive({
  tenCongCu: '',
  moTa: '',
  trangChuChinhThuc: '',
  duongDanTaiXuong: '',
  huongDanCaiDatChung: '',
})

function resetForm() {
  editingId.value = null
  form.tenCongCu = ''
  form.moTa = ''
  form.trangChuChinhThuc = ''
  form.duongDanTaiXuong = ''
  form.huongDanCaiDatChung = ''
}

function startEdit(tool) {
  editingId.value = tool.maCongCu
  form.tenCongCu = tool.tenCongCu || ''
  form.moTa = tool.moTa || ''
  form.trangChuChinhThuc = tool.trangChuChinhThuc || ''
  form.duongDanTaiXuong = tool.duongDanTaiXuong || ''
  form.huongDanCaiDatChung = tool.huongDanCaiDatChung || ''
  feedback.value = ''
  error.value = ''
}

async function loadTools() {
  loading.value = true
  error.value = ''
  try {
    tools.value = await fetchAdminTools(query.value.trim())
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể tải danh mục công cụ học tập.'
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  saving.value = true
  error.value = ''
  feedback.value = ''
  try {
    const payload = {
      tenCongCu: form.tenCongCu.trim(),
      moTa: form.moTa.trim() || null,
      trangChuChinhThuc: form.trangChuChinhThuc.trim() || null,
      duongDanTaiXuong: form.duongDanTaiXuong.trim() || null,
      huongDanCaiDatChung: form.huongDanCaiDatChung.trim() || null,
    }
    if (editingId.value) {
      await updateAdminTool(editingId.value, payload)
      feedback.value = 'Đã cập nhật công cụ học tập.'
    } else {
      await createAdminTool(payload)
      feedback.value = 'Đã thêm công cụ học tập mới vào danh mục dùng chung.'
    }
    resetForm()
    await loadTools()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể lưu công cụ học tập.'
  } finally {
    saving.value = false
  }
}

async function handleToggleStatus(tool) {
  error.value = ''
  feedback.value = ''
  const nextStatus = tool.trangThai === 'ACTIVE' ? 'INACTIVE' : 'ACTIVE'
  try {
    await updateAdminToolStatus(tool.maCongCu, nextStatus)
    feedback.value = `Đã chuyển '${tool.tenCongCu}' sang trạng thái ${nextStatus}.`
    await loadTools()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể cập nhật trạng thái công cụ.'
  }
}

async function handleDelete(tool) {
  error.value = ''
  feedback.value = ''
  try {
    await deleteAdminTool(tool.maCongCu)
    feedback.value = `Đã xóa công cụ '${tool.tenCongCu}'.`
    await loadTools()
  } catch (err) {
    error.value = err?.response?.data?.detail || 'Không thể xóa công cụ đang có liên kết.'
  }
}

onMounted(loadTools)
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-navy flex items-center gap-2">
          <Wrench :size="20" class="text-teal" />
          <span>Quản lý danh mục công cụ học tập</span>
        </h1>
        <p class="mt-1 text-xs text-slate-600">
          Danh mục công cụ dùng chung cho toàn bộ Nhà phát triển khóa học trên EduSuggest-UTE. Công cụ đang có liên kết không được phép xóa.
        </p>
      </div>
    </div>

    <UiAlert v-if="error" variant="danger" title="Thông báo lỗi" :message="error" />
    <UiAlert v-if="feedback" variant="success" title="Thành công" :message="feedback" />

    <div class="grid gap-6 lg:grid-cols-12">
      <!-- Form -->
      <form
        class="rounded-xl border border-border bg-surface p-5 space-y-3 lg:col-span-4 h-fit text-xs"
        @submit.prevent="handleSave"
      >
        <h2 class="text-sm font-bold text-navy">
          {{ editingId ? 'Chỉnh sửa công cụ' : 'Thêm công cụ mới' }}
        </h2>
        <label class="block font-semibold text-navy">
          Tên công cụ <span class="text-danger">*</span>
          <input v-model="form.tenCongCu" required class="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs" placeholder="VD: PostgreSQL" />
        </label>
        <label class="block font-semibold text-navy">
          Mô tả ngắn
          <textarea v-model="form.moTa" rows="2" class="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs" />
        </label>
        <label class="block font-semibold text-navy">
          Trang chủ chính thức (https://...)
          <input v-model="form.trangChuChinhThuc" class="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs" placeholder="https://..." />
        </label>
        <label class="block font-semibold text-navy">
          Đường dẫn tải xuống chính thức
          <input v-model="form.duongDanTaiXuong" class="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs" placeholder="https://..." />
        </label>
        <label class="block font-semibold text-navy">
          Hướng dẫn cài đặt chung
          <textarea v-model="form.huongDanCaiDatChung" rows="3" class="mt-1 w-full rounded-lg border border-border bg-canvas px-3 py-2 text-xs" />
        </label>
        <div class="flex items-center gap-2 pt-1">
          <button type="submit" :disabled="saving" class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1">
            <Plus v-if="!editingId" :size="14" />
            <span>{{ saving ? 'Đang lưu...' : editingId ? 'Cập nhật' : 'Thêm công cụ' }}</span>
          </button>
          <button v-if="editingId" type="button" class="ui-button ui-button--outline ui-button--sm" @click="resetForm">
            Hủy sửa
          </button>
        </div>
      </form>

      <!-- List -->
      <section class="rounded-xl border border-border bg-surface p-5 space-y-4 lg:col-span-8">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="relative flex-1 min-w-[200px]">
            <Search :size="14" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              v-model="query"
              placeholder="Tìm tên công cụ..."
              class="w-full rounded-lg border border-border bg-canvas py-1.5 pl-8 pr-3 text-xs"
              @keyup.enter="loadTools"
            />
          </div>
          <button type="button" class="ui-button ui-button--outline ui-button--sm" @click="loadTools">Tìm kiếm</button>
        </div>

        <p v-if="loading" class="text-xs text-muted">Đang tải danh mục công cụ...</p>
        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-border text-muted">
                <th class="py-2 pr-3">Công cụ</th>
                <th class="py-2 pr-3">Liên kết</th>
                <th class="py-2 pr-3">Trạng thái</th>
                <th class="py-2 text-right">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="t in paginatedTools" :key="t.maCongCu" class="border-b border-border/60">
                <td class="py-2.5 pr-3">
                  <p class="font-bold text-navy">{{ t.tenCongCu }}</p>
                  <p v-if="t.moTa" class="text-[11px] text-slate-500 line-clamp-1">{{ t.moTa }}</p>
                  <a
                    v-if="t.duongDanTaiXuong"
                    :href="t.duongDanTaiXuong"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="inline-flex items-center gap-1 text-[11px] text-teal hover:underline"
                  >
                    <span>Trang tải chính thức</span>
                    <ExternalLink :size="10" />
                  </a>
                </td>
                <td class="py-2.5 pr-3 tabular-nums font-semibold text-navy">{{ t.soLienKet }}</td>
                <td class="py-2.5 pr-3">
                  <span
                    :class="t.trangThai === 'ACTIVE' ? 'bg-teal/15 text-teal-dark' : 'bg-slate-200 text-slate-600'"
                    class="rounded-full px-2 py-0.5 text-[10px] font-semibold"
                  >
                    {{ t.trangThai === 'ACTIVE' ? 'Đang dùng' : 'Ngừng dùng' }}
                  </span>
                </td>
                <td class="py-2.5 text-right">
                  <div class="inline-flex items-center gap-1.5">
                    <button type="button" class="rounded border border-border p-1 hover:border-teal hover:text-teal" title="Chỉnh sửa" @click="startEdit(t)">
                      <Pencil :size="13" />
                    </button>
                    <button type="button" class="rounded border border-border p-1 hover:border-amber-dark hover:text-amber-dark" title="Bật/Ngừng dùng" @click="handleToggleStatus(t)">
                      <Power :size="13" />
                    </button>
                    <button
                      type="button"
                      :disabled="t.soLienKet > 0"
                      class="rounded border border-border p-1 hover:border-danger hover:text-danger disabled:opacity-40"
                      :title="t.soLienKet > 0 ? 'Đang có khóa học sử dụng' : 'Xóa công cụ'"
                      @click="handleDelete(t)"
                    >
                      <Trash2 :size="13" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <PaginationControls
            v-if="tools.length > 0"
            v-model="currentPage"
            :total-pages="totalPages"
            :total-items="tools.length"
          />
        </div>
      </section>
    </div>
  </div>
</template>
