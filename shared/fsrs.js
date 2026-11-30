/*FSRS-BEGIN (FSRS-6, chuyển từ py-fsrs của open-spaced-repetition; bản giống hệt nằm trong index.html)*/
const FSRS_W=[0.212,1.2931,2.3065,8.2956,6.4133,0.8334,3.0194,0.001,1.8722,0.1666,0.796,1.4835,0.0614,0.2629,1.6483,0.6014,1.8729,0.5425,0.0912,0.0658,0.1542];
/* Thẻ: {st:1 học|2 ôn|3 học lại, sp:bước, s:độ bền (ngày), d:độ khó 1–10, lr:lần ôn cuối (ms), due:hạn (ms)}. Điểm: 1 Sai, 2 Khó, 3 Được, 4 Dễ */
const fsrsMake=(o={})=>{
  const w=o.w||FSRS_W,R0=o.retention||0.9,LS=o.learn||[60e3,600e3],RS=o.relearn||[600e3],MAXI=o.maxIvl||36500;
  const DECAY=-w[20],FACTOR=Math.pow(0.9,1/DECAY)-1;
  const days=o.days||((a,b)=>Math.floor((b-a)/864e5));
  const clampD=d=>Math.min(Math.max(d,1),10),clampS=s=>Math.max(s,0.001);
  const initS=g=>clampS(w[g-1]);
  const initD=(g,c)=>{const d=w[4]-Math.exp(w[5]*(g-1))+1;return c?clampD(d):d};
  const R=(c,now)=>{if(c.lr==null||c.s==null)return 0;const t=Math.max(0,days(c.lr,now));return Math.pow(1+FACTOR*t/c.s,DECAY)};
  const ivl=s=>Math.min(Math.max(Math.round(s/FACTOR*(Math.pow(R0,1/DECAY)-1)),1),MAXI);
  const shortS=(s,g)=>{let inc=Math.exp(w[17]*(g-3+w[18]))*Math.pow(s,-w[19]);if(g>=2)inc=Math.max(inc,1);return clampS(s*inc)};
  const nextD=(d,g)=>{const dd=-(w[6]*(g-3)),a2=d+(10-d)*dd/9;return clampD(w[7]*initD(4,false)+(1-w[7])*a2)};
  const forgetS=(d,s,r)=>Math.min(w[11]*Math.pow(d,-w[12])*(Math.pow(s+1,w[13])-1)*Math.exp((1-r)*w[14]),s/Math.exp(w[17]*w[18]));
  const recallS=(d,s,r,g)=>s*(1+Math.exp(w[8])*(11-d)*Math.pow(s,-w[9])*(Math.exp((1-r)*w[10])-1)*(g===2?w[15]:1)*(g===4?w[16]:1));
  const nextS=(d,s,r,g)=>clampS(g===1?forgetS(d,s,r):recallS(d,s,r,g));
  const review=(c0,g,now)=>{
    const c={st:1,sp:0,s:null,d:null,lr:null,due:null,...c0};
    const ds=c.lr!=null?days(c.lr,now):null;
    let next;   // ms nếu là bước ngắn, hoặc {days} nếu là lịch theo ngày
    const memo=(stepCard)=>{
      if(c.s==null||c.d==null){c.s=initS(g);c.d=initD(g,true);return}
      if(ds!=null&&ds<1){c.s=shortS(c.s,g);if(stepCard)c.d=nextD(c.d,g);return}
      c.s=nextS(c.d,c.s,R(c,now),g);if(stepCard)c.d=nextD(c.d,g);
    };
    const steps=(S)=>{
      if(!S.length||(c.sp>=S.length&&g>=2)){c.st=2;c.sp=null;return {days:ivl(c.s)}}
      if(g===1){c.sp=0;return S[0]}
      if(g===2){return c.sp===0&&S.length===1?S[0]*1.5:c.sp===0?(S[0]+S[1])/2:S[c.sp]}
      if(g===3){if(c.sp+1===S.length){c.st=2;c.sp=null;return {days:ivl(c.s)}}c.sp++;return S[c.sp]}
      c.st=2;c.sp=null;return {days:ivl(c.s)};
    };
    if(c.st===1){memo(true);next=steps(LS)}
    else if(c.st===2){
      if(ds!=null&&ds<1)c.s=shortS(c.s,g);else c.s=nextS(c.d,c.s,R(c,now),g);
      c.d=nextD(c.d,g);
      if(g===1){if(!RS.length)next={days:ivl(c.s)};else{c.st=3;c.sp=0;next=RS[0]}}
      else next={days:ivl(c.s)};
    }else{memo(true);next=steps(RS)}
    c.due=typeof next==="number"?now+next:now+next.days*864e5;
    c.ivl=typeof next==="number"?0:next.days;
    c.lr=now;
    return c;
  };
  return {review,R,ivl,initS,initD};
};
/*FSRS-END*/
