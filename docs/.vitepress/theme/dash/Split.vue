<script lang="ts">
// Children side by side ("row") or stacked ("col"), each its share of `sizes`, with a border to drag between each
// pair. The sizes a drag leaves are kept per `name` in localStorage. (`name`, not `key`: Vue keeps `key` for itself.)
import { Comment, Fragment, cloneVNode, defineComponent, h, ref, type PropType, type VNode } from 'vue'

const store = (name: string) => `qliff-dash-split-${name}`

function load(name: string, n: number): number[] | null {
  try {
    const got = JSON.parse(localStorage.getItem(store(name)) ?? 'null')
    return Array.isArray(got) && got.length === n && got.every((x) => x > 0) ? got : null
  } catch {
    return null
  }
}

function flat(nodes: VNode[]): VNode[] {
  return nodes.flatMap((n) => (n.type === Fragment ? flat(n.children as VNode[]) : n.type === Comment ? [] : [n]))
}

export default defineComponent({
  props: {
    dir: { type: String as PropType<'row' | 'col'>, required: true },
    sizes: { type: Array as PropType<number[]>, required: true },
    name: { type: String, required: true },
  },
  setup(props, { slots }) {
    const sizes = ref<number[]>(
      (typeof localStorage !== 'undefined' && load(props.name, props.sizes.length)) || [...props.sizes],
    )
    const root = ref<HTMLElement>()

    function drag(i: number, e: PointerEvent) {
      const row = props.dir === 'row'
      const kids = [...root.value!.children].filter((c) => !c.classList.contains('dash-drag')) as HTMLElement[]
      const px = kids.map((k) => (row ? k.offsetWidth : k.offsetHeight))
      const [a, b, from] = [px[i], px[i + 1], row ? e.clientX : e.clientY]
      const bar = e.currentTarget as HTMLElement
      bar.setPointerCapture(e.pointerId)
      const move = (m: PointerEvent) => {
        const d = Math.max(24 - a, Math.min(b - 24, (row ? m.clientX : m.clientY) - from))
        px[i] = a + d
        px[i + 1] = b - d
        sizes.value = [...px]
      }
      bar.addEventListener('pointermove', move)
      bar.addEventListener(
        'pointerup',
        () => {
          bar.removeEventListener('pointermove', move)
          try {
            localStorage.setItem(store(props.name), JSON.stringify(sizes.value))
          } catch {}
        },
        { once: true },
      )
    }

    return () => {
      const out: VNode[] = []
      flat(slots.default?.() ?? []).forEach((kid, i) => {
        if (i) out.push(h('div', { class: 'dash-drag', onPointerdown: (e: PointerEvent) => drag(i - 1, e) }))
        out.push(cloneVNode(kid, { style: { flex: `${sizes.value[i] ?? 1} 1 0px` } }))
      })
      return h('div', { ref: root, class: ['dash-split', props.dir] }, out)
    }
  },
})
</script>
