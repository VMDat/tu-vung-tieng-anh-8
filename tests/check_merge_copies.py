# Kiểm tra bản mergeP trong index.html và worker/worker.js giống hệt shared/merge.js
import re,sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src=open(os.path.join(R,"shared/merge.js"),encoding="utf-8").read().strip()
bad=0
for f in ("index.html","worker/worker.js"):
    s=open(os.path.join(R,f),encoding="utf-8").read()
    if src not in s: print("KHÁC:",f); bad=1
    else: print("giống:",f)
fs=open(os.path.join(R,"shared/fsrs.js"),encoding="utf-8").read().strip()
if fs not in open(os.path.join(R,"index.html"),encoding="utf-8").read(): print("KHÁC: FSRS trong index.html"); bad=1
else: print("giống: FSRS trong index.html")
sys.exit(bad)
