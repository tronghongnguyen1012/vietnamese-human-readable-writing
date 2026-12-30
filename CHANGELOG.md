# Lịch sử Phiên bản (`CHANGELOG.md`)

Tài liệu ghi nhận quá trình tiến hóa của **Vietnamese Human-Readable Writing Skill** qua các vòng nghiên cứu, kiểm thử và ổn định độc lập.

---

## `v4.6.0-beta` — Không tự gán chủ thể, không nén câu quá mức

- **Không tự gán chủ thể:** khi nguồn không nói ai làm hoặc làm ở đâu, giữ câu trung tính hoặc ghi là chưa rõ. Quy tắc "câu nên cho thấy rõ ai làm gì" trước đây dễ khiến người viết tự thêm chủ thể.
- **So từng câu với nguồn khi viết lại:** soát chủ thể, mức bắt buộc hoặc chắc chắn, điều kiện, và chi tiết mới xuất hiện. Áp dụng cả với văn bản ngắn.
- **Không nén câu quá mức:** thêm quy tắc và một ví dụ sửa câu cụt, vì các ví dụ cũ chủ yếu chữa câu dài dòng hoặc dịch sát.
- `SKILL.md`: 145 → 149 dòng.
- **Chưa đánh giá lại** bằng bộ kiểm thử của repo.

---

## `v4.5.0-beta` — Viết để người đọc hiểu, không chỉ để đọc được

Mục tiêu mới: viết như một chuyên gia hiểu rõ vấn đề đang giải thích cho đồng nghiệp. Bản này không thêm quy trình mới; các ý được lồng vào những chỗ đã có trong `SKILL.md`.

- **Mục tiêu ở đầu file** chuyển thành 4 tiêu chí đầu ra: hiểu đúng ngay và giải thích lại được; mỗi quy tắc đọc ở một chỗ là hiểu; dev và QC không phải đoán; tự nhiên, không phô diễn.
- **Nội dung phức tạp:** nói cơ chế bằng lời thường trước, rồi mới đến thuật ngữ, công thức, tham số. Giải thích cơ chế theo định nghĩa được phép; lý do nghiệp vụ chỉ nêu khi nguồn có.
- **Thuật ngữ kỹ thuật** chưa có tên tiếng Việt quen dùng thì giữ tên gốc và giải thích, không tự đặt tên mới.
- **Gom một quy tắc về một chỗ:** điều kiện, ngoại lệ và tham số không rải ra nhiều câu.
- Không in tên hay phiên bản skill vào câu trả lời.
- Bước kiểm tra cuối hỏi: người đọc mới có giải thích lại được bằng lời của mình không.
- Thêm ví dụ về exponential moving average vào bảng ví dụ. Ví dụ được chọn khác lĩnh vực với tài liệu dùng để kiểm thử.
- `SKILL.md`: 138 → 145 dòng.
- **Chưa kết luận chất lượng:** cần so sánh với v4.4 trên nội dung BRD thực tế.

---

## `v4.4.0-beta` — Tránh cách viết máy móc

- **Thêm bước 4 "Tránh cách viết máy móc" vào mục 4 của `SKILL.md`:** hạn chế dấu gạch ngang dài để chèn ý, các công thức như "không chỉ… mà còn…", định dạng không cần thiết, chia ý cân đối một cách gượng ép, và câu khen hoặc kết luận kiểu khẩu hiệu. Đây là thói quen cần hạn chế, không phải danh sách cấm.
- Bước "Kiểm tra lại trước khi gửi" chuyển thành bước 5.
- Bỏ dấu gạch ngang dài trong một ví dụ ở mục 5 để ví dụ khớp với quy tắc mới.
- **Chưa đánh giá lại** với dữ liệu thật.

---

## `v4.3.0-beta` — Viết lại `SKILL.md` bằng chính văn phong skill hướng tới

Bản này không thêm hay bỏ quy tắc nào của `v4.2.0-beta`. Thay đổi nằm ở cách diễn đạt, vì mô hình thường bắt chước giọng văn của chính lời hướng dẫn.

