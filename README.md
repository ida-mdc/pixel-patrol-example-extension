# PixelPatrol Example Extension

<img src="assets/tomato.png" alt="A happy little cartoon tomato" width="160" align="right">

A minimal template for writing a PixelPatrol extension, using a tiny synthetic **Tomato Harvest** dataset.

It includes all three extension types: a **loader**, a **processor**, and two **viewer widgets**. They are completely independent, so in your own package you can keep just the piece you need and delete the rest.

<br clear="right">

```
pixel-patrol-example-extension/
├── src/
│   └── pixel_patrol_tomato/
│       ├── tomato_npz_loader.py         # custom loader
│       ├── tomato_ripeness_processor.py # custom processor
│       ├── plugin_registry.py           # entry points for PixelPatrol
│       └── viewer/                      # custom viewer widgets + extension.json
├── make_dataset.py                      # generates the toy .npz files
├── create_and_show_report.py            # runs the full pipeline and opens the viewer
└── pyproject.toml
```

---

## Run it locally

PixelPatrol discovers extensions via Python entry points, so this package must be installed in the **same environment** as `pixel_patrol_base`.

**Fresh setup (with [uv](https://docs.astral.sh/uv/)):**

```sh
uv sync
uv run python create_and_show_report.py
```

**Into an existing PixelPatrol environment:**

```sh
uv pip install -e .
python create_and_show_report.py
```

The script generates the toy dataset if `data/` is missing, processes it with the custom loader and processor, writes `out/report.parquet`, and opens the viewer at `http://127.0.0.1:8052` with the custom widgets loaded automatically.

---

## What's inside

### Loader ([`tomato_npz_loader.py`](src/pixel_patrol_tomato/tomato_npz_loader.py))

Write a loader when PixelPatrol can't read your file format or you want custom metadata extraction.

`TomatoLoader` (`NAME = "tomato"`) implements the `PixelPatrolLoader` `typing.Protocol` from `pixel_patrol_base.core.contracts` (no base class or inheritance needed):

- `read_header(path)` reads only the `.npy` header inside the `.npz` zip so file scanning stays fast without loading pixels.
- `load(path)` reads the 32x32 RGB array and its `season` metadata, sets `dim_order="YXC"` and `channel_names=["R", "G", "B"]`, and returns `record_from(..., kind="intensity")`. Setting `kind="intensity"` lets PixelPatrol's built-in processors (basic stats, histograms, thumbnails) run automatically alongside custom ones.

A couple of useful notes when writing your own:
- `dim_order` must be accurate; `shape`, `dtype`, `ndim`, `num_pixels`, and filesystem columns are filled in automatically by the pipeline.
- `OUTPUT_SCHEMA` is for documentation only. Any extra keys in `meta` still make it into the report table.

### Processor ([`tomato_ripeness_processor.py`](src/pixel_patrol_tomato/tomato_ripeness_processor.py))

Write a processor to compute custom metrics on images from any loader.

`TomatoRipenessProcessor` (`NAME = "tomato-ripeness"`) implements `PixelPatrolProcessor`:

- Declares `INPUT = RecordSpec(axes={"X", "Y"}, kinds={"intensity"}, capabilities={"rgb:C"})`, so it runs on any intensity RGB image without knowing anything about `TomatoLoader`.
- Uses `ChunkKind.MEMORY` so R, G, and B channels stay together in each chunk (most metric processors use `ChunkKind.LEAF` for one slice/channel at a time) and looks up the channel axis via `record.dim_order.index("C")`.
- Adds four integer columns: `n_unripe_pixels`, `n_midripe_pixels`, `n_ripe_pixels`, and `n_tomato_pixels`, summed across chunks in `get_aggregation()`.

### Viewer widgets ([`src/pixel_patrol_tomato/viewer/`](src/pixel_patrol_tomato/viewer/))

Write viewer widgets to add custom plots or checks to the browser report. This package ships two, both grouped under `"Tomato Harvest"` in the sidebar:

- [`plugin_tomato_pixel_count.js`](src/pixel_patrol_tomato/viewer/plugin_tomato_pixel_count.js) (*Tomato Coverage*): plots average `n_tomato_pixels` per `season` colored by the active group, and displays a warning banner and overview badge when any image has zero tomato pixels.
- [`plugin_tomato_ripeness.js`](src/pixel_patrol_tomato/viewer/plugin_tomato_ripeness.js) (*Tomato Ripeness*): plots unripe, midripe, and ripe pixel shares per `season` as 100%-stacked bars, with one subplot per group.

Each widget is a standard ES module exporting a default object with `id`, `label`, `requires(schema)` (hides the widget when its columns aren't in the report), `render(container, ctx)`, and optional `overviewMessage` / `overviewPlot` hooks. Widgets query the DuckDB table `pp_data` via `ctx.queryRows(...)` and plot with `ctx.plot` or global `window.Plotly`.

[`extension.json`](src/pixel_patrol_tomato/viewer/extension.json) lists the plugin files explicitly so the extension works both locally and on static hosts like GitHub Pages (local `serve_viewer` also supports `"auto_detect": true`).

For the full widget API, `ctx` reference, and manifest options, see the [PixelPatrol viewer README](https://github.com/ida-mdc/pixel-patrol/blob/main/viewer/README.md).

---

## How PixelPatrol discovers the extension

Two files wire everything up:

1. Entry points in [`pyproject.toml`](pyproject.toml):

   ```toml
   [project.entry-points."pixel_patrol.loader_plugins"]
   my_extension_loaders = "pixel_patrol_tomato.plugin_registry:register_loader_plugins"

   [project.entry-points."pixel_patrol.processor_plugins"]
   my_extension_processors = "pixel_patrol_tomato.plugin_registry:register_processor_plugins"

   [project.entry-points."pixel_patrol.viewer_extensions"]
   my_extension_viewer = "pixel_patrol_tomato.plugin_registry:get_viewer_extension_dir"
   ```

2. Functions in [`plugin_registry.py`](src/pixel_patrol_tomato/plugin_registry.py):

   ```python
   from pathlib import Path
   from pixel_patrol_tomato.tomato_npz_loader import TomatoLoader
   from pixel_patrol_tomato.tomato_ripeness_processor import TomatoRipenessProcessor

   def register_loader_plugins():
       return [TomatoLoader]

   def register_processor_plugins():
       return [TomatoRipenessProcessor]

   def get_viewer_extension_dir():
       return Path(__file__).parent / "viewer"
   ```

Only include the entry-point groups and functions for the parts you actually ship. Loader and processor hooks return a list of **classes** (not instances); the viewer hook returns the `Path` containing `extension.json`.

---

## Using this as a template

1. Copy this repository and rename the package and metadata in `pyproject.toml`.
2. Keep only the entry-point groups and files you need (loader, processor, and/or `viewer/`).
3. Replace the tomato loader, processor, and JS widgets with your own.
4. Test end to end on a small sample dataset with `create_and_show_report.py`.

If you plan to share your extension, use a permissive license (like MIT, matching PixelPatrol) with a `LICENSE` file declared in `pyproject.toml`. See the [Extensions docs](https://pixelpatrol.app/docs/extensions/#licensing) for license and dependency guidance, and the [PixelPatrol docs](https://pixelpatrol.app/docs/) and [tutorials](https://pixelpatrol.app/docs/tutorials/) for full protocol details.
