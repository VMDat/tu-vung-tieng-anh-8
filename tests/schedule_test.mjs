// Lịch ôn theo ý bé (node tests/schedule_test.mjs)
import fs from "node:fs";
const src=fs.readFileSync(new URL("../shared/schedule.js",import.meta.url),"utf8");
const {OFF,schedNew,schedReview}=new Function(src+";return {OFF,schedNew,schedReview}")();
let pass=0,fail=0;const ok=(n,c,i)=>{if(c)pass++;else{fail++;console.log("FAIL",n,JSON.stringify(i))}};
// 1. Ví dụ của bé: mỗi ngày học từ mới, ôn đúng hết các từ đến hạn
const cards={},log={};
for(let d=1;d<=40;d++){
  const due=Object.entries(cards).filter(([k,c])=>c.due>=0&&c.due<=d).map(([k])=>+k);
  log[d]=due.sort((a,b)=>a-b);
  for(const k of due)cards[k]=schedReview(cards[k],true,d,d);
  cards[d]=schedNew(d,d);                       // ngày d học (thuộc) nhóm từ "ngày d"
}
const exp=d=>[30,14,7,3,1].map(o=>d-o).filter(x=>x>=1);
ok("ví dụ của bé: ngày 2 ôn ngày 1",JSON.stringify(log[2])==="[1]",log[2]);
ok("ngày 3 ôn ngày 2",JSON.stringify(log[3])==="[2]",log[3]);
ok("ngày 4 ôn ngày 1 và ngày 3",JSON.stringify(log[4])==="[1,3]",log[4]);
ok("ngày 5 ôn ngày 2, 4",JSON.stringify(log[5])==="[2,4]",log[5]);
ok("ngày 6 ôn ngày 3, 5",JSON.stringify(log[6])==="[3,5]",log[6]);
let allOk=true;for(let d=2;d<=40;d++)if(JSON.stringify(log[d])!==JSON.stringify(exp(d)))allOk=false;
ok("ngày 2–40: luôn đúng mốc 1, 3, 7, 14, 30 ngày",allOk,Object.fromEntries(Object.entries(log).filter(([d,v])=>JSON.stringify(v)!==JSON.stringify(exp(+d)))));
ok("qua mốc 30 ngày: xong, nhớ lâu",cards[1].due===-1&&cards[1].k===5&&cards[1].r===5,cards[1]);
// 2. Gõ sai: mai ôn thêm, mốc giữ nguyên
let c=schedNew(0,0);c=schedReview(c,true,1,1);       // mốc 1 → tới mốc 3 (ngày 3)
ok("đúng ở mốc 1: hẹn ngày 3",c.due===3,c);
c=schedReview(c,false,3,3);
ok("sai ở mốc 3: hẹn ngày 4 (ôn thêm)",c.due===4&&c.l===1,c);
c=schedReview(c,true,4,4);
ok("ôn thêm đúng: quay về mốc 7 (ngày 7)",c.due===7,c);
c=schedReview(c,false,4,4);c=schedReview(c,false,5,5);
ok("sai liên tục: ngày nào cũng ôn thêm",c.due===6,c);
// 3. Bỏ lỡ nhiều ngày: ôn 1 lần cho các mốc đã qua, tới mốc kế tiếp
c=schedNew(0,0);c=schedReview(c,true,10,10);
ok("nghỉ tới ngày 10: tính qua mốc 1, 3, 7, hẹn mốc 14",c.due===14&&c.k===3,c);
c=schedReview(c,true,45,45);
ok("nghỉ tới ngày 45: xong luôn",c.due===-1,c);
console.log(`${pass}/${pass+fail} đạt`);process.exit(fail?1:0);