- **Viết lại `SKILL.md` cho dễ đọc:** câu ngắn, rõ ai làm gì, bỏ cụm danh từ chồng lớp. Các thuật ngữ như Progressive Disclosure, register, Đề–Thuyết, Tác thể, BLUF được thay bằng lời giải thích tiếng Việt.
- **Thêm mục "Hai quy tắc quan trọng nhất":** không tự điền chỗ nguồn bỏ trống, và không đổi nghĩa khi đổi câu chữ. Mỗi quy tắc kèm lý do. Danh sách những thứ phải giữ nguyên được gom về một chỗ.
- **Giảm nhấn mạnh:** số cụm in đậm trong `SKILL.md` giảm từ 42 xuống 14; bỏ các từ "tuyệt đối", "100%" trong `SKILL.md` và `references/`, chỉ giữ mức nhấn cho hai quy tắc chính.
- **Đưa ví dụ vào file chính:** bảng sửa câu chuyển từ `vietnamese-clarity-and-style.md` sang mục 5 của `SKILL.md`, kèm ví dụ sai về tự điền chỗ trống. Như vậy ví dụ có tác dụng cả khi AI không mở file tham chiếu.
- **Gom 5 loại việc thành một bảng:** gồm trò chuyện, văn bản gửi người đọc cuối, đặc tả, rà soát và giải thích.
- **Sửa phần mô tả (description):** đưa "Vietnamese" lên đầu để skill bật chính xác hơn.
- **Chưa đánh giá lại:** bản này chưa chạy lại 7 ca `native-validation-dataset.jsonl` của `v4.2`. Cần chạy lại để xác nhận không có lỗi hồi quy trước khi phát hành.

---

## `v4.2.0-beta` — Communication-First Refinement on `v4.1` Core

Bản phát hành tích hợp có chọn lọc các cải tiến từ hai vòng nghiên cứu đã lưu trữ — **Semantic Reconstruction** (tag [`archive/experiment-semantic-reconstruction`](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/tree/archive/experiment-semantic-reconstruction), [`275ce12b`](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/commit/275ce12b03ca40299a65eb13166407dd893dd96c)) và **V5 Communication-First** (tag [`archive/experiment-v5-communication-first`](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/tree/archive/experiment-v5-communication-first), [`3f1c3d5c`](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/commit/3f1c3d5c95f6290bc4c9fdb47450db1825589389)) — trực tiếp trên nền `SKILL.md` v4.1 (không dùng nguyên mẫu tối giản V5-A/V5-B làm bản phát hành chính thức nhằm giữ trọn chiều sâu và độ linh hoạt ngữ cảnh của v4.1; `validate_datasets.py --check-skill` PASS, `91` dòng / `12.900` bytes):

