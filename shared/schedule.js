/*SCHED-BEGIN (lịch ôn theo ý bé; bản giống hệt nằm trong index.html)*/
/* Ôn vào các mốc 1, 3, 7, 14, 30 ngày tính từ ngày thuộc. Sai thì ngày mai ôn thêm, các mốc vẫn giữ nguyên.
   Thẻ: {ld: ngày thuộc, k: số mốc đã qua, due: ngày ôn tới (-1 = đã xong, nhớ lâu), lr: lúc ôn cuối (ms), r: số lần ôn, l: số lần sai}.
   Ngày tính bằng số thứ tự ngày lịch (dayIdx). Bỏ lỡ mấy mốc thì lần ôn tới tính luôn cho các mốc đã qua. */
const OFF=[1,3,7,14,30];
const schedNew=(day,now)=>({ld:day,k:0,due:day+OFF[0],lr:now,r:0,l:0});
const schedReview=(c,ok,day,now)=>{
  const n={...c,r:(c.r|0)+1,l:(c.l|0)+(ok?0:1),lr:now};
  while(n.k<OFF.length&&n.ld+OFF[n.k]<=day)n.k++;
  n.due=!ok?day+1:n.k<OFF.length?n.ld+OFF[n.k]:-1;
  return n;
};
/*SCHED-END*/
