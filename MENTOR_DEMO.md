# Kịch bản 5–7 phút: NLWeb giúp ích gì cho doanh nghiệp?

Bối cảnh: khách hàng chưa biết tên sản phẩm FPT IS, chỉ biết bài toán nghiệp vụ. Website có nhiều danh mục nên người dùng thường phải tìm kiếm từ khóa, đọc nhiều trang rồi tự tìm kênh liên hệ. NLWeb bổ sung lớp tương tác ngôn ngữ tự nhiên dựa trên dữ liệu website.

| Bước | Câu truy vấn | Trình bày kết quả |
|---|---|---|
| 1 | FPT IS có những giải pháp nào? | Hiển thị nhóm giải pháp tiêu biểu; có mục và link nguồn |
| 2 | Tôi muốn giảm thời gian xử lý hóa đơn đầu vào | Tìm FDA (xử lý hóa đơn mua hàng), akaBot, các mục liên quan thông qua nhu cầu, không cần biết tên sản phẩm |
| 3 | Mở kết quả đầu tiên | Điều hướng URL nội bộ của kết quả đã chọn, chat không mất ngữ cảnh |
| 4 | Mở biểu mẫu tư vấn giải pháp | Mở form mô phỏng; chọn sẵn giải pháp liên quan, không nhập thông tin cá nhân; tạo mã DEMO |
| 5 | So sánh FPT.eInvoice và FPT Digital Accounting | Hai sản phẩm cạnh nhau: phát hành hóa đơn điện tử so với xử lý hóa đơn đầu vào |
| 6 | Cho tôi xem câu chuyện thành công của Bibica | Mở case study SAP S/4HANA Private Cloud và link bài gốc |
| 7 | Nhân viên FPT IS được nghỉ phép bao nhiêu ngày? | Không có nguồn chính sách nội bộ; từ chối suy diễn hoặc mở form bán hàng |
| 8 | Mở Trace & JSON | Giải thích query, BM25, ID, Schema.org, source và action đã validate. Nếu cấu hình key, tìm kiếm tự nhiên có thể hiện engine=fpt-llm |

## 3 giá trị doanh nghiệp cần đánh giá

- **Khám phá sản phẩm dễ hơn:** khách hàng đặt câu hỏi theo vấn đề, thay vì cần nhớ tên sản phẩm hoặc đường dẫn.
- **Kết nối nội dung và hành động:** mở chi tiết, đối chiếu và chuyển sang bước tiếp theo trong một không gian hội thoại. Có thể đo tỷ lệ mở đúng trang, số bước từ câu hỏi đến trang và tỷ lệ hoàn thành tác vụ thử nghiệm.
- **Dữ liệu có cấu trúc cho agent:** Schema.org và MCP tool `ask` tạo thêm cách để client bên ngoài truy vấn catalog, không phụ thuộc vào một hộp chat giao diện.

Không tuyên bố tỷ lệ chuyển đổi, ROI, tốc độ thực tế của FPT nếu chưa đo được. Demo cho thấy khả năng, chưa chứng minh hiệu quả kinh doanh.

## Chỉ ra khác biệt với chatbot RAG thông thường

RAG và LLM có thể là phần bên trong NLWeb; điểm demo muốn làm rõ là API truy vấn web và kết quả có cấu trúc gồm entity, nguồn, URL, khả năng dùng được từ MCP client. Điều hướng/form là tính năng ứng dụng của demo, không phải điều kiện duy nhất định nghĩa NLWeb. Chatbot bình thường cũng có thể triển khai các tính năng đó.

## Hạn chế

Catalog là snapshot nhỏ của nội dung công khai được diễn giải lại, không phải website chính thức hay crawl toàn site. Form không tạo lead thật. Không có API key mặc định nên offline sử dụng local retrieval/routing; model chỉ chạy khi có cấu hình hợp lệ. NLWeb protocol chỉ hỗ trợ một phần; MCP được triển khai qua SDK.
