import csv
import os

DATABASE_DIR = "database/map-keyframes"
RESULT_DIR = "result"

os.makedirs(RESULT_DIR, exist_ok=True)

def load_frame_idx(file_name, n_values):
    """Đọc CSV gốc và lấy frame_idx theo list n_values"""
    path = os.path.join(DATABASE_DIR, f"{file_name}.csv")
    frame_map = {}
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            frame_map[int(row["n"])] = int(row["frame_idx"])
    return [frame_map[n] for n in n_values if n in frame_map]

def kis_mode():
    file_name = input("Nhập tên file (ví dụ L21_V001): ").strip()
    results = []
    while True:
        val = input("Nhập ảnh n (enter để dừng): ").strip()
        if not val:
            break
        try:
            n = int(val)
            frame_idx = load_frame_idx(file_name, [n])[0]
            results.append([file_name, frame_idx])
        except Exception as e:
            print("⚠️ Lỗi:", e)

    out_name = input("Nhập tên file CSV output (ví dụ q1): ").strip()
    out_path = os.path.join(RESULT_DIR, f"{out_name}.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(results)
    print(f"✅ Đã lưu: {out_path}")

def qa_mode():
    file_name = input("Nhập tên file (ví dụ L21_V001): ").strip()
    results = []
    while True:
        val = input("Nhập ảnh n (enter để dừng): ").strip()
        if not val:
            break
        try:
            n = int(val)
            frame_idx = load_frame_idx(file_name, [n])[0]
            ans = input("Nhập đáp án: ").strip()
            # chỉ ép ngoặc kép cho cột 3
            results.append([file_name, frame_idx, f"\"{ans}\""])
        except Exception as e:
            print("⚠️ Lỗi:", e)

    out_name = input("Nhập tên file CSV output (ví dụ qa1): ").strip()
    out_path = os.path.join(RESULT_DIR, f"{out_name}.csv")
    # ghi tay thay vì để csv.writer thêm ngoặc
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        for row in results:
            f.write(f"{row[0]},{row[1]},{row[2]}\n")
    print(f"✅ Đã lưu: {out_path}")

def trake_mode():
    file_name = input("Nhập tên file (ví dụ L21_V001): ").strip()
    all_rows = []

    while True:
        line = input("Nhập danh sách ảnh n (cách nhau bằng space, Enter để dừng): ").strip()
        if not line:
            break
        try:
            values = [int(x) for x in line.split()]
            frame_idxs = load_frame_idx(file_name, values)
            row = [file_name] + frame_idxs
            all_rows.append(row)
        except Exception as e:
            print("⚠️ Lỗi:", e)

    out_name = input("Nhập tên file CSV output (ví dụ tr1): ").strip()
    out_path = os.path.join(RESULT_DIR, f"{out_name}.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(all_rows)
    print(f"✅ Đã lưu: {out_path}")

def main():
    print("Chọn loại submit:")
    print("1. KIS")
    print("2. QA")
    print("3. TRAKE")
    choice = input("Nhập số: ").strip()
    if choice == "1":
        kis_mode()
    elif choice == "2":
        qa_mode()
    elif choice == "3":
        trake_mode()
    else:
        print("⚠️ Lựa chọn không hợp lệ")

if __name__ == "__main__":
    main()
