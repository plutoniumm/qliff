# Move from 0.5

qliff 1.0 breaks with 0.5. There is no compatibility layer, but nothing 0.5 could do is gone. Three ideas changed:

- A code takes no noise. You attach noise to a circuit.
- A decoder is a function you call on shots.
- Nothing defaults a basis to Z: a code's memory is a `Both`. See [Run both bases](/both).

## Keep what stays

These work as in 0.5:

- `qliff.Simulator` (`measure`, `peek`, `fidelity`, `stabilizers`, `canon`), `qliff.expectation`,
  `qliff.PauliString`, `canonicalize`.
- `Circuit` gates, `append`, `detector`, `observable`, `run`, `noise_locations`, `nonpauli`.
- The channel instructions (`DEPOLARIZE1`, `X_ERROR`, `RZ`, ...). A channel object goes on with
  `Circuit.channel(channel, *targets)`, which was `Circuit.noise(channel, *targets)`.
- `qliff.noise.channel`: `Channel`, `PauliChannel`, `Rotation`, `GeneralizedDamping`, `AmplitudeDamping`.

## Sample a circuit

| 0.5 | 1.0 |
| --- | --- |
| `Circuit.estimate(observable, shots, stratify, seed)` | `Circuit.expect(pauli, on=None, *, shots=, seed=, stratify=, error=)` |
| `Circuit.detector_sampler()`, `DetectorSampler`, `WeightedDetectorSampler`, `noise.Sampler` | `Circuit.sample(shots, *, seed=None, truth=False, records=None)`, which returns `Shots` |
| `noise/splitting.py` `SplittingEstimator` | `qliff.rare` |
| `qec/sampler.py` `sample_strata` | strata inside `qliff.expect` and `qliff.sweep` |

`Shots` holds `.detectors`, `.observables` and `.weights`. New on `Circuit`: `when=` on gates, `tick()`,
`noise(noise)`, `bare()`, `program()`, `dem()` and `sites`. See [Build a circuit](/circuit) and
[Sample shots](/sampling).

The streams changed. The same seed gives other samples of the same law than 0.5 gave. See
[Repeat a run](/sampling#repeat-a-run).

## Add noise as pieces

Noise is now a set of pieces in `qliff.noise`, added with `+` and attached with `circuit.noise(...)`. See
[Add noise](/noise).

| 0.5 | 1.0 |
| --- | --- |
| channel calls on each gate | pieces: `Depolarize`, `Pauli`, `Dephase`, `AD`, `GAD`, `Readout`, `Reset`, `Leakage`, `Loss`, `Crosstalk`, `Drift`, `Level`, `Off`, `Turn`, ... |
| biased noise | `Pauli(x=, y=, z=)` or `Pauli.biased(p, eta, axis)`: no default axis |
| `LeakySimulator`, `LeakageModel` as circuit noise | the `Leakage(rate, seep=, reset_clear=, measure=, read1=)` piece |
| a coherent rotation as noise | the `Turn` piece, or the `RX`, `RY`, `RZ` channel instructions |
| `twirl(circuit)` | `piece.twirl()` or `noise.twirl(*keys)` by name |

Nothing twirls on its own: `noise.positive()` gives plain shots for damping, and a twirl happens only when you ask
for it by name.

## Build a code

| 0.5 | 1.0 |
| --- | --- |
| `rotated_surface_code(d, r, p, ...)` | `codes.surface(d).memory(r)`, then `.noise(...)` |
| `unrotated_surface_code` | `codes.surface(d, rotated=False)` |
| `toric_code`, `repetition_code` | `codes.toric`, `codes.repetition` |
| `pattern="xzzx"` | `.deform("H", on="odd")` |
| `start="X"` | `.deform("H", ...)` |
| `color_code` and its family | `codes.hex_color`, `codes.triangular`, `codes.kagome` |
| `qec/subsystem.py` | `codes.from_gauges`, `codes.bacon_shor` |
| `qec/qldpc.py` | `codes.hypergraph_product`, `codes.bivariate_bicycle` |
| `Circuit.from_stabilisers`, `from_gauges` | `codes.from_stabilisers`, `codes.from_gauges` |
| `logical_fidelity` | `1 - result.rate` |

`prep=` and `memory=` are gone: there is no noiseless first round. `memory()` returns a `Both`. Codes no longer call
`apply_data_noise`. It and `blind_axis` stay in `qliff.noise.channel`. See [Error-correcting codes](/codes).

## Read the error model

| 0.5 | 1.0 |
| --- | --- |
| `qec.DetectorErrorModel` | `qliff.Dem`, from `circuit.dem()` |
| `gauge_detectors`, `check_detectors` | `dem.gauge` names them, and `qliff.forensics.detect(circuit)` puts detectors only on fixed parities |

The structure cache lives in memory, not on disk. `Dem.of` no longer refuses a gauge detector: it names it in
`dem.gauge` and leaves it out. The DEM warns when noise reaches no detector or flips no observable. See [Detector error models](/dem).

## Call a decoder

| 0.5 | 1.0 |
| --- | --- |
| `BatchDecoder`, `MwpmDecoder`, `BpOsdDecoder`, `make(...)` | functions in `qliff.decoders` (`mwpm(shots)`, `bposd(shots)`, ...) and `qliff.decoders.base.Builtin(name, **options)` |
| a decoder class of your own | a subclass of `qliff.decoders.Decoder` |
| `MaxLikelihoodDecoder`, `TensorNetworkDecoder` | `decoders.mld`, `decoders.tn` (no `memory_budget` slicing) |
| `CoherentDecoder`, `ColorDecoder` | `decoders.coherent`, `decoders.color` |

`TwirlWarning` is gone, since nothing twirls silently. New decoders: `uf`, `correlated`, `bp`, `bplsd`,
`tesseract`, `trellis`, and the sliding `Window`. See [Decode shots](/decoders).

## Estimate a rate

| 0.5 | 1.0 |
| --- | --- |
| `qec/threshold.py` `logical_error_rate` | `qliff.rate` |
| `sweep`, `isweep` | `qliff.sweep` |
| `wilson_interval`, `clamped_rate` | `wilson` and `clamped`, as `from qliff.sweep import clamped, wilson` |
| `failures` | `Result.wrong` |
| the stratified and control-variate estimators | `qliff.expect` with `stratify=` |
