# Image Size Converter

Reduces JPEG file size (e.g. 19MB Sony raw → 2MB) while preserving visual clarity.

## Setup (uv)

```bash
uv sync
```

## Usage

**Compress to ~2MB (default):**
```bash
uv run compress_image.py SNJ04320.JPG
```

**Compress to ~1MB:**
```bash
uv run compress_image.py SNJ04320.JPG -t 1
```

**Custom output path:**
```bash
uv run compress_image.py SNJ04320.JPG -o output/small.jpg -t 2
```

**Batch: compress all photos in a directory** (creates `compressed` subfolder):
```bash
uv run compress_image.py 101MSDCF -t 2
uv run compress_image.py D:\photos\wedding -t 1 -o D:\output
```

**Options:**
- `-t, --target`   Target size in MB (default: 2)
- `-o, --output`   Output path. File: output path. Dir: output folder (default: `input/compressed`)
- `--max-quality`  Max JPEG quality 0–100 (default: 92)
- `--min-quality`  Min quality for search (default: 60)
- `--no-exif`      Strip EXIF metadata

## How it works

- Uses binary search on JPEG quality to hit target size
- Falls back to gentle resize (85% or 70%) if quality alone is not enough
- Keeps subsampling 4:4:4 and progressive encoding for clarity
- Preserves EXIF by default
