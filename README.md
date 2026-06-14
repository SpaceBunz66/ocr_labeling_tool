# OCR COCO Labeling Tool

Tool Streamlit chạy local để nhập `text` OCR cho các bounding box đã có sẵn trong dataset COCO.

## 1. Cấu trúc Folder

```txt
data/raw/
├─ game-text/
│  ├─ train/
│  │  ├─ _annotations.coco.json
│  │  ├─ image_001.jpg
│  │  └─ ...
│  ├─ valid/
│  └─ test/
│
└─ dataset-24-03-2025/
   ├─ train/
   ├─ valid/
   └─ test/
```

Miễn là mỗi split có file:

```txt
_annotations.coco.json
```

## 2. Cài thư viện

```bash
pip install -r requirements.txt
```

## 3. Chạy app

```bash
streamlit run app.py
```

Sau đó mở:

```txt
http://localhost:8501
```

## 4. File output

Bản working copy tại:

```txt
data/exports/<dataset>__<split>__working.coco.json
```

Khi bấm export, tạo file:

```txt
data/exports/<dataset>__<split>__exported.coco.json
```
