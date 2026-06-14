import streamlit as st


def render_progress_panel(stats):
    st.markdown("### Tiến độ label")

    st.progress(stats["progress_ratio"])

    c1, c2 = st.columns(2)

    with c1:
        st.metric("Images", f'{stats["total_images"]:,}')
        st.metric("BBox đã label", f'{stats["labeled_annotations"]:,}')

    with c2:
        st.metric("Annotations", f'{stats["total_annotations"]:,}')
        st.metric("BBox còn thiếu", f'{stats["missing_annotations"]:,}')

    st.caption(
        f'Ảnh xong: {stats["done_images"]:,} | '
        f'Ảnh còn thiếu: {stats["missing_images"]:,} | '
        f'Ảnh không annotation: {stats["no_ann_images"]:,}'
    )
