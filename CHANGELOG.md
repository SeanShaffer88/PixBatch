# Changelog

## [Unreleased]

## [1.0.1] - 2026-12-18

### Added
-

### Changed
- Check the release version and changelog before packaging.

### Deprecated
-

### Removed
-

### Fixed
- Block image outputs that would overwrite a source file.
- Check glob destinations for collisions before writing any files in that step.
- Keep an existing output if image encoding fails.

### Security
-

## [1.0.0] - 2026-12-17

### Added
- `resize` command with contain, cover, and stretch fits, plus aspect-ratio keeping.
- `crop` command with box crop and crop-to-size by gravity (center, top, bottom, left, right).
- `convert` command for PNG, JPEG, WebP, BMP, and TIFF, with `--quality` for lossy formats and explicit `--format` winning over the file extension.
- `watermark` command with text, position, opacity, and size options.
- `thumb` command for square thumbnails (cover-crop, then resize).
- `info` command that prints format, size, and mode as JSON.
- `batch` command that runs JSON job files with glob inputs, one line per finished file, and stop-on-first-error.
- Correct image handling: EXIF orientation on load, RGBA flattened on white for JPEG, palette images supported.
- Global `--quiet` flag; plain error messages on stderr with non-zero exit codes.

### Changed
-

### Deprecated
-

### Removed
-

### Fixed
-

### Security
-
