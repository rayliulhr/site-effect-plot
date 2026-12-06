import io
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from site_plot import color, read_csv, render


def parse(body):
    return read_csv(io.StringIO("position,effect,p\n" + body))


def marks(svg):
    return ET.fromstring(svg).findall("{*}g")


class PlotTests(unittest.TestCase):
    def test_preview_reproduces(self):
        examples = Path(__file__).parent / "examples"
        with (examples / "synthetic.csv").open() as source:
            self.assertEqual(render(read_csv(source), length=121),
                             (examples / "preview.svg").read_text(encoding="utf-8"))

    def test_interval_preserves_sign_and_midpoint(self):
        group, = marks(render(parse("2-3,1.5,.02"), length=4))
        stem, span = group.findall("{*}line")
        self.assertLess(float(stem.get("y2")), float(stem.get("y1")))
        self.assertEqual(float(stem.get("x1")), 569)
        self.assertLess(float(span.get("x1")), float(span.get("x2")))

    def test_duplicates_and_missing_positions(self):
        self.assertEqual(len(marks(render(parse("1,2,.1\n1,-1,.1"), length=50))), 2)

    def test_inclusive_filters(self):
        data = parse("1,-1,.05\n2,0,.05\n3,1,.06")
        self.assertEqual(len(marks(render(data, min_effect=1, max_p=.05))), 1)
        with self.assertRaises(ValueError):
            render(data, min_effect=2)

    def test_zero_only_single_position(self):
        mark, = marks(render(parse("1,0,1")))
        self.assertEqual(mark.find("{*}circle").get("cy"), "255.000")

    def test_invalid_input(self):
        for row in ["", "2-1,1,.01", "0,0,.5", "1,nan,.1", "1,inf,1", "1,0,0",
                    "1,1,1.1", "1,2", "1,2,.5,extra", "x7,2,.1"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse(row)

    def test_axis_must_cover_even_filtered_input(self):
        with self.assertRaises(ValueError):
            render(parse("3,1,.05\n5,0,1"), length=4, max_p=.1)

    def test_color_saturates(self):
        self.assertEqual(color(.0001), color(.000001))
        self.assertNotEqual(color(.01), color(1))


if __name__ == "__main__":
    unittest.main()
