<script setup lang="ts">
// What the program printed, and its errors, kept scrolled to the end.
import { nextTick, ref, watch } from 'vue'

const props = defineProps<{ text: string }>()
const el = ref<HTMLElement>()
watch(
  () => props.text,
  () => nextTick(() => el.value && (el.value.scrollTop = el.value.scrollHeight)),
)
</script>

<template>
  <pre ref="el" class="dash-console">{{ text }}</pre>
</template>
