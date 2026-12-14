# RenderDoc 抓幀分析

用 RenderDoc 抓 GPU 的一幀，研究遊戲怎麼畫出畫面、效能花在哪裡、哪裡有浪費。

- 分析文件：
  - [`docs/a_rdc_frame_analysis.md`](docs/a_rdc_frame_analysis.md)（戰棋遊戲「勝敗條件」畫面，D3D12；效能與浪費）
  - [`docs/girl_rdc_toon_bloom.md`](docs/girl_rdc_toon_bloom.md)（3D 二次元角色，D3D11；卡通渲染、描邊、Bloom、DC 分配）
  - [`girl/分析報告.md`](girl/分析報告.md)（girl.rdc 效能與技術：逐事件 GPU 時間、overdraw、陰影、GTAO、優化建議；圖文版 `girl/report/index.html`）
  - [`docs/rdc_unity_rebuild_guide.md`](docs/rdc_unity_rebuild_guide.md)（方法整理：從抓幀還原角色渲染到 Unity，可套用到其他遊戲）
- 工具腳本：`D:\Git\games\tools\renderdoc\`（留在 games repo）
- 其他分析：[`sp1-perf/分析報告.md`](sp1-perf/分析報告.md)（Super1 第一關一幀）、[`renderdoc_20260523/分析報告.md`](renderdoc_20260523/分析報告.md)（2D 原型格線烘焙開／關）

2026-12-12 從 `D:\Git\games\renderDoc\` 搬到這裡（`D:\unity\3D\Perf\RenderDoc\`，不在版控內）。抓幀檔（`.rdc`）、匯出的貼圖和截圖（`renderdoc-mcp-export/`）都在本目錄；renderdoc-mcp 執行檔與 `tools/renderdoc/` 腳本仍在 games repo。

## RenderDoc 是什麼

GPU 抓幀除錯工具：把某一幀送給顯卡的所有指令錄下來，之後可以逐條重播、檢查。

| 用途 | 看什麼 |
|---|---|
| 除錯 | 黑屏、顏色錯、物件消失：找出是哪個 draw / shader 出問題 |
| 效能分析 | draw call 數、面數、貼圖大小，找浪費 |
| 學習 / 逆向 | 別的遊戲用了哪些 pass、後處理、怎麼做出某個效果 |

GUI 用法：`qrenderdoc.exe` → Launch Application 啟動遊戲 → 按 F12 / PrintScreen 抓幀 →
打開 `.rdc` 看 Event Browser（時間軸）、Texture Viewer（畫布與貼圖）、Pipeline State（shader 與狀態）、Mesh Viewer。

## 本機環境：renderdoc-mcp

[renderdoc-mcp](https://github.com/JiaboLi-GitHub/renderdoc-mcp)（v0.3.0）讓 Claude 透過 MCP 工具讀 `.rdc`，
另附命令列工具 `renderdoc-cli`。

**版本必須相符**：`.rdc` 只能用同版或較新的 RenderDoc 開。v0.3.0 發布包附的是 RenderDoc 1.43，
用 1.44 抓的檔會報錯 `capture is incompatible version 32, newest supported ... is 23`。

本機的作法：在 `D:\Git\games\renderDoc\renderdoc-mcp\bin-rd1.44\` 放一份發布包 `bin/` 的副本，
再把 `renderdoc.dll`、`renderdoc.json`、`dbghelp.dll`、`d3dcompiler_47.dll` 換成
`C:\Program Files\RenderDoc`（1.44）的版本，然後把 MCP 指向它：

```powershell
claude mcp remove renderdoc-mcp -s user
claude mcp add -s user renderdoc-mcp "D:\Git\games\renderDoc\renderdoc-mcp\bin-rd1.44\renderdoc-mcp.exe"
# 之後在 Claude Code 裡 /mcp → Reconnect
```

已知副作用（exe 是照 1.43 編譯的）：
- draw 名稱讀出來是空白。
- `get_resource_usage` / `usage` 的結果會混進亂碼的 eventId，只看合理範圍內的值。
- `find_unused_targets` 會讓 MCP 伺服器斷線，要 `/mcp` 重連。
- 一般查詢、匯出 RT 與貼圖、管線狀態都正常。

## 工作流程

```powershell
# 1. 逐個 draw 匯出畫面（每個程序都會載入整個 .rdc；記憶體不夠就 --jobs 1）
python -I D:/Git/games/tools/renderdoc/export_steps.py D:/unity/3D/Perf/RenderDoc/a.rdc D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/steps `
  --cli D:/Git/games/renderDoc/renderdoc-mcp/bin-rd1.44/renderdoc-cli.exe --jobs 2

# 2. 做成「一步步疊上去」的拼圖和 GIF（Unity 的中間 RT 上下顛倒，預設翻正）
python -I D:/Git/games/tools/renderdoc/buildup.py D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/steps 644 1036 D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/scene_buildup

# 3. 量圖集使用率（貼圖先用 MCP 的 export_texture 匯出）
python -I D:/Git/games/tools/renderdoc/occupancy.py "D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/tex_*.png"

# 4. 拼總覽圖
python -I D:/Git/games/tools/renderdoc/sheet.py out.png 5 300 D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/tex_*.png
```

