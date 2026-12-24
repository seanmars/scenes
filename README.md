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

### Build 失敗

| 錯誤訊息 | 處理方式 |
|---|---|
| `is only a Git LFS pointer` | 執行 `git lfs install`, 再執行 `git lfs pull` |
| `missing build asset <路徑>` | 在 `pantheon/web` 執行 `git restore <路徑>` |
