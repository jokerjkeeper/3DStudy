"""qrenderdoc 內建 Python：報告用的補充資料。
- compute dispatch 的 shader 反組譯與綁定、UAV 輸出圖
- 指定事件的 RT / 深度圖
- quad overdraw 疊圖
- 陰影 draw 的 viewport 偏移（判斷 cascade）
"""
import json, os, traceback
import renderdoc as rd

CAP, OUT = os.environ["RD_CAPTURE"], os.environ["RD_OUT"]
IMG = os.path.join(OUT, "img"); os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "extract_log.txt"), "w", encoding="utf-8")
def log(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()

DISPATCH = [6797, 6809, 6821]
RTS = [("final", 7616, 0), ("scene_only", 6082, 0), ("with_char", 6548, 0), ("with_outline", 6729, 0),
       ("normal", 6729, 1), ("after_ss", 6842, 0), ("half_6864", 6864, 0), ("after_trans", 7336, 0),
       ("taa_7361", 7361, 0), ("mask_7378", 7378, 0), ("prefilter", 7420, 0), ("bloom_up", 7532, 0),
       ("comp", 7558, 0), ("ui", 7581, 0), ("lut", 2572, 0), ("probe24", 24, 0)]
DEPTHS = [("shadow_main", 2191), ("shadow_add", 2571), ("depth_main", 6729)]
OVERDRAW = [("od_scene", 6082), ("od_all", 6729), ("od_trans", 7336)]

def save(ctrl, resid, path, blackwhite=None):
    ts = rd.TextureSave(); ts.resourceId = resid; ts.destType = rd.FileType.PNG; ts.mip = 0
    ts.slice.sliceIndex = 0; ts.sample.mapToArray = False; ts.sample.sampleIndex = 0
    ts.alpha = rd.AlphaMapping.Discard
    if blackwhite:
        ts.comp.blackPoint, ts.comp.whitePoint = blackwhite
    return ctrl.SaveTexture(ts, path)

def main():
    cap = rd.OpenCaptureFile(); cap.OpenFile(CAP, "", None)
    st, ctrl = cap.OpenCapture(rd.ReplayOptions(), None); log("capture", st)
    names = {int(r.resourceId): r.name for r in ctrl.GetResources()}
    texs = {int(t.resourceId): t for t in ctrl.GetTextures()}
    info = {"dispatch": {}, "shadow_vp": []}
    tgt = ctrl.GetDisassemblyTargets(True)[0]
    for eid in DISPATCH:
        try:
            ctrl.SetFrameEvent(eid, True)
            p = ctrl.GetPipelineState()
            refl = p.GetShaderReflection(rd.ShaderStage.Compute)
            sid = int(p.GetShader(rd.ShaderStage.Compute))
            txt = ctrl.DisassembleShader(p.GetComputePipelineObject(), refl, tgt)
            open(os.path.join(OUT, "cs_%d_%d.txt" % (eid, sid)), "w", encoding="utf-8").write(txt)
            ro = [(int(u.descriptor.resource), names.get(int(u.descriptor.resource), "")) for u in p.GetReadOnlyResources(rd.ShaderStage.Compute) if int(u.descriptor.resource)]
            rw = [(int(u.descriptor.resource), names.get(int(u.descriptor.resource), "")) for u in p.GetReadWriteResources(rd.ShaderStage.Compute) if int(u.descriptor.resource)]
            info["dispatch"][eid] = {"shader": sid, "name": names.get(sid, ""), "entry": refl.entryPoint if refl else "",
                                     "threads": list(refl.dispatchThreadsDimension) if refl else [], "ro": ro, "rw": rw,
                                     "cb": [[v.name for v in cb.variables][:40] for cb in refl.constantBlocks] if refl else []}
            for i, (r, n) in enumerate(rw):
                if r in texs:
                    save(ctrl, texs[r].resourceId, os.path.join(IMG, "cs_%d_uav%d.png" % (eid, i)))
            log("dispatch ok", eid)
        except Exception:
            log("dispatch", eid, traceback.format_exc())
    for name, eid, idx in RTS:
        try:
            ctrl.SetFrameEvent(eid, True)
            res = ctrl.GetPipelineState().GetOutputTargets()[idx].resource
            log(name, save(ctrl, res, os.path.join(IMG, name + ".png")))
        except Exception:
            log(name, traceback.format_exc())
    for name, eid in DEPTHS:
        try:
            ctrl.SetFrameEvent(eid, True)
            res = ctrl.GetPipelineState().GetDepthTarget().resource
            log(name, save(ctrl, res, os.path.join(IMG, name + ".png")))
        except Exception:
            log(name, traceback.format_exc())
    # shadow viewport offsets
    def walk(l):
        for a in l:
            yield a
            yield from walk(a.children)
    for a in walk(ctrl.GetRootActions()):
        if (a.flags & rd.ActionFlags.Drawcall) and 66 <= a.eventId <= 2571:
            ctrl.SetFrameEvent(a.eventId, False)
            v = ctrl.GetD3D11PipelineState().rasterizer.viewports[0]
            info["shadow_vp"].append([a.eventId, v.x, v.y, v.width, v.height, a.numIndices])
    json.dump(info, open(os.path.join(OUT, "extract.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # overdraw overlays
    try:
        out = ctrl.CreateOutput(rd.CreateHeadlessWindowingData(1920, 1080), rd.ReplayOutputType.Texture)
        for name, eid in OVERDRAW:
            try:
                ctrl.SetFrameEvent(eid, True)
                res = ctrl.GetPipelineState().GetOutputTargets()[0].resource
                disp = rd.TextureDisplay(); disp.resourceId = res
                disp.overlay = rd.DebugOverlay.QuadOverdrawPass
                out.SetTextureDisplay(disp); out.Display()
                ov = out.GetDebugOverlayTexID()
                # 原始值 = 每個 quad 被 shade 的次數；存成 float 方便離線上色
                ts = rd.TextureSave(); ts.resourceId = ov; ts.destType = rd.FileType.EXR; ts.mip = 0
                log(name, ctrl.SaveTexture(ts, os.path.join(IMG, name + ".exr")))
                disp.overlay = rd.DebugOverlay.QuadOverdrawDraw
                out.SetTextureDisplay(disp); out.Display()
                ts.resourceId = out.GetDebugOverlayTexID()
                log(name + "_draw", ctrl.SaveTexture(ts, os.path.join(IMG, name + "_draw.exr")))
            except Exception:
                log(name, traceback.format_exc())
        out.Shutdown()
    except Exception:
        log("overdraw", traceback.format_exc())
    log("done")
    ctrl.Shutdown(); cap.Shutdown()

try:
    main()
except Exception:
    log(traceback.format_exc())
finally:
    LOG.close(); os._exit(0)
