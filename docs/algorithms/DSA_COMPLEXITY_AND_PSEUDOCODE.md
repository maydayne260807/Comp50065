# Data Structures, Algorithms, Pseudocode & Complexity Analysis

**Project:** CourtPulse Analytics (Basketball Sports Analytics & Tournament Scheduling)  
**Module:** COMP50065 – Data Structures and Algorithms

---

## 1. Summary Complexity Matrix

| Component | Data Structure / Algorithm | Best Case | Average Case | Worst Case | Space Complexity |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Auth Session Store** | `CustomHashMap` (Separate Chaining + Rehashing) | $O(1)$ | $O(1)$ | $O(N)$ | $O(N + M)$ |
| **Cache Service** | `LRUCache` (`CustomHashMap` + `DoublyLinkedList`) | $O(1)$ | $O(1)$ | $O(1)$* | $O(C)$ |
| **Date Range Lookup** | `DateRangeBinarySearch` (Iterative) | $O(1)$ | $O(\log N)$ | $O(\log N)$ | $O(1)$ |
| **Rolling Stats Engine** | Iterative `StatsSegmentTree` (Build / Query / Update) | $O(\log N)$ | $O(\log N)$ | $O(\log N)$ | $O(N)$ |
| **Dual Leaderboard** | `MinMaxHeap` (Build / Peek / Insert / Top-K & Bottom-K) | $O(1)$ peek | $O(\log N)$ op | $O(K \log N)$ extract | $O(N)$ |
| **Matchup Network** | `MatchupGraph` (Adjacency List + BFS) | $O(1)$ H2H | $O(V + E)$ BFS | $O(V + E)$ BFS | $O(V + E)$ |
| **Tournament Scheduler** | `BacktrackingScheduler` (MRV + Forward Checking) | $O(M \cdot H)$ | Pruned CSP | $O(H^M)$ | $O(M + T \cdot H)$ |

*\*Assuming uniform hashing inside `CustomHashMap`.*

---

## 2. Algorithm Justifications & Pseudocode

### 2.1. Iterative Segment Tree + Binary Search (`Rolling Stats & Range Module`)

**Why chosen over alternatives:**
- **vs. Linear Scan ($O(N)$ per query):** Scales poorly as multi-season basketball logs grow to tens of thousands of games.
- **vs. Prefix Sum Arrays:** Prefix sums answer range sum in $O(1)$ statically, but **cannot** efficiently answer dynamic range `min`/`max`, and every newly recorded game or stat correction requires an $O(N)$ rebuild.
- **vs. Fenwick Tree (Binary Indexed Tree):** Supports $O(\log N)$ prefix sums and updates, but does not naturally support arbitrary interval `[L, R]` `min`/`max` queries because `min`/`max` lacks an inverse operation.
- **Segment Tree** handles `sum`, `average`, `min`, `max`, rolling windows, and live point updates all in **$O(\log N)$**.

**Pseudocode — Range Query (`query_range(L, R)`):**
```text
FUNCTION QueryRange(tree, cap, left, right):
    l ← cap + left
    r ← cap + right
    resLeft ← EMPTY_AGGREGATE
    resRight ← EMPTY_AGGREGATE
    WHILE l ≤ r DO
        IF l is odd THEN
            resLeft ← Merge(resLeft, tree[l])
            l ← l + 1
        IF r is even THEN
            resRight ← Merge(tree[r], resRight)
            r ← r - 1
        l ← l >> 1
        r ← r >> 1
    RETURN Merge(resLeft, resRight)
```

---

### 2.2. Min-Max Heap (`Leaderboard & Top-K Module`)

**Why chosen over alternatives:**
- **vs. Full Sort ($O(N \log N)$):** Sorting the entire player pool on every leaderboard query wastes work when only Top-K MVP leaders and Bottom-K slump watch players are needed ($K \ll N$).
- **vs. Two Separate Heaps (Min-Heap + Max-Heap):** Doubles memory footprint and complicates deletion/synchronization between both heaps.
- **Min-Max Heap (Atkinson et al., 1986)** stores all players in a **single** array-backed complete binary tree alternating Min levels (even depth) and Max levels (odd depth), delivering $O(1)$ `peek_min()` and `peek_max()`, $O(N)$ Floyd bottom-up construction, and $O(K \log N)$ dual-ended extraction.

