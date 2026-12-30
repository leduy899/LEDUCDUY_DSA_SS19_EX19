# Phân tích và thiết kế: xếp vé theo lô

Ký hiệu: `n` = số vé, `s` = kích thước lô, `B = ceil(n / s)` = số lô, `r = ceil(log2 B)` = số vòng trộn. Mỗi vé là tuple `(mã vé, giá)`, khóa xếp là `ticket[1]`. Dữ liệu mẫu:

```python
T = [("V01", 290), ("V02", 250), ("V03", 310), ("V04", 250), ("V05", 275),
     ("V06", 330), ("V07", 265), ("V08", 250), ("V09", 290)]
```

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `split_batches(items, size)` | `items`: list tuple `(mã, giá)` (không bị sửa); `size`: số nguyên dương (do `sort_tickets` kiểm tra trước) | List các lô **liên tiếp**, mỗi lô tối đa `size` vé và đã `sorted` theo giá (ổn định). Số lô `B = ceil(n/s)`. Với `T`, `s=2`: `[[V02 250, V01 290], [V04 250, V03 310], [V05 275, V06 330], [V08 250, V07 265], [V09 290]]` | **Bẫy 1**: V02/V04/V08 cùng 250 nằm ở 3 lô khác nhau, mỗi lô chỉ giữ thứ tự bán *trong lô*, chưa được xếp toàn cục. **Bẫy 2**: 9 vé, `s=2` → 5 lô, lô cuối 1 vé, không bỏ sót. **Bẫy 3**: `s≥n` → 1 lô đã xếp; `s=1` → `n` lô 1 vé; `items=[]` → `[]`. **Bẫy 4**: hàm không tự kiểm tra `size` (nếu gọi trực tiếp: `0` → `ValueError`, `-3` → `[]`, `2.5` → `TypeError`); `sort_tickets` chặn trước nên không bao giờ tới bẫy này qua luồng chính. **Bẫy 5**: 200.000 vé, `s=5000` → 40 lô, mỗi lô 5000 vé |
| `merge_batches(batches)` | `batches`: list các lô đã xếp theo giá (mỗi lô là list tuple); không sửa `batches` hay các lô bên trong | `(list vé đã xếp, merges, rounds)`: trộn từng **cặp lô kề nhau** mỗi vòng, lô lẻ cuối vòng chuyển sang vòng sau. Với 5 lô của `T`: `(list đúng, 4, 3)` | **Bẫy 1**: `merge_by` lấy bên trái khi bằng giá nên V02, V04, V08 giữ đúng thứ tự bán. **Bẫy 2**: 5 lô lẻ → vòng 1 có 2 cặp + 1 lô chuyển, vòng 2 có 1 cặp + 1 lô chuyển, vòng 3 có 1 cặp. **Bẫy 3**: `[]` → `([], 0, 0)`; 1 lô → `(list lô đó, 0, 0)`; 9 lô → `(list đúng, 8, 4)`; 40 lô → `(list đúng, 39, 6)` |
| `sort_tickets(tickets, size)` | `tickets`: list tuple `(mã, giá)` (không bị sửa); `size`: bất kỳ | `(list vé đã xếp, dòng báo cáo)`, với dòng báo cáo `Số lô: B \| Lần trộn: M \| Vòng trộn: R`. Với `T`, `s=2`: `([V02, V04, V08, V07, V05, V01, V09, V03, V06], "Số lô: 5 \| Lần trộn: 4 \| Vòng trộn: 3")` | **Bẫy 1–3**: kế thừa kết quả của hai hàm trên; `tickets=[]` → `([], "Số lô: 0 \| Lần trộn: 0 \| Vòng trộn: 0")`; `s≥n` → `Số lô: 1 \| Lần trộn: 0 \| Vòng trộn: 0`; `s=1` → `Số lô: 9 \| Lần trộn: 8 \| Vòng trộn: 4`. **Bẫy 4**: `size` không phải `int` dương (gồm `0`, số âm, `2.5`, `True`, chuỗi, `None`) → trả chuỗi `"Kích thước lô phải là số nguyên dương"`, không raise ngoại lệ Python. **Bẫy 5**: 200.000 vé, `s=5000` → `Số lô: 40 \| Lần trộn: 39 \| Vòng trộn: 6`, xong ~1,3 s (< 4 s), kết quả bằng `sorted(data, key=lambda t: t[1])` |

