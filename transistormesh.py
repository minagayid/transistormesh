"""Dependency-free 3D bit-fabric emulator.

The implementation is a software research model, not a transistor design or a
fabrication recipe. A cube stores a compact bit-addressed metadata plane and a
payload plane, then exposes deterministic local logic operations over payloads.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct
from typing import Optional
import zlib


META_CODES = {
    0x1: "english",
    0x2: "arabic",
    0x3: "numbers",
    0x4: "symbols",
    0x5: "image",
    0x6: "audio",
}


class CorruptCubeError(ValueError):
    """Raised when a cube header, size, length, or payload checksum is invalid."""


@dataclass(frozen=True)
class OperationRecord:
    operation: str
    input_hashes: tuple[str, ...]
    output_hash: str
    replayable: bool = True


class MeshCube:
    """A compact, self-describing cubic bit store.

    The first metadata-plane bytes contain a small header. Remaining cells hold
    the payload bit-by-bit. The model deliberately uses only the Python
    standard library so it can be downloaded and run without a build toolchain.
    """

    _HEADER = struct.Struct("<2sBBHH")
    _SERIAL_HEADER = struct.Struct("<7sHI")
    _MAGIC = b"TM"
    _SERIAL_MAGIC = b"TMESH1\x00"
    _VERSION = 1
    _MIN_SIZE = 8
    _MAX_SIZE = 256

    def __init__(self, size: int = 16):
        if not isinstance(size, int) or isinstance(size, bool):
            raise TypeError("size must be an integer")
        if not self._MIN_SIZE <= size <= self._MAX_SIZE:
            raise ValueError(f"size must be between {self._MIN_SIZE} and {self._MAX_SIZE}")
        self.size = size
        self._storage = bytearray((size**3 + 7) // 8)
        self.operation_log: list[OperationRecord] = []
        self._metadata_code = 0

    @property
    def metadata_code(self) -> int:
        return self._metadata_code

    def index(self, x: int, y: int, z: int) -> int:
        self._validate_coordinate(x, y, z)
        return x + y * self.size + z * self.size * self.size

    def _validate_coordinate(self, x: int, y: int, z: int) -> None:
        if any(not isinstance(value, int) or isinstance(value, bool) for value in (x, y, z)):
            raise TypeError("cell coordinates must be integers")
        if not all(0 <= value < self.size for value in (x, y, z)):
            raise IndexError("cell coordinate is outside the cube")

    def _read_storage_bit(self, bit_index: int) -> int:
        return (self._storage[bit_index // 8] >> (bit_index % 8)) & 1

    def _write_storage_bit(self, bit_index: int, value: int) -> None:
        byte_index, shift = divmod(bit_index, 8)
        mask = 1 << shift
        if value:
            self._storage[byte_index] |= mask
        else:
            self._storage[byte_index] &= ~mask

    def write_bit(self, x: int, y: int, z: int, value: int) -> None:
        if value not in (0, 1):
            raise ValueError("cell stores 1 bit only")
        self._write_storage_bit(self.index(x, y, z), value)

    def read_bit(self, x: int, y: int, z: int) -> int:
        return self._read_storage_bit(self.index(x, y, z))

    # Backwards-compatible names from the original prototype.
    write_byte = write_bit
    read_byte = read_bit

    @property
    def _data_offset_bits(self) -> int:
        return self.size * self.size

    def _write_bytes(self, offset_bits: int, payload: bytes) -> None:
        if offset_bits % 8 == 0:
            start = offset_bits // 8
            end = start + len(payload)
            self._storage[start:end] = payload
            return
        for byte_index, byte_value in enumerate(payload):
            bit_start = offset_bits + byte_index * 8
            for bit in range(8):
                self._write_storage_bit(bit_start + bit, (byte_value >> bit) & 1)

    def _read_bytes(self, offset_bits: int, length: int) -> bytes:
        if offset_bits % 8 == 0:
            start = offset_bits // 8
            return bytes(self._storage[start:start + length])
        result = bytearray(length)
        for byte_index in range(length):
            bit_start = offset_bits + byte_index * 8
            value = 0
            for bit in range(8):
                value |= self._read_storage_bit(bit_start + bit) << bit
            result[byte_index] = value
        return bytes(result)

    def _read_header(self) -> tuple[int, int, int]:
        if self.size * self.size // 8 < self._HEADER.size:
            raise CorruptCubeError("metadata plane is too small for the header")
        magic, version, code, length, checksum = self._HEADER.unpack(
            self._read_bytes(0, self._HEADER.size)
        )
        if magic != self._MAGIC or version != self._VERSION:
            raise CorruptCubeError("invalid cube header")
        if length > self.capacity_bytes():
            raise CorruptCubeError("payload length exceeds cube capacity")
        return code, length, checksum

    def capacity_bytes(self) -> int:
        data_bits = self.size**3 - self.size**2
        return data_bits // 8

    def store(self, data: bytes, metadata_code: int = 0x3, *, lang: Optional[int] = None) -> None:
        if lang is not None:
            metadata_code = lang
        if metadata_code < 0 or metadata_code > 0xFF:
            raise ValueError("metadata_code must fit in one byte")
        payload = bytes(data)
        if len(payload) > self.capacity_bytes():
            raise ValueError("payload exceeds cube capacity")
        self._storage = bytearray(len(self._storage))
        checksum = zlib.crc32(payload) & 0xFFFF
        header = self._HEADER.pack(self._MAGIC, self._VERSION, metadata_code, len(payload), checksum)
        self._write_bytes(0, header)
        self._write_bytes(self._data_offset_bits, payload)
        self._metadata_code = metadata_code

    def load(self) -> bytes:
        metadata_code, length, checksum = self._read_header()
        payload = self._read_bytes(self._data_offset_bits, length)
        if (zlib.crc32(payload) & 0xFFFF) != checksum:
            raise CorruptCubeError("payload checksum mismatch")
        self._metadata_code = metadata_code
        return payload

    def payload_hash(self) -> str:
        return hashlib.sha256(self.load()).hexdigest()

    def tag_metadata(self, _x: int, _y: int, code: int) -> None:
        if code not in META_CODES:
            raise ValueError(f"unknown metadata code {code:#x}")
        try:
            payload = self.load()
        except CorruptCubeError:
            payload = b""
        self.store(payload, metadata_code=code)

    def metadata_at(self, _x: int, _y: int) -> int:
        return self.metadata_code

    def compute(self, operation: str, other: Optional["MeshCube"] = None) -> "MeshCube":
        operation = operation.lower()
        left = self.load()
        right = None if other is None else other.load()
        if operation == "not":
            if other is not None:
                raise ValueError("not accepts one operand")
            output = bytes(value ^ 0xFF for value in left)
            input_hashes = (self.payload_hash(),)
        elif operation in {"and", "or", "xor"}:
            if other is None:
                raise ValueError(f"{operation} requires two operands")
            if self.size != other.size:
                raise ValueError("operands must have the same cube size")
            if len(left) != len(right):
                raise ValueError("operands must have equal payload lengths")
            operators = {
                "and": lambda a, b: a & b,
                "or": lambda a, b: a | b,
                "xor": lambda a, b: a ^ b,
            }
            output = bytes(operators[operation](a, b) for a, b in zip(left, right))
            input_hashes = (self.payload_hash(), other.payload_hash())
        else:
            raise ValueError(f"unsupported operation: {operation}")

        result = MeshCube(self.size)
        result.store(output, metadata_code=self.metadata_code)
        result.operation_log = [
            *self.operation_log,
            OperationRecord(operation, input_hashes, result.payload_hash()),
        ]
        return result

    def to_bytes(self) -> bytes:
        self.load()
        return self._SERIAL_HEADER.pack(self._SERIAL_MAGIC, self.size, len(self._storage)) + bytes(self._storage)

    @classmethod
    def from_bytes(cls, blob: bytes) -> "MeshCube":
        raw = bytes(blob)
        if len(raw) < cls._SERIAL_HEADER.size:
            raise CorruptCubeError("serialized cube is truncated")
        magic, size, storage_length = cls._SERIAL_HEADER.unpack(raw[:cls._SERIAL_HEADER.size])
        if magic != cls._SERIAL_MAGIC:
            raise CorruptCubeError("invalid serialized cube header")
        if not isinstance(size, int) or not cls._MIN_SIZE <= size <= cls._MAX_SIZE:
            raise CorruptCubeError("serialized cube dimension is invalid")
        expected_length = (size**3 + 7) // 8
        if storage_length != expected_length or len(raw) != cls._SERIAL_HEADER.size + storage_length:
            raise CorruptCubeError("serialized cube length is invalid")
        cube = cls(size)
        cube._storage = bytearray(raw[cls._SERIAL_HEADER.size:])
        cube.load()
        return cube

    def __repr__(self) -> str:
        kind = META_CODES.get(self.metadata_code, "custom")
        set_bits = sum(value.bit_count() for value in self._storage)
        return f"<MeshCube {self.size}^3 type={kind} set_bits={set_bits}>"


CellCube = MeshCube


def demo() -> None:
    cube = MeshCube()
    cube.store(b"Mesh", metadata_code=0x5)
    print(cube)
    print("capacity:", cube.capacity_bytes(), "bytes")
    print("payload loaded:", cube.load())


if __name__ == "__main__":
    demo()


__all__ = ["CellCube", "CorruptCubeError", "MeshCube", "META_CODES", "OperationRecord"]
