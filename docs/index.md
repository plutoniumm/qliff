---
layout: home

hero:
  name: "qliff"
  text: "Clifford circuits under any noise"
  tagline: "Simulate, sample, decode, and find a circuit's faults. Python on a Rust core."
  actions:
    - theme: brand
      text: Get started
      link: /getting-started
    - theme: alt
      text: Try in the browser
      link: /try
    - theme: alt
      text: API reference
      link: /api/qliff
    - theme: alt
      text: GitHub
      link: https://github.com/plutoniumm/qliff

features:
  - title: "Simulate any noise"
    details: "Pauli noise, damping, leakage, loss, crosstalk, drift and coherent turns, on stabilizer tableaux and Pauli frames."
    icon: "&#x269B;"
  - title: "Decode in both bases"
    details: "Surface, color, subsystem and qLDPC codes, detector error models, and decoders from matching to tensor networks. Nothing defaults to Z."
    icon: "&#x1F6E1;"
  - title: "Model a chip"
    details: "Device models with your chip's numbers, the faults that break a circuit, and circuit rewriting."
    icon: "&#x1F50D;"
  - title: "Run where it is fastest"
    details: "Every CPU core, the AVX2 core on x86-64, and a GPU where it wins. qliff status shows what runs where."
    icon: "&#x1F680;"
---
