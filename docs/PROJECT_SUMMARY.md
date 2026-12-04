# Tóm tắt Dự án & Hướng dẫn Thuyết trình COMP50065 — CourtPulse Analytics

Tài liệu gọn này tổng hợp toàn bộ những gì bạn cần nắm để **làm Slide PowerPoint** và **trả lời Viva 15 phút** — khớp **100% sơ đồ kiến trúc đã nộp**.

---

## 1. Kiến trúc Hệ thống (Khớp 100% Sơ đồ đã nộp)

```mermaid
flowchart TB
    UI["USER INTERFACE LAYER<br/>Streamlit + Plotly App (app.py)"]
    GW{{"API GATEWAY<br/>FastAPI (api.py)"}}
    AUTH["Authentication Service<br/>SimpleHashMap O(1)"]
    ENGINE["CORE ANALYTICS ENGINE<br/>Rolling Stats | Leaderboard | Scheduler"]
    DB[("PostgreSQL 17<br/>users, teams, players, game_stats")]
    CACHE[("LRU Cache Service<br/>Hash Map + Doubly Linked List")]

    UI <-->|"HTTP / REST JSON"| GW
    GW <-->|"Verify Token"| AUTH
    GW <-->|"Route Requests"| ENGINE
    ENGINE <-->|"Read / Write"| DB
    ENGINE <-->|"Fast Cache Lookup"| CACHE
```

- **PostgreSQL 17 (4 bảng dễ nhớ trong `db.py`)**:
  1. `users(id, username, password_hash, role)` — tài khoản đăng nhập (SHA-256 + salt; có sẵn `coach/coach123`, `admin/admin123`).
  2. `teams(id, name, abbreviation)` — 6 đội bóng rổ.
  3. `players(id, team_id, full_name, position)` — 30 cầu thủ (`PG`, `SG`, `SF`, `PF`, `C`).
  4. `game_stats(id, player_id, game_date, opponent, points, rebounds, assists)` — 300 dòng thống kê trận đấu.

---

## 2. Mapping từng Khối trong Sơ đồ $\leftrightarrow$ Code & Độ phức tạp

| Khối trong Kiến trúc | File Code | Thuật toán / Cấu trúc dữ liệu | Time Complexity | Space Complexity |
| :--- | :--- | :--- | :--- | :---: |
| **Web App UI** | `app.py` | Streamlit + Plotly + `httpx` (HTTP/REST JSON) | — | — |
| **API Gateway** | `api.py` | FastAPI Routes + Bearer Token `verify_token()` | $O(1)$ avg | $O(1)$ |
| **Authentication Service** | `dsa/hash_map.py` | `SimpleHashMap` (Separate Chaining) | Average: **$O(1)$** / Worst: $O(N)$ | $O(N + M)$ |
| **Rolling Stats & Range Module** | `dsa/segment_tree.py` | **Binary Search** + **Segment Tree** | Build: $O(N)$ / Query & Update: **$O(\log N)$** | $O(N)$ |
| **Leaderboard & Top-K Module** | `dsa/min_max_heap.py` | **Min-Max Heap** (Atkinson et al., 1986) | Build: $O(N)$ / Peek: **$O(1)$** / Top-K & Bottom-K: $O(K \log N)$ | $O(N)$ |
| **Schedule Module** | `dsa/scheduler.py` | **Backtracking** Round-Robin | Worst-case: $O(R^M)$ | $O(M + R \cdot T)$ |
| **Cache Service** | `dsa/lru_cache.py` | **LRU Cache** (Hash Map + Doubly Linked List) | `get` / `put` / `evict`: **$O(1)$** | $O(\text{capacity})$ |

---

## 3. Lý do chọn từng thuật toán (trả lời Viva)

1. **Tại sao có tầng API Gateway (`api.py`) tách khỏi UI (`app.py`)?**
   - Tách riêng giao diện và logic phân tích qua `HTTP / REST JSON`: mọi request đều đi qua `verify_token()` kiểm tra phiên đăng nhập bằng `SimpleHashMap` trong $O(1)$ trước khi chạm vào Core Analytics Engine, đồng thời dễ mở rộng sang Mobile App hoặc Web khác sau này.
