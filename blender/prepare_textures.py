"""Poly Haven(CC0) 원본을 웹용으로 가공하고 CNC 라벨 이미지를 만든다.

사용법: python blender/prepare_textures.py <원본 폴더>
원본 폴더에 필요한 파일(2k jpg)은 README의 '3D 에셋' 절 참고.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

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

# CNC 라벨 아틀라스: 위 = 명판, 아래 왼쪽 = 경고, 아래 오른쪽 = 안내
W = 1024
im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)


def font(size: int):
    return ImageFont.truetype('malgunbd.ttf', size)


d.text((W / 2, 170), 'FT-850', font=font(250), fill=(238, 242, 245, 255), anchor='mm')
d.text((W / 2, 370), 'MACHINING CENTER', font=font(82), fill=(170, 182, 192, 255), anchor='mm')
d.rounded_rectangle((8, 520, 504, 1016), 24, fill=(246, 190, 0, 255), outline=(20, 20, 20, 255), width=10)
d.polygon([(256, 550), (420, 830), (92, 830)], fill=(20, 20, 20, 255))
d.text((256, 742), '!', font=font(190), fill=(246, 190, 0, 255), anchor='mm')
d.text((256, 920), '회전부 주의', font=font(72), fill=(20, 20, 20, 255), anchor='mm')
d.rounded_rectangle((520, 520, 1016, 1016), 24, fill=(240, 242, 243, 255), outline=(60, 66, 72, 255), width=8)
d.rectangle((524, 548, 1012, 640), fill=(18, 78, 150, 255))
d.text((768, 594), '작업 전 확인', font=font(60), fill=(255, 255, 255, 255), anchor='mm')
for i, line in enumerate(['1. 보호구 착용', '2. 도어 닫힘 확인', '3. 비상정지 점검']):
    d.text((556, 712 + i * 100), line, font=font(48), fill=(40, 46, 52, 255), anchor='lm')
im.save(ROOT / 'blender' / 'textures' / 'cnc_decals.png')
