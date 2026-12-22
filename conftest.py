"""Mỗi test bắt đầu với danh tính tầng kho = None (hệ thống) — test gọi thẳng `oauth.nguoi_nho`/route trong luồng test
không được để danh tính phụ huynh lọt sang test sau (cách ly gia đình, `kho._AI`).

Test ngược (chứng minh bộ test cách ly có răng): `TEST_TAT_CACH_LY=1 python -m pytest test_cach_ly_gia_dinh.py` phải ĐỎ."""
import os

import pytest


@pytest.fixture(autouse=True)
def _kho_ai_sach():
    import kho
    tok = kho._AI.set(None)
    # TEST_TAT_CACH_LY=1 ⇒ tắt lớp kiểm tập trung cho CẢ bộ test — test ngược: test_cach_ly_gia_dinh.py phải đỏ.
    kho.KIEM_CHU = not os.environ.get("TEST_TAT_CACH_LY")
    yield
    try:
        kho._AI.reset(tok)
    except ValueError:
        kho._AI.set(None)

os.environ.setdefault("GIAO_VIEN_SOAT", "0")            # #318: L1 giả của các bộ test chỉ đáp câu giảng; lượt soát thử riêng ở test_giao_vien.py
