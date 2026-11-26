# Kế hoạch Dự án: CourtPulse Analytics — Ứng dụng Phân tích Bóng rổ & Lập lịch Giải đấu (Python + Streamlit + Plotly + PostgreSQL)

> [!IMPORTANT]
> **Lưu ý Quy định Nộp bài COMP50065 (`COMP50065_DSA 1-1 Autumn_2026.pdf`)**
> 1. **Ngôn ngữ lập trình**: Sử dụng **100% Python** — đáp ứng **đúng hoàn toàn** yêu cầu Mục 5 (*"Develop a working Python application..."*).
> 2. **Duyệt đề tài (Topic Approval)**: Bắt buộc đăng ký và xin duyệt đề tài với Module Leader (**Dr. Anam Ashraf**) trước hạn (*first-come, first-served*, không trùng đề tài với sinh viên khác).
> 3. **Hình thức nộp & Bảo vệ**: Nộp slide bằng **Microsoft PowerPoint (`.pptx`)** đặt tên theo **Student Number**, **KHÔNG ghi tên cá nhân** trên slide, trích dẫn theo chuẩn **Harvard**, và bảo vệ thực hành cá nhân **15 phút (Practical Presentation + Viva)**.

---

## 1. Tổng quan Dự án (Project Overview)

### 1.1. Thông tin học phần & Định hướng
- **Học phần**: COMP50065 – Data Structures and Algorithms (BUV / University of Staffordshire)
- **Hình thức đánh giá**: Individual Practical Assessment Presentation (100% trọng số)
- **Lĩnh vực**: **Sports Analytics — Bóng rổ (Basketball / NBA-style Analytics)**
- **Tên dự án đề xuất**: **CourtPulse Analytics** — *Algorithmic Basketball Performance Analytics & Tournament Scheduling App*
- **Kiến trúc tổng thể**: **Streamlit + Plotly App UI** (Responsive Web / Mobile Browser) $\leftrightarrow$ **HTTP / REST JSON** $\leftrightarrow$ **FastAPI API Gateway & Core Analytics Engine (Python)** $\leftrightarrow$ **PostgreSQL 16 + Custom LRU Cache**

### 1.2. Bài toán thực tế trong Bóng rổ (Problem Statement)
Trong phân tích bóng rổ chuyên nghiệp (như NBA / EuroLeague / VBA), một mùa giải gồm hàng trăm trận đấu và hàng chục nghìn dòng box-score cầu thủ (`PTS`, `REB`, `AST`, `STL`, `BLK`, `FG%`, `3P%`, `TOV`, `PER / Efficiency`). Các ban huấn luyện và ban tổ chức giải đấu đối mặt với 4 bài toán tính toán cốt lõi:
1. **Phân tích phong độ theo chuỗi trận & khoảng ngày (Rolling Stats & Range Queries)**: HLV cần tra cứu nhanh trung bình điểm (`PPG`), tổng kiến tạo (`AST`), hiệu suất cao nhất/thấp nhất (`Max/Min EFF`), hoặc phong độ $W$ trận gần nhất (ví dụ: *Last 5 / Last 10 Games*) của cầu thủ/đội bóng trong bất kỳ khoảng thời gian $[t_1, t_2]$ nào, ngay cả khi dữ liệu box-score mới được cập nhật sau mỗi trận.
2. **Bảng xếp hạng 2 đầu (Dynamic Top-K MVP & Bottom-K Slump Leaderboards)**: Chuyên viên phân tích cần trích xuất đồng thời **Top-K** cầu thủ xuất sắc nhất (MVP Race, Scoring Leaders, Efficiency Leaders) và **Bottom-K** cầu thủ đang sa sút phong độ (Slump Watch / Turnover Leaders) mà không phải sắp xếp lại toàn bộ danh sách $O(N \log N)$ mỗi lần lọc hoặc cập nhật.
3. **Lập lịch thi đấu Bóng rổ có ràng buộc & Đồ thị đối đầu (Schedule & Matchup Graph)**: Lập lịch giải đấu bóng rổ phải giải quyết bài toán thỏa mãn ràng buộc (CSP): không đội nào đá 2 trận cùng ngày, tránh trùng nhà thi đấu (Arena), **hạn chế đá Back-to-Back (2 ngày liên tiếp) / đảm bảo ngày nghỉ tối thiểu (`min_rest_days`)**, và cân bằng chuỗi trận sân nhà/sân khách (`Home/Away Stand`). Đồng thời cần phân tích mạng lưới đối đầu trực tiếp (Head-to-Head Matchup Graph).
4. **Hiệu năng truy vấn lặp & Xác thực tốc độ cao**: Các màn hình dashboard liên tục gọi truy vấn tổng hợp và xác thực phiên đăng nhập; nếu truy vấn thẳng PostgreSQL mỗi lần sẽ gây độ trễ cao và nghẽn cổ chai.

### 1.3. Mục tiêu dự án (Objectives)
- Xây dựng ứng dụng phân tích thể thao **100% Python** với giao diện tương tác **Streamlit + Plotly** kết nối tới **FastAPI Backend** qua `HTTP / REST JSON` và lưu trữ bền vững trên **PostgreSQL 16**, bám sát 100% ảnh kiến trúc hệ thống (`d1e51fd6-9c7c-48fb-a947-44fc26926fca.jpg`).
- **Tự cài đặt 100% từ đầu (from scratch)** toàn bộ 5 nhóm cấu trúc dữ liệu & giải thuật cốt lõi bằng **Pure Python** trong package `backend/dsa/` (không dùng `dict`, `heapq`, `bisect`, `functools.lru_cache` thay cho lõi thuật toán chính):
  1. **Segment Tree & Binary Search**
  2. **Min-Max Heap**
  3. **Backtracking (MRV + Forward Checking) & Matchup Graph**
  4. **Custom Hash Map**
  5. **LRU Cache (Custom Hash Map + Doubly Linked List)**
