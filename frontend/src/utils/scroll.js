export function scrollPageToTop() {
  if (typeof window === 'undefined') return
  const prefersReducedMotion =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.scrollTo({
    top: 0,
    behavior: prefersReducedMotion ? 'auto' : 'smooth',
  })
}

export function scrollElementToTop(el) {
  if (typeof window === 'undefined') return
  if (!el || typeof el.scrollIntoView !== 'function') {
    scrollPageToTop()
    return
  }
  const prefersReducedMotion =
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  el.scrollIntoView({
    behavior: prefersReducedMotion ? 'auto' : 'smooth',
    block: 'start',
  })
}
