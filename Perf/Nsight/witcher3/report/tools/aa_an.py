import json,sys,base64,collections
sys.argv=['q']; from q import send
def tool(n,a):
    r=send({"tool":n,"args":a}); res=r.get("result",r); o=res.get("structuredContent")
    if o is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]; o=json.loads(t[0]) if t else res
    return json.loads(o) if isinstance(o,str) else o
D="C:/Users/joker0820/Documents/NVIDIA Nsight Graphics/"
names=["15_03_38","15_04_19","15_08_22","15_16_51","15_24_28"]
MET={0:"gr",3:"sm",5:"l2",6:"vram",8:"world",9:"screen",29:"l2hit",10:"fe",37:"cs_sync",38:"cs_async",59:"draws",39:"dispatches",67:"gpc_mhz",112:"st_long",113:"st_short",110:"st_wait",116:"st_tex",105:"st_imc",75:"pix_warps",76:"cs_warps",74:"vtg_warps"}
SUB={67:0,59:0,39:0,112:1,113:1,110:1,116:1,105:1,75:1,76:1,74:1}
out={}
for n in names:
    path=D+f"witcher3_2026_12_12_{n}.ngfx-gputrace"
    o=tool("gpu_trace.open_trace",{"path":path}); T=o["trace_id"]; R={"info":o["trace_info"]}
    s=tool("gpu_trace.get_trace_info",{"trace_id":T,"query":"screenshots","include_data":True})
    for i,rec in enumerate(s.get("records",[])):
        b=rec.get("data") or rec.get("image_data") or rec.get("base64")
        if not b:
            for k,v in rec.items():
                if isinstance(v,str) and len(v)>1000: b=v
        if b: open(f"aa/shot_{n}.png","wb").write(base64.b64decode(b))
        R["shot_meta"]={k:v for k,v in rec.items() if not (isinstance(v,str) and len(v)>1000)}
    fr=tool("gpu_trace.get_timeline_structure",{"trace_id":T,"query":"frames"})["records"]
    R["frames"]=[f["time_range"] for f in fr]
    q=tool("gpu_trace.get_timeline_structure",{"trace_id":T,"query":"queues","device_index":0})["records"]
    R["queues"]=q
    # metrics per frame + whole
    R["metrics"]=[]
    ranges=[f["time_range"] for f in fr]+[{"start_ns":0,"end_ns":o["trace_info"]["trace_time_range"]["end_ns"]}]
    for rg in ranges:
        m={}
        for idx,key in MET.items():
            try:
                v=tool("gpu_trace.get_metric_data",{"trace_id":T,"query":"value","metric_index":idx,"sub_metric_index":SUB.get(idx,0),"range_selector":{"type":"time_range","start_ns":rg["start_ns"],"end_ns":rg["end_ns"]}})
                m[key]=v.get("value")
            except Exception as e: m[key]=None
        R["metrics"].append(m)
    # actions per queue
    R["actions"]={}
    for qq in q:
        acts=[];off=0
        while True:
            a=tool("gpu_trace.get_timeline_events",{"trace_id":T,"query":"queue_ranges","device_index":0,"queue_index":qq["queue_index"],"limit":10000,"offset":off})
            acts+= [{"i":x["action_index"],"n":x["name"],"t":x["type"],"s":x["time_range"]["start_ns"],"d":x["time_range"]["duration_ns"],"b":x.get("batch_count")} for x in a["records"]]
            if not a.get("records_truncated") and len(a["records"])<10000: break
            off+=10000
        R["actions"][qq["name"]]=acts
    try:
        h=tool("gpu_trace.get_shader_profile",{"trace_id":T,"query":"hotspots_global","device_index":0,"range_selector":{"type":"time_range","start_ns":0,"end_ns":o["trace_info"]["trace_time_range"]["end_ns"]}})
        R["hot"]=h
    except Exception as e: R["hot"]=repr(e)
    tool("gpu_trace.close_trace",{"trace_id":T})
    json.dump(R,open(f"aa/{n}.json","w"))
    m=R["metrics"][-1]
    print(n, "frames",[round(f['duration_ns']/1e6,1) for f in R['frames']], "queues",[(x['name'],x['action_count']) for x in q], {k:(round(v,1) if isinstance(v,(int,float)) else v) for k,v in m.items()})
