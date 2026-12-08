# Integration Test: chạy skill thật trong Antigravity

Đây là bước làm tay, chạy sau khi API benchmark đã xong. Mục đích là kiểm tra hai điều: Antigravity có nạp đúng phiên bản skill không, và kết quả có cùng chiều với API không. Vì sao bước này không thay được API benchmark: xem [runtime-parity.md](./runtime-parity.md).

Không có chi phí API nào được ghi lại cho bước này. Mọi thao tác diễn ra trong Antigravity trên máy của bạn.

## 1. Chuẩn bị (một lần)

1. **Gỡ bản skill global** để nhóm `no_skill` không bị lọt skill. Đổi tên thư mục, đừng xóa:
   ```powershell
   Rename-Item "$env:USERPROFILE\.gemini\config\skills\vietnamese-human-readable-writing" "vietnamese-human-readable-writing.off"
   ```
   Nếu thư mục không tồn tại thì bỏ qua bước này.
2. Tạo 3 workspace trống riêng, ví dụ `D:\ag-test\no_skill`, `D:\ag-test\v4_2`, `D:\ag-test\v4_3`.
3. Xuất đúng phiên bản skill vào hai workspace có skill. Chạy trong thư mục `evaluation/v4.3-benchmark`:
   ```powershell
   py -3 scripts/integration_pack.py export --arm v4_2 --dest D:\ag-test\v4_2\.agents\skills
   ```
   ```powershell
   py -3 scripts/integration_pack.py export --arm v4_3 --dest D:\ag-test\v4_3\.agents\skills
   ```
4. Xuất đề bài và file mẫu để ghi kết quả:
   ```powershell
   py -3 scripts/integration_pack.py prompts --stage smoke --out D:\ag-test\prompts
   ```
   Dùng `--stage pilot` nếu muốn chạy cả 13 ca mới.

## 2. Chạy từng ca

Với mỗi dòng trong `D:\ag-test\prompts\outputs-template.jsonl`:

1. Mở workspace đúng với `arm` của dòng đó.
2. **Mở một hội thoại mới**, không dùng lại hội thoại cũ.
3. Dán nguyên văn nội dung file `<case_id>.txt`. Không thêm câu dẫn.
4. Chép **câu trả lời cuối cùng gửi người dùng** vào trường `text`. Bỏ phần kế hoạch hay danh sách việc của agent nếu có.
5. Mở phần log công cụ của Antigravity và ghi lại:
   - `skill_md_read_path`: đường dẫn đầy đủ của `SKILL.md` mà agent đã đọc. Để trống nếu agent không đọc.
   - `reference_read_paths`: các file trong `references/` mà agent đã mở.
   - `other_skills_read`: các skill khác mà agent đã đọc, ví dụ `using-superpowers`.
6. Điền `model_label`, đúng nhãn model mà Antigravity hiển thị và giống nhau cho mọi dòng, cùng với `antigravity_version`.

## 3. Nhập kết quả và chấm điểm

```powershell
py -3 scripts/integration_pack.py import --run-id ag-smoke-01 --stage smoke --file D:\ag-test\prompts\outputs-template.jsonl
```

Script sẽ báo động nếu nhóm `no_skill` có đọc `SKILL.md`, hoặc nếu `SKILL.md` được nạp từ đường dẫn ngoài workspace (thường là bản global). Khi đó `analyze.py` đánh dấu lượt chạy là **không hợp lệ**.

Sau đó chấm và phân tích như lượt chạy API (xem [SMOKE-TEST.md](./SMOKE-TEST.md), bước 6–7). Bước chấm có gọi API của giám khảo, nên cần chấp thuận và có `--approve-paid-calls`.

## 4. Đọc kết quả

- Kết quả Integration Test không bao giờ được dùng để kết luận chính (`not_for_conclusion`).
- Cần xem ba điểm:
  1. **Tỷ lệ nạp `SKILL.md`** của v4.2 và v4.3. Nếu v4.3 được nạp thường xuyên hơn, có thể phần mô tả mới có tác dụng.
  2. **Có rò skill vào nhóm đối chứng không.**
  3. **Chiều chênh lệch** giữa v4.3 và v4.2 có giống kết quả API không.
- Khi xong, trả lại bản global nếu cần:
  ```powershell
  Rename-Item "$env:USERPROFILE\.gemini\config\skills\vietnamese-human-readable-writing.off" "vietnamese-human-readable-writing"
  ```
