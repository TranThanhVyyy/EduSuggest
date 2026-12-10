<script setup>
import { computed, onMounted, ref } from 'vue'
import { ArrowLeft, CheckCircle2, FileVideo, HelpCircle, Play, Plus, Save, Subtitles, Trash2, Upload } from 'lucide-vue-next'
import { useRoute } from 'vue-router'
import ProviderCourseToolsManager from '@/components/provider/ProviderCourseToolsManager.vue'
import ToastMessage from '@/components/reviewer/ToastMessage.vue'
import {
  PROVIDER_STATUS,
  createProviderLesson,
  deleteProviderLesson,
  fetchProviderLessonQuiz,
  fetchProviderVideoStreamTicket,
  loadProviderCourse,
  providerErrorMessage,
  saveProviderLessonQuiz,
  updateProviderLesson,
  uploadProviderLessonSubtitle,
  uploadProviderLessonVideo,
} from '@/service/providerApiService'

const route = useRoute()
const courseId = String(route.params.id)
const course = ref(null)
const loadError = ref('')
const errorMessage = ref('')
const toastMessage = ref('')

async function refresh() {
  try {
    course.value = await loadProviderCourse(courseId)
  } catch (error) {
    loadError.value = providerErrorMessage(error, 'Không thể tải danh sách bài học.')
  }
}

onMounted(refresh)

const lessons = computed(() => course.value?.lessons || [])
const canEdit = computed(() => course.value && [
  PROVIDER_STATUS.draft,
  PROVIDER_STATUS.rejected,
  PROVIDER_STATUS.changesRequested,
].includes(course.value.status))

async function run(action, successMessage) {
  try {
    await action()
    await refresh()
    errorMessage.value = ''
    toastMessage.value = successMessage
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể cập nhật bài học.')
  }
}

function addLesson() {
  lessons.value.push({
    id: `TEMP-${Date.now()}`,
    title: '',
    description: '',
    duration: '',
    durationMinutes: null,
    content: '',
    video: null,
    thuTu: lessons.value.length + 1,
  })
}

async function saveLesson(lesson) {
  if (!lesson.title.trim()) {
    errorMessage.value = 'Nhập tên bài học trước khi lưu.'
    return
  }
  const action = lesson.id.startsWith('TEMP-')
    ? () => createProviderLesson(courseId, lesson, lesson.thuTu)
    : () => updateProviderLesson(courseId, lesson.id, lesson)
  await run(action, 'Đã lưu bài học trên Backend.')
}

async function removeLesson(lesson) {
  if (lesson.id.startsWith('TEMP-')) {
    course.value.lessons = lessons.value.filter((item) => item.id !== lesson.id)
    return
  }
  await run(() => deleteProviderLesson(courseId, lesson.id), 'Đã xóa bài học trên Backend.')
}

async function shiftLesson(lesson, direction) {
  const index = lessons.value.findIndex((item) => item.id === lesson.id)
  const other = lessons.value[index + direction]
  if (!other || lesson.id.startsWith('TEMP-') || other.id.startsWith('TEMP-')) return

  await run(async () => {
    const lessonOrder = lesson.thuTu || index + 1
    const otherOrder = other.thuTu || index + 2
    await updateProviderLesson(courseId, lesson.id, { ...lesson, thuTu: otherOrder })
    await updateProviderLesson(courseId, other.id, { ...other, thuTu: lessonOrder })
  }, 'Đã cập nhật thứ tự bài học.')
}

// --- GĐ7.2.1: Private MP4 Upload, Preview, Subtitles & M2 Quiz Authoring ---
const uploadProgress = ref({})
const previewByLesson = ref({})
const quizEditorLessonId = ref(null)
const quizDraft = ref({
  tieuDe: '',
  moTa: '',
  diemDatPhanTram: 80,
  cauHois: [],
})
const quizSaving = ref(false)

async function handleVideoFileSelected(lesson, event) {
  const file = event.target.files?.[0]
  if (!file || lesson.id.startsWith('TEMP-')) return
  uploadProgress.value = { ...uploadProgress.value, [lesson.id]: 1 }
  errorMessage.value = ''
  try {
    await uploadProviderLessonVideo(courseId, lesson.id, file, (pct) => {
      uploadProgress.value = { ...uploadProgress.value, [lesson.id]: pct }
    })
    await refresh()
    toastMessage.value = 'Đã tải lên và xác minh video MP4 thành công.'
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể tải video MP4 lên hệ thống.')
  } finally {
    const copy = { ...uploadProgress.value }
    delete copy[lesson.id]
    uploadProgress.value = copy
    event.target.value = ''
  }
}

