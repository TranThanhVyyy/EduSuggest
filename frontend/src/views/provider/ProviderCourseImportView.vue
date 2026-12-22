<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Upload,
} from 'lucide-vue-next'
import UiAlert from '@/components/ui/UiAlert.vue'
import CourseSimilarityPanel from '@/components/shared/CourseSimilarityPanel.vue'
import {
  checkProviderCourseSimilarity,
  commitCourseExcelFile,
  downloadCourseImportTemplate,
  validateCourseExcelFile,
} from '@/service/learningToolApiService'
import { loadProviderCategories } from '@/service/providerApiService'

const router = useRouter()

const authorizedCategories = ref([])
const loadingCategories = ref(true)

onMounted(async () => {
  try {
    authorizedCategories.value = await loadProviderCategories()
  } catch {
    authorizedCategories.value = []
  } finally {
    loadingCategories.value = false
  }
})

const selectedFile = ref(null)
const downloadingTemplate = ref(false)
const validating = ref(false)
const committing = ref(false)
const errorMessage = ref('')
const validationResult = ref(null)
const similarityLoading = ref(false)
const similarityResult = ref(null)
const similarityError = ref('')

async function handleDownloadTemplate() {
  downloadingTemplate.value = true
  errorMessage.value = ''
  try {
    await downloadCourseImportTemplate()
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể tải tệp Excel mẫu.'
  } finally {
    downloadingTemplate.value = false
  }
}

function handleFileChange(event) {
  const file = event.target?.files?.[0] || null
  validationResult.value = null
  errorMessage.value = ''
  if (!file) {
    selectedFile.value = null
    return
  }
  if (!file.name.toLowerCase().endsWith('.xlsx')) {
    selectedFile.value = null
    errorMessage.value = 'Chỉ hỗ trợ tệp Excel định dạng .xlsx (không hỗ trợ ZIP hoặc macro .xlsm).'
    return
  }
  selectedFile.value = file
}

async function handleValidate() {
  if (!selectedFile.value) return
  validating.value = true
  errorMessage.value = ''
  validationResult.value = null
  similarityResult.value = null
  similarityError.value = ''
  try {
    const res = await validateCourseExcelFile(selectedFile.value)
    validationResult.value = res
    if (res?.valid && res?.preview?.khoaHoc) {
      if (res.similarity) {
        similarityResult.value = res.similarity
      } else {
        similarityLoading.value = true
        try {
          const kh = res.preview.khoaHoc
          similarityResult.value = await checkProviderCourseSimilarity({
            tieuDe: kh.tieuDe,
            moTa: kh.moTa,
            mucTieu: kh.mucTieu,
            kienThucTienQuyet: kh.kienThucTienQuyet,
            ketQuaDatDuoc: kh.ketQuaDatDuoc,
            baiHocs: (res.preview.baiHocs || []).map((l) => ({ tieuDe: l.tieuDe, noiDung: l.noiDung })),
          })
        } catch (simErr) {
          similarityError.value = simErr?.response?.data?.detail || 'Không thể kiểm tra khóa học trùng lặp lúc này.'
        } finally {
          similarityLoading.value = false
        }
      }
    }
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Không thể kiểm tra tệp Excel.'
  } finally {
    validating.value = false
  }
}

async function handleCommit() {
  if (!selectedFile.value || !validationResult.value?.valid || committing.value) return
  committing.value = true
  errorMessage.value = ''
  try {
    const res = await commitCourseExcelFile(
      selectedFile.value,
      validationResult.value.idempotencyKey || '',
    )
    router.push({ name: 'provider-course-lessons', params: { id: res.maKhoaHoc } })
  } catch (err) {
    errorMessage.value = err?.response?.data?.detail || 'Import khóa học thất bại. Dữ liệu đã được rollback an toàn.'
  } finally {
    committing.value = false
  }
}
</script>

