import json,sys,os
from playwright.sync_api import sync_playwright
URL="http://localhost:8765/index.html"; KP="ta8-tien-do-v3"; res=[]
def ok(n,c,i=""): res.append(c); print(("PASS " if c else "FAIL ")+n+(" | "+str(i) if (i and not c) else ""))
def ls(pg): return pg.evaluate(f"JSON.parse(localStorage.getItem('{KP}')||'null')")
def tab(pg,t): pg.click(f'.tab[data-t="{t}"]'); pg.wait_for_timeout(250)
with sync_playwright() as p:
    b=p.chromium.launch()
    # v2 migration with real Unit-5 words
    ctx=b.new_context(); e=[]; pg=ctx.new_page(); pg.on("pageerror",lambda x:e.append(str(x))); pg.goto(URL)
    pg.evaluate("localStorage.setItem('phat-am-tien-do-v2',JSON.stringify({v:2,t:5,learned:['coastal'],best:{'coastal':88},days:['2026-11-01']}))")
    pg.evaluate(f"localStorage.removeItem('{KP}')"); pg.reload(); pg.wait_for_timeout(800)
    d=ls(pg); print("   migrated:",pg.inner_text("#prog"))
    pg.click("#reset") ; pg.click("#reset"); pg.wait_for_timeout(200)
    # recreate for assertion
    pg.evaluate("localStorage.setItem('phat-am-tien-do-v2',JSON.stringify({v:2,t:5,learned:['coastal'],best:{'coastal':88},days:['2026-11-01']}))")
    pg.evaluate(f"localStorage.removeItem('{KP}')"); pg.reload(); pg.wait_for_timeout(800)
    ok("T11 dữ liệu cũ v2: từ 'coastal' (Unit 5) được chuyển sang thuộc",pg.inner_text("#prog").startswith("Đã thuộc 1/") and not e,pg.inner_text("#prog"))
    ctx.close()
    # blocked storage message
    ctx=b.new_context(); pg=ctx.new_page()
    pg.add_init_script("Storage.prototype.setItem=function(){throw new Error('quota')}")
    pg.goto(URL); pg.wait_for_timeout(600); tab(pg,"flash"); pg.click("#fflip"); pg.click("#fyes"); pg.wait_for_timeout(300)
    t=pg.inner_text("#sync"); ok("T12 không ghi được thì báo thật (không báo 'Đã lưu')","Không lưu được" in t and "Đã lưu trên máy" not in t,t); ctx.close()
    # backup + restore
    ctx=b.new_context(accept_downloads=True); pg=ctx.new_page(); e=[]; pg.on("pageerror",lambda x:e.append(str(x))); pg.goto(URL); pg.wait_for_timeout(600)
    tab(pg,"flash")
    for i in range(3): pg.click("#fflip"); pg.wait_for_timeout(100); pg.click("#fyes"); pg.wait_for_timeout(200)
    tab(pg,"speak"); pg.evaluate("document.querySelector('#kplay').hidden=false"); pg.click('[data-self="95"]'); pg.wait_for_timeout(200)
    before=ls(pg)
    with pg.expect_download() as dl: pg.click("#bkup")
    path="/tmp/backup.json"; dl.value.save_as(path)
    ok("T15 sao lưu tạo ra file .json hợp lệ",dl.value.suggested_filename.endswith(".json") and json.load(open(path))["M"]==before["M"])
    # simulate browser eviction
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(700)
    ok("T16 sau khi trình duyệt xoá dữ liệu: tiến độ về 0",pg.inner_text("#prog").startswith("Đã thuộc 0/"))
    pg.set_input_files("#rfile",path); pg.wait_for_timeout(600)
    after=ls(pg)
    ok("T17 khôi phục từ file: lấy lại đủ từ đã nhớ + điểm nói + ngày học",after and after["M"]==before["M"] and after["sp"]==before["sp"] and after["days"]==before["days"],(after and after["M"],before["M"]))
    pg.reload(); pg.wait_for_timeout(600)
    ok("T17b khôi phục xong tải lại vẫn còn",ls(pg)["M"]==before["M"])
    # invalid file
    open("/tmp/bad.json","w").write("hello"); m=ls(pg)["M"]
    pg.set_input_files("#rfile","/tmp/bad.json"); pg.wait_for_timeout(400)
    ok("T18 file sai định dạng: không làm hỏng tiến độ hiện có",ls(pg)["M"]==m and "không đúng định dạng" in pg.inner_text("#sync"),pg.inner_text("#sync"))
    # restore does not lower existing sp
    d=json.load(open(path)); d["sp"]={k:10 for k in d["sp"]}; json.dump(d,open("/tmp/low.json","w"))
    pg.set_input_files("#rfile","/tmp/low.json"); pg.wait_for_timeout(400)
    ok("T19 khôi phục không hạ điểm cao nhất đã có",list(ls(pg)["sp"].values())[0]==95,ls(pg)["sp"])
    ok("T20 không có lỗi JS trong cả phiên",not e,e)
    b.close()
print(f"{sum(res)}/{len(res)} đạt"); sys.exit(0 if all(res) else 1)
