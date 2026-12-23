"""Start the extracted Windows package with each rendering mode at two sizes."""
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parents[2]
qa = root / 'build' / 'qa'
qa.mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=root/'build') as folder:
    path = Path(folder)
    with ZipFile(root / 'Tideward-Windows.zip') as archive:
        archive.extractall(path)
    for size in (125, 200):
        samples = []
        for mode in ('software', 'default'):
            prefix = path / f'{mode}{size}-'
            env = dict(os.environ, TIDE_SCALE=str(size), TIDE_CAPTURE=str(prefix),
                       TIDE_REPLAY='0', TIDE_SOFTWARE='1' if mode == 'software' else '0')
            subprocess.run([path / 'Tideward.exe'], cwd=path, env=env, timeout=60, check=True)
            thumbs = []
            for i in range(22):
                with Image.open(f'{prefix}{i}.bmp') as image:
                    assert image.width == 1280 * size // 100 and image.height >= 720 * size // 100
                    area = image.crop((0, image.height - 720 * size // 100, image.width, image.height))
                    thumb = area.convert('RGB').resize((720,405), Image.Resampling.LANCZOS)
                    assert len(thumb.resize((128,72)).getcolors(10000)) > 80
                    if i in (1,7,8,10,11,14,16,19,20,21):
                        thumb.save(qa / f'{mode}{size}-{i}.png')
                    thumbs.append(thumb)
            assert sum(ImageStat.Stat(ImageChops.difference(thumbs[1], thumbs[7])).mean)>15
            samples.append(thumbs[1])
            print(f'{mode} at {size}% verified', flush=True)
        assert sum(ImageStat.Stat(ImageChops.difference(*samples)).mean)>8, 'Both modes show the same scene. Check GPU availability.'