- Kiểm chứng đầy đủ bằng **pytest** (Unit + Integration + Edge Cases) và **Empirical Benchmark Suite** đo thời gian thực thi (ms/µs) so sánh thuật toán tối ưu với thuật toán cơ bản (naive baseline), trực quan hóa bằng **Plotly** để chứng minh độ phức tạp Big-O.

### 1.4. Đối tượng sử dụng (Stakeholders)
- **Huấn luyện viên & Chuyên viên phân tích (Coaches & Basketball Analysts)**: Theo dõi phong độ chuỗi trận (Last-N / Date Range), phát hiện cầu thủ đạt đỉnh hoặc sa sút (Top-K / Bottom-K), xem lịch sử đối đầu (Head-to-Head).
- **Ban tổ chức giải đấu (League Schedulers)**: Sinh lịch thi đấu bóng rổ không xung đột sân/ngày nghỉ, nhập kết quả & box-score sau từng trận.
- **Quản trị viên hệ thống (System Admins)**: Quản lý tài khoản, giám sát tỷ lệ Cache Hit/Miss của LRU Cache, độ va chạm Hash Map và chạy Benchmark hiệu năng.

---

## 2. Kiến trúc Hệ thống (System Architecture)

Bám sát 100% sơ đồ kiến trúc hệ thống (`d1e51fd6-9c7c-48fb-a947-44fc26926fca.jpg`):

```mermaid
flowchart TB
    subgraph UI["USER INTERFACE LAYER"]
        APP["Streamlit + Plotly App UI<br/>(Interactive Web / Mobile Responsive - Python)"]
    end

    GW{{"API GATEWAY<br/>(FastAPI Router + Auth Middleware)"}}

    subgraph LOGIC["APPLICATION LOGIC LAYER (Python / FastAPI)"]
        AUTH["Authentication Service<br/>(Session & Token Verification)"]
        ENGINE["CORE ANALYTICS ENGINE<br/>(Orchestrator & Cache Coordinator)"]
        M1["Rolling Stats & Range Module"]
        M2["Leaderboard & Top-K Module"]
        M3["Schedule & Matchup Graph Module"]
    end

    subgraph STORAGE["DATA ACCESS & STORAGE LAYER"]
        DB[("PostgreSQL 16 Database<br/>Persistent Match & Player Data")]
        CACHE[("Cache Service<br/>Custom Hash Map + Doubly Linked List LRU")]
    end

    subgraph ALGO["ALGORITHM INTEGRATION POINTS (Pure Python DSA)"]
        A1["Segment Tree &<br/>Binary Search"]
        A2["Min-Max Heap"]
        A3["Backtracking &<br/>Matchup Graph"]
        A4["Custom Hash Map"]
    end

    APP <-->|"HTTP / REST JSON (httpx)"| GW
    GW <-->|"Route Requests"| ENGINE
    GW <-->|"Verify Token"| AUTH

    ENGINE -->|"Range / Stat Query"| M1
    ENGINE -->|"Top-K / Rankings"| M2
    ENGINE -->|"Schedule / Graph Query"| M3

    ENGINE <-->|"Read / Write (psycopg)"| DB
    ENGINE <-->|"Fast Cache Lookup"| CACHE

    M1 -.->|"Algorithm Call"| A1
    M2 -.->|"Algorithm Call"| A2
    M3 -.->|"Algorithm Call"| A3
    AUTH -.->|"Algorithm Call"| A4
```

### Luồng xử lý Request End-to-End
1. **Streamlit App UI** gửi HTTP Request dạng JSON (kèm header `Authorization: Bearer <token>` lưu trong `st.session_state`) thông qua `httpx` tới **FastAPI API Gateway**.
2. **API Gateway Middleware** gọi **Authentication Service** kiểm tra token bằng **Custom Hash Map** trong $O(1)$ trung bình. Token không hợp lệ hoặc hết hạn $\rightarrow$ trả `401 Unauthorized`.
3. Request hợp lệ được định tuyến vào **Core Analytics Engine**.
4. **Core Analytics Engine** tra cứu **LRU Cache** (`Fast Cache Lookup`, $O(1)$):
   - **Cache Hit**: Đẩy node lên đầu Doubly Linked List (MRU), tăng `cache_hits`, trả JSON ngay lập tức.
   - **Cache Miss**: Đọc/đồng bộ dữ liệu từ **PostgreSQL 16**, chạy module DSA tương ứng (**Segment Tree + Binary Search**, **Min-Max Heap**, hoặc **Backtracking + Matchup Graph**), lưu kết quả vào **LRU Cache**, tăng `cache_misses` và trả JSON.
5. Khi có thao tác **Ghi trận đấu / Box-score mới** (`POST/PUT`): Ghi vào **PostgreSQL**, cập nhật cục bộ Segment Tree ($O(\log N)$) & Matchup Graph, đồng thời **vô hiệu hóa (invalidate)** các khóa cache liên quan trong LRU Cache để đảm bảo nhất quán dữ liệu.

---

## 3. Công nghệ sử dụng & Chuẩn bị Môi trường

### 3.1. Tech Stack (100% Python + PostgreSQL)

| Thành phần | Công nghệ | Vai trò |
| :--- | :--- | :--- |
| **Ngôn ngữ chính** | **Python 3.11 hoặc 3.12** | Toàn bộ hệ thống (DSA Core, Backend API, Streamlit App UI, Testing, Benchmark). |
| **App UI & Biểu đồ** | **Streamlit (`streamlit`)** + **Plotly (`plotly`)** + **`kaleido`** | Giao diện Web/Mobile responsive trực quan (Sidebar navigation, KPI metrics, bảng lọc dữ liệu) + biểu đồ tương tác (zoom, hover tooltip, xuất trực tiếp ảnh PNG 300 DPI đưa vào Slide). |
| **HTTP Client (UI $\rightarrow$ Gateway)** | **httpx** | Gửi request `HTTP / REST JSON` từ Streamlit App tới FastAPI Gateway (giữ đúng kiến trúc tách tầng trong sơ đồ). |
| **API Gateway & Backend** | **FastAPI + Uvicorn + Pydantic v2** | Tầng API Gateway (Middleware xác thực + Routing) & REST JSON Endpoints nhanh, tự sinh Swagger Docs (`/docs`). |
| **Database** | **PostgreSQL 16** + **`psycopg[binary]` (psycopg3)** | Lưu trữ bền vững dữ liệu đội bóng, nhà thi đấu, cầu thủ, trận đấu và box-score; dùng SQL migration rõ ràng. |
| **Testing & Benchmark** | **pytest + pytest-cov + time.perf_counter** | Unit test lõi DSA, Integration test API/DB, và đo hiệu năng thực nghiệm chính xác tới microsecond (µs). |

