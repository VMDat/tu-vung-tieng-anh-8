// So bản FSRS viết bằng JS với kết quả kiểm thử chính thức của py-fsrs (node tests/fsrs_test.mjs)
import fs from "node:fs";
const src=fs.readFileSync(new URL("../shared/fsrs.js",import.meta.url),"utf8");
const {fsrsMake}=new Function(src+";return {fsrsMake}")();
let pass=0,fail=0;const ok=(n,c,i)=>{if(c)pass++;else{fail++;console.log("FAIL",n,JSON.stringify(i))}};
const F=fsrsMake();const t0=Date.UTC(2022,10,29,12,30);
// py-fsrs test_review_card: Good×6, Again×2, Good×5, mỗi lần ôn đúng hạn
let c={},t=t0,h=[];
for(const g of [3,3,3,3,3,3,1,1,3,3,3,3,3]){c=F.review(c,g,t);h.push(Math.floor((c.due-c.lr)/864e5));t=c.due}
ok("test_review_card: khoảng cách [0,2,11,46,163,498,0,0,2,4,7,12,21]",JSON.stringify(h)===JSON.stringify([0,2,11,46,163,498,0,0,2,4,7,12,21]),h);
// py-fsrs test_memo_state
c={};t=t0;
for(const [g,i] of [[1,0],[3,0],[3,1],[3,3],[3,8],[3,21]]){t+=i*864e5;c=F.review(c,g,t)}
ok("test_memo_state: S=53.62691",Math.abs(c.s-53.62691)<1e-4,c.s);
ok("test_memo_state: D=6.3574867",Math.abs(c.d-6.3574867)<1e-4,c.d);
// test_repeated_correct_reviews: Easy ×10 → D=1
c={};for(let i=0;i<10;i++)c=F.review(c,4,t0+i);
ok("Easy liên tục: D=1",c.d===1,c.d);
// R tại thời điểm ôn đúng hạn ≈ 0.9
c={};c=F.review(c,3,t0);c=F.review(c,3,c.due);const due=c.due;
ok("ôn đúng hạn: khả năng nhớ ≈ 90%",Math.abs(F.R(c,due)-0.9)<0.03,F.R(c,due));
console.log(`${pass}/${pass+fail} đạt`);process.exit(fail?1:0);
