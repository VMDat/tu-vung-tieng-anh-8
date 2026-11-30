# Ôn tập theo lịch FSRS, giả lập nhiều ngày bằng đồng hồ giả của Playwright, đồng bộ 2 thiết bị qua Worker + Google giả.
# Chạy trước: node tests/fake_env.mjs ; trang có WORKER_URL=http://localhost:8790 ở cổng 8766 (xem tests/README.md)
import json,re,sys,os,urllib.request
from datetime import datetime,timedelta
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(os.path.join(R,"index.html"),encoding="utf-8").read()
U=json.loads(src[src.index("const UNITS=")+len("const UNITS="):src.index("\n];",src.index("const UNITS="))+3].rstrip().rstrip(";"))
WORD={};MEAN={}
for u,_t,ws in U:
    for w in ws:
        ans=re.split(r"\s*\(|/",w[0])[0].strip()
        WORD[(u,w[3])]=ans; MEAN[(u,w[0])]=w[3]
URL="http://localhost:8766/index.html"; KP="ta8-tien-do-v3"; res=[]
def ok(n,c,i=""): res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(" | "+str(i) if (i and not c) else ""))
def get(u): return urllib.request.urlopen(u).read().decode()
def ls(pg): return json.loads(pg.evaluate(f"localStorage.getItem('{KP}')") or "null")
def dayi(ms): d=datetime.fromtimestamp(ms/1000); return (datetime(d.year,d.month,d.day)-datetime(1970,1,1)).days
T0=datetime(2026,12,1,18,0)
def learn_until(pg,unit,need):
    pg.click('.tab[data-t="learn"]'); pg.wait_for_timeout(200); pg.click(f'.uchip[data-u="{unit}"]'); pg.wait_for_timeout(300)
    for step in range(120):
        d=ls(pg) or {"M":{}}
        if sum(1 for v in d["M"].values() if v==2)>=need: return True
        if pg.locator("#lsum").is_visible(): pg.click("#lnextr"); pg.wait_for_timeout(200); continue
        if pg.locator('#lbody [data-l="cont"]').count(): pg.click('#lbody [data-l="cont"]'); pg.wait_for_timeout(150); continue
        if pg.locator("#lin").count() and pg.locator("#lin").is_enabled():
            m=pg.inner_text("#lbody .qmean"); pg.fill("#lin",WORD[(unit,m)]); pg.click("#lform button[type=submit]"); pg.wait_for_timeout(250); continue
        if pg.locator("#lopts .opt:not([disabled])").count():
            if pg.locator("#lbody .qbig").count(): target=MEAN[(unit,pg.inner_text("#lbody .qbig"))]
            elif pg.locator("#lbody .qmean").count(): target=WORD[(unit,pg.inner_text("#lbody .qmean"))]
            else: target=pg.evaluate("window.__said||''")   # câu nghe: lấy từ máy vừa đọc
            btns=pg.locator("#lopts .opt"); hit=False
            for i in range(btns.count()):
                t=btns.nth(i).inner_text().split("\n")[-1].strip()
                if t==target or t.startswith(target): btns.nth(i).click(); hit=True; break
            if not hit: btns.nth(0).click()
            pg.wait_for_timeout(250); continue
        pg.wait_for_timeout(300)
    return False
def answer_word(pg):
    unit=int(re.search(r"Unit (\d+)",pg.inner_text("#rmeta")).group(1)); return WORD[(unit,pg.inner_text("#rmean"))]
