<script setup lang="ts">
// The code: a plain textarea over a layer that lights whole lines, with line numbers. A click on a number picks that
// line. No syntax colors: on this page a color names a kind of thing. Tab indents (Ctrl or Cmd+Enter runs: Dash.vue).
import { computed, ref } from 'vue'

const props = defineProps<{ modelValue: string; lit: Set<number>; sel: number | null }>()
const emit = defineEmits<{ 'update:modelValue': [string]; select: [number] }>()
const count = computed(() => props.modelValue.split('\n').length)
const top = ref(0)
const left = ref(0)

function key(e: KeyboardEvent) {
  if (e.key === 'Tab' && !e.shiftKey) {
    e.preventDefault()
    document.execCommand('insertText', false, '    ') // keeps the undo stack
  }
}

function scroll(e: Event) {
  const t = e.target as HTMLTextAreaElement
  top.value = t.scrollTop
  left.value = t.scrollLeft
}
</script>

<template>
  <div class="dash-editor">
    <div class="dash-nums">
      <div :style="{ transform: `translateY(${-top}px)` }">
        <div v-for="n in count" :key="n" :class="{ lit: lit.has(n), sel: sel === n }" :data-line="n" @click="emit('select', n)">{{ n }}</div>
      </div>
    </div>
    <div class="dash-src">
      <div class="dash-lines" :style="{ transform: `translate(${-left}px, ${-top}px)` }">
        <div v-for="n in count" :key="n" :class="{ lit: lit.has(n), sel: sel === n }" />
      </div>
      <textarea
        :value="modelValue"
        spellcheck="false"
        wrap="off"
        autocapitalize="off"
        autocomplete="off"
        @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
        @keydown="key"
        @scroll="scroll"
      />
    </div>
  </div>
</template>
