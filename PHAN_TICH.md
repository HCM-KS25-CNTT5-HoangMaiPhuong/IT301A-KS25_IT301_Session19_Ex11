# Phân tích và thiết kế: cước theo vùng và khối lượng

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `table_error` | `limits: list[int]`, `fees: list[int]` | `None` (kể cả `limits = []`, `len(fees) = 1`) | `len(fees) != len(limits) + 1` → `"số mức cước phải nhiều hơn số ngưỡng một"`; có ngưỡng `<= 0` hoặc không tăng ngặt → `"ngưỡng phải dương và tăng dần"` |
| `quote` | `zone: str`, `weight: int`, `tables: dict[str, tuple[list[int], list[int]]]` | `int` (tiền cước theo đồng) | Vùng lạ → `"Vùng không hợp lệ: <vùng>"`; khối lượng `<= 0` → `"Khối lượng không hợp lệ: <weight>"`; bảng lỗi → `"Bảng cước lỗi (<vùng>): <lý do>"` |
| `quote_many` | `orders: list[tuple[str, str, int]]`, `tables: dict[...]` | `list[str]` gồm các dòng `"<mã> \| <vùng> \| <gam> g \| <cước>"` và dòng cuối `"Tổng cước: <tổng>"` | Đơn lỗi in `"<mã> \| lỗi: <thông báo>"` và không cộng vào tổng; `orders = []` trả về `["Tổng cước: 0"]`; không sửa `tables` |

## 2. Chọn bisect_left hay bisect_right

- Quy tắc tính cước là **"đến ngưỡng"** (gồm cả ngưỡng ở mức thấp hơn), nên khi khối lượng bằng đúng một ngưỡng trong `limits`, chỉ số phải giữ ở mức thấp hơn → chọn **`bisect_left`**.
- Đối chiếu trên vùng **liên tỉnh**: `limits = [500, 1000, 2000, 3000, 5000]`, `fees = [32000, 37000, 45000, 52000, 68000, 90000]`:

| Gam (liên tỉnh) | bisect_left | bisect_right | Cước đúng |
|---:|---:|---:|---:|
| 500 | 0 | 1 | 32000 |
| 501 | 1 | 1 | 37000 |
| 3000 | 3 | 4 | 52000 |
| 3001 | 4 | 4 | 68000 |

## 3. Bảng lỗi [500, 500, 2000]

Giả sử bảng lỗi có `limits = [500, 500, 2000]` và `fees = [22000, 27000, 33000, 45000]`:
- Với **500 g**: `bisect_left([500, 500, 2000], 500) = 0` → `fees[0] = 22000`.
- Với **700 g**: `bisect_left([500, 500, 2000], 700) = 2` → `fees[2] = 33000`.
- **Vì sao ra số nhưng sai ý nghĩa**:
  - Hàm `bisect_left` vẫn hoạt động bình thường trên list tăng không ngặt (có phần tử trùng) nên không ném lỗi và vẫn trả về một chỉ số hợp lệ.
  - Tuy nhiên, mức `fees[1] = 27000` tương ứng với khoảng rỗng `(500, 500]` nên **không bao giờ được chọn**, còn mọi kiện trên 500 g đến 2000 g (như 700 g) bị nhảy vọt sang chỉ số `2` (`33000` đồng) thay vì `27000` đồng. Do đó bắt buộc phải kiểm tra ngưỡng tăng ngặt trước khi tra.

## 4. Thiết kế quote và lưu đồ

Các bước xử lý của `quote(zone, weight, tables)`:
- **B1**: Chuẩn hóa tên vùng `normalized_zone = normalize(zone)`.
- **B2**: Nếu `normalized_zone not in tables` → trả về `f"Vùng không hợp lệ: {normalized_zone}"`.
- **B3**: Nếu `weight <= 0` → trả về `f"Khối lượng không hợp lệ: {weight}"`.
- **B4**: Lấy `(limits, fees) = tables[normalized_zone]` và gọi `error = table_error(limits, fees)`. Nếu `error is not None` → trả về `f"Bảng cước lỗi ({normalized_zone}): {error}"`.
- **B5**: Tính `index = bisect_left(limits, weight)` và trả về `fees[index]`.

