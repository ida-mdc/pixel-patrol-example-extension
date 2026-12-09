import json
from pathlib import Path

import numpy as np

from pixel_patrol_base.core.record import record_from
from pixel_patrol_base.core.specs import is_record_matching_processor

from pixel_patrol_tomato.plugin_registry import get_viewer_extension_dir
from pixel_patrol_tomato.tomato_npz_loader import TomatoLoader
from pixel_patrol_tomato.tomato_ripeness_processor import TomatoRipenessProcessor

SAMPLE_NPZ = Path(__file__).resolve().parents[1] / "data" / "greenhouse" / "tomato_summer.npz"


# ── Loader ───────────────────────────────────────────────────────────────────


def test_loader_header_matches_load():
    loader = TomatoLoader()
    header = loader.read_header(SAMPLE_NPZ)
    record = loader.load(SAMPLE_NPZ)

    assert header.shape == record.data.shape
    assert header.dtype == record.data.dtype
    assert header.dim_order == record.dim_order == "YXC"
    assert record.kind == "intensity"
    assert "rgb:C" in record.capabilities
    assert record.meta["season"] == "summer"


def test_schemas_have_matching_descriptions():
    for plugin in (TomatoLoader, TomatoRipenessProcessor):
        assert set(plugin.OUTPUT_SCHEMA) == set(plugin.OUTPUT_SCHEMA_DESCRIPTIONS)


# ── Processor ────────────────────────────────────────────────────────────────


def test_processor_input_spec_filters_non_rgb():
    proc = TomatoRipenessProcessor()
    rgb = record_from(
        np.zeros((4, 4, 3), dtype=np.uint8),
        {"dim_order": "YXC", "channel_names": ["R", "G", "B"]},
        kind="intensity",
    )
    gray = record_from(np.zeros((4, 4), dtype=np.uint8), {"dim_order": "YX"}, kind="intensity")

    assert is_record_matching_processor(rgb, proc.INPUT)
    assert not is_record_matching_processor(gray, proc.INPUT)


def test_processor_counts_and_respects_dim_order():
    proc = TomatoRipenessProcessor()
    # 2x2 RGB image: 1 unripe, 1 midripe, 1 ripe, 1 green background pixel.
    yxc = np.array(
        [
            [[155, 190, 60], [235, 140, 30]],
            [[220, 40, 30], [65, 105, 45]],
        ],
        dtype=np.uint8,
    )
    meta = {"dim_order": "YXC", "channel_names": ["R", "G", "B"]}
    expected = {
        "n_unripe_pixels": 1,
        "n_midripe_pixels": 1,
        "n_ripe_pixels": 1,
        "n_tomato_pixels": 3,
    }

    assert proc.run_chunk(record_from(yxc, meta, kind="intensity")) == expected

    # Same pixels transposed to CYX must produce the exact same counts.
    cyx = np.transpose(yxc, (2, 0, 1))
    cyx_meta = {"dim_order": "CYX", "channel_names": ["R", "G", "B"]}
    assert proc.run_chunk(record_from(cyx, cyx_meta, kind="intensity")) == expected


def test_processor_aggregation():
    proc = TomatoRipenessProcessor()
    rows = [{"n_unripe_pixels": 2, "n_midripe_pixels": 3, "n_ripe_pixels": 4, "n_tomato_pixels": 9}] * 2

    for col in proc.OUTPUT_SCHEMA:
        agg = proc.get_aggregation(col)
        assert agg is not None
        assert agg(rows, {}) == 2 * rows[0][col]
    assert proc.get_aggregation("unknown_col") is None


# ── Viewer manifest ──────────────────────────────────────────────────────────


def test_viewer_manifest_plugins_exist():
    viewer_dir = get_viewer_extension_dir()
    manifest = json.loads((viewer_dir / "extension.json").read_text())

    assert manifest["plugins"]
    for rel_path in manifest["plugins"]:
        assert (viewer_dir / rel_path).is_file()
