"""qrenderdoc 內建 Python：統計整幀 API 呼叫次數（含非 draw 事件），輸出 api.json。"""
import json, os, traceback, collections
import renderdoc as rd
CAP, OUT = os.environ["RD_CAPTURE"], os.environ["RD_OUT"]
LOG = open(os.path.join(OUT, "api_log.txt"), "w")
try:
    cap = rd.OpenCaptureFile(); cap.OpenFile(CAP, "", None)
    st, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    sf = ctrl.GetStructuredFile()
    cnt = collections.Counter(); per = []
    def rec(l):
        for a in l:
            for ev in a.events:
                ch = sf.chunks[ev.chunkIndex]
                cnt[ch.name] += 1
                per.append([ev.eventId, ch.name])
            rec(a.children)
    rec(ctrl.GetRootActions())
    json.dump({"hist": cnt.most_common(), "events": per}, open(os.path.join(OUT, "api.json"), "w"))
    LOG.write("ok %d\n" % sum(cnt.values()))
    ctrl.Shutdown(); cap.Shutdown()
except Exception:
    LOG.write(traceback.format_exc())
finally:
    LOG.close(); os._exit(0)