- **Tích hợp Semantic Reconstruction vào quy trình lõi (`SKILL.md` Mục 2.1, Mục 4.1 & 4.3):** Yêu cầu hiểu trọn vẹn thông điệp và tái tổ chức theo nhu cầu tiếp nhận của người đọc thay vì sửa từng câu trên khung văn bản gốc. *Tín hiệu thực tế:* Trong Human Evaluation vòng SR (`SR-03, SR-04, SR-07`), `Group C` (v4.1 + SR) được ưu tiên ở cả `3/3` ca so với `Group B` dài dòng ([human-evaluation-log.md](./evaluation/v4.2-rc/human-evaluation-log.md)).
- **Tách rạch ròi 5 chế độ tác vụ & cách xử lý nguồn thiếu dữ kiện (`SKILL.md` Mục 1 & Mục 2.2):** Phân biệt *Hội thoại tự nhiên*, *Viết thành phẩm cho người đọc cuối*, *Đặc tả để triển khai*, *Review & phân tích* và *Giải thích kiến thức/kỹ thuật*. Chặn thói quen tự động gắn khối `"Điểm bản gốc chưa nêu cụ thể"` vào thông báo/email/SOP cho người đọc cuối (từng xảy ra ở `Group B` trên `SR-01`, `SR-02`, `SR-03`, `SR-07`), nhưng giữ chặt câu hỏi `[Chưa chốt]` ở đặc tả triển khai (`SR-05`, `V5-05`) và không che giấu lỗ hổng gây rủi ro vận hành.
- **Trình tự truyền đạt linh hoạt không ép ngắn (`SKILL.md` Mục 1 & Mục 4.2):** Bỏ một khuôn sắp xếp cứng duy nhất; cho phép mở bằng quyết định/tác động (email/quyết định), bằng vấn đề thực tế (giải thích lý do cần cơ chế), bằng phân biệt bản chất trước tình huống (so sánh cơ chế), hoặc bối cảnh–điều kiện–trình tự (hướng dẫn vận hành). *Tín hiệu thực tế:* Trong Human Evaluation vòng V5 (`V5-01..V5-06`), `v4.1` (kích hoạt native dưới nhãn `Group A`) được ưu tiên ở `V5-01`, `V5-03`, `V5-04`, ngang bằng ở `V5-05`, trong khi `Group C` thắng ở `V5-02`, `V5-06` — cho thấy nền v4.1 vẫn có lợi thế về độ dày thông tin và trình tự giải thích.
- **Khóa chặt bảo toàn ngữ nghĩa & phân biệt thuật ngữ thật vs từ hành chính (`SKILL.md` Mục 2.3–2.4 & Mục 4.4):** Bổ sung kiểm tra tường minh `có thể` vs `sẽ` (từ lỗi `SR-01 B_prior`), `phải` vs `nên`, chống thu hẹp/mở rộng phạm vi ngoài nguồn (từ các lỗi `Minor` ở `SR-07 C`, `V5-03 C`, `V5-06 C`), cấm trình bày định danh/trạng thái/kiến trúc tự đề xuất như thiết kế đã chốt, và phân biệt thuật ngữ nghiệp vụ chính xác (như `"đối soát"` trong tài chính) với chữ hành chính sáo rỗng.
- **Giữ hệ thống `references/` & chỉnh sửa xung đột tối thiểu (`vietnamese-clarity-and-style.md`):** Chỉ hiệu đính quy tắc Trường hợp B cho thành phẩm cuối và bổ sung ví dụ tái cấu trúc theo nghĩa ở mục Light Edit; giữ nguyên `business-specs.md`, `technical-specs.md` và `information-architecture.md`.
- **Native Activation Validation & Đính chính Telemetry (`evaluation/v4.2-rc/`):** Smoke Test trên Antigravity xác nhận override project-local `.agents/skills/` nạp đúng `SKILL.md` v4.2 (`Smoke 1 & 2 PASS`, không kích hoạt nhầm với `pytest`). Đối chứng tập trung `7` ca (`NV-01..NV-06` + `NV-07-REG`): `v4.2` đạt `7/7` `Gate 0 PASS` (`0` Critical/Major, `1` Minor ở ca mới `NV-06`), khắc phục 3 lỗi hồi quy cũ và lỗi `2 missing_must_preserve` của `v4.1` ở `NV-04`. Đồng thời đính chính log cũ: trong vòng SR, `Group A` đã tự đọc `v4.1` (`10/10`) và `B/C` đọc `references/` (`9/10`); chưa tách được baseline 0-skill thuần khi còn cài global `v4.1` ([native-validation-report.md](./evaluation/v4.2-rc/native-validation-report.md), [prior-experiments-errata.md](./evaluation/v4.2-rc/prior-experiments-errata.md)).

---

## `v4.1` — Targeted Stabilization Patch (Nhánh `round-2/v4-stabilization`, từ `cf5f4e9`)

Bản vá tập trung giải quyết 6 nhóm lỗi/bất nhất phát hiện sau Round 2 trước khi đưa Skill vào thử nghiệm sử dụng thực tế, giữ nguyên kiến trúc lõi v4 (`validate_datasets.py --check-skill` PASS, `82` dòng / `8.904 bytes`):

