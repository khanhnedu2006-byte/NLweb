"""Optional browser tests. Run uvicorn on port 8765, pip install playwright, install Chromium."""
import os
import re
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get("DEMO_TEST_URL","http://127.0.0.1:8765")
with sync_playwright() as p:
    opts={"headless":True}
    if os.environ.get("CHROMIUM_PATH"):
        opts["executable_path"]=os.environ["CHROMIUM_PATH"]
    browser=p.chromium.launch(**opts,args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":960})
    errors=[]
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.goto(BASE+"/nlweb")
    expect(page.locator("#catalogCount")).to_have_text("25 mục · 22 nguồn công khai")
    expect(page.locator("#view h1")).to_contain_text("Hỏi điều bạn cần")
    if os.environ.get("DEMO_SCREENSHOT_DIR"):
        page.screenshot(path=os.path.join(os.environ["DEMO_SCREENSHOT_DIR"],"home.png"))
    def ask(q):
        page.locator("#question").fill(q)
        page.locator("#sendBtn").click()
        expect(page.locator("#sendBtn")).to_be_enabled(timeout=45000)
    ask("Tôi muốn giảm thời gian xử lý hóa đơn đầu vào")
    expect(page.locator("#view")).to_contain_text("FPT Digital Accounting")
    ask("Mở kết quả đầu tiên")
    expect(page).to_have_url(re.compile("/products/digital-accounting$"))
    expect(page.locator("#view h1")).to_contain_text("FPT Digital Accounting")
    ask("Mở biểu mẫu tư vấn giải pháp")
    expect(page).to_have_url(re.compile("/contact$"))
    expect(page.locator("#topic")).to_have_value(re.compile("FPT Digital Accounting"))
    page.locator("#scenario").fill("Doanh nghiệp giả định cần xử lý hóa đơn.")
    page.get_by_role("button",name="Tạo yêu cầu DEMO").click()
    expect(page.locator("#formResult")).to_contain_text("DEMO-")
    page.locator("#traceBtn").click()
    expect(page.locator("#trace")).to_contain_text("context_id")
    ask("So sánh FPT.eInvoice và FPT Digital Accounting")
    expect(page.locator("table.compare th")).to_have_count(3)
    if os.environ.get("DEMO_SCREENSHOT_DIR"):
        page.screenshot(path=os.path.join(os.environ["DEMO_SCREENSHOT_DIR"],"compare.png"))
    ask("Cho tôi xem câu chuyện thành công của Bibica")
    expect(page).to_have_url(re.compile("/insights/bibica$"))
    ask("Nhân viên FPT IS được nghỉ phép bao nhiêu ngày?")
    expect(page.locator("#view")).to_contain_text("Không có mục phù hợp")
    expect(page.locator("#messages")).to_contain_text("kênh HR nội bộ")
    page.goto(BASE+"/products/e-invoice")
    expect(page.locator("#view h1")).to_contain_text("FPT.eInvoice")
    assert not errors,errors
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    mobile.goto(BASE+"/nlweb")
    expect(mobile.locator("#view h1")).to_contain_text("Hỏi điều bạn cần")
    assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    if os.environ.get("DEMO_SCREENSHOT_DIR"):
        mobile.screenshot(path=os.path.join(os.environ["DEMO_SCREENSHOT_DIR"],"mobile.png"),full_page=True)
    browser.close()
print("PASS: desktop navigation, search, form, comparison, trace, source pages, HR guard, mobile width.")
