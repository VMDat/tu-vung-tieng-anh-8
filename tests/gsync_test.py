# Kiểm thử đồng bộ Google trên 2 "thiết bị" (2 trình duyệt riêng) với Worker thật + Google giả.
# Cần chạy trước: node tests/fake_env.mjs ; trang có WORKER_URL=http://localhost:8790 phục vụ ở cổng 8766.
import json,sys,urllib.request,time
from playwright.sync_api import sync_playwright
URL="http://localhost:8766/index.html"; KP="ta8-tien-do-v3"; res=[]
def ok(n,c,i=""): res.append(bool(c)); print(("PASS " if c else "FAIL ")+n+(" | "+str(i) if (i and not c) else ""))
def ls(pg): return pg.evaluate(f"JSON.parse(localStorage.getItem('{KP}')||'null')")
def tab(pg,t): pg.click(f'.tab[data-t="{t}"]'); pg.wait_for_timeout(250)
def get(u): return urllib.request.urlopen(u).read().decode()
def dump(): return [kv for kv in json.loads(get("http://localhost:8790/__dump")) if kv[0].startswith("g:")]
def gas(sub,email,cancel=0): get(f"http://localhost:8791/__as?sub={sub}&email={email}&cancel={cancel}")
def know(pg,n,yes=True):
    tab(pg,"flash")
    for i in range(n): pg.click("#fflip"); pg.wait_for_timeout(80); pg.click("#fyes" if yes else "#fno"); pg.wait_for_timeout(150)
