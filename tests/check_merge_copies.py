# Kiểm tra bản mergeP trong index.html và worker/worker.js giống hệt shared/merge.js
import re,sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(os.path.join(R,"shared/merge.js"),encoding="utf-8").read().strip()
bad=0
for f in ("index.html","worker/worker.js"):
    s=open(os.path.join(R,f),encoding="utf-8").read()
    if src not in s: print("KHÁC:",f); bad=1
    else: print("giống:",f)
sc=open(os.path.join(R,"shared/schedule.js"),encoding="utf-8").read().strip()
if sc not in open(os.path.join(R,"index.html"),encoding="utf-8").read(): print("KHÁC: lịch ôn trong index.html"); bad=1
else: print("giống: lịch ôn trong index.html")
sys.exit(bad)