### 用 RenderDoc 內建 Python（不需要 renderdoc-mcp，版本一定相符）

`qrenderdoc.exe --python 腳本.py` 會用 RenderDoc 自帶的 Python 3.6 和 `renderdoc` 模組跑完腳本再關閉。
整個 `.rdc` 只載入一次，比每個 draw 開一次 `renderdoc-cli` 快很多，也能讀到 MCP 讀不到的東西（貼圖名、shader 反組譯）。

```powershell
$env:RD_CAPTURE="D:\unity\3D\Perf\RenderDoc\girl.rdc"
$env:RD_OUT="D:\unity\3D\Perf\RenderDoc\renderdoc-mcp-export\girl\dump"
# 1. 每個 draw 的 shader、RT、剔除、混合、貼圖 → draws.json、resources.json、shaders/*.txt
Start-Process "C:\Program Files\RenderDoc\qrenderdoc.exe" -ArgumentList '--python','D:\Git\games\tools\renderdoc\dump_draws.py' -Wait
# 2. 依 pass 與貼圖名前綴分類 DC（角色 / 場景 / 陰影 / UI / 後處理）
python -I D:/Git/games/tools/renderdoc/classify_draws.py D:/unity/3D/Perf/RenderDoc/renderdoc-mcp-export/girl/dump
# 3. 匯出指定事件的 RT 或指定貼圖（rt:<eid>[:<idx>]、depth:<eid>、tex:<resId>）
$env:RD_OUT="D:\unity\3D\Perf\RenderDoc\renderdoc-mcp-export\girl\toon"; $env:RD_JOBS="rt:6534;rt:6712;tex:4260"
Start-Process "C:\Program Files\RenderDoc\qrenderdoc.exe" -ArgumentList '--python','D:\Git\games\tools\renderdoc\save_textures.py' -Wait
```

```powershell
# 4. shader 除錯器：逐行跑某像素的 pixel shader，輸出每條指令後的暫存器值（附反組譯）
#    sRGB 貼圖（*_SRGB）匯出時另存 .dds，to_unity.py 會優先讀它（PNG 是被解成線性的值）
$env:RD_XY="1116,921"; $env:RD_EID="6083"; $env:RD_OUT="D:\...\px_6083.txt"
Start-Process "C:\Program Files\RenderDoc\qrenderdoc.exe" -ArgumentList '--python','D:\Git\games\tools\renderdoc\debug_pixel.py' -Wait
```

注意：renderdoc-cli 的 `pixel`（像素歷史）不支援 MSAA 畫布，內建 Python 的 `PixelHistory` 可以；路徑要用絕對路徑。

### 把抓幀角色重建到 Unity（研究用，素材只留本機）

```powershell
# 1. 匯出角色 draw 的網格與常數（RD_EIDS = 本體 + 描邊 draw）
$env:RD_OUT="...\girl\mesh"; $env:RD_EIDS="6083,6100,...,6712"
Start-Process "C:\Program Files\RenderDoc\qrenderdoc.exe" -ArgumentList '--python','D:\Git\games\tools\renderdoc\export_meshes.py' -Wait
# 2. 轉成 Unity 格式（貼圖會上下翻轉）
python -I D:/Git/games/tools/renderdoc/to_unity.py <mesh> <貼圖> <輸出> --parts 6083,... --outline 6549,... --shader-kind "5219=body,..."
# 3. 把 tools/renderdoc/unity/ 的 shader 與 Editor 腳本放進 URP 專案的 Assets/，然後
#    Unity 選單 Tools/RenderDoc Capture/Import Character...，或批次模式：
$env:RD_UNITY_SRC="<輸出>"; $env:RD_UNITY_SHOT="<截圖.png>"
Unity.exe -batchmode -projectPath <專案> -executeMethod RenderDocCapture.CaptureCharacterImporter.ImportAndRenderFromEnv -quit
# 後處理：scene.json 有內建 LUT（save_textures.py 的 raw:<id>:<合成 eid> 匯出）時，截圖預設照抓幀重做（CapturePost.shader）；
#         RD_POSTMODE=urp 改用 URP Volume 近似
# 選用：RD_PROBE="名稱:x,y;…" 另外關掉後處理渲染浮點 RT，在 log 印出那幾點的線性 HDR 值，和 debug_pixel.py 對數值
```

Unity 專案若在 git 裡，把 `Assets/RenderDocCapture/` 加進 `.git/info/exclude`，避免把遊戲素材 commit 出去。