async function toggleVideoPreview(lesson) {
  if (previewByLesson.value[lesson.id]) {
    const copy = { ...previewByLesson.value }
    delete copy[lesson.id]
    previewByLesson.value = copy
    return
  }
  try {
    const ticket = await fetchProviderVideoStreamTicket(courseId, lesson.id)
    previewByLesson.value = { ...previewByLesson.value, [lesson.id]: ticket }
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Bài học chưa có video nội bộ để xem trước.')
  }
}

async function handleSubtitleSelected(lesson, lang, event) {
  const file = event.target.files?.[0]
  if (!file || lesson.id.startsWith('TEMP-')) return
  try {
    await uploadProviderLessonSubtitle(courseId, lesson.id, lang, file)
    toastMessage.value = `Đã cập nhật phụ đề (${lang.toUpperCase()}) cho bài học.`
    if (previewByLesson.value[lesson.id]) {
      const ticket = await fetchProviderVideoStreamTicket(courseId, lesson.id)
      previewByLesson.value = { ...previewByLesson.value, [lesson.id]: ticket }
    }
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể tải phụ đề lên hệ thống.')
  } finally {
    event.target.value = ''
  }
}

async function openQuizEditor(lesson) {
  if (quizEditorLessonId.value === lesson.id) {
    quizEditorLessonId.value = null
    return
  }
  quizEditorLessonId.value = lesson.id
  try {
    const data = await fetchProviderLessonQuiz(courseId, lesson.id)
    if (data?.quiz) {
      quizDraft.value = {
        tieuDe: data.quiz.tieuDe,
        moTa: data.quiz.moTa || '',
        diemDatPhanTram: Number(data.quiz.diemDatPhanTram || 80),
        cauHois: (data.quiz.cauHois || []).map((q) => ({
          noiDungCauHoi: q.noiDungCauHoi,
          loaiCauHoi: q.loaiCauHoi || 'SINGLE_CHOICE',
          giaiThich: q.giaiThich || '',
          luaChons: (q.luaChons || []).map((o) => ({
            noiDung: o.noiDung,
            laDapAnDung: Boolean(o.laDapAnDung),
          })),
        })),
      }
    } else {
      quizDraft.value = {
        tieuDe: `Kiểm tra kiến thức: ${lesson.title || 'Bài học'}`,
        moTa: '',
        diemDatPhanTram: 80,
        cauHois: [
          {
            noiDungCauHoi: '',
            loaiCauHoi: 'SINGLE_CHOICE',
            giaiThich: '',
            luaChons: [
              { noiDung: '', laDapAnDung: true },
              { noiDung: '', laDapAnDung: false },
              { noiDung: '', laDapAnDung: false },
              { noiDung: '', laDapAnDung: false },
            ],
          },
        ],
      }
    }
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể tải bài kiểm tra của bài học.')
  }
}

function addQuizQuestion() {
  quizDraft.value.cauHois.push({
    noiDungCauHoi: '',
    loaiCauHoi: 'SINGLE_CHOICE',
    giaiThich: '',
    luaChons: [
      { noiDung: '', laDapAnDung: true },
      { noiDung: '', laDapAnDung: false },
      { noiDung: '', laDapAnDung: false },
      { noiDung: '', laDapAnDung: false },
    ],
  })
}

function setSingleCorrectOption(q, optIdx) {
  q.luaChons.forEach((o, i) => {
    o.laDapAnDung = i === optIdx
  })
}

async function saveLessonQuiz(lesson) {
  quizSaving.value = true
  errorMessage.value = ''
  try {
    await saveProviderLessonQuiz(courseId, lesson.id, quizDraft.value)
    toastMessage.value = 'Đã lưu bản nháp bài kiểm tra M2.'
  } catch (error) {
    errorMessage.value = providerErrorMessage(error, 'Không thể lưu bài kiểm tra.')
  } finally {
    quizSaving.value = false
  }
}
</script>

