<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  ArrowLeft,
  BookOpen,
  Check,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  ExternalLink,
  FileText,
  ListOrdered,
  Maximize2,
  Minimize2,
  PanelRightClose,
  PanelRightOpen,
  PlayCircle,
  RefreshCw,
  Sparkles,
  Video,
  X,
} from 'lucide-vue-next'
import { useRoute } from 'vue-router'
import CourseToolsPanel from '@/components/shared/CourseToolsPanel.vue'
import MaterialCard from '@/components/user/MaterialCard.vue'
import UiAlert from '@/components/ui/UiAlert.vue'
import UiEmptyState from '@/components/ui/UiEmptyState.vue'
import UiSkeleton from '@/components/ui/UiSkeleton.vue'
import {
  completeLearningLesson,
  fetchLearnerVideoStreamTicket,
  fetchLearningCourse,
  fetchLearningProgress,
  fetchLessonQuiz,
  fetchRecommendedMaterialsWithMeta,
  flushLearningLessonProgressKeepalive,
  submitLessonQuiz,
  updateLearningLessonProgress,
} from '@/service/userApiService'
import { openMaterialFile } from '@/service/materialFileService'

const route = useRoute()
const course = ref(null)
const progress = ref(null)
const loading = ref(false)
const error = ref('')
const actionError = ref('')
const savingLesson = ref(null)
const openingMaterialId = ref('')

const activeLessonIndex = ref(0)
const activeTab = ref('content') // 'content' | 'materials'
const sidebarOpen = ref(true)
const theaterMode = ref(false)
const mobileDrawerOpen = ref(false)

const lessonMaterials = ref([])
const lessonMaterialsLoading = ref(false)
const lessonMaterialsError = ref('')
const lessonMaterialsForbidden = ref(false)

let sequence = 0
let materialsSequence = 0
let ytPlayer = null
let ytPollTimer = null
let lastSavedAtMs = 0
let lastSavedSeconds = -1

const ytHostRef = ref(null)
const html5VideoRef = ref(null)
const currentPlaybackSeconds = ref(0)
const detectedDurationSeconds = ref(0)
const isSavingProgress = ref(false)

