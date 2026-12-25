# scenes

## Pantheon

羅馬萬神殿的 3D 模型和互動網頁導覽. 場景只有萬神殿一座建築, 四周是廣場, 草地和樹木. 室內包含今日的祭壇, 陵墓, 雕像, 繪畫和陳設; 切換到西元 126 年時, 這些物件會隱藏. 網頁位於 `pantheon/web`.

### 需求

- Git LFS
- Node.js 20.9 以上
- pnpm

### Clone 後執行

```bash
git lfs install
git clone https://github.com/seanmars/scenes.git
cd scenes/pantheon/web
pnpm install
pnpm dev -p 3000
```

開啟 <http://localhost:3000/>. 沒有指定 `-p` 時, 使用環境變數 `PORT`, 預設是 8080. Server 會開放給區域網路內的其他裝置.

只產生檔案, 不啟動 server:

```bash
pnpm build
```

輸出是單一檔案 `pantheon/web/dist/pantheon.html`, 約 105 MB.

### 只下載網頁需要的檔案

這個方式不下載 Blender 檔和原始貼圖, 可以少下載約 1.1 GB.

```bash
git lfs install
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/seanmars/scenes.git
cd scenes
git lfs pull --include "pantheon/web/assets/cache/**,pantheon/web/assets/fonts/**"
cd pantheon/web
pnpm install
pnpm dev -p 3000
```

在 PowerShell 中, 先執行 `$env:GIT_LFS_SKIP_SMUDGE = 1`, 再執行 `git clone`.

### 重新產生資產

只有修改模型或貼圖後才需要. 以下指令在 Git Bash 執行, 位置是 `pantheon/web`. 需要完整的 LFS 檔案, 只下載過部分檔案時, 先執行 `git lfs pull`.

#### 修改貼圖

重新打包所有貼圖. 只處理有變動的材質, 只收錄模型用到的材質, 尺寸依照材質在模型上的實際大小決定.

```bash
node tools/pack-textures.mjs
```

室內石材, 金屬, 木料和織品登記在 `textures/interior.json`, 繪畫和碑文登記在 `textures/art.json`. 網頁從這兩個檔案讀取金屬度和粗糙度, 不需要另外設定.

半圓頂馬賽克 `mosaic_semidome` 是一整張不重複的圖, 由 `scripts/semidome_mosaic.py` 從原始照片投影. 模型的 UV 也讀取這個檔案的常數, 所以修改投影範圍後, 必須重新產生模型. 重新產生貼圖, 在 `pantheon` 資料夾執行:

```bash
uv run scripts/make_interior_pbr.py mosaic_semidome
```

周邊景物 (草地, 樹葉, 路燈等) 的貼圖由程式產生. 修改後先執行:

```bash
uv run scripts-surroundings/make_textures.py
```

這個流程不更新烘焙光照. 如果 `textures/pbr` 的顏色改變很大, 要再執行下面的完整流程. 周邊景物的貼圖不影響烘焙.

#### 修改模型

適用於 `pantheon.blend`, `pantheon.glb` 和 `assets/surroundings` 內的模型. 名稱以 `Fit_` 開頭的網格是今日的陳設, 只在今日顯示. 規則寫在 `tools/glb.py`, `tools/pack-model.mjs` 和 `src/engine/model.js`, 三處必須一致. `pantheon.blend` 和 `pantheon.glb` 的內容必須一致, 因為烘焙讀取前者, 其他步驟讀取後者.

| 模型 | 內容 | 年代 |
|---|---|---|
| `landscape.glb` | 草地, 路緣石, 山丘, 台伯河, 樹木 | 兩個年代 |
| `piazza.glb` | 噴泉與方尖碑, 桌椅, 路燈, 矮柱 | 今日 |
| `antiquity.glb` | 山牆浮雕, 祭壇, 雕像 | 西元 126 年 |

另外需要:

