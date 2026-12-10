# Hướng dẫn chạy Smoke Test trên Windows

Smoke Test gồm 2 ca (B43-04, B43-06), 3 cấu hình và 1 lần chạy: 6 lượt sinh câu trả lời, mỗi giám khảo chấm 18 lượt. Mục đích là kiểm tra kết nối, tool đọc file, log và chi phí. **Kết quả Smoke Test không dùng để kết luận v4.3 tốt hơn hay kém hơn.**

Mọi lệnh bên dưới chạy trong PowerShell, tại thư mục `evaluation\v4.3-benchmark` của repo, trên nhánh `eval/v4.3-readability-benchmark`.

## 0. Chạy thử miễn phí trước (không cần API key)

```powershell
$env:PYTHONUTF8 = "1"
```
```powershell
py -3 scripts/preregistration.py check
```
```powershell
py -3 scripts/run_generation.py --stage smoke --run-id smoke-test --dry-run
```
```powershell
py -3 scripts/run_judge.py --run-id smoke-test --judge-id j-gemini --judge-provider gemini --dry-run
```
```powershell
py -3 scripts/run_judge.py --run-id smoke-test --judge-id j-claude --judge-provider anthropic --dry-run
```
```powershell
py -3 scripts/analyze.py --run-id smoke-test --judge-ids j-gemini,j-claude --dry-run
```

Kết quả nằm ở `runs\_dryrun-smoke-test\report.md`. Số liệu ở đây là giả, và thư mục `_dryrun-*` đã được `.gitignore` bỏ qua. Lệnh `check` phải in `PASS`. Nếu không, đừng chạy thật.

## 1. Cài thư viện

```powershell
py -3 -m pip install --upgrade google-genai anthropic openai
```

Chỉ cần thư viện của nhà cung cấp mà bạn dùng. Ví dụ, không dùng giám khảo OpenAI thì bỏ `openai`.

## 2. Đặt API key cho phiên PowerShell hiện tại

```powershell
$env:GEMINI_API_KEY = "<key Gemini>"
```
```powershell
$env:ANTHROPIC_API_KEY = "<key Anthropic>"
```

Cách này chỉ giữ key trong cửa sổ PowerShell đang mở. **Không ghi key vào file nào trong repo.** Script chỉ đọc key từ biến môi trường và không lưu key vào log.

## 3. Chọn model và điền giá

1. Chọn **model id chính xác** cho:
   - Gemini, dùng để sinh câu trả lời. Ví dụ đặt `$GEN = "<model-id Gemini>"`.
   - Giám khảo 1, Gemini (có thể trùng model sinh câu trả lời, nhưng nên dùng model mạnh nhất).
   - Giám khảo 2, **khác họ Gemini** (bắt buộc theo `preregistration.json`). Ví dụ một model Claude.
2. Mở `pricing.json`. Đổi các khóa mẫu thành đúng model id đã chọn, rồi điền giá USD cho 1 triệu token từ **trang giá chính thức**. Điền cả `source_url` và `checked_on`. Nếu không điền giá, script sẽ dừng, vì chạy thật bắt buộc có `--max-cost-usd`.
3. Xem chi phí dự kiến:
   ```powershell
   py -3 scripts/estimate_cost.py --stage smoke --model $GEN --judge-models "<judge-1>,<judge-2>"
   ```
   Đây là ước tính thô, có thể lệch từ 0,5 đến 2 lần.

## 4. Sinh câu trả lời (gọi API tính phí)

```powershell
py -3 scripts/run_generation.py --stage smoke --run-id smoke-01 --model $GEN --temperature 1.0 --approve-paid-calls --max-cost-usd 1
```

- `--approve-paid-calls` là xác nhận bạn đồng ý trả phí. Thiếu cờ này, script sẽ không gọi API.
- `--max-cost-usd 1`: script dừng trước khi tổng chi phí vượt 1 USD. Mức vượt tối đa là một lượt gọi, vì chi phí chỉ biết chính xác sau khi gọi.
- Nếu bị ngắt giữa chừng (lỗi mạng, hết ngân sách), chạy lại **đúng lệnh cũ với cùng `--run-id`**. Script sẽ chạy tiếp từ chỗ dừng. Nếu đổi cấu hình (model, temperature, ...) với cùng `--run-id`, script sẽ từ chối.
- Ghi lại temperature bạn chọn. Phải dùng cùng giá trị này cho Pilot và Full.

