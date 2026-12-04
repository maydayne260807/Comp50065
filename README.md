# CourtPulse Analytics — Basketball Sports Analytics App (COMP50065)

Ứng dụng phân tích bóng rổ gọn nhẹ bằng **Python + FastAPI (API Gateway) + Streamlit/Plotly + PostgreSQL 17**, khớp **100% với sơ đồ kiến trúc hệ thống đã nộp** cho học phần **COMP50065 (Data Structures & Algorithms)**.

## Cấu trúc dự án (gọn nhẹ, chỉ 8 file code + 1 file test)

```text
Comp50065/
├── run.py                  # Khởi chạy cả API Gateway (:8000) và Streamlit UI (:8501) bằng 1 lệnh
├── api.py                  # API Gateway (FastAPI) + Auth Token Verify + Core Analytics Engine
├── app.py                  # Giao diện Streamlit + Plotly gọi API qua HTTP / REST JSON (httpx)
├── db.py                   # PostgreSQL 17 (4 bảng: users, teams, players, game_stats) + seed mẫu
├── dsa/
│   ├── hash_map.py         # SimpleHashMap (Separate Chaining) lưu phiên đăng nhập O(1)
│   ├── segment_tree.py     # Binary Search + Segment Tree (O(log N) range stats)
│   ├── min_max_heap.py     # Min-Max Heap (O(1) peek, Top-K & Bottom-K)
│   ├── scheduler.py        # Backtracking lập lịch vòng tròn không trùng đội
│   └── lru_cache.py        # Hash Map + Doubly Linked List LRU Cache (O(1))
├── tests/
│   └── test_dsa.py         # Kiểm thử tự động toàn bộ 5 DSA bằng pytest
└── docs/
    └── PROJECT_SUMMARY.md  # Tóm tắt kiến trúc, Big-O, cách demo & câu hỏi Viva
```

## Cách chạy trên Windows

```powershell
# 1. Tạo file .env từ mẫu và điền mật khẩu PostgreSQL
copy .env.example .env

# 2. Cài thư viện (nếu chưa có .venv)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Chạy kiểm thử tự động
pytest -v

# 4. Chạy toàn bộ hệ thống (API Gateway + Web UI bằng 1 lệnh duy nhất)
python run.py
```

- **Web App UI**: http://localhost:8501 *(tài khoản demo: **`coach / coach123`** hoặc **`admin / admin123`**)*
- **API Gateway Swagger Docs**: http://127.0.0.1:8000/docs