### 3.2. Chuẩn bị Môi trường trên máy Windows hiện tại
Qua kiểm tra môi trường, máy hiện chưa có sẵn Python và PostgreSQL. Cần cài 2 công cụ ở **Phase 0**:
1. **Python 3.12 (64-bit)** từ [python.org](https://www.python.org/downloads/) *(nhớ tick chọn **"Add python.exe to PATH"** khi cài)*.
2. **PostgreSQL 16** từ [postgresql.org](https://www.postgresql.org/download/windows/) *(đi kèm pgAdmin 4 và `psql`, ghi nhớ mật khẩu user `postgres`)* — hoặc dùng Docker Desktop với `docker-compose.yml`.
3. Tạo virtual environment trong `Comp50065/`:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

---

## 4. Thiết kế Chi tiết Cấu trúc Dữ liệu & Giải thuật (`backend/dsa/`)

> [!NOTE]
> **Nguyên tắc học thuật cho COMP50065**: Toàn bộ 5 nhóm DSA cốt lõi được viết bằng **Pure Python** từ đầu (chỉ dùng `list` cơ bản của Python làm mảng nền cho cấu trúc cây/heap/bucket), tuyệt đối không dùng `dict`, `heapq`, `bisect`, hay `functools.lru_cache` thay thế cho các thuật toán được chấm điểm.

### 4.1. Bảng tổng hợp DSA & Độ phức tạp (Complexity Summary)

| Module Kiến trúc | Cấu trúc dữ liệu & Thuật toán | Thao tác chính | Time Complexity | Space Complexity | Baseline so sánh |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Rolling Stats & Range Module** | **Segment Tree** + **Binary Search** | Build / Range Query / Point Update / Date Lookup | Build: $O(N)$<br>Query: $O(\log N)$<br>Update: $O(\log N)$<br>Binary Search: $O(\log N)$ | $O(4N) = O(N)$ | Linear Scan $O(N)$/query hoặc Prefix Sum (Update $O(N)$, không có Min/Max động) |
| **Leaderboard & Top-K Module** | **Min-Max Heap** | Build / Peek Min & Max / Insert / Extract Min & Max / Top-K & Bottom-K | Build (Floyd): $O(N)$<br>Peek: $O(1)$<br>Insert/Extract: $O(\log N)$<br>Top-K + Bottom-K: $O(K \log N)$ | $O(N)$ | Full Sort (`TimSort`) $O(N \log N)$ mỗi truy vấn hoặc 2 Heap riêng tốn $2\times$ bộ nhớ |
| **Schedule & Matchup Graph Module** | **Backtracking (MRV + Forward Checking)** + **Adjacency List Graph** | Sinh lịch thi đấu có ràng buộc / Truy vấn đối đầu & đường đi thắng bắc cầu | Backtracking Worst-case: $O(b^d)$ *(cắt tỉa giảm hàng trăm lần thực tế)*<br>Graph BFS: $O(V + E)$ | $O(V + E + d)$ | Naive Backtracking không cắt tỉa (đo số node duyệt & thời gian) |
| **Authentication Service** | **Custom Hash Map** (Separate Chaining + Dynamic Rehashing) | `put` / `get` / `delete` Session Token & Rate-Limit Counter | Average: $O(1)$<br>Worst-case: $O(N)$<br>Amortized Resize: $O(1)$ | $O(N)$ | Linear Search trên danh sách session $O(N)$ |
| **Cache Service** | **LRU Cache** (Custom Hash Map + Doubly Linked List) | `get(key)` / `put(key, value)` / `evict_lru()` | $O(1)$ cho mọi thao tác | $O(C)$ ($C$: dung lượng cache) | Truy vấn trực tiếp PostgreSQL + tính toán lại |

### 4.2. Chi tiết triển khai từng Module DSA cho Bóng rổ

#### A. Segment Tree & Binary Search (`rolling_stats`)
- **Dữ liệu đầu vào**: Chuỗi box-score của một cầu thủ (hoặc đội bóng) được sắp xếp tăng dần theo `game_date` (epoch timestamp), hỗ trợ các chỉ số bóng rổ: `points (PTS)`, `rebounds (REB)`, `assists (AST)`, `steals (STL)`, `blocks (BLK)`, `fg_pct`, `three_pt_pct`, và `efficiency (EFF)` theo công thức chuẩn NBA:
  $$\text{EFF} = \text{PTS} + \text{REB} + \text{AST} + \text{STL} + \text{BLK} - (\text{FGA} - \text{FGM}) - (\text{FTA} - \text{FTM}) - \text{TOV}$$
- **`DateRangeBinarySearch`**:
  - `lower_bound(timestamps, start_ts)` $\rightarrow$ tìm chỉ số trận đầu tiên $\ge t_1$ trong $O(\log N)$.
  - `upper_bound(timestamps, end_ts)` $\rightarrow$ tìm chỉ số trận cuối cùng $\le t_2$ trong $O(\log N)$.
  - `find_milestone_game(prefix_points, target)` $\rightarrow$ tìm trận đầu tiên cầu thủ đạt mốc điểm sự nghiệp (ví dụ: chạm mốc 500 điểm mùa giải).
- **`StatsSegmentTree`**:
  - Mỗi node lưu `StatNode(total, min_val, max_val, count)`.
  - `query_range(left, right)` $\rightarrow$ trả về đồng thời `sum`, `avg = total / count`, `min`, `max` trong $O(\log N)$.
  - `query_last_w_games(w)` $\rightarrow$ truy vấn cửa sổ trượt $W$ trận gần nhất (ví dụ: Last 5 / Last 10 games) trong $O(\log N)$.
  - `update(index, new_val)` $\rightarrow$ cập nhật tức thì khi nhập/sửa box-score trận mới trong $O(\log N)$.

#### B. Min-Max Heap (`leaderboard`)
- **Cấu trúc**: Cây nhị phân hoàn chỉnh lưu trên mảng 0-indexed:
  - Tầng chẵn ($\lfloor \log_2(i + 1) \rfloor \bmod 2 == 0$): **Min-level** (nhỏ hơn hoặc bằng toàn bộ hậu duệ).
  - Tầng lẻ: **Max-level** (lớn hơn hoặc bằng toàn bộ hậu duệ).
- **Thao tác cốt lõi**: `build()`, `insert()`, `peek_min()`, `peek_max()`, `extract_min()`, `extract_max()`, `get_top_k(k)`, `get_bottom_k(k)` (sao chép nhẹ hoặc trích xuất không phá hủy heap chính).
- **Ứng dụng bóng rổ**: Hiển thị song song **Top-K MVP / Scoring / Efficiency Leaders** và **Bottom-K Slump Watch** theo vị trí (`PG`, `SG`, `SF`, `PF`, `C`, hoặc `ALL`) từ cùng một cấu trúc dữ liệu duy nhất.

#### C. Backtracking + Matchup Graph (`schedule_graph`)
- **`MatchupGraph`** (Adjacency List tự cài bằng Custom Hash Map + danh sách cạnh):
  - Đỉnh: Các đội bóng rổ (`Team`).
  - Cạnh có trọng số: Thống kê đối đầu (`wins`, `losses`, `points_for`, `points_against`, `point_diff`, `last_meetings`).
  - Thuật toán trên đồ thị: Tra cứu đối đầu trực tiếp (Head-to-Head), **BFS tìm chuỗi thắng bắc cầu ngắn nhất** (*"Team A thắng Team B, Team B thắng Team C"*) và phân tích độ mạnh lịch thi đấu (**Strength of Schedule — SOS**).
- **`BacktrackingScheduler`** (Lập lịch giải Bóng rổ):
  - **Ràng buộc thực tế (Basketball Constraints)**:
    1. Mỗi cặp đội gặp nhau đúng số lượt cấu hình (1 lượt hoặc 2 lượt sân nhà/khách).
    2. Không đội nào thi đấu 2 trận trong cùng một ngày thi đấu (Matchday).
    3. Không trùng nhà thi đấu (`arena_id`) cùng ngày.
    4. **Không đá Back-to-Back (hoặc đảm bảo tối thiểu `min_rest_days` ngày nghỉ giữa 2 trận của cùng một đội)**.
    5. Giới hạn chuỗi trận liên tiếp sân nhà hoặc sân khách (`max_consecutive_home_away`, ví dụ $\le 2$).
  - **Tối ưu hóa**: Kết hợp **Forward Checking** + **MRV (Minimum Remaining Values)** để cắt tỉa nhánh sớm; ghi nhận `nodes_explored`, `branches_pruned`, `elapsed_ms` để so sánh trực tiếp với chế độ **Naive Backtracking (tắt pruning)** ngay trên màn hình Streamlit!

#### D. Custom Hash Map (`auth`)
- **Cấu trúc**: Mảng bucket + **Separate Chaining** (danh sách liên kết tại mỗi bucket), tự cài đặt hàm băm chuỗi (Polynomial Rolling Hash / FNV-1a mix) để tránh dùng `dict` tích hợp cho kho lưu session.
- **Tự động mở rộng (`rehash`)**: Khi `load_factor = size / capacity > 0.75`, nhân đôi `capacity` và băm lại toàn bộ phần tử.
- **Tích hợp TTL & Metrics**: Mỗi token lưu thời điểm hết hạn (`expires_at`), tự động thống kê `collision_count`, `max_chain_length`, `load_factor`, `rehash_count` hiển thị lên màn hình System Monitor.

#### E. LRU Cache (`cache_service`: Custom Hash Map + Doubly Linked List)
- **Cấu trúc**: Kết hợp trực tiếp `CustomHashMap` (tra cứu `key -> Node` trong $O(1)$) và `DoublyLinkedList` có 2 nút giả `head` (MRU) / `tail` (LRU) để di chuyển và loại bỏ nút trong $O(1)$.
- **Chức năng bổ sung**:
  - `invalidate_prefix(prefix)`: Khi có trận đấu hoặc box-score mới được ghi xuống PostgreSQL, chỉ xóa các cache key bị ảnh hưởng (ví dụ: `rolling:player:12:*` và `leaderboard:*`).
  - `get_snapshot()`: Trả về thứ tự thực tế các key từ MRU $\rightarrow$ LRU cùng `hits`, `misses`, `hit_rate`, `evictions` để hiển thị trực quan trên Streamlit UI khi demo!

---

## 5. Thiết kế Cơ sở dữ liệu PostgreSQL 16

### 5.1. Sơ đồ ERD (Basketball Analytics Schema)

```mermaid
erDiagram
    USERS {
        serial id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        varchar role
        timestamp created_at
    }

    ARENAS {
        serial id PK
        varchar name UK
        varchar city
        int capacity
    }

    TEAMS {
        serial id PK
        varchar name UK
        varchar abbreviation UK
        varchar conference
        int home_arena_id FK
        int founded_year
    }

    PLAYERS {
        serial id PK
        int team_id FK
        varchar full_name
        varchar position
        int jersey_number
        int height_cm
        int age
    }

    TOURNAMENTS {
        serial id PK
        varchar name
        varchar season
        date start_date
        date end_date
        varchar status
    }

    GAMES {
        serial id PK
        int tournament_id FK
        int home_team_id FK
        int away_team_id FK
        int arena_id FK
        date game_date
        int round_number
        int home_score
        int away_score
        varchar status
    }

    PLAYER_GAME_STATS {
        serial id PK
        int game_id FK
        int player_id FK
        int minutes_played
        int points
        int rebounds
        int assists
        int steals
        int blocks
        int turnovers
        int fg_made
        int fg_attempted
        int three_pm
        int three_pa
        int ft_made
        int ft_attempted
        numeric efficiency
    }

    ARENAS ||--o{ TEAMS : "home arena"
    ARENAS ||--o{ GAMES : "hosts game"
    TEAMS ||--o{ PLAYERS : "roster"
    TOURNAMENTS ||--o{ GAMES : "schedule"
    TEAMS ||--o{ GAMES : "home_team"
    TEAMS ||--o{ GAMES : "away_team"
    GAMES ||--o{ PLAYER_GAME_STATS : "box score"
    PLAYERS ||--o{ PLAYER_GAME_STATS : "game log"
```

### 5.2. Indexing & Dữ liệu mẫu (Seed Dataset)
- **Indexes trên PostgreSQL**:
  - `idx_games_date` trên `games(game_date)` — hỗ trợ đọc chuỗi trận có thứ tự thời gian nạp vào Segment Tree.
  - `idx_games_matchup` trên `games(home_team_id, away_team_id)` — tối ưu dựng Matchup Graph.
  - `idx_pgs_player_game` trên `player_game_stats(player_id, game_id)` — tối ưu tra cứu game log cầu thủ.
  - `idx_players_team_pos` trên `players(team_id, position)`.
- **Seed Data tự động (`seed_data.py`)**:
  - **Giải đấu mặc định**: *CourtPulse Pro Basketball League 2025/26* gồm **12 đội bóng** (East & West Conference), **12 nhà thi đấu**, **144 cầu thủ** (đủ 5 vị trí `PG`, `SG`, `SF`, `PF`, `C`), **132 trận đấu** đã hoàn thành (Double Round-Robin) và **~2.640 bản ghi box-score** có phân bố chỉ số thực tế theo vị trí (ví dụ: `PG` nhiều `AST`, `C` nhiều `REB/BLK`).
  - **Tài khoản demo sẵn**: `admin / admin123`, `coach / coach123`, `analyst / analyst123`.
  - **Bộ sinh dữ liệu Benchmark**: Sinh dữ liệu lớn ($N = 100 \rightarrow 100{,}000$ bản ghi) cho thí nghiệm chứng minh độ phức tạp Big-O.

---

## 6. Thiết kế REST API (FastAPI Gateway — HTTP / REST JSON)

Mọi endpoint (trừ `/api/v1/auth/login`, `/api/v1/auth/register`, `/api/v1/health`) đi qua **API Gateway Middleware** để gọi `AuthService.verify_token()` bằng **Custom Hash Map**:

| Nhóm | Method & Endpoint | Mô tả | DSA / Storage liên quan |
| :--- | :--- | :--- | :--- |
| **Auth** | `POST /api/v1/auth/register` | Tạo tài khoản (hash password bằng PBKDF2/SHA-256 + salt) | PostgreSQL |
| **Auth** | `POST /api/v1/auth/login` | Đăng nhập, sinh Bearer Token & lưu session | Custom Hash Map `put()` $O(1)$ |
| **Auth** | `POST /api/v1/auth/logout` | Thu hồi token hiện tại | Custom Hash Map `delete()` $O(1)$ |
| **Auth** | `GET /api/v1/auth/me` | Lấy thông tin phiên đăng nhập | Custom Hash Map `get()` $O(1)$ |
| **Core Data** | `GET /api/v1/teams`, `GET /api/v1/players` | Danh sách đội bóng, cầu thủ (lọc theo đội / vị trí) | PostgreSQL |
| **Core Data** | `GET / POST /api/v1/games` | Xem / thêm trận đấu & box-score mới (cập nhật in-memory DSA + invalidate cache) | PostgreSQL + Segment Tree Update + Cache Invalidation |
| **Analytics** | `GET /api/v1/analytics/rolling-stats/player/{id}` | Query theo khoảng ngày (`from_date`, `to_date`) hoặc cửa sổ `last_n` với chỉ số `metric` (`points`, `rebounds`, `assists`, `efficiency`, `fg_pct`...) | LRU Cache $\rightarrow$ Binary Search + Segment Tree |
| **Analytics** | `GET /api/v1/analytics/leaderboard` | Trả đồng thời **Top-K** và **Bottom-K** theo `metric`, `k`, `position` | LRU Cache $\rightarrow$ Min-Max Heap |
| **Analytics** | `POST /api/v1/analytics/schedule/generate` | Sinh lịch giải bóng rổ theo số đội, ngày nghỉ tối thiểu, sân đấu; so sánh `use_pruning=true/false` | Backtracking (MRV + Forward Checking) |
| **Analytics** | `GET /api/v1/analytics/matchups/head-to-head` | Lịch sử đối đầu 2 đội, chuỗi thắng bắc cầu (BFS) & Strength of Schedule | Matchup Graph |
| **System** | `GET /api/v1/system/metrics` | Trả về live metrics của LRU Cache (Hits, Misses, Hit Rate, MRU$\rightarrow$LRU order) và Custom Hash Map (Load Factor, Collisions) | LRU Cache + Custom Hash Map |
| **Benchmark** | `POST /api/v1/system/benchmark` | Chạy benchmark trực tiếp cho cả 4 nhóm DSA so với Baseline theo nhiều kích thước $N$ | Toàn bộ DSA Core |

---

## 7. Thiết kế Giao diện Ứng dụng (`Streamlit + Plotly`)

Ứng dụng **CourtPulse Analytics** xây dựng theo kiến trúc **Streamlit Multi-page Dashboard** (Dark Sports Theme cấu hình qua `.streamlit/config.toml`, tông cam bóng rổ `#F97316` & nền slate đậm `#0F172A`, tự động tương thích cả Desktop và Mobile browser):

1. **Màn hình 1 — Login / Auth Gate (Sidebar & Auth Panel)**:
   - Form đăng nhập / đăng ký + nút **Quick Demo Login (Coach / Admin)**.
   - Lưu Bearer Token trong `st.session_state`, hiển thị trạng thái xác thực và thời gian verify từ **Custom Hash Map (µs)**.
2. **Màn hình 2 — Overview & Live Cache Monitor (`st.metric` + `Plotly Donut`)**:
   - Hàng thẻ KPI tổng quan: Teams, Players, Games, Box-Score Records.
   - **Live LRU Cache Visualizer**: Biểu đồ **Plotly Donut** tỷ lệ `Cache Hit vs Cache Miss`, bảng trực quan danh sách key trong Doubly Linked List từ `MRU -> ... -> LRU`, số lần `Eviction`, cùng chỉ số **Custom Hash Map** (`Load Factor`, `Collisions`, `Bucket Capacity`, `Rehashes`).
3. **Màn hình 3 — Rolling Stats & Range Explorer (Segment Tree + Binary Search)**:
   - Bộ chọn cầu thủ, chỉ số (`PTS`, `REB`, `AST`, `STL`, `BLK`, `EFF`, `FG%`), chuyển đổi giữa **Date Range** (`st.date_input`) và **Rolling Window** (`st.slider` Last 3–20 Games).
   - **Plotly Line + Rolling Average Area Chart** tương tác (hover xem từng trận, highlight điểm đỉnh Max và đáy Min).
   - 4 thẻ `st.metric`: **Total (Sum)**, **Average (PPG/APG...)**, **Peak (Max)**, **Low (Min)**.
   - Hộp so sánh tốc độ: `Segment Tree (µs)` vs `Linear Scan (µs)` + huy hiệu `CACHE HIT` / `CACHE MISS`.
   - Expander **Record New Game Box-Score**: cho phép nhập điểm trận mới và quan sát ngay **Segment Tree Point Update** $O(\log N)$ + **LRU Cache Invalidation** trực tiếp lúc demo!
4. **Màn hình 4 — Top-K / Bottom-K Leaderboard Studio (Min-Max Heap)**:
   - Slider chọn $K \in [3, 20]$, bộ lọc vị trí (`ALL`, `PG`, `SG`, `SF`, `PF`, `C`) và chỉ số (`EFF`, `PTS`, `AST`, `REB`, `STL`, `BLK`).
   - 2 cột song song (`st.columns(2)`): **Top-K MVP Leaders** và **Bottom-K Slump Watch** kèm **Plotly Horizontal Bar Charts** so sánh trực quan, cùng chỉ số thời gian `Min-Max Heap` vs `Full Sort`.
5. **Màn hình 5 — Basketball Tournament Scheduler & Matchup Graph (Backtracking + Graph)**:
   - **Tab 1 — Tournament Scheduler**: Cấu hình số đội ($4 \rightarrow 10$), số lượt (1 hoặc 2 lượt), số ngày nghỉ tối thiểu (`min_rest_days` chống Back-to-Back), giới hạn chuỗi sân nhà/khách, checkbox bật/tắt **Pruning (MRV + Forward Checking)**. Hiển thị bảng lịch thi đấu theo vòng, **Plotly Bar Chart** so sánh số node duyệt (`Pruned vs Naive`), thời gian (`ms`), và nút lưu lịch vào PostgreSQL.
   - **Tab 2 — Matchup Graph**: Chọn 2 đội xem Head-to-Head record, đường đi thắng bắc cầu (BFS Path), bảng xếp hạng **Strength of Schedule (SOS)**, và **Plotly Interactive Network Graph** (di chuột vào từng đội/cạnh để xem tỷ số đối đầu!).
6. **Màn hình 6 — Algorithm Benchmark Lab (Phục vụ Demo & Slide COMP50065)**:
   - Chạy thực nghiệm tự động cho 4 thí nghiệm Big-O và vẽ **Plotly Interactive Scaling Charts** (chuyển đổi trục Linear / Log scale):
     - *Segment Tree vs. Linear Scan* ($N = 100 \rightarrow 100{,}000$)
     - *Min-Max Heap vs. Full Sort* ($N = 100 \rightarrow 100{,}000$)
     - *Pruned Backtracking vs. Naive Backtracking* ($T = 4, 6, 8$ đội)
     - *LRU Cache Hit vs. PostgreSQL Direct Query*
   - Nút **Export High-DPI PNG & CSV** (dùng `plotly + kaleido`) lưu thẳng biểu đồ sắc nét vào `docs/test-evidence/` để chèn vào Slide PowerPoint!

---

## 8. Cấu trúc Thư mục Dự án (Project Directory Structure)

Tổ chức gọn trong Git repository `Comp50065/`:

```text
Comp50065/
├── PROJECT_PLAN.md                         # File kế hoạch này
├── README.md                               # Hướng dẫn cài đặt, chạy app & tóm tắt kỹ thuật
├── requirements.txt                        # Dependencies (fastapi, uvicorn, psycopg, streamlit, plotly, kaleido, httpx, pandas, pytest...)
├── .env.example                            # Mẫu cấu hình kết nối PostgreSQL
├── docker-compose.yml                      # (Tùy chọn) Chạy PostgreSQL 16 nhanh bằng Docker
├── run_app.py                              # Script tiện ích khởi chạy đồng thời FastAPI Gateway + Streamlit UI
├── .streamlit/
│   └── config.toml                         # Theme Dark Basketball cho Streamlit
├── backend/
│   ├── __init__.py
│   ├── main.py                             # Khởi tạo FastAPI App, CORS & API Gateway Middleware
│   ├── config.py                           # Đọc biến môi trường DB, Cache capacity, Token TTL
│   ├── dsa/                                # PURE PYTHON DSA CORE (100% tự cài đặt từ đầu!)
│   │   ├── __init__.py
│   │   ├── hash_map.py                     # CustomHashMap (Separate Chaining + Dynamic Rehashing)
│   │   ├── doubly_linked_list.py           # DoublyLinkedList với head/tail sentinel
│   │   ├── lru_cache.py                    # LRUCache (CustomHashMap + DoublyLinkedList)
│   │   ├── binary_search.py                # lower_bound, upper_bound, milestone search
│   │   ├── segment_tree.py                 # StatsSegmentTree (Range Sum/Avg/Min/Max + Point Update)
│   │   ├── min_max_heap.py                 # MinMaxHeap (O(1) Peek Min/Max, O(log N) Insert/Extract, Top-K/Bottom-K)
│   │   ├── matchup_graph.py                # MatchupGraph (Adjacency List, H2H, BFS Path, SOS)
│   │   └── backtracking_scheduler.py       # BacktrackingScheduler (MRV + Forward Checking + Pruning Metrics)
│   ├── db/
│   │   ├── connection.py                   # Connection pool tới PostgreSQL (psycopg3)
│   │   ├── migrations/
│   │   │   └── 001_init_schema.sql         # DDL tạo 7 bảng + khóa ngoại + B-Tree indexes
│   │   ├── seed_data.py                    # Nạp dữ liệu bóng rổ thực tế (12 đội, 144 cầu thủ, 132 trận)
│   │   └── repositories.py                 # Truy vấn SQL đọc/ghi Users, Teams, Players, Games, Box-Scores
│   ├── gateway/
│   │   └── auth_middleware.py              # API Gateway xác thực Bearer Token qua AuthService
│   ├── services/
│   │   ├── auth_service.py                 # Quản lý phiên đăng nhập dùng CustomHashMap
│   │   ├── analytics_engine.py             # Core Analytics Engine điều phối Cache + DB + 3 Modules
│   │   ├── rolling_stats_service.py        # Rolling Stats & Range Module (Segment Tree + Binary Search)
│   │   ├── leaderboard_service.py          # Leaderboard & Top-K Module (Min-Max Heap)
│   │   ├── schedule_graph_service.py       # Schedule & Matchup Graph Module (Backtracking + Graph)
│   │   └── benchmark_service.py            # Bộ đo hiệu năng thực nghiệm (DSA vs Naive Baseline)
│   └── api/
│       ├── schemas.py                      # Pydantic Request/Response DTOs
│       └── routes.py                       # REST JSON Endpoints (/api/v1/...)
├── frontend/                               # STREAMLIT + PLOTLY APP UI (100% Python)
│   ├── __init__.py
│   ├── app.py                              # Entry point Streamlit App (Auth Gate + Sidebar Navigation)
│   ├── api_client.py                       # HTTP/REST JSON Client (httpx) gọi FastAPI Gateway
│   └── views/
│       ├── dashboard_view.py               # Tổng quan + Live LRU Cache & HashMap Monitor (Plotly Donut)
│       ├── rolling_stats_view.py           # Rolling Stats & Range Explorer (Plotly Line/Area) + Record Stat
│       ├── leaderboard_view.py             # Top-K & Bottom-K Leaderboard Studio (Plotly Bar)
│       ├── scheduler_view.py               # Basketball Scheduler + Interactive Plotly Matchup Graph
│       └── benchmark_view.py               # Algorithm Benchmark Lab (Plotly Scaling Charts + Export PNG/CSV)
├── tests/                                  # PYTEST SUITE
│   ├── dsa/
│   │   ├── test_hash_map.py
│   │   ├── test_lru_cache.py
│   │   ├── test_segment_tree_and_binary_search.py
│   │   ├── test_min_max_heap.py
│   │   └── test_matchup_graph_and_scheduler.py
│   ├── integration/
│   │   └── test_api_and_cache_flow.py      # Test luồng Auth -> Cache Miss/Hit -> Write -> Invalidate
│   └── benchmark/
│       └── run_benchmarks.py               # Script xuất CSV & biểu đồ Plotly PNG 300 DPI cho Slide
└── docs/                                   # TÀI LIỆU HỖ TRỢ NỘP BÀI COMP50065
    ├── architecture/                       # Sơ đồ kiến trúc, ERD, Flowcharts
    ├── algorithms/                         # Pseudocode & Chứng minh Time/Space Complexity
    ├── test-evidence/                      # Kết quả pytest, ảnh chụp app, bảng/biểu đồ benchmark
    └── presentation/                       # Dàn ý Slide PowerPoint 15 phút & Viva Q&A
```

---

## 9. Lộ trình Triển khai theo Giai đoạn (6 Phases)

### Phase 0: Duyệt Đề tài & Cài đặt Môi trường
- [ ] Đăng ký & xin duyệt đề tài **CourtPulse Analytics (Basketball Sports Analytics)** với Dr. Anam Ashraf.
- [ ] Cài đặt **Python 3.12** (kèm PATH) và **PostgreSQL 16** (tạo DB `courtpulse_db`).
- [ ] Khởi tạo `.venv` và cài `requirements.txt`.

### Phase 1: Cơ sở dữ liệu PostgreSQL & Dữ liệu Bóng rổ Mẫu
- [ ] Tạo `001_init_schema.sql` với 7 bảng bóng rổ + khóa ngoại + indexes.
- [ ] Viết `connection.py`, `repositories.py` và `seed_data.py` (12 đội, 12 nhà thi đấu, 144 cầu thủ, 132 trận đấu, ~2.640 box-scores + tài khoản demo).
- [ ] Kiểm tra kết nối và truy vấn dữ liệu thành công trên PostgreSQL.

### Phase 2: Cài đặt Lõi DSA Thuần Python (`backend/dsa/`) & Unit Tests
- [ ] Cài đặt & kiểm thử `CustomHashMap` (va chạm, resize/rehash, TTL, xóa phần tử, load factor).
- [ ] Cài đặt & kiểm thử `DoublyLinkedList` + `LRUCache` (eviction đúng thứ tự LRU, capacity=1, update key, prefix invalidation).
- [ ] Cài đặt & kiểm thử `DateRangeBinarySearch` + `StatsSegmentTree` (property testing so khớp 100% với brute-force trên hàng nghìn truy vấn & cập nhật ngẫu nhiên).
- [ ] Cài đặt & kiểm thử `MinMaxHeap` (kiểm chứng bất biến tầng Min/Max trên 10.000 phần tử ngẫu nhiên, Top-K & Bottom-K).
- [ ] Cài đặt & kiểm thử `MatchupGraph` + `BacktrackingScheduler` (xác minh lịch sinh ra không vi phạm bất kỳ ràng buộc nào: không trùng vòng, không trùng sân, đúng ngày nghỉ chống Back-to-Back).

### Phase 3: Xây dựng FastAPI API Gateway, Auth Service & Core Analytics Engine
- [ ] Xây dựng `AuthService` (dùng `CustomHashMap`) + `ApiGatewayAuthMiddleware`.
- [ ] Xây dựng `CoreAnalyticsEngine` kết nối PostgreSQL, `LRUCache`, và 3 modules (`RollingStats`, `Leaderboard`, `ScheduleGraph`).
- [ ] Hoàn thiện toàn bộ REST JSON endpoints (`/api/v1/...`) và viết Integration Tests bằng `pytest` + `FastAPI TestClient`.

### Phase 4: Xây dựng Giao diện Streamlit + Plotly (`frontend/`)
- [ ] Thiết lập `.streamlit/config.toml` (Dark Basketball Theme) và `api_client.py` (`httpx`) giao tiếp hoàn toàn qua HTTP/REST JSON với FastAPI Gateway.
- [ ] Xây dựng đủ 6 chức năng/màn hình Streamlit + Plotly (Login Gate, Overview + Live Cache Monitor, Rolling Stats Explorer, Top-K/Bottom-K Leaderboard, Tournament Scheduler + Interactive Matchup Graph, Algorithm Benchmark Lab).
- [ ] Tạo `run_app.py` khởi chạy đồng thời FastAPI Gateway (`localhost:8000`) và Streamlit App (`localhost:8501`) bằng 1 lệnh.

### Phase 5: Kiểm thử Hiệu năng Thực nghiệm (Empirical Benchmarking)
- [ ] Chạy benchmark so sánh giữa DSA và Naive Baseline trên nhiều kích thước $N$ ($100 \rightarrow 100{,}000$):
  1. `StatsSegmentTree` vs. `LinearScan` trên $10{,}000$ truy vấn khoảng.
  2. `MinMaxHeap` vs. `FullSort` cho Top-K & Bottom-K.
  3. `Pruned Backtracking (MRV + Forward Checking)` vs. `Naive Backtracking` trên $T = 4, 6, 8$ đội bóng rổ.
  4. `LRU Cache Hit` vs. `PostgreSQL Direct Query`.
- [ ] Xuất báo cáo CSV và biểu đồ Plotly 300 DPI vào `docs/test-evidence/`.

### Phase 6: Hoàn thiện Tài liệu Hỗ trợ & Chuẩn bị Bảo vệ 15 phút
- [ ] Hoàn thiện `docs/`: Flowcharts, Pseudocode, Chứng minh Big-O (Best/Average/Worst/Amortized), Báo cáo pytest & ảnh chụp app, Danh mục tài liệu tham khảo chuẩn **Harvard** (Cormen et al. CLRS, Atkinson et al. 1986 về Min-Max Heaps, Goodrich et al. DSA in Python, Russell & Norvig về CSP Backtracking).
- [ ] Thiết kế dàn ý Slide PowerPoint (`.pptx`, đặt tên bằng **Student Number**, không ghi tên cá nhân) cho 15 phút:
  - *Phút 0–2*: Problem Statement (Basketball Analytics), Objectives & Stakeholders
  - *Phút 2–4*: System Architecture & PostgreSQL Schema
  - *Phút 4–8*: 5 Core Data Structures & Algorithms + Justification (so sánh với phương án thay thế)
  - *Phút 8–10.5*: Time/Space Complexity Analysis & Empirical Benchmark Charts (ảnh Plotly 300 DPI)
  - *Phút 10.5–13.5*: **Live Demo trên Streamlit App** (Login $\rightarrow$ Rolling Stats + Cache Hit/Miss $\rightarrow$ Top-K/Bottom-K $\rightarrow$ Backtracking Scheduler + Matchup Graph $\rightarrow$ Benchmark Lab)
  - *Phút 13.5–15*: Testing Summary, Strengths/Limitations, Future Work & Harvard References
- [ ] Push lên GitHub Repository (public/accessible link đến khi chấm xong) và kiểm tra mọi hyperlink trên slide.

---

## 10. Đối chiếu Rubric Chấm điểm COMP50065 (Mục tiêu 70–100% Distinction)

| Tiêu chí Rubric | Trọng số | Cách CourtPulse Analytics đạt mức 70–100% |
| :--- | :---: | :--- |
| **1. Problem Analysis** | **40%** | Bài toán phân tích bóng rổ thực tế, lượng hóa rõ ràng; kiến trúc phân tầng chặt chẽ; giải thích thuyết phục lý do chọn từng DSA (so sánh Segment Tree vs Prefix Sum/BIT, Min-Max Heap vs 2 Heaps/Sort, MRV+FC vs Naive Backtracking); phân tích đầy đủ Time/Space Complexity & Scalability. |
| **2. Implementation and Testing** | **20%** | Ứng dụng Python + Streamlit + Plotly + PostgreSQL chạy mượt mà; 100% DSA tự cài đặt sạch sẽ; bộ `pytest` đầy đủ normal/edge/randomized tests + benchmark định lượng xác nhận hiệu năng thực tế. |
| **3. Presentation Skills & Communication** | **20%** | Demo tương tác trực tiếp bằng biểu đồ Plotly (nhìn thấy rõ Cache Hit/Miss, nhánh cắt tỉa Backtracking, đường cong tốc độ Big-O); chuẩn bị kỹ bộ Viva Q&A để tự tin giải thích từng hàm thuật toán. |
| **4. Supporting Documents** | **20%** | GitHub Repo đầy đủ, `README.md`, sơ đồ kiến trúc/ERD/flowchart, pseudocode, test report, ảnh chụp app, biểu đồ Plotly 300 DPI và danh mục tham khảo chuẩn **Harvard**. |
