# FIT4110 Buổi 3 — Nhóm E3: Đăng ký (EventHub A)

API đăng ký sự kiện tối giản, chạy bằng Python chuẩn và lưu dữ liệu trong bộ nhớ
tiến trình. Mặc định server bind `0.0.0.0:8003`; có thể đổi cổng bằng biến môi
trường `PORT`.

## Endpoint v1

| Method | Path | Mô tả |
| --- | --- | --- |
| `GET` | `/health` | Kiểm tra server |
| `GET` | `/v1/registrations` | Liệt kê đăng ký (admin hoặc viewer) |
| `POST` | `/v1/registrations` | Tạo đăng ký (chỉ admin) |
| `GET` | `/v1/registrations/{id}` | Xem một đăng ký (admin hoặc viewer) |

Các request đăng ký cần `Authorization: Bearer demo-admin` hoặc
`Authorization: Bearer demo-viewer`. Tạo đăng ký cần `eventId` và `attendeeId`;
cặp giá trị trùng trả về `409`. Đây là token demo, không dùng cho môi trường thật.
Chi tiết hợp đồng xem tại [openapi.yaml](./openapi.yaml).

## Chạy local

Trong PowerShell, tại thư mục repo:

```powershell
$env:PORT="8003"; python .\srcapp.py
```

Server lắng nghe trên mọi giao diện mạng. Dữ liệu đăng ký chỉ tồn tại trong bộ
nhớ và mất khi tiến trình dừng.

## Trạng thái kiểm thử

Thiết kế hiện tại hướng tới chạy và kiểm tra trên một máy. **Chưa thử gọi API qua
Radmin giữa hai máy** vì chưa có máy Consumer thứ hai. Việc tích hợp/kiểm tra với
E1 và E2 cũng chưa thực hiện; xem [tickets.md](./tickets.md). Không có ảnh chụp
thật được tạo hoặc xác nhận. Thư mục [evidence/](./evidence/) hiện chỉ có tệp giữ
chỗ; cần bổ sung đủ bốn ảnh thật sau khi thực hiện các kiểm tra tương ứng.

Postman: import `postmancollection.json`, rồi import
`postmanenvironment.example.json` và điều chỉnh `baseUrl` theo môi trường.
