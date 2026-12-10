# Benchmark v4.3: cách trình bày instruction có làm đầu ra tốt hơn không?

v4.3 giữ nguyên toàn bộ quy tắc của v4.2 và chỉ viết lại `SKILL.md` cho dễ đọc. Benchmark này kiểm tra xem riêng thay đổi cách trình bày có làm câu trả lời của Gemini tốt hơn không.

**Chưa có kết quả runtime thì chưa kết luận gì.** Chưa merge PR v4.3 trước khi chủ repo review kết quả.

| Muốn làm gì | Đọc file nào |
|---|---|
| Chạy Smoke Test trên máy Windows | [SMOKE-TEST.md](./SMOKE-TEST.md) |
| Biết API khác Antigravity ở đâu | [runtime-parity.md](./runtime-parity.md) |
| Chạy thử skill trong Antigravity | [integration-test.md](./integration-test.md) |
| Xem rà soát rò rỉ dữ liệu | [leakage-review.md](./leakage-review.md) |
| Xem tiêu chí chấm | [rubric-5c.md](./rubric-5c.md) |
| Xem điều kiện kết luận đã khóa | `preregistration.json`, sinh từ `scripts/preregistration.py` |

## Ba cấu hình, cùng một model

| Cấu hình | Skill |
|---|---|
| `no_skill` | Không có skill, không có tool |
| `v4_2` | commit `2612361` (main, v4.2.0-beta) |
| `v4_3` | commit `b2c32fb` (nhánh `enhance/skill-readability`, v4.3.0-beta) |

- File skill được lấy bằng `git show <commit>:...`, nên luôn đúng như đã commit. Script không đọc thư mục skill đang có trên máy.
- Phần lời dẫn bọc quanh skill giống hệt nhau giữa `v4_2` và `v4_3`.
- Cả ba cấu hình dùng cùng model id, cùng generation config, cùng seed cho từng lần lặp. Thứ tự lượt gọi được xáo trộn.

**Cách nạp skill** (`--loading`):
- `inline` (**chính**): `SKILL.md` nằm sẵn trong system instruction, `references/` được mở qua tool `read_skill_file`.
- `discovery` (phụ): model chỉ thấy tên và mô tả skill, rồi tự quyết định có đọc hay không. Gần với Antigravity hơn.
- Integration Test chạy tay trong Antigravity.

## Bộ dữ liệu (`dataset.jsonl`, 20 ca)

| Tập | Số ca | Ghi chú |
|---|---|---|
| `regression_v42` | 7 | Ca cũ `NV-*`. Đã thấy trong lúc phát triển, đề bài có câu nhắc chống bịa đặt. Chỉ dùng để kiểm tra hồi quy. |
| `unseen_v43` | 13 | Ca mới `B43-01..13` (`new-cases.json`). **Tập chính để kết luận.** |
| `unseen_low_overlap` | 8 | Tập con của `unseen_v43`, gồm các ca không giống hoặc ít giống ví dụ trong skill. Dùng cho điều kiện C8. |

Mỗi ca có `task_intent` (5 nhóm tác vụ), `must_preserve`, `must_not_add`, `semantic_overlap` và `asymmetric_example_exposure`. Kiểm tra rò rỉ: `scripts/check_contamination.py` (phải in PASS) và [leakage-review.md](./leakage-review.md).

## Bốn giai đoạn

| Giai đoạn | Ca | Cấu hình | Lần lặp | Lượt sinh | Dùng để kết luận? |
|---|---|---|---|---|---|
| `smoke` | 2 (B43-04, B43-06) | 3 | 1 | 6 | Không |
| `pilot` | 13 ca mới | 3 | 1 | 39 | Không |
| `full` | 20 | 3 | 3 | 180 | **Có** (với `--loading inline`) |
| Integration | tùy chọn | 3 | 1 | làm tay | Không, chỉ xác nhận |

Mỗi giám khảo chấm từng câu trả lời riêng, và so sánh từng cặp cấu hình theo cả hai thứ tự vị trí. Như vậy mỗi lượt sinh tương ứng 3 lượt chấm cho mỗi giám khảo.

## Giám khảo

- `run_judge.py --judge-provider gemini|anthropic|openai --judge-model <id> --judge-id <nhãn>`.
- Quy định đã khóa: **ít nhất 2 giám khảo, trong đó ít nhất 1 không thuộc họ Gemini**.
- Khi hai giám khảo bất đồng (một bên có lỗi HF còn bên kia không, hoặc điểm lệch từ 2 trở lên, hoặc kết quả so sánh cặp khác nhau), giám khảo thứ ba chấm lại riêng các mục đó (`--only-disagreements J1,J2`). Sau đó `analyze.py --tiebreak J3` tổng hợp kết quả đồng thuận.
- Giám khảo không biết câu trả lời đến từ cấu hình nào. Thứ tự X/Y được xáo trộn và mọi cặp được chấm theo cả hai thứ tự.

## Thống kê

- **Đơn vị phân tích là test case.** Các lần lặp trên cùng một ca được lấy trung bình, không tính là mẫu độc lập.
- Báo cáo gồm Mean, Median, SD giữa các ca, SD trong ca, CI 95% (bootstrap theo ca, 10.000 lần), Win/Tie/Loss theo ca (hòa khi lệch dưới 0,25), sign test, tỷ lệ HF theo ca, số mục `must_preserve` bị thiếu, kết quả theo nhóm tác vụ, và mức đồng thuận giữa các giám khảo.