2. **Tại sao dùng Segment Tree + Binary Search thay vì Linear Scan?**
   - Duyệt thường tốn $O(N)$ cho mỗi truy vấn khoảng ngày. Khi dữ liệu tăng lên 20.000 trận, **Segment Tree** chỉ tốn $O(\log N)$ — nhanh hơn hàng chục lần, trả cùng lúc `Sum`, `Average`, `Min`, `Max` và hỗ trợ cập nhật $O(\log N)$.
3. **Tại sao dùng Min-Max Heap thay vì `sorted()` hay 2 Heap riêng?**
   - `sorted()` tốn $O(N \log N)$ cho toàn bộ danh sách mỗi lần lấy Top-K. Dùng 2 Heap riêng tốn gấp đôi bộ nhớ. **Min-Max Heap** chỉ dùng **1 mảng duy nhất** nhưng xem được ngay cả người cao nhất (`peek_max`) và thấp nhất (`peek_min`) trong $O(1)$.
4. **Tại sao dùng Backtracking cho lập lịch giải đấu?**
   - Lập lịch vòng tròn là bài toán ràng buộc (mỗi cặp đấu 1 lần, không đội nào đá trùng vòng). Backtracking thử gán từng trận vào vòng hợp lệ; nếu gặp bế tắc thì quay lui (*undo*) và thử nhánh khác để đảm bảo lịch cuối cùng **0 xung đột**.
5. **Tại sao LRU Cache phải kết hợp cả Hash Map và Doubly Linked List?**
   - Hash Map tìm nhanh $O(1)$ nhưng không theo dõi thứ tự cũ/mới; Doubly Linked List đưa lên đầu/xóa đuôi $O(1)$ nhưng dò tìm $O(C)$. Kết hợp cả hai giúp **mọi thao tác `get`, `put`, `evict` đều đạt $O(1)$**.

---

## 4. Kịch bản Demo 2–3 phút

1. Chạy `.\.venv\Scripts\python.exe run.py` (mở sẵn `http://localhost:8501` và `http://127.0.0.1:8000/docs`).
2. **Login**: Bấm `Quick Coach Login` (`coach / coach123`) $\rightarrow$ giải thích UI vừa gọi `POST /auth/login` lên API Gateway và lưu token vào `SimpleHashMap`.
3. **Tab 1 (Rolling Stats)**: Chọn 1 cầu thủ $\rightarrow$ `Date Range` $\rightarrow$ chỉ `CACHE MISS` $\rightarrow$ truy vấn lại ra **`CACHE HIT (O(1))`**. Mở form thêm 1 trận mới (`POST /games`) để chứng minh ghi **PostgreSQL** & tự xóa cache.
4. **Tab 2 (Leaderboard)**: Chọn `K = 5` $\rightarrow$ chỉ `peek_max()`, `peek_min()` và 2 biểu đồ Top-5 / Bottom-5 từ 1 `MinMaxHeap`.
5. **Tab 3 (Schedule)**: Chọn **6 teams** $\rightarrow$ bấm `Generate Conflict-Free Schedule` $\rightarrow$ 15 trận / 5 vòng / **0 xung đột**.
6. **Tab 4 (LRU Cache & Speed Test)**: Xem danh sách `MRU → LRU` và bấm `Run Speed Comparison` để giảng viên thấy đường cong $O(\log N)$ vs $O(N)$.

---

## 5. Tài liệu tham khảo (Harvard Style — đưa lên Slide cuối)

- Atkinson, M.D., Sack, J.R., Santoro, N. and Strothotte, T. (1986) 'Min-max heaps and generalized priority queues', *Communications of the ACM*, 29(10), pp. 996–1000.
- Cormen, T.H., Leiserson, C.E., Rivest, R.L. and Stein, C. (2022) *Introduction to Algorithms*. 4th edn. Cambridge, MA: MIT Press.
- Goodrich, M.T., Tamassia, R. and Goldwasser, M.H. (2013) *Data Structures and Algorithms in Python*. Hoboken, NJ: John Wiley & Sons.
- Russell, S. and Norvig, P. (2021) *Artificial Intelligence: A Modern Approach*. 4th edn. Harlow: Pearson Education.