function formatTimeMMSS(totalSeconds) {
  if (totalSeconds === null || totalSeconds === undefined || Number.isNaN(Number(totalSeconds))) return '00:00'
  const sec = Math.max(0, Math.floor(Number(totalSeconds)))
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  const s = sec % 60
  if (h > 0) {
    return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function lessonStatusLabel(lesson) {
  if (!lesson) return ''
  if (lesson.completed || lesson.learningStatus === 'COMPLETED') return 'Đã hoàn thành'
  if (lesson.learningStatus === 'PENDING_QUIZ') return 'Chờ kiểm tra'
  if (lesson.learningStatus === 'IN_PROGRESS') return 'Đang học'
  return 'Chưa học'
}

const activeLesson = computed(() => {
  if (!course.value?.lessons?.length) return null
  return course.value.lessons[activeLessonIndex.value] || course.value.lessons[0]
})

const hasNextLesson = computed(() => {
  if (!course.value?.lessons?.length) return false
  return activeLessonIndex.value < course.value.lessons.length - 1
})

const hasPrevLesson = computed(() => activeLessonIndex.value > 0)

const showDesktopSidebar = computed(() => sidebarOpen.value && !theaterMode.value)

const directLessonMaterials = computed(() => activeLesson.value?.materials || [])

const internalVideoStreamUrl = ref('')
const internalVideoSubtitles = ref([])
const activeSubtitleLang = ref('')
const internalVideoLoading = ref(false)
const internalVideoError = ref('')
const playbackRate = ref(1)
let ticketRefreshTimer = null
let ticketRecoveryAttempted = false
const quizState = ref({ hasQuiz: false, yeuCauKiemTra: false, passed: false, quiz: null, attempts: [] })
const quizLoading = ref(false)
const quizSubmitting = ref(false)
const quizError = ref('')
const quizSelections = ref({})
const quizLastResult = ref(null)

const hasAnyVideo = computed(() => Boolean(activeLesson.value?.hasInternalVideo || safeVideoUrl.value))

function setVideoPlaybackRate(rate) {
  playbackRate.value = rate
  if (html5VideoRef.value) {
    html5VideoRef.value.playbackRate = rate
  }
}

function clearTicketRefreshTimer() {
  if (ticketRefreshTimer) {
    clearTimeout(ticketRefreshTimer)
    ticketRefreshTimer = null
  }
}

function applySubtitleTrackSelection(lang) {
  activeSubtitleLang.value = lang
  const video = html5VideoRef.value
  if (!video?.textTracks) return
  for (let i = 0; i < video.textTracks.length; i += 1) {
    const track = video.textTracks[i]
    track.mode = lang && track.language === lang ? 'showing' : 'hidden'
  }
}

async function loadInternalVideoTicket(courseId, lessonId, { preservePosition = false } = {}) {
  clearTicketRefreshTimer()
  if (!preservePosition) {
    internalVideoStreamUrl.value = ''
    internalVideoSubtitles.value = []
    activeSubtitleLang.value = ''
    ticketRecoveryAttempted = false
  }
  internalVideoError.value = ''
  if (!activeLesson.value?.hasInternalVideo || !courseId || !lessonId) return
  if (!preservePosition) internalVideoLoading.value = true
  const savedPos = preservePosition
    ? Math.floor(Number(html5VideoRef.value?.currentTime || currentPlaybackSeconds.value || 0))
    : 0
  const wasPlaying = preservePosition && html5VideoRef.value ? !html5VideoRef.value.paused : false
  try {
    const ticket = await fetchLearnerVideoStreamTicket(courseId, lessonId)
    if (String(activeLesson.value?.id) !== String(lessonId)) return
    internalVideoStreamUrl.value = ticket.streamUrl
    internalVideoSubtitles.value = ticket.subtitles || []
    if (!preservePosition && internalVideoSubtitles.value.length > 0) {
      const vi = internalVideoSubtitles.value.find((s) => s.lang === 'vi')
      activeSubtitleLang.value = vi ? 'vi' : internalVideoSubtitles.value[0].lang
    }
    if (ticket.videoDurationSeconds) {
      activeLesson.value.videoDurationSeconds = ticket.videoDurationSeconds
    }
    if (ticket.attribution) {
      activeLesson.value.videoAttribution = ticket.attribution
    }
    if (preservePosition && savedPos > 0) {
      await nextTick()
      if (html5VideoRef.value) {
        html5VideoRef.value.currentTime = savedPos
        html5VideoRef.value.playbackRate = playbackRate.value
        if (wasPlaying) html5VideoRef.value.play?.().catch(() => {})
      }
    }
    // Proactively refresh short-lived stream ticket 60s before expiry without losing position
    const msUntilRefresh = Math.max(30_000, ((Number(ticket.expiresAt || 0) - 60) * 1000) - Date.now())
    if (Number.isFinite(msUntilRefresh) && msUntilRefresh < 3_600_000) {
      ticketRefreshTimer = setTimeout(() => {
        if (String(activeLesson.value?.id) === String(lessonId)) {
          loadInternalVideoTicket(courseId, lessonId, { preservePosition: true })
        }
      }, msUntilRefresh)
    }
  } catch (cause) {
    internalVideoError.value = cause.response?.data?.detail || 'Không thể tải luồng phát video bài giảng.'
  } finally {
    internalVideoLoading.value = false
  }
}

async function handleHtml5VideoError() {
  if (!activeLesson.value?.hasInternalVideo || ticketRecoveryAttempted) return
  ticketRecoveryAttempted = true
  await loadInternalVideoTicket(String(route.params.courseId || ''), activeLesson.value.id, { preservePosition: true })
}

async function loadActiveLessonQuiz(courseId, lessonId) {
  quizError.value = ''
  quizLastResult.value = null
  quizSelections.value = {}
  if (!courseId || !lessonId) {
    quizState.value = { hasQuiz: false, yeuCauKiemTra: false, passed: false, quiz: null, attempts: [] }
    return
  }
  quizLoading.value = true
  try {
    const data = await fetchLessonQuiz(courseId, lessonId)
    if (String(activeLesson.value?.id) !== String(lessonId)) return
    quizState.value = data
  } catch {
    quizState.value = { hasQuiz: false, yeuCauKiemTra: false, passed: false, quiz: null, attempts: [] }
  } finally {
    quizLoading.value = false
  }
}

function toggleQuizOption(question, optionId) {
  const qid = question.maCauHoi
  if (question.loaiCauHoi === 'MULTI_CHOICE') {
    const current = Array.isArray(quizSelections.value[qid]) ? [...quizSelections.value[qid]] : []
    const idx = current.indexOf(optionId)
    if (idx >= 0) current.splice(idx, 1)
    else current.push(optionId)
    quizSelections.value = { ...quizSelections.value, [qid]: current }
  } else {
    quizSelections.value = { ...quizSelections.value, [qid]: [optionId] }
  }
}

function resetQuizAttempt() {
  quizLastResult.value = null
  quizSelections.value = {}
  quizError.value = ''
}

async function handleQuizSubmit() {
  const lesson = activeLesson.value
  const quiz = quizState.value?.quiz
  const courseId = String(route.params.courseId || '')
  if (!lesson || !quiz || !courseId) return
  quizSubmitting.value = true
  quizError.value = ''
  try {
    const answers = (quiz.cauHois || []).map((q) => ({
      maCauHoi: q.maCauHoi,
      danhSachMaLuaChon: quizSelections.value[q.maCauHoi] || [],
    }))
    const res = await submitLessonQuiz(courseId, lesson.id, answers)
    quizLastResult.value = res
    if (res.datYeuCau) {
      quizState.value.passed = true
    }
    if (res.baiHocHoanThanh) {
      lesson.completed = true
      lesson.learningStatus = 'COMPLETED'
    }
    if (progress.value) {
      progress.value.totalLessons = res.tongBaiHocKhoaHoc
      progress.value.completedLessons = res.soBaiHocHoanThanh
      progress.value.percentage = res.tienDoKhoaHoc
    }
    await loadActiveLessonQuiz(courseId, lesson.id)
    quizLastResult.value = res
  } catch (cause) {
    quizError.value = cause.response?.data?.detail || 'Không thể chấm bài kiểm tra. Vui lòng thử lại.'
  } finally {
    quizSubmitting.value = false
  }
}

// Strict allowlist for safe external video URLs and YouTube privacy-enhanced embeds (anti-XSS)
const safeVideoUrl = computed(() => {
  const raw = String(activeLesson.value?.videoUrl || '').trim()
  if (!/^https?:\/\//i.test(raw)) return ''
  return raw
})

const safeYoutubeVideoId = computed(() => {
  const raw = safeVideoUrl.value
  if (!raw) return ''
  try {
    const u = new URL(raw)
    const host = u.hostname.replace(/^www\./i, '').toLowerCase()
    let videoId = ''
    if (host === 'youtu.be') {
      videoId = u.pathname.replace(/^\//, '').split('/')[0]
    } else if (host === 'youtube.com' || host === 'm.youtube.com' || host === 'youtube-nocookie.com') {
      if (u.pathname === '/watch') {
        videoId = u.searchParams.get('v') || ''
      } else if (u.pathname.startsWith('/embed/')) {
        videoId = u.pathname.split('/embed/')[1]?.split('/')[0] || ''
      }
    }
    if (/^[A-Za-z0-9_-]{11}$/.test(videoId)) return videoId
  } catch {
    return ''
  }
  return ''
})

const isDirectHtml5Video = computed(() => {
  const raw = safeVideoUrl.value
  if (!raw || safeYoutubeVideoId.value) return false
  return /\.(mp4|webm|ogg)(\?.*)?$/i.test(raw)
})

const safeYoutubeEmbedUrl = computed(() => {
  return safeYoutubeVideoId.value
    ? `https://www.youtube-nocookie.com/embed/${safeYoutubeVideoId.value}?rel=0&enablejsapi=1`
    : ''
})

const activeVideoDuration = computed(() => {
  const fromLesson = activeLesson.value?.videoDurationSeconds
  if (fromLesson && fromLesson > 0) return fromLesson
  if (detectedDurationSeconds.value > 0) return detectedDurationSeconds.value
  return null
})

function loadYouTubeApi() {
  if (window.YT?.Player) return Promise.resolve(window.YT)
  if (window.__edusuggestYtApiPromise) return window.__edusuggestYtApiPromise
  window.__edusuggestYtApiPromise = new Promise((resolve) => {
    const prev = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => {
      if (typeof prev === 'function') prev()
      resolve(window.YT)
    }
    const script = document.createElement('script')
    script.src = 'https://www.youtube.com/iframe_api'
    script.async = true
    document.head.appendChild(script)
  })
  return window.__edusuggestYtApiPromise
}

function stopYoutubePolling() {
  if (ytPollTimer) {
    clearInterval(ytPollTimer)
    ytPollTimer = null
  }
}

function destroyYoutubePlayer() {
  stopYoutubePolling()
  if (ytPlayer) {
    try {
      ytPlayer.destroy()
    } catch {
      // ignore destroy errors
    }
    ytPlayer = null
  }
}

async function persistVideoProgress({ positionSeconds, durationSeconds = null, ended = false, force = false, keepalive = false } = {}) {
  const lesson = activeLesson.value
  const courseId = String(route.params.courseId || '')
  if (!lesson || !courseId) return
  const pos = Math.max(0, Math.floor(Number(positionSeconds) || 0))
  const nowMs = Date.now()
  if (!force && !ended && Math.abs(pos - lastSavedSeconds) < 3 && nowMs - lastSavedAtMs < 11000) {
    return
  }
  lastSavedAtMs = nowMs
  lastSavedSeconds = pos
  const dur = durationSeconds && durationSeconds > 0 ? Math.floor(durationSeconds) : (activeVideoDuration.value || null)

  if (keepalive) {
    flushLearningLessonProgressKeepalive(courseId, lesson.id, {
      lastPositionSeconds: pos,
      videoDurationSeconds: dur,
      clientTimestampMs: nowMs,
      ended,
    })
    return
  }

  isSavingProgress.value = true
  try {
    const res = await updateLearningLessonProgress(courseId, lesson.id, {
      lastPositionSeconds: pos,
      videoDurationSeconds: dur,
      clientTimestampMs: nowMs,
      ended,
    })
    if (res.videoDurationSeconds) lesson.videoDurationSeconds = res.videoDurationSeconds
    lesson.lastWatchSeconds = res.lastWatchSeconds
    lesson.furthestWatchSeconds = res.furthestWatchSeconds
    lesson.videoPercentage = res.videoPercentage
    lesson.completed = res.completed
    lesson.learningStatus = res.learningStatus
    if (progress.value) {
      progress.value.totalLessons = res.totalLessons
      progress.value.completedLessons = res.completedLessons
      progress.value.percentage = res.percentage
    }
  } catch {
    // Keep silent on background periodic sync so playback is never interrupted
  } finally {
    isSavingProgress.value = false
  }
}

async function initYoutubePlayer() {
  destroyYoutubePlayer()
  const videoId = safeYoutubeVideoId.value
  const lesson = activeLesson.value
  if (!videoId || !lesson) return
  await nextTick()
  if (!ytHostRef.value) return
  const YT = await loadYouTubeApi()
  if (!ytHostRef.value || safeYoutubeVideoId.value !== videoId) return

  const startSec = lesson.lastWatchSeconds && lesson.lastWatchSeconds > 0 ? Math.floor(lesson.lastWatchSeconds) : 0
  currentPlaybackSeconds.value = startSec
  detectedDurationSeconds.value = lesson.videoDurationSeconds || 0
  lastSavedSeconds = startSec
  lastSavedAtMs = 0

  ytPlayer = new YT.Player(ytHostRef.value, {
    host: 'https://www.youtube-nocookie.com',
    videoId,
    playerVars: {
      rel: 0,
      modestbranding: 1,
      start: startSec,
      origin: window.location.origin,
    },
    events: {
      onReady: (event) => {
        const dur = Math.floor(Number(event.target.getDuration?.() || 0))
        if (dur > 0) detectedDurationSeconds.value = dur
      },
      onStateChange: (event) => {
        const state = event.data
        const cur = Math.floor(Number(event.target.getCurrentTime?.() || 0))
        const dur = Math.floor(Number(event.target.getDuration?.() || 0))
        if (dur > 0) detectedDurationSeconds.value = dur
        currentPlaybackSeconds.value = cur

        if (state === YT.PlayerState.PLAYING) {
          stopYoutubePolling()
          ytPollTimer = setInterval(() => {
            if (!ytPlayer?.getCurrentTime) return
            const t = Math.floor(Number(ytPlayer.getCurrentTime() || 0))
            const d = Math.floor(Number(ytPlayer.getDuration?.() || 0))
            if (d > 0) detectedDurationSeconds.value = d
            currentPlaybackSeconds.value = t
            persistVideoProgress({ positionSeconds: t, durationSeconds: d })
          }, 12000)
        } else if (state === YT.PlayerState.PAUSED) {
          stopYoutubePolling()
          persistVideoProgress({ positionSeconds: cur, durationSeconds: dur, force: true })
        } else if (state === YT.PlayerState.ENDED) {
          stopYoutubePolling()
          persistVideoProgress({ positionSeconds: dur || cur, durationSeconds: dur, ended: true, force: true })
        }
      },
    },
  })
}

function handleHtml5Loaded(event) {
  const el = event.target
  const dur = Math.floor(Number(el.duration || 0))
  if (dur > 0) detectedDurationSeconds.value = dur
  const resumeAt = activeLesson.value?.lastWatchSeconds
  if (resumeAt && resumeAt > 0 && (!dur || resumeAt < dur - 2)) {
    el.currentTime = resumeAt
    currentPlaybackSeconds.value = resumeAt
  }
}

function handleHtml5TimeUpdate(event) {
  const el = event.target
  const cur = Math.floor(Number(el.currentTime || 0))
  const dur = Math.floor(Number(el.duration || 0))
  currentPlaybackSeconds.value = cur
  if (dur > 0) detectedDurationSeconds.value = dur
  persistVideoProgress({ positionSeconds: cur, durationSeconds: dur })
}

function handleHtml5PauseOrSeek(event) {
  const el = event.target
  const cur = Math.floor(Number(el.currentTime || 0))
  const dur = Math.floor(Number(el.duration || 0))
  currentPlaybackSeconds.value = cur
  persistVideoProgress({ positionSeconds: cur, durationSeconds: dur, force: true })
}

function handleHtml5Ended(event) {
  const el = event.target
  const dur = Math.floor(Number(el.duration || 0))
  currentPlaybackSeconds.value = dur
  persistVideoProgress({ positionSeconds: dur, durationSeconds: dur, ended: true, force: true })
}

function flushActiveVideoOnLeave() {
  if (!activeLesson.value || !hasAnyVideo.value) return
  let pos = currentPlaybackSeconds.value
  let dur = activeVideoDuration.value
  if (ytPlayer?.getCurrentTime) {
    try {
      pos = Math.floor(Number(ytPlayer.getCurrentTime() || pos))
      dur = Math.floor(Number(ytPlayer.getDuration?.() || dur || 0)) || dur
    } catch {
      // ignore
    }
  } else if (html5VideoRef.value) {
    pos = Math.floor(Number(html5VideoRef.value.currentTime || pos))
    dur = Math.floor(Number(html5VideoRef.value.duration || dur || 0)) || dur
  }
  if (pos > 0) {
    persistVideoProgress({ positionSeconds: pos, durationSeconds: dur, force: true, keepalive: true })
  }
}

function handleVisibilityChange() {
  if (document.visibilityState === 'hidden') {
    flushActiveVideoOnLeave()
  }
}

onMounted(() => {
  document.addEventListener('visibilitychange', handleVisibilityChange)
  window.addEventListener('pagehide', flushActiveVideoOnLeave)
})

onBeforeUnmount(() => {
  flushActiveVideoOnLeave()
  destroyYoutubePlayer()
  document.removeEventListener('visibilitychange', handleVisibilityChange)
  window.removeEventListener('pagehide', flushActiveVideoOnLeave)
})

const totalMaterialBadgeCount = computed(() => {
  const directIds = new Set(directLessonMaterials.value.map((m) => String(m.id)))
  const extraCount = lessonMaterials.value.filter((m) => !directIds.has(String(m.id))).length
  return directIds.size + extraCount
})

function toggleTheaterMode() {
  theaterMode.value = !theaterMode.value
  if (!theaterMode.value) {
    sidebarOpen.value = true
  }
}

function toggleDesktopSidebar() {
  if (theaterMode.value) {
    theaterMode.value = false
    sidebarOpen.value = true
    return
  }
  sidebarOpen.value = !sidebarOpen.value
}

async function openLessonMaterial(material) {
  openingMaterialId.value = String(material.id)
  actionError.value = ''
  try {
    await openMaterialFile({ id: material.id, fileUrl: material.url, title: material.title })
  } catch (cause) {
    actionError.value = cause.response?.data?.detail || 'Không thể mở tệp tài liệu. Vui lòng kiểm tra lại quyền đăng ký khóa học.'
  } finally {
    openingMaterialId.value = ''
  }
}

async function loadLessonRecommendedMaterials(courseId, lessonId) {
  const reqId = ++materialsSequence
  lessonMaterialsLoading.value = true
  lessonMaterialsError.value = ''
  lessonMaterialsForbidden.value = false
  lessonMaterials.value = []

  if (!courseId || !lessonId) {
    lessonMaterialsLoading.value = false
    return
  }

  try {
    const result = await fetchRecommendedMaterialsWithMeta(courseId, {
      lessonId,
      limit: 6,
    })
    if (reqId !== materialsSequence) return
    lessonMaterials.value = result.items || []
  } catch (cause) {
    if (reqId !== materialsSequence) return
    if (cause.response?.status === 403) {
      lessonMaterialsForbidden.value = true
      lessonMaterialsError.value = cause.response?.data?.detail || 'Bạn không có quyền truy cập tài liệu gợi ý của khóa học này.'
    } else {
      lessonMaterialsError.value = cause.response?.data?.detail || 'Không thể tải tài liệu gợi ý cho bài học.'
    }
  } finally {
    if (reqId === materialsSequence) {
      lessonMaterialsLoading.value = false
    }
  }
}

async function loadCourse(courseId) {
  const current = ++sequence
  loading.value = true
  error.value = ''
  actionError.value = ''
  course.value = null
  savingLesson.value = null
  activeLessonIndex.value = 0
  activeTab.value = 'content'

  try {
    const [learning, currentProgress] = await Promise.all([
      fetchLearningCourse(courseId),
      fetchLearningProgress(courseId),
    ])
    if (current !== sequence) return
    course.value = learning
    progress.value = currentProgress

    if (learning.lessons?.length) {
      const firstIncompleteIdx = learning.lessons.findIndex((l) => !l.completed)
      if (firstIncompleteIdx >= 0) {
        activeLessonIndex.value = firstIncompleteIdx
      }
    }
  } catch (cause) {
    if (current === sequence) {
      error.value = cause.response?.data?.detail || 'Không thể tải nội dung học tập. Hãy thử lại.'
    }
  } finally {
    if (current === sequence) {
      loading.value = false
    }
  }
}

async function completeLesson(lesson) {
  if (!lesson || lesson.completed || savingLesson.value) return
  const current = sequence
  const courseId = String(route.params.courseId)
  savingLesson.value = lesson.id
  actionError.value = ''

  try {
    const updatedProgress = await completeLearningLesson(courseId, lesson.id)
    if (current !== sequence) return
    progress.value = updatedProgress
    lesson.completed = true

    if (hasNextLesson.value) {
      activeLessonIndex.value++
    }
  } catch (cause) {
    if (current === sequence) {
      actionError.value = cause.response?.data?.detail || 'Không thể lưu tiến độ bài học. Vui lòng thử lại.'
    }
  } finally {
    if (current === sequence) {
      savingLesson.value = null
    }
  }
}

function selectLesson(index) {
  flushActiveVideoOnLeave()
  activeLessonIndex.value = index
  mobileDrawerOpen.value = false
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function goToNext() {
  if (hasNextLesson.value) {
    selectLesson(activeLessonIndex.value + 1)
  }
}

function goToPrev() {
  if (hasPrevLesson.value) {
    selectLesson(activeLessonIndex.value - 1)
  }
}

watch(() => route.params.courseId, loadCourse, { immediate: true })

watch(
  () => [route.params.courseId, activeLesson.value?.id, safeYoutubeVideoId.value, loading.value],
  ([courseId, lessonId, youtubeId, isLoading]) => {
    currentPlaybackSeconds.value = activeLesson.value?.lastWatchSeconds || 0
    detectedDurationSeconds.value = activeLesson.value?.videoDurationSeconds || 0
    if (courseId && lessonId) {
      loadLessonRecommendedMaterials(courseId, lessonId)
      if (!isLoading) {
        loadActiveLessonQuiz(courseId, lessonId)
      }
      if (!isLoading && activeLesson.value?.hasInternalVideo) {
        destroyYoutubePlayer()
        loadInternalVideoTicket(courseId, lessonId)
      } else if (!isLoading && youtubeId) {
        internalVideoStreamUrl.value = ''
        initYoutubePlayer()
      } else {
        internalVideoStreamUrl.value = ''
        destroyYoutubePlayer()
      }
    } else {
      internalVideoStreamUrl.value = ''
      destroyYoutubePlayer()
      lessonMaterials.value = []
      lessonMaterialsError.value = ''
      lessonMaterialsForbidden.value = false
    }
  },
)
</script>

<template>
  <div class="space-y-6">
    <!-- Compact Learning Header -->
    <header class="flex flex-col gap-4 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="flex min-w-0 items-center gap-3">
        <RouterLink
          :to="{ name: 'learning-progress' }"
          class="inline-flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-surface text-muted transition-colors hover:border-navy hover:text-navy"
          aria-label="Quay lại khóa học của tôi"
        >
          <ArrowLeft :size="16" aria-hidden="true" />
        </RouterLink>

        <div class="min-w-0">
          <span class="block text-[11px] font-semibold uppercase tracking-wider text-teal">
            Phòng học tập trung
          </span>
          <h1 class="line-clamp-1 text-base font-bold text-navy sm:text-lg">
            {{ course?.course?.title || 'Đang tải khóa học…' }}
          </h1>
        </div>
      </div>

      <!-- Progress + View Controls -->
      <div class="flex flex-wrap items-center gap-2.5">
        <div v-if="progress" class="flex items-center gap-3 text-xs">
          <div class="hidden w-32 sm:block">
            <div class="mb-1 flex justify-between text-[11px] font-semibold text-muted">
              <span>Tiến độ</span>
              <span class="font-bold text-navy tabular-nums">{{ progress.percentage || 0 }}%</span>
            </div>
            <div class="h-1.5 w-full overflow-hidden rounded-full bg-border">
              <div
                class="h-full bg-teal transition-all duration-300"
                :style="{ width: `${progress.percentage || 0}%` }"
              />
            </div>
          </div>
          <span class="rounded-md bg-teal/10 px-2.5 py-1 font-bold text-teal-dark tabular-nums">
            {{ progress.completedLessons || 0 }}/{{ progress.totalLessons || 0 }} bài
          </span>
        </div>

        <!-- Desktop Sidebar Collapse Toggle -->
        <button
          v-if="course"
          type="button"
          class="hidden lg:inline-flex ui-button ui-button--outline ui-button--sm items-center gap-1.5"
          :title="showDesktopSidebar ? 'Thu gọn danh sách bài học' : 'Mở danh sách bài học'"
          @click="toggleDesktopSidebar"
        >
          <PanelRightClose v-if="showDesktopSidebar" :size="15" aria-hidden="true" />
          <PanelRightOpen v-else :size="15" aria-hidden="true" />
          <span>{{ showDesktopSidebar ? 'Thu gọn đề cương' : 'Mở đề cương' }}</span>
        </button>

        <!-- Desktop Theater Mode Toggle -->
        <button
          v-if="course"
          type="button"
          :class="[
            'hidden lg:inline-flex ui-button ui-button--sm items-center gap-1.5',
            theaterMode ? 'ui-button--primary' : 'ui-button--outline',
          ]"
          :aria-pressed="theaterMode"
          @click="toggleTheaterMode"
        >
          <Minimize2 v-if="theaterMode" :size="14" aria-hidden="true" />
          <Maximize2 v-else :size="14" aria-hidden="true" />
          <span>{{ theaterMode ? 'Thoát tập trung' : 'Chế độ tập trung' }}</span>
        </button>

        <!-- Mobile Syllabus Drawer Toggle -->
        <button
          v-if="course"
          type="button"
          class="lg:hidden ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          @click="mobileDrawerOpen = !mobileDrawerOpen"
        >
          <ListOrdered :size="15" aria-hidden="true" />
          <span>Danh sách bài</span>
        </button>
      </div>
    </header>

    <!-- Loading State -->
    <div v-if="loading" class="grid gap-6 lg:grid-cols-[1fr_320px]">
      <div class="space-y-4">
        <UiSkeleton variant="image" height="260px" />
        <UiSkeleton variant="text" :lines="6" />
      </div>
      <div>
        <UiSkeleton variant="table" :lines="5" />
      </div>
    </div>

    <!-- Error State (including 403) -->
    <UiAlert
      v-else-if="error"
      variant="danger"
      title="Không thể mở phòng học"
      :message="error"
      class="max-w-2xl"
    >
      <div class="mt-3 flex flex-wrap items-center gap-2">
        <button
          type="button"
          class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
          @click="loadCourse(route.params.courseId)"
        >
          <RefreshCw :size="14" aria-hidden="true" />
          <span>Thử lại</span>
        </button>
        <RouterLink
          :to="{ name: 'course-detail', params: { id: route.params.courseId } }"
          class="ui-button ui-button--primary ui-button--sm"
        >
          Xem chi tiết khóa học
        </RouterLink>
      </div>
    </UiAlert>

    <!-- Main Learning Room -->
    <div
      v-else-if="course"
      :class="[
        'grid gap-6 items-start transition-all',
        showDesktopSidebar ? 'lg:grid-cols-[minmax(0,1fr)_320px]' : 'grid-cols-1',
      ]"
    >
      <!-- CENTER LEARNING CONTENT -->
      <main :class="['min-w-0 space-y-6', theaterMode ? 'mx-auto w-full max-w-5xl' : '']">
        <UiAlert
          v-if="actionError"
          variant="danger"
          :message="actionError"
          dismissible
          @dismiss="actionError = ''"
        />

        <div v-if="activeLesson" class="bento-card space-y-6 bg-surface p-5 sm:p-8">
          <!-- Active Lesson Header -->
          <div class="border-b border-border pb-4">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="inline-flex items-center gap-1.5 text-xs font-semibold text-teal">
                <PlayCircle :size="14" aria-hidden="true" />
                <span>Bài học {{ activeLessonIndex + 1 }} / {{ course.lessons.length }}</span>
              </span>

              <span
                class="inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold"
                :class="activeLesson.completed
                  ? 'border-emerald-200 bg-emerald-50 text-success'
                  : activeLesson.learningStatus === 'PENDING_QUIZ'
                    ? 'border-amber-200 bg-amber-50 text-amber-dark'
                    : activeLesson.learningStatus === 'IN_PROGRESS'
                      ? 'border-teal/30 bg-teal/5 text-teal-dark'
                      : 'border-border bg-subtle text-slate-600'"
              >
                <Check v-if="activeLesson.completed" :size="12" aria-hidden="true" />
                <span>{{ lessonStatusLabel(activeLesson) }}</span>
              </span>
            </div>

            <h2 class="mt-2 text-xl font-bold text-navy sm:text-2xl">
              {{ activeLesson.title }}
            </h2>

            <!-- Per-Lesson Video Progress Strip (ONLY shown for video lessons) -->
            <div
              v-if="hasAnyVideo"
              class="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-background/80 px-3.5 py-2.5 text-xs"
            >
              <div class="flex flex-wrap items-center gap-2.5 text-slate-600 tabular-nums">
                <span class="inline-flex items-center gap-1 font-semibold text-navy">
                  <Clock :size="13" class="text-teal" aria-hidden="true" />
                  <span>{{ formatTimeMMSS(currentPlaybackSeconds) }}</span>
                  <span v-if="activeVideoDuration" class="text-slate-400">/ {{ formatTimeMMSS(activeVideoDuration) }}</span>
                  <span v-else class="text-slate-400">· Chưa có tổng thời lượng</span>
                </span>
                <span v-if="activeLesson.lastWatchSeconds > 0" class="text-[11px] text-teal-dark">
                  · Tiếp tục từ {{ formatTimeMMSS(activeLesson.lastWatchSeconds) }}
                </span>
                <span
                  v-else-if="!(activeLesson.furthestWatchSeconds > 0) && !activeLesson.completed"
                  class="text-[11px] text-slate-500"
                >
                  · Chưa có thông tin tiến độ video
                </span>
              </div>

              <div
                v-if="activeLesson.videoPercentage !== null && activeLesson.videoPercentage !== undefined"
                class="flex items-center gap-2.5"
                title="Tính theo vị trí xa nhất đã đạt trong video, không phải tổng thời gian xem thực tế"
              >
                <span class="hidden text-[11px] text-slate-500 sm:inline">Vị trí đã học:</span>
                <div class="h-1.5 w-24 overflow-hidden rounded-full bg-border sm:w-28">
                  <div
                    class="h-full rounded-full bg-teal transition-all duration-300"
                    :style="{ width: `${Math.max(0, Math.min(100, Number(activeLesson.videoPercentage) || 0))}%` }"
                  />
                </div>
                <span class="font-bold text-navy tabular-nums">
                  {{ Math.max(0, Math.min(100, Math.round(Number(activeLesson.videoPercentage) || 0))) }}%
                </span>
              </div>
              <span v-else class="text-[11px] text-slate-500">
                Hãy bắt đầu học
              </span>
            </div>
          </div>

          <!-- Safe Video Player (Native Private HTML5 Streaming -> Legacy YouTube/External Fallback) -->
          <div v-if="hasAnyVideo" class="space-y-2.5">
            <!-- Native EduSuggest-UTE Private HTML5 Video Player (HTTP Range Streaming, Zero YouTube) -->
            <div
              v-if="activeLesson.hasInternalVideo"
              :key="`native-vid-${activeLesson.id}`"
              class="space-y-2.5"
            >
              <div class="overflow-hidden rounded-xl border border-border bg-navy aspect-video">
                <div
                  v-if="internalVideoLoading"
                  class="flex h-full w-full items-center justify-center text-xs text-slate-300"
                >
                  Đang tải luồng phát video bài giảng…
                </div>
                <div
                  v-else-if="internalVideoError"
                  class="flex h-full w-full flex-col items-center justify-center gap-2 p-6 text-center text-xs text-rose-200"
                >
                  <span>{{ internalVideoError }}</span>
                  <button
                    type="button"
                    class="ui-button ui-button--secondary ui-button--sm"
                    @click="loadInternalVideoTicket(route.params.courseId, activeLesson.id)"
                  >
                    Thử tải lại video
                  </button>
                </div>
                <video
                  v-else-if="internalVideoStreamUrl"
                  ref="html5VideoRef"
                  :src="internalVideoStreamUrl"
                  controls
                  controlslist="nodownload"
                  crossorigin="anonymous"
                  preload="metadata"
                  playsinline
                  class="h-full w-full bg-black"
                  @loadedmetadata="(e) => { handleHtml5Loaded(e); applySubtitleTrackSelection(activeSubtitleLang) }"
                  @timeupdate="handleHtml5TimeUpdate"
                  @pause="handleHtml5PauseOrSeek"
                  @seeked="handleHtml5PauseOrSeek"
                  @ended="handleHtml5Ended"
                  @error="handleHtml5VideoError"
                >
                  <track
                    v-for="sub in internalVideoSubtitles"
                    :key="sub.lang"
                    kind="subtitles"
                    :src="sub.url"
                    :srclang="sub.lang"
                    :label="sub.label"
                    :default="sub.lang === activeSubtitleLang"
                  >
                </video>
              </div>

              <!-- Playback Speed, Subtitles & Verified Attribution Bar -->
              <div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border/80 bg-subtle/40 px-3.5 py-2 text-xs">
                <div class="flex flex-wrap items-center gap-3">
                  <div class="flex items-center gap-1.5">
                    <span class="font-medium text-slate-600">Tốc độ:</span>
                    <button
                      v-for="r in [0.75, 1, 1.25, 1.5, 2]"
                      :key="r"
                      type="button"
                      :class="[
                        'rounded-md px-2 py-0.5 text-[11px] font-semibold transition-colors',
                        playbackRate === r ? 'bg-navy text-white' : 'bg-surface text-slate-600 hover:bg-border/60',
                      ]"
                      @click="setVideoPlaybackRate(r)"
                    >
                      {{ r }}x
                    </button>
                  </div>

                  <div v-if="internalVideoSubtitles.length" class="flex items-center gap-1.5">
                    <span class="font-medium text-slate-600">Phụ đề:</span>
                    <button
                      type="button"
                      :class="[
                        'rounded-md px-2 py-0.5 text-[11px] font-semibold transition-colors',
                        !activeSubtitleLang ? 'bg-navy text-white' : 'bg-surface text-slate-600 hover:bg-border/60',
                      ]"
                      @click="applySubtitleTrackSelection('')"
                    >
                      Tắt
                    </button>
                    <button
                      v-for="sub in internalVideoSubtitles"
                      :key="sub.lang"
                      type="button"
                      :class="[
                        'rounded-md px-2 py-0.5 text-[11px] font-semibold transition-colors',
                        activeSubtitleLang === sub.lang ? 'bg-teal text-white' : 'bg-surface text-slate-600 hover:bg-border/60',
                      ]"
                      @click="applySubtitleTrackSelection(sub.lang)"
                    >
                      {{ sub.label }}
                    </button>
                  </div>
                </div>

                <div v-if="activeLesson.videoAttribution" class="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
                  <span class="font-semibold text-navy">Nguồn:</span>
                  <span>{{ activeLesson.videoAttribution.author }}</span>
                  <span v-if="activeLesson.videoAttribution.organization">({{ activeLesson.videoAttribution.organization }})</span>
                  <span v-if="activeLesson.videoAttribution.license" class="rounded bg-teal/10 px-1.5 py-0.5 font-semibold text-teal-dark">
                    {{ activeLesson.videoAttribution.license }}
                  </span>
                  <a
                    v-if="activeLesson.videoAttribution.sourcePage"
                    :href="activeLesson.videoAttribution.sourcePage"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="inline-flex items-center gap-0.5 font-semibold text-teal hover:underline"
                  >
                    <span>Trang nguồn</span>
                    <ExternalLink :size="11" aria-hidden="true" />
                  </a>
                </div>
              </div>
            </div>

            <div
              v-else-if="safeYoutubeVideoId"
              :key="`yt-wrap-${activeLesson.id}`"
              class="overflow-hidden rounded-xl border border-border bg-navy aspect-video"
            >
              <div ref="ytHostRef" class="h-full w-full" />
            </div>

            <div
              v-else-if="isDirectHtml5Video"
              class="overflow-hidden rounded-xl border border-border bg-navy aspect-video"
            >
              <video
                ref="html5VideoRef"
                :src="safeVideoUrl"
                controls
                playsinline
                class="h-full w-full"
                @loadedmetadata="handleHtml5Loaded"
                @timeupdate="handleHtml5TimeUpdate"
                @pause="handleHtml5PauseOrSeek"
                @seeked="handleHtml5PauseOrSeek"
                @ended="handleHtml5Ended"
              />
            </div>

            <div
              v-else
              class="overflow-hidden rounded-xl border border-border bg-navy p-6 text-center text-white sm:p-8"
            >
              <Video :size="44" class="mx-auto mb-3 text-teal" aria-hidden="true" />
              <h3 class="mb-2 text-base font-bold text-white">Video bài giảng trực tuyến</h3>
              <p class="mx-auto mb-4 max-w-md text-xs text-slate-300">
                Mở liên kết nguồn bên dưới để xem video bài giảng trực tiếp tại trang phát hành.
              </p>
              <a
                :href="safeVideoUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="ui-button ui-button--secondary inline-flex items-center gap-2"
              >
                <span>Mở bài giảng video tại nguồn</span>
                <ExternalLink :size="14" aria-hidden="true" />
              </a>
            </div>

            <div v-if="safeYoutubeVideoId" class="flex items-center justify-between gap-2 text-xs text-muted">
             
              <a
                :href="safeVideoUrl"
                target="_blank"
                rel="noopener noreferrer"
                class="inline-flex shrink-0 items-center gap-1 font-semibold text-teal hover:underline"
              >
                <span>Mở tại nguồn</span>
                <ExternalLink :size="12" aria-hidden="true" />
              </a>
            </div>
          </div>

          <!-- Lesson Sub-Tabs: Content vs Learning Materials -->
          <div class="border-b border-border" role="tablist" aria-label="Nội dung và tài liệu bài học">
            <div class="flex flex-wrap gap-2">
              <button
                type="button"
                role="tab"
                :aria-selected="activeTab === 'content'"
                :class="[
                  'inline-flex items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-semibold transition-colors',
                  activeTab === 'content'
                    ? 'border-teal text-navy'
                    : 'border-transparent text-muted hover:text-navy',
                ]"
                @click="activeTab = 'content'"
              >
                <BookOpen :size="15" aria-hidden="true" />
                <span>Nội dung bài học</span>
              </button>

              <button
                type="button"
                role="tab"
                :aria-selected="activeTab === 'materials'"
                :class="[
                  'inline-flex items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-semibold transition-colors',
                  activeTab === 'materials'
                    ? 'border-teal text-navy'
                    : 'border-transparent text-muted hover:text-navy',
                ]"
                @click="activeTab = 'materials'"
              >
                <FileText :size="15" aria-hidden="true" />
                <span>Tài liệu học tập</span>
                <span
                  v-if="!lessonMaterialsLoading && totalMaterialBadgeCount > 0"
                  class="rounded-full bg-teal/10 px-2 py-0.5 text-[11px] font-bold text-teal-dark tabular-nums"
                >
                  {{ totalMaterialBadgeCount }}
                </span>
              </button>
            </div>
          </div>

          <!-- TAB 1: LESSON CONTENT -->
          <div v-if="activeTab === 'content'" class="space-y-5">
            <div class="prose max-w-none">
              <p class="whitespace-pre-line text-sm leading-relaxed text-ink sm:text-base">
                {{ activeLesson.content || 'Bài học này hiện chưa có nội dung văn bản chi tiết.' }}
              </p>
            </div>

            <CourseToolsPanel v-if="course?.id" :course-id="course.id" />

            <!-- M2 Mandatory Quiz Assessment Panel -->
            <section
              v-if="quizState.hasQuiz && quizState.quiz"
              aria-label="Bài kiểm tra kiến thức bài học"
              class="space-y-4 rounded-xl border border-border bg-background/70 p-5"
            >
              <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border/80 pb-3">
                <div>
                  <span class="block text-[11px] font-bold uppercase tracking-wider text-teal">
                    {{ activeLesson.requiresQuiz ? 'Kiểm tra kiến thức bắt buộc' : 'Kiểm tra kiến thức' }}
                  </span>
                  <h3 class="mt-0.5 text-base font-bold text-navy">
                    {{ quizState.quiz.tieuDe }}
                  </h3>
                </div>
                <div class="flex flex-wrap items-center gap-2 text-xs">
                  <span class="rounded-md bg-navy/5 px-2.5 py-1 font-semibold text-navy tabular-nums">
                    Ngưỡng đạt: {{ Math.round(quizState.quiz.diemDatPhanTram) }}%
                  </span>
                  <span
                    v-if="quizState.passed"
                    class="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2.5 py-1 font-bold text-success"
                  >
                    <Check :size="12" aria-hidden="true" />
                    <span>Đã đạt kiểm tra</span>
                  </span>
                </div>
              </div>

              <p v-if="quizState.quiz.moTa" class="text-xs leading-relaxed text-slate-600">
                {{ quizState.quiz.moTa }}
              </p>

              <UiAlert v-if="quizError" variant="danger" :message="quizError" />

              <!-- Graded Result Banner -->
              <div
                v-if="quizLastResult"
                :class="[
                  'rounded-xl border p-4 text-sm',
                  quizLastResult.datYeuCau
                    ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900'
                    : 'border-amber-200 bg-amber-50/80 text-amber-950',
                ]"
              >
                <div class="flex flex-wrap items-center justify-between gap-2">
                  <p class="font-bold">
                    {{ quizLastResult.datYeuCau ? 'Chúc mừng! Bạn đã đạt bài kiểm tra.' : 'Chưa đạt yêu cầu. Hãy ôn lại và làm lại bài kiểm tra.' }}
                  </p>
                  <span class="font-bold tabular-nums">
                    {{ quizLastResult.soCauDung }}/{{ quizLastResult.tongCauHoi }} câu ({{ quizLastResult.diemPhanTram }}%)
                  </span>
                </div>
                <p v-if="quizLastResult.datYeuCau && !quizLastResult.videoDatDieuKien" class="mt-1.5 text-xs">
                  Bạn đã đạt bài kiểm tra. Hãy xem hết video bài giảng để hệ thống ghi nhận hoàn thành bài học.
                </p>
                <p v-else-if="quizLastResult.baiHocHoanThanh" class="mt-1.5 text-xs font-semibold text-emerald-800">
                  Bài học đã được đánh dấu hoàn thành và cập nhật vào tiến độ khóa học.
                </p>
                <button
                  v-if="!quizLastResult.datYeuCau"
                  type="button"
                  class="mt-3 ui-button ui-button--outline ui-button--sm"
                  @click="resetQuizAttempt"
                >
                  Làm lại bài kiểm tra
                </button>
              </div>

              <!-- Questions List -->
              <div class="space-y-4">
                <div
                  v-for="(q, qIdx) in quizState.quiz.cauHois"
                  :key="q.maCauHoi"
                  class="rounded-xl border border-border/80 bg-surface p-4"
                >
                  <p class="text-sm font-semibold text-navy">
                    Câu {{ qIdx + 1 }}: {{ q.noiDungCauHoi }}
                  </p>
                  <div class="mt-3 space-y-2">
                    <label
                      v-for="opt in q.luaChons"
                      :key="opt.maLuaChon"
                      class="flex cursor-pointer items-start gap-2.5 rounded-lg border border-border/70 px-3 py-2 text-xs transition-colors hover:border-teal/50 hover:bg-subtle/50 sm:text-sm"
                    >
                      <input
                        :type="q.loaiCauHoi === 'MULTI_CHOICE' ? 'checkbox' : 'radio'"
                        :name="`quiz-q-${q.maCauHoi}`"
                        :checked="(quizSelections[q.maCauHoi] || []).includes(opt.maLuaChon)"
                        class="mt-0.5 accent-teal"
                        @change="toggleQuizOption(q, opt.maLuaChon)"
                      >
                      <span class="text-ink">{{ opt.noiDung }}</span>
                    </label>
                  </div>
                  <div
                    v-if="quizLastResult"
                    class="mt-2.5 text-xs"
                  >
                    <template v-for="d in quizLastResult.chiTiet" :key="d.maCauHoi">
                      <p
                        v-if="d.maCauHoi === q.maCauHoi"
                        :class="d.dungHaySai ? 'font-semibold text-success' : 'font-semibold text-rose-600'"
                      >
                        {{ d.dungHaySai ? '✓ Chính xác' : '✗ Chưa chính xác' }}
                        <span v-if="d.giaiThich" class="font-normal text-slate-600"> — {{ d.giaiThich }}</span>
                      </p>
                    </template>
                  </div>
                </div>
              </div>

              <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
                <span v-if="quizState.attempts?.length" class="text-xs text-slate-500 tabular-nums">
                  Số lần đã làm: {{ quizState.attempts.length }}
                </span>
                <button
                  type="button"
                  class="ui-button ui-button--primary ui-button--sm ml-auto"
                  :disabled="quizSubmitting"
                  @click="handleQuizSubmit"
                >
                  {{ quizSubmitting ? 'Đang chấm bài…' : 'Nộp bài kiểm tra' }}
                </button>
              </div>
            </section>

            <!-- Compact preview of direct lesson attachments -->
            <div
              v-if="directLessonMaterials.length"
              class="space-y-3 rounded-xl border border-border bg-subtle/60 p-4"
            >
              <div class="flex items-center justify-between gap-2">
                <h3 class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-muted">
                  <FileText :size="14" class="text-teal" aria-hidden="true" />
                  <span>Tài liệu đính kèm bài học ({{ directLessonMaterials.length }})</span>
                </h3>
                <button
                  type="button"
                  class="text-xs font-semibold text-teal hover:underline"
                  @click="activeTab = 'materials'"
                >
                  Xem tab Tài liệu
                </button>
              </div>

              <div class="grid gap-2 sm:grid-cols-2">
                <button
                  v-for="mat in directLessonMaterials"
                  :key="mat.id"
                  type="button"
                  :disabled="openingMaterialId === String(mat.id)"
                  class="flex items-center justify-between gap-2 rounded-lg border border-border bg-surface p-2.5 text-xs font-medium text-ink transition-colors hover:border-teal hover:text-teal"
                  @click="openLessonMaterial(mat)"
                >
                  <span class="truncate">{{ mat.title }}</span>
                  <ExternalLink :size="12" class="shrink-0 text-muted" aria-hidden="true" />
                </button>
              </div>
            </div>
          </div>

          <!-- TAB 2: LEARNING MATERIALS (Direct Attachments + Lesson Recommended Materials) -->
          <div v-else class="space-y-6">
            <!-- Direct Lesson Materials -->
            <section v-if="directLessonMaterials.length" class="space-y-3">
              <h3 class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-muted">
                <FileText :size="14" class="text-teal" aria-hidden="true" />
                <span>Tài liệu đính kèm trực tiếp của bài học</span>
              </h3>

              <div class="grid gap-2.5 sm:grid-cols-2">
                <div
                  v-for="mat in directLessonMaterials"
                  :key="mat.id"
                  class="flex items-center justify-between gap-3 rounded-lg border border-border bg-subtle/50 p-3"
                >
                  <div class="min-w-0">
                    <p class="truncate text-sm font-semibold text-navy">{{ mat.title }}</p>
                    <p v-if="mat.type" class="mt-0.5 text-[11px] font-medium uppercase text-muted">{{ mat.type }}</p>
                  </div>
                  <div class="flex shrink-0 items-center gap-2">
                    <RouterLink
                      :to="{ name: 'material-detail', params: { id: mat.id } }"
                      class="text-xs font-semibold text-navy hover:text-teal hover:underline"
                    >
                      Chi tiết
                    </RouterLink>
                    <button
                      v-if="mat.url"
                      type="button"
                      :disabled="openingMaterialId === String(mat.id)"
                      class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1"
                      @click="openLessonMaterial(mat)"
                    >
                      <span>{{ openingMaterialId === String(mat.id) ? 'Đang mở…' : 'Mở' }}</span>
                      <ExternalLink :size="11" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              </div>
            </section>

            <!-- Recommended Materials for This Lesson (TF-IDF + Cosine Similarity) -->
            <section class="space-y-3">
              <div class="flex items-center justify-between gap-2">
                <h3 class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-muted">
                  <Sparkles :size="14" class="text-amber" aria-hidden="true" />
                  <span>Tài liệu gợi ý liên quan đến bài học này</span>
                </h3>
              </div>

              <div v-if="lessonMaterialsLoading" class="grid gap-4 sm:grid-cols-2">
                <UiSkeleton v-for="n in 2" :key="n" variant="card" />
              </div>

              <UiAlert
                v-else-if="lessonMaterialsError"
                :variant="lessonMaterialsForbidden ? 'warning' : 'danger'"
                :title="lessonMaterialsForbidden ? 'Không có quyền truy cập' : 'Không thể tải tài liệu gợi ý'"
                :message="lessonMaterialsError"
              >
                <button
                  v-if="!lessonMaterialsForbidden"
                  type="button"
                  class="ui-button ui-button--outline ui-button--sm mt-3 inline-flex items-center gap-1.5"
                  @click="loadLessonRecommendedMaterials(route.params.courseId, activeLesson.id)"
                >
                  <RefreshCw :size="13" aria-hidden="true" />
                  <span>Thử lại</span>
                </button>
              </UiAlert>

              <div v-else-if="lessonMaterials.length" class="grid gap-4 sm:grid-cols-2">
                <MaterialCard
                  v-for="mat in lessonMaterials"
                  :key="mat.id"
                  :material="mat"
                />
              </div>

              <UiEmptyState
                v-else-if="!directLessonMaterials.length"
                :icon="FileText"
                title="Chưa có tài liệu học tập cho bài học này"
                description="Bài học hiện chưa có tài liệu đính kèm hoặc tài liệu gợi ý phù hợp đã được phê duyệt."
              />
              <p v-else class="text-xs text-muted">
                Chưa có thêm tài liệu gợi ý bổ sung cho bài học này.
              </p>
            </section>
          </div>

          <!-- Action Footer Bar (Prev / Complete / Next) -->
          <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-5">
            <button
              type="button"
              class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
              :disabled="!hasPrevLesson"
              @click="goToPrev"
            >
              <ChevronLeft :size="16" aria-hidden="true" />
              <span>Bài trước</span>
            </button>

            <button
              type="button"
              :class="[
                'ui-button ui-button--sm inline-flex items-center gap-1.5',
                activeLesson.completed ? 'ui-button--outline' : 'ui-button--secondary',
              ]"
              :disabled="activeLesson.completed || savingLesson === activeLesson.id"
              @click="completeLesson(activeLesson)"
            >
              <CheckCircle2 v-if="activeLesson.completed" :size="15" class="text-success" aria-hidden="true" />
              <RefreshCw v-else-if="savingLesson === activeLesson.id" :size="15" class="animate-spin" aria-hidden="true" />
              <Check v-else :size="15" aria-hidden="true" />
              <span>{{ activeLesson.completed ? 'Đã hoàn thành' : (savingLesson === activeLesson.id ? 'Đang lưu…' : 'Đánh dấu hoàn thành') }}</span>
            </button>

            <button
              type="button"
              class="ui-button ui-button--outline ui-button--sm inline-flex items-center gap-1.5"
              :disabled="!hasNextLesson"
              @click="goToNext"
            >
              <span>Bài tiếp</span>
              <ChevronRight :size="16" aria-hidden="true" />
            </button>
          </div>
        </div>

        <UiEmptyState
          v-else
          title="Khóa học chưa có bài học"
          description="Nhà phát triển khóa học chưa cập nhật nội dung bài học cho khóa học này."
        />
      </main>

      <!-- SYLLABUS SIDEBAR (Desktop Sticky Collapsible + Mobile Drawer) -->
      <aside
        :class="[
          'bento-card space-y-3 p-4',
          showDesktopSidebar ? 'lg:sticky lg:top-24 lg:block' : 'lg:hidden',
          mobileDrawerOpen
            ? 'fixed inset-x-4 top-20 z-50 block max-h-[80vh] overflow-y-auto bg-surface shadow-2xl'
            : 'hidden',
        ]"
      >
        <div class="flex items-center justify-between border-b border-border pb-3">
          <div>
            <h3 class="text-xs font-bold uppercase tracking-wider text-navy">
              Chương trình học
            </h3>
            <span class="text-[11px] text-muted">
              {{ course.lessons.length }} bài học
            </span>
          </div>

          <button
            v-if="mobileDrawerOpen"
            type="button"
            class="p-1 text-muted hover:text-navy lg:hidden"
            aria-label="Đóng danh sách bài học"
            @click="mobileDrawerOpen = false"
          >
            <X :size="18" aria-hidden="true" />
          </button>
        </div>

        <ol class="max-h-[60vh] space-y-1.5 overflow-y-auto">
          <li v-for="(lesson, index) in course.lessons" :key="lesson.id">
            <button
              type="button"
              :class="[
                'flex w-full items-start gap-2.5 rounded-lg border p-2.5 text-left text-xs transition-all',
                activeLessonIndex === index
                  ? 'border-teal/30 bg-teal/10 font-bold text-teal-dark shadow-sm'
                  : 'border-transparent font-medium text-ink hover:bg-subtle',
              ]"
              @click="selectLesson(index)"
            >
              <span
                v-if="lesson.completed"
                class="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700"
                title="Đã hoàn thành"
              >
                <Check :size="11" aria-hidden="true" />
              </span>
              <span
                v-else
                :class="[
                  'mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold',
                  activeLessonIndex === index ? 'bg-teal text-white' : 'bg-subtle text-muted',
                ]"
              >
                {{ index + 1 }}
              </span>

              <span class="min-w-0 flex-1 space-y-1">
                <span class="block line-clamp-2 leading-snug">
                  {{ lesson.title }}
                </span>
                <span class="flex items-center justify-between gap-2 text-[10px] font-medium text-slate-500">
                  <span>{{ lessonStatusLabel(lesson) }}</span>
                  <span v-if="lesson.videoUrl && lesson.videoPercentage !== null" class="font-semibold text-teal-dark tabular-nums">
                    {{ Math.round(lesson.videoPercentage) }}%
                  </span>
                </span>
                <span
                  v-if="lesson.videoUrl && lesson.videoPercentage !== null"
                  class="block h-1 w-full overflow-hidden rounded-full bg-border/80"
                >
                  <span
                    class="block h-full rounded-full bg-teal"
                    :style="{ width: `${Math.min(100, lesson.videoPercentage)}%` }"
                  />
                </span>
              </span>
            </button>
          </li>
        </ol>
      </aside>
    </div>
  </div>
</template>
