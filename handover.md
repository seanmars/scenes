# 萬神殿導覽: 下一步的 prompt (mreq-pro 結果)

日期: 2026-12-24. 成品: `pantheon/web/dist/pantheon.html`. 以下路徑都相對於 `pantheon/web`.

## 1. 核心難題

- 最難的是圓廳的間接光. 圓廳幾乎只靠一個約 9 公尺的圓眼照明, 所以畫面大部分是反彈光. 太陽一動, 亮度, 位置和顏色都要跟著對.
- 頂尖的專業者會先做 path-traced 的標準答案. 他們關掉 auto exposure, 在同一個太陽和天空下逐區比亮度.
- 新手會加 ambient light 和 bloom, 用眼睛調到好看. Auto exposure 會把亮度錯誤藏起來.
- 現況: 成品從未和 path-traced 影像比對過. 我只比過壓縮前後的探針資料: 室內平均誤差在 rank 18 是 15.6%, rank 32 是 12.8%. 交付用的 rank 24 沒有單獨量.

## 2. 原始資料

- **光的行為:** [Hannah 與 Magli 的論文](https://arxiv.org/abs/0910.0128). 它記載建築軸線偏離正北 5.5 度, 也列出光束照到大門和各壁龕的日期, 太陽高度與方位. 程式已用 5.5 度, 但沒有驗證壁龕.
- **太陽位置:** [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/). 現在用的是 `src/engine/astro.js` 的簡化公式.
- **幾何:** [Digital Pantheon 雷射掃描, 2005 至 2008 年](https://ancientworldonline.blogspot.com/2018/06/edition-topoi-collections-digital.html). 現有尺寸來自 1682 年的 Desgodetz 立面圖, Dehio 平面圖和 Martines 2015 (見 `../scripts/dims.py`). 掃描資料的儲存庫在 2026-12-24 連不上.

## 3. 方法與工具

- **標準答案:** Blender Cycles path tracing, 使用同一個模型, 太陽照度和天空.
- **影像誤差:** [HDR-FLIP](https://github.com/NVlabs/flip), 比對 tone mapping 之前的 linear HDR.
- **光照方案:** irradiance probes 加密, probes 加 visibility test (DDGI 的做法), 或 lightmap.
- **效能:** `tools/measure.mjs`. **操控:** `tools/test-controls.mjs`.

## 4. 外部驗證

開工前先定好, 之後不得放寬. 20% 和 90% 是建議值, 你可以在開工前調整.

- **太陽:** 12 組日期與時刻對 JPL Horizons, 方位和高度誤差都在 0.5 度內.
- **光束:** 4 月 21 日正午照滿大門. 論文表中的每一組太陽位置, 光束都落在對應的壁龕.
- **亮度:** 4 個固定視角 x 3 個時刻, 每張取 12 個區塊. 至少 90% 的區塊和 Cycles 相差在 20% 內, 而且每張的 HDR-FLIP 平均值都低於現有版本.
- **不退步:** 1080p 最高品質每格低於 16.7 ms (RTX 3060). 操控測試 21 項全過. 沒有網路請求.

限制: 現有的光照資料也是 Cycles 烘焙的. 所以亮度這一項驗得到壓縮, 內插, light leaking 和著色的錯誤, 驗不到材質反照率的錯誤.

## 改寫後的 prompt

```
從 `pantheon/web` 的現有版本開始, 把圓廳室內的 global illumination 做到可以驗證的正確. 其他功能維持現狀, 不得退步.

現況: three.js 的 real-time rendering. Fly camera (WASD, Space, Shift, 滑鼠), 滾輪做 zoom (改變 FOV, 不是 dolly). Sky and atmosphere rendering 由 solar position 驅動. 已有 precomputed radiance transfer, auto exposure, light shafts, physically based wet surfaces 和 LOD. 交付形式是 self-contained single-file HTML, 可以 offline 執行.

核心難題: 圓廳幾乎只靠圓眼照明, 大部分像素是間接光. 太陽移動時, 反彈光的亮度, 位置和顏色都要跟著對. 現有結果從未和 path-traced 影像比對過.

原始資料:
- 光束的日期, 太陽方位和高度: Hannah 與 Magli, arXiv:0910.0128.
- 太陽位置: JPL Horizons, 以 local apparent solar time 對齊.
- 影響光的尺寸 (圓眼半徑與高度, 大門, 穹頂): Digital Pantheon 雷射掃描. 取不到就說明, 不要用二手數字代替.

方法:
1. 先做標準答案. 用 Blender Cycles 對同一個模型做 path tracing. 太陽照度和天空從網頁匯出, 兩邊相同. 關閉 auto exposure 和 light shafts, 比對 tone mapping 之前的 linear HDR.
2. 用 HDR-FLIP 和區塊亮度找出誤差最大的地方, 從最大的開始修.
3. 可以用實驗決定的選擇, 先做 prototype: (a) irradiance probes 加密, (b) probes 加 visibility test 防止 light leaking, (c) 室內牆面改用 lightmap. 比較誤差, 每格毫秒和檔案大小, 依觀察到的結果推薦一個.

外部驗證 (開工前先寫成可執行的檢查, 之後不得放寬):
- 12 組日期與時刻的太陽方位和高度, 與 JPL Horizons 相差 0.5 度內.
- 4 月 21 日正午光束照滿大門. 論文表中每一組太陽位置, 光束都落在對應的壁龕.
- 4 個固定視角 x 3 個時刻, 每張 12 個區塊: 至少 90% 的區塊亮度與 Cycles 相差 20% 內, 且每張的 HDR-FLIP 平均值低於現有版本.
- RTX 3060, 1080p, 最高品質: 每格低於 16.7 ms 的 frame budget.
- `tools/test-controls.mjs` 全部通過, 沒有網路請求.

考究: 依 computer-based visualisation of cultural heritage 的標準, 每個改動的尺寸或方位都附 paradata (來源與推論).

以下不要自行決定, 列出來問我:
- 正確的亮度如果比現在暗, 要保持正確, 還是保留現在的觀感?
- 驗收用哪些視角和參考照片?
- 要不要支援手機或內建顯示卡? HTML 檔案大小的上限是多少?
- 西元 126 年的復原要不要並列其他假說?
- 四項沒有來源的史料 (青銅字母的更換年代, 方尖碑尺寸, 2023 年起收費, 國王與王后的卒年) 要查證還是移除?
- 是否要公開發布? 會影響參考照片和貼圖的授權檢查.
```

## 移除或縮小的部分

- **從頭製作:** 改為從現有版本開始. 成品已經存在, 重做不會更深.
- **範圍:** 縮到圓廳室內的光. 這裡決定整體好壞, 也最容易出錯.
- **攝影機, 日夜, 天氣, 單檔交付:** 從 "要做" 改為 "不得退步". 這些已完成並通過測試.
- **"最高畫質":** 換成可以量測的條件. 原句無法判斷是否完成.
- **用 `hc` 開多個 subagent:** 移除. 多個工作共用一張 GPU, 會干擾毫秒量測.

在同一個對話中, 輸入不帶需求的 `/mreq-define` 就會從這份 prompt 開始工作. 在新的對話中, 請把上面的 prompt 貼在 `/mreq-define` 後面.
