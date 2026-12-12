import json,sys
sys.argv=['q']; from q import send
def tool(n,a):
    r=send({"tool":n,"args":a}); res=r.get("result",r); o=res.get("structuredContent")
    if o is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]; o=json.loads(t[0]) if t else res
    return json.loads(o) if isinstance(o,str) else o
D="C:/Users/joker0820/Documents/NVIDIA Nsight Graphics/"
for n in ["15_04_19","15_08_22","15_16_51","15_24_28"]:
    T=tool("gpu_trace.open_trace",{"path":D+f"witcher3_2026_12_12_{n}.ngfx-gputrace"})["trace_id"]
    st=tool("gpu_trace.get_shader_catalog",{"trace_id":T,"query":"stall_reason_types","device_index":0})
    stn={r.get("type_index"):r.get("name") for r in st.get("records",[])}
    cat=tool("gpu_trace.get_shader_catalog",{"trace_id":T,"query":"shaders","device_index":0,"limit":5000})["records"]
    perf=[]
    for s in cat:
        p=tool("gpu_trace.get_shader_profile",{"trace_id":T,"query":"performance","device_index":0,"kind":"shader","shader_index":s["shader_index"]}).get("performance",{})
        if p.get("sample_count"):
            perf.append({"idx":s["shader_index"],"type":s["type"],"hash":s.get("shader_module_hash"),"pct":p["percent_of_total"],"n":p["sample_count"],
                         "stalls":[(stn.get(x["type_index"],x["type_index"]),round(x["percent_of_scope"],1)) for x in p.get("stall_reasons",[])[:4]]})
    perf.sort(key=lambda x:-x["pct"])
    un=tool("gpu_trace.get_shader_profile",{"trace_id":T,"query":"performance","device_index":0,"kind":"unattributed"}).get("performance",{})
    # metric samples GR(0) & SM(3)
    ser={}
    for idx in (0,3,5):
        allv=[];off=0
        while True:
            r=tool("gpu_trace.get_metric_data",{"trace_id":T,"query":"samples","metric_index":idx,"sub_metric_index":0,"limit":10000,"offset":off})
            recs=r.get("records") or r.get("samples") or []
            allv+=recs
            if len(recs)<10000: break
            off+=10000
        ser[idx]=allv
    json.dump({"stall_names":stn,"perf":perf[:40],"unattr":un,"total_types":{t:sum(p["pct"] for p in perf if p["type"]==t) for t in set(p["type"] for p in perf)},"series":ser},open(f"aa/sh_{n}.json","w"))
    tool("gpu_trace.close_trace",{"trace_id":T})
    print(n,len(cat),"top:",[(p["type"][:4],round(p["pct"],1),p["stalls"][:2]) for p in perf[:5]],"unattr",un.get("percent_of_total"),"series",{k:len(v) for k,v in ser.items()}, json.dumps(ser[0][:2])[:300])
