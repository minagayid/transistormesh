# TransistorMesh Design Contract

## Problem frame

The project explores whether a small spatial memory abstraction can make
locality, metadata, and Boolean computation explicit in one deterministic
software object. The success criterion is a compact, portable, testable emulator
that exposes the research questions without pretending to be fabricated silicon.

## Objects and invariants

For cube side length `n`, the fabric contains `n³` bit cells. The metadata plane
is `z = 0`; the payload region is `z >= 1`.

```text
φ(x, y, z) = x + n y + n² z
capacity(n) = floor((n³ - n²) / 8) bytes
```

The header stores:

| Field | Width | Invariant |
|---|---:|---|
| magic | 2 bytes | identifies a TransistorMesh payload |
| version | 1 byte | currently `1` |
| metadata code | 1 byte | application-defined label |
| payload length | 2 bytes | no larger than `capacity(n)` |
| CRC check | 2 bytes | detects common accidental corruption |

The runtime enforces coordinate bounds, one-bit cell values, payload capacity,
same-size binary operands, equal payload lengths, and a valid header before
loading or computing.

## Operations

Supported operations are `and`, `or`, `xor`, and unary `not`. Operands remain
unchanged; each result is a new cube. An `OperationRecord` stores:

```text
(operation, SHA256(operand payloads), SHA256(result payload), replayable=True)
```

“Replayable” means that the operation is deterministic when the recorded
operands are available. The record does not store the operand bytes and is not a
tamper-proof provenance system by itself.

## Assumption ledger

| Assumption | Class | Falsifier or repair |
|---|---|---|
| Bit-packed storage is useful for exploring locality | provisional | benchmark loses to a simpler byte model across target workloads |
| Metadata labels are enough for the first emulator | provisional | tests require richer schemas; add a versioned metadata extension |
| CRC16 is adequate for accidental error detection | conventional | fault injection shows missed common errors; use a stronger code |
| Local Boolean operations are the right first compute primitive | conventional | workloads need arithmetic or routing first; add typed operations |
| A software cube can inform physical research | speculative | device constraints invalidate the mapping; narrow claims to software |

## Minimum viable experiment

1. Store every payload length from zero through capacity.
2. Flip each header and payload bit in a small cube and measure detection.
3. Compare `and/or/xor/not` results against Python byte operations.
4. Serialize and restore random cubes across repeated runs.
5. Benchmark payload copies and local operations against a plain `bytes` baseline.

The implementation is successful only if all deterministic invariants pass and
the benchmark reports measurements without claiming a physical advantage.

## Novelty calibration

Bit packing, Boolean logic-in-memory, 3D integration, memristor logic, and
stateful memory computation all have substantial prior art. The defensible
contribution here is narrower: an openly downloadable, dependency-free,
self-describing software testbed that makes spatial addressing, operation
provenance, and corruption experiments easy to reproduce. Hardware novelty is
unknown and requires a separate prior-art, device, and patent review.

## Roadmap

- Phase 1: validated cube storage, Boolean operations, serialization, and tests.
- Phase 2: explicit neighborhood routing and typed reduction operations.
- Phase 3: workload traces for sparse tensors, lookup tables, and edge inference.
- Phase 4: optional comparison adapters for NumPy or a simulator; no hardware
  control path is part of this repository.
