import streamlit as st


def render_sidebar(datasets, current_dataset_key=None, dataset_state=None):
    st.sidebar.header("Dataset")

    dataset_options = {item["key"]: item["label"] for item in datasets}

    selected_dataset_key = st.sidebar.selectbox(
        "Chọn COCO dataset",
        options=list(dataset_options.keys()),
        format_func=lambda key: dataset_options[key],
        index=(
            list(dataset_options.keys()).index(current_dataset_key)
            if current_dataset_key in dataset_options
            else 0
        ),
    )

    st.sidebar.divider()

    st.sidebar.header("Bộ lọc ảnh")

    filter_mode = st.sidebar.radio(
        "Trạng thái label",
        options=[
            "missing",
            "unlabeled",
            "done",
            "no_annotation",
            "all",
        ],
        format_func=lambda x: {
            "missing": "Ảnh label thiếu",
            "unlabeled": "Ảnh chưa label bbox nào",
            "done": "Ảnh đã label xong",
            "no_annotation": "Ảnh không có annotation",
            "all": "Tất cả ảnh",
        }[x],
        index=0,
    )

    search_query = st.sidebar.text_input(
        "Tìm theo tên ảnh",
        placeholder="Nhập một phần tên ảnh...",
    )

    st.sidebar.divider()

    st.sidebar.header("Hướng dẫn nhanh")
    st.sidebar.markdown(
        """
        1. Chọn dataset / split.
        2. Chọn ảnh label thiếu.
        3. Click bbox trên ảnh.
        4. Nhập OCR text.
        5. Bấm **Save text**.
        6. Bấm **Next missing image**.
        """
    )

    st.sidebar.caption(
        "Màu bbox: đỏ = chưa có text, xanh = đã có text, vàng = bbox đang chọn."
    )

    return {
        "selected_dataset_key": selected_dataset_key,
        "filter_mode": filter_mode,
        "search_query": search_query,
    }
