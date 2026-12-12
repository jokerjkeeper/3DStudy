# 巫師3（次世代版 v5.02，DX12）渲染與效能分析

- 日期：2026-12-09
- 機器：RTX 3060（Ampere GA10x），解析度 1280×800，升頻用 FSR，光追、DLSS、Frame Generation、Reflex 都關閉
- 工具：Nsight Graphics 2026.4.1
- 圖文版（含 Nsight 擷取的中間畫面與圖表）：`report/index.html`
- 資料：
  - Graphics Capture：`D:\unity\3D\Perf\Nsight\witcher3\witcher3.ngfx-capture`
  - GPU Trace：`C:\Users\joker0820\Documents\NVIDIA Nsight Graphics\witcher3_2026_12_09_18_34_24.ngfx-gputrace`（Nsight 自動存的位置）
  - Trace 設定：Top-Level Triage、Real-Time Shader Profiler、Manual Trigger、最多 3 幀、V-Sync 關、Lock to Base（時脈鎖在基礎頻率）

> 注意：capture 那一幀有 1357 個 draw，trace 每幀只有約 350 個 draw，兩次很可能不是同一個畫面（站的位置或視角不同）。下面第三節的耗時以 trace 為準，pass 名稱是照 capture 的結構推測的。

---

## 一、為什麼 RenderDoc 掛不上

RenderDoc 連上了行程，但 API 一直顯示 None，代表它沒有攔到任何 device 或 Present。原因有三個：

1. **NVIDIA Streamline**：遊戲靜態連結 `sl.interposer.dll`，device 和 swapchain 都是經它建立，RenderDoc 的 hook 被繞過。這個 dll 不能改名移除，改名後遊戲就啟動失敗。
2. **D3D12 Agility SDK**：遊戲用 `x64_dx12\D3D12_0\D3D12Core.dll`，不是系統的 D3D12。
3. **DX11 → DX12 轉譯層**：遊戲先建立 D3D11 device，shader 名稱是 `spirv_cross.vert/.frag/.comp`，表示 DX12 版底下是一層轉譯。

結論：用 RenderDoc 抓不到，改用 Nsight Graphics（它支援 Streamline 和 Agility SDK）。

