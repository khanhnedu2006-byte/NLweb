# NLWeb Enterprise Demo — FPT IS knowledge explorer (v2)

**Nexora NLWeb Lab** là proof of concept độc lập cho bài trình bày mentor; không phải website, chatbot hoặc cổng giao dịch chính thức của FPT IS/FPT Software. Tổ chức giao diện hai vùng: hội thoại bên trái, nội dung web động bên phải, theo mô hình tương tác của trang NLWeb tham khảo. Thiết kế thương hiệu riêng, không sao chép giao diện/thương hiệu.

## 1. Chạy local trên Windows

Giải nén ZIP vào thư mục riêng hoặc sao lưu source cũ trước khi thay thế. Không ghi đè API key đang có trong `.env`.

```powershell
cd "D:\VSCode file\FPT IS\NLWeb_Enterprise_Demo_FPT_Cloud"
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app:app --reload --port 8000
```

Mở **http://127.0.0.1:8000/nlweb**. Nếu giải nén thành folder mới, cd vào đúng folder đó (nơi có app.py và requirements.txt). Có thể dùng Python 3.11–3.13. Không cần Node.js hay build frontend.

### AI từ FPT Cloud

File `.env` đã có cấu hình mẫu; điền API key do bạn được cấp:

```dotenv
FPT_API_KEY=
FPT_BASE_URL=https://mkp-api.fptcloud.com
FPT_MODEL=gemma-4-31B-it
DEMO_ACCESS_TOKEN=
```

Backend gọi Chat Completions tương thích OpenAI ở `FPT_BASE_URL/chat/completions` và thử `/v1/chat/completions` nếu endpoint đầu báo 404/405. Nếu tenant của bạn có endpoint khác, cấu hình URL theo tài liệu/cổng FPT Cloud của tài khoản. Tên model được giữ đúng theo yêu cầu. Không đưa API key vào JS, git, hình chụp hay chat. Khởi động lại server sau khi sửa env.

- Không có key: hệ thống chạy BM25 + điều hướng theo quy tắc; không giả lập rằng đã gọi LLM.
- Có key: câu hỏi tìm kiếm/gợi ý dùng FPT Cloud LLM chọn ID và tổng hợp theo catalog; điều hướng rõ ràng, câu hỏi nội bộ và một số kịch bản đối chiếu chạy local.
- Lỗi API: hiện cảnh báo và fallback local. Kiểm tra /api/health để biết key đã được cấu hình; "configured" không có nghĩa xác thực thành công. Chạy câu hỏi tự nhiên, kiểm tra Trace & JSON/engine=fpt-llm để xác nhận đã gọi thành công.
- Chưa kiểm chứng cuộc gọi thực đến FPT API vì không có key hợp lệ trong gói demo.

## 2. Demo cho mentor

Mở `/demo` trong website, dùng các nút chạy kịch bản. Hội thoại vẫn giữ ngữ cảnh khi vùng phải đổi trang. Xem thêm [MENTOR_DEMO.md](MENTOR_DEMO.md).

Catalog **25 bản ghi**, gồm **22 mục tóm tắt từ nguồn công khai FPT IS** và **3 biểu mẫu mô phỏng**. Mỗi mục công khai có URL gốc và schema.org; chưa phải crawl toàn bộ website hay dữ liệu cập nhật tự động. Mở `backend/catalog.json` để bổ sung dữ liệu đã xác minh theo cùng format. Không sử dụng thông tin nội bộ.

## 3. Kiến trúc

```text
frontend/index.html + assets/app.js + assets/style.css
                 │  POST /ask
                 ▼
app.py (FastAPI)
                 │
backend/agent.py ── backend/retrieval.py ── catalog.json
                 │
                 ├─ backend/llm.py ─ FPT Marketplace (nếu có key)
                 └─ validate ID/action
                 │
          JSON trả về: results, source, schema_object, action, trace
                 ▼
      render kết quả / so sánh / mở trang / form mô phỏng

AI client bên ngoài ── POST /mcp ── MCP SDK tool ask ── cùng backend
```