<template>
  <div class="mx-auto max-w-5xl space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <button
          type="button"
          class="mb-2 inline-flex items-center gap-1.5 text-xs font-semibold text-slate-600 hover:text-navy"
          @click="router.push({ name: 'provider-courses' })"
        >
          <ArrowLeft :size="14" />
          <span>Quay lại danh sách khóa học</span>
        </button>
        <h1 class="text-xl font-bold text-navy">Nhập khóa học từ Excel (.xlsx)</h1>
        <p class="mt-1 text-xs text-slate-600">
          Nhập cấu trúc khóa học, bài học, câu hỏi kiểm tra và công cụ hỗ trợ thành bản nháp. Video MP4, phụ đề và tài liệu được tải lên riêng ở màn hình quản lý bài học.
        </p>
      </div>
      <button
        type="button"
        :disabled="downloadingTemplate"
        class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
        @click="handleDownloadTemplate"
      >
        <Download :size="14" />
        <span>{{ downloadingTemplate ? 'Đang tạo mẫu...' : 'Tải file Excel mẫu (.xlsx)' }}</span>
      </button>
    </div>

    <UiAlert v-if="errorMessage" variant="danger" title="Lỗi nhập Excel" :message="errorMessage" />

    <!-- Step 1 & 2: File picker -->
    <section class="rounded-xl border border-border bg-surface p-5 space-y-4">
      <div class="flex items-center gap-2 text-sm font-bold text-navy">
        <FileSpreadsheet :size="17" class="text-teal" />
        <span>Bước 1: Chọn tệp Excel (.xlsx) và kiểm tra dữ liệu</span>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <input
          type="file"
          accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
          class="block w-full max-w-md rounded-lg border border-border bg-canvas px-3 py-2 text-xs text-ink file:mr-3 file:rounded-md file:border-0 file:bg-teal/10 file:px-3 file:py-1 file:text-xs file:font-semibold file:text-teal-dark"
          @change="handleFileChange"
        />
        <button
          type="button"
          :disabled="!selectedFile || validating"
          class="ui-button ui-button--primary ui-button--sm inline-flex items-center gap-1.5"
          @click="handleValidate"
        >
          <Upload :size="14" />
          <span>{{ validating ? 'Đang kiểm tra...' : 'Kiểm tra & Xem trước' }}</span>
        </button>
      </div>

      <p class="text-[11px] text-slate-500">
        Gồm các sheet: <code>KhoaHoc</code> (bắt buộc), <code>BaiHoc</code>, <code>CauHoi</code>, <code>LuaChon</code>, <code>CongCu</code> (tùy chọn khi tạo nháp). Tối đa 5 MB, không hỗ trợ ZIP hoặc macro.
      </p>
    </section>

    <!-- Validation Errors -->
    <section
      v-if="validationResult && !validationResult.valid"
      class="rounded-xl border border-danger/30 bg-surface p-5 space-y-3"
    >
      <div class="flex items-center gap-2 text-sm font-bold text-danger">
        <AlertCircle :size="17" />
        <span>Phát hiện {{ validationResult.errors.length }} lỗi dữ liệu cần sửa</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="border-b border-border text-muted">
              <th class="py-2 pr-3">Sheet</th>
              <th class="py-2 pr-3">Dòng</th>
              <th class="py-2 pr-3">Cột</th>
              <th class="py-2">Mô tả lỗi</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(e, idx) in validationResult.errors"
              :key="idx"
              class="border-b border-border/60"
            >
              <td class="py-2 pr-3 font-semibold text-navy">{{ e.sheet }}</td>
              <td class="py-2 pr-3 tabular-nums">{{ e.row }}</td>
              <td class="py-2 pr-3 font-mono text-[11px]">{{ e.column }}</td>
              <td class="py-2 text-danger">{{ e.message }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Preview & Commit -->
    <section
      v-if="validationResult && validationResult.valid"
      class="rounded-xl border border-teal/30 bg-surface p-5 space-y-4"
    >
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
        <div class="flex items-center gap-2 text-sm font-bold text-teal-dark">
          <CheckCircle2 :size="17" />
          <span>Dữ liệu hợp lệ — Xem trước trước khi tạo bản nháp</span>
        </div>
        <button
          type="button"
          :disabled="committing"
          class="ui-button ui-button--primary ui-button--sm"
          @click="handleCommit"
        >
          {{ committing ? 'Đang tạo khóa học bản nháp...' : 'Xác nhận Import (Tạo bản nháp DRAFT)' }}
        </button>
      </div>

      <div v-if="validationResult.preview?.khoaHoc" class="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
        <div class="rounded-lg border border-border bg-canvas p-3">
          <span class="text-muted">Tên khóa học</span>
          <p class="mt-0.5 font-bold text-navy">{{ validationResult.preview.khoaHoc.tieuDe }}</p>
        </div>
        <div class="rounded-lg border border-border bg-canvas p-3">
          <span class="text-muted">Bài học / Câu hỏi</span>
          <p class="mt-0.5 font-bold text-navy tabular-nums">
            {{ validationResult.preview.soBaiHoc }} bài học • {{ validationResult.preview.soCauHoi }} câu hỏi
          </p>
        </div>
        <div class="rounded-lg border border-border bg-canvas p-3">
          <span class="text-muted">Công cụ học tập</span>
          <p class="mt-0.5 font-bold text-navy tabular-nums">{{ validationResult.preview.soCongCu }} liên kết</p>
        </div>
        <div class="rounded-lg border border-border bg-canvas p-3">
          <span class="text-muted">Trạng thái tạo mới</span>
          <p class="mt-0.5 font-bold text-teal-dark">DRAFT / HIDDEN (Chờ hoàn thiện)</p>
        </div>
      </div>

      <UiAlert
        v-if="!loadingCategories && !authorizedCategories.length"
        variant="warning"
        title="Chưa có lĩnh vực chuyên môn được cấp quyền"
        message="Bạn cần đăng ký và được Quản trị viên phê duyệt ít nhất một lĩnh vực chuyên môn trong Hồ sơ Nhà phát triển khóa học trước khi nhập khóa học từ Excel."
      />

      <div
        v-else-if="authorizedCategories.length"
        class="rounded-xl border border-teal/20 bg-teal/5 px-4 py-3 text-xs text-slate-700"
      >
        <span class="font-bold text-navy">Lĩnh vực bạn được phép nhập Excel:</span>
        <span class="ml-1.5">{{ authorizedCategories.map((c) => c.name).join(', ') }}</span>
      </div>

      <CourseSimilarityPanel
        v-if="similarityLoading || similarityResult || similarityError"
        :loading="similarityLoading"
        :result="similarityResult"
        :error="similarityError"
        title="Kiểm tra khóa học trùng lặp"
        subtitle="Đối chiếu nội dung tệp Excel với các khóa học bạn đã tạo để tránh đăng tải trùng lặp."
      />

      <div v-if="validationResult.preview?.baiHocs?.length" class="space-y-1.5">
        <p class="text-xs font-bold text-navy">Danh sách bài học sẽ tạo</p>
        <ul class="space-y-1 text-xs text-slate-600">
          <li
            v-for="l in validationResult.preview.baiHocs"
            :key="l.maThamChieuBaiHoc"
            class="rounded-md border border-border/70 bg-canvas px-3 py-1.5"
          >
            <strong>{{ l.thuTu }}. {{ l.tieuDe }}</strong>
            <span class="ml-2 text-[11px] text-muted">[{{ l.maThamChieuBaiHoc }} • {{ l.loaiNoiDung }}]</span>
          </li>
        </ul>
      </div>
    </section>
  </div>
</template>
