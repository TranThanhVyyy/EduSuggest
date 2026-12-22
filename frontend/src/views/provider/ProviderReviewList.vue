<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import EmptyState from '@/components/reviewer/EmptyState.vue'
import PaginationControls from '@/components/reviewer/PaginationControls.vue'
import SearchInput from '@/components/reviewer/SearchInput.vue'
import { formatDateTimeVi } from '@/service/adminPhase3ApiService'
import {
  PROVIDER_STATUS,
  PROVIDER_STATUS_LABELS,
  loadProviderCourses,
  loadProviderMaterials,
  loadProviderReviews,
  mapProviderReview,
  providerErrorMessage,
} from '@/service/providerApiService'

const route = useRoute()
const pageSize = 8
const query = ref('')
const statusFilter = ref('')
const currentPage = ref(1)
const records = ref([])
const isLoading = ref(true)
const loadError = ref('')
const isHistory = computed(() => route.name === 'provider-review-history')

async function refreshRecords() {
  isLoading.value = true
  loadError.value = ''
  try {
    const [courses, materials] = await Promise.all([
      loadProviderCourses(),
      loadProviderMaterials().catch(() => []),
    ])
    if (!isHistory.value) {
      const submittedCourses = courses
        .filter((course) => course.status !== 'Draft')
        .map((course) => ({
          ...course,
          recordType: 'course',
          recordKey: `course-${course.id}`,
        }))
      const submittedMaterials = materials
        .filter((mat) => mat.reviewStatus !== 'Draft' && mat.reviewStatus !== 'DRAFT')
        .map((mat) => ({
          id: mat.id,
          recordKey: `material-${mat.id}`,
          recordType: 'material',
          title: mat.title,
          category: mat.documentType || 'Tài liệu',
          submittedAt: mat.updatedAt || mat.createdAt,
          reviewerName: '',
          status: mat.reviewStatus,
          reviewFeedback: mat.rejectionReason || '',
        }))
      records.value = [...submittedCourses, ...submittedMaterials].sort(
        (a, b) => new Date(b.submittedAt || b.updatedAt || 0) - new Date(a.submittedAt || a.updatedAt || 0),
      )
    } else {
      const histories = await Promise.all(courses.map(async (course) => {
        const reviews = await loadProviderReviews(course.id)
        return reviews.map(mapProviderReview).map((review) => ({
          id: String(review.maDanhGia),
          recordKey: `review-${review.maDanhGia}`,
          recordType: 'course',
          courseId: course.id,
          title: course.title,
          category: course.category,
          reviewerName: course.reviewerName || '',
          status: review.status,
          action: review.action,
          createdAt: review.createdAt,
          feedback: review.feedback,
        }))
      }))
      records.value = histories.flat().sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
    }
  } catch (error) {
    loadError.value = providerErrorMessage(error, 'Không thể tải dữ liệu kiểm duyệt từ Backend.')
  } finally {
    isLoading.value = false
  }
}

refreshRecords()
const filteredRecords = computed(() => {
  const search = query.value.trim().toLocaleLowerCase('vi')
  return records.value.filter((record) => {
    const text = `${record.id} ${record.title} ${record.category} ${record.reviewerName} ${record.reviewFeedback || record.feedback || ''} ${record.action || ''}`.toLocaleLowerCase('vi')
    return (!search || text.includes(search)) && (!statusFilter.value || record.status === statusFilter.value)
  })
})
const totalPages = computed(() => Math.max(1, Math.ceil(filteredRecords.value.length / pageSize)))
const visibleRecords = computed(() =>
  filteredRecords.value.slice((currentPage.value - 1) * pageSize, currentPage.value * pageSize),
)

watch([query, statusFilter, isHistory], () => { currentPage.value = 1 })
watch(isHistory, refreshRecords)
watch(totalPages, (pages) => { if (currentPage.value > pages) currentPage.value = pages })

const reviewStatusOptions = computed(() => {
  const excluded = new Set([PROVIDER_STATUS.draft])
  if (isHistory.value) excluded.add(PROVIDER_STATUS.pending)
  return Object.entries(PROVIDER_STATUS_LABELS)
    .filter(([status]) => !excluded.has(status))
    .map(([status, label]) => ({ status, label }))
})

function formatDate(value) {
  return formatDateTimeVi(value)
}
</script>

