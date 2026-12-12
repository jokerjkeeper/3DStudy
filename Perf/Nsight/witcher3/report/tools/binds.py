import json,sys
sys.argv=['q']; from q import send
def tool(n,a):
    r=send({"tool":n,"args":a}); res=r.get("result",r); o=res.get("structuredContent")
    if o is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]; o=json.loads(t[0]) if t else res
    return json.loads(o) if isinstance(o,str) else o
T=json.load(open('scan.json'))['targets']
out={}
for ev in sorted(T,key=int):
    for s in T[ev]['shaders']:
        st,sid=s.split(':')
        if st=='vertex': continue
        d=tool("graphics_debugging_replay.get_api_inspector_shader_state",{"event_index":int(ev),"bound_shader":{"index":0,"replay_shader_id":int(sid),"stage":st}})
        cb=[];srv=[];uav=[]
        for b in d.get('bindings',[]):
            for r in b.get('resources',[]):
                if b.get('type')=='CBV': cb.append(b.get('name'))
                elif 'image' in r:
                    im=r['image']; (uav if b.get('type')=='UAV' else srv).append((im.get('image'),im.get('format')))
        out[ev]={"stage":st,"sid":sid,"cb":sorted(set(cb)),"srv":srv,"uav":uav}
        print(ev,st,sid,sorted(set(cb))[:4],'UAV',[(h[-6:],f) for h,f in uav])
json.dump(out,open('binds.json','w'))
