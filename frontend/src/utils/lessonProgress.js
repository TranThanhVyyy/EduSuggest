/**
 * Unified lesson & video progress helpers shared across LearningView and LessonProgressItem.
 * Source-agnostic: treats internal MP4 and embedded YouTube identically using Backend data as source of truth.
 */

export function isVideoLesson(lesson) {
  if (!lesson) return false
  return Boolean(
    lesson.hasInternalVideo
    || (lesson.videoUrl && String(lesson.videoUrl).trim())
    || String(lesson.contentType || '').toUpperCase() === 'VIDEO',
  )
}

/**
 * Compute authoritative video furthest-position percentage (0..100) or null if non-video / unknown duration.
 * Never fabricates progress for text lessons, never guesses when duration <= 0, never forces 100% on completed.
 */
export function resolveVideoProgressPercent(lesson, fallbackDurationSeconds = null) {
  if (!isVideoLesson(lesson)) return null

  const backendPct = lesson?.videoPercentage
  if (backendPct !== null && backendPct !== undefined && backendPct !== '') {
    const num = Number(backendPct)
    if (Number.isFinite(num)) {
      return Math.max(0, Math.min(100, num))
    }
  }

  const rawDur = lesson?.videoDurationSeconds ?? fallbackDurationSeconds
  const dur = Number(rawDur)
  if (!Number.isFinite(dur) || dur <= 0) {
    return null
  }

  const rawMax = Number(lesson?.furthestWatchSeconds ?? 0)
  const maxPos = Number.isFinite(rawMax) && rawMax > 0 ? rawMax : 0
  return Math.max(0, Math.min(100, (maxPos / dur) * 100))
}

export function resolveLessonDisplayState(lesson, fallbackDurationSeconds = null) {
  if (!lesson) {
    return {
      hasVideo: false,
      percent: null,
      roundedPercent: null,
      isCompleted: false,
      isNotStarted: true,
      statusLabel: '',
      statusTone: 'idle',
      quizBadgeLabel: '',
      quizBadgeTone: 'none',
    }
  }

  const hasVideo = isVideoLesson(lesson)
  const percent = resolveVideoProgressPercent(lesson, fallbackDurationSeconds)
  const roundedPercent = percent !== null ? Math.round(percent) : null
  const isCompleted = Boolean(lesson.completed || lesson.learningStatus === 'COMPLETED')
  const requiresQuiz = Boolean(lesson.requiresQuiz)
  const quizStatus = String(lesson.quizStatus || (requiresQuiz ? 'UNAVAILABLE' : 'NONE')).toUpperCase()
  const isPendingQuiz = !isCompleted && (
    lesson.learningStatus === 'PENDING_QUIZ'
    || (requiresQuiz && percent !== null && percent >= 100)
  )

  let statusLabel = 'Chưa học'
  let statusTone = 'idle'
  if (isCompleted) {
    statusLabel = 'Đã hoàn thành'
    statusTone = 'completed'
  } else if (isPendingQuiz) {
    if (quizStatus === 'UNAVAILABLE') {
      statusLabel = 'Bài kiểm tra chưa sẵn sàng'
      statusTone = 'warning'
    } else if (quizStatus === 'FAILED') {
      statusLabel = 'Kiểm tra chưa đạt'
      statusTone = 'warning'
    } else {
      statusLabel = 'Cần kiểm tra'
      statusTone = 'warning'
    }
  } else if (
    lesson.learningStatus === 'IN_PROGRESS'
    || (Number(lesson.lastWatchSeconds) > 0)
    || (Number(lesson.furthestWatchSeconds) > 0)
  ) {
    statusLabel = 'Đang học'
    statusTone = 'active'
  }

  let quizBadgeLabel = ''
  let quizBadgeTone = 'none'
  if (requiresQuiz || quizStatus === 'PASSED' || quizStatus === 'FAILED') {
    if (quizStatus === 'PASSED' || (isCompleted && requiresQuiz)) {
      quizBadgeLabel = 'Đã đạt kiểm tra'
      quizBadgeTone = 'passed'
    } else if (quizStatus === 'UNAVAILABLE') {
      quizBadgeLabel = 'Bài kiểm tra chưa sẵn sàng'
      quizBadgeTone = 'unavailable'
    } else if (quizStatus === 'FAILED') {
      quizBadgeLabel = 'Kiểm tra chưa đạt'
      quizBadgeTone = 'failed'
    } else if (isPendingQuiz) {
      quizBadgeLabel = 'Cần kiểm tra'
      quizBadgeTone = 'pending'
    } else if (requiresQuiz) {
      quizBadgeLabel = 'Có kiểm tra'
      quizBadgeTone = 'neutral'
    }
  }

  // Avoid duplicating identical text in both statusLabel and quizBadgeLabel
  const showQuizBadge = Boolean(quizBadgeLabel && quizBadgeLabel !== statusLabel)

  return {
    hasVideo,
    percent,
    roundedPercent,
    isCompleted,
    isNotStarted: statusTone === 'idle',
    statusLabel,
    statusTone,
    quizBadgeLabel: showQuizBadge ? quizBadgeLabel : '',
    quizBadgeTone: showQuizBadge ? quizBadgeTone : 'none',
  }
}