<template>
  <div class="space-y-5">
    <section>
      <p class="text-sm text-muted">Kiểm duyệt</p>
      <h2 class="mt-1 text-2xl font-bold tracking-tight text-navy">{{ isHistory ? 'Lịch sử kiểm duyệt' : 'Theo dõi kiểm duyệt' }}</h2>
      <p class="mt-2 text-sm leading-6 text-muted">{{ isHistory ? 'Danh sách các khóa học đã gửi và lịch sử xử lý.' : 'Theo dõi trạng thái, thời gian gửi, chuyên gia phụ trách và phản hồi.' }}</p>
    </section>

    <section class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div class="grid gap-3 border-b border-slate-200 p-4 md:grid-cols-[minmax(240px,1fr)_230px]">
        <SearchInput v-model="query" label="Tìm khóa học kiểm duyệt" placeholder="Tên khóa học, mã, danh mục, chuyên gia..." />
        <label class="sr-only" for="provider-review-status">Lọc trạng thái kiểm duyệt</label>
        <select id="provider-review-status" v-model="statusFilter" class="min-w-0 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-navy outline-none focus:border-primary focus:ring-2 focus:ring-primary/15">
          <option value="">Tất cả trạng thái</option>
          <option v-for="opt in reviewStatusOptions" :key="opt.status" :value="opt.status">{{ opt.label }}</option>
        </select>
      </div>
      <p v-if="isLoading" class="p-5 text-sm text-muted" role="status">Đang tải dữ liệu kiểm duyệt…</p>
      <p v-else-if="loadError" class="m-4 rounded-xl border border-primary/20 bg-primary/5 p-4 text-sm text-primary" role="alert">{{ loadError }} <button type="button" class="ml-2 font-semibold underline" @click="refreshRecords">Thử lại</button></p>
      <div v-else-if="visibleRecords.length" class="overflow-x-auto">
        <table class="w-full min-w-[900px] text-left text-sm">
          <thead class="bg-background text-xs uppercase tracking-wide text-muted">
            <tr>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Nội dung</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Ngày cập nhật</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Chuyên gia phụ trách</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Trạng thái</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Phản hồi</th>
              <th scope="col" class="whitespace-nowrap px-4 py-3 font-semibold">Chi tiết</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="record in visibleRecords" :key="record.recordKey || record.id" class="align-middle hover:bg-background/70">
              <th scope="row" class="max-w-72 px-4 py-4 font-normal">
                <span
                  class="mb-1 inline-flex rounded px-1.5 py-0.5 text-[10px] font-bold uppercase"
                  :class="record.recordType === 'material' ? 'bg-teal/10 text-teal-dark' : 'bg-navy/10 text-navy'"
                >
                  {{ record.recordType === 'material' ? 'Tài liệu' : 'Khóa học' }}
                </span>
                <RouterLink
                  v-if="record.recordType !== 'material'"
                  :to="{ name: 'provider-review-detail', params: { id: isHistory ? record.courseId : record.id } }"
                  class="block font-semibold text-navy hover:text-teal hover:underline"
                >
                  {{ record.title || 'Khóa học chưa đặt tên' }}
                </RouterLink>
                <RouterLink
                  v-else
                  :to="{ name: 'provider-materials-manage' }"
                  class="block font-semibold text-navy hover:text-teal hover:underline"
                >
                  {{ record.title || 'Tài liệu chưa đặt tên' }}
                </RouterLink>
                <span class="mt-0.5 block text-xs font-normal text-muted">{{ isHistory ? record.action : record.category || 'Chưa có danh mục' }}</span>
              </th>
              <td class="whitespace-nowrap px-4 py-4 text-muted">{{ formatDate(isHistory ? record.createdAt : (record.submittedAt || record.updatedAt)) }}</td>
              <td class="px-4 py-4 text-muted">{{ record.reviewerName || (!isHistory && record.status === PROVIDER_STATUS.pending ? 'Đang phân công' : 'Chưa ghi nhận') }}</td>
              <td class="whitespace-nowrap px-4 py-4"><span class="inline-flex rounded-full bg-background px-2.5 py-1 text-xs font-semibold text-navy">{{ PROVIDER_STATUS_LABELS[record.status] || 'Chưa xác định' }}</span></td>
              <td class="max-w-60 px-4 py-4 text-muted">{{ isHistory ? (record.feedback || 'Chưa có phản hồi.') : (record.reviewFeedback || 'Chưa có nhận xét.') }}</td>
              <td class="whitespace-nowrap px-4 py-4">
                <RouterLink
                  v-if="record.recordType !== 'material'"
                  :to="{ name: 'provider-review-detail', params: { id: isHistory ? record.courseId : record.id } }"
                  class="text-xs font-semibold text-teal hover:underline"
                >
                  {{ isHistory ? 'Xem mốc' : 'Xem tiến trình' }}
                </RouterLink>
                <RouterLink
                  v-else
                  :to="{ name: 'provider-materials-manage' }"
                  class="text-xs font-semibold text-teal hover:underline"
                >
                  Quản lý tài liệu
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <EmptyState v-else :title="isHistory ? 'Chưa có lịch sử kiểm duyệt' : 'Chưa có khóa học gửi kiểm duyệt'" description="Khóa học chỉ xuất hiện sau khi được gửi. Không có phản hồi nào được tạo giả." />
      <PaginationControls v-if="filteredRecords.length" v-model="currentPage" :total-pages="totalPages" :total-items="filteredRecords.length" />
    </section>
  </div>
</template>
