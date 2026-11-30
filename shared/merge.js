/*MERGE-BEGIN (bản giống hệt nằm trong index.html và worker/worker.js; sửa ở đây rồi chạy tests/build.py)*/
const canon=v=>Array.isArray(v)?"["+v.map(canon).join(",")+"]":v&&typeof v==="object"?"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canon(v[k])).join(",")+"}":JSON.stringify(v);
/* Gộp 2 bản tiến độ: mỗi từ lấy thay đổi mới nhất (theo dấu thời gian từng từ), điểm nói lấy cao nhất,
   ngày học cộng dồn; mọi thứ cũ hơn lần “Xoá tiến độ” (rz) bị bỏ. Cài đặt (unit, tab…) lấy từ bản mới hơn. */
const mergeP=(a,b)=>{
  if(!b||typeof b!=="object")return a||null;if(!a||typeof a!=="object")return b;
  const ta=+a.t||0,tb=+b.t||0,n=tb>ta?b:a,o=n===a?b:a;
  const ra=+a.rz||0,rb=+b.rz||0,rz=Math.max(ra,rb),rzd=String((ra>=rb?a.rzd:b.rzd)||"");
  const ob=x=>x&&typeof x==="object"&&!Array.isArray(x)?x:{};
  const st=(P,k)=>{const v=ob(P.ts)[k];return typeof v==="number"?v:(+P.t||0)};
  const live=P=>(+P.t||0)>=rz;
  const M={},sp={},ts={};
  const aM=ob(a.M),bM=ob(b.M);
  for(const k of new Set([...Object.keys(aM),...Object.keys(bM)])){
    const xa=k in aM?st(a,"M:"+k):-1,xb=k in bM?st(b,"M:"+k):-1;
    const useB=xb>xa||(xb===xa&&bM[k]>aM[k]),x=useB?xb:xa;
    if(x<rz)continue;
    M[k]=useB?bM[k]:aM[k];ts["M:"+k]=x;
  }
  const aS=ob(a.sp),bS=ob(b.sp);
  for(const k of new Set([...Object.keys(aS),...Object.keys(bS)])){
    let v=null,x=-1;
    for(const [P,S] of [[a,aS],[b,bS]]){
      if(typeof S[k]!=="number")continue;
      const y=st(P,"S:"+k);if(y<rz)continue;
      if(v==null||S[k]>v||(S[k]===v&&y>x)){v=S[k];x=y}
    }
    if(v!=null){sp[k]=v;ts["S:"+k]=x}
  }
  const arr=x=>Array.isArray(x)?x:[];
  const days=[...new Set([...(live(a)?arr(a.days):[]),...(live(b)?arr(b.days):[])])].filter(d=>typeof d==="string"&&(!rzd||d>=rzd)).sort().slice(-400);
  const tests=[],seen=new Set();
  for(const P of [n,o])if(live(P))for(const t of arr(P.tests)){if(!t||typeof t.sc!=="number")continue;const q=canon(t);if(seen.has(q))continue;seen.add(q);tests.push(t)}
  tests.sort((x,y)=>String(y.d||"")<String(x.d||"")?-1:String(y.d||"")>String(x.d||"")?1:0);
  const mt={};
  for(const P of [a,b])if(live(P))for(const [k,v] of Object.entries(ob(P.mt)))if(typeof v==="number"&&(mt[k]==null||v<mt[k]))mt[k]=v;
  /* lịch ôn (thẻ FSRS) của từng từ: lấy bản có lần ôn gần nhất (vị trí 4 = thời điểm ôn) */
  const aC=ob(a.C),bC=ob(b.C),C={},okC=v=>Array.isArray(v)&&typeof v[4]==="number";
  for(const k of new Set([...Object.keys(aC),...Object.keys(bC)])){
    const x=okC(aC[k])?aC[k]:null,y=okC(bC[k])?bC[k]:null;
    const c=x&&y?(y[4]>x[4]||(y[4]===x[4]&&(y[6]|0)>(x[6]|0))?y:x):(x||y);
    if(c&&c[4]>=rz)C[k]=c;
  }
  return {...n,v:3,t:Math.max(ta,tb),rz,rzd,M,sp,ts,days,tests:tests.slice(0,20),mt,C};
};
/*MERGE-END*/
