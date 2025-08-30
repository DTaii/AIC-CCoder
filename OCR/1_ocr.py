# pip install paddleocr paddlepaddle vietocr torch torchvision pillow tqdm colorama

import os
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from paddleocr import PaddleOCR
from vietocr.tool.predictor import Predictor
from vietocr.tool.config import Cfg
from PIL import Image
from tqdm import tqdm
from colorama import Fore, Style


# ================= CONFIG =================
INPUT_ROOT = Path("F:/AIC/images")             # thư mục gốc chứa tất cả folder ảnh
OUTPUT_ROOT = Path("F:/AIC/OCR/output")        # thư mục lưu txt
NUM_WORKERS = 10                        # số luồng xử lý song song
DEVICE = "cpu"                          # "cpu" hoặc "cuda"
MODEL_NAME = "vgg_transformer"          # cấu hình VietOCR
LANG = "vi"                             # ngôn ngữ PaddleOCR
START_FILE = Path("F:/AIC/images/L24_V015/153.jpg")  # bắt đầu từ ảnh này
END_FILE   = Path("F:/AIC/images/L24_V045/045.jpg")  # kết thúc ở ảnh này (bao gồm luôn)
RESIZE_HEIGHT = 64                      # resize crop về chiều cao cố định
# ==========================================

# 🔇 TẮT LOG DEBUG của PaddleOCR
logging.getLogger("ppocr").setLevel(logging.WARNING)

# 1. Load PaddleOCR (detect)
detector = PaddleOCR(lang=LANG, use_angle_cls=True)

# 2. Load VietOCR (recognition)
config = Cfg.load_config_from_name(MODEL_NAME)
config['device'] = DEVICE
ocr_model = Predictor(config)


def resize_for_ocr(img: Image.Image, target_height=RESIZE_HEIGHT) -> Image.Image:
    """
    Resize ảnh crop để VietOCR đọc chuẩn hơn.
    Giữ tỉ lệ, đặt chiều cao = target_height.
    """
    w, h = img.size
    if h == 0:
        return img
    new_w = int(w * target_height / h)
    return img.resize((new_w, target_height), Image.LANCZOS)


def process_image(img_path: Path, input_root: Path, output_root: Path):
    """
    Detect + OCR ảnh, lưu kết quả .txt song song với ảnh.
    """
    try:
        img = Image.open(img_path).convert("RGB")

        # detect bằng PaddleOCR
        results = detector.ocr(str(img_path))

        texts = []
        for line in results[0]:
            box, (text_detected, conf) = line
            x_min = min([p[0] for p in box])
            y_min = min([p[1] for p in box])
            x_max = max([p[0] for p in box])
            y_max = max([p[1] for p in box])

            crop = img.crop((x_min, y_min, x_max, y_max))

            # resize trước khi predict
            crop_resized = resize_for_ocr(crop)

            text = ocr_model.predict(crop_resized)
            texts.append(text)

        # tạo đường dẫn output
        rel_path = img_path.relative_to(input_root)
        out_path = output_root / rel_path.with_suffix(".txt")
        out_path.parent.mkdir(parents=True, exist_ok=True)

        # ghi file txt
        with open(out_path, "w", encoding="utf-8") as f:
            for t in texts:
                f.write(t + "\n")

        return True, f"{img_path} -> {out_path}"
    except Exception as e:
        return False, f"{img_path}: {e}"


def main():
    # lấy danh sách ảnh
    img_files = list(INPUT_ROOT.rglob("*.jpg"))
    img_files.sort()

    # lọc từ START_FILE
    if START_FILE.exists():
        try:
            start_idx = img_files.index(START_FILE)
            img_files = img_files[start_idx:]
        except ValueError:
            print(f"⚠️ File {START_FILE} không nằm trong thư mục ảnh. Chạy từ đầu.")
    else:
        print(f"⚠️ Không tìm thấy file {START_FILE}, chạy từ đầu.")

    # lọc đến END_FILE
    if END_FILE.exists():
        try:
            end_idx = img_files.index(END_FILE)
            img_files = img_files[: end_idx + 1]
        except ValueError:
            print(f"⚠️ File {END_FILE} không nằm trong thư mục ảnh. Chạy đến hết.")
    else:
        print(f"⚠️ Không tìm thấy file {END_FILE}, chạy đến hết.")

    total = len(img_files)
    print(f"👉 Sẽ xử lý {total} ảnh từ {START_FILE} đến {END_FILE}.\n")

    results = []
    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {executor.submit(process_image, img, INPUT_ROOT, OUTPUT_ROOT): img for img in img_files}

        # progress bar + in kết quả từng ảnh
        for future in tqdm(as_completed(futures), total=total,
                           desc=Fore.CYAN + "🚀 OCR tiến trình" + Style.RESET_ALL,
                           unit="ảnh", colour="green"):
            ok, msg = future.result()
            results.append((ok, msg))
            if ok:
                print(Fore.GREEN + "[DONE]" + Style.RESET_ALL, msg)
            else:
                print(Fore.RED + "[FAIL]" + Style.RESET_ALL, msg)

    # log kết quả cuối
    print("\n--- TỔNG KẾT ---")
    ok_count = sum(1 for ok, _ in results if ok)
    err_count = total - ok_count
    print(Fore.GREEN + f"[OK] {ok_count} ảnh thành công" + Style.RESET_ALL)
    print(Fore.RED + f"[ERR] {err_count} ảnh lỗi" + Style.RESET_ALL)


if __name__ == "__main__":
    main()
