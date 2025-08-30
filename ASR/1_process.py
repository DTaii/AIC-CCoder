import os
import csv
import re
from tqdm import tqdm  # pip install tqdm

TRANSCRIPT_DIR = "ASR/transcript"
OUT_FILE = "ASR/asr.csv"

def time_to_seconds(t):
    """Chuyển 'hh:mm:ss' hoặc 'mm:ss' -> giây"""
    parts = list(map(int, t.split(":")))
    if len(parts) == 2:  # mm:ss
        m, s = parts
        return m * 60 + s
    elif len(parts) == 3:  # hh:mm:ss
        h, m, s = parts
        return h * 3600 + m * 60 + s
    else:
        raise ValueError(f"Format thời gian không hợp lệ: {t}")

def process_file(file_path):
    """Đọc 1 file transcript và trả về list rows"""
    file_id = os.path.splitext(os.path.basename(file_path))[0]  # L21_V001
    rows = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            match = re.match(r"\[(.+?)\s*-\s*(.+?)\]\s*(.+)", line)
            if not match:
                continue
            start_str, end_str, text = match.groups()
            try:
                start_sec = time_to_seconds(start_str)
                end_sec = time_to_seconds(end_str)
            except Exception:
                print(f"⚠️ Lỗi parse time trong {file_path}: {line}")
                continue
            rows.append([file_id, start_sec, end_sec, text])  # không thêm "" thủ công
    return rows

def main():
    txt_files = sorted([f for f in os.listdir(TRANSCRIPT_DIR) if f.endswith(".txt")])
    all_rows = [["ID", "pts_start", "pts_end", "text"]]

    for file in tqdm(txt_files, desc="Đang xử lý", unit="file"):
        file_path = os.path.join(TRANSCRIPT_DIR, file)
        all_rows.extend(process_file(file_path))

    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    with open(OUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_NONNUMERIC)  # ép text có ""
        writer.writerows(all_rows)

    print(f"\n✅ Đã tạo file: {OUT_FILE}")

if __name__ == "__main__":
    main()