- [uv](https://docs.astral.sh/uv/), 會自動安裝 Python 3.11 和套件
- Blender 5.2, `blender` 必須在 `PATH` 中
- 支援 OptiX 的 NVIDIA 顯示卡

萬神殿由 `pantheon/scripts` 的程式碼產生. 修改後, 用一次執行同時輸出兩個檔案, 約 3 分鐘. 在 `pantheon` 資料夾執行:

```bash
blender -b --factory-startup -P scripts/build.py -- --parts all --weather --glb pantheon.glb --save pantheon.blend
```

輸出中每個部分的 `problems` 都必須是空的, 而且不能出現 `MISSING`. 尺寸集中在 `scripts/dims.py`, 每個 `scripts/parts/fit_*.py` 負責一個區域的陳設. 雕像的網格存放在 `sculpts`.

只有修改 `scripts-surroundings` 後才需要重新產生周邊景物的模型:

```bash
bash scripts-surroundings/run.sh
```

設定 `PARTS` 可以只產生一部分, 例如 `PARTS=piazza bash scripts-surroundings/run.sh`. 兩個年代共用同一份烘焙光照, 所以烘焙只使用建築, `landscape.glb` 和 `piazza.json` 的路燈位置. 修改其他部分時, 不需要重新烘焙.

接著更新光照和網頁:

1. 刪除舊的烘焙結果. 烘焙會跳過已存在的檔案, 不刪除就會沿用舊資料.

   ```bash
   rm -rf assets/cache/gi/bake
   ```

2. 產生光照探針, 約 15 秒.

   ```bash
   uv run tools/probes.py assets/cache/gi ../pantheon.glb assets/surroundings/landscape.glb
   ```

3. 烘焙 144 組光照, 在 RTX 3080 上約 30 分鐘. 中斷後重新執行同一個指令, 會從未完成的項目繼續.

   ```bash
   blender -b ../pantheon.blend -P tools/bake_light.py -- --probes assets/cache/gi/probes.npz --surroundings assets/surroundings --out assets/cache/gi/bake
   ```

4. 打包所有資產並 build, 約 4 分鐘. 這個步驟也會從 `scripts/dims.py` 更新 `src/dims.json`. 平行步驟失敗時會顯示 `FAILED` 和失敗的指令, 而且不會繼續 build.

   ```bash
   bash tools/pack-all.sh
   ```

   在 PowerShell 7 中執行:

   ```powershell
   pwsh tools/pack-all.ps1
   ```

   兩個 script 的步驟和參數相同. 修改其中一個時, 也要修改另一個. 預設同時執行 2 個步驟, 可以用環境變數 `PACK_JOBS` 調整. 可選的參數是建築模型, cache 資料夾和輸出的網頁, 用來打包測試模型而不改動正式資產:

   ```bash
   bash tools/pack-all.sh <model.glb> <cache 資料夾> <page.html>
   ```

#### 完成後

用 `pnpm dev` 檢查畫面, 再把來源檔案和 `assets/cache` 一起 commit. 否則其他人 clone 後會看到舊資產.

### 資料來源與授權

| 內容 | 清單 | 授權 |
|---|---|---|
| 石材, 金屬, 木料, 織品 | `pantheon/textures/interior.json` | CC0 |
| 繪畫, 碑文 | `pantheon/textures/art.json` | 逐項標示, 多數是 CC BY-SA |
| 雕像 | `pantheon/sculpts/index.json` | 逐項標示, 部分是 CC BY-SA 或 CC BY |
| 參考照片與測量資料 | `pantheon/ref/interior/*_sources.txt` | 逐張標示 |

公開網頁或模型時, 必須標示作者. 由 CC BY-SA 照片製作的貼圖和雕像, 必須使用相同授權. 網頁的設定頁面已列出作者, 授權和連結.

沒有可用照片的 6 幅畫, 2 尊胸像和 1 塊浮雕是重建圖, 清單中標示為 `generated`. 細節不代表原作.

### Build 失敗

| 錯誤訊息 | 處理方式 |
|---|---|
| `is only a Git LFS pointer` | 執行 `git lfs install`, 再執行 `git lfs pull` |
| `missing build asset <路徑>` | 在 `pantheon/web` 執行 `git restore <路徑>` |
