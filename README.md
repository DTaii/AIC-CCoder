# 🔍 AIC - Hệ Thống Tìm Kiếm Hình Ảnh & Nội Dung Nâng Cao

## 📋 Tổng Quan Dự Án
Dự án này là một hệ thống tìm kiếm toàn diện kết hợp tìm kiếm hình ảnh tương tự, OCR (Nhận dạng ký tự quang học), và ASR (Nhận dạng giọng nói tự động) để cung cấp giải pháp tìm kiếm đa phương tiện mạnh mẽ.

## 🚀 Tính Năng Chính
- 🖼️ **Tìm Kiếm Hình Ảnh Tương Tự**: Tìm kiếm các hình ảnh có nội dung tương tự sử dụng CLIP embeddings
- 📝 **Tìm Kiếm OCR**: Tìm kiếm văn bản trong hình ảnh
- 🎙️ **Tìm Kiếm ASR**: Tìm kiếm trong nội dung âm thanh đã chuyển thành văn bản
- 🌐 **Giao Diện Web**: Giao diện thân thiện với người dùng để tìm kiếm và xem kết quả

## 📁 Cấu Trúc Dự Án
```
├── 📂 ASR/                    # Thư mục xử lý nhận dạng giọng nói
│   ├── 1_process.py          # Script xử lý ASR
│   ├── asr.csv               # Cơ sở dữ liệu kết quả ASR
│   └── transcript/           # Thư mục chứa bản ghi âm thanh
├── 📂 database/              # Kho dữ liệu
│   ├── clip-features-32/     # Vector đặc trưng CLIP
│   ├── map-keyframes/        # Dữ liệu ánh xạ khung hình chính
│   └── media-info/          # Metadata đa phương tiện
├── 📂 images/               # Thư mục lưu trữ hình ảnh
│   ├── L21_V001/           # Thư mục khung hình video
│   ├── L21_V002/
│   └── ...
├── 📂 OCR/                  # Thư mục xử lý OCR
│   └── ocr.csv             # Cơ sở dữ liệu kết quả OCR
├── 📂 static/               # File tĩnh cho web
├── 📂 templates/            # Mẫu HTML
├── 🐍 app.py               # Ứng dụng Flask chính
├── 🔄 train_index.py       # Script huấn luyện chỉ mục
└── 📊 csvsotuyen.py        # Tiện ích xử lý CSV
```

## 🛠️ Thành Phần Chính

### 1. Ứng Dụng Web (`app.py`)
- Máy chủ web dựa trên Flask
- Xử lý yêu cầu tìm kiếm và hiển thị kết quả
- Tích hợp tất cả chức năng tìm kiếm

### 2. Xử Lý Hình Ảnh (`train_index.py`)
- Xây dựng chỉ mục FAISS cho tìm kiếm hình ảnh tương tự
- Xử lý hình ảnh sử dụng mô hình CLIP
- Tạo vector đặc trưng cho tìm kiếm

### 3. Hệ Thống OCR
- Trích xuất văn bản từ hình ảnh
- Lưu trữ kết quả trong `ocr.csv`
- Cho phép tìm kiếm hình ảnh dựa trên văn bản

### 4. Hệ Thống ASR
- Xử lý âm thanh thành văn bản
- Quản lý bản ghi âm
- Cho phép tìm kiếm nội dung giọng nói

## 🔧 Cài Đặt

1. Tải mã nguồn về máy
2. Cài đặt các thư viện cần thiết:
```bash
pip install -r requirements.txt
```

## 🚀 Cách Sử Dụng

1. Khởi động máy chủ web:
```bash
python app.py
```
2. Truy cập giao diện web tại `http://localhost:5000`
3. Sử dụng giao diện tìm kiếm để:
   - Tìm hình ảnh tương tự
   - Tìm văn bản trong hình ảnh
   - Tìm kiếm trong bản ghi âm thanh

## 🔍 Tính Năng Tìm Kiếm

### Tìm Kiếm Hình Ảnh
- Tải lên hình ảnh để tìm những hình tương tự
- Sử dụng CLIP embeddings cho tìm kiếm ngữ nghĩa
- Trả về kết quả được xếp hạng

### Tìm Kiếm OCR
- Tìm kiếm văn bản trong hình ảnh
- Không phân biệt chữ hoa/thường và dấu
- Đánh dấu văn bản trùng khớp trong kết quả

### Tìm Kiếm ASR
- Tìm kiếm trong bản ghi âm thanh
- Kết quả có đánh dấu thời gian
- Liên kết đến đoạn video liên quan

## 📦 Yêu Cầu Hệ Thống
Xem file `requirements.txt` để biết danh sách đầy đủ các thư viện cần thiết.

## 🤝 Đóng Góp
Mọi đóng góp đều được hoan nghênh! Vui lòng gửi pull request.

## 📝 Giấy Phép
Dự án này được cấp phép theo Giấy phép MIT.
