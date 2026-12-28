"""설비 명판·경고 라벨 이미지를 만든다(Windows 맑은 고딕 사용).

사용법: python blender/make_decals.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / 'textures'
W = 1024
INK = (20, 20, 20, 255)
YELLOW = (246, 190, 0, 255)


def font(size: int):
    return ImageFont.truetype('malgunbd.ttf', size)


# CNC 라벨 아틀라스: 위 = 명판, 아래 왼쪽 = 경고, 아래 오른쪽 = 안내
im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)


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
im.save(OUT / 'cnc_decals.png')

# 설비 라벨 아틀라스(위부터): 검사기 명판, 포장기 명판, [용접 경고 | 불량품 / 끼임 주의]
im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
for y, name, desc in ((0, 'VI-300', 'VISION INSPECTION'), (256, 'CP-620', 'CASE PACKER')):
    d.text((W / 2, y + 95), name, font=font(150), fill=(238, 242, 245, 255), anchor='mm')
    d.text((W / 2, y + 210), desc, font=font(58), fill=(170, 182, 192, 255), anchor='mm')
d.rounded_rectangle((8, 520, 504, 1016), 24, fill=YELLOW, outline=INK, width=10)
d.polygon([(256, 545), (420, 825), (92, 825)], fill=INK)
d.text((256, 737), '!', font=font(190), fill=YELLOW, anchor='mm')
d.text((256, 882), '용접 작업 중', font=font(70), fill=INK, anchor='mm')
d.text((256, 962), '차광 보안면 착용', font=font(50), fill=INK, anchor='mm')
d.rounded_rectangle((520, 520, 1016, 760), 20, fill=(240, 242, 243, 255), outline=(170, 20, 16, 255), width=12)
d.text((768, 612), '불량품', font=font(110), fill=(170, 20, 16, 255), anchor='mm')
d.text((768, 710), 'REJECT', font=font(56), fill=(170, 20, 16, 255), anchor='mm')
d.rounded_rectangle((520, 776, 1016, 1016), 20, fill=YELLOW, outline=INK, width=10)
d.text((768, 868), '끼임 주의', font=font(104), fill=INK, anchor='mm')
d.text((768, 966), '도어를 열면 정지합니다', font=font(40), fill=INK, anchor='mm')
im.save(OUT / 'station_decals.png')

# AGV 라벨: 위 절반 [AGV + 적재 하중], 아래 절반 경고 줄무늬
im = Image.new('RGBA', (W, W // 2), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.text((250, 128), 'AGV', font=font(210), fill=INK, anchor='mm')
d.text((740, 85), '적재 하중 1,000 kg', font=font(54), fill=INK, anchor='mm')
d.text((740, 170), '이동 중 접근 금지', font=font(54), fill=INK, anchor='mm')
d.rectangle((0, 256, W, 512), fill=YELLOW)
for x in range(-256, W, 256):
    d.polygon([(x, 512), (x + 128, 512), (x + 384, 256), (x + 256, 256)], fill=INK)
im.save(OUT / 'agv_decals.png')

# 물류 라벨(위부터 256px씩): 트럭 광고, [도크 번호 1 | 2 | 적재기 명판], [충전기 명판 | 안전 문구]
im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
NAVY = (18, 52, 104, 255)
PALE = (238, 242, 245, 255)
d.text((W / 2, 100), 'FACTORY TWIN', font=font(136), fill=NAVY, anchor='mm')
d.text((W / 2, 212), 'SMART LOGISTICS', font=font(62), fill=(226, 132, 0, 255), anchor='mm')
for i in (0, 1):
    d.rounded_rectangle((i * 256 + 8, 264, i * 256 + 248, 504), 20, fill=NAVY, outline=PALE, width=8)
    d.text((i * 256 + 128, 384), str(i + 1), font=font(210), fill=PALE, anchor='mm')
d.text((768, 350), 'PZ-100', font=font(130), fill=PALE, anchor='mm')
d.text((768, 455), 'PALLETIZER', font=font(60), fill=(170, 182, 192, 255), anchor='mm')
d.text((256, 600), 'AGV CHARGER', font=font(66), fill=PALE, anchor='mm')
d.text((256, 690), '48V  100A', font=font(54), fill=(110, 220, 160, 255), anchor='mm')
d.rounded_rectangle((520, 520, 1016, 760), 20, fill=YELLOW, outline=INK, width=10)
d.text((768, 600), '추락 주의', font=font(96), fill=INK, anchor='mm')
d.text((768, 702), '신호등 확인 후 상차', font=font(46), fill=INK, anchor='mm')
im.save(OUT / 'site_decals.png')