## Chi phí và chạy tiếp từ checkpoint

- Không có `--approve-paid-calls` thì script không gọi API. Chạy thật **bắt buộc** có `--max-cost-usd` và giá trong `pricing.json` (repo để giá trống, bạn tự điền từ trang giá chính thức).
- `ledger.jsonl` ghi mọi lượt gọi: token vào, token ra, thinking token, chi phí. Ngân sách tính trên tổng chi phí của cả run.
- `scripts/estimate_cost.py --stage ...` ước tính chi phí trước khi chạy.
- Bị ngắt thì chạy lại cùng `--run-id` để tiếp tục. Nếu cấu hình khác bản đã lưu, script từ chối.

## Khả năng tái lập

Mỗi run lưu `manifest.json` gồm: commit của từng skill và SHA-256 của bộ file, model id và `model_version` do API trả về, generation config, seed, SHA-256 của dataset, preregistration và lời dẫn, commit của mã benchmark và trạng thái có thay đổi chưa commit, phiên bản Python và SDK. Mỗi lượt sinh hoặc chấm lưu hash của prompt, token, chi phí và các file mà model đã đọc. Mỗi giám khảo có `judge-manifest.json` ghi SHA-256 của rubric và script chấm.

## Quy tắc kết luận (đã khóa trước khi chạy)

Nội dung đầy đủ nằm trong `preregistration.json`. `preregistration.py check` báo lỗi nếu quy tắc hoặc một file đã khóa (dataset, rubric, script sinh, chấm, phân tích, thống kê) bị thay đổi. Khi đó lượt chạy thật bị chặn và báo cáo bị đánh dấu là không hợp lệ.

Chỉ kết luận "v4.3 tốt hơn v4.2" khi lượt `full`, chế độ `inline`, tập `unseen_v43` thỏa **cả 8 điều kiện** với mọi giám khảo, hoặc với kết quả đồng thuận sau phân xử:

1. **C1:** Tỷ lệ HF theo ca không tăng.
2. **C2:** Semantic Fidelity không kém hơn: cận dưới CI 95% ≥ −0,25.
3. **C3:** Hallucination Control không kém hơn, theo cùng cách tính.
4. **C4:** Số mục `must_preserve` bị thiếu không tăng.
5. **C5:** Cải thiện có ý nghĩa thực tế: ít nhất một trong Clarity, Naturalness, Conciseness tăng ≥ +0,30 điểm và có cận dưới CI > 0.
6. **C6:** Khi so sánh trực tiếp, số ca thắng nhiều hơn số ca thua.
7. **C7:** Không tăng HF trên tập hồi quy.
8. **C8:** Mức tăng ở C5 vẫn > 0 trên tập con ít trùng lặp.

Có ba kết luận "xấu" hoặc "chưa đủ":
- **Kém hơn:** cận trên CI của Fidelity hoặc Hallucination Control < 0, hoặc HF tăng rõ.
- **Chưa đủ bằng chứng:** mọi trường hợp còn lại.
- **Không hợp lệ:** dry run, `model_version` không đồng nhất, thiếu dữ liệu, file đã khóa bị sửa, hoặc nhóm `no_skill` bị lọt skill.

Smoke và Pilot luôn được ghi là "không dùng để kết luận". Kết luận của giám khảo AI chỉ là bước sàng lọc. Quyết định merge dựa trên người review đọc gói chấm mù (`make_blind_packet.py`).

## Danh sách script

| Script | Việc |
|---|---|
| `build_dataset.py` | Dựng `dataset.jsonl` từ 7 ca cũ và `new-cases.json` |
| `check_contamination.py` | Kiểm tra trùng lặp câu chữ và ngữ nghĩa → `contamination-report.json` |
| `preregistration.py` | `lock` hoặc `check` điều kiện kết luận |
| `estimate_cost.py` | Ước tính token và chi phí theo giai đoạn |
| `run_generation.py` | Sinh câu trả lời cho các giai đoạn, cách nạp skill, ngân sách và checkpoint |
| `run_judge.py` | Chấm riêng từng bài và so sánh cặp. Hỗ trợ nhiều nhà cung cấp và phân xử bất đồng |
| `analyze.py` | Báo cáo thống kê và đối chiếu C1–C8 → `report.md`, `summary.json` |
| `make_blind_packet.py` | Gói chấm mù cho người |
| `integration_pack.py` | Xuất skill, xuất đề bài, nhập kết quả Integration Test |
| `providers.py`, `cost.py`, `stats.py`, `common.py`, `text_metrics.py` | Thư viện dùng chung |

Mọi script chính đều có `--dry-run`. Ở chế độ này script không gọi API và chỉ ghi vào `runs/_dryrun-*`, thư mục đã được `.gitignore` bỏ qua.

## Giới hạn đã biết

- Kết quả API không thay được trải nghiệm trong Antigravity. Xem [runtime-parity.md](./runtime-parity.md).
- 13 ca mới chỉ đủ để thấy khác biệt lớn.
- Bảng đánh giá rò rỉ ngữ nghĩa do một người lập. Nên có người thứ hai đọc lại trước khi chạy `full`.
- Lượt chấm bị lỗi rồi thử lại vẫn tính phí. Ngân sách có thể vượt tối đa một lượt gọi.
- Các chỉ số tự động trong `text_metrics.py` chỉ gợi ý chỗ cần xem, không thay được điểm chấm.
