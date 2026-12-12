import json,sys
sys.argv=['q']; from q import send
exec(open('seg.py',encoding='utf-8').read().split('out={}')[0])
def tool(n,a):
    r=send({"tool":n,"args":a}); res=r.get("result",r); o=res.get("structuredContent")
    if o is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]; o=json.loads(t[0]) if t else res
    return json.loads(o) if isinstance(o,str) else o
n="15_16_51"; R=json.load(open(f'aa/{n}.json')); f=R['frames'][1]
A=[a for a in R['actions']['Default'] if f['start_ns']<=a['s']<f['end_ns']]
X=[i for i,a in enumerate(A) if a['t']=='dispatch']; X=X[1:] if len(X)==38 else X
S=[(0,X[0]),(X[0],X[1]+1),(X[1]+1,X[2]),(X[2],X[4]+1),(X[4]+1,X[5]),(X[5],X[6]+1),(X[6]+1,X[8]+1),(X[8]+1,X[9]),(X[9],X[22]+1),(X[22]+1,X[27]),(X[27],X[33]+1),(X[33]+1,X[36]+1),(X[36]+1,len(A))]
names=SEGS[:12]+["Bloom＋調色＋UI＋輸出"]
rng=[(A[a]['s'], A[b-1]['s']+A[b-1]['d']) for a,b in S]
T=tool("gpu_trace.open_trace",{"path":"C:/Users/joker0820/Documents/NVIDIA Nsight Graphics/witcher3_2026_12_12_15_16_51.ngfx-gputrace"})["trace_id"]
SH=json.load(open(f'aa/sh_{n}.json'))['perf'][:12]
res={}
for si,(s,e) in enumerate(rng):
    for p in SH:
        r=tool("gpu_trace.get_shader_profile",{"trace_id":T,"query":"performance","device_index":0,"kind":"shader","shader_index":p['idx'],"range_selector":{"type":"time_range","start_ns":int(s),"end_ns":int(e)}})
        c=r.get("performance",{}).get("sample_count",0)
        if c: res.setdefault(p['hash'],{})[names[si]]=c
tool("gpu_trace.close_trace",{"trace_id":T})
for p in SH:
    d=res.get(p['hash'],{}); tot=sum(d.values()) or 1
    best=sorted(d.items(),key=lambda x:-x[1])[:2]
    print(p['type'],p['hash'][-6:],round(p['pct'],1),p['stalls'][:3],[(k,round(v/tot*100)) for k,v in best])
json.dump({"map":res,"top":SH},open('aa/shmap.json','w'),ensure_ascii=False)
