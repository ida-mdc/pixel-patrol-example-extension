import zipfile
from pathlib import Path
from typing import Any, Dict, Iterator, List, Set, Tuple

import numpy as np
from numpy.lib import format as npy_format

from pixel_patrol_base.core.contracts import FileInfo
from pixel_patrol_base.core.record import Record, record_from


class TomatoLoader:
    """Reads a tomato RGB image and its season metadata from an NPZ file."""

    NAME = "tomato"
    DESCRIPTION = "Reads tomato RGB images and season metadata from NPZ files."

    SUPPORTED_EXTENSIONS: Set[str] = {"npz"}
    FOLDER_EXTENSIONS: Set[str] = set()
    CONTAINER_EXTENSIONS: Set[str] = set()

    OUTPUT_SCHEMA: Dict[str, Any] = {"season": str}
    OUTPUT_SCHEMA_PATTERNS: List[tuple] = []
    OUTPUT_SCHEMA_DESCRIPTIONS: Dict[str, str] = {
        "season": "Season associated with the tomato image.",
    }

    def is_folder_supported(self, path: Path) -> bool:
        # Return True only for folder-based datasets (e.g. .zarr) treated as one image.
        return False

    def read_header(self, file_path: Path) -> FileInfo:
        # Read only the .npy header - no pixels loaded (keeps file scanning & chunk planning fast).
        with zipfile.ZipFile(file_path) as zf, zf.open("image.npy") as f:
            version = npy_format.read_magic(f)
            read_hdr = (
                npy_format.read_array_header_1_0
                if version == (1, 0)
                else npy_format.read_array_header_2_0
            )
            shape, _, dtype = read_hdr(f)
        return FileInfo(shape=shape, dtype=dtype, dim_order="YXC")

    def load(self, file_path: Path) -> Record:
        with np.load(file_path, allow_pickle=False) as data:
            pixels = data["image"]
            season = str(data["season"].item())

        # Our .npz format is always YXC RGB; other formats typically read dim_order / channel_names from file metadata.
        # channel_names=["R", "G", "B"] tells record_from() this is an RGB image (rgb:C).
        meta = {"season": season, "dim_order": "YXC", "channel_names": ["R", "G", "B"]}
        # kind="intensity" lets built-in processors (stats, histogram, thumbnail) run automatically.
        return record_from(pixels, meta, kind="intensity")

    def load_range(self, file_path: Path, start: int, stop: int) -> Iterator[Tuple[str, Record]]:
        # Required by PixelPatrolLoader; only called for multi-image containers (FileInfo.n_images > 1).
        raise NotImplementedError("tomato is not a container format")
