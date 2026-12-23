"""Check the packed reef against the original painting, including the hidden gutters."""
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
with Image.open(root / 'client/assets/reef.png') as source:
    original = np.asarray(source.convert('RGB'), dtype=np.int16)
assert original.shape == (3060, 4080, 3)

patches = []
reassembled = np.empty_like(original)
for i in range(30):
    with Image.open(root / f'build/textures/reef{i}.webp') as source:
        assert source.size == (712, 692)
        patch = np.asarray(source.convert('RGB'), dtype=np.int16)
    x, y = i % 6 * 680, i // 6 * 612
    # Independently sample the wrapped source at each texel, including the
    # 64 rows above the patch that become visible on raised terrain.
    expected = original[np.arange(y - 64, y + 628)[:, None] % 3060,
                        np.arange(x - 16, x + 696) % 4080]
    error = np.abs(expected - patch)
    for area in (error, error[:64], error[-16:], error[:, :16], error[:, -16:]):
        assert area.mean() < 6, (i, area.shape, area.mean())
    reassembled[y:y+612, x:x+680] = patch[64:676, 16:696]
    patches.append(patch)

# WebP compresses each image independently. Compare each overlapping strip
# away from the outermost two texels where chroma reconstruction differs.
edges = []
for i, tile in enumerate(patches):
    if i % 6 != 5:
        edges.append(np.abs(tile[:, 682:710] - patches[i+1][:, 2:30]).mean())
    if i < 24:
        edges.append(np.abs(tile[614:690] - patches[i+6][2:78]).mean())
assert len(edges) == 49 and max(edges) < 5, edges
print(f'30 terrain tiles, {len(edges)} overlaps, worst overlap mean error {max(edges):.3f}/255')
print(f'Software map mean error from source {np.abs(reassembled-original).mean():.3f}/255')
