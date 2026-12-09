<script setup lang="ts">
// A pane: a title that collapses it on a click, and its body. `note` sits in the title bar (marks such as "capped").
import { ref } from 'vue'

const props = defineProps<{ title: string; collapsed?: boolean }>()
const shut = ref(!!props.collapsed)
</script>

<template>
  <section class="dash-pane" :class="{ shut }" :data-pane="title">
    <h3 class="dash-title" @click="shut = !shut">
      <span class="dash-caret">{{ shut ? '▸' : '▾' }}</span>{{ title }}
      <span class="dash-note" @click.stop><slot name="note" /></span>
    </h3>
    <div v-show="!shut" class="dash-body"><slot /></div>
  </section>
</template>
