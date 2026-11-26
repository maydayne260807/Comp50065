# COMP50065 Practical Presentation Outline (15 Minutes) & Viva Q&A Guide

> [!CAUTION]
> **Mandatory BUV Submission Checklist:**
> - File format: **Microsoft PowerPoint (`.pptx`)** only.
> - File name: **Your University Student Number** (e.g., `24012345.pptx`).
> - **Do NOT include your name anywhere** on the presentation slides.
> - Ensure all hyperlinks (GitHub repository, documentation) remain publicly accessible until grading is completed.
> - Include **Harvard-formatted references** on the final slide.

---

## 1. Recommended 15-Minute Slide Breakdown

| Slide(s) | Timing | Section | Key Content to Present |
| :---: | :---: | :--- | :--- |
| **1–2** | 0:00 – 2:00 | **Problem Definition** | Basketball analytics bottlenecks (rolling stats, dual Top-K/Bottom-K rankings, back-to-back scheduling conflicts, repeated query latency); clear objectives & stakeholders (Coaches, Analysts, League Schedulers). |
| **3–4** | 2:00 – 4:00 | **System Design & Database** | Layered architecture diagram (Streamlit UI $\leftrightarrow$ FastAPI Gateway $\leftrightarrow$ Core Analytics Engine $\leftrightarrow$ PostgreSQL 16 + LRU Cache); 7-table Basketball ERD & B-Tree indexes. |
| **5–8** | 4:00 – 8:00 | **Core DSA & Justification** | Walk through all 5 custom Pure Python modules (`SegmentTree + BinarySearch`, `MinMaxHeap`, `Backtracking MRV+FC + MatchupGraph`, `CustomHashMap`, `LRUCache`) — emphasize *why* each was chosen over alternatives. |
| **9–10** | 8:00 – 10:30 | **Complexity & Benchmarks** | Time/Space Big-O table + exported 300-DPI Plotly empirical benchmark charts comparing optimal DSA vs. naive baselines ($N = 100 \rightarrow 50{,}000$). |
| **11–12** | 10:30 – 13:30 | **Live App Demo** | 1) Login via Gateway (`CustomHashMap` µs) $\rightarrow$ 2) Rolling Stats (`MISS` $\rightarrow$ `HIT` + live box-score write invalidating cache) $\rightarrow$ 3) Top-K/Bottom-K `MinMaxHeap` $\rightarrow$ 4) Backtracking Scheduler (Pruned vs Naive) + Matchup Graph $\rightarrow$ 5) Live Cache Monitor. |
| **13–14** | 13:30 – 15:00 | **Testing, Evaluation & References** | `pytest` summary (unit, property, integration tests), strengths, limitations (single-node in-memory cache, worst-case NP-hard scheduling), future work (Redis distributed cache, ML win probability), and Harvard References. |

---

## 2. Anticipated Viva Questions & Model Answers

1. **Why did you use a Segment Tree instead of Prefix Sums or a Fenwick Tree (BIT)?**
   - Prefix sums cannot answer dynamic range `min`/`max` and cost $O(N)$ on updates. Fenwick Trees require invertible operators (like addition), so they do not handle arbitrary `[L, R]` `min`/`max` queries. An iterative Segment Tree unifies `sum`, `average`, `min`, `max`, rolling windows, and live game updates in $O(\log N)$ time and $O(N)$ space.
2. **Why choose a Min-Max Heap instead of two separate heaps (Min-Heap + Max-Heap) or `sorted()`?**
   - Full sorting costs $O(N \log N)$ on every request. Two separate heaps double memory usage and require cross-indexing to keep updates/deletions synchronized. A Min-Max Heap supports $O(1)$ `peek_min`/`peek_max` and $O(\log N)$ dual-ended extraction inside one compact array.
3. **How does your LRU Cache achieve $O(1)$ for both lookup and eviction?**
   - `CustomHashMap` maps `cache_key -> DoublyLinkedNode` in $O(1)$ average time, while a sentinel-bounded `DoublyLinkedList` detaches, promotes to MRU (head), and evicts the LRU node (tail) via constant pointer swaps without scanning.
4. **How do you handle cache consistency when a new basketball game is recorded?**
   - On `POST /api/v1/games/stats`, the engine writes transactionally to PostgreSQL first, drops the player's in-memory Segment Tree index and Matchup Graph, and calls `LRUCache.invalidate_prefix(...)` for `rolling:player:{id}:`, `leaderboard:`, and `matchup:` so stale analytics are never served.
5. **What makes MRV + Forward Checking so much faster than Naive Backtracking in tournament scheduling?**
   - Forward Checking detects dead-ends immediately whenever any remaining matchup loses all valid days, pruning entire exponential subtrees early. MRV schedules the most constrained matchup first ("fail-first" principle), minimizing the branching factor near the root.
6. **What is the worst-case time complexity of your `CustomHashMap` and how do you mitigate it?**
   - Worst-case is $O(N)$ if all keys collide into one bucket. We mitigate this using 64-bit FNV-1a / SplitMix64 bit-mixing hash functions and automatic power-of-two resizing/rehashing whenever `load_factor > 0.75`, keeping average chain length near 1.
7. **How did you validate correctness of your DSA implementations?**
   - Beyond standard unit and edge-case tests (`capacity=1`, empty heap, infeasible schedule), we used **randomized property testing** (e.g., comparing 300 random `StatsSegmentTree` queries/updates/appends against `linear_range_query`, verifying `MinMaxHeap.validate_invariant()` across 300+ random elements, and running an independent constraint validator over generated schedules).
8. **What are the current limitations and how would you scale this to NBA-wide production traffic?**
   - Limitations: In-memory `LRUCache` and `CustomHashMap` sessions live in a single backend process; Backtracking still hits exponential bounds for very large leagues ($T > 16$) under ultra-tight horizons. Future scaling: horizontal API replicas backed by Redis for shared LRU/session storage, PostgreSQL read replicas, and ILP/SAT or Genetic Algorithm hybrids for large-scale 30-team NBA schedules.
