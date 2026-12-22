<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { Check, ChevronDown, Search, X } from 'lucide-vue-next'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  options: { type: Array, default: () => [] },
  disabledIds: { type: Array, default: () => [] },
  disabledLabels: { type: Object, default: () => ({}) },
  disabled: { type: Boolean, default: false },
  placeholder: { type: String, default: 'Tìm và chọn lĩnh vực chuyên môn...' },
  emptyText: { type: String, default: 'Không tìm thấy lĩnh vực phù hợp.' },
})

const emit = defineEmits(['update:modelValue'])

const rootRef = ref(null)
const searchInputRef = ref(null)
const isOpen = ref(false)
const searchQuery = ref('')
const activeIndex = ref(0)

const selectedIdSet = computed(() => new Set((props.modelValue || []).map((v) => Number(v))))
const disabledIdSet = computed(() => new Set((props.disabledIds || []).map((v) => Number(v))))

const selectedItems = computed(() =>
  (props.options || []).filter((opt) => selectedIdSet.value.has(Number(opt.maDanhMuc))),
)

const filteredOptions = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  const list = props.options || []
  if (!q) return list
  return list.filter((opt) => {
    const name = String(opt.tenDanhMuc || '').toLowerCase()
    const desc = String(opt.moTa || '').toLowerCase()
    return name.includes(q) || desc.includes(q)
  })
})

function openDropdown() {
  if (props.disabled) return
  isOpen.value = true
  activeIndex.value = 0
  requestAnimationFrame(() => searchInputRef.value?.focus())
}

function toggleDropdown() {
  if (props.disabled) return
  if (isOpen.value) {
    isOpen.value = false
  } else {
    openDropdown()
  }
}

function toggleOption(option) {
  const id = Number(option.maDanhMuc)
  if (props.disabled || disabledIdSet.value.has(id)) return
  const next = new Set(selectedIdSet.value)
  if (next.has(id)) {
    next.delete(id)
  } else {
    next.add(id)
  }
  emit('update:modelValue', Array.from(next))
}

function removeItem(id) {
  if (props.disabled) return
  const next = (props.modelValue || []).filter((v) => Number(v) !== Number(id))
  emit('update:modelValue', next)
}

function handleKeydown(event) {
  if (!isOpen.value) {
    if (event.key === 'Enter' || event.key === ' ' || event.key === 'ArrowDown') {
      event.preventDefault()
      openDropdown()
    }
    return
  }
  const len = filteredOptions.value.length
  if (event.key === 'Escape') {
    event.preventDefault()
    isOpen.value = false
  } else if (event.key === 'ArrowDown' && len > 0) {
    event.preventDefault()
    activeIndex.value = (activeIndex.value + 1) % len
  } else if (event.key === 'ArrowUp' && len > 0) {
    event.preventDefault()
    activeIndex.value = (activeIndex.value - 1 + len) % len
  } else if (event.key === 'Enter' && len > 0) {
    event.preventDefault()
    const item = filteredOptions.value[activeIndex.value]
    if (item) toggleOption(item)
  }
}

function handleOutsideClick(event) {
  if (rootRef.value && !rootRef.value.contains(event.target)) {
    isOpen.value = false
  }
}

onMounted(() => document.addEventListener('mousedown', handleOutsideClick))
onBeforeUnmount(() => document.removeEventListener('mousedown', handleOutsideClick))
</script>

