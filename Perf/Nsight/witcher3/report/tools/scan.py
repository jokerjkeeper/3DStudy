import json,sys
sys.argv=['q']; from q import send
def tool(name,args):
    r=send({"tool":name,"args":args}); res=r.get("result",r)
    out=res.get("structuredContent")
    if out is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]
        out=json.loads(t[0]) if t else res
    return out
f=json.load(open('flat.json'))
tim={e['event_index']:e['gpu_duration_ns'] for e in json.load(open('timings_full.json',encoding='utf-8'))['events'] if e.get('has_gpu_timing')}
work=[x for x in f if x['function_id'].endswith(('DrawIndexedInstanced','DrawInstanced','Dispatch'))]
# sample: first work after each OMSetRenderTargets / SetPipelineState? use OMSet + every dispatch
targets=set()
last_om=None
for x in f:
    fid=x['function_id']
    if fid.endswith('OMSetRenderTargets'): last_om=x['event_index']
    elif fid.endswith(('DrawIndexedInstanced','DrawInstanced')) and last_om is not None:
        targets.add(x['event_index']); last_om=None
    elif fid.endswith('Dispatch'): targets.add(x['event_index'])
out={}
for i,ev in enumerate(sorted(targets)):
    s=tool("graphics_debugging_replay.get_api_inspector_state",{"event_index":ev})
    o=s.get('output_state',{}); r=s.get('raster_state',{})
    out[ev]={"atts":[{"t":a.get('target'),"img":a.get('image_view',{}).get('image'),"fmt":a.get('image_view',{}).get('format'),"raw":(None if a.get('image_view',{}).get('image') else a),"name":a.get('name'),"layer":a.get('image_view',{}).get('base_array_layer')} for a in o.get('attachments',[])],
             "vp":(r.get('viewport_description',{}).get('viewports') or [{}])[0],
             "bias":r.get('rasterizer_description',{}).get('depth_bias'),
             "shaders":[b['id']['stage']+':'+str(b['id']['replay_shader_id']) for b in s.get('shader_state',{}).get('bound_shaders',[])],
             "depth":o.get('depth_stencil_state',{}) and {k:v for k,v in o.get('depth_stencil_state',{}).items() if k in('depth_test_enable','depth_write_enable','stencil_test_enable')}}
json.dump({"targets":out,"timing":tim},open('scan.json','w'))
print(len(out))
