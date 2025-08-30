import os
import csv
from pathlib import Path
from tqdm import tqdm   # pip install tqdm

# =============== CONFIG ===================
INPUT_ROOT = Path("OCR/output")   # Thư mục gốc chứa các folder Lxx_Vxx
OUTPUT_CSV = Path("OCR/ocr.csv")   # File CSV xuất ra
# ==========================================

# Đếm tổng số file txt
txt_files = []
for folder in INPUT_ROOT.iterdir():
    if folder.is_dir() and folder.name.startswith("L"):
        txt_files.extend(folder.glob("*.txt"))

print(f"🔎 Tổng số file cần xử lý: {len(txt_files)}")

with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["ID", "n", "text"])  # header

    for txt_file in tqdm(txt_files, desc="Processing", unit="file"):
        ID = txt_file.parent.name   # tên folder, vd: L21_V001
        n = txt_file.stem           # tên file, vd: 001
        try:
            with open(txt_file, "r", encoding="utf-8") as fin:
                lines = [line.strip() for line in fin if line.strip()]
                # mỗi dòng thành "nội dung", ghép lại bằng 1 dấu cách
                text = " ".join([f'"{line}"' for line in lines])
                writer.writerow([ID, n, text])
        except Exception as e:
            print(f"⚠️ Lỗi đọc {txt_file}: {e}")

print(f"✅ Done! CSV đã được lưu tại: {OUTPUT_CSV}")
