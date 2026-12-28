"""HDRI의 색 치우침(형광등 초록빛)을 줄여 public/env/factory_1k.hdr로 저장한다.

blender -b --factory-startup --python-exit-code 1 -P blender/neutralize_env.py -- <원본.hdr>
"""
import sys
from pathlib import Path

import bpy
import numpy as np

src = bpy.data.images.load(sys.argv[sys.argv.index('--') + 1])
src.colorspace_settings.name = 'Non-Color'
w, h = src.size
px = np.empty(w * h * 4, np.float32)
src.pixels.foreach_get(px)
px = px.reshape(h, w, 4)
# 입체각 가중 평균색을 회색으로 맞추고, 남은 색은 절반만 유지
weight = np.cos((np.arange(h) + 0.5) / h * np.pi - np.pi / 2)[:, None, None]
mean = (px[..., :3] * weight).sum((0, 1)) / (weight.sum() * w)
rgb = px[..., :3] * (mean.mean() / mean)
lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
px[..., :3] = lum[..., None] * 0.5 + rgb * 0.5
print('RESULT mean', mean, '->', (px[..., :3] * weight).sum((0, 1)) / (weight.sum() * w))
out = bpy.data.images.new('out', w, h, float_buffer=True)
out.colorspace_settings.name = 'Non-Color'
out.pixels.foreach_set(px.ravel())
out.filepath_raw = str(Path(__file__).resolve().parent.parent / 'public' / 'env' / 'factory_1k.hdr')
out.file_format = 'HDR'
out.save()
