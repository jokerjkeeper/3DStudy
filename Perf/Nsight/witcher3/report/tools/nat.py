"""Native-profile ngfx-mcp stdio client. Commands are read from a JSON-lines script file:
each line: {"tool": name, "args": {...}, "save": "file.json"} or {"read": uri, "save": "x.png"}"""
import json, subprocess, sys, base64, threading, queue, os
EXE=r"C:\Program Files\NVIDIA Corporation\Nsight Graphics 2026.4.1\host\windows-desktop-nomad-x64\ngfx-mcp.exe"
META={"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"cli","version":"1.0"},"io.modelcontextprotocol/clientCapabilities":{"elicitation":{}}}
class C:
    def __init__(s):
        s.p=subprocess.Popen([EXE,"--profile","native","--transport","stdio","--tool-discovery","flat-compact"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=open("nat_err.log","w"),bufsize=0)
        s.q=queue.Queue(); s.n=0
        threading.Thread(target=s._rd,daemon=True).start()
    def _rd(s):
        for line in s.p.stdout:
            line=line.strip()
            if line: s.q.put(json.loads(line))
    def req(s,method,params=None,timeout=600):
        s.n+=1; params=dict(params or {}); params["_meta"]=META
        msg={"jsonrpc":"2.0","id":s.n,"method":method,"params":params}
        s.p.stdin.write((json.dumps(msg)+"\n").encode()); s.p.stdin.flush()
        while True:
            r=s.q.get(timeout=timeout)
            if r.get("id")==s.n: return r
            print("NOTE",json.dumps(r)[:300],file=sys.stderr)
    def call(s,name,args,**kw): return s.req("tools/call",{"name":name,"arguments":args},**kw)
def text_of(r):
    res=r.get("result",{})
    if "structuredContent" in res: return res["structuredContent"]
    out=[c.get("text") for c in res.get("content",[]) if c.get("type")=="text"]
    try: return json.loads(out[0]) if len(out)==1 else out
    except Exception: return out or r
if __name__=="__main__":
    c=C()
    print(json.dumps(c.req("server/discover"))[:300])
    for line in open(sys.argv[1],encoding="utf-8"):
        line=line.strip()
        if not line or line.startswith("#"): continue
        cmd=json.loads(line)
        if "read" in cmd:
            r=c.req("resources/read",{"uri":cmd["read"]})
            for ct in r.get("result",{}).get("contents",[]):
                if "blob" in ct: open(cmd["save"],"wb").write(base64.b64decode(ct["blob"]))
                elif "text" in ct: open(cmd["save"],"w",encoding="utf-8").write(ct["text"])
            print("READ",cmd["read"],"->",cmd["save"]); continue
        r=c.call(cmd["tool"],cmd.get("args",{}))
        if r.get("result",{}).get("resultType")=="input_required" and cmd.get("approve"):
            res=r["result"]; print("INPUT_REQ",json.dumps(res)[:1500])
            resp={k:{"action":"accept","content":cmd["approve"]} for k in res.get("inputRequests",{})}
            r=c.req("tools/call",{"name":cmd["tool"],"arguments":cmd.get("args",{}),"inputResponses":resp,"requestState":res.get("requestState")})
        out=json.dumps(r,ensure_ascii=False)
        if cmd.get("save"): open(cmd["save"],"w",encoding="utf-8").write(out)
        print(cmd["tool"],"=>",out[:cmd.get("show",600)])
    c.p.terminate()
