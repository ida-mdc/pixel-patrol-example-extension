from __future__ import annotations

from typing import Callable, Dict, Optional

import numpy as np

from pixel_patrol_base.core.contracts import ChunkKind
from pixel_patrol_base.core.record import Record
from pixel_patrol_base.core.specs import RecordSpec


class TomatoRipenessProcessor:
    """Counts unripe (green), mid-ripe (orange), and ripe (red) tomato pixels."""

    NAME = "tomato-ripeness"
    DESCRIPTION = "Counts tomato pixels by ripeness category."

    # Most metric processors use ChunkKind.LEAF (one slice/channel at a time).
    # We use MEMORY here so all RGB channels stay together in each chunk.
    CHUNK_KIND = ChunkKind.MEMORY
    # Only run on intensity RGB images (skips grayscale/non-RGB records cleanly).
    INPUT = RecordSpec(axes={"X", "Y"}, kinds={"intensity"}, capabilities={"rgb:C"})
    OUTPUT = "features"

    OUTPUT_SCHEMA = {
        "n_unripe_pixels": int,
        "n_midripe_pixels": int,
        "n_ripe_pixels": int,
        "n_tomato_pixels": int,
    }
    OUTPUT_SCHEMA_PATTERNS = []
    OUTPUT_SCHEMA_DESCRIPTIONS = {
        "n_unripe_pixels": "Number of unripe green tomato pixels.",
        "n_midripe_pixels": "Number of mid-ripe orange tomato pixels.",
        "n_ripe_pixels": "Number of ripe red tomato pixels.",
        "n_tomato_pixels": "Total number of classified tomato pixels.",
    }

    def run_chunk(self, record: Record) -> Dict:
        arr = (
            record.data.compute()
            if hasattr(record.data, "compute")
            else np.asarray(record.data)
        )
        c_ax = record.dim_order.index("C")
        if arr.shape[c_ax] < 3:
            return {}

        red = np.take(arr, 0, axis=c_ax).astype(np.float32)
        green = np.take(arr, 1, axis=c_ax).astype(np.float32)
        blue = np.take(arr, 2, axis=c_ax).astype(np.float32)

        # Identify tomato-like pixels and classify by dominant color.
        tomato_mask = (red > 120) & (red > blue)
        unripe_count = int(np.sum(tomato_mask & (green > red)))
        midripe_count = int(np.sum(tomato_mask & (green <= red) & (green > 0.45 * red)))
        ripe_count = int(np.sum(tomato_mask & (green <= 0.45 * red)))

        return {
            "n_unripe_pixels": unripe_count,
            "n_midripe_pixels": midripe_count,
            "n_ripe_pixels": ripe_count,
            "n_tomato_pixels": unripe_count + midripe_count + ripe_count,
        }

    def get_aggregation(self, col: str) -> Optional[Callable]:
        if col not in self.OUTPUT_SCHEMA:
            return None
        # Pixel counts are independent per pixel, so chunk counts simply add up.
        return lambda rows, g_dims: sum(row[col] for row in rows)