**Pseudocode — Trickle Down on Min Level:**
```text
FUNCTION TrickleDownMin(A, i, n):
    WHILE 2*i + 1 < n DO
        m ← IndexOfSmallestChildOrGrandchild(A, i, n)
        IF m is a grandchild of i THEN
            IF key(A[m]) < key(A[i]) THEN
                Swap(A[i], A[m])
                parent ← (m - 1) // 2
                IF key(A[m]) > key(A[parent]) THEN
                    Swap(A[m], A[parent])
                i ← m
            ELSE
                BREAK
        ELSE
            IF key(A[m]) < key(A[i]) THEN
                Swap(A[i], A[m])
            BREAK
```

---

### 2.3. Constraint-Satisfaction Backtracking with MRV & Forward Checking (`Schedule & Matchup Graph Module`)

**Why chosen over alternatives:**
- Sports league scheduling with arena conflicts, rest-day rules (preventing NBA **Back-to-Back** fatigue), and home/away streak caps is an **NP-hard Constraint Satisfaction Problem (CSP)**.
- **Greedy heuristics** frequently get stuck in dead-ends with unscheduled matchups.
- **Naive Backtracking** explores huge dead subtrees when fixtures are assigned in arbitrary order.
- Combining **Forward Checking** (pruning immediately if any remaining fixture has zero valid days left) and **Minimum Remaining Values (MRV)** (scheduling the most constrained fixture first) dramatically shrinks the search tree while guaranteeing a 100% conflict-free schedule whenever one exists.

**Pseudocode — Pruned Backtracking:**
```text
FUNCTION Backtrack(remainingFixtures):
    IF remainingFixtures is empty THEN
        RETURN TRUE
    bestFixture ← NULL
    bestDomain ← NULL
    FOR EACH fixture IN remainingFixtures DO
        validDays ← ValidDays(fixture)
        IF validDays is empty THEN
            branchesPruned ← branchesPruned + 1
            RETURN FALSE                     // Forward Checking prune
        IF bestDomain is NULL OR |validDays| < |bestDomain| THEN
            bestFixture ← fixture            // MRV variable ordering
            bestDomain ← validDays
    FOR EACH day IN bestDomain DO
        Assign(bestFixture, day)
        IF Backtrack(remainingFixtures \ {bestFixture}) THEN
            RETURN TRUE
        Unassign(bestFixture, day)
    RETURN FALSE
```

---

### 2.4. Custom Hash Map + Doubly Linked List LRU Cache (`Auth Service` & `Cache Service`)

**Why chosen:**
- **API Gateway Authentication** executes on every single protected HTTP request; linear scanning active sessions ($O(N)$) degrades latency under concurrent users, whereas `CustomHashMap` with FNV-1a bit-mixing and dynamic rehashing ($\alpha \le 0.75$) verifies tokens in $O(1)$ average time.
- **LRU Cache** requires both $O(1)$ lookup by key and $O(1)$ recency reordering/eviction. A hash map alone cannot track recency order in $O(1)$, and a linked list alone requires $O(C)$ search. Combining `CustomHashMap<Key, Node>` with a sentinel-bounded `DoublyLinkedList` achieves strict **$O(1)$** `get`, `put`, and `evict_lru`.

---

## 3. References (Harvard Style)

- Atkinson, M.D., Sack, J.R., Santoro, N. and Strothotte, T. (1986) 'Min-max heaps and generalized priority queues', *Communications of the ACM*, 29(10), pp. 996–1000.
- Bentley, J.L. (1977) 'Solutions to Klee's rectangle problems', *Unpublished manuscript, Department of Computer Science, Carnegie Mellon University*.
- Cormen, T.H., Leiserson, C.E., Rivest, R.L. and Stein, C. (2022) *Introduction to Algorithms*. 4th edn. Cambridge, MA: MIT Press.
- Goodrich, M.T., Tamassia, R. and Goldwasser, M.H. (2013) *Data Structures and Algorithms in Python*. Hoboken, NJ: John Wiley & Sons.
- Russell, S. and Norvig, P. (2021) *Artificial Intelligence: A Modern Approach*. 4th edn. Harlow: Pearson Education.
- Sedgewick, R. and Wayne, K. (2011) *Algorithms*. 4th edn. Boston, MA: Addison-Wesley Professional.
