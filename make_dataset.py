"""Generate the synthetic Tomato Harvest Helper dataset.

Creates 8 tiny 32x32 RGB `.npz` plant snapshots (greenhouse & outdoors across
four seasons), with green-yellow (unripe), orange (midripe), and red (ripe)
tomatoes plus `season` metadata for TomatoLoader and TomatoRipenessProcessor.

Run once to (re)create `data/`:

    uv run python make_dataset.py
"""

from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
IMAGE_SIZE = 32
SEED = 17

DESCRIPTION = (
    "A tiny tomato harvest helper: synthetic garden snapshots showing how "
    "tomato numbers and ripeness change with the season and growing environments."
)

# Distinct RGB ranges for the three ripeness classes: (r_range, g_range, b_range).
TOMATO_COLOR_RANGES = {
    "unripe":  ((140, 170), (175, 205), (45, 75)),
    "midripe": ((220, 250), (125, 155), (15, 45)),
    "ripe":    ((200, 235), (25, 65),   (20, 50)),
}

# Tomato count and ripeness shares per environment and season.
# The midripe share is the remainder after unripe and ripe shares.
GROWING_PROFILES = {
    "greenhouse": {
        "spring": {"tomato_count": (6, 8),   "unripe_share": (0.55, 0.80), "ripe_share": (0.00, 0.05)},
        "summer": {"tomato_count": (12, 16), "unripe_share": (0.00, 0.10), "ripe_share": (0.55, 0.80)},
        "autumn": {"tomato_count": (6, 9),   "unripe_share": (0.00, 0.05), "ripe_share": (0.60, 0.85)},
        "winter": {"tomato_count": (2, 4),   "unripe_share": (0.65, 0.90), "ripe_share": (0.00, 0.05)},
    },
    "outdoors": {
        "spring": {"tomato_count": (3, 5), "unripe_share": (0.65, 0.90), "ripe_share": (0.00, 0.02)},
        "summer": {"tomato_count": (7, 9), "unripe_share": (0.05, 0.25), "ripe_share": (0.35, 0.65)},
        "autumn": {"tomato_count": (4, 7), "unripe_share": (0.00, 0.02), "ripe_share": (0.75, 0.85)},
        "winter": {"tomato_count": (0, 0), "unripe_share": (0.00, 0.20), "ripe_share": (0.00, 0.05)},
    },
}

_YY, _XX = np.ogrid[:IMAGE_SIZE, :IMAGE_SIZE]


def make_background(rng: np.random.Generator) -> np.ndarray:
    """Paint a noisy green plant background with subtle stems and leaves."""
    noise = rng.integers(-15, 16, size=(IMAGE_SIZE, IMAGE_SIZE, 3))
    img = np.clip(np.array((65, 105, 45), dtype=np.int16) + noise, 0, 255).astype(np.uint8)

    # Vertical-ish stems.
    ys = np.arange(5, IMAGE_SIZE)
    for x0 in range(4, IMAGE_SIZE, 7):
        x1 = int(np.clip(x0 + rng.integers(-4, 5), 0, IMAGE_SIZE - 1))
        xs = np.round(np.linspace(x1, x0, len(ys))).astype(int)
        img[ys, xs] = (45, 95, 40)

    # Small oval leaves scattered across the background.
    for _ in range(25):
        cy = int(rng.integers(3, IMAGE_SIZE - 3))
        cx = int(rng.integers(3, IMAGE_SIZE - 3))
        ry, rx = int(rng.integers(2, 5)), int(rng.integers(1, 3))
        leaf_mask = ((_YY - cy) / ry) ** 2 + ((_XX - cx) / rx) ** 2 <= 1.0
        img[leaf_mask] = (35, 85, 35)

    return img


def stamp_tomato(img: np.ndarray, rng: np.random.Generator, ripeness: str) -> None:
    """Paint one small shaded tomato with a green calyx dot on top."""
    r = int(rng.integers(2, 4))
    cx = int(rng.integers(r + 1, IMAGE_SIZE - r - 1))
    cy = int(rng.integers(r + 2, IMAGE_SIZE - r - 1))

    ranges = TOMATO_COLOR_RANGES[ripeness]
    color = np.array([rng.integers(lo, hi) for lo, hi in ranges], dtype=np.uint8)
    edge = np.array(
        [max(lo, int(val * 0.88)) for (lo, _), val in zip(ranges, color)],
        dtype=np.uint8,
    )
    highlight = np.array(
        [min(hi - 1, int(val) + 3) for (_, hi), val in zip(ranges, color)],
        dtype=np.uint8,
    )

    dist_sq = (_YY - cy) ** 2 + (_XX - cx) ** 2
    img[dist_sq <= r ** 2] = edge
    img[dist_sq <= (r - 1) ** 2] = color
    img[cy - 1, cx - 1] = highlight
    img[cy - r, cx] = (35, 90, 35)  # small green calyx


def make_image(rng: np.random.Generator, profile: dict) -> np.ndarray:
    """Paint one synthetic tomato-plant snapshot."""
    img = make_background(rng)

    count_lo, count_hi = profile["tomato_count"]
    tomato_count = int(rng.integers(count_lo, count_hi + 1))

    unripe_share = rng.uniform(*profile["unripe_share"])
    ripe_share = rng.uniform(*profile["ripe_share"])
    shares = [unripe_share, 1.0 - unripe_share - ripe_share, ripe_share]

    counts = rng.multinomial(tomato_count, shares)
    classes = (
        ["unripe"] * int(counts[0])
        + ["midripe"] * int(counts[1])
        + ["ripe"] * int(counts[2])
    )
    rng.shuffle(classes)

    for ripeness in classes:
        stamp_tomato(img, rng, ripeness)

    return img


def main() -> None:
    """Generate one `.npz` image per environment and season."""
    rng = np.random.default_rng(SEED)
    data_dir = HERE / "data"

    for environment, seasons in GROWING_PROFILES.items():
        out_dir = data_dir / environment
        out_dir.mkdir(parents=True, exist_ok=True)
        for season, profile in seasons.items():
            img = make_image(rng, profile)
            out_path = out_dir / f"tomato_{season}.npz"
            np.savez_compressed(out_path, image=img, season=season)
            print(f"wrote {out_path.relative_to(HERE)}")


if __name__ == "__main__":
    main()
