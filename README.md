# TransistorMesh

[Run the emulator](#quick-start) · [Review the tests](#verified-software-evidence) · [Check simulation limits](#safety-and-scope)

TransistorMesh is a dependency-free software emulator for a self-describing 3D
logic-memory fabric. It models bit-addressable cube cells, a metadata plane,
local Boolean operations, deterministic serialization, and corruption checks.

This is a research and education runtime. It is not a transistor layout, a
fabrication recipe, a semiconductor process, or evidence of physical energy or
speed gains.

![TransistorMesh quick reference showing how to inspect the memory layout](docs/previews/quick-reference.jpg)

*Quick reference · Save [the interactive guide](docs/previews/guide.html) and open it locally to copy the example. Follow the setup steps below first.*

## Read the storage layout

```mermaid
flowchart LR
    A["16 × 16 × 16 cube"] --> B["First plane"] --> C["8-byte header"]
    A --> D["15 payload planes"] --> E["480 bytes"]
    style A fill:#16324f,stroke:#16324f,color:#fff
    style C fill:#d1fae5,stroke:#0f766e,color:#134e4a
```

Run `python transistormesh.py` after the tests. A 16³ cube holds 512 bytes of bits. Reserving one 32-byte plane leaves 480 bytes for the payload region. Keep simulation times separate from hardware claims.

## Quick start

Requirements: Python 3.10 or newer. No package installation is required.

```text
python -m unittest -v test_transistormesh.py
python transistormesh.py
python benchmark_transistormesh.py
```

The default cube is 16³ cells. Its first plane stores an 8-byte header; the
remaining planes store a length-prefixed payload. The default cube stores up to
480 payload bytes.

## Verified software evidence

The checks below are **software-only evidence from the repository**, not claims
about transistor performance, quantum hardware, energy efficiency, or physical
fabrication. On the current clean Python run recorded on August 22, 2026, the
root-level `unittest` suite completed **9 tests** successfully. The included
benchmark performed 2,000 XOR operations on 256-byte payloads in 0.091198
seconds, or 21,930.38 operations per second. Timing is machine-dependent and
is included only to make the executable workload concrete.

The rendered evidence card and its source are available in this repository:

- `transistormesh-quantumhacks-evidence-card.png`
- `make_evidence_card.py`
- `benchmark_transistormesh.py`

## Core API

```python
from transistormesh import MeshCube

left = MeshCube(size=16)
right = MeshCube(size=16)
left.store(b"\x0f\xf0", metadata_code=0x3)
right.store(b"\xf0\x0f", metadata_code=0x3)

result = left.compute("xor", right)
assert result.load() == b"\xff\xff"
serialized = result.to_bytes()
restored = MeshCube.from_bytes(serialized)
assert restored.load() == result.load()
```

`CellCube` remains available as a compatibility alias for the original
prototype. `write_byte()` and `read_byte()` retain their historical names but
operate on single-bit cells.

## Design

The fabric is a finite-state spatial operator. For cell coordinates
`(x, y, z)`, the linear address is:

```text
index(x, y, z) = x + size*y + size²*z
```

Payload operations are local and deterministic:

```text
F(next) = operation(F(left), F(right))
```

Each computed result carries an operation record with the operation name,
operand payload hashes, result hash, and deterministic replay status. The hashes
provide an audit trail; they are not a proof of hardware behavior.

See [DESIGN.md](DESIGN.md) for the formal contract, validation matrix, novelty
boundary, and roadmap.

## Safety and scope

- The implementation never accesses hardware, GPIO, USB devices, networks, or
  fabrication tools.
- Payloads are byte data; metadata codes are application labels, not a type-safe
  programming language.
- The CRC16-derived header check is intended to detect accidental corruption,
  while the SHA-256 payload hash provides stronger audit identity. Neither is a
  security boundary without authenticated transport and key management.
- Physical 3D transistor, memristor, thermal, yield, and energy claims require
  separate device-level experiments.
