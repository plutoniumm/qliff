// One color per kind of thing, the same in every pane. The hues are the dataviz reference palette's, each set that
// sits together checked by its validate_palette.js (all pairs, light on #ffffff and dark on #191919): the Paulis
// X, Y, Z, and the shot marks detector, observable, flip. Values are CSS variables in dash.css, light and dark.
export const KIND = {
  X: 'var(--dash-x)',
  Z: 'var(--dash-z)',
  Y: 'var(--dash-y)',
  detector: 'var(--dash-det)',
  observable: 'var(--dash-obs)', // a flipped observable, and a decoder's miss of one: one color
  fail: 'var(--dash-obs)',
  leak: 'var(--dash-leak)',
  flip: 'var(--dash-flip)',
} as const

// A noise piece takes a neutral step, as every hue already names a kind; its name shows beside it.
// four steps, then they repeat; a fifth piece shares a step and is told apart by its name
export const piece = (i: number): string => `var(--dash-piece-${i % 4})`

// the color of one Pauli letter
export const pauli = (p: string): string => (p === 'X' ? KIND.X : p === 'Z' ? KIND.Z : p === 'Y' ? KIND.Y : 'transparent')