附帶處理：
- 在 `bin\x64_dx12\` 放了 `steam_appid.txt`（內容 `292030`），避免遊戲被 Steam 重新啟動，讓工具失去行程。
- `bin\x64\` 是誤建的空資料夾，可以刪除。

---

## 二、一幀的渲染流程（Graphics Capture）

### 整體數量

| 項目 | 數量 |
|---|---|
| Draw | 1357 |
| Dispatch | 37 |
| PSO 切換 | 271 |
| Root CBV 設定 | 3723 |
| CopyDescriptors | 1466 |
| Queue | 2（Direct + Compute） |

每個 draw 平均設定約 2.7 次 CBV，並複製約 1 次 descriptor。這是 DX11 轉譯層的典型樣子：DX11 的「每個 draw 綁一次資源」被逐一翻成 DX12 指令，CPU 送指令的成本很高。

### Pass 順序

| 順序 | Pass | 內容 |
|---|---|---|
| 1 | 陰影（CSM 4 層） | 每層 94、126、119、131 個 draw，有 depth bias |
| 2 | 局部光源陰影 | 點光源、聚光燈的陰影 |
| 3 | GBuffer | 約 274 個 draw，用 stencil 標記材質分類 |
| 4 | AO、光照 | compute（tiled deferred） |
| 5 | 透明物 | forward 渲染、粒子 |
| 6 | FSR 升頻 | 約 9 個 compute dispatch 串成一串 |
| 7 | 後處理 | 約 14 個全螢幕 draw |
| 8 | UI／HUD | 大量小 draw |

**陰影約 880 個 draw，佔全部 draw 的 65%。** 巫師3的 draw 大部分花在陰影上。

---

## 三、GPU 時間（GPU Trace）

### 3.1 結論：這個場景是 CPU 瓶頸

| 指標（3 幀平均） | 數值 | 意義 |
|---|---|---|
| 3 幀總長 | 60.23 ms | |
| 每幀間隔 | 28.9 ms、20.6 ms、10.7 ms | 第一幀含 trace 啟動 |
| 每幀 GPU 實際工作時間 | **約 9.7 ms** | 時脈鎖在基礎頻率，平常遊玩會更快 |
| GPU 忙碌比例（gr cycles active） | **49%** | GPU 一半時間閒著，在等 CPU |
| SM 吞吐 | 16.6% | 運算單元很閒 |
| L2 吞吐 | 12.2% | |
| VRAM 頻寬 | 10.0% | |
| World pipe／Screen pipe | 4.3%／5.3% | 幾何和光柵化都很閒 |
| L2 命中率 | 80.7% | 正常 |
| 每個 warp 的有效執行緒 | 30.5／32（95%） | 分支發散很少 |

每幀 GPU 只需要 9.7 ms，卻要等將近 20 ms 才收到下一幀的工作，所以瓶頸在 CPU。原因和第二節一樣：轉譯層讓每個 draw 都要多做 descriptor 複製和 CBV 設定。

### 3.2 各 Queue（3 幀合計）

| Queue | 內容 | 耗時 |
|---|---|---|
| Direct | Draw（1043 個） | 14.9 ms |
| Direct | Dispatch（114 個） | 10.97 ms |
| Direct | Copy | 3.38 ms |
| Compute | Async compute | 2.28 ms（每幀約 0.76 ms，和主 queue 並行） |
| CopyAsync | | 0.12 ms |

### 3.3 一幀 9.7 ms 花在哪（推測對應）

一幀約 596 個 action（draw、dispatch、copy）。

| 時間區段 | 內容 | 耗時 | 佔比 | 推測 |
|---|---|---|---|---|
| 0.35～2.2 ms | 連續 46 個 draw | **1.83 ms** | 19% | 最重的幾何 pass：GBuffer 或主陰影 |
| 2.2～3.6 ms | 11、31、5、42 個 draw 各一段 | 1.2 ms | 12% | 其他陰影或 GBuffer |
| 3.6～5.0 ms | 3 個 dispatch、1 個全螢幕 draw、1 個 dispatch | 1.2 ms | 12% | AO、tiled deferred lighting |
| 5.0～5.7 ms | 零碎的 draw | 0.6 ms | 6% | 透明物、粒子 |
| 5.7～7.3 ms | 一串單一 dispatch | 1.6 ms | 16% | 後處理：曝光、bloom、景深等 |
| 7.4～8.0 ms | 連續 7 個 dispatch | 0.6 ms | 6% | FSR 升頻 |
| 8.0～8.7 ms | 少量 draw、dispatch | 0.6 ms | 6% | 升頻後的後處理 |
| 8.7～9.7 ms | 約 125 組「copy＋draw」 | **1.0 ms** | 10% | UI／HUD |

值得注意的兩點：

1. **UI 佔 1 ms（10%）。** 每個 UI 元素都先 copy 一次常數再畫一次，125 組依序執行，每組都很小，但無法並行。這是 DX11 `UpdateSubresource` 在轉譯層上的典型代價。
2. **後處理加上 FSR 約 2.8 ms（29%）**，比光照還多。解析度低時，固定成本的後處理佔比會特別高。

### 3.4 最熱的 shader（Shader Profiler，依取樣比例）

| Shader | 取樣佔比 | 主要停頓原因 | 解讀 |
|---|---|---|---|
| Pixel shader `a7a9c908` | **10.6%** | Wait、Short Scoreboard | 等前一條指令或共享記憶體，偏運算密集 |
| 5 個 compute shader | 6.4%、6.0%、4.7%、4.4%、3.5% | **Long Scoreboard**、Texture Throttle | 等貼圖或記憶體讀取，是延遲瓶頸 |
| 2 個 vertex shader | 各約 3.9% | Immediate Constant Cache Miss | 常數快取未命中，和轉譯層頻繁切換 CBV 有關 |

整體特徵：各單元吞吐都很低，卻在等記憶體延遲。GPU 不是被塞滿，而是很多小 pass 依序執行，每個 pass 都填不滿 GPU，pass 之間還有 barrier 互相等待。

---

## 四、對我們第一關（Level001）的啟示

1. **先分清楚是 CPU 還是 GPU 瓶頸。** 看 GPU Trace 的 `gr__cycles_active`：接近 100% 是 GPU 瓶頸；像巫師3只有 49%，就是 CPU 瓶頸。我們第一關目前判斷是 GPU 瓶頸，應該用同樣方法抓打包版確認。
2. **陰影是 draw 數的大宗。** 巫師3的陰影佔 65% 的 draw。我們可以減少 cascade 數、縮短陰影距離、關掉小物件的投影。
3. **UI 也要算進預算。** 巫師3的 UI 佔 10% GPU 時間。我們的 UI 如果有大量獨立 Canvas 或材質，也會有類似成本。
4. **後處理在低解析度下佔比高。** 開 Render Scale 加升頻時，要確認後處理在升頻前還是升頻後做；放在升頻後的後處理，成本不會跟著 Render Scale 下降。
5. **大量小 pass 依序執行會填不滿 GPU。** URP 的後處理盡量合併在 Uber post 裡，避免多個獨立的全螢幕 pass。
6. **透明物重疊**：遠景卡片、樹葉等透明重疊（overdraw）要控制，巫師3的透明物 pass 本身不重，但我們的遠景卡片疊得多。

---

## 五、後續可以做的

- **用同樣流程抓我們的第一關**：打包 Development Build，用 Nsight GPU Trace（Ampere GA10x 分頁、Top-Level Triage、Real-Time Shader Profiler）啟動，照本報告的格式分析每個 pass 的耗時。
- **讓巫師3的 capture 和 trace 對得上**：在同一個位置、同一個視角，各抓一次 Graphics Capture 和 GPU Trace，就能把每個 pass 的名稱和耗時一一對應。
- **看實際遊玩的時脈**：關掉 Lock to Base 再抓一次 trace，看 GPU 在加速時脈下每幀要多久。

### 操作備忘

| 動作 | 做法 |
|---|---|
| Graphics Capture | Start Activity → Graphics Capture，遊戲內按 **F11** 擷取 |
| GPU Trace | Start Activity → GPU Trace Profiler，切到自己顯卡架構的分頁設定（RTX 3060 是 Ampere GA10x），Manual Trigger 後在遊戲內觸發 |
| Steam 遊戲 | 執行檔旁放 `steam_appid.txt`，Nsight 偵測到 steam.exe 干擾時直接繼續 |

---

## 六、補充：1080p 下是 GPU 瓶頸（2026-12-12）

5 份 1080p 的 GPU Trace（aa 專案）顯示 GPU 忙碌比例 85～98%，瓶頸換到 GPU。詳見 `文章補充_1080p_GPU瓶頸.md` 與 `report/index.html` 分頁②。
