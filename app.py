import streamlit as st

from src.components.sidebar import render_sidebar
from src.components.viewer import render_viewer
from src.components.progress_panel import render_progress_panel
from src.core.coco_io import (
    find_coco_datasets,
    load_coco_working_copy,
    save_coco_working_copy,
    export_coco,
)
from src.core.label_state import (
    build_dataset_state,
    get_filtered_images,
    get_image_annotations,
    update_annotation_text,
    get_progress_stats,
)


st.set_page_config(
    page_title="OCR COCO Labeling Tool",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session():
    defaults = {
        "selected_dataset_key": None,
        "selected_image_id": None,
        "selected_annotation_id": None,
        "coco_data": None,
        "dataset_state": None,
        "working_json_path": None,
        "last_click": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def load_selected_dataset(dataset_record):
    coco_data, working_path = load_coco_working_copy(dataset_record)
    dataset_state = build_dataset_state(coco_data, dataset_record)

    st.session_state.coco_data = coco_data
    st.session_state.dataset_state = dataset_state
    st.session_state.working_json_path = working_path
    st.session_state.selected_annotation_id = None

    filtered_images = get_filtered_images(dataset_state, filter_mode="missing")
    if filtered_images:
        st.session_state.selected_image_id = filtered_images[0]["id"]
    else:
        all_images = dataset_state["images"]
        st.session_state.selected_image_id = all_images[0]["id"] if all_images else None


def main():
    init_session()

    st.title("OCR COCO Labeling Tool")
    st.caption(
        "Tool local để nhập text OCR cho bounding box đã có sẵn trong COCO dataset."
    )

    datasets = find_coco_datasets(root_dir="data/raw")

    if not datasets:
        st.warning(
            "Chưa tìm thấy file `_annotations.coco.json`. "
            "Hãy copy dataset COCO vào thư mục `data/raw/` rồi refresh lại app."
        )
        st.stop()

    sidebar_result = render_sidebar(
        datasets=datasets,
        current_dataset_key=st.session_state.selected_dataset_key,
        dataset_state=st.session_state.dataset_state,
    )

    selected_dataset_key = sidebar_result["selected_dataset_key"]
    filter_mode = sidebar_result["filter_mode"]
    search_query = sidebar_result["search_query"]

    dataset_lookup = {item["key"]: item for item in datasets}
    selected_dataset = dataset_lookup[selected_dataset_key]

    if st.session_state.selected_dataset_key != selected_dataset_key:
        st.session_state.selected_dataset_key = selected_dataset_key
        load_selected_dataset(selected_dataset)

    coco_data = st.session_state.coco_data
    dataset_state = st.session_state.dataset_state

    if coco_data is None or dataset_state is None:
        load_selected_dataset(selected_dataset)
        coco_data = st.session_state.coco_data
        dataset_state = st.session_state.dataset_state

    left_col, right_col = st.columns([0.72, 0.28], gap="large")

    with right_col:
        stats = get_progress_stats(dataset_state)
        render_progress_panel(stats)

        st.divider()

        filtered_images = get_filtered_images(
            dataset_state,
            filter_mode=filter_mode,
            search_query=search_query,
        )

        if not filtered_images:
            st.warning("Không có ảnh nào khớp với filter hiện tại.")
            st.stop()

        image_options = {
            img["id"]: f'{img["status_icon"]} {img["short_name"]} | {img["labeled_count"]}/{img["ann_count"]}'
            for img in filtered_images
        }

        current_image_id = st.session_state.selected_image_id
        valid_image_ids = list(image_options.keys())

        if current_image_id not in valid_image_ids:
            current_image_id = valid_image_ids[0]
            st.session_state.selected_image_id = current_image_id
            st.session_state.selected_annotation_id = None

        selected_image_id = st.selectbox(
            "Chọn ảnh",
            options=valid_image_ids,
            format_func=lambda img_id: image_options[img_id],
            index=valid_image_ids.index(current_image_id),
        )

        if selected_image_id != st.session_state.selected_image_id:
            st.session_state.selected_image_id = selected_image_id
            st.session_state.selected_annotation_id = None
            st.rerun()

        nav_a, nav_b = st.columns(2)
        with nav_a:
            if st.button("Previous", use_container_width=True):
                idx = valid_image_ids.index(st.session_state.selected_image_id)
                st.session_state.selected_image_id = valid_image_ids[max(0, idx - 1)]
                st.session_state.selected_annotation_id = None
                st.rerun()

        with nav_b:
            if st.button("Next", use_container_width=True):
                idx = valid_image_ids.index(st.session_state.selected_image_id)
                st.session_state.selected_image_id = valid_image_ids[min(len(valid_image_ids) - 1, idx + 1)]
                st.session_state.selected_annotation_id = None
                st.rerun()

        if st.button("Next missing image", use_container_width=True):
            missing_images = get_filtered_images(dataset_state, filter_mode="missing")
            if missing_images:
                current_idx = 0
                ids = [img["id"] for img in missing_images]
                if st.session_state.selected_image_id in ids:
                    current_idx = ids.index(st.session_state.selected_image_id)
                next_idx = min(len(ids) - 1, current_idx + 1)
                st.session_state.selected_image_id = ids[next_idx]
                st.session_state.selected_annotation_id = None
                st.rerun()
            else:
                st.success("Không còn ảnh thiếu label.")

        st.divider()

        anns = get_image_annotations(
            dataset_state,
            st.session_state.selected_image_id,
        )

        ann_options = {
            ann["id"]: f'#{ann["id"]} | {ann["status_icon"]} | {ann["preview_text"]} | box={ann["bbox_short"]}'
            for ann in anns
        }

        if anns:
            selected_ann_id = st.selectbox(
                "Chọn bbox / annotation",
                options=list(ann_options.keys()),
                format_func=lambda ann_id: ann_options[ann_id],
                index=(
                    list(ann_options.keys()).index(st.session_state.selected_annotation_id)
                    if st.session_state.selected_annotation_id in ann_options
                    else 0
                ),
            )

            st.session_state.selected_annotation_id = selected_ann_id

            selected_ann = next(
                ann for ann in anns if ann["id"] == st.session_state.selected_annotation_id
            )

            st.markdown("#### Nhập OCR text")
            new_text = st.text_input(
                "Text cho bbox đang chọn",
                value=selected_ann["text"],
                key=f'text_input_{selected_ann["id"]}',
            )

            save_col, clear_col = st.columns(2)

            with save_col:
                if st.button("Save text", type="primary", use_container_width=True):
                    update_annotation_text(
                        coco_data=st.session_state.coco_data,
                        annotation_id=selected_ann["id"],
                        text=new_text,
                    )
                    save_coco_working_copy(
                        st.session_state.coco_data,
                        st.session_state.working_json_path,
                    )
                    st.session_state.dataset_state = build_dataset_state(
                        st.session_state.coco_data,
                        selected_dataset,
                    )
                    st.success("Đã lưu text.")
                    st.rerun()

            with clear_col:
                if st.button("Clear", use_container_width=True):
                    update_annotation_text(
                        coco_data=st.session_state.coco_data,
                        annotation_id=selected_ann["id"],
                        text="",
                    )
                    save_coco_working_copy(
                        st.session_state.coco_data,
                        st.session_state.working_json_path,
                    )
                    st.session_state.dataset_state = build_dataset_state(
                        st.session_state.coco_data,
                        selected_dataset,
                    )
                    st.rerun()

            st.caption(
                f'Class: `{selected_ann["category_name"]}`  |  '
                f'BBox: `{selected_ann["bbox_short"]}`'
            )

        else:
            st.info("Ảnh này chưa có annotation.")

        st.divider()

        if st.button("Save working JSON", use_container_width=True):
            save_coco_working_copy(
                st.session_state.coco_data,
                st.session_state.working_json_path,
            )
            st.success(f"Đã lưu: {st.session_state.working_json_path}")

        if st.button("Export COCO JSON", use_container_width=True):
            export_path = export_coco(
                st.session_state.coco_data,
                selected_dataset,
            )
            st.success(f"Đã export: {export_path}")

    with left_col:
        render_viewer(
            dataset_state=dataset_state,
            image_id=st.session_state.selected_image_id,
            selected_annotation_id=st.session_state.selected_annotation_id,
        )


if __name__ == "__main__":
    main()
