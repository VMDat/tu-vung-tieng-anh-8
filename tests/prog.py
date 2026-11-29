import json,sys
from playwright.sync_api import sync_playwright
URL="http://localhost:8765/index.html"
KP="ta8-tien-do-v3"
res=[];
def ok(name,cond,info=""):
    res.append((name,bool(cond),info)); print(("PASS " if cond else "FAIL ")+name+(" | "+str(info) if (info and not cond) else ""))
def ls(pg): return pg.evaluate(f"JSON.parse(localStorage.getItem('{KP}')||'null')")
def newpage(ctx,errs):
    pg=ctx.new_page(); pg.on("pageerror",lambda e:errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(600); return pg
def tab(pg,t): pg.click(f'.tab[data-t="{t}"]'); pg.wait_for_timeout(250)
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    ctx=b.new_context(); pg=newpage(ctx,errs)
    # 1 fresh
    ok("T1 trang mới: chưa có dữ liệu, 0 từ",ls(pg) is None and "0/" in pg.inner_text("#prog"),pg.inner_text("#prog"))
    # 2 flashcards: mark known x3, 1 unknown
    tab(pg,"flash")
    for i in range(3):
        pg.click("#fflip"); pg.wait_for_timeout(150); pg.click("#fyes"); pg.wait_for_timeout(250)
    pg.click("#fflip"); pg.wait_for_timeout(150); pg.click("#fno"); pg.wait_for_timeout(250)
    d=ls(pg); M=d["M"] if d else {}
    ok("T2 thẻ ghi nhớ lưu vào localStorage",d and sum(1 for v in M.values() if v>=1)==3 and sum(1 for v in M.values() if v==0)==1,M)
    ok("T2b có ghi ngày học",d and len(d.get("days",[]))==1,d and d.get("days"))
    prog_before=pg.inner_text("#prog"); M_before=dict(M)
    # 3 reload persistence
    pg.reload(); pg.wait_for_timeout(700)
    d2=ls(pg)
    ok("T3 tải lại trang giữ nguyên tiến độ (M)",d2 and d2["M"]==M_before)
    ok("T3b thanh tiến độ giống trước khi tải lại",pg.inner_text("#prog")==prog_before,(prog_before,pg.inner_text("#prog")))
    ok("T3c tab đang mở được nhớ (flash)",pg.get_attribute('.tab[data-t="flash"]',"aria-selected")=="true")
    # 4 unit selection
    pg.click('.uchip[data-u="3"]'); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(700)
    ok("T4 unit đang chọn (Unit 3) được nhớ",pg.get_attribute('.uchip[data-u="3"]',"aria-pressed")=="true" and "Unit 3" in pg.inner_text("#ssum"),pg.inner_text("#ssum"))
    # 5 exam scope
    pg.click('#scopeSeg button[data-s="exam"]'); pg.wait_for_timeout(300)
    pg.click("#noneU"); pg.wait_for_timeout(200)
    for u in (2,7,12): pg.click(f'.uchip[data-u="{u}"]'); pg.wait_for_timeout(120)
    pg.reload(); pg.wait_for_timeout(700)
    d=ls(pg)
    ok("T5 chế độ ôn thi + các unit chọn được nhớ",d and d["scope"]=="exam" and sorted(d["exam"])==[2,7,12],d and (d["scope"],d["exam"]))
    ok("T5b giao diện hiện đúng 3 unit",pg.locator('.uchip[aria-pressed="true"]').count()==3)
    # 6 speak self grade persistence & max rule
    tab(pg,"speak"); pg.evaluate("document.querySelector('#krec').hidden=false")
    kw=pg.inner_text("#kword")
    pg.evaluate("document.querySelector('#kplay').hidden=false")
    pg.click('[data-self="70"]'); pg.wait_for_timeout(200)
    d=ls(pg); sp1=dict(d["sp"]) if d else {}
    ok("T6 điểm luyện nói (70) được lưu",len(sp1)==1 and list(sp1.values())[0]==70,sp1)
    pg.click('[data-self="40"]'); pg.wait_for_timeout(200)
    ok("T6b điểm thấp hơn không ghi đè điểm cao nhất",list(ls(pg)["sp"].values())[0]==70,ls(pg)["sp"])
    pg.click('[data-self="95"]'); pg.wait_for_timeout(200)
    ok("T6c điểm cao hơn thì cập nhật (95)",list(ls(pg)["sp"].values())[0]==95)
    pg.reload(); pg.wait_for_timeout(700)
    ok("T6d điểm luyện nói còn sau khi tải lại",list(ls(pg)["sp"].values())[0]==95)
    # 7 learn mode: progress persists
    tab(pg,"learn"); pg.wait_for_timeout(300)
    before=ls(pg)["M"].copy()
    ok("T7 chế độ Học mở được không lỗi",pg.locator("#lbody").count()==1)
    # 8 reset
    pg.click("#reset"); pg.wait_for_timeout(150)
    ok("T8 nút xoá cần bấm 2 lần (lần 1 chưa xoá)",ls(pg)["M"]=={k:v for k,v in before.items()} or len(ls(pg)["M"])>0)
    pg.click("#reset"); pg.wait_for_timeout(300)
    d=ls(pg)
    ok("T8b bấm lần 2 xoá sạch M/sp/days",d and d["M"]=={} and d["sp"]=={} and d["days"]==[],d and (len(d["M"]),len(d["sp"]),d["days"]))
    pg.reload(); pg.wait_for_timeout(700)
    ok("T8c sau khi xoá và tải lại vẫn trống",ls(pg)["M"]=={} and "Đã thuộc 0/" in pg.inner_text("#prog"),pg.inner_text("#prog"))
    pg.close(); ctx.close()
    # 9 corrupt JSON
    ctx=b.new_context(); errs9=[]; pg=ctx.new_page(); pg.on("pageerror",lambda e:errs9.append(str(e)))
    pg.goto(URL); pg.evaluate(f"localStorage.setItem('{KP}','{{not json')"); pg.reload(); pg.wait_for_timeout(700)
    ok("T9 dữ liệu hỏng (JSON lỗi): trang vẫn chạy, không lỗi",not errs9 and "Đã thuộc 0/" in pg.inner_text("#prog"),errs9)
    tab(pg,"flash"); pg.click("#fflip"); pg.click("#fyes"); pg.wait_for_timeout(300)
    ok("T9b sau dữ liệu hỏng vẫn lưu được lại bình thường",ls(pg) and len(ls(pg)["M"])==1)
    # 10 wrong types
    bad={"v":3,"t":"abc","scope":"zzz","unit":999,"exam":[1,"x",99,None],"tab":"hack","M":{"1:balance":7,"nonexist":1,"1:fulfil":"a"},"sp":{"1:balance":"x","bad":5},"days":[1,"2026-01-01",None],"mt":{"a":"b"},"tests":[1,{"sc":50},{"x":1}],"kid":"zzz","fl":{"key":5,"q":"nope"}}
    pg.evaluate(f"localStorage.setItem('{KP}',{json.dumps(json.dumps(bad))})"); errs9.clear(); pg.reload(); pg.wait_for_timeout(800)
    ok("T10 dữ liệu sai kiểu: không sập, về mặc định hợp lệ",not errs9 and pg.locator("#units .uchip").count()==12,errs9)
    ok("T10b không có từ nào bị tính sai",pg.inner_text("#prog").startswith("Đã thuộc 0/"),pg.inner_text("#prog"))
    pg.close(); ctx.close()
    # 11 migrate v2
    ctx=b.new_context(); errs11=[]; pg=ctx.new_page(); pg.on("pageerror",lambda e:errs11.append(str(e)))
    pg.goto(URL); pg.evaluate("localStorage.setItem('phat-am-tien-do-v2',JSON.stringify({v:2,t:5,learned:['balance','fulfil'],best:{'balance':88},days:['2026-11-01']}))")
    pg.evaluate(f"localStorage.removeItem('{KP}')"); pg.reload(); pg.wait_for_timeout(800)
    s=pg.inner_text("#prog"); 
    ok("T11 chuyển dữ liệu cũ (v2, Unit 5) không lỗi",not errs11,errs11); print("   v2 prog:",s, "| days:",pg.inner_text("#days"))
    pg.close(); ctx.close()
    # 12 localStorage blocked
    ctx=b.new_context(); errs12=[]; pg=ctx.new_page(); pg.on("pageerror",lambda e:errs12.append(str(e)))
    pg.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('denied')}})")
    pg.goto(URL); pg.wait_for_timeout(700); tab(pg,"flash"); pg.click("#fflip"); pg.click("#fyes"); pg.wait_for_timeout(300)
    ok("T12 không dùng được localStorage (chế độ riêng tư): trang vẫn chạy",not errs12 and "Đã thuộc" in pg.inner_text("#prog"),errs12)
    print("   sync text:",pg.inner_text("#sync"))
    pg.close(); ctx.close()
    # 13 two tabs
    ctx=b.new_context(); e13=[]; a=newpage(ctx,e13); bb=newpage(ctx,e13)
    tab(a,"flash"); a.click("#fflip"); a.click("#fyes"); a.wait_for_timeout(300)
    tab(bb,"flash"); bb.click("#fflip"); bb.click("#fyes"); bb.wait_for_timeout(300)
    d=ls(a); print("   2 tab cùng lúc: số từ đã nhớ trong localStorage =",len([1 for v in d["M"].values() if v>=1]),"(mong đợi 2 nếu gộp được)")
    a.close(); bb.close(); ctx.close()
    # 14 date rollover days
    ctx=b.new_context(); pg=newpage(ctx,[])
    pg.evaluate(f"localStorage.setItem('{KP}',JSON.stringify({{v:3,t:1,scope:'unit',unit:1,exam:[1],tab:'list',M:{{}},sp:{{}},days:['2026-11-27','2026-11-28'],mt:{{}},tests:[]}}))"); pg.reload(); pg.wait_for_timeout(600)
    tab(pg,"flash"); pg.click("#fflip"); pg.click("#fyes"); pg.wait_for_timeout(300)
    ok("T14 ngày học cộng dồn qua các ngày (3 ngày)",len(ls(pg)["days"])==3,ls(pg)["days"]); 
    b.close()
bad=[r for r in res if not r[1]]
print(f"\n{len(res)-len(bad)}/{len(res)} đạt"); sys.exit(1 if bad else 0)
