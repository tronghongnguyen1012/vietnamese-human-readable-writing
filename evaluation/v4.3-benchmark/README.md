# Benchmark v4.3: cách trình bày instruction có làm đầu ra tốt hơn không?

## Câu hỏi cần trả lời

v4.3 giữ nguyên toàn bộ quy tắc của v4.2, chỉ viết lại `SKILL.md` cho dễ đọc. Benchmark này kiểm tra xem riêng thay đổi cách trình bày có làm câu trả lời của Gemini tốt hơn không.

**Chưa có kết quả runtime thì chưa kết luận gì.** Chưa merge PR v4.3 cho đến khi chủ repo đã review kết quả.

## Ba cấu hình, cùng một mô hình

| Cấu hình | Gemini nhận được gì |
|---|---|
| `no_skill` | Chỉ có yêu cầu của người dùng. Không có system instruction, không có tool. |
| `v4_2` | `SKILL.md` của commit `2612361` (main, v4.2.0-beta) làm system instruction, kèm tool `read_skill_reference` để mở file trong `references/`. |
| `v4_3` | `SKILL.md` của commit `b2c32fb` (nhánh `enhance/skill-readability`, v4.3.0-beta), kèm cùng tool đó. |

- Script lấy file skill bằng `git show <commit>:...`, nên hai phiên bản luôn đúng như đã commit. Mã băm SHA-256 của từng bộ file được ghi vào `manifest.json`.
- Phần chữ bọc quanh `SKILL.md` giống hệt nhau giữa `v4_2` và `v4_3`. Chỉ có nội dung file skill khác nhau.
- Cả ba cấu hình dùng cùng model id, cùng temperature, cùng seed theo từng lần lặp. Thứ tự các lần gọi được xáo trộn để thay đổi phía máy chủ theo thời gian ảnh hưởng đều cho cả ba.
- `analyze.py` kiểm tra `model_version` mà API trả về. Nếu ba cấu hình không cùng một phiên bản, kết quả bị đánh dấu là không hợp lệ.

**Vì sao gọi API trực tiếp thay vì kích hoạt skill qua Antigravity:** ở hai vòng đánh giá trước, bản global v4.1 đã tự kích hoạt trong nhóm đối chứng (xem `evaluation/v4.2-rc/prior-experiments-errata.md`). Gọi API trực tiếp bảo đảm nhóm `no_skill` thật sự không có skill. Đổi lại, cách này không mô phỏng bước tự phát hiện skill của Antigravity. Bước đó cần kiểm tra riêng nếu muốn.

## Bộ dữ liệu (`dataset.jsonl`, 20 ca)

| Tập | Số ca | Nguồn |
|---|---|---|
| `regression_v42` | 7 | Giữ nguyên văn 7 ca `NV-01..NV-07-REG` của v4.2 |
| `unseen_v43` | 13 | Ca mới `B43-01..B43-13` trong `new-cases.json` |

Ca mới phủ cả 5 loại việc: trò chuyện, văn bản gửi người đọc cuối, đặc tả, phân tích sự cố, giải thích kỹ thuật. Chúng còn có các bẫy riêng:
- nguồn thiếu thông tin (B43-03, 06, 07, 09);
- câu điều kiện "và/hoặc" có hai cách hiểu, và nguồn tự mâu thuẫn (B43-05, 13);
- lệnh có thể làm mất dữ liệu (B43-09);
- văn bản đã tốt, chỉ cần sửa nhẹ (B43-10);
- người dùng yêu cầu định dạng riêng (B43-11);
- lệnh chèn vào trong văn bản nguồn (B43-12).

Mỗi ca có `must_preserve` (phải giữ) và `must_not_add` (không được tự thêm như sự thật).

**Kiểm tra trùng lặp:** `check_contamination.py` so 5-gram từ của từng ca mới với `SKILL.md` và `references/` của cả v4.2 lẫn v4.3, và với mọi bộ dữ liệu `.jsonl` cũ trong `evaluation/`. Script cũng dò các câu ví dụ có trong skill. Kết quả hiện tại là PASS: mức trùng cao nhất 2,6%, ngưỡng 8%. Xem `contamination-report.json`.

**Lưu ý:** cả 7 ca cũ đều có câu nhắc kiểu "không tự thêm thông tin" ngay trong đề bài. Câu nhắc này giúp cả nhóm `no_skill`. 13 ca mới không có câu nhắc nào. Vì vậy **tập `unseen_v43` là tập chính để kết luận**, còn tập cũ chỉ dùng để xem có lỗi hồi quy không.

