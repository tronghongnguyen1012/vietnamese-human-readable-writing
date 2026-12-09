<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="ViWrite — AI viết. Con người hiểu." width="840">
  </picture>
</p>

<p align="center">
  <a href="./CHANGELOG.md"><img src="https://img.shields.io/badge/main-v4.5.0--beta-0F766E?style=flat-square" alt="Main branch v4.5.0-beta"></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/spec-agentskills.io-1E293B?style=flat-square" alt="Agent Skills Spec"></a>
  <a href="https://skills.sh"><img src="https://img.shields.io/badge/CLI-skills.sh-0D9488?style=flat-square" alt="skills.sh"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-0F766E?style=flat-square" alt="MIT License"></a>
</p>

<p align="center">
  <strong>Tiếng Việt</strong> · <a href="./README.en.md">English</a> · <a href="./INSTALL.md">Cài đặt chi tiết</a> · <a href="./examples/README.md">Ví dụ thực tế</a> · <a href="./docs/compatibility-and-smoke-test.md">Kiểm thử &amp; Tương thích</a>
</p>

**ViWrite** là một Agent Skill giúp AI viết tiếng Việt tự nhiên, rõ nghĩa và đúng chuyên môn. Skill hướng AI đến cách giải thích của một người hiểu rõ vấn đề: biết người đọc cần gì, trình bày theo thứ tự dễ hiểu và giữ nguyên những dữ kiện quan trọng.

Dùng với Antigravity, Claude Code, Codex hoặc Cursor. Mã nguồn mở, miễn phí theo giấy phép MIT.

## Cài đặt nhanh

Cần Node.js (xem yêu cầu phiên bản trong [INSTALL.md](./INSTALL.md)). Chạy lệnh sau và chọn agent bạn đang dùng:

```bash
npx skills add tronghongnguyen1012/vietnamese-human-readable-writing
```

Nếu dùng Windows PowerShell và gặp lỗi chặn `npx.ps1`, hoặc chưa bật Developer Mode:

```powershell
npx.cmd --yes skills add tronghongnguyen1012/vietnamese-human-readable-writing --copy
```

Thêm `-g` để cài cho mọi dự án thay vì chỉ dự án hiện tại. Sau khi cài, mở phiên làm việc mới và thử hỏi bằng tiếng Việt:

> Giải thích transaction outbox hoạt động như thế nào, vì sao cần nó và cho một ví dụ thực tế.

Skill được thiết kế để agent tự nhận diện các yêu cầu viết tiếng Việt; bạn cũng có thể yêu cầu dùng `vietnamese-human-readable-writing` nếu agent hỗ trợ gọi skill trực tiếp. Không cần chạy một dịch vụ riêng.

**Lưu ý:** Đã kiểm thử Skills CLI trên Windows ở các phiên bản trước. Khả năng tự nạp skill đã được xác minh trên Antigravity v4.2 của skill; chưa kiểm thử live trên Claude Code, Codex, Cursor hoặc binary `agy` độc lập. Các gói native plugin vẫn ở mức thử nghiệm. Xem [cách cài, cập nhật, gỡ bỏ và ghim phiên bản](./INSTALL.md).

## ViWrite giải quyết vấn đề gì?

Có những đoạn AI viết mà bạn hiểu từng thuật ngữ nhưng vẫn phải đọc lại vài lần mới nắm được ý. Một số câu nghe trôi chảy nhưng lại làm sai điều kiện nghiệp vụ hoặc tự thêm dữ kiện chưa được xác nhận.

ViWrite hướng AI đến cách viết rõ ràng hơn mà không làm mất chiều sâu chuyên môn.

### Ví dụ trước và sau

Các ví dụ ngắn dưới đây minh họa nguyên tắc của skill, không phải kết quả benchmark v4.5.

**Viết tự nhiên hơn**

| Trước | Sau |
|---|---|
| Hệ thống tiến hành việc thực hiện gửi thông báo đến người dùng sau khi có sự hoàn tất của giao dịch. | Hệ thống gửi thông báo cho người dùng sau khi giao dịch hoàn tất. |

**Giữ đúng quy tắc nghiệp vụ**

| Nguồn | Cách viết rõ hơn |
|---|---|
| Hỗ trợ phân bổ giá trị thanh toán bằng tối đa 3 phương thức cho một đơn hàng đơn lẻ, trừ đơn dưới mức sàn. | Cho phép thanh toán một đơn hàng bằng tối đa 3 phương thức; không áp dụng cho đơn dưới mức sàn. |

**Không tự điền dữ kiện còn thiếu**

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/before-after-dark.svg">
    <img src="assets/before-after.svg" alt="Ví dụ kiểm thử H2-10: xử lý nguồn còn thiếu dữ kiện" width="840">
  </picture>
</p>

Hình trên là ca kiểm thử H2-10 từ các phiên bản trước. Xem [các ví dụ đầy đủ và đầu ra thực tế đã lưu](./examples/README.md).

## Khi nào nên dùng?