get("http://localhost:8790/__clear"); get("http://localhost:8791/__as?sub=1001&email=be@gmail.com&cancel=0")
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    def dev(name):
        ctx=b.new_context(); ctx.clock.install(time=T0)
        ctx.add_init_script("if(window.speechSynthesis){const sp=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{window.__said=u.text;try{sp(u)}catch(e){}}}")
        pg=ctx.new_page(); pg.on("pageerror",lambda e:errs.append(name+": "+str(e))); pg.goto(URL); pg.wait_for_timeout(600); return ctx,pg
    ca,pa=dev("phone")
    pa.click('.tab[data-t="rev"]'); pa.wait_for_timeout(200)
    ok("R1 chưa thuộc từ nào: Ôn tập báo chưa có từ cần ôn","Chưa có từ nào" in pa.inner_text("#rdt"),pa.inner_text("#rdt"))
    ok("R1b không hiện nút 'cần ôn' trên đầu trang",not pa.locator("#revgo").is_visible())
    ok("R2 học ở mục Học cho tới khi thuộc 3 từ",learn_until(pa,1,3))
    d=ls(pa); th=[k for k,v in d["M"].items() if v==2]
    ok("R3 mỗi từ vừa thuộc có lịch ôn",all(k in d["C"] for k in th),(th,list(d["C"])))
    ok("R3b lần ôn đầu hẹn đúng 1 ngày sau ngày thuộc",all(d["C"][k][3]-d["C"][k][2]==1 and d["C"][k][2]==dayi(d["C"][k][4]) for k in th),[d["C"][k] for k in th])
    pa.click('.tab[data-t="rev"]'); pa.wait_for_timeout(200)
    ok("R4 hôm nay chưa đến hạn: báo không có từ đến hạn, có lịch ngày mai","không có từ nào đến hạn" in pa.inner_text("#rdt") and "Ngày mai" in pa.inner_text("#rup"),pa.inner_text("#t-rev")[:300])
    # ---- ngày 1 ----
    pa.clock.set_system_time(T0+timedelta(days=1,hours=-8)); pa.reload(); pa.wait_for_timeout(700)
    n=len([k for k,v in ls(pa)["M"].items() if v==2])
    ok("R5 hôm sau: đầu trang báo 'Hôm nay cần ôn N từ'",pa.locator("#revgo").is_visible() and f"cần ôn {n} từ" in pa.inner_text("#revgo"),pa.inner_text("#revgo"))
    ok("R5b tab Ôn tập có số "+str(n),pa.inner_text("#revn")==str(n))
    pa.click("#revgo"); pa.wait_for_timeout(300)
    ok("R6 bấm nút: mở Ôn tập, hiện nghĩa tiếng Việt, ghi mốc 1 ngày",pa.locator("#rq").is_visible() and pa.inner_text("#rmean")!="" and "mốc 1 ngày" in pa.inner_text("#rmeta"),pa.inner_text("#rmeta"))
    ok("R6b tab Ôn tập ẩn phần chọn unit",not pa.locator("main > .scope").is_visible())
    pa.set_viewport_size({"width":390,"height":844}); pa.screenshot(path="/tmp/rev_q.png")
    # câu 1: đúng
    w1=answer_word(pa); id1=None
    pa.fill("#rin",w1); pa.click("#rsub"); pa.wait_for_timeout(200)
    ok("R7 gõ đúng: hẹn mốc 3 ngày (2 ngày nữa)","Đúng rồi" in pa.inner_text("#rfbt") and "2 ngày nữa" in pa.inner_text("#rfbn") and "mốc 3 ngày" in pa.inner_text("#rfbn"),pa.inner_text("#rfb"))
    pa.click("#rgo"); pa.wait_for_timeout(200)
    # câu 2: sai, phải gõ lại
    w2=answer_word(pa)
    pa.fill("#rin","zzzz"); pa.click("#rsub"); pa.wait_for_timeout(200)
    ok("R8 gõ sai: hiện từ đúng, yêu cầu gõ lại",("Chưa đúng" in pa.inner_text("#rfbt")) and pa.inner_text("#rfbw")!="" and not pa.locator("#rgo").is_visible())
    ok("R8b sai xa: không hiện nút 'gõ nhầm'",not pa.locator("#rtypo").is_visible())
    pa.screenshot(path="/tmp/rev_wrong.png")
    pa.fill("#rin","sai nua"); pa.click("#rsub"); pa.wait_for_timeout(150)
    ok("R9 gõ lại vẫn sai: chưa cho qua","Chưa khớp" in pa.inner_text("#rfbn"))
    pa.fill("#rin",w2); pa.click("#rsub"); pa.wait_for_timeout(200)
    d=ls(pa); k2=[k for k in d["C"] if k.split(":",1)[1]==w2 or MEAN.get((int(k.split(":")[0]),k.split(":",1)[1]))==MEAN.get((1,w2))]
    k2=[k for k in d["C"] if WORD.get((int(k.split(":")[0]),MEAN.get((int(k.split(":")[0]),k.split(":",1)[1]),"")))==w2]
    ok("R10 từ gõ sai: về 'đã nhớ', ngày mai ôn thêm, mốc giữ nguyên",k2 and d["M"][k2[0]]==1 and d["C"][k2[0]][3]-dayi(d["C"][k2[0]][4])==1 and d["C"][k2[0]][1]==1,(k2,d["M"].get(k2[0] if k2 else ""),d["C"].get(k2[0] if k2 else "")))
    # câu 3: dùng gợi ý rồi đúng
    w3=answer_word(pa)
    pa.click("#rhint"); pa.wait_for_timeout(100)
    ok("R11 gợi ý chữ đầu",pa.inner_text("#rhintt").startswith("Gợi ý: "+w3[0]),pa.inner_text("#rhintt"))
    pa.fill("#rin",w3); pa.click("#rsub"); pa.wait_for_timeout(200)
    ok("R12 đúng nhờ gợi ý: vẫn theo mốc 3 ngày","có gợi ý" in pa.inner_text("#rfbt") and "mốc 3 ngày" in pa.inner_text("#rfbn"),pa.inner_text("#rfb"))
    pa.click("#rgo"); pa.wait_for_timeout(200)
    ok("R13 ôn hết: báo đã ôn 3 từ, nút trên đầu trang biến mất","đã ôn 3 từ" in pa.inner_text("#rdt") and not pa.locator("#revgo").is_visible(),pa.inner_text("#rdt"))
    # ---- đồng bộ: iPad đăng nhập cùng Gmail, cùng ngày ----
    cb,pb=dev("ipad"); pb.clock.set_system_time(T0+timedelta(days=1,hours=-7)); pb.reload(); pb.wait_for_timeout(500)
    pa.click("#glogin"); pa.wait_for_url("**/index.html*"); pa.wait_for_timeout(1500)
    pb.click("#glogin"); pb.wait_for_url("**/index.html*"); pb.wait_for_timeout(1500)
    db=ls(pb)
    ok("R14 iPad nhận lịch ôn từ điện thoại, không bắt ôn lại hôm nay",len(db.get("C",{}))==3 and not pb.locator("#revgo").is_visible(),(len(db.get("C",{})),pb.inner_text("#revgo")))
    # ---- ngày 2: chỉ từ gõ sai đến hạn; ôn trên iPad ----
    for pg in (pa,pb): pg.clock.set_system_time(T0+timedelta(days=2,hours=-8)); pg.reload(); pg.wait_for_timeout(1500)
    ok("R15 ngày 2: chỉ còn 1 từ (từ gõ sai) cần ôn","cần ôn 1 từ" in pb.inner_text("#revgo"),pb.inner_text("#revgo"))
    pb.click("#revgo"); pb.wait_for_timeout(300)
    w=answer_word(pb)
    ok("R15b đúng là từ hôm qua gõ sai",w==w2,(w,w2))
    # gõ gần đúng (sai 1 chữ) → nút 'gõ nhầm'
    typo=w[:-1]+("a" if w[-1]!="a" else "e")
    pb.fill("#rin",typo); pb.click("#rsub"); pb.wait_for_timeout(200)
    ok("R16 sai 1 chữ: hiện nút 'Bé chỉ gõ nhầm'",pb.locator("#rtypo").is_visible())
    pb.click("#rtypo"); pb.wait_for_timeout(200)
    db=ls(pb)
    ok("R16b bấm gõ nhầm: tính là đúng, từ trở lại 'đã thuộc', hẹn mốc 3 ngày","Đúng rồi" in pb.inner_text("#rfbt") and "mốc 3 ngày" in pb.inner_text("#rfbn") and db["M"][k2[0]]==2,(pb.inner_text("#rfb"),db["M"][k2[0]]))
    pb.click("#rgo"); pb.wait_for_timeout(6500)
    pa.evaluate("Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))"); pa.wait_for_timeout(1500)
    ok("R17 điện thoại nhận kết quả ôn từ iPad: không còn từ cần ôn",not pa.locator("#revgo").is_visible() and ls(pa)["M"][k2[0]]==2,(pa.inner_text("#revgo"),ls(pa)["M"].get(k2[0])))
    # ---- xoá tiến độ: xoá luôn lịch ôn ----
    pa.click("#reset"); pa.click("#reset"); pa.wait_for_timeout(300)
    ok("R18 xoá tiến độ: xoá luôn lịch ôn",ls(pa)["C"]=={})
    # ---- dữ liệu cũ (chỉ có M=2, chưa có lịch) ----
    cc,pc=dev("old")
    pc.evaluate(f"""localStorage.setItem('{KP}',JSON.stringify({{v:3,t:{int((T0-timedelta(days=5)).timestamp()*1000)},scope:'unit',unit:1,exam:[1],tab:'list',M:{{'1:balance':2,'1:kit':1}},sp:{{}},days:[],mt:{{}},tests:[]}}))""")
    pc.reload(); pc.wait_for_timeout(600)
    ok("R19 dữ liệu cũ: từ đã thuộc từ trước được đưa vào lịch, đến hạn ôn ngay","cần ôn 1 từ" in pc.inner_text("#revgo"),pc.inner_text("#revgo"))
    # ---- dữ liệu hỏng trong lịch ôn ----
    pc.evaluate(f"""(()=>{{const d=JSON.parse(localStorage.getItem('{KP}'));d.C={{'1:balance':'x','1:kit':[9,0,1,1,1,1],'nope':[2,-1,1,5,1,1],'1:crazy':[2,-1,-3,5,1,1]}};localStorage.setItem('{KP}',JSON.stringify(d))}})()""")
    e0=len(errs); pc.reload(); pc.wait_for_timeout(600); pc.click('.tab[data-t="flash"]'); pc.wait_for_timeout(200)
    ok("R20 lịch ôn hỏng: bỏ phần hỏng, trang vẫn chạy",len(errs)==e0 and set(ls(pc)["C"])=={"1:balance"},(errs[e0:],list(ls(pc)["C"])))
    ok("R21 không có lỗi JS",not errs,errs)
    pa.set_viewport_size({"width":390,"height":844}); pa.screenshot(path="/tmp/rev_done.png")
    b.close()
print(f"{sum(res)}/{len(res)} đạt"); sys.exit(0 if all(res) else 1)
