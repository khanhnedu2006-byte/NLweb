from contextlib import asynccontextmanager
import hmac
import html
import json
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings
from backend.config import ROOT, settings
from backend.retrieval import CATALOG, BY_PATH, schema
from backend.models import AskRequest, DemoRequest, NLAskRequest, NLQuery, NLContext, NLPrefer
from backend.protocol import ask_structured
from backend.agent import ask

# Stateless JSON responses are suitable for serverless invocations.
# Origin validation at FastAPI middleware + shared access token, not OAuth.
mcp = FastMCP("Nexora NLWeb Demo", stateless_http=True, json_response=True,
              streamable_http_path="/mcp", max_request_body_size=24000,
              transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

@mcp.tool(name="ask", description="Search the independent enterprise demo website using natural language. Returns structured results with page URLs.")
async def mcp_ask(query:str|NLQuery, ctx:Context, mode:str="generate", context:NLContext|None=None, prefer:NLPrefer|None=None) -> dict:
    from backend.models import AskRequest
    req = ctx.request_context.request
    origin = str(req.base_url).rstrip("/") if req is not None and hasattr(req, "base_url") else ""
    if isinstance(query,NLQuery):
        return await ask_structured(NLAskRequest(query=query,context=context or NLContext(),prefer=prefer or NLPrefer()),origin)
    return await ask(AskRequest(query=query,mode=mode),origin)

mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(app):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Nexora · NLWeb demo",version="2.0.0",lifespan=lifespan)
app.router.routes.extend(mcp_app.routes)
FRONT = ROOT / "frontend"

@app.middleware("http")
async def protect(request:Request, call_next):
    path = request.url.path
    protected = path in ("/ask","/api/ask","/mcp","/api/demo-request")
    if protected:
        # Browser requests must come from this origin. Non-browser clients can omit Origin.
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            # Vercel proxy may supply the external scheme.
            from urllib.parse import urlsplit
            if urlsplit(origin).netloc != request.url.netloc:
                return JSONResponse({"detail":"Origin not allowed"},status_code=403)
        token = settings()["access"]
        if token:
            supplied = request.headers.get("x-demo-token","") or request.headers.get("authorization","").removeprefix("Bearer ")
            if not hmac.compare_digest(token,supplied):
                return JSONResponse({"detail":"Cần mã truy cập demo."},status_code=401)
        if request.method == "POST":
            raw_length = request.headers.get("content-length")
            if raw_length and (not raw_length.isdigit() or int(raw_length)>24000):
                return JSONResponse({"detail":"Request too large"},status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    if protected:
        response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/api/health")
async def health():
    cfg = settings()
    return {"status":"ok","configured":bool(cfg["key"]),"model":cfg["model"],
            "access_required":bool(cfg["access"]),"implementation":"custom NLWeb-inspired demo","catalog_count":len(CATALOG)}

@app.get("/api/catalog")
async def catalog(request:Request):
    origin = str(request.base_url).rstrip("/")
    return [{**d, "schema":schema(d,origin)} for d in CATALOG]

@app.get("/ask")
async def ask_get(request:Request, query:str=Query(min_length=1,max_length=1200),
                  mode:str=Query(default="generate",pattern="^(list|summarize|generate)$")):
    if not query.strip():
        raise HTTPException(422,"Query cannot be blank")
    return await ask(AskRequest(query=query,mode=mode),str(request.base_url).rstrip("/"))

@app.post("/ask")
@app.post("/api/ask")
async def ask_post(data:AskRequest|NLAskRequest, request:Request):
    origin = str(request.base_url).rstrip("/")
    if isinstance(data,NLAskRequest):
        return await ask_structured(data,origin)
    return await ask(data,origin)

@app.post("/api/demo-request")
async def demo_request(data:DemoRequest):
    # No storage, email, real job application or business transaction.
    return {"status":"simulated","reference":"DEMO-"+uuid4().hex[:8].upper(),
            "message":"Phiếu mô phỏng đã được tạo. Không gửi thông tin cho bên ngoài."}

@app.get("/robots.txt",include_in_schema=False)
async def robots():
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse("User-agent: *\nDisallow: /\n")

app.mount("/assets", StaticFiles(directory=FRONT / "assets"), name="assets")

PAGES = {"/","/nlweb","/solutions","/products","/insights","/industries","/careers","/contact","/support","/partner","/about","/official-contact","/demo"}
TEMPLATE = (FRONT / "index.html").read_text(encoding="utf-8")

@app.get("/",include_in_schema=False)
@app.get("/{page:path}",include_in_schema=False)
async def website(request:Request,page:str=""):
    path = "/"+page.strip("/")
    if path not in PAGES and path not in BY_PATH:
        raise HTTPException(404,"Page not found")
    origin = str(request.base_url).rstrip("/")
    doc = BY_PATH.get(path)
    data = schema(doc,origin) if doc else {"@context":"https://schema.org","@type":"WebSite","name":"Nexora Digital Demo","url":origin}
    jsonld = json.dumps(data,ensure_ascii=False).replace("<","\\u003c")
    title = doc["title"]+" | Nexora" if doc else "Nexora Digital — NLWeb Demo"
    return HTMLResponse(TEMPLATE.replace("__PAGE_TITLE__",html.escape(title)).replace("__JSON_LD__",jsonld))