<template>
  <div v-if="loadError" class="rounded-2xl border border-slate-200 bg-white p-6">
    <h2 class="text-xl font-bold text-navy">Không thể mở quản lý bài học</h2>
    <p class="mt-2 text-sm text-muted">{{ loadError }}</p>
    <RouterLink :to="{ name: 'provider-courses' }" class="mt-4 inline-flex text-sm font-semibold text-primary hover:underline">Quay lại danh sách</RouterLink>
  </div>
  <div v-else-if="course" class="space-y-5">
    <section class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <p class="text-sm text-muted">Quản lý nội dung · {{ course.id }}</p>
        <h2 class="mt-1 text-2xl font-bold tracking-tight text-navy">Bài học</h2>
        <p class="mt-2 text-sm text-muted">{{ course.title }} · {{ lessons.length }} bài học</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <RouterLink :to="{ name: 'provider-course-detail', params: { id: course.id } }" class="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-semibold text-navy hover:bg-background"><ArrowLeft :size="15" aria-hidden="true" /> Chi tiết khóa học</RouterLink>
        <button type="button" class="inline-flex items-center gap-2 rounded-xl bg-primary px-3 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50" :disabled="!canEdit" @click="addLesson"><Plus :size="16" aria-hidden="true" /> Thêm bài học</button>
      </div>
    </section>

    <p v-if="!canEdit" class="rounded-xl border border-slate-200 bg-white p-4 text-sm leading-6 text-muted">Khóa học đang ở trạng thái {{ course.status }}. Bài học không thể thay đổi trong trạng thái này.</p>
    <p v-if="errorMessage" class="rounded-xl border border-primary/20 bg-primary/5 p-3 text-sm text-primary" role="alert">{{ errorMessage }}</p>

    <section v-if="lessons.length" class="space-y-4">
      <article v-for="(lesson, index) in lessons" :key="lesson.id" class="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <p class="text-sm font-bold text-navy">Bài học {{ index + 1 }}</p>
          <div class="flex gap-1">
            <button type="button" class="rounded-lg border border-slate-200 px-2 py-1 text-xs text-navy disabled:opacity-40" :disabled="!canEdit || index === 0 || lesson.id.startsWith('TEMP-')" aria-label="Chuyển bài học lên" @click="shiftLesson(lesson, -1)">↑</button>
            <button type="button" class="rounded-lg border border-slate-200 px-2 py-1 text-xs text-navy disabled:opacity-40" :disabled="!canEdit || index === lessons.length - 1 || lesson.id.startsWith('TEMP-')" aria-label="Chuyển bài học xuống" @click="shiftLesson(lesson, 1)">↓</button>
            <button type="button" class="rounded-lg border border-slate-200 p-1.5 text-muted disabled:opacity-40" :disabled="!canEdit" aria-label="Lưu bài học" @click="saveLesson(lesson)"><Save :size="14" aria-hidden="true" /></button>
            <button type="button" class="rounded-lg p-1.5 text-muted hover:text-primary disabled:opacity-40" :disabled="!canEdit" aria-label="Xóa bài học" @click="removeLesson(lesson)"><Trash2 :size="14" aria-hidden="true" /></button>
          </div>
        </div>
        <div class="mt-3 grid gap-3 md:grid-cols-2">
          <label class="text-xs font-semibold text-muted">Tên bài học
            <input v-model="lesson.title" :disabled="!canEdit" class="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal text-navy outline-none focus:border-primary disabled:bg-background">
          </label>
          <label class="text-xs font-semibold text-muted">Thời lượng (phút)
            <input v-model.number="lesson.durationMinutes" type="number" min="0" :disabled="!canEdit" class="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal text-navy outline-none focus:border-primary disabled:bg-background" placeholder="Ví dụ: 30">
          </label>
          <label class="text-xs font-semibold text-muted md:col-span-2">Nội dung văn bản
            <textarea v-model="lesson.content" :disabled="!canEdit" rows="4" class="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal leading-6 text-navy outline-none focus:border-primary disabled:bg-background"></textarea>
          </label>
        </div>
        <div v-if="!lesson.id.startsWith('TEMP-')" class="mt-4 space-y-3 border-t border-slate-100 pt-3">
          <div class="flex flex-wrap items-center gap-2">
            <label
              v-if="canEdit"
              class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 bg-background px-3 py-1.5 text-xs font-semibold text-navy hover:border-primary"
            >
              <Upload :size="13" aria-hidden="true" />
              <span>{{ uploadProgress[lesson.id] ? `Đang tải ${uploadProgress[lesson.id]}%` : 'Tải lên / Thay video MP4' }}</span>
              <input type="file" accept="video/mp4,.mp4" class="hidden" @change="handleVideoFileSelected(lesson, $event)">
            </label>

            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-navy hover:bg-background"
              @click="toggleVideoPreview(lesson)"
            >
              <Play :size="13" aria-hidden="true" />
              <span>{{ previewByLesson[lesson.id] ? 'Ẩn xem trước' : 'Xem trước video' }}</span>
            </button>

            <label
              v-if="canEdit"
              class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-navy hover:bg-background"
            >
              <Subtitles :size="13" aria-hidden="true" />
              <span>Phụ đề (.vtt/.srt)</span>
              <input type="file" accept=".vtt,.srt,text/vtt" class="hidden" @change="handleSubtitleSelected(lesson, 'vi', $event)">
            </label>

            <button
              type="button"
              class="inline-flex items-center gap-1.5 rounded-lg border border-teal/30 bg-teal/5 px-3 py-1.5 text-xs font-semibold text-teal-dark hover:bg-teal/10"
              @click="openQuizEditor(lesson)"
            >
              <HelpCircle :size="13" aria-hidden="true" />
              <span>{{ quizEditorLessonId === lesson.id ? 'Đóng bài kiểm tra' : 'Bài kiểm tra M2' }}</span>
            </button>

            <RouterLink :to="{ name: 'provider-videos', params: { id: course.id } }" class="ml-auto inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline">
              <FileVideo :size="14" aria-hidden="true" /> Tài liệu đính kèm
            </RouterLink>
          </div>

          <!-- Inline Video Preview -->
          <div v-if="previewByLesson[lesson.id]" class="overflow-hidden rounded-xl border border-slate-200 bg-black">
            <video
              :src="previewByLesson[lesson.id].streamUrl"
              controls
              crossorigin="anonymous"
              preload="metadata"
              class="aspect-video w-full"
            >
              <track
                v-for="s in previewByLesson[lesson.id].subtitles"
                :key="s.lang"
                kind="subtitles"
                :src="s.url"
                :srclang="s.lang"
                :label="s.label"
              >
            </video>
          </div>

          <!-- Inline M2 Quiz Authoring Panel -->
          <div v-if="quizEditorLessonId === lesson.id" class="space-y-3 rounded-xl border border-slate-200 bg-background/60 p-4">
            <div class="grid gap-3 md:grid-cols-3">
              <label class="text-xs font-semibold text-muted md:col-span-2">Tiêu đề bài kiểm tra
                <input v-model="quizDraft.tieuDe" :disabled="!canEdit" class="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-navy">
              </label>
              <label class="text-xs font-semibold text-muted">Điểm đạt (%)
                <input v-model.number="quizDraft.diemDatPhanTram" type="number" min="1" max="100" :disabled="!canEdit" class="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-navy">
              </label>
            </div>

            <div v-for="(q, qi) in quizDraft.cauHois" :key="qi" class="space-y-2 rounded-lg border border-slate-200 bg-white p-3">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-bold text-navy">Câu {{ qi + 1 }}</span>
                <button v-if="canEdit && quizDraft.cauHois.length > 1" type="button" class="text-xs text-rose-600 hover:underline" @click="quizDraft.cauHois.splice(qi, 1)">Xóa câu</button>
              </div>
              <input v-model="q.noiDungCauHoi" :disabled="!canEdit" placeholder="Nhập nội dung câu hỏi bám sát video..." class="w-full rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-navy">
              <div class="grid gap-2 sm:grid-cols-2">
                <div v-for="(opt, oi) in q.luaChons" :key="oi" class="flex items-center gap-2">
                  <input type="radio" :name="`prov-q-${lesson.id}-${qi}`" :checked="opt.laDapAnDung" :disabled="!canEdit" @change="setSingleCorrectOption(q, oi)">
                  <input v-model="opt.noiDung" :disabled="!canEdit" :placeholder="`Lựa chọn ${oi + 1}`" class="flex-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-navy">
                </div>
              </div>
              <input v-model="q.giaiThich" :disabled="!canEdit" placeholder="Giải thích đáp án (tùy chọn)..." class="w-full rounded-lg border border-slate-200 px-3 py-1 text-xs text-slate-600">
            </div>

            <div v-if="canEdit" class="flex flex-wrap items-center justify-between gap-2">
              <button type="button" class="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-navy hover:bg-background" @click="addQuizQuestion">
                <Plus :size="13" aria-hidden="true" /> Thêm câu hỏi
              </button>
              <button type="button" class="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3.5 py-1.5 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50" :disabled="quizSaving" @click="saveLessonQuiz(lesson)">
                <CheckCircle2 :size="13" aria-hidden="true" /> {{ quizSaving ? 'Đang lưu...' : 'Lưu bản nháp bài kiểm tra' }}
              </button>
            </div>
          </div>
        </div>
      </article>
    </section>
    <p v-else class="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-muted">Khóa học chưa có bài học.</p>
    <ProviderCourseToolsManager :course-id="courseId" :lessons="course?.lessons || []" />
    <ToastMessage :message="toastMessage" @close="toastMessage = ''" />
  </div>
</template>
