import os
import unittest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app import app
from backend.llm import parse_object, complete, ProviderError
from backend.retrieval import CATALOG
import httpx
import asyncio

class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(os.environ, {"FPT_API_KEY":"","DEMO_ACCESS_TOKEN":""})
        cls.env.start()
        cls.client = TestClient(app)
        cls.client.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None,None,None)
        cls.env.stop()

    def test_pages_and_assets(self):
        for path in ["/","/solutions","/products","/insights","/careers","/assets/style.css","/assets/app.js","/assets/hero.svg"]+[x["path"] for x in CATALOG]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code,200)
        self.assertEqual(self.client.get("/xyz").status_code,404)
        self.assertIn('"@type": "Service"',self.client.get("/solutions/erp").text)

    def test_search(self):
        result=self.client.post("/ask",json={"query":"Tôi muốn giảm thời gian xử lý hóa đơn đầu vào"}).json()
        self.assertEqual(result["results"][0]["id"],"fda")
        self.assertEqual(result["engine"],"local-demo")
        self.assertIsNone(result["action"])
        self.assertTrue(result["results"][0]["url"].endswith("/products/digital-accounting"))
        self.assertEqual(result["results"][0]["schema_object"]["@type"],"SoftwareApplication")

    def test_navigation_context(self):
        r=self.client.post("/ask",json={"query":"Mở tài liệu thứ hai","previous_ids":["invoice","fda"]}).json()
        self.assertEqual(r["action"]["path"],"/products/digital-accounting")
        r=self.client.post("/ask",json={"query":"Mở biểu mẫu tư vấn giải pháp"}).json()
        self.assertEqual(r["action"]["path"],"/contact")
        self.assertEqual(r["action"]["type"],"open_form")

    def test_public_catalog(self):
        r=self.client.get("/api/catalog").json()
        self.assertEqual(len(r),25)
        self.assertEqual(sum(bool(x["source"]) for x in r),22)
        for d in r:
            if d["source"]:
                self.assertTrue(d["source"].startswith("https://fpt-is.com/"))
                self.assertEqual(d["schema"]["isBasedOn"],d["source"])

    def test_comparison_and_named_case(self):
        r=self.client.post("/ask",json={"query":"So sánh FPT.eInvoice và FPT Digital Accounting"}).json()
        self.assertEqual(r["intent"],"compare")
        self.assertEqual(set(x["id"] for x in r["results"]),{"invoice","fda"})
        r=self.client.post("/ask",json={"query":"Cho tôi xem câu chuyện thành công"}).json()
        self.assertEqual(set(x["id"] for x in r["results"]),{"case-bibica","case-gelex","case-mb"})
        self.assertIsNone(r["action"])
        r=self.client.post("/ask",json={"query":"Cho tôi xem câu chuyện thành công của Bibica"}).json()
        self.assertEqual(r["action"]["path"],"/insights/bibica")

    def test_forms_and_trace(self):
        r=self.client.post("/ask",json={"query":"Mở biểu mẫu tư vấn FPT.iHRP"}).json()
        self.assertEqual(r["action"]["context_id"],"hrm")
        self.assertEqual(r["trace"]["catalog_count"],25)
        self.assertTrue(r["trace"]["action_validated"])
        self.assertFalse(r["trace"]["provider_called"])
        r=self.client.post("/ask",json={"query":"Mở biểu mẫu tư vấn giải pháp","previous_ids":["fda"]}).json()
        self.assertEqual(r["action"]["context_id"],"fda")
        for q,target in [("Mở biểu mẫu hợp tác","/partner"),("Mở biểu mẫu hỗ trợ","/support")]:
            self.assertEqual(self.client.post("/ask",json={"query":q}).json()["action"]["path"],target)

    def test_hr_unknown(self):
        r=self.client.post("/ask",json={"query":"how many day off in fpt per year"}).json()
        self.assertEqual(r["results"],[])
        self.assertIsNone(r["action"])
        r=self.client.post("/ask",json={"query":"when I want to off 1 day or work at home I need to contact with who"}).json()
        self.assertEqual(r["intent"],"unavailable")
        self.assertIsNone(r["action"])

    def test_list_mode(self):
        r=self.client.get("/ask",params={"query":"ERP","mode":"list"}).json()
        self.assertIsNone(r["action"])
        self.assertTrue(r["results"])

    def test_nlweb_v055_subset(self):
        r=self.client.post("/ask",json={"query":{"text":"ERP"},"prefer":{"mode":"summarize","streaming":False}}).json()
        self.assertEqual(r["_meta"]["version"],"0.55")
        self.assertEqual(r["results"][0]["@type"],"SearchSummary")
        self.assertEqual(r["results"][1]["@type"],"Service")

    def test_validation(self):
        self.assertEqual(self.client.post("/ask",json={"query":" "}).status_code,422)
        self.assertEqual(self.client.get("/ask",params={"query":" "}).status_code,422)

    def test_simulated_request(self):
        r=self.client.post("/api/demo-request",json={"kind":"consultation","topic":"AI","scenario":"Demo requirement"}).json()
        self.assertEqual(r["status"],"simulated")
        self.assertTrue(r["reference"].startswith("DEMO-"))

    def test_auth(self):
        with patch.dict(os.environ,{"DEMO_ACCESS_TOKEN":"TEST-TOKEN"}):
            self.assertEqual(self.client.get("/ask",params={"query":"ERP"}).status_code,401)
            self.assertEqual(self.client.get("/ask",params={"query":"ERP"},headers={"X-Demo-Token":"TEST-TOKEN"}).status_code,200)
            self.assertEqual(self.client.get("/api/health").json()["access_required"],True)
            self.assertEqual(self.client.post("/ask",headers={"origin":"https://example.org","X-Demo-Token":"TEST-TOKEN"},json={"query":"ERP"}).status_code,403)

    def test_mcp(self):
        headers={"accept":"application/json, text/event-stream","content-type":"application/json"}
        def call(id,method,params):
            return self.client.post("/mcp",headers=headers,json={"jsonrpc":"2.0","id":id,"method":method,"params":params})
        init=call(1,"initialize",{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"test","version":"1"}})
        self.assertEqual(init.status_code,200)
        listed=call(2,"tools/list",{}).json()
        self.assertEqual(listed["result"]["tools"][0]["name"],"ask")
        result=call(3,"tools/call",{"name":"ask","arguments":{"query":"ERP"}}).json()["result"]
        self.assertFalse(result.get("isError",False))
        self.assertIn("ERP",str(result))
        structured=call(4,"tools/call",{"name":"ask","arguments":{"query":{"text":"ERP"},"prefer":{"mode":"list"}}}).json()["result"]
        self.assertFalse(structured.get("isError",False))
        self.assertIn("0.55",str(structured))

    def test_model_mock_and_validated_actions(self):
        with patch.dict(os.environ,{"FPT_API_KEY":"fake-test-key"}), patch(
            "backend.agent.complete",new_callable=AsyncMock,
            return_value='{"answer":"Đề xuất ERP","selected_ids":["erp","invented"],"action_id":"invented"}'
        ):
            r=self.client.post("/ask",json={"query":"Tìm ERP"}).json()
            self.assertEqual(r["engine"],"fpt-llm")
            self.assertEqual([x["id"] for x in r["results"]],["erp"])
            self.assertIsNone(r["action"])
        with patch.dict(os.environ,{"FPT_API_KEY":"fake-test-key"}), patch(
            "backend.agent.complete",new_callable=AsyncMock, side_effect=ProviderError("Provider unavailable")
        ):
            r=self.client.post("/ask",json={"query":"ERP"}).json()
            self.assertEqual(r["engine"],"local-demo")
            self.assertIn("Provider unavailable",r["warning"])

    def test_llm_json(self):
        self.assertEqual(parse_object('json: {"answer":"ok"}')["answer"],"ok")

class ProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_endpoint_and_wrapped_response(self):
        async def handler(request):
            self.assertEqual(str(request.url),"https://mkp-api.fptcloud.com/chat/completions")
            self.assertEqual(request.headers["Authorization"],"Bearer fake-test-key")
            return httpx.Response(200,json={"data":{"choices":[{"message":{"content":"test"}}]}})
        real_client = httpx.AsyncClient
        with patch.dict(os.environ,{"FPT_API_KEY":"fake-test-key","FPT_BASE_URL":"https://mkp-api.fptcloud.com"}), patch(
            "backend.llm.httpx.AsyncClient",side_effect=lambda **kw:real_client(transport=httpx.MockTransport(handler),**kw)
        ):
            self.assertEqual(await complete([{"role":"user","content":"test"}]),"test")

if __name__=="__main__":
    unittest.main()
