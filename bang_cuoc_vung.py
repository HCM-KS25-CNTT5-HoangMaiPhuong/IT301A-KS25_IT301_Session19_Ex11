"""Tính cước theo vùng và khối lượng cho GHN: mỗi vùng một bảng ngưỡng, tra mức bằng bisect."""
from bisect import bisect_left

TABLES = {
    "nội thành": ([500, 1000, 2000, 5000], [22000, 27000, 33000, 45000, 60000]),
    "ngoại thành": ([500, 1000, 3000], [30000, 35000, 42000, 65000]),
    "liên tỉnh": ([500, 1000, 2000, 3000, 5000], [32000, 37000, 45000, 52000, 68000, 90000]),
}


def normalize(text):
    """Có sẵn. Bỏ khoảng trắng hai đầu, đổi sang chữ thường."""
    return text.strip().lower()


def table_error(limits, fees):
    """None nếu bảng hợp lệ (ngưỡng dương, tăng ngặt; số mức cước = số ngưỡng + 1), ngược lại chuỗi lý do."""
    # Kiểm tra số lượng mức cước trước theo đúng thứ tự đặc tả
    if len(fees) != len(limits) + 1:
        return "số mức cước phải nhiều hơn số ngưỡng một"
    # Kiểm tra mọi ngưỡng phải dương (> 0) và tăng ngặt (limit > prev)
    prev = 0
    for limit in limits:
        if limit <= 0 or limit <= prev:
            return "ngưỡng phải dương và tăng dần"
        prev = limit
    return None


def quote(zone, weight, tables):
    """Cước (đồng) của một kiện theo vùng và khối lượng (gam); dữ liệu sai trả chuỗi thông báo."""
    normalized_zone = normalize(zone)
    if normalized_zone not in tables:
        return f"Vùng không hợp lệ: {normalized_zone}"
    if weight <= 0:
        return f"Khối lượng không hợp lệ: {weight}"
    limits, fees = tables[normalized_zone]
    error = table_error(limits, fees)
    if error is not None:
        return f"Bảng cước lỗi ({normalized_zone}): {error}"
    # Dùng bisect_left vì quy tắc "đến" gồm cả ngưỡng (bằng ngưỡng thuộc mức thấp hơn)
    return fees[bisect_left(limits, weight)]


def quote_many(orders, tables):
    """Dòng cước của từng đơn (mã, vùng, gam) và dòng tổng; đơn lỗi in lý do, không cộng vào tổng."""
    # Kiểm tra trước mỗi bảng cước đúng một lần để tránh lặp lại khi xử lý hàng trăm nghìn đơn
    table_errors = {
        zone_name: table_error(limits, fees)
        for zone_name, (limits, fees) in tables.items()
    }
    lines = []
    total_fee = 0
    for order_id, zone, weight in orders:
        normalized_zone = normalize(zone)
        if normalized_zone not in tables:
            lines.append(f"{order_id} | lỗi: Vùng không hợp lệ: {normalized_zone}")
            continue
        if weight <= 0:
            lines.append(f"{order_id} | lỗi: Khối lượng không hợp lệ: {weight}")
            continue
        error = table_errors[normalized_zone]
        if error is not None:
            lines.append(f"{order_id} | lỗi: Bảng cước lỗi ({normalized_zone}): {error}")
            continue
        limits, fees = tables[normalized_zone]
        # Dùng bisect_left vì giá trị bằng ngưỡng thuộc mức thấp hơn
        fee = fees[bisect_left(limits, weight)]
        total_fee += fee
        lines.append(f"{order_id} | {normalized_zone} | {weight} g | {fee}")
    lines.append(f"Tổng cước: {total_fee}")
    return lines


if __name__ == "__main__":
    orders = [("GH101", "Nội thành", 500), ("GH102", " ngoại thành ", 3000), ("GH103", "liên tỉnh", 3001),
              ("GH104", "LIÊN TỈNH", 120), ("GH105", "hải đảo", 800), ("GH106", "nội thành", 0)]
    for line in quote_many(orders, TABLES):
        print(line)
    broken = {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])}
    print(quote("nội thành", 700, broken))
    print(quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])}))
