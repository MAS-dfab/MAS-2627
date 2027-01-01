# Stage 8e full check, off the canvas (2027-01-01). First argument(s): see the last lines; paths point to ~/simulation/office_v2_8e_*.
import json,sys,os,numpy as np
H=sys.argv[1]
for v in("bare","drops","cells","blades"):
    R={}
    for c in("0.1","0.5","0.7"):
        p=f"{H}/res_{v}_{c}.json"
        if os.path.exists(p):
            for s in json.load(open(p))["spaces"]: R.setdefault(s["name"][:8],[]).append([c]+[round(float(np.mean([r["t30"][b] for r in s["receivers"]])),2) for b in(2,3,4)]+[round(float(np.mean([r["iso"]["STI_overall"] for r in s["receivers"]])),2)])
    print(v); [print("  ",k,x) for k,x in R.items()]
