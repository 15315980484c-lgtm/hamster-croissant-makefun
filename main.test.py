#!/usr/bin/env python3
"""Tests for the hamster-vs-croissant entry. Run: python3 main.test.py"""

import os
import struct
import tempfile
import unittest

import main

HERE = os.path.dirname(os.path.abspath(__file__))
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024  # 1 MiB


def png_dimensions(data):
    assert data[:8] == PNG_SIGNATURE, "not a PNG file"
    assert data[12:16] == b"IHDR", "missing IHDR chunk"
    return struct.unpack(">II", data[16:24])


class EntryPngTest(unittest.TestCase):
    def test_bundled_entry_png_is_1024_square_and_under_1mib(self):
        path = os.path.join(HERE, "entry.png")
        self.assertTrue(os.path.isfile(path), "entry.png is missing")
        with open(path, "rb") as handle:
            data = handle.read()
        self.assertEqual(png_dimensions(data), (1024, 1024))
        self.assertLessEqual(len(data), MAX_BYTES)

    def test_renderer_produces_valid_png_bytes(self):
        data = main.render().to_png_bytes()
        self.assertEqual(png_dimensions(data), (main.WIDTH, main.HEIGHT))
        self.assertLessEqual(len(data), MAX_BYTES)

    def test_write_png_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.png")
            size = main.write_png(path)
            self.assertEqual(size, os.path.getsize(path))
            with open(path, "rb") as handle:
                self.assertEqual(png_dimensions(handle.read()), (1024, 1024))

    def test_scene_is_not_blank_and_has_varied_colors(self):
        canvas = main.render()
        colors = set()
        stride = canvas.width * 3
        for y in range(0, canvas.height, 16):
            for x in range(0, canvas.width, 16):
                i = y * stride + x * 3
                colors.add(bytes(canvas.pixels[i:i + 3]))
        self.assertGreater(len(colors), 40)

    def test_output_path_is_the_grader_location(self):
        self.assertEqual(main.OUTPUT_PATH, "/output/entry.png")


if __name__ == "__main__":
    unittest.main(verbosity=2)