def known(pg): return {k for k,v in (ls(pg) or {}).get("M",{}).items() if v>=1}
def wake(pg): pg.evaluate("Object.defineProperty(document,'visibilityState',{value:'visible',configurable:true});document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(1200)
def login(pg):
    pg.click("#glogin"); pg.wait_for_url("**/index.html*",timeout=8000); pg.wait_for_timeout(1500)
get("http://localhost:8790/__clear"); gas("1001","be@gmail.com")
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    def dev(name):
        ctx=b.new_context(); pg=ctx.new_page(); pg.on("pageerror",lambda e:errs.append(name+": "+str(e)))
        reqs=[]; pg.on("request",lambda r: reqs.append(r.url) if ":8790" in r.url or ":8791" in r.url else None)
        pg.goto(URL); pg.wait_for_timeout(700); return ctx,pg,reqs
    cph,ph,rph=dev("phone"); cip,ip,rip=dev("ipad")
    ok("G1 có nút Đăng nhập Google",ph.locator("#glogin").is_visible())
    ok("G1b chưa đăng nhập thì trang không gọi máy chủ nào",not rph,rph)
    # điện thoại học trước, rồi đăng nhập
    know(ph,3); kp=known(ph)
    login(ph)
    ok("G2 đăng nhập xong quay lại trang, hiện email",ph.locator("#gout").is_visible() and "be@gmail.com" in ph.inner_text("#synctxt"),ph.inner_text("#synctxt"))
    ok("G2b địa chỉ trang không còn chứa mã phiên",ph.evaluate("location.hash")=="",ph.evaluate("location.hash"))
    ok("G2c tiến độ trước khi đăng nhập vẫn còn",known(ph)==kp)
    d=dump(); vals=" ".join(v for k,v in d)
    ok("G3 cloud có đúng 1 bản ghi cho tài khoản",len(d)==1 and d[0][0].startswith("g:"),[k for k,v in d])
    ok("G3b dữ liệu trên cloud đã mã hoá, không có email hay từ vựng",'"M"' not in vals and "be@gmail" not in vals and "1001" not in d[0][0] and not any(w.split(":")[1] in vals for w in kp),vals[:100])
    # iPad học từ khác rồi đăng nhập cùng Gmail
    tab(ip,"flash"); ip.click("#fshuf"); ip.wait_for_timeout(200)
    know(ip,2); ki=known(ip)
    login(ip)
    ok("G4 iPad đăng nhập: có từ của cả 2 máy (gộp theo từng từ)",known(ip)==kp|ki and len(kp|ki)>len(kp),(len(kp),len(ki),len(known(ip))))
    wake(ph)
    ok("G5 điện thoại mở lại app: nhận từ học trên iPad",known(ph)==kp|ki,(len(known(ph)),len(kp|ki)))
    # tự đồng bộ sau khi học (chờ 5 giây)
    tab(ip,"speak"); ip.evaluate("document.querySelector('#kplay').hidden=false"); ip.click('[data-self="95"]'); ip.wait_for_timeout(6500)
    wake(ph)
    ok("G6 iPad luyện nói → tự đồng bộ, điện thoại thấy điểm 95",95 in (ls(ph)["sp"] or {}).values(),ls(ph)["sp"])
    # xung đột: cùng một từ, máy sau đánh "chưa nhớ" thì thắng
    word=sorted(kp)[0]
    # iPad lưu "chưa nhớ" cho từ này sau điện thoại (sửa bản lưu của iPad rồi mở lại trang, như khi bé đánh dấu)
    ip.evaluate(f"""(()=>{{const d=JSON.parse(localStorage.getItem('{KP}'));const n=Date.now();d.M['{word}']=0;d.ts['M:{word}']=n;d.t=n;localStorage.setItem('{KP}',JSON.stringify(d))}})()""")
    ip.reload(); ip.wait_for_timeout(1500); wake(ph)
    ok("G7 cùng một từ: lần đánh dấu sau cùng (chưa nhớ) được giữ",ls(ph)["M"].get(word)==0,ls(ph)["M"].get(word))
    # rời app: gửi ngay không cần chờ 5 giây
    know(ph,1); n_before=len(known(ph))
    ph.evaluate("Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'))"); ph.wait_for_timeout(1000)
    wake(ip)
    ok("G8 rời app ngay sau khi học: iPad vẫn nhận được",len(known(ip))==n_before,(len(known(ip)),n_before))
    # mất mạng rồi có mạng
    cip.set_offline(True); know(ip,1); ip.wait_for_timeout(6000)
    ok("G9 mất mạng: vẫn lưu trên máy, báo chưa đồng bộ","Chưa đồng bộ" in ip.inner_text("#sync"),ip.inner_text("#sync"))
    cip.set_offline(False); ip.evaluate("window.dispatchEvent(new Event('online'))"); ip.wait_for_timeout(1500)
    ok("G9b có mạng lại: tự đồng bộ","Đã đồng bộ" in ip.inner_text("#sync"),ip.inner_text("#sync"))
    # xoá tiến độ lan sang máy kia
    ip.click("#reset"); ip.click("#reset"); ip.wait_for_timeout(6500); wake(ph)
    ok("G10 xoá tiến độ trên iPad: điện thoại cũng trống, không hồi sinh",ls(ph)["M"]=={} and ls(ph)["sp"]=={},(len(ls(ph)["M"]),ls(ph)["sp"]))
    know(ph,2); ph.wait_for_timeout(6500); wake(ip)
    ok("G10b học lại sau khi xoá: đồng bộ bình thường",len(known(ip))==2,len(known(ip)))
    # phiên bị sửa → hết hạn
    ip.evaluate("localStorage.setItem('ta8-g-token','abc.def')"); ip.reload(); ip.wait_for_timeout(1500)
    ok("G11 mã phiên giả/hỏng: báo đăng nhập lại, bỏ mã phiên","đăng nhập lại" in ip.inner_text("#sync") and ip.evaluate("localStorage.getItem('ta8-g-token')") is None,ip.inner_text("#sync"))
    # email không được phép
    gas("2002","nguoila@gmail.com"); cx,px,rx=dev("stranger"); login(px)
    ok("G12 Gmail lạ không được đăng nhập","chưa được phép" in px.inner_text("#sync") and px.evaluate("localStorage.getItem('ta8-g-token')") is None,px.inner_text("#sync"))
    ok("G12b Gmail lạ không tạo dữ liệu trên cloud",len(dump())==1)
    # huỷ đăng nhập
    gas("1001","be@gmail.com",1); login(px)
    ok("G13 bấm huỷ ở Google: báo đã huỷ","huỷ" in px.inner_text("#sync"),px.inner_text("#sync"))
    # email viết hoa trong danh sách vẫn được
    gas("3003","ba@gmail.com"); login(px)
    ok("G14 Gmail phụ huynh (khác hoa thường) đăng nhập được, dữ liệu riêng",px.locator("#gout").is_visible() and len(dump())==2,(px.inner_text("#sync"),len(dump())))
    # đăng xuất
    gas("1001","be@gmail.com",0)
    m=ls(ph)["M"]; ph.click("#gout"); ph.wait_for_timeout(300)
    ok("G15 đăng xuất: bỏ mã phiên, giữ tiến độ trên máy",ph.evaluate("localStorage.getItem('ta8-g-token')") is None and ls(ph)["M"]==m and ph.locator("#glogin").is_visible())
    rph.clear(); know(ph,1); ph.wait_for_timeout(6000)
    ok("G15b sau đăng xuất: không gửi gì lên máy chủ",not rph,rph)
    # xoá dữ liệu cloud
    login(ph); ph.click("#gdel"); ph.wait_for_timeout(200)
    ok("G16 nút xoá cloud cần bấm 2 lần",len(dump())==2)
    ph.click("#gdel"); ph.wait_for_timeout(800)
    ok("G16b bấm lần 2: xoá bản ghi của bé trên cloud và đăng xuất",len(dump())==1 and ph.locator("#glogin").is_visible(),len(dump()))
    # kiểm tra trực tiếp máy chủ
    def call(path,method="GET",origin="http://localhost:8766",auth=None,body=None):
        h={"Origin":origin}
        if auth: h["Authorization"]="Bearer "+auth
        rq=urllib.request.Request("http://localhost:8790"+path,data=body,method=method,headers=h)
        try: return urllib.request.urlopen(rq).status
        except urllib.error.HTTPError as e: return e.code
    ok("G17 trang lạ gọi máy chủ: bị từ chối",call("/me/progress",origin="http://evil.example")==403)
    ok("G17b không có phiên: bị từ chối",call("/me/progress")==401)
    ok("G17c phiên giả mạo chữ ký: bị từ chối",call("/me/progress",auth="eyJrIjoicyIsInUiOiIwMDAwIiwieCI6OTk5OTk5OTk5OTk5OX0.AAAA")==401)
    st=urllib.request.urlopen(urllib.request.Request("http://localhost:8790/auth/callback?code=x&state=bad"))
    ok("G18 gọi thẳng callback với state giả: bị từ chối","gerr=state" in st.url,st.url)
    ok("G19 không có lỗi JS",not errs,errs)
    b.close()
print(f"{sum(res)}/{len(res)} đạt"); sys.exit(0 if all(res) else 1)
