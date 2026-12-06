"""Render signed measurements at single positions or across intervals as SVG."""

import argparse
import csv
import math
import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class Observation:
    start: int
    end: int
    effect: float
    p: float


def read_csv(stream):
    table = csv.DictReader(stream)
    if sorted(table.fieldnames or []) != ["effect", "p", "position"]:
        raise ValueError("Expected exactly three columns: position, effect, p")
    rows = []
    for row in table:
        try:
            if None in row or None in row.values():
                raise ValueError("wrong number of fields")
            match = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", row["position"].strip())
            if not match:
                raise ValueError("use a position like 21 or an interval like 21-24")
            start = int(match[1])
            end = int(match[2] or match[1])
            if not 1 <= start <= end <= 1_000_000_000:
                raise ValueError("positions must increase within 1 to 1000000000")
            effect, p = float(row["effect"]), float(row["p"])
            if not math.isfinite(effect) or abs(effect) > 1e100:
                raise ValueError("expected a finite effect with magnitude at most 1e100")
            if not 0 < p <= 1:
                raise ValueError("p must be a probability in (0, 1]")
            rows.append(Observation(start, end, effect, p))
        except ValueError as exc:
            raise ValueError(f"CSV line {table.line_num}: {exc}") from exc
    if not rows:
        raise ValueError("No measurements in the input")
    return rows


def color(p):
    # Interpolate from pale blue to deep indigo on a capped log scale.
    t = min(1, -math.log10(p) / 4)
    light, dark = (99, 181, 203), (61, 37, 163)
    return "#" + "".join(f"{round(a + (b-a)*t):02x}" for a, b in zip(light, dark))


def render(rows, *, length=None, min_effect=0, max_p=1):
    if not rows:
        raise ValueError("Need at least one observation")
    last = max(r.end for r in rows)
    length = last if length is None else length
    if not last <= length <= 1_000_000_000:
        raise ValueError("Length must cover every input position and be at most 1000000000")
    if not math.isfinite(min_effect) or min_effect < 0 or not 0 < max_p <= 1:
        raise ValueError("Require a nonnegative finite effect cutoff and 0 < max-p <= 1")
    keep = [r for r in rows if abs(r.effect) >= min_effect and r.p <= max_p]
    if not keep:
        raise ValueError("No observations pass these filters")

    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1100",
                     height="510", viewBox="0 0 1100 510", role="img",
                     attrib={"aria-labelledby": "heading detail", "font-family": "Arial, sans-serif"})
    ET.SubElement(svg, "title", id="heading").text = "Signed effects by position"
    ET.SubElement(svg, "desc", id="detail").text = (
        f"{len(keep)} of {len(rows)} measurements. Horizontal bars span possible positions. "
        "Darker markers indicate smaller supplied p-values."
    )

    def text(x, y, value, size=16, anchor="start", fill="#455474", weight="400"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), fill=fill, attrib={
            "font-size": str(size), "font-weight": weight, "text-anchor": anchor
        }).text = value

    def line(parent, x1, y1, x2, y2, ink, width):
        ET.SubElement(parent, "line", x1=f"{x1:.3f}", x2=f"{x2:.3f}",
                      y1=f"{y1:.3f}", y2=f"{y2:.3f}", stroke=ink,
                      attrib={"stroke-width": str(width), "stroke-linecap": "round"})

    ET.SubElement(svg, "rect", width="1100", height="510", fill="#f8faff", rx="24")
    text(42, 53, "Signed effects by position", 30, fill="#142241", weight="600")
    text(43, 84, f"{len(keep)} of {len(rows)} observations shown")
    text(628, 46, "p-value", weight="600")
    for i, label in enumerate(["1", "0.1", "0.01", "0.001", "≤0.0001"]):
        x = 730 + 71*i
        line(svg, x-24, 41, x+24, 41, color(10**(-i)), 7)
        text(x, 70, label, 14, "middle")

    peak = max(abs(r.effect) for r in keep) or 1
    left, right, zero = 94, 1044, 255

    def x_at(position):
        return (left+right)/2 if length == 1 else left+(right-left)*(position-1)/(length-1)

    text(42, 121, "Effect", weight="600")
    for n in range(-2, 3):
        y = zero - n*61
        line(svg, left, y, right, y, "#8492af" if n == 0 else "#dce2ef", 1.4 if n == 0 else 1)
        text(left-15, y+5, f"{peak*n/2:.3g}", 15, "end")
    for position in sorted({1 + round((length-1)*i/8) for i in range(9)}):
        text(x_at(position), 408, str(position), 14, "middle")
    text((left+right)/2, 442, "Position", 17, "middle", weight="600")
    text(43, 482, "A dot marks a position or an interval midpoint. A horizontal bar spans the reported interval.", 15)

    # Draw shorter stems last so their endpoints are visible at repeated positions.
    for r in sorted(keep, key=lambda item: -abs(item.effect)):
        x = x_at((r.start+r.end)/2)
        y = zero - 122*(r.effect/peak)
        ink = color(r.p)
        group = ET.SubElement(svg, "g", attrib={"class": "observation"})
        label = str(r.start) if r.start == r.end else f"{r.start}-{r.end}"
        ET.SubElement(group, "title").text = f"Position {label}, effect {r.effect}, p = {r.p}"
        line(group, x, zero, x, y, ink, 2.8)
        if r.start != r.end:
            line(group, x_at(r.start), y, x_at(r.end), y, ink, 3.5)
        ET.SubElement(group, "circle", cx=f"{x:.3f}", cy=f"{y:.3f}", r="4.8",
                      fill=ink, stroke="#f8faff", attrib={"stroke-width": "1"})
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("svg", type=Path, help="new output file")
    parser.add_argument("--length", type=int, help="last position on the axis")
    parser.add_argument("--min-effect", type=float, default=0, help="inclusive absolute effect cutoff")
    parser.add_argument("--max-p", type=float, default=1, help="inclusive raw p-value cutoff")
    args = parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as source:
            chart = render(read_csv(source), length=args.length,
                           min_effect=args.min_effect, max_p=args.max_p)
        with args.svg.open("x", encoding="utf-8", newline="\n") as output:
            output.write(chart)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