| Công việc | Skill hướng AI đến |
|---|---|
| Trò chuyện, hỏi đáp | Trả lời theo mạch hội thoại, không biến câu hỏi đơn giản thành báo cáo. |
| Email, Slack, Teams, thông báo | Nêu rõ kết quả, ảnh hưởng và việc người nhận cần làm. |
| Giải thích kiến thức, kỹ thuật | Giải thích cơ chế theo trình độ người đọc, giữ đủ chi tiết cần thiết. |
| PRD, BRD, User Story, AC, Business Rule | Viết rõ điều kiện, ngoại lệ và những điểm cần chốt trước khi triển khai. |
| IDD, SAD, API Spec, RFC, Runbook | Giữ chính xác thuật ngữ, tham số và sự nhất quán giữa văn bản, bảng, sơ đồ. |
| Review, phân tích sự cố | Phân biệt điều đã kiểm chứng, giả thuyết và thông tin còn thiếu. |

Không cần dùng cho tác vụ chỉ viết code, giải toán thuần túy hoặc không có đầu ra tiếng Việt.

## Skill hoạt động như thế nào?

ViWrite không đặt mục tiêu ép mọi câu trả lời ngắn đi hay đánh lừa công cụ phát hiện AI. Mục tiêu là giúp người đọc hiểu đúng vấn đề và biết cách sử dụng thông tin.

- Hiểu nội dung và người đọc trước khi viết; sắp xếp lại ý nếu cần, thay vì chỉ sửa từng câu.
- Giữ nguyên ý nghĩa, kể cả sự khác biệt giữa `>` và `>=`, “có thể” và “sẽ”, “nên” và “phải”.
- Không tự thêm dữ kiện. Với đặc tả, tách rõ những điểm còn thiếu hoặc mâu thuẫn; với văn bản gửi người đọc cuối, xử lý phù hợp ngữ cảnh.
- Giải thích đủ cơ chế chuyên môn bằng cách diễn đạt dễ hiểu, giữ đúng thuật ngữ và gom các điều kiện của một quy tắc về cùng một chỗ.
- Hạn chế văn phong máy móc, sáo ngữ, định dạng dày đặc và những kết luận không mang thêm thông tin.

Bạn có thể đọc toàn bộ hướng dẫn trong [SKILL.md](./skills/vietnamese-human-readable-writing/SKILL.md) và [tài liệu tham chiếu](./skills/vietnamese-human-readable-writing/references/). Agent chỉ cần mở tài liệu chuyên sâu khi loại công việc yêu cầu.

## Kết quả kiểm thử

Các số liệu dưới đây thuộc những phiên bản đã được đánh giá, không phải benchmark của v4.5.

| Phiên bản | Kết quả |
|---|---|
| v4 | Thắng AI mặc định 20/24 ca (83,3%) trong chấm mù tự động; 0/24 so với 8/24 lỗi nghiêm trọng. |
| v4.1 | 0/9 lỗi nghiêm trọng trên bộ hồi quy tập trung. |
| v4.2 | 7/7 ca đạt Gate 0 (không có lỗi Critical/Major), trên Gemini 4 Neon; đã kiểm tra nạp skill native ở Antigravity workspace. |

Các vòng đánh giá có cỡ mẫu nhỏ, chủ yếu dùng model chấm và subagent. Thử nghiệm native v4.2 chưa tách được baseline 0-skill hoàn toàn do còn cài skill global v4.1. Chưa đo tốc độ đọc hiểu trên nhóm người đọc Việt Nam độc lập, và chưa đánh giá lại đầy đủ chất lượng v4.3–v4.5. Kết quả trên không bảo đảm mọi model hay mọi văn bản đều cải thiện.

Đọc [báo cáo native v4.2](./evaluation/v4.2-rc/native-validation-report.md), [đánh giá v4.1](./evaluation/v4.1-stabilization-report.md), [bộ dữ liệu và kết quả](./evaluation/) hoặc [ma trận tương thích](./docs/compatibility-and-smoke-test.md).

## Tài liệu và đóng góp

| Tài liệu | Nội dung |
|---|---|
| [INSTALL.md](./INSTALL.md) | Cài đặt, cập nhật, gỡ bỏ và cài theo từng agent. |
| [Examples](./examples/README.md) | Ví dụ đầu vào và đầu ra thực tế. |
| [CHANGELOG.md](./CHANGELOG.md) | Lịch sử phiên bản, thay đổi và trạng thái kiểm thử. |
| [Evaluation](./evaluation/) | Bộ kiểm thử, kết quả thô và báo cáo. |
| [Research](./research/research-report.md) · [Design decisions](./docs/DESIGN_DECISIONS.md) | Cơ sở nghiên cứu và quyết định thiết kế. |

Nếu gặp câu trả lời khó hiểu, sai nghĩa hoặc thiếu dữ kiện sau khi dùng ViWrite, hãy mở [GitHub Issue](https://github.com/tronghongnguyen1012/vietnamese-human-readable-writing/issues). Nếu có thể, gửi kèm câu hỏi gốc, đầu ra, model/agent và phiên bản skill; nhớ loại bỏ thông tin riêng tư hoặc dữ liệu nội bộ.

ViWrite được phân phối theo [MIT License](./LICENSE).