| API | Chức năng |
|---|---|
| GET /api/health | Tình trạng cấu hình, model, số bản ghi |
| GET /api/catalog | Catalog + Schema.org JSON |
| GET /ask?query=ERP&mode=list | Tìm kiếm dạng query string |
| POST /ask hoặc /api/ask | Chat, kết quả, điều hướng, trace |
| POST /mcp | Streamable HTTP MCP, tool `ask` |
| POST /api/demo-request | Sinh mã phiếu ngẫu nhiên, không lưu hay gửi |
| GET /docs | OpenAPI Swagger |
| GET /nlweb | Giao diện NLWeb |

Ví dụ request:

```json
{"query":"Tôi muốn giảm thời gian xử lý hóa đơn đầu vào","mode":"generate","previous_ids":[],"history":[]}
```

Response trả về answer, results (id, url, source, schema_object...), action (nếu có), engine, intent, trace. Chỉ cho điều hướng đến path trong catalog, không thực thi URL tùy ý do LLM sinh ra. Với form, action có thể có context_id là giải pháp đang quan tâm. Form chỉ nhận bài toán doanh nghiệp giả định, không nhập PII.

Tương thích một phần NLWeb v0.55 — non-streaming conversational_search:

```json
{"query":{"text":"FPT.eInvoice"},"prefer":{"mode":"summarize","streaming":false}}
```

Giao thức NLWeb tham khảo: https://github.com/nlweb-ai/NLWeb
MCP tool ask nhận query là string hoặc object như trên; khi có access token truyền `Authorization: Bearer <DEMO_ACCESS_TOKEN>`. URL MCP local: http://127.0.0.1:8000/mcp. Đây là triển khai lấy cảm hứng từ NLWeb, không phải bản cài nguyên framework chính thức của Microsoft. BM25 là tìm kiếm từ khóa, không phải vector/embedding search. Chưa hỗ trợ đầy đủ streaming, OAuth, đồng bộ dữ liệu hay toàn bộ đặc tả.

## 4. Đưa lên Vercel

1. Push source lên repository GitHub (không commit `.env` hoặc key; `.gitignore` đã exclude chúng).
2. Vercel → Add New → Project → Import repository. Root Directory là folder chứa `app.py`, `requirements.txt` và `vercel.json` (FastAPI framework).
3. Settings → Environment Variables: thêm `FPT_API_KEY`, `FPT_BASE_URL`, `FPT_MODEL`; nên đặt `DEMO_ACCESS_TOKEN` ngẫu nhiên riêng để bảo vệ quota. Chỉ chia sẻ token demo với người thử, không chia sẻ FPT key.
4. Deploy; mở `https://<project>.vercel.app/nlweb`. Kiểm tra `/api/health`, thử truy vấn, xem tab Trace & JSON và `/docs`. 
5. Project cần thời gian chạy function đủ cho timeout provider (35s). Nếu gói Vercel/tenant có giới hạn khác, chỉnh cấu hình function phù hợp theo docs Vercel. Chưa triển khai lên tài khoản Vercel thật.

Frontend/backend cùng host; không cần backend hosting thứ hai. Demo access token là biện pháp đơn giản, chưa có OAuth, rate limit phân tán, database hay đăng nhập thực. Trước khi mở công khai cần xác thực người dùng, quota/rate limit, kiểm tra quyền nội dung và chính sách xử lý dữ liệu. Không đưa dữ liệu bí mật của doanh nghiệp vào hội thoại.

## 5. Kiểm thử

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

16 test API (bao gồm MCP, catalog, nguồn, điều hướng, đối chiếu, form, nội dung nội bộ, mock FPT Cloud) đã pass trong môi trường tạo dự án. JavaScript đã qua node --check. FPT API thật và triển khai Vercel chưa kiểm chứng.

E2E tùy chọn (cần Chromium thật):
```powershell
.venv\Scripts\python.exe -m pip install playwright
.venv\Scripts\python.exe -m playwright install chromium
.venv\Scripts\python.exe -m uvicorn app:app --port 8765
# Trong terminal khác:
.venv\Scripts\python.exe tests/e2e.py
```
Script E2E được cung cấp nhưng môi trường tạo dự án thiếu executable Chromium thật, nên chưa xác nhận pass.

## Nguồn tham khảo

- FPT IS: https://fpt-is.com/ (URL chi tiết trong từng item)
- NLWeb FPT Software: https://fptsoftware.com/nlweb (tham khảo chức năng, không sao chép giao diện)
- Microsoft NLWeb: https://github.com/nlweb-ai/NLWeb
- Vercel FastAPI: https://vercel.com/docs/frameworks/backend/fastapi
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