**Bất biến quan trọng:** mỗi lô (và mỗi list trung gian) luôn là một **đoạn liên tiếp** của `tickets` theo thứ tự bán, đã được xếp theo giá. Đây là nền tảng của tính ổn định ở mục 3.

## 2. Giải thuật `merge_batches`, số lần trộn, số vòng

### 2.1. Các bước

1. `current = [list(batch) for batch in batches]` — sao chép để không sửa đầu vào; `merges = 0`, `rounds = 0`.
2. Nếu `len(current) <= 1`: trả `(current[0] if current else [], merges, rounds)`.
3. Bắt đầu một vòng: `rounds += 1`; `next_round = []`.
4. Với `i = 0, 2, 4, ...` while `i < len(current) - 1`: gọi `merge_by(current[i], current[i+1], key=giá)` đưa vào `next_round`, tăng `merges += 1` (mỗi lần trộn một cặp làm số lô giảm đúng 1).
5. Nếu `len(current)` lẻ, thêm `current[-1]` nguyên vẹn vào `next_round` (lô lẻ cuối vòng được **chuyển** sang vòng sau, không tính lần trộn).
6. Gán `current = next_round`, lặp lại từ bước 2.

### 2.2. Lưu đồ

```mermaid
flowchart TD
    A[Bắt đầu: batches] --> B[current = sao chép các lô<br/>merges = 0, rounds = 0]
    B --> C{len current > 1?}
    C -- Không --> Z[Trả current[0] hoặc [], merges, rounds]
    C -- Có --> D[rounds += 1<br/>next_round = []]
    D --> E[Duyệt i = 0, 2, 4,... < len current - 1]
    E --> F[next_round += merge_by current[i], current[i+1]<br/>merges += 1]
    F --> E
    E --> G{len current lẻ?}
    G -- Có --> H[next_round += current[-1]]
    G -- Không --> I[current = next_round]
    H --> I
    I --> C
```

### 2.3. Chứng minh số lần trộn = B − 1

Xét số lô `c` ở đầu một vòng. Mỗi lần gọi `merge_by` thay thế **2 lô bằng 1 lô** ⇒ `c` giảm đúng 1; lô lẻ cuối chỉ được chuyển đi, không đổi `c`. Do đó mỗi lần trộn làm số lô giảm đúng 1 trong suốt thuật toán. Bắt đầu với `B` lô và kết thúc với 1 lô (khi `B ≥ 1`), tổng số lần giảm là `B − 1`, suy ra:

$$\text{merges} = B - 1 \quad (B \ge 1), \qquad \text{merges} = 0 \quad (B = 0).$$

### 2.4. Chứng minh số vòng = số lần chia đôi B tới 1 (làm tròn lên)

Nếu đầu vòng có `c` lô thì số cặp được trộn là `⌊c/2⌋`, còn lô lẻ (nếu có) được giữ lại, nên đầu vòng sau có:

$$c' = \left\lfloor \frac{c}{2} \right\rfloor + (c \bmod 2) = \left\lceil \frac{c}{2} \right\rceil.$$

Áp dụng lặp `r` vòng: số lô còn lại là `⌈B / 2^r⌉`. Thuật toán dừng khi số lô bằng 1, tức `⌈B / 2^r⌉ = 1 ⇔ 2^r ≥ B`. Giá trị nhỏ nhất thỏa mãn là `r = ⌈log₂ B⌉` — đúng bằng số lần chia đôi `B` (làm tròn lên) để về tới 1.

| Số lô `B` | Dãy số lô sau từng vòng | Vòng `r` | Lần trộn `B−1` |
|---|---|---|---|
| 5 | 5 → 3 → 2 → 1 | ⌈log₂ 5⌉ = 3 | 4 |
| 9 | 9 → 5 → 3 → 2 → 1 | ⌈log₂ 9⌉ = 4 | 8 |
| 40 | 40 → 20 → 10 → 5 → 3 → 2 → 1 | ⌈log₂ 40⌉ = 6 | 39 |

## 3. Giữ thứ tự bán khi cùng giá

Sắp xếp **ổn định** nghĩa là các phần tử có cùng khóa giữ nguyên thứ tự xuất hiện trong đầu vào. Có hai mắt xích:

