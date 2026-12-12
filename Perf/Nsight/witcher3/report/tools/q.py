"""usage: python q.py tool '{"a":1}' [save.json]  |  python q.py --read uri out  |  python q.py --raw method '{params}'"""
import json, socket, sys, base64
def send(cmd):
    s=socket.create_connection(("127.0.0.1",7690)); s.sendall((json.dumps(cmd)+"\n").encode()); s.shutdown(socket.SHUT_WR)
    buf=b""
    while True:
        d=s.recv(1<<20)
        if not d: break
        buf+=d
    return json.loads(buf)
if __name__=="__main__":
    if sys.argv[1]=="--read":
        r=send({"method":"resources/read","params":{"uri":sys.argv[2]}})
        for ct in r.get("result",{}).get("contents",[]):
            if "blob" in ct: open(sys.argv[3],"wb").write(base64.b64decode(ct["blob"]))
            else: open(sys.argv[3],"w",encoding="utf-8").write(ct.get("text",""))
        print("saved",sys.argv[3], str(r)[:300] if "error" in r else "")
        sys.exit()
    if sys.argv[1]=="--raw": r=send({"method":sys.argv[2],"params":json.loads(sys.argv[3])})
    else: r=send({"tool":sys.argv[1],"args":json.loads(sys.argv[2]) if len(sys.argv)>2 else {}})
    res=r.get("result",r)
    out=res.get("structuredContent")
    if out is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"] if isinstance(res,dict) else []
        out=t[0] if len(t)==1 else (t or res)
        try: out=json.loads(out)
        except Exception: pass
    if isinstance(res,dict) and res.get("resultType")=="input_required": out={"INPUT_REQUIRED":res}
    s=json.dumps(out,ensure_ascii=False,indent=1)
    if len(sys.argv)>3 and sys.argv[1]!="--raw": open(sys.argv[3],"w",encoding="utf-8").write(s); print("saved",len(s))
    else: print(s[:4000])
