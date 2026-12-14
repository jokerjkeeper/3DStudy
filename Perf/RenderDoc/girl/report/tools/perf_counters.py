"""qrenderdoc 內建 Python：量每個 action 的 GPU 時間與管線統計，輸出 perf.json。
用法：$env:RD_CAPTURE=...; $env:RD_OUT=...; qrenderdoc.exe --python perf_counters.py
"""
import json, os, traceback
import renderdoc as rd

CAP, OUT = os.environ["RD_CAPTURE"], os.environ["RD_OUT"]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "perf_log.txt"), "w", encoding="utf-8")
def log(*a):
    LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()

def main():
    cap = rd.OpenCaptureFile()
    log("open", cap.OpenFile(CAP, "", None))
    st, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    log("capture", st)
    sf = ctrl.GetStructuredFile()
    acts = []
    def rec(lst, path):
        for a in lst:
            name = a.GetName(sf)
            acts.append({"eid": a.eventId, "name": name, "flags": int(a.flags), "path": path,
                         "idx": a.numIndices, "inst": a.numInstances,
                         "disp": list(a.dispatchDimension)})
            rec(a.children, path + [name])
    rec(ctrl.GetRootActions(), [])
    log("actions", len(acts))

    avail = ctrl.EnumerateCounters()
    want = {rd.GPUCounter.EventGPUDuration: "gpu", rd.GPUCounter.SamplesPassed: "samples",
            rd.GPUCounter.VSInvocations: "vs", rd.GPUCounter.PSInvocations: "ps",
            rd.GPUCounter.CSInvocations: "cs", rd.GPUCounter.IAPrimitives: "prims",
            rd.GPUCounter.RasterizedPrimitives: "rast", rd.GPUCounter.RasterizerInvocations: "rinv"}
    use = [c for c in want if c in avail]
    log("counters", [want[c] for c in use])
    res = {}
    for run in range(3):
        r = ctrl.FetchCounters(use)
        for x in r:
            key = want[x.counter]
            d = res.setdefault(x.eventId, {})
            if key == "gpu":
                d.setdefault("gpu", []).append(x.value.d)
            elif run == 0:
                d[key] = x.value.u64
        log("run", run, len(r))
    for a in acts:
        d = res.get(a["eid"])
        if d:
            g = sorted(d.pop("gpu", [0]))
            a["gpu_ms"] = g[len(g)//2] * 1000.0
            a.update(d)

    texs = []
    for t in ctrl.GetTextures():
        texs.append({"id": int(t.resourceId), "w": t.width, "h": t.height, "d": t.depth, "arr": t.arraysize,
                     "mips": t.mips, "ms": t.msSamp, "fmt": str(t.format.Name()), "bytes": t.byteSize,
                     "flags": int(t.creationFlags)})
    bufs = [{"id": int(b.resourceId), "bytes": b.length, "flags": int(b.creationFlags)} for b in ctrl.GetBuffers()]
    names = {int(r.resourceId): r.name for r in ctrl.GetResources()}
    for t in texs: t["name"] = names.get(t["id"], "")
    json.dump({"actions": acts, "textures": texs, "buffers": bufs,
               "api": str(ctrl.GetAPIProperties().pipelineType)},
              open(os.path.join(OUT, "perf.json"), "w", encoding="utf-8"))
    log("done")
    ctrl.Shutdown(); cap.Shutdown()

try:
    main()
except Exception:
    log(traceback.format_exc())
finally:
    LOG.close(); os._exit(0)
