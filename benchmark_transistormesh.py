"""Small reproducible benchmark; results are software-only measurements."""

from __future__ import annotations

from time import perf_counter

from transistormesh import MeshCube


def main() -> None:
    rounds = 2_000
    payload = bytes(range(256))
    left = MeshCube()
    right = MeshCube()
    left.store(payload)
    right.store(bytes(reversed(payload)))

    start = perf_counter()
    for _ in range(rounds):
        left.compute("xor", right)
    elapsed = perf_counter() - start
    print(f"rounds: {rounds}")
    print(f"payload_bytes: {len(payload)}")
    print(f"xor_seconds: {elapsed:.6f}")
    print(f"xor_ops_per_second: {rounds / elapsed:.2f}")


if __name__ == "__main__":
    main()
