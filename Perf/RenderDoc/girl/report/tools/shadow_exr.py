"""qrenderdoc 內建 Python：把陰影圖以浮點 EXR 匯出（RD_JOBS = resId:eid;...）。"""
import os, traceback
import renderdoc as rd
CAP, OUT = os.environ["RD_CAPTURE"], os.environ["RD_OUT"]
LOG = open(os.path.join(OUT, "shadow_log.txt"), "w")
try:
    cap = rd.OpenCaptureFile(); cap.OpenFile(CAP, "", None)
    st, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    texs = {int(t.resourceId): t.resourceId for t in ctrl.GetTextures()}
    for job in os.environ["RD_JOBS"].split(";"):
        rid, eid = map(int, job.split(":"))
        ctrl.SetFrameEvent(eid, True)
        ts = rd.TextureSave(); ts.resourceId = texs[rid]; ts.destType = rd.FileType.EXR; ts.mip = 0
        LOG.write("%s %s\n" % (job, ctrl.SaveTexture(ts, os.path.join(OUT, "tex_%d.exr" % rid))))
    ctrl.Shutdown(); cap.Shutdown()
except Exception:
    LOG.write(traceback.format_exc())
finally:
    LOG.close(); os._exit(0)