<template>
  <div ref="rootRef" class="relative" @keydown="handleKeydown">
    <div
      :class="[
        'min-h-[44px] w-full rounded-xl border bg-white px-3 py-2 text-sm transition-colors',
        disabled
          ? 'cursor-not-allowed border-slate-200 bg-background text-muted'
          : isOpen
            ? 'border-teal ring-2 ring-teal/15'
            : 'border-slate-200 hover:border-slate-300 cursor-pointer',
      ]"
      role="combobox"
      :aria-expanded="isOpen"
      aria-haspopup="listbox"
      tabindex="0"
      @click="toggleDropdown"
    >
      <div class="flex items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-1.5 min-w-0 flex-1">
          <span
            v-for="item in selectedItems"
            :key="item.maDanhMuc"
            class="inline-flex items-center gap-1 rounded-full border border-teal/25 bg-teal/10 px-2.5 py-0.5 text-xs font-semibold text-navy"
          >
            <span>{{ item.tenDanhMuc }}</span>
            <button
              v-if="!disabled"
              type="button"
              class="rounded-full p-0.5 text-slate-500 hover:bg-teal/20 hover:text-navy"
              :aria-label="`Bỏ chọn ${item.tenDanhMuc}`"
              @click.stop="removeItem(item.maDanhMuc)"
            >
              <X :size="12" aria-hidden="true" />
            </button>
          </span>
          <span v-if="!selectedItems.length" class="text-slate-400 font-normal">
            {{ placeholder }}
          </span>
        </div>
        <ChevronDown
          :size="16"
          :class="['shrink-0 text-slate-400 transition-transform', isOpen ? 'rotate-180' : '']"
          aria-hidden="true"
        />
      </div>
    </div>

    <div
      v-if="isOpen && !disabled"
      class="absolute z-30 mt-1.5 w-full rounded-xl border border-slate-200 bg-white shadow-lg overflow-hidden"
    >
      <div class="flex items-center gap-2 border-b border-slate-100 px-3 py-2">
        <Search :size="14" class="text-slate-400 shrink-0" aria-hidden="true" />
        <input
          ref="searchInputRef"
          v-model="searchQuery"
          type="text"
          class="w-full bg-transparent text-sm text-navy outline-none placeholder:text-slate-400"
          placeholder="Tìm kiếm lĩnh vực chuyên môn..."
          @click.stop
        >
        <button
          v-if="searchQuery"
          type="button"
          class="text-slate-400 hover:text-navy"
          aria-label="Xóa từ khóa tìm kiếm"
          @click.stop="searchQuery = ''"
        >
          <X :size="14" aria-hidden="true" />
        </button>
      </div>

      <ul
        role="listbox"
        aria-multiselectable="true"
        class="max-h-56 overflow-y-auto divide-y divide-slate-50 py-1"
      >
        <li
          v-for="(opt, idx) in filteredOptions"
          :key="opt.maDanhMuc"
          role="option"
          :aria-selected="selectedIdSet.has(Number(opt.maDanhMuc))"
          :aria-disabled="disabledIdSet.has(Number(opt.maDanhMuc))"
          :class="[
            'flex items-center justify-between gap-2 px-3 py-2 text-sm transition-colors',
            disabledIdSet.has(Number(opt.maDanhMuc))
              ? 'cursor-not-allowed bg-slate-50/70 text-slate-400'
              : idx === activeIndex
                ? 'cursor-pointer bg-teal/5 text-navy'
                : 'cursor-pointer text-navy hover:bg-slate-50',
          ]"
          @mouseenter="activeIndex = idx"
          @click.stop="toggleOption(opt)"
        >
          <div class="min-w-0 flex-1">
            <p class="font-medium truncate">{{ opt.tenDanhMuc }}</p>
          </div>
          <span
            v-if="disabledIdSet.has(Number(opt.maDanhMuc))"
            class="shrink-0 rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-500"
          >
            {{ disabledLabels[opt.maDanhMuc] || 'Đã đăng ký' }}
          </span>
          <span
            v-else
            :class="[
              'flex size-4 shrink-0 items-center justify-center rounded border transition-colors',
              selectedIdSet.has(Number(opt.maDanhMuc))
                ? 'border-teal bg-teal text-white'
                : 'border-slate-300 bg-white',
            ]"
          >
            <Check v-if="selectedIdSet.has(Number(opt.maDanhMuc))" :size="12" aria-hidden="true" />
          </span>
        </li>
        <li v-if="!filteredOptions.length" class="px-3 py-4 text-center text-xs text-slate-500">
          {{ emptyText }}
        </li>
      </ul>

      <div class="flex items-center justify-between border-t border-slate-100 bg-slate-50/70 px-3 py-1.5 text-[11px] text-slate-500">
        <span>Đã chọn: <strong class="text-navy">{{ selectedItems.length }}</strong> lĩnh vực</span>
        <button
          type="button"
          class="font-semibold text-teal hover:underline"
          @click.stop="isOpen = false"
        >
          Xong
        </button>
      </div>
    </div>
  </div>
</template>
