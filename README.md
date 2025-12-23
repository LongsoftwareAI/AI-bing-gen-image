# 🎨 Bing Image Creator Pro

**Ứng dụng tạo hình ảnh bằng Bing Image Creator (DALL-E 3, MAI Image 1, GPT-4o) với giao diện đồ họa đẹp mắt.**

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## ✨ Tính năng

### 🖼️ Tạo ảnh
- **3 Model**: DALL-E 3, MAI Image 1, GPT-4o
- **3 Tỷ lệ**: 1:1 (Vuông), 7:4 (Ngang), 4:7 (Dọc)
- **10 Style Presets**: Anime, Realistic, Watercolor, Oil Paint, 3D Render, Pixel Art, Sketch, Cartoon, Cinematic
- **Reference Image**: Upload ảnh tham chiếu

### 📋 Quản lý Prompt
- Import prompts từ file `.txt`
- Save/Load Session (JSON)
- Lịch sử Prompt (auto-save)
- Duplicate Row để tạo variations
- Per-row settings (model, ratio, style riêng cho từng prompt)

### ⚡ Hiệu năng
- **Đa luồng**: Generate 5 prompts cùng lúc
- **Headless Mode**: Chạy browser ẩn
- **Auto-save**: Tự động lưu ảnh

### 🎯 UX
- Keyboard shortcuts: `Ctrl+N`, `Ctrl+Enter`, `Ctrl+S`
- Sound notification khi hoàn thành
- Thumbnail preview cho ảnh tham chiếu và kết quả
- Progress bar và log realtime

---

## 🚀 Cài đặt

### 1. Clone repository

```bash
git clone https://github.com/your-username/bing-image-creator-pro.git
cd bing-image-creator-pro
```

### 2. Tạo Virtual Environment

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Cài đặt dependencies

```bash
pip install -r requirements.txt
```

---

## 🔑 Lấy Cookie

### Cách 1: Dùng Cookie Editor Extension (Khuyên dùng)

1. Cài extension **Cookie-Editor** trên [Chrome](https://chrome.google.com/webstore/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm) hoặc [Edge](https://microsoftedge.microsoft.com/addons/detail/cookie-editor/neaplmfkghagebokkhpjpoebhdledlfi)

2. Truy cập https://www.bing.com/images/create và **đăng nhập Microsoft**

3. Click icon **Cookie-Editor** → **Export** → **JSON**

4. Lưu file JSON

5. Mở ứng dụng → Click **📂 Import Cookie** → Chọn file vừa lưu

### Cách 2: Lấy thủ công

1. Truy cập https://www.bing.com và đăng nhập
2. Nhấn `F12` → Tab **Application** → **Cookies** → `https://www.bing.com`
3. Tìm cookie `_U` và copy giá trị

---

## 📝 Sử dụng

### Chạy GUI

```bash
python gui.py
```

### Chạy CLI (Command Line)

```bash
# Từ file prompts.txt
python main.py

# Single prompt
python main.py --prompt "A beautiful sunset"

# Với cookie trực tiếp
python main.py --cookie "YOUR_COOKIE" --prompt "A beautiful sunset"
```

---

## 🎮 Hướng dẫn GUI

### Bước 1: Import Cookie
- Click **📂 Import Cookie** 
- Hoặc click **❓** để xem hướng dẫn chi tiết

### Bước 2: Thêm Prompts
- Nhập thủ công hoặc click **📄 Import** để import từ file `.txt`
- Click **➕ Thêm** để thêm row mới
- Click **📋** để duplicate row

### Bước 3: Cấu hình từng Row
- **Model**: DALL-E 3 / MAI Image 1 / GPT-4o
- **Tỷ lệ**: 1:1 / 7:4 / 4:7
- **Style**: None / Anime / Realistic / ...
- **📷**: Chọn ảnh tham chiếu

### Bước 4: Generate
- Click **🚀 BẮT ĐẦU TẠO ẢNH**
- Xem tiến độ ở progress bar và log

### Bước 5: Xem kết quả
- Click **📁** để mở thư mục output
- Click thumbnail để xem ảnh full

---

## ⌨️ Keyboard Shortcuts

| Phím | Chức năng |
|------|-----------|
| `Ctrl + N` | Thêm row mới |
| `Ctrl + Enter` | Bắt đầu generate |
| `Ctrl + S` | Lưu session |

---

## 📁 Cấu trúc thư mục

```
bing-image-creator-pro/
├── gui.py                 # Main GUI application
├── bing_image_creator.py  # Core image generation logic
├── main.py                # CLI entry point
├── config.yaml            # Configuration file
├── cookies.json           # Cookie file (auto-created)
├── prompt_history.json    # Prompt history (auto-created)
├── requirements.txt       # Dependencies
├── reference_images/      # Reference images folder
└── output/                # Generated images
    └── 2024-12-22/
        └── [timestamp]_[prompt]/
            ├── image_1.jpg
            ├── image_2.jpg
            └── prompt.txt
```

---

## ⚙️ Tùy chọn CLI

| Tham số | Mô tả |
|---------|-------|
| `-c, --cookie` | Bing _U cookie |
| `-p, --prompts-file` | File chứa prompts (mặc định: prompts.txt) |
| `-o, --output` | Thư mục output (mặc định: output) |
| `--prompt` | Single prompt |
| `--no-headless` | Hiển thị browser |
| `--model` | DALL-E 3 / MAI Image 1 / GPT-4o |
| `--ratio` | 1:1 / 7:4 / 4:7 |

---

## 📋 Requirements

- Python 3.8+
- Chrome/Chromium hoặc Edge browser
- Windows/Linux/Mac

### Dependencies
```
customtkinter
seleniumbase
pillow
pyyaml
```

---

## 🐛 Troubleshooting

### Cookie hết hạn
- Export cookie mới và import lại

### Browser không mở
- Cài đặt Chrome hoặc Edge browser
- Kiểm tra SeleniumBase đã cài đúng chưa

### Ảnh không tạo được
- Thử model khác (DALL-E 3 → MAI Image 1)
- Kiểm tra prompt không vi phạm content policy

---

## 📄 License

MIT License - Xem file [LICENSE](LICENSE) để biết thêm chi tiết.

---

## 🙏 Credits

- [Bing Image Creator](https://www.bing.com/images/create) by Microsoft
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) for modern GUI
- [SeleniumBase](https://github.com/seleniumbase/SeleniumBase) for browser automation
