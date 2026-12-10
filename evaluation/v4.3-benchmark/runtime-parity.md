# So sánh runtime: gọi API trực tiếp và dùng skill trong Antigravity

Benchmark chính gọi Gemini qua API. Người dùng thật lại dùng skill trong Antigravity. Tài liệu này liệt kê những chỗ hai cách khác nhau, để biết kết quả API nói được gì và không nói được gì.

Một số ý dưới đây lấy từ log của các vòng trước trong repo (`evaluation/v4.2-rc/`). Những ý chưa kiểm chứng trực tiếp được ghi rõ là **giả định**.

## Ba cách chạy trong bộ benchmark

| Cách chạy | Skill được nạp thế nào | Dùng để làm gì |
|---|---|---|
| API `inline` (chính) | `SKILL.md` nằm sẵn trong system instruction. Model mở `references/` qua tool `read_skill_file`. | Tách riêng tác động của cách viết `SKILL.md`. Đây là câu hỏi chính. |
| API `discovery` (phụ) | System prompt chỉ có tên và mô tả của skill. Model tự quyết định có đọc `SKILL.md` hay không. | Mô phỏng gần đúng cách Antigravity chọn skill. Đo được tác động của phần mô tả (description) mới của v4.3. |
| Antigravity native (Integration Test) | Antigravity tự phát hiện skill trong `.agents/skills/` của dự án và tự đọc file. | Xác nhận kết quả trong môi trường thật. Chạy tay, nên không dùng để tính thống kê. |

## Những khác biệt có thể ảnh hưởng tới kết quả

| # | Khác biệt | API `inline` | API `discovery` | Antigravity | Ảnh hưởng |
|---|---|---|---|---|---|
| 1 | **Kích hoạt skill** | Luôn bật, bỏ qua phần mô tả | Model đọc mô tả rồi tự quyết | Model đọc danh sách skill rồi tự quyết. Log vòng trước cho thấy model gọi `read_file` để đọc `SKILL.md` | **Lớn.** v4.3 đã sửa phần mô tả. `inline` không đo được thay đổi này, `discovery` và Antigravity thì có. Vì vậy báo cáo có cột "tỷ lệ nạp SKILL.md". |
| 2 | **System prompt của agent** | Chỉ có lời dẫn ngắn của benchmark | Như `inline` | Antigravity có system prompt riêng, công cụ riêng và skill khác. Log từng ghi nhận model đọc thêm `using-superpowers/SKILL.md` | **Trung bình.** Điểm tuyệt đối không so được giữa hai môi trường. Chênh lệch giữa v4.2 và v4.3 có thể ổn định hơn, nhưng **chưa được chứng minh**. |
| 3 | **Model và cấu hình sinh** | Model id công khai. temperature, seed, thinking budget đặt được và được ghi lại | Như `inline` | Tên model là nhãn của sản phẩm (log cũ ghi `gemini-4-hydrogen-high`). temperature và thinking do sản phẩm quyết định | **Lớn với điểm tuyệt đối.** Cần chọn model API gần nhất và ghi lại. **Giả định:** nhãn trong Antigravity có thể không tương ứng một-một với model id trên API. |
| 4 | **Công cụ đọc file** | `read_skill_file` chỉ mở được file của skill | Như `inline`, có thêm `SKILL.md` | `read_file` dùng đường dẫn tuyệt đối, mở được mọi file | **Nhỏ đến trung bình.** API không cho model đọc file ngoài skill, nên hành vi đọc gọn hơn thực tế. |
| 5 | **Tần suất mở `references/`** | Model tự quyết | Model tự quyết | Log v4.2: khoảng 9/13 lượt có mở `references/` | **Trung bình, và lệch giữa hai phiên bản.** Bảng ví dụ nằm trong `references/` ở v4.2 nhưng nằm trong `SKILL.md` ở v4.3. Nếu model ít mở `references/`, v4.3 có lợi thế ví dụ. Xem `leakage-review.md`. |
| 6 | **Skill cài sẵn ngoài dự án** | Không có | Không có | Có thể nạp skill global ở `~/.gemini/config/skills/`. Hai vòng trước đã bị lọt skill vào nhóm đối chứng | **Lớn nếu không kiểm soát.** Integration Test phải gỡ bản global trước khi chạy, và ghi đường dẫn file mà model đã đọc. |
| 7 | **Ngữ cảnh** | Một lượt hỏi, không có lịch sử | Như `inline` | Có thông tin workspace, có thể có lịch sử hội thoại | **Nhỏ đến trung bình.** Integration Test phải mở hội thoại mới cho mỗi ca. |
| 8 | **Kết quả đầu ra** | Văn bản thô | Như `inline` | Agent có thể thêm bước lập kế hoạch, danh sách việc, hoặc định dạng riêng | **Trung bình với Naturalness và Conciseness.** Chỉ chấm câu trả lời cuối cùng gửi người dùng. |
| 9 | **Token và chi phí** | Lấy đúng từ API | Như `inline` | Không đo được | Integration Test không có số liệu chi phí. |

## Cách dùng kết quả

1. **Kết luận chính** chỉ dựa trên API `inline` ở giai đoạn `full`, theo `preregistration.json`.
2. **API `discovery`** báo cáo riêng. Nếu tỷ lệ nạp `SKILL.md` của v4.2 và v4.3 khác nhau rõ, thì khác biệt chất lượng ở chế độ này lẫn cả tác động của phần mô tả.
3. **Integration Test** là bước xác nhận định tính. Nếu kết quả trong Antigravity đi ngược chiều với API (ví dụ v4.3 không được nạp, hoặc nhóm đối chứng bị lọt skill), phải ghi lại và chưa merge.
4. Không suy diễn điểm tuyệt đối từ API sang trải nghiệm trong Antigravity.
