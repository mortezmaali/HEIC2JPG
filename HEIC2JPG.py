# -*- coding: utf-8 -*-
"""
Created on Fri Jun 13 21:14:09 2025

@author: Morteza
"""

import os
from PIL import Image
import pillow_heif
import traceback

# === Set your folders here ===
src_folder = r"C:\Users\Morteza\OneDrive\Desktop\YouTube\HEIC"       # <-- Change this
dst_folder = r"C:\Users\Morteza\OneDrive\Desktop\YouTube\HEIC\JPG"  # <-- Change this
output_format = "jpg"                                 # Options: 'jpg' or 'png'

# === Ensure output folder exists ===
os.makedirs(dst_folder, exist_ok=True)

# === Register HEIC plugin ===
pillow_heif.register_heif_opener()

# === Loop over .heic files ===
for filename in os.listdir(src_folder):
    if filename.lower().endswith('.heic'):
        heic_path = os.path.join(src_folder, filename)
        base_name = os.path.splitext(filename)[0]
        output_path = os.path.join(dst_folder, f"{base_name}.{output_format}")

        try:
            img = Image.open(heic_path)
            img = img.convert("RGB")  # Needed for JPG

            # Pillow expects 'JPEG', not 'JPG'
            format_name = 'JPEG' if output_format.lower() == 'jpg' else output_format.upper()

            img.save(output_path, format=format_name)
            print(f"[✓] Converted: {filename} → {output_path}")

        except Exception as e:
            print(f"[✗] Failed to convert {filename}")
            traceback.print_exc()
