#!/usr/bin/env python3
"""
Image size converter - reduces JPEG file size while preserving visual clarity.
Uses quality tuning and optional resize to hit target size (e.g. 19MB → 2MB).
"""

import argparse
import io
import sys
from pathlib import Path

from PIL import Image

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def get_file_size_mb(path: Path) -> float:
    """Return file size in megabytes."""
    return path.stat().st_size / (1024 * 1024)


def compress_image(
    input_path: Path,
    output_path: Path | None = None,
    target_mb: float = 2.0,
    max_quality: int = 92,
    min_quality: int = 60,
    preserve_exif: bool = True,
) -> Path:
    """
    Compress JPEG to target size (MB) while preserving clarity.
    Uses binary search on quality; optionally resizes if needed.
    """
    output_path = output_path or input_path.with_stem(
        f"{input_path.stem}_compressed"
    ).with_suffix(input_path.suffix.lower())

    img = Image.open(input_path).convert("RGB")
    exif = img.getexif() if preserve_exif else None

    target_bytes = int(target_mb * 1024 * 1024)

    def save_at_quality(quality: int, scale: float = 1.0) -> int:
        """Save to buffer, return size in bytes."""
        w, h = img.size
        if scale < 1.0:
            new_w = max(1, int(w * scale))
            new_h = max(1, int(h * scale))
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        else:
            resized = img

        buf = io.BytesIO()
        save_kwargs: dict = {
            "format": "JPEG",
            "quality": quality,
            "optimize": True,
            "progressive": True,
            "subsampling": 0,  # 4:4:4 - best chroma, preserves clarity
        }
        if exif:
            save_kwargs["exif"] = exif

        resized.save(buf, **save_kwargs)
        return buf.tell()

    # Binary search for quality that hits target; fallback to resize if needed
    best_quality = min_quality
    best_scale = 1.0
    scales = [1.0, 0.85, 0.7, 0.55]  # Full size first, then progressive resize

    for scale in scales:
        lo, hi = min_quality, max_quality
        found_quality = None
        for _ in range(12):  # Enough iterations for convergence
            if lo > hi:
                break
            mid = (lo + hi) // 2
            size = save_at_quality(mid, scale)
            if size <= target_bytes:
                found_quality = mid
                best_scale = scale
                lo = mid + 1
            else:
                hi = mid - 1

        if found_quality is not None:
            best_quality = found_quality
            break

    # Final save to disk
    w, h = img.size
    if best_scale < 1.0:
        new_w = max(1, int(w * best_scale))
        new_h = max(1, int(h * best_scale))
        final_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    else:
        final_img = img

    save_kwargs = {
        "format": "JPEG",
        "quality": best_quality,
        "optimize": True,
        "progressive": True,
        "subsampling": 0,
    }
    if exif:
        save_kwargs["exif"] = exif

    final_img.save(output_path, **save_kwargs)

    size_mb = get_file_size_mb(output_path)
    print(
        f"Saved: {output_path.name} | {size_mb:.2f} MB | "
        f"quality={best_quality}, scale={best_scale:.0%}"
    )
    return output_path


def compress_directory(
    input_dir: Path,
    output_dir: Path | None = None,
    target_mb: float = 2.0,
    max_quality: int = 92,
    min_quality: int = 60,
    preserve_exif: bool = True,
    skip_existing: bool = False,
) -> list[Path]:
    """Compress all images in directory to output_dir/compressed/."""
    output_dir = output_dir or input_dir / "compressed"
    output_dir.mkdir(parents=True, exist_ok=True)

    images = [
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    ]
    if not images:
        print(f"No images found in {input_dir}", file=sys.stderr)
        return []

    if skip_existing:
        before = len(images)
        images = [p for p in images if not (output_dir / p.name).exists()]
        if before > len(images):
            print(f"Skipping {before - len(images)} already compressed")

    print(f"Compressing {len(images)} image(s) to {output_dir} (target: {target_mb} MB)")
    results = []
    for i, path in enumerate(sorted(images), 1):
        out_path = output_dir / path.name
        try:
            compress_image(
                path,
                output_path=out_path,
                target_mb=target_mb,
                max_quality=max_quality,
                min_quality=min_quality,
                preserve_exif=preserve_exif,
            )
            results.append(out_path)
        except Exception as e:
            print(f"Error {path.name}: {e}", file=sys.stderr)
    print(f"Done: {len(results)}/{len(images)} compressed")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reduce JPEG file size while preserving visual clarity"
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Input image file or directory containing photos",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output path (file) or output folder (dir). For dir: creates 'compressed' subfolder.",
    )
    parser.add_argument(
        "-t", "--target",
        type=float,
        default=2.0,
        help="Target size in MB (default: 2)",
    )
    parser.add_argument(
        "--max-quality",
        type=int,
        default=92,
        help="Max JPEG quality 0-100 (default: 92)",
    )
    parser.add_argument(
        "--min-quality",
        type=int,
        default=60,
        help="Min JPEG quality for search (default: 60)",
    )
    parser.add_argument(
        "--no-exif",
        action="store_true",
        help="Strip EXIF metadata",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip files already in output (resume/continue)",
    )
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.input.is_dir():
        output_dir = args.output or (args.input / "compressed")
        compress_directory(
            args.input,
            output_dir=output_dir,
            target_mb=args.target,
            max_quality=args.max_quality,
            min_quality=args.min_quality,
            preserve_exif=not args.no_exif,
            skip_existing=args.skip_existing,
        )
    else:
        compress_image(
            args.input,
            output_path=args.output,
            target_mb=args.target,
            max_quality=args.max_quality,
            min_quality=args.min_quality,
            preserve_exif=not args.no_exif,
        )


if __name__ == "__main__":
    main()
