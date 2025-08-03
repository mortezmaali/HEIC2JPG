# -*- coding: utf-8 -*-
"""
Created on Fri Jun 13 22:23:10 2025

@author: Morteza
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt

def rgb_to_yuv(img):
    return cv2.cvtColor(img, cv2.COLOR_RGB2YUV)

def yuv_to_rgb(img):
    return cv2.cvtColor(img, cv2.COLOR_YUV2RGB)

def compress_uv(yuv_img, factor):
    y, u, v = cv2.split(yuv_img)
    u_small = cv2.resize(u, (u.shape[1] // factor, u.shape[0] // factor), interpolation=cv2.INTER_LINEAR)
    v_small = cv2.resize(v, (v.shape[1] // factor, v.shape[0] // factor), interpolation=cv2.INTER_LINEAR)
    # Upsample back to original shape
    u_resized = cv2.resize(u_small, (u.shape[1], u.shape[0]), interpolation=cv2.INTER_LINEAR)
    v_resized = cv2.resize(v_small, (v.shape[1], v.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.merge((y, u_resized, v_resized)), u_resized, v_resized

# === Load and preprocess image ===
img_path = 'C:/Users/Morteza/OneDrive/Desktop/YouTube/HEIC/Ex/pexels-pixabay-36478.jpg'  # <-- replace with your image file path
img_bgr = cv2.imread(img_path)
img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
img_yuv = rgb_to_yuv(img_rgb)
y, u, v = cv2.split(img_yuv)

# === Prepare plots ===
fig, axes = plt.subplots(4, 3, figsize=(15, 15))
compression_factors = [1, 2, 4, 8]
titles = ['Original (no compression)', '2x Color Compression', '4x Color Compression', '8x Color Compression']

for i, factor in enumerate(compression_factors):
    if factor == 1:
        yuv = img_yuv
        uv_combined = cv2.merge((np.zeros_like(y), u, v))
        reconstructed = img_rgb
    else:
        yuv, u_compr, v_compr = compress_uv(img_yuv, factor)
        uv_combined = cv2.merge((np.zeros_like(y), u_compr, v_compr))
        reconstructed = yuv_to_rgb(yuv)

    # Display: [Reconstructed Image | Luminance Y | Color UV]
    axes[i, 0].imshow(reconstructed)
    axes[i, 0].set_title(f"{titles[i]}\nReconstructed")
    axes[i, 0].axis('off')

    axes[i, 1].imshow(y, cmap='gray')
    axes[i, 1].set_title("Y (Brightness)")
    axes[i, 1].axis('off')

    axes[i, 2].imshow(cv2.cvtColor(uv_combined, cv2.COLOR_YUV2RGB))
    axes[i, 2].set_title("U & V (Color Info)")
    axes[i, 2].axis('off')

plt.tight_layout()
plt.show()
