"""Poly Haven(CC0) 원본을 웹용으로 가공한다.

사용법: python blender/prepare_textures.py <원본 폴더>
원본 폴더에 필요한 파일(2k jpg)은 README의 '3D 에셋' 절 참고.
"""
import sys
from pathlib import Path

from PIL import Image, ImageOps

SRC = Path(sys.argv[1])
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'public' / 'textures'
OUT.mkdir(parents=True, exist_ok=True)


def tone(name: str, out: str, mean: int, contrast: float, size: int) -> None:
    """색을 무채색으로 바꾸고 평균 밝기를 맞춘다(색은 재질 color로 입힌다)."""
    im = ImageOps.grayscale(Image.open(SRC / name)).resize((size, size), Image.LANCZOS)
    hist = im.histogram()
    avg = sum(i * n for i, n in enumerate(hist)) / sum(hist)
    im = im.point([max(0, min(255, round(mean + (i - avg) * contrast))) for i in range(256)])
    im.convert('RGB').save(OUT / out, quality=86)


def copy(name: str, out: str, size: int) -> None:
    Image.open(SRC / name).convert('RGB').resize((size, size), Image.LANCZOS).save(OUT / out, quality=86)


tone('concrete_floor_worn_001_Diffuse.jpg', 'floor_color.webp', 205, 1.5, 2048)
copy('concrete_floor_worn_001_nor_gl.jpg', 'floor_normal.webp', 2048)
copy('concrete_floor_worn_001_arm.jpg', 'floor_arm.webp', 2048)
tone('factory_wall_Diffuse.jpg', 'wall_color.webp', 215, 0.45, 1024)
copy('factory_wall_nor_gl.jpg', 'wall_normal.webp', 1024)
tone('clean_asphalt_Diffuse.jpg', 'yard_color.webp', 200, 1.0, 1024)
copy('clean_asphalt_nor_gl.jpg', 'yard_normal.webp', 1024)