1. **`sorted` là ổn định** (Timsort): trong một lô, các vé cùng giá giữ đúng thứ tự bán (vì các lô được cắt liên tiếp từ `tickets`).
2. **`merge_by` lấy bên trái khi bằng nhau**: điều kiện `key(left[i]) <= key(right[j])` (dấu `<=`, không phải `<`) ưu tiên `left[i]` khi hai giá bằng nhau. Do mỗi lô là một đoạn liên tiếp theo thứ tự bán, lô **trái** luôn chứa vé bán **trước** lô **phải**; vì vậy vé cùng giá ở lô trái luôn được xếp trước vé cùng giá ở lô phải.

Chứng minh bằng quy nạp theo vòng: giả sử các lô hiện tại là các đoạn liên tiếp của `tickets`, mỗi lô đã ổn định theo giá. Khi trộn cặp kề nhau `(L, R)`, mọi vé cùng giá trong `L` đứng trước mọi vé cùng giá trong `R` (nhờ `<=`), và lô gộp `L + R` vẫn là đoạn liên tiếp đã ổn định. Lô lẻ chuyển sang vòng sau giữ nguyên tính chất. Sau `r` vòng chỉ còn một lô = toàn bộ `tickets` đã xếp ổn định. Với `T`, ba vé 250 ở lô 1, 2, 4 lần lượt ra V02, V04, V08.

**Nếu trộn lô 1 với lô 3 trước thì sao?** Khi đó ta trộn hai lô **không kề nhau**, phá vỡ bất biến "lô là đoạn liên tiếp". Ví dụ `T' = [V01 300, V02 250, V03 260, V04 250, V05 250, V06 270]`, `s = 2` cho các lô đã xếp: `L1=[V02 250, V01 300]`, `L2=[V04 250, V03 260]`, `L3=[V05 250, V06 270]`.

- Trộn sai `L1` với `L3` trước → `[V02, V05, V01, V06]`, rồi trộn với `L2` → `[V02, V05, V04, V03, V06, V01]`: **V05 đứng trước V04**, dù V04 bán trước V05. Lỗi xảy ra vì `<=` coi toàn bộ khối `L1+L3` là "bên trái" của `L2`, nên V05 (thuộc lô 3) được ưu tiên trước V04 (thuộc lô 2) nằm giữa chúng về thứ tự bán.
- Trộn đúng cặp kề nhau: `(L1+L2) = [V02, V04, V03, V01]`, rồi trộn với `L3` → `[V02, V04, V05, V03, V06, V01]`: đúng thứ tự bán.

Đó cũng là lý do Timsort (và merge sort ổn định nói chung) **chỉ trộn các run kề nhau**.

## 4. Chạy tay lô 2 vé

Sau `split_batches(T, 2)` (mỗi lô đã `sorted` theo giá):

`B1 = [V02 250, V01 290]`, `B2 = [V04 250, V03 310]`, `B3 = [V05 275, V06 330]`, `B4 = [V08 250, V07 265]`, `B5 = [V09 290]`.

| Vòng | Các lô sau vòng (mỗi lô viết trên một đoạn, `\|` ngăn cách lô) | Lần trộn trong vòng |
|---|---|---|
| 0 (sau xếp lô) | `V02, V01 \| V04, V03 \| V05, V06 \| V08, V07 \| V09` | 0 |
| 1 | `V02, V04, V01, V03 \| V08, V07, V05, V06 \| V09` — trộn `(B1,B2)` và `(B3,B4)`; `B5` chuyển vòng sau | 2 |
| 2 | `V02, V04, V08, V07, V05, V01, V03, V06 \| V09` — trộn `(V02,V04,V01,V03)` với `(V08,V07,V05,V06)`: V02≤V08, V04≤V08, rồi sẽ lấy V08(250), V07(265), V05(275), V01(290), V03(310), V06(330); `B5` lại chuyển | 1 |
| 3 | `V02, V04, V08, V07, V05, V01, V09, V03, V06` — trộn lô 8 vé với `[V09 290]`: V01(290) ≤ V09(290) nên V01 trước V09, rồi V03(310), V06(330) | 1 |

Tổng: 5 lô, 4 lần trộn, 3 vòng; dãy mã vé `V02, V04, V08, V07, V05, V01, V09, V03, V06` khớp kịch bản chạy thử.

