# 效能分析

| 目錄 | 內容 | 報告 |
|---|---|---|
| `Nsight/witcher3/` | 巫師3 次世代版（DX12）：Graphics Capture 重播拆解一幀；12-09 與 12-12（aa 專案，5 個場景）的 GPU Trace | `report/index.html`（兩個分頁）、`witcher3_分析報告.md`、`文章補充_1080p_GPU瓶頸.md` |
| `RenderDoc/renderdoc_20260523/` | 2D 戰場原型：格線烘焙開／關的比較 | `分析報告.md` |
| `RenderDoc/`（根目錄） | 從 games repo 搬來的抓幀：HSLR 戰棋（`hslr*.rdc`）、3D 二次元角色（`girl.rdc`）、NoggiSdf、framework；說明與工具用法見 `RenderDoc/README.md` | `RenderDoc/docs/`（3 份分析） |
| `RenderDoc/sp1-perf.rdc` | Super1 第一關（Level001）打包版一幀，2026-12-08 | `RenderDoc/sp1-perf/分析報告.md` |

- 12-12 的 5 份 GPU Trace 原檔仍在 `C:\Users\joker0820\Documents\NVIDIA Nsight Graphics\`（`aa/aa.ngfx-proj` 指向那裡）。
- 報告產生腳本在 `Nsight/witcher3/report/tools/`。
- RenderDoc MCP 執行檔仍在 `D:\Git\games\renderDoc\renderdoc-mcp\`（`~/.claude.json` 指向那裡）；`tools/renderdoc/` 腳本在 games repo。
