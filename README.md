# scenes

## Pantheon

羅馬萬神殿的 3D 模型和互動網頁導覽. 網頁位於 `pantheon/web`.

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

輸出是單一檔案 `pantheon/web/dist/pantheon.html`, 約 62 MB.

### 只下載網頁需要的檔案

這個方式不下載 Blender 檔和原始貼圖, 可以少下載約 315 MB.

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

先刪除該材質的舊檔, 再重新打包. 以 `marble_white` 為例:

```bash
rm assets/cache/textures/marble_white_*.avif
node tools/pack-textures.mjs ../textures/pbr assets/cache/textures
```

城市的貼圖使用另一組路徑:

```bash
rm assets/cache/textures-city/stucco_*.avif
node tools/pack-textures.mjs assets/city/textures assets/cache/textures-city 1024
```

這個流程不更新烘焙光照. 如果 `textures/pbr` 的顏色改變很大, 要再執行下面的完整流程. 城市的貼圖不影響烘焙.

#### 修改模型

適用於 `pantheon.blend`, `pantheon.glb`, `city.glb` 和 `antiquity.glb`. `pantheon.blend` 和 `pantheon.glb` 的內容必須一致, 因為烘焙讀取前者, 其他步驟讀取後者.

另外需要:

- [uv](https://docs.astral.sh/uv/), 會自動安裝 Python 3.11 和套件
- Blender 5.2, `blender` 必須在 `PATH` 中
- 支援 OptiX 的 NVIDIA 顯示卡

1. 刪除舊的烘焙結果. 烘焙會跳過已存在的檔案, 不刪除就會沿用舊資料.

   ```bash
   rm -rf assets/cache/gi/bake
   ```

2. 產生光照探針, 約 15 秒.

   ```bash
   uv run tools/probes.py ../pantheon.glb assets/city/city.glb assets/cache/gi
   ```

3. 烘焙 146 組光照, 在 RTX 3060 上推估約 30 分鐘. 中斷後重新執行同一個指令, 會從未完成的項目繼續.

   ```bash
   blender -b ../pantheon.blend -P tools/bake_light.py -- --probes assets/cache/gi/probes.npz --city assets/city/city.glb --out assets/cache/gi/bake
   ```

4. 打包所有資產並 build, 約 2 分鐘. 平行步驟失敗時 script 不會停止, 請確認輸出沒有錯誤訊息.

   ```bash
   bash tools/pack-all.sh
   ```

#### 完成後

用 `pnpm dev` 檢查畫面, 再把來源檔案和 `assets/cache` 一起 commit. 否則其他人 clone 後會看到舊資產.

### Build 失敗

| 錯誤訊息 | 處理方式 |
|---|---|
| `is only a Git LFS pointer` | 執行 `git lfs install`, 再執行 `git lfs pull` |
| `missing build asset <路徑>` | 在 `pantheon/web` 執行 `git restore <路徑>` |