## 5. Kiểm tra nhanh trước khi chấm

Mở `runs\smoke-01\generations.jsonl` và xem:
- Mỗi dòng có `text` không rỗng.
- Với `v4_2` và `v4_3`: `skill_loaded` là `true`. `file_reads` cho biết model có mở `references/` không.
- `model_version` giống nhau ở cả 6 dòng.

## 6. Chấm điểm bằng hai giám khảo

```powershell
py -3 scripts/run_judge.py --run-id smoke-01 --judge-id j-gemini --judge-provider gemini --judge-model "<judge-1>" --approve-paid-calls --max-cost-usd 1
```
```powershell
py -3 scripts/run_judge.py --run-id smoke-01 --judge-id j-claude --judge-provider anthropic --judge-model "<judge-2>" --approve-paid-calls --max-cost-usd 1
```

`--max-cost-usd` tính trên **tổng chi phí của cả run**, gồm cả bước sinh câu trả lời. Đặt mức đủ cho cả hai bước.

Nếu hai giám khảo bất đồng nhiều, có thể thêm giám khảo thứ ba. Giám khảo này chỉ chấm lại những mục bất đồng:

```powershell
py -3 scripts/run_judge.py --run-id smoke-01 --judge-id j-gpt --judge-provider openai --judge-model "<judge-3>" --only-disagreements j-gemini,j-claude --approve-paid-calls --max-cost-usd 1.5
```

## 7. Phân tích

```powershell
py -3 scripts/analyze.py --run-id smoke-01 --judge-ids j-gemini,j-claude
```

Thêm `--tiebreak j-gpt` nếu đã chạy giám khảo thứ ba. Kết quả nằm ở `runs\smoke-01\report.md` và `summary.json`. Bảng chi phí thực tế lấy từ `ledger.jsonl`.

## 8. Nên xem gì sau Smoke Test

| Câu hỏi | Xem ở đâu | Điều mong đợi |
|---|---|---|
| Có lượt nào lỗi không? | `ledger.jsonl` (cột `ok`), cuối output của từng lệnh | Không có lỗi, hoặc lỗi đã được thử lại thành công |
| Skill có được nạp không? | Bảng "Sinh câu trả lời" trong report | `v4_2` và `v4_3`: 100% nạp `SKILL.md` |
| Model có dùng tool không? | Cột "Tỷ lệ mở references" | Không bắt buộc 100%, nhưng nếu luôn 0% thì cần xem lại |
| Giám khảo có trả JSON hợp lệ không? | `judgements\<id>\standalone.jsonl`, trường `error` | Không có lỗi phân tích JSON |
| Chi phí thực tế so với ước tính | Bảng chi phí trong report | Dùng để đặt ngân sách cho Pilot (×6,5) và Full (×30) |
| Hai giám khảo có đồng thuận không? | "Mức đồng thuận giữa các giám khảo" | Chỉ để tham khảo, vì 2 ca là quá ít |

Kết luận trong report sẽ luôn là "KHÔNG DÙNG ĐỂ KẾT LUẬN" ở giai đoạn này.

## 9. Gửi lại cho tôi

Gửi file `report.md` và cho biết bạn có thấy lỗi gì không. Đừng gửi API key. Sau khi review Smoke Test, bạn quyết định có chạy Pilot hay không:

```powershell
py -3 scripts/run_generation.py --stage pilot --run-id pilot-01 --model $GEN --temperature 1.0 --approve-paid-calls --max-cost-usd <ngân sách>
```

## Gỡ lỗi thường gặp

- **`UnicodeEncodeError`**: chưa đặt `$env:PYTHONUTF8 = "1"`.
- **`Preregistration chưa hợp lệ`**: có file đã khóa bị sửa. Đừng khóa lại chỉ để chạy được. Hãy xem `git diff` để biết file nào thay đổi.
- **`Chạy thật phải có --max-cost-usd`** hoặc **`pricing.json chưa có giá`**: làm lại bước 3.
- **`run id '_dryrun-...' is reserved`**: không đặt `--run-id` bắt đầu bằng `_dryrun-` khi chạy thật.
