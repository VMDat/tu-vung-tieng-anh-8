# Quy trình: Thẻ ghi nhớ (Đã nhớ) → Học (nhìn nghĩa, gõ tiếng Anh, app đọc lại) → Ôn tập. (python3 -m http.server 8765 trong repo)
import json,re,sys,os
from datetime import datetime,timedelta
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(os.path.join(R,"index.html"),encoding="utf-8").read()
U=json.loads(src[src.index("const UNITS=")+len("const UNITS="):src.index("\n];",src.index("const UNITS="))+3].rstrip().rstrip(";"))
WORD={};MEAN={}
for u,_t,ws in U:
    for w in ws: WORD[(u,w[3])]=re.split(r"\s*\(|/",w[0])[0].strip(); MEAN[(u,w[0])]=w[3]
CAND={}
for u,_t,ws in U:
    for w in ws: CAND.setdefault(w[3],[]).append(re.split(r"\s*\(|/",w[0])[0].strip())
def pick(m,page_text):
    c=CAND[m]
    mm=re.search(r"bắt đầu bằng chữ “(.)”",page_text)
    if len(c)>1 and mm: c=[w for w in c if w[0]==mm.group(1)] or c
    return c[0]
URL="http://localhost:8765/index.html"; KP="ta8-tien-do-v3"; res=[]
def ok(n,c,i=""): res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(" | "+str(i) if (i and not c) else ""))
def ls(pg): return json.loads(pg.evaluate(f"localStorage.getItem('{KP}')") or '{"M":{}}')
T0=datetime(2026,12,1,19,0)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(); ctx.clock.install(time=T0)
    ctx.add_init_script("if(window.speechSynthesis){const sp=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{window.__said=u.text;try{sp(u)}catch(e){}}}")
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); pg.goto(URL); pg.wait_for_timeout(600)
    tab=lambda t:(pg.click(f'.tab[data-t="{t}"]'),pg.wait_for_timeout(250))
    tab("learn")
    ok("L1 chưa đánh dấu từ nào: Học báo chưa có từ chờ kiểm tra","Chưa có từ nào chờ kiểm tra" in pg.inner_text("#lnonet"))
    ok("L1b tab Học ẩn phần chọn unit",not pg.locator("main > .scope").is_visible())
    pg.click("#lflash"); pg.wait_for_timeout(250)
    ok("L2 nút 'Mở Thẻ ghi nhớ' chuyển sang thẻ ghi nhớ",pg.locator("#t-flash").is_visible())
    pg.click('.uchip[data-u="1"]'); pg.wait_for_timeout(200)
    marked=[]
    for i in range(3):
        marked.append(MEAN[(1,pg.inner_text("#ffront .fword").strip())]); pg.click("#fflip"); pg.wait_for_timeout(80); pg.click("#fyes"); pg.wait_for_timeout(150)
    pg.click("#fflip"); pg.wait_for_timeout(80); pg.click("#fno"); pg.wait_for_timeout(150)   # 1 thẻ "Chưa nhớ"
    ok("L3 tab Học hiện số 3 (từ chờ kiểm tra)",pg.inner_text("#learnn")=="3",pg.inner_text("#learnn"))
    tab("learn")
    ok("L4 Học chỉ hỏi 3 từ bé đã bấm 'Đã nhớ'",pg.inner_text("#lpos").startswith("Câu 1/3") and pg.inner_text("#lbody .qmean") in marked,(pg.inner_text("#lpos"),pg.inner_text("#lbody .qmean"),marked))
    ok("L4b chỉ có kiểu nhìn nghĩa gõ tiếng Anh",pg.locator("#lin").count()==1 and pg.locator("#lopts").count()==0)
    seen=[]
    # câu 1: đúng
    m=pg.inner_text("#lbody .qmean"); seen.append(m); w=pick(m,pg.inner_text("#lbody"))
    pg.fill("#lin",w); pg.click("#lform button[type=submit]"); pg.wait_for_timeout(300)
    ok("L5 viết đúng: báo đúng, đã thuộc, chuyển sang Ôn tập","Đúng rồi" in pg.inner_text("#lfb") and "Ôn tập" in pg.inner_text("#lfb"),pg.inner_text("#lfb"))
    ok("L5b app đọc lại từ vừa viết",(pg.evaluate("window.__said||''") or "").lower().startswith(w.lower()[:4]),pg.evaluate("window.__said||''"))
    pg.wait_for_timeout(2500)
    # câu 2: sai
    m2=pg.inner_text("#lbody .qmean"); seen.append(m2)
    pg.fill("#lin","zzzz"); pg.click("#lform button[type=submit]"); pg.wait_for_timeout(300)
    ok("L6 viết sai: hiện đáp án, đọc đáp án",("Chưa đúng" in pg.inner_text("#lfb")) and "Đáp án:" in pg.inner_text("#lfb") and pg.evaluate("window.__said||''")!="",pg.inner_text("#lfb"))
    pg.click('#lbody [data-l="cont"]'); pg.wait_for_timeout(250)
    ok("L6b từ sai được hỏi lại cuối lượt (Câu 3/4)",pg.inner_text("#lpos").startswith("Câu 3/4"),pg.inner_text("#lpos"))
    # câu 3: đúng, câu 4 (từ sai): sai lần nữa
    m3=pg.inner_text("#lbody .qmean"); pg.fill("#lin",pick(m3,pg.inner_text("#lbody"))); pg.click("#lform button[type=submit]"); pg.wait_for_timeout(2600)
    pg.fill("#lin","qqqq"); pg.click("#lform button[type=submit]"); pg.wait_for_timeout(300); pg.click('#lbody [data-l="cont"]'); pg.wait_for_timeout(300)
    ok("L7 hết lượt: tổng kết đúng 2/3, nút kiểm tra lại 1 từ","đúng 2/3" in pg.inner_text("#lsumt") and pg.locator("#lnextr").is_visible() and "1 từ" in pg.inner_text("#lnextr"),(pg.inner_text("#lsumt"),pg.inner_text("#lnextr")))
    d=ls(pg); th=[k for k,v in d["M"].items() if v==2]; ch=[k for k,v in d["M"].items() if v==1]
    ok("L8 2 từ đúng thành 'đã thuộc', từ sai vẫn chờ kiểm tra",len(th)==2 and len(ch)==1,(th,ch))
    ok("L8b từ đã thuộc có lịch ôn ngày mai",all(k in d.get("C",{}) and d["C"][k][3]-d["C"][k][2]==1 for k in th),d.get("C"))
    ok("L8c tab Học còn số 1",pg.inner_text("#learnn")=="1")
    tab("rev")
    ok("L9 Ôn tập: hôm nay chưa đến hạn, ngày mai 2 từ","Ngày mai" in pg.inner_text("#rup") and "2 từ" in pg.inner_text("#rup"),pg.inner_text("#rup"))
    # đánh dấu thêm ở Unit 2 → Học gộp mọi unit
    tab("flash"); pg.click('.uchip[data-u="2"]'); pg.wait_for_timeout(200)
    pg.click("#fflip"); pg.wait_for_timeout(80); pg.click("#fyes"); pg.wait_for_timeout(150)
    tab("learn")
    ok("L10 Học gộp từ chờ kiểm tra của mọi unit (Unit 1 + Unit 2)",pg.inner_text("#lpos").endswith(("Unit 1","Unit 2")) and "/2" in pg.inner_text("#lpos"),pg.inner_text("#lpos"))
    ok("L10b từ 'Chưa nhớ' và từ chưa xem không có trong Học",sum(1 for v in ls(pg)["M"].values() if v==1)==2)
    # hôm sau: Ôn tập có 2 từ
    pg.clock.set_system_time(T0+timedelta(days=1)); pg.reload(); pg.wait_for_timeout(600)
    ok("L11 hôm sau: đầu trang nhắc ôn 2 từ","cần ôn 2 từ" in pg.inner_text("#revgo"),pg.inner_text("#revgo"))
    # từ trùng nghĩa: fancy / fond (Unit 1, cùng nghĩa "mến, thích")
    c2=b.new_context(); p2=c2.new_page(); p2.on("pageerror",lambda e:errs.append(str(e))); p2.goto(URL); p2.wait_for_timeout(400)
    p2.evaluate(f"localStorage.setItem('{KP}',JSON.stringify({{v:3,t:Date.now(),scope:'unit',unit:1,exam:[1],tab:'learn',M:{{'1:fancy':1}},sp:{{}},days:[],mt:{{}},tests:[]}}))"); p2.reload(); p2.wait_for_timeout(500)
    p2.click('.tab[data-t="learn"]'); p2.wait_for_timeout(300)
    ok("L13 từ trùng nghĩa: có sẵn gợi ý chữ cái đầu","bắt đầu bằng chữ “f”" in p2.inner_text("#lbody"),p2.inner_text("#lbody"))
    p2.fill("#lin","fond"); p2.click("#lform button[type=submit]"); p2.wait_for_timeout(200)
    ok("L13b gõ từ kia (fond): báo cùng nghĩa, cho thử lại, không chấm sai","cũng có nghĩa này" in p2.inner_text("#lhtxt") and p2.locator("#lin").is_enabled() and "Chưa đúng" not in p2.inner_text("#lbody"),p2.inner_text("#lbody"))
    p2.fill("#lin","fancy"); p2.click("#lform button[type=submit]"); p2.wait_for_timeout(300)
    ok("L13c gõ đúng fancy: đã thuộc",json.loads(p2.evaluate(f"localStorage.getItem('{KP}')"))["M"]["1:fancy"]==2)
    c2.close()
    ok("L12 không có lỗi JS",not errs,errs)
    pg.set_viewport_size({"width":390,"height":844}); tab("learn"); pg.screenshot(path="/tmp/learn.png")
    b.close()
print(f"{sum(res)}/{len(res)} đạt"); sys.exit(0 if all(res) else 1)
