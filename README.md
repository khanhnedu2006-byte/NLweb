# Nexora NLWeb Demo

Bản demo tra cứu danh mục FPT IS bằng ngôn ngữ tự nhiên. Catalog có 25 mục gồm 22 bản tóm tắt có nguồn công khai và 3 biểu mẫu mô phỏng. Biểu mẫu chỉ trả về mã phiếu demo trong phản hồi.

## Chạy local

Dùng Node.js 22 hoặc 24 và npm.

    npm install
    npm run dev

Mở [giao diện NLWeb](http://localhost:3000/nlweb). Next.js tự nạp cấu hình từ file .env hoặc .env.local. Dùng .env.example để xem tên biến. Dự án dùng BM25 và quy tắc điều hướng khi thiếu key hoặc khi FPT Cloud lỗi. Khi gọi FPT Cloud thành công, tab **Trace & JSON** hiển thị `engine: "fpt-llm"`.

    npm test
    npm run build
    npm start

Bộ test kiểm tra hợp đồng HTTP, luồng truy vấn, biểu mẫu, FPT Cloud giả lập và MCP. Xem [kịch bản mentor](MENTOR_DEMO.md) để thử trên trình duyệt.

## Kiến trúc

Next.js App Router tiếp nhận request HTTP. Backend Node.js đọc catalog, xếp hạng BM25, áp dụng quy tắc điều hướng và tùy chọn gọi FPT Cloud. Next.js phục vụ giao diện HTML hiện tại và tài nguyên trong thư mục public/assets. Giao diện web và MCP gọi cùng backend.

| Endpoint | Công dụng |
|---|---|
| GET /nlweb và /demo | Giao diện và kịch bản demo |
| GET /api/health | Trạng thái, cờ có key và số bản ghi |
| GET /api/catalog | Catalog công khai và Schema.org |
| GET /ask?query=ERP&mode=list | Tìm kiếm qua query string |
| POST /ask hoặc /api/ask | Tìm kiếm hội thoại. Nhận query là chuỗi hoặc object với query.text |
| POST /mcp | MCP Streamable HTTP stateless, tool ask |
| POST /api/demo-request | Tạo mã phiếu mô phỏng |
| GET /docs | Hướng dẫn gọi API |

Ví dụ request NLWeb v0.55 trả JSON một lần

    {"query":{"text":"ERP"},"prefer":{"mode":"list","streaming":false}}

## Deploy lên Vercel

1. Đẩy commit lên nhánh Production đã kết nối với project. Root Directory là thư mục chứa package.json và vercel.json.
2. Trong cấu hình Build của project hiện có, chọn **Next.js** và dùng command mặc định. Nếu trước đó đặt override dành cho FastAPI/Python, bỏ override đó. File vercel.json đã khai báo nextjs.
3. Giữ biến Production FPT_API_KEY, FPT_BASE_URL và FPT_MODEL nếu dùng FPT Cloud. Nếu bật DEMO_ACCESS_TOKEN, mentor cần mã này để chat. Để biến này trống để dùng demo mà không nhập mã. File .env và .env.local được loại khỏi Git.
4. Khi bản Production báo Ready, kiểm tra /api/health, sau đó mở /nlweb trên production domain và thử điều hướng từ một kết quả. Thử truy cập từ một mạng khác nếu trình duyệt báo lỗi kết nối trước khi nhận phản hồi HTTP.