## 5. Bộ dữ liệu thử

Ngoài `T` ở trên, dùng `T[:5]`, `T[:6]`, `[]` và bộ 200.000 vé ngẫu nhiên `rng = random.Random(9)`, giá `150..450`. "Kết quả mong đợi" được tính tay trước khi chạy; "Kết quả chạy thật" lấy từ `python3 xep_theo_lo.py` / script kiểm tra.

| # | Bẫy | Đầu vào | Kết quả mong đợi (tính tay) | Kết quả chạy thật |
|---|---|---|---|---|
| 1 | Bẫy 1 (cùng giá khác lô) | `sort_tickets(T, 2)` | `5 \| 4 \| 3`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` | `Số lô: 5 \| Lần trộn: 4 \| Vòng trộn: 3`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` ✅ |
| 2 | Bẫy 2 (số lô lẻ = 3) | `sort_tickets(T[:5], 2)` | 3 lô, 2 trộn, 2 vòng; `V02, V04, V05, V01, V03` | `Số lô: 3 \| Lần trộn: 2 \| Vòng trộn: 2`; `V02, V04, V05, V01, V03` ✅ |
| 3 | Bẫy 3 (lô lớn hơn số vé) | `sort_tickets(T, 100)` | `1 \| 0 \| 0`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` | `Số lô: 1 \| Lần trộn: 0 \| Vòng trộn: 0`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` ✅ |
| 4 | Bẫy 3 (lô 1 vé) | `sort_tickets(T, 1)` | `9 \| 8 \| 4`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` | `Số lô: 9 \| Lần trộn: 8 \| Vòng trộn: 4`; `V02, V04, V08, V07, V05, V01, V09, V03, V06` ✅ |
| 5 | Bẫy 3 (không có vé) | `sort_tickets([], 4)` | `([], 'Số lô: 0 \| Lần trộn: 0 \| Vòng trộn: 0')` | `([], 'Số lô: 0 \| Lần trộn: 0 \| Vòng trộn: 0')` ✅ |
| 6 | Bẫy 4 (kích thước sai) | `sort_tickets(T, 0)`, `(T, -3)`, `(T, 2.5)`, `(T, True)` | `'Kích thước lô phải là số nguyên dương'` cho cả 4 | `'Kích thước lô phải là số nguyên dương'` cho cả 4 ✅ |
| 7 | Chẵn lô (kiểm tra bổ sung) | `sort_tickets(T[:6], 3)` | `2 \| 1 \| 1`; `V02, V04, V05, V01, V03, V06` | `Số lô: 2 \| Lần trộn: 1 \| Vòng trộn: 1`; `V02, V04, V05, V01, V03, V06` ✅ |
| 8 | Bẫy 5 (bến lớn) | `sort_tickets(data_200k, 5000)` | `40 \| 39 \| 6`; kết quả = `sorted(data_200k, key=lambda t: t[1])`, < 4 s | `Số lô: 40 \| Lần trộn: 39 \| Vòng trộn: 6`; đúng, ~1,33 s ✅ |

## 6. Độ phức tạp

Gọi `B = ⌈n/s⌉`, `r = ⌈log₂ B⌉`.

- **Xếp các lô (`split_batches`)**: mỗi lô có tối đa `s` vé, `sorted` (Timsort) mất `O(s log s)` so sánh; `B` lô ⇒ `O(B · s log s) = O(n log s)`. Bộ nhớ phụ khi xếp một lô là `O(s)`, nhưng lưu tất cả `B` lô cần `O(n)` tham chiếu.
- **Trộn (`merge_batches`)**: trong **mỗi vòng**, mỗi vé thuộc đúng một lô và được chép nhiều nhất một lần (hoặc trộn, hoặc chuyển nguyên vẹn) ⇒ mỗi vòng chép `≤ n` vé, `r` vòng chép `≤ n·r = O(n log B) = O(n log(n/s))`. Số lần gọi `merge_by` là `B − 1`, mỗi lần tạo một list mới kích thước bằng tổng hai lô; đỉnh bộ nhớ phụ khi giải phóng lô cũ sau mỗi vòng là `O(n)` tham chiếu (khoảng `2n` tại thời điểm chuyển vòng).
- **Tổng thời gian**, `n vé`: `O(n log s + n log B) = O(n (log s + log(n/s))) = O(n log n)` — đạt cận dưới `Ω(n log n)` của bài toán sắp xếp bằng so sánh, và không phụ thuộc vào `s` về mặt tiệm cận:
  - `s = 1`: `B = n`, `r = ⌈log₂ n⌉`, xếp lô `O(n)`, trộn `O(n log n)`.
  - `s ≥ n`: `B = 1`, `r = 0`, chỉ một lần `sorted` trên `n` vé: `O(n log n)`.
  - `s = 5000, n = 200.000`: `B = 40`, xếp lô `O(200000 · log₂ 5000)`, trộn `6 × 200000 = 1,2 triệu` lần chép.
- **Bộ nhớ phụ**: `O(n)` trong cài đặt trên list (do giữ các lô đã xếp và list kết quả mới); riêng bước xếp một lô `O(s)`; không sửa `tickets`.
- **Chi phí đọc/ghi thẻ nhớ** (nếu ánh xạ sang máy thực): mỗi vòng trộn đọc/ghi xấp xỉ `n` vé ⇒ tổng khoảng `(1 + r)` lượt đi qua dữ liệu; với bến lớn `r = 6` ⇒ khoảng 7 lượt. Đây chính là số đội thiết bị cần ước lượng.

## 7. Nghiên cứu mở rộng: Timsort và external sorting

### 7.1. Timsort và "đoạn đã xếp" (run)

` sorted` / `list.sort` của CPython dùng Timsort (từ 3.11 kết hợp chính sách trộn **Powersort**). Một **run** là một đoạn liên tiếp đã có sẵn trật tự: không giảm `a₀ ≤ a₁ ≤ ...` hoặc giảm nghiêm ngặt `a₀ > a₁ > ...` (đoạn giảm nghiêm ngặt được đảo tại chỗ thành tăng để giữ ổn định, không đảo đoạn có phần tử bằng nhau). Timsort vận hành như sau:

1. Quét từ trái sang phải tìm các **natural run**. Nếu run ngắn hơn `minrun` (từ 32 đến 64, chọn để `n/minrun` gần lũy thừa của 2; với `n = 200.000` trên Python 3.14 `minrun = 49`), mở rộng nó tới `minrun` bằng **binary insertion sort** ổn định.
2. Đẩy từng run vào một stack, trộn **chỉ các run kề nhau** theo chính sách cân bằng (Timsort gốc giữ bất biến `|Z| > |Y| + |X|` và `|Y| > |X|` trên 3 run đỉnh stack; Powersort gán "trọng số" cho ranh giới để gần tối ưu). Chỉ trộn kề nhau mới đảm bảo ổn định, y hệt bài này.
3. Khi trộn, nếu một run thắng liên tiếp ≥ 7 phần tử, chuyển sang **galloping mode**: tìm vị trí chèn bằng tìm kiếm hàm mũ rồi tìm kiếm nhị phân, chép cả khối một lần — rất lợi khi hai run có vùng giá lệch nhau.

Độ phức tạp: `O(n)` khi đã xếp sẵn (1 run, không phải trộn), `O(n log n)` trung bình và xấu nhất, ổn định, bộ nhớ phụ tối đa `n/2` tham chiếu.

**Liên hệ với `merge_batches`:** bước xếp từng lô của ta gọi Timsort trên từng đoạn `s` vé; sau đó `merge_batches` trộn các lô theo vòng, cặp kề nhau — chính là trường hợp đơn giản của bước trộn run của Timsort (cố định cặp `(i, i+1)` mỗi vòng, không galloping, không tận dụng run tự nhiên vượt biên lô). Nếu đưa trực tiếp "40 đoạn đã xếp nối nhau" vào `sorted`, Timsort nhận ra ngay 40 natural run và bỏ qua bước dựng `minrun`, nên nhanh hơn xáo trộn.

### 7.2. Đo `sorted` trên 200.000 số (`nghien_cuu.py`)

`nghien_cuu.py` tạo `rng = random.Random(19)`, 200.000 số nguyên `0..200000` trong ba dạng, mỗi dạng chạy `sorted` 7 lần và in thời gian tốt nhất / trung vị (`time.perf_counter`, Python 3.14.5). Số đo thay đổi theo tải máy; dưới đây là một lần chạy ổn định (lần khác cho tốt nhất `0,0748 s / 0,0221 s / 0,0937 s`):

| Dữ liệu 200.000 số | Thời gian `sorted` (tốt nhất / trung vị) |
|---|---|
| Xáo trộn | `0.0682 s` / `0.0800 s` |
| Đã xếp | `0.0167 s` / `0.0189 s` |
| 40 đoạn đã xếp | `0.0386 s` / `0.0469 s` |

**Giải thích:**
- **Đã xếp** nhanh nhất (~4 lần so với xáo trộn): Timsort quét một lượt, thấy đúng 1 natural run dài 200.000 → `O(n)`, gần như không có thao tác trộn.
- **40 đoạn đã xếp** (mỗi đoạn 5000 số, giống đầu ra `split_batches` với `s = 5000`): Timsort tìm được 40 natural run dài 5000, không cần binary insertion sort để dựng ~4082 `minrun` như dữ liệu xáo trộn, nên nhanh hơn xáo trộn (~1,7–2 lần); nhưng vẫn phải trộn 40 run qua ~6 tầng (~`n log₂ 40 ≈ 1,06` triệu lần chuyển) nên chậm hơn dữ liệu đã xếp (~2–2,5 lần).
- **Xáo trộn** chậm nhất: phần tử ngẫu nhiên nên natural run rất ngắn, Timsort phải dựng ~4082 run `minrun = 49` bằng insertion sort rồi trộn ~12 tầng.
- Để so sánh, `sort_tickets(data_200k, 5000)` của bài chạy ~1,33 s: chậm hơn `sorted` vì `merge_by` trộn từng cặp bằng vòng lặp Python và tạo list mới mỗi lần, trong khi Timsort được viết bằng C và có galloping; nhưng hai cách cho cùng một kết quả ổn định và cùng chi phí tiệm cận `O(n log n)`.

### 7.3. External sorting trong DBMS

**External sorting** là sắp xếp khi dữ liệu không vừa RAM, nằm trên đĩa/thẻ nhớ. Dạng phổ biến là **external merge sort** gồm hai pha: (1) đọc từng khối vừa RAM, xếp trong bộ nhớ rồi ghi thành các **run** (file tạm) lên đĩa; (2) trộn các run đó thành một file duy nhất. Để giảm số lượt đọc/ghi, DBMS dùng **k-way merge** (trộn nhiều run cùng lúc với heap và bộ đệm I/O) và **replacement selection** để tạo run trung bình dài gấp đôi bộ nhớ `M`. Mô hình I/O tính theo số lần chuyển block kích thước `B`: tối ưu `O((N/B) log_{M/B}(N/B))`. Ví dụ thực tế: PostgreSQL dùng external sort với `work_mem` (tạo run rồi k-way merge), SQLite và MapReduce (shuffle) cũng dùng nguyên lý tương tự.

| | Bài này (`sort_tickets`) | External merge sort trong DBMS |
|---|---|---|
| Giống | Chia thành các lô liên tiếp → xếp từng lô → trộn các run đã xếp theo cặp kề nhau, giữ ổn định | Y hệt hai pha "tạo run rồi trộn run", cũng chỉ trộn run liên tiếp để ổn định |
| Khác | Mọi thứ nằm trong list/RAM; mục tiêu là số lô, số lần trộn, số vòng | Dữ liệu nằm trên đĩa; tối ưu **số lần đọc/ghi block**, dùng k-way merge để giảm số vòng, buffer I/O, replacement selection; kích thước run do `M` quyết định chứ không cố định `s` |

**Nguồn đã đọc:**
- CPython, `Objects/listsort.txt` — mô tả run, `minrun`, merge pattern, galloping, powersort: https://github.com/python/cpython/blob/master/Objects/listsort.txt
- Python docs, "Sorting HOW TO": https://docs.python.org/3/howto/sorting.html
- Wikipedia, "Timsort": https://en.wikipedia.org/wiki/Timsort
- Sebastian Wild, "Quicksort, Timsort, Powersort": https://www.wild-inter.net/talks/powersort.pdf
- Wikipedia, "External sorting": https://en.wikipedia.org/wiki/External_sorting
- OpenDSA, "9.6. External Sorting" (external mergesort, replacement selection, multiway merging): https://opendsa-server.cs.vt.edu/ODSA/Books/CS3/html/ExternalSort.html
