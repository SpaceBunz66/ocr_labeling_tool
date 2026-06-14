from pathlib import Path

import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from streamlit_image_coordinates import streamlit_image_coordinates

from src.core.label_state import get_image_annotations


def get_font(size=18):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except Exception:
        return ImageFont.load_default()


def draw_annotations(image, annotations, selected_annotation_id=None):
    image = image.convert("RGB")
    draw = ImageDraw.Draw(image, "RGBA")
    font = get_font(16)

    for ann in annotations:
        x, y, w, h = ann["x"], ann["y"], ann["w"], ann["h"]
        x2, y2 = x + w, y + h

        is_selected = str(ann["id"]) == str(selected_annotation_id)
        has_text = bool(ann["text"].strip())

        if is_selected:
            outline = (255, 193, 7, 255)
            fill = (255, 193, 7, 45)
            width = 5
        elif has_text:
            outline = (25, 135, 84, 255)
            fill = (25, 135, 84, 35)
            width = 3
        else:
            outline = (220, 53, 69, 255)
            fill = (220, 53, 69, 35)
            width = 3

        draw.rectangle([x, y, x2, y2], outline=outline, width=width, fill=fill)

        label = ann["text"].strip() if has_text else f'#{ann["id"]}'
        label = label[:32]

        text_bbox = draw.textbbox((x, y), label, font=font)
        tw = text_bbox[2] - text_bbox[0]
        th = text_bbox[3] - text_bbox[1]

        draw.rectangle(
            [x, max(0, y - th - 8), x + tw + 8, y],
            fill=(255, 255, 255, 210),
        )
        draw.text(
            (x + 4, max(0, y - th - 6)),
            label,
            fill=(0, 0, 0, 255),
            font=font,
        )

    return image


def find_clicked_annotation(click_x, click_y, annotations):
    if click_x is None or click_y is None:
        return None

    candidates = []

    for ann in annotations:
        x, y, w, h = ann["x"], ann["y"], ann["w"], ann["h"]
        x2, y2 = x + w, y + h

        if x <= click_x <= x2 and y <= click_y <= y2:
            area = w * h
            candidates.append((area, ann))

    if not candidates:
        return None

    # Nếu click trúng nhiều bbox chồng nhau, chọn box nhỏ nhất.
    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]


def render_viewer(dataset_state, image_id, selected_annotation_id=None):
    image_record = next(
        (img for img in dataset_state["images"] if str(img["id"]) == str(image_id)),
        None,
    )

    if image_record is None:
        st.warning("Không tìm thấy ảnh.")
        return

    image_path = Path(image_record["path"])

    st.markdown("### Image viewer")
    st.caption(str(image_path))

    if not image_path.exists():
        st.error(f"Không tìm thấy file ảnh: {image_path}")
        return

    annotations = get_image_annotations(dataset_state, image_id)

    image = Image.open(image_path)
    rendered_image = draw_annotations(
        image=image,
        annotations=annotations,
        selected_annotation_id=selected_annotation_id,
    )

    st.info(
        "Click trực tiếp vào bbox để chọn nhanh annotation. "
        "Sau khi chọn, nhập text ở panel bên phải."
    )

    click_result = streamlit_image_coordinates(
        rendered_image,
        key=f"image_click_{image_id}",
    )

    if click_result:
        clicked_ann = find_clicked_annotation(
            click_result.get("x"),
            click_result.get("y"),
            annotations,
        )

        if clicked_ann is not None:
            st.session_state.selected_annotation_id = clicked_ann["id"]
            st.rerun()

    with st.expander("Danh sách bbox trong ảnh này", expanded=False):
        if not annotations:
            st.write("Ảnh này không có bbox.")
        else:
            for ann in annotations:
                icon = ann["status_icon"]
                selected = " ← đang chọn" if str(ann["id"]) == str(selected_annotation_id) else ""
                st.write(
                    f'{icon} `#{ann["id"]}` | `{ann["category_name"]}` | '
                    f'`{ann["bbox_short"]}` | text: **{ann["preview_text"]}**{selected}'
                )