- **Audit toàn bộ ví dụ trong Skill & `references/`:** Sửa 4 dòng ví dụ trước/sau trong bảng của `vietnamese-clarity-and-style.md` (đặc biệt sửa `"Các webhook sẽ tạm hoãn"` từ câu viết lại tự bịa *"trong lúc bảo trì và gửi lại sau khi hoàn tất"* sang diễn đạt giữ nguyên độ bất định cần xác nhận); gỡ các nhãn đánh dấu nội bộ (`FIX-*`, `HF-3`, `R-04`).
- **Final Semantic & Consistency Check:** Thêm bước rà soát 6 điểm ở cuối `SKILL.md` Mục 4 cho tác vụ chuyên môn phức tạp / tài liệu nhiều phần (chủ đích **bỏ qua** cho hội thoại thường).
- **Preserve Confirmation Status Across Documents (`H2-19`):** Bổ sung ràng buộc đồng bộ trạng thái *"chưa chốt / trung tính"* giữa văn xuôi, Business Rule, AC, bảng trách nhiệm, sơ đồ Sequence/Flowchart, API contract, chuyển trạng thái và Open Questions trong `SKILL.md`, `business-specs.md`, `technical-specs.md`.
- **Scope & Proportion (`H2-12`):** Tách 3 mức khi nguồn thiếu dữ kiện (*ảnh hưởng trực tiếp mục đích* vs *cần chốt trước triển khai* vs *mở rộng tùy chọn*); chống lặp nội dung giữa phân tích–bảng–ví dụ–kết luận; không tối ưu số từ cứng.
- **Technical Claim Verification (`H2-06`):** Thu gọn hướng dẫn Git/RabbitMQ chi tiết thành quy tắc kiểm chứng khẳng định có rủi ro dữ liệu/vận hành (ưu tiên kiểm tra mã nguồn/tài liệu hãng/công cụ nếu có; tách dữ kiện đã kiểm chứng vs giả định; không khẳng định chắc chắn quá mức khi chưa xác minh), tránh biến Writing Skill thành kho kiến thức công nghệ.
- **Evaluation Correction & Kiểm thử Hồi quy Tập trung (`n = 9`):** Ban hành [standalone-hf-protocol.md](./evaluation/standalone-hf-protocol.md) (Gate 0 độc lập 1 output/lượt + phân loại HF 3 mức *Judge-Detected / Verified / Judge-Disagreed*); tách rạch ròi bảng so sánh tập `n = 12` trùng khớp khỏi `n = 24`; ghi rõ token là ước lượng heuristic; kiểm thử hồi quy tập trung trên 9 ca đã biết cho `0/9` HF (cả Standalone lẫn Blind A/B `v4.1 vs v4`, thắng `4` vs `3`, `2` bất nhất, khắc phục toàn bộ `H2-06, H2-12, H2-19`). Xem [v4.1-stabilization-report.md](./evaluation/v4.1-stabilization-report.md).

---

## `v4.0` — Round 2 Stabilization & Multi-Arm Validation (Nhánh `round-2/v4-stabilization`)

**Cơ sở đối chiếu:** Tách nhánh từ bản đóng băng v3 tại commit [`cd5bba945886222d0ebd236b3c1ba92a60dd3155`](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/commit/cd5bba945886222d0ebd236b3c1ba92a60dd3155) trên `main`.

### Thay đổi chính trên Skill (`FIX-01..FIX-05`)
- **Bảo toàn chiều sâu kỹ thuật (`FIX-02`):** Phân tách rõ 4 lớp nội dung trong `SKILL.md` (dư thừa hình thức vs giải thích cần thiết vs chi tiết kỹ thuật cốt lõi vs chi tiết bổ trợ); bắt buộc giữ đủ chiều sâu trên **từng trục** khi câu hỏi kỹ thuật yêu cầu đa khía cạnh và không gộp/lược bỏ cơ chế làm sai bản chất lưu trữ hay thứ tự xử lý.
- **Tách Trường hợp A vs Trường hợp B chống *False Clarity* (`FIX-03`):** Bổ sung quy tắc tường minh phân biệt nguồn đủ ý nhưng viết rối (**Trường hợp A**) với nguồn thiếu tác thể/điều kiện/giao thức hoặc tự mâu thuẫn (**Trường hợp B** — cấm tự điền để viết cho trôi; phải chỉ rõ điểm thiếu bằng câu hỏi mở hoặc tách giả định kèm cảnh báo). Cập nhật đồng bộ vào `vietnamese-clarity-and-style.md` và `business-specs.md`.
- **Hội thoại tự nhiên & quyền ưu tiên ràng buộc người dùng (`FIX-04`):** Gỡ giới hạn cứng *"2–6 câu / tối đa 3 gạch đầu dòng"* ở chế độ Nhẹ; hỗ trợ hội thoại nhiều lượt sâu, sắc thái hài hước/cảm xúc tự nhiên và tuân thủ ưu tiên chỉ dẫn văn phong của người dùng.
- **Progressive Disclosure linh hoạt & độc lập runtime (`FIX-05`):** Mở rộng từ đọc cứng đúng 1 file sang cơ chế linh hoạt **`0 → 1 → tối đa 2 file`** trong `references/` cho tài liệu lai (PRD kèm API, IDD kèm BR/AC); gỡ tên tool `read_file` đặc thù runtime khỏi `SKILL.md` (giảm từ `90` dòng / `10.069 bytes` xuống **`78` dòng / `9.132 bytes`**) và thêm hướng dẫn fallback khi host không có tool đọc file.

