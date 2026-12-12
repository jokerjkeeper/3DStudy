"""Keeps one native ngfx-mcp alive; serves JSON commands on 127.0.0.1:7690 (one JSON per connection)."""
import json, socket, base64, sys
from nat import C
c=C(); c.req("server/discover")
srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); srv.bind(("127.0.0.1",7690)); srv.listen(1)
print("ready",flush=True)
while True:
    conn,_=srv.accept(); data=b""
    while not data.endswith(b"\n"):
        chunk=conn.recv(65536)
        if not chunk: break
        data+=chunk
    try:
        cmd=json.loads(data)
        if cmd.get("method"): r=c.req(cmd["method"],cmd.get("params"),timeout=900)
        else: r=c.call(cmd["tool"],cmd.get("args",{}),timeout=900)
    except Exception as e: r={"error":repr(e)}
    conn.sendall(json.dumps(r,ensure_ascii=False).encode()); conn.close()
