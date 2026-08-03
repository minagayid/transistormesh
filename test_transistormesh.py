import unittest

from transistormesh import CellCube, CorruptCubeError, META_CODES, MeshCube


class MeshCubeTests(unittest.TestCase):
    def test_round_trip_preserves_payload_and_metadata(self):
        cube = MeshCube(size=8)

        cube.store(b"Mesh", metadata_code=0x5)

        self.assertEqual(cube.load(), b"Mesh")
        self.assertEqual(cube.metadata_code, 0x5)
        self.assertEqual(cube.capacity_bytes(), 56)

    def test_capacity_boundary_accepts_the_last_payload_byte(self):
        cube = MeshCube(size=8)
        payload = bytes(range(cube.capacity_bytes()))

        cube.store(payload)

        self.assertEqual(cube.load(), payload)

    def test_odd_payload_lengths_are_independent_of_metadata_code(self):
        for metadata_code in META_CODES:
            for length in (0, 1, 3, 55, 56):
                cube = MeshCube(size=8)
                payload = bytes([length]) * length

                cube.store(payload, metadata_code=metadata_code)

                self.assertEqual(cube.load(), payload)

    def test_invalid_cells_and_values_are_rejected(self):
        cube = MeshCube(size=8)

        with self.assertRaises(IndexError):
            cube.write_bit(8, 0, 0, 1)
        with self.assertRaises(ValueError):
            cube.write_bit(0, 0, 0, 2)
        with self.assertRaises(ValueError):
            MeshCube(size=7)

    def test_xor_is_local_and_records_a_replayable_operation(self):
        left = MeshCube(size=8)
        right = MeshCube(size=8)
        left.store(b"\x0f\xf0")
        right.store(b"\xf0\x0f")

        result = left.compute("xor", right)

        self.assertEqual(result.load(), b"\xff\xff")
        self.assertEqual(left.load(), b"\x0f\xf0")
        self.assertEqual(right.load(), b"\xf0\x0f")
        self.assertEqual(result.operation_log[-1].operation, "xor")
        self.assertEqual(result.operation_log[-1].output_hash, result.payload_hash())
        self.assertTrue(result.operation_log[-1].replayable)

    def test_unary_not_preserves_payload_length(self):
        cube = MeshCube(size=8)
        cube.store(b"\x00\xaa")

        result = cube.compute("not")

        self.assertEqual(result.load(), b"\xff\x55")

    def test_serialization_round_trip_and_corruption_detection(self):
        cube = MeshCube(size=8)
        cube.store(b"portable")

        restored = MeshCube.from_bytes(cube.to_bytes())
        self.assertEqual(restored.load(), b"portable")
        corrupted = bytearray(cube.to_bytes())
        corrupted[MeshCube._SERIAL_HEADER.size + cube.size * cube.size // 8] ^= 0x01
        with self.assertRaises(CorruptCubeError):
            MeshCube.from_bytes(bytes(corrupted)).load()

    def test_serialization_rejects_truncation_trailing_data_and_bad_dimensions(self):
        cube = MeshCube(size=8)
        cube.store(b"portable")
        blob = cube.to_bytes()

        with self.assertRaises(CorruptCubeError):
            MeshCube.from_bytes(blob[:-1])
        with self.assertRaises(CorruptCubeError):
            MeshCube.from_bytes(blob + b"extra")
        invalid_dimension = MeshCube._SERIAL_HEADER.pack(MeshCube._SERIAL_MAGIC, 7, 43) + bytes(43)
        with self.assertRaises(CorruptCubeError):
            MeshCube.from_bytes(invalid_dimension)

    def test_legacy_cell_cube_name_remains_usable(self):
        cube = CellCube(size=16)
        cube.store(b"Mesh", lang=0x5)

        self.assertEqual(cube.load(), b"Mesh")
        self.assertEqual(cube.metadata_at(0, 0), 0x5)


if __name__ == "__main__":
    unittest.main()
