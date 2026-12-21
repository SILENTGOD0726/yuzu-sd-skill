"""Read-only checks for a single static illustration. No network or writes."""
import argparse
import json
import sys
import warnings
from pathlib import Path

try:
    from PIL import Image, UnidentifiedImageError
except ImportError:
    print(json.dumps({"error": "Pillow is required for PNG checks"}))
    sys.exit(2)


def ratio_value(value):
    if value == "any":
        return None
    try:
        x, y = map(int, value.split(":"))
        if min(x, y) < 1:
            raise ValueError
        return x, y
    except ValueError as exc:
        raise argparse.ArgumentTypeError("use positive W:H or any") from exc


def inspect_png(path, background="transparent", ratio=(1, 1),
                min_side=1024, framing=True):
    result = {"errors": [], "warnings": []}
    errors, notes = result["errors"], result["warnings"]
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as im:
            if im.format != "PNG":
                errors.append("not_png")
                return result
            im.verify()
        with Image.open(path) as im:
            if getattr(im, "n_frames", 1) != 1:
                errors.append("multiple_frames")
                return result
            width, height = im.size
            result.update(size=[width, height], mode=im.mode)
            if ratio and width * ratio[1] != height * ratio[0]:
                errors.append("wrong_aspect_ratio")
            if min(width, height) < min_side:
                errors.append("below_min_side")
            # Converting also respects PNG tRNS (palette, truecolor and grayscale).
            alpha = im.convert("RGBA").getchannel("A")
    counts = alpha.histogram()
    total = width * height
    result.update(transparent_pixels=counts[0], opaque_pixels=counts[255])
    if background == "opaque":
        if counts[255] != total:
            errors.append("not_opaque")
        return result
    if not counts[0]:
        errors.append("no_fully_transparent_pixels")
    elif counts[0] / total < 0.02:
        notes.append("little_transparent_space")
    if not counts[255]:
        notes.append("no_opaque_core")
    bounds = alpha.point([0] * 16 + [255] * 240).getbbox()
    if not bounds:
        errors.append("no_visible_subject")
        return result
    left, top, right, bottom = bounds
    margins = [left, top, width - right, height - bottom]
    span = max(right - left, bottom - top) / max(width, height)
    result.update(bounds=list(bounds), margins_ltrb=margins,
                  span_fraction=round(span, 5))
    if framing:
        if min(margins) == 0:
            notes.append("touches_edge")
        elif min(margins) < 0.03 * min(width, height):
            notes.append("narrow_margin")
        if not 0.75 <= span <= 0.85:
            notes.append("check_subject_scale")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--ratio", type=ratio_value, default="1:1")
    parser.add_argument("--min-side", type=int, default=1024)
    parser.add_argument("--background", choices=["transparent", "opaque"],
                        default="transparent")
    parser.add_argument("--no-framing", action="store_true")
    opt = parser.parse_args()
    if opt.min_side < 1:
        parser.error("--min-side must be positive")
    try:
        report = inspect_png(opt.image, opt.background, opt.ratio,
                             opt.min_side, not opt.no_framing)
    except (OSError, SyntaxError, ValueError, UnidentifiedImageError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        print(json.dumps({"error": type(exc).__name__}))
        return 2
    print(json.dumps(report))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
