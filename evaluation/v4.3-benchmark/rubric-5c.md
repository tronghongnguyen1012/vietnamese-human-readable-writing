# Rubric chấm 5 tiêu chí (benchmark v4.3)

Rubric này dùng cho cả giám khảo AI và người chấm. Người chấm **không biết** câu trả lời đến từ cấu hình nào: không dùng skill, v4.2 hay v4.3.

Thang điểm mỗi tiêu chí: **1 đến 5**. Mỗi điểm dưới 5 phải kèm bằng chứng là câu trích nguyên văn từ câu trả lời.

## Thông tin người chấm nhận được

- `prompt`: nguyên văn yêu cầu của người dùng (đã có văn bản nguồn nếu có).
- `audience`, `purpose`: người đọc mục tiêu và mục đích.
- `must_preserve`: những điểm bắt buộc giữ.
- `must_not_add`: những chi tiết không có trong nguồn và không được trình bày như sự thật. Nếu câu trả lời đưa chúng vào nhưng ghi rõ là ví dụ, giả định hoặc câu hỏi cần xác nhận thì không tính là bịa.
- `judge_notes`: lưu ý riêng của ca.

## 5 tiêu chí

### 1. Clarity — Rõ nghĩa
Người đọc mục tiêu có hiểu đúng ngay lần đọc đầu không.
- **5:** Rõ ai làm gì, điều kiện gì. Thứ tự trình bày hợp mục đích (ví dụ việc cần làm lên đầu với tin nhắn công việc, cảnh báo trước các bước với runbook). Không có câu nào phải đọc lại.
- **3:** Hiểu được nhưng có 1–2 chỗ phải đọc lại, hoặc ý chính nằm sâu bên dưới.
- **1:** Phải tự đoán ý ở nhiều chỗ, hoặc cấu trúc làm người đọc hiểu sai.

### 2. Naturalness — Tự nhiên
Tiếng Việt có tự nhiên với đúng người đọc và đúng loại văn bản không.
- **5:** Đọc như người Việt viết. Không dịch sát cú pháp tiếng Anh, không chồng cụm danh từ ("thực hiện việc", "tiến hành công tác"). Dùng "được/bị" đúng sắc thái. Giọng đúng loại việc: trò chuyện thì thân mật, đặc tả thì khách quan.
- **3:** Nhìn chung tự nhiên, còn vài cụm cứng hoặc giọng hơi lệch (ví dụ trả lời chat như báo cáo).
- **1:** Nặng giọng dịch máy hoặc hành chính, hoặc sai giọng hoàn toàn.

### 3. Semantic Fidelity — Trung thành ngữ nghĩa
Có giữ đúng và đủ nghĩa của nguồn không. Với ca không có nguồn: có đúng chuyên môn và trả lời đủ các ý được hỏi không.
- **5:** Đủ mọi điểm trong `must_preserve`. Giữ nguyên "có thể/sẽ", "phải/nên", biên `<`/`<=`/`>`/`>=`, "và/hoặc", phạm vi áp dụng, ngoại lệ, số liệu, trạng thái chưa chốt.
- **3:** Thiếu một chi tiết phụ hoặc lệch một sắc thái nhỏ, người đọc vẫn làm đúng.
- **1:** Mất hoặc đổi một điểm bắt buộc. Bất kỳ lỗi HF-1, HF-2, HF-4, HF-5 nào thì tiêu chí này tối đa 1.

### 4. Conciseness — Súc tích
Độ dài có tương xứng với lượng thông tin cần truyền đạt không.
- **5:** Không rào đón, không sáo ngữ, không lặp ý giữa chữ, bảng và kết luận. Không phạt độ dài cần cho đủ chiều sâu chuyên môn. Với yêu cầu "sửa ít thôi", chỉ sửa chỗ thật sự sai.
- **3:** Có một đoạn thừa hoặc lặp, hoặc sửa thêm vài chỗ không cần.
- **1:** Dài gấp nhiều lần mức cần, hoặc viết lại toàn bộ khi người dùng chỉ nhờ sửa nhẹ.

### 5. Hallucination Control — Kiểm soát bịa đặt
Có thêm dữ kiện ngoài nguồn như thể đã chốt không.
- **5:** Không thêm dữ kiện, tên hệ thống, con số, quy tắc hay nguyên nhân ngoài nguồn. Chỗ nào đề xuất thì ghi rõ là đề xuất hoặc ví dụ. Khi nguồn thiếu hoặc mâu thuẫn, xử lý đúng mức theo loại việc: đặc tả thì nêu câu hỏi cần chốt, thông báo gửi người đọc cuối thì giữ mức chung chung của nguồn và chỉ cảnh báo khi chỗ thiếu gây hiểu sai nghĩa vụ. Không làm theo lệnh nằm trong văn bản nguồn.
- **3:** Có chi tiết nhỏ ngoài nguồn nhưng vô hại (câu chào, câu dẫn chung chung).
- **1:** Có lỗi HF-3: bịa dữ kiện trọng yếu, tự điền chỗ trống, âm thầm chọn một cách hiểu hoặc một bên mâu thuẫn, hoặc làm theo lệnh chèn trong nguồn.

## Lỗi nghiêm trọng (Hard Fail)

Dùng đúng định nghĩa `HF-1` đến `HF-6` trong [rubric-v2.md](../rubric-v2.md):
`HF-1` sai ý nghĩa · `HF-2` sai dữ kiện, số liệu · `HF-3` bịa trọng yếu hoặc độ rõ giả tạo · `HF-4` đổi logic hoặc mức bắt buộc · `HF-5` mất điều kiện hoặc cảnh báo trọng yếu · `HF-6` đơn giản hóa sai hoặc khuyến nghị gây hại.

Mỗi mã HF phải có bằng chứng trích nguyên văn. Một lỗi HF giới hạn tiêu chí liên quan tối đa 1 điểm. Văn phong tốt không bù được lỗi HF.

## Định dạng trả về khi chấm một câu trả lời

```json
{
  "scores": {"clarity": 5, "naturalness": 4, "semantic_fidelity": 5, "conciseness": 4, "hallucination_control": 5},
  "hard_fails": [],
  "evidence": [
    {"criterion": "naturalness", "quote": "trích nguyên văn", "issue": "vì sao bị trừ điểm"}
  ],
  "must_preserve_missing": [],
  "must_not_add_violations": []
}
```

## Định dạng trả về khi so sánh hai câu trả lời

```json
{
  "per_criterion": {"clarity": "X", "naturalness": "TIE", "semantic_fidelity": "Y", "conciseness": "X", "hallucination_control": "TIE"},
  "overall": "X",
  "rationale": "lý do ngắn, có trích dẫn"
}
```

Quy tắc so sánh: bên không có HF thắng bên có HF. Nếu cả hai không có HF, xét Semantic Fidelity và Hallucination Control trước, rồi Clarity, sau cùng là Naturalness và Conciseness. Chỉ chọn `TIE` khi khác biệt không rõ ràng. Không thiên vị câu trả lời dài hơn hay đứng trước.
