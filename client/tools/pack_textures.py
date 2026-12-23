"""Preserve texel density. Store only distinct software animation frames."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import gzip
from river import river
from paving import paving
from undergrowth import undergrowth
import shutil
from PIL import Image, ImageChops

root=Path(__file__).resolve().parents[2]
src=root/'client/assets'
dest=root/'build/textures'
dest.mkdir(exist_ok=True)
derived={f'u{side}{index}' for side in range(2) for index in (7,8,9,10)}
actors={f'u{side}{index}' for side in range(2) for index in (2,3,4,5)}

def pack_dye_masks():
    # Classify the original colors before WebP chroma subsampling. These
    # one-bit masks use the same selection as the source art in market.py.
    paths=[src/f'u{side}{index}.png' for side in range(2) for index in (2,3,5)]
    target=dest/'dyes.gz'
    if target.exists() and target.stat().st_mtime_ns>=max(p.stat().st_mtime_ns for p in paths+[Path(__file__)]):return
    bits=bytearray()
    for path in paths:
        with Image.open(path) as im:
            r,g,b=im.crop((0,0,1280,1280)).convert('RGB').split()
        low=ImageChops.darker(r,ImageChops.darker(g,b))
        high=ImageChops.lighter(r,ImageChops.lighter(g,b))
        neutral=ImageChops.subtract(high,low).point(lambda v:255 if v<49 else 0)
        light=low.point(lambda v:255 if v>80 else 0)
        bits.extend(ImageChops.darker(light,neutral).convert('1').tobytes())
    target.write_bytes(gzip.compress(bits,mtime=0))

def pack_surfaces():
    # Same UV layout as Forge.Shell and Forge.Face. Keep the channels lossless
    # and quantise the engraving before encoding to avoid packing colour noise.
    atlas=Image.new('RGB',(256,512),(248,180,0))
    with Image.open(src/'filigree.png') as f:
        assert f.size==(1024,2048)
        relief=f.crop((0,0,1024,1024)).convert('L').resize((256,256),Image.Resampling.BOX)
    # Ambient occlusion, roughness and metallic response for recessed and
    # raised areas of metal, cloth, hair and gemstones, respectively.
    rows=[((162,154,128),(255,77,223)),((188,240,0),(248,191,10)),
          ((205,173,0),(255,128,19)),((230,112,24),(255,59,80))]
    for i,(lo,hi) in enumerate(rows):
        strip=relief.crop((0,64*i,256,64*(i+1)))
        weights=[round(max(0,min(1,(k-145)/110))*7)/7 for k in range(256)]
        channels=[strip.point([round(a+(b-a)*w) for w in weights]) for a,b in zip(lo,hi)]
        atlas.paste(Image.merge('RGB',channels),(0,i*64))
    atlas.save(dest/'surfaces.png',optimize=True)

def base_rows(sheet):
    if sheet.size!=(1280,2048):
        raise ValueError(sheet.size)
    for row in (5,6,7):
        for col in range(5):
            def tile(r):
                return sheet.crop((256*col,256*r,256*(col+1),256*(r+1)))
            if tile(row).tobytes()!=tile(8-row).transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes():
                raise ValueError(f'Unique pose in {sheet.filename}, row {row}, column {col}')
    return sheet.crop((0,0,1280,1280))

def reef_tiles():
    # 40 × 48 height cells per patch. Reserve 64 texels above for the UV
    # displacement on ridges, plus gutters for linear and mip filtering.
    original=src/'reef.png'
    with Image.open(original) as im:
        assert im.size==(4080,3060)
        im=im.convert('RGB')
        def encode(i):
            target=dest/f'reef{i}.webp'
            if target.exists() and target.stat().st_mtime_ns>=max(original.stat().st_mtime_ns,Path(__file__).stat().st_mtime_ns):return
            x=i%6*680;y=i//6*612
            patch=Image.new('RGB',(712,692))
            for dx in (-4080,0,4080):
                for dy in (-3060,0,3060):
                    patch.paste(im,(16-x+dx,64-y+dy))
            patch.save(target,'WEBP',quality=89,method=4)
        with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(encode,range(30)))

def pack(path):
    keep=path.stem=='filigree'
    target=dest/(path.stem+('.png' if keep else '.webp'))
    if target.exists() and target.stat().st_mtime_ns>=max(path.stat().st_mtime_ns,Path(__file__).stat().st_mtime_ns):return
    if keep:
        shutil.copyfile(path,target)
        return
    with Image.open(path) as im:
        if path.stem in actors:im=base_rows(im)
        q=89 if path.stem in ('roundel','mantles','lobby') else (80 if path.stem.startswith('u') else 92)
        im.save(target,'WEBP',quality=q,method=4,lossless=path.stem.startswith(('aura','glint','shadow')))
        with Image.open(target) as out:
            assert out.size==im.size
            if 'A' in im.getbands() and im.getchannel('A').getextrema()[0]<255:
                assert out.getchannel('A').tobytes()==im.getchannel('A').tobytes()

sources=[p for p in sorted(src.glob('*.png')) if p.stem not in derived and p.stem not in ('icon','spruce','fx0','reef')]
reef_tiles()
(dest/'reef.webp').unlink(missing_ok=True)
# Pines now upload vertex colors. Retire the old generated copy on incremental builds.
(dest/'spruce.png').unlink(missing_ok=True)
# Burst ribbons and sparks are drawn in world space.
(dest/'fx0.webp').unlink(missing_ok=True)
with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(pack,sources))
pack_dye_masks()
expected={p.stem+('.png' if p.stem=='filigree' else '.webp') for p in sources}
expected.update(f'reef{i}.webp' for i in range(30))
pack_surfaces()
river(src,dest)
paving(dest)
undergrowth(src,dest)
expected.update(("meadow.webp","loam.webp","verge.gz"))
expected.update(('dyes.gz','surfaces.png','shore.gz','current.png','slate.png','causeway.webp','dais.webp'))
if {p.name for p in dest.iterdir()}!=expected:raise ValueError('Unexpected files in build/textures')
print('Packed textures',sum(p.stat().st_size for p in dest.glob('*') if p.is_file()))
