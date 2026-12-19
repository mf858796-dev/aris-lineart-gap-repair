"""Remove redundant collinear vertices from internally generated centerline SVG."""

import xml.etree.ElementTree as ET

from repair import export_svg

SVG = "http://www.w3.org/2000/svg"


def corners(points):
    """Keep both ends of every maximal run of equal unit steps."""
    yield points[0]
    for prev, cur, nxt in zip(points, points[1:], points[2:]):
        if (cur[0] - prev[0], cur[1] - prev[1]) != (nxt[0] - cur[0], nxt[1] - cur[1]):
            yield cur
    yield points[-1]


def compact_svg(mask, path):
    count = export_svg(mask, path)
    ET.register_namespace("", SVG)
    root = ET.parse(path)
    before = after = 0
    for element in root.iter(f"{{{SVG}}}polyline"):
        pts = [tuple(map(float, p.split(","))) for p in element.get("points").split()]
        reduced = list(corners(pts))
        before += len(pts)
        after += len(reduced)
        element.set("points", " ".join(f"{x},{y}" for x, y in reduced))
    root.write(path, encoding="utf-8", xml_declaration=True)
    return {"polylines": count, "vertices_before": before, "vertices_after": after}
