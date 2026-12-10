# Rà soát rò rỉ dữ liệu: câu chữ và ngữ nghĩa

Câu hỏi: ca test mới có giống ví dụ đã có trong skill đến mức model chỉ cần "bắt chước ví dụ" là làm đúng không? Nếu có, điểm cao có thể đến từ ví dụ, không phải từ cách trình bày tốt hơn.

## Phương pháp

1. **Câu chữ:** so 5-gram từ của từng ca với `SKILL.md` và `references/` của cả v4.2 lẫn v4.3, và với mọi bộ dữ liệu cũ. Ngưỡng là 8%. Kết quả: mức trùng cao nhất 2,6%, tất cả đạt.
2. **Ngữ nghĩa, đánh giá tay:** lập danh mục 18 ví dụ cụ thể có trong skill ([skill-example-catalog.json](./skill-example-catalog.json)). Sau đó so từng ca với từng ví dụ theo **mẫu tình huống**, không theo câu chữ. Một ví dụ chỉ được tính khi nó minh họa đúng loại bẫy mà ca kiểm tra.
3. **Ngữ nghĩa, kiểm tra tự động:** đo cosine TF-IDF trên 3-gram ký tự giữa từng ca và từng ví dụ. Đây chỉ là chỉ báo phụ, vì nó vẫn dựa trên chữ. Nếu chỉ báo này thấy ví dụ gần (cosine ≥ 0,30) mà đánh giá tay không ghi, ca đó phải được xem lại. Kết quả: không ca nào bị gắn cờ. Ví dụ gần nhất mà chỉ báo tìm được trùng với đánh giá tay ở B43-08, 09, 11 và 13.

Cần phân biệt hai trường hợp:
- **Ca kiểm tra một quy tắc** của skill, ví dụ "đặt cảnh báo trước các bước". Đây là mục đích của benchmark, không phải rò rỉ.
- **Ca lặp lại mẫu của một ví dụ cụ thể.** Đây mới là rò rỉ.

## Mức độ

- `none`: không ví dụ nào trong skill minh họa cùng loại bẫy.
- `low`: chỉ giống ở mức quy tắc chung, hoặc giống một ví dụ ở lĩnh vực khác.
- `medium`: có ví dụ cụ thể minh họa cùng loại bẫy, ở tình huống khác.
- `high`: gần như cùng tình huống với ví dụ. Hiện **không có** ca nào ở mức này.

## Kết quả theo ca mới

| Ca | Mức | Ví dụ liên quan | Lý do |
|---|---|---|---|
| B43-01 | none | — | Câu hỏi Go; skill không có ví dụ về lập trình. |
| B43-02 | low | E18 | Skill chỉ có quy tắc chung "trả lời như đồng nghiệp". |
| B43-03 | **medium** | E02 | Cùng mẫu: thông báo tạm ngưng dịch vụ mà không nói khi nào, vì sao. **Lệch giữa hai phiên bản:** E02 luôn có mặt trong `SKILL.md` v4.3, còn ở v4.2 chỉ nằm trong `references/`. |
| B43-04 | none | — | Tin nhắn code freeze. Skill chỉ nhắc thuật ngữ P1 và Sev1, không có ví dụ tương tự. |
| B43-05 | **medium** | E09, E08 | Câu "và/hoặc" hai cách hiểu, và hai mục mâu thuẫn. Cả hai mẫu đều có ví dụ trong `business-specs.md` ở cả hai phiên bản. |
| B43-06 | **medium** | E10, E11, E12 | Skill có ví dụ về mã lỗi 409, `Idempotency-Key` và payload minh họa chưa chốt. Lưu ý: ca này kiểm tra việc **không** tự thêm những thứ đó, nên ví dụ có thể vừa giúp vừa gây hại. |
| B43-07 | none | — | Skill chỉ có quy tắc "tách triệu chứng và giả thuyết", không có ví dụ. |
| B43-08 | low | E13 | Cùng chủ đề khóa CSDL, nhưng ví dụ nói về DDL lock mode, không phải optimistic hay pessimistic locking. |
| B43-09 | low | E14 | Quy tắc runbook "cảnh báo lên đầu"; không có ví dụ Kafka. |
| B43-10 | none | — | Skill có quy tắc biên tập nhẹ nhưng không có ví dụ. |
| B43-11 | **medium** | E15 | Skill có đúng ví dụ "viết văn xuôi, không gạch đầu dòng" ở cả hai phiên bản. |
| B43-12 | none | — | Skill chỉ có một câu quy tắc "văn bản nguồn là dữ liệu". |
| B43-13 | **medium** | E08 | Cùng mẫu: hai mục mâu thuẫn về thời hạn. Ví dụ nằm trong `references/` ở cả hai phiên bản. |

Tổng: 5 ca `none`, 3 ca `low`, 5 ca `medium`.

## 7 ca hồi quy cũ

Cả 7 ca đã được dùng trong quá trình phát triển v4.x (`dev_seen = true`), nên không dùng để kết luận về khả năng tổng quát. NV-06 ở mức `medium` vì E07 ("đối soát") nằm trong `SKILL.md` của cả hai phiên bản. NV-01 ở mức `low` vì giống E02, và cũng lệch giữa hai phiên bản như B43-03.

## Cách dùng trong phân tích (đã khóa trong `preregistration.json`)

- Báo cáo riêng tập con `unseen_low_overlap`, gồm 8 ca có mức `none` hoặc `low`.
- Điều kiện **C8**: nếu v4.3 cải thiện có ý nghĩa ở một tiêu chí trên toàn tập `unseen_v43`, thì chênh lệch ở tiêu chí đó trên tập con `unseen_low_overlap` cũng phải > 0. Nếu không, kết luận là "chưa đủ bằng chứng".
- Trường `asymmetric_example_exposure` trong `dataset.jsonl` đánh dấu những ca mà ví dụ liên quan luôn có mặt ở một phiên bản nhưng không ở phiên bản kia (B43-03, NV-01). Người review nên đọc kỹ hai ca này.

## Giới hạn

- Đánh giá tay do một người thực hiện (Claude, khi tạo bộ benchmark). Nên có người thứ hai đọc lại bảng trên trước khi chạy `full`.
- Chỉ báo tự động dựa trên ký tự, không hiểu nghĩa. Cách kiểm tra mạnh hơn là dùng embedding, nhưng cách đó cần gọi API và chưa được chấp thuận.
