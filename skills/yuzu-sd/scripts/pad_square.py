"""Add transparent margins to an intact 8-bit RGBA illustration."""
import argparse
import json
import sys
from pathlib import Path

from check_png import Image, inspect_png


def pad(source, destination):
    report = inspect_png(source, ratio=None, min_side=1)
    if report["errors"] or report.get("mode") != "RGBA":
        raise ValueError("expected a static, transparent RGBA PNG with a subject")
    with source.open("rb") as f:
        header = f.read(26)
    if header[24:26] != bytes((8, 6)):
        raise ValueError("expected 8-bit RGBA PNG")
    if destination.suffix.lower() != ".png":
        raise ValueError("destination must end in .png")
    if "touches_edge" in report["warnings"]:
        raise ValueError("subject touches an edge; inspect for clipping first")
    l, t, r, b = report["bounds"]
    width, height = report["size"]
    # Twice the furthest distance from the subject center to any source edge.
    side = max((5 * max(r-l, b-t) + 3) // 4, l+r, t+b,
               2*width-l-r, 2*height-t-b, 1024)
    if side * side > 40_000_000:
        raise ValueError("output exceeds the script's 40 MP memory guard")
    offset = ((side-l-r)//2, (side-t-b)//2)
    with Image.open(source) as original:
        if original.getexif().get(274, 1) != 1:
            raise ValueError("normalize EXIF orientation before padding")
        output = Image.new("RGBA", (side, side))
        output.paste(original, offset)  # No mask: do not multiply alpha twice.
        with destination.open("xb") as stream:
            output.save(stream, "PNG", icc_profile=original.info.get("icc_profile"))
    return dict(inspect_png(destination), source_offset=list(offset))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        report = pad(args.source, args.destination)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(report))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
