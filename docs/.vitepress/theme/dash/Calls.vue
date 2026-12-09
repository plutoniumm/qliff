<script setup lang="ts">
// One row per captured call. A click shows that call (a decode call shows the sample call it read) in the other panes.
defineProps<{ calls: any[]; current: number | null; look: (key: string) => string }>()
const emit = defineEmits<{ pick: [number] }>()
const n = (x: number) => x?.toLocaleString('en-US') ?? ''
</script>

<template>
  <div v-if="!calls.length" class="dash-empty">No sample or decode calls.</div>
  <table v-else class="dash-table dash-calls">
    <thead>
      <tr><th>#</th><th>line</th><th>kind</th><th>basis</th><th>decoder</th><th>shots</th><th>kept</th><th>fails</th><th>marks</th></tr>
    </thead>
    <tbody>
      <tr
        v-for="c in calls"
        :key="c.id"
        :class="[look(`call:${c.id}`), { cur: c.id === current || (c.kind === 'decode' && c.of === current) }]"
        :data-call="c.id"
        @click="emit('pick', c.id)"
      >
        <td>{{ c.id }}</td>
        <td>{{ c.line }}</td>
        <td>{{ c.kind }}</td>
        <td>{{ c.basis }}</td>
        <td>{{ c.decoder }}</td>
        <td class="num">{{ n(c.shots) }}</td>
        <td class="num">{{ n(c.kept) }}</td>
        <td class="num">{{ c.kind === 'decode' ? n(c.failed) : '' }}</td>
        <td>
          <span v-for="m in c.capped" :key="m" class="dash-chip">{{ m }}</span>
          <span v-if="c.error" class="dash-chip" :title="c.error">error</span>
        </td>
      </tr>
    </tbody>
  </table>
</template>
