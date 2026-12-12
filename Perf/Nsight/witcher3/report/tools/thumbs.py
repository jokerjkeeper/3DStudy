import json,sys,base64
sys.argv=['q']; from q import send
def tool(n,a):
    r=send({"tool":n,"args":a}); res=r.get("result",r); o=res.get("structuredContent")
    if o is None:
        t=[x.get("text") for x in res.get("content",[]) if x.get("type")=="text"]; o=json.loads(t[0]) if t else res
    return json.loads(o) if isinstance(o,str) else o
F=json.load(open('full.json'))
L=[
("csm0",6846,"0007ca","depth",0),("csm1",6846,"0007ca","depth",1),("csm2",6846,"0007ca","depth",2),("csm3",6846,"0007ca","depth",3),
("terrain_shadow",6907,"006132","color",0),
("gb0",11360,"000fec","color",0),("gb1",11360,"001009","color",0),("gb2",11360,"001026","color",0),("gb3",11360,"001395","color",0),
("depth",11360,"000f22","depth",0),("stencil",11360,"000f22","stencil",0),
("local_shadow_atlas",11360,"0007a3","depth",0),("shadow_2048",11891,"002bc1","depth",0),
("ao",11409,"006146","color",0),("shadow_mask",11891,"0010f5","color",0),
("light_tiles",11925,"0010ca","color",0),("lit_tiled",11950,"000f78","color",0),("lit_all",12151,"000f78","color",0),
("scene_forward",13171,"000f5b","color",0),("ssr_raw",13225,"0012c0","color",0),("ssr_denoised",13304,"0060c1","color",0),
("scene_ssr",13337,"000f5b","color",0),("fsr_in",13461,"000f5b","color",0),("motion",13461,"001582","color",0),
("fsr_out",13514,"001158","color",0),("bloom640",13708,"00113b","color",0),("bloom1280",13745,"00113b","color",0),
("pre_lut",13745,"001158","color",0),("post_lut",13759,"001158","color",0),("final",13841,"000f12","color",0),
]
for name,ev,h,asp,layer in L:
    try:
        r=tool("graphics_debugging_replay.get_texture_thumbnail",{"event_index":ev,"image":F[h][0],"aspect":asp,"array_layer":layer,"max_width":1024,"max_height":1024})
        uri=r.get("resource_uri") or r.get("uri")
        rr=send({"method":"resources/read","params":{"uri":uri}})
        blob=[c["blob"] for c in rr.get("result",{}).get("contents",[]) if "blob" in c]
        open(f"img/{name}.png","wb").write(base64.b64decode(blob[0]))
        print(name,"ok",r.get("width"),r.get("height"))
    except Exception as e:
        print(name,"FAIL",repr(e)[:200], json.dumps(r)[:300] if 'r' in dir() else '')