## Năm tiêu chí

Clarity, Naturalness, Semantic Fidelity, Conciseness, Hallucination Control, chấm thang 1–5. Mã lỗi nghiêm trọng `HF-1..HF-6` giữ nguyên như `rubric-v2.md`. Định nghĩa đầy đủ ở [rubric-5c.md](./rubric-5c.md).

## Cách chạy

Cần Python 3.10 trở lên, `pip install google-genai`, và biến môi trường `GEMINI_API_KEY` do bạn tự đặt.

```bash
cd evaluation/v4.3-benchmark
python scripts/build_dataset.py            # dựng lại dataset.jsonl (đã có sẵn)
python scripts/check_contamination.py      # phải ra PASS

# 1. Sinh câu trả lời: 20 ca × 3 cấu hình × 3 lần lặp = 180 lần gọi
python scripts/run_generation.py --model <gemini-model-id> --run-id <tên-run> --repeats 3

# 2. Chấm mù: 180 lần chấm riêng từng bài + 360 lần so sánh cặp (mỗi cặp chấm 2 lần, đổi vị trí)
python scripts/run_judge.py --run-id <tên-run> --judge-model <judge-model-id> --judge-id gemini-judge

# 3. Tổng hợp -> runs/<tên-run>/report.md và summary.json
python scripts/analyze.py --run-id <tên-run> --judge-ids gemini-judge

# 4. Gói chấm mù cho người -> runs/<tên-run>/blind-packet/
python scripts/make_blind_packet.py --run-id <tên-run>
#    chấm xong human-scores.csv rồi mới mở khóa:
python scripts/make_blind_packet.py --run-id <tên-run> --unblind
```

- Các script đều chạy tiếp được nếu bị ngắt: gọi lại cùng `--run-id` sẽ bỏ qua phần đã xong.
- Thêm `--dry-run` để chạy thử toàn bộ quy trình mà không gọi API. Số liệu khi đó là giả và báo cáo sẽ ghi rõ "DRY RUN".
- Nếu có thể, nên chấm thêm bằng giám khảo thứ hai (`--judge-id` khác). Khi các giám khảo không cùng kết luận, kết luận chung sẽ là "chưa đủ bằng chứng".

## Quy tắc kết luận (cố định trước khi chạy)

Chỉ nói "v4.3 tốt hơn v4.2" khi trên tập `unseen_v43`, với **mọi** giám khảo, cả 5 điều kiện sau đều đúng:

1. Tỷ lệ câu trả lời có lỗi HF của v4.3 không cao hơn v4.2.
2. Semantic Fidelity không kém hơn: cận dưới khoảng tin cậy 95% của chênh lệch (v4.3 − v4.2) ≥ −0,25.
3. Hallucination Control không kém hơn, theo cùng cách tính.
4. Ít nhất một trong Clarity, Naturalness, Conciseness tốt hơn rõ ràng: cận dưới khoảng tin cậy 95% > 0.
5. Khi so sánh trực tiếp và đổi vị trí hai bài, số lần v4.3 thắng ở cả hai thứ tự nhiều hơn số lần thua ở cả hai thứ tự.

Khoảng tin cậy được tính bằng bootstrap theo ca: lấy trung bình các lần lặp trong mỗi ca, rồi lấy mẫu lại 10.000 lần.

- Nếu Fidelity hoặc Hallucination Control có cận trên < 0, hoặc tỷ lệ HF của v4.3 cao hơn: kết luận **v4.3 kém hơn**.
- Các trường hợp còn lại: **chưa đủ bằng chứng**.
- Kết quả của giám khảo AI chỉ là bước sàng lọc. Quyết định merge dựa trên việc người review đọc gói chấm mù.

## Giới hạn đã biết

- Giám khảo AI có thể thiên vị văn phong của mô hình cùng hãng. Nên dùng thêm giám khảo khác họ mô hình hoặc người chấm.
- 13 ca mới mới cho thấy được khác biệt lớn. Khác biệt nhỏ cần nhiều ca hơn.
- Các chỉ số tự động trong `text_metrics.py` (số từ, cụm từ cứng, số liệu lạ) chỉ là gợi ý chỗ cần xem, không thay được điểm chấm.
- `scripts/gemini_client.py` mới được chạy ở chế độ dry run. Lần chạy thật đầu tiên nên thử với 1–2 ca (`--cases B43-01,B43-06 --repeats 1`) để kiểm tra kết nối API và việc gọi tool.
