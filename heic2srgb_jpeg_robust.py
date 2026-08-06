#!/usr/bin/env python3
"""
heic2srgb_jpeg_robust.py
Convert HEIC images to *true* sRGB JPEGs with robust color-management handling.
"""

import argparse, csv, io, os, sys
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageCms, ImageOps
import pillow_heif


@dataclass
class ConvInfo:
    src_profile: str
    method: str
    note: str = ""

def get_srgb_icc_bytes():
    """Try several ways to obtain sRGB ICC bytes across Pillow versions; return bytes or None."""
    try:
        prof = ImageCms.createProfile("sRGB")
        if hasattr(prof, "tobytes"):
            return prof.tobytes()
    except Exception:
        pass
    try:
        prof = ImageCms.createProfile("sRGB")
        wrapped = ImageCms.ImageCmsProfile(prof)
        if hasattr(wrapped, "tobytes"):
            return wrapped.tobytes()
    except Exception:
        pass
    candidate_paths = [
        "/System/Library/ColorSync/Profiles/sRGB Profile.icc",
        "/System/Library/ColorSync/Profiles/sRGB IEC61966-2.1.icc",
        "C:\\Windows\\System32\\spool\\drivers\\color\\sRGB Color Space Profile.icm",
        "/usr/share/color/icc/colord/sRGB.icc",
        "/usr/share/color/icc/sRGB.icc",
    ]
    for p in candidate_paths:
        try:
            prof = ImageCms.getOpenProfile(p)
            return prof.tobytes()
        except Exception:
            continue
    return None

def convert_with_icc(pil_img, icc_bytes):
    src = ImageCms.ImageCmsProfile(io.BytesIO(icc_bytes))
    dst = ImageCms.createProfile("sRGB")
    return ImageCms.profileToProfile(pil_img, src, dst, outputMode="RGB")

def srgb_to_linear(x):
    a = 0.055
    return np.where(x <= 0.04045, x/12.92, ((x + a)/(1 + a))**2.4)

def linear_to_srgb(x):
    a = 0.055
    return np.where(x <= 0.0031308, 12.92*x, (1 + a)*x**(1/2.4) - a)

def p3_to_srgb_matrix():
    M_srgb_to_xyz = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041]
    ], dtype=np.float64)
    M_p3_to_xyz = np.array([
        [0.4865709, 0.2656676, 0.1982173],
        [0.2289746, 0.6917385, 0.0792869],
        [0.0000000, 0.0451134, 1.0439443]
    ], dtype=np.float64)
    return np.linalg.inv(M_srgb_to_xyz) @ M_p3_to_xyz

M_P3_TO_SRGB = p3_to_srgb_matrix().astype(np.float32)

def convert_p3_to_srgb_numpy(pil_img):
    if pil_img.mode != "RGB":
        pil_img = pil_img.convert("RGB")
    arr = np.asarray(pil_img, dtype=np.uint8).astype(np.float32)/255.0
    lin_p3 = srgb_to_linear(arr)
    lin_srgb = np.tensordot(lin_p3, M_P3_TO_SRGB.T, axes=1)
    lin_srgb = np.clip(lin_srgb, 0.0, 1.0)
    srgb = linear_to_srgb(lin_srgb)
    out = (np.clip(np.round(srgb*255.0), 0, 255)).astype(np.uint8)
    return Image.fromarray(out, "RGB")

def process_file(path, out_dir, force_p3=False, quality=95, subsampling="4:2:0"):
    pillow_heif.register_heif_opener()
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    exif = img.info.get("exif")
    icc_bytes = img.info.get("icc_profile")
    srgb_icc = get_srgb_icc_bytes()

    if icc_bytes:
        out = convert_with_icc(img, icc_bytes)
        method, src_profile = "icc", "embedded-icc"
    elif force_p3:
        out = convert_p3_to_srgb_numpy(img)
        method, src_profile = "force_p3", "display-p3 (assumed)"
    else:
        out = img.convert("RGB")
        method, src_profile = "assume_srgb", "unknown (assumed sRGB)"

    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    out_path = os.path.join(out_dir, base + ".jpg")

    save_kwargs = dict(format="JPEG", quality=quality, subsampling=subsampling)
    if srgb_icc is not None:
        save_kwargs["icc_profile"] = srgb_icc
    if exif:
        save_kwargs["exif"] = exif
    out.save(out_path, **save_kwargs)
    return ConvInfo(src_profile, method, f"-> {out_path}")

def main():
    ap = argparse.ArgumentParser(description="Convert HEIC to true sRGB JPEG (with ICC when possible)." )
    ap.add_argument("--src", required=True, help="Source folder with .heic/.heif files")
    ap.add_argument("--dst", required=True, help="Destination folder for JPEGs")
    ap.add_argument("--force-p3", action="store_true", help="Treat no-ICC files as Display-P3 and convert to sRGB")
    ap.add_argument("--quality", type=int, default=95, help="JPEG quality (default 95)")
    args = ap.parse_args()

    src = os.path.abspath(args.src)
    dst = os.path.abspath(args.dst)
    os.makedirs(dst, exist_ok=True)

    log_path = os.path.join(dst, "heic2srgb_log.csv")
    with open(log_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["filename", "src_profile_detected", "method", "note"])
        count = 0
        for name in os.listdir(src):
            if not name.lower().endswith((".heic", ".heif")):
                continue
            in_path = os.path.join(src, name)
            try:
                info = process_file(in_path, dst, force_p3=args.force_p3, quality=args.quality)
                w.writerow([name, info.src_profile, info.method, info.note])
                print(f"[✓] {name} -> {info.method}")
                count += 1
            except Exception as e:
                print(f"[x] Failed {name}: {e}", file=sys.stderr)
    print(f"Done. Converted {count} file(s). Log: {log_path}")

if __name__ == "__main__":
    import sys
    sys.argv = [
        "heic2srgb_jpeg_robust.py",
        "--src", r"C:\Users\Morteza\OneDrive\Desktop\YouTube\HEIC\HEIC",
        "--dst", r"C:\Users\Morteza\OneDrive\Desktop\YouTube\HEIC\HEIC\JPG",
        "--force-p3",
        "--quality", "95",
    ]
    main()