### Thay đổi về Kiểm toán, Nghiên cứu & Kiểm thử (`FIX-01, FIX-06..FIX-10`)
- **Kiểm toán & Đính chính Báo cáo v3 (`FIX-01`, `FIX-08`):** Thêm mục *Round 2 Errata* ở đầu [evaluation-report.md](./evaluation/evaluation-report.md) đính chính `TEST-21` (`A, A`), tỷ lệ 48 lượt (`A=23, B=25`), trung bình tỷ số cặp (`0,780`) vs tỷ số trung bình (`0,722`), và bỏ nhận định tuyệt đối. Giữ nguyên vẹn toàn bộ file lịch sử v3.
- **Rubric v2 & Re-audit v3 (`FIX-01`):** Ban hành [rubric-v2.md](./evaluation/rubric-v2.md) và [judge-instructions-v2.md](./evaluation/judge-instructions-v2.md), hiệu chuẩn trước trên 6 ca [judge-calibration.jsonl](./evaluation/judge-calibration.jsonl) (đạt `6/6` winner, `5/6` khớp HF chính xác), và tái chấm 24 cặp v3 lịch sử (`v3` thắng `18/24`, `Baseline` thắng `2/24`, `4` bất nhất; `v3 HF = 2/24` tại `TEST-02` & `TEST-05`, `Baseline HF = 8/24`).
- **Bộ dữ liệu chống leakage & Thực nghiệm 4 nhóm (`FIX-06`, `FIX-09`, Section 14):** Hạ cấp 24 ca v3 cũ thành Regression Suite (`v4` đạt `0/24 HF`, thắng `9` vs `8` ở cặp `v4 vs v3`, `7` bất nhất); tạo 24 ca mới [held-out-v2.jsonl](./evaluation/held-out-v2.jsonl) (gồm cả 4 ca tài liệu dài mô phỏng `simulated_real_world = true`); đối chứng 4 nhóm A (Neutral), B (Simple Prompt), C0 (`SKILL.md`-only Ablation), C (Full Skill v4).
- **Nghiên cứu đối chứng 8 repo (`FIX-07`):** Hoàn thành phân tích primary-source 8 GitHub repo công khai tại [competitive-research-report.md](./research/competitive-research-report.md).
- **Chi phí Runtime & Trigger Eval (`FIX-10`):** Đo kích thước, prompt overhead, phân bố đọc `references/` (`0/1/2` file), độ trễ từng arm và kiểm thử kích hoạt 16 truy vấn [trigger-eval.jsonl](./evaluation/trigger-eval.jsonl) (`16/16`, `F1 = 1,00`).

---

## `v3.0` — Round 1 Held-Out Frozen Baseline (`cd5bba945886222d0ebd236b3c1ba92a60dd3155`)
- Tách bạch 2 nhánh điều kiện hiển thị văn xuôi vs danh sách có cấu trúc sau bẫy `DEV-16`.
- Đóng băng `SKILL.md` 90 dòng (~1.509 từ / `10.069 bytes`) + 4 file trong `references/`.
- Kiểm thử 24 ca `held-out-test.jsonl` (8 ngữ cảnh, `flash` gen / `pro` judge, Rubric v1): `20` thắng đồng thuận, `1` thua (`TEST-05`), `3` bất nhất; tái kiểm định lại dưới Rubric v2 ở Round 2 xác định 2 ca `HF-6` ẩn (`TEST-02`, `TEST-05`).

## `v2.0` — Dev Iteration 2
- Điều chỉnh ranh giới chế độ Nhẹ và quy tắc định dạng bảng/đoạn sau phản hồi trên 16 ca `development.jsonl` (`DEV-16` mail bảo trì B2B).

## `v1.0` — Initial Research-Grounded Prototype
- Xây dựng từ báo cáo nghiên cứu Việt ngữ học + Thiết kế thông tin ([research-report.md](./research/research-report.md)) và [error-taxonomy.md](./research/error-taxonomy.md) với quy trình 3 chế độ (Nhẹ / Trung bình / Chặt) và bất biến chống bịa chi tiết (`HF-3`).