```mermaid
flowchart TD
    A["B1: normalized_zone = normalize(zone)"] --> B{"B2: normalized_zone in tables?"}
    B -- "Không" --> B_ERR["Trả về: Vùng không hợp lệ: ..."]
    B -- "Có" --> C{"B3: weight > 0?"}
    C -- "Không" --> C_ERR["Trả về: Khối lượng không hợp lệ: ..."]
    C -- "Có" --> D["B4: error = table_error(limits, fees)"]
    D --> E{"error is None?"}
    E -- "Không" --> E_ERR["Trả về: Bảng cước lỗi (...): ..."]
    E -- "Có" --> F["B5: Trả về fees[bisect_left(limits, weight)]"]
```

## 5. Bộ dữ liệu thử

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| `quote("Nội thành", 500, TABLES)` (Bẫy 1: đúng ngưỡng) | `22000` | `22000` |
| `quote("liên tỉnh", 3001, TABLES)` (Bẫy 1: ngưỡng + 1) | `68000` | `68000` |
| `quote(" ngoại thành ", 3000, TABLES)` (Bẫy 2: khoảng trắng/chữ hoa) | `42000` | `42000` |
| `quote("hải đảo", 800, TABLES)` (Bẫy 2: vùng lạ) | `"Vùng không hợp lệ: hải đảo"` | `"Vùng không hợp lệ: hải đảo"` |
| `quote("nội thành", 700, {"nội thành": ([500, 500, 2000], [1, 2, 3, 4])})` (Bẫy 3: ngưỡng trùng) | `"Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần"` | `"Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần"` |
| `quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])})` (Bẫy 3: thiếu mức cước) | `"Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một"` | `"Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một"` |
| `quote("nội thành", 0, TABLES)` (Bẫy 4: khối lượng không dương) | `"Khối lượng không hợp lệ: 0"` | `"Khối lượng không hợp lệ: 0"` |
| `quote_many([], TABLES)` (Bẫy 4: list đơn rỗng) | `["Tổng cước: 0"]` | `["Tổng cước: 0"]` |
| `quote_many(100_000 đơn, TABLES)` (Bẫy 5: dữ liệu lớn) | Xong trong < 2 giây, tổng khớp | Xong trong < 2 giây, tổng khớp |

## 6. Độ phức tạp và kiểm tra bảng một lần

- Gọi $m$ là số đơn hàng, $z$ là số vùng trong `tables`, và $k$ là số ngưỡng tối đa mỗi bảng:
  - `table_error(limits, fees)`: $O(k)$ thời gian, $O(1)$ bộ nhớ phụ.
  - `quote(zone, weight, tables)`: $O(k + \log k) = O(k)$ thời gian (do phải kiểm tra bảng mỗi lần gọi).
  - Nếu `quote_many` gọi lại `table_error` cho từng đơn, tổng thời gian là $O(m \cdot k)$ — khi $m = 100{,}000$, việc duyệt lại bảng lặp đi lặp lại sẽ làm chậm đáng kể.
- **Cách tối ưu (kiểm tra mỗi bảng một lần)**:
  - Trong `quote_many`, trước vòng lặp qua `orders`, duyệt qua từng vùng trong `tables` đúng một lần để lưu kết quả `table_errors[zone] = table_error(limits, fees)` (tốn $O(z \cdot k)$).
  - Trong vòng lặp $m$ đơn, chỉ tra kết quả kiểm tra đã lưu với $O(1)$ và tìm mức cước bằng `bisect_left` với $O(\log k)$.
  - Tổng độ phức tạp của `quote_many` giảm xuống còn **$O(z \cdot k + m \log k)$** thời gian và $O(m + z)$ bộ nhớ (cho danh sách kết quả đầu ra và dict lỗi).
