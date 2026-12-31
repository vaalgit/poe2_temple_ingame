# 神廟浮窗

Path of Exile 2「阿茲里的神廟」的放卡助手（繁體中文客戶端）。打開神廟主控台按一次 **F6**，就把建議直接疊在遊戲畫面上：下一張卡放哪裡、進場怎麼走、聖徽該不該用。

![放卡建議](docs/place.webp)

## 安裝

1. 下載 **[temple-overlay-setup.exe](https://github.com/vaalgit/poe2_temple_ingame/releases/latest/download/temple-overlay-setup.exe)**（約 22 MB，不用另外裝任何東西）。
2. 雙擊執行，按「確定」。裝好會自動打開，桌面也會多一個「神廟浮窗」圖示。

安裝檔沒有付費的數位簽章，Windows 可能會跳出藍色的「Windows 已保護您的電腦」。想裝的話，按「其他資訊」→「仍要執行」。每個安裝檔的 SHA-256 都寫在[發布頁](https://github.com/vaalgit/poe2_temple_ingame/releases)，原始碼也全部在這裡，可以自己看、自己打包。

需要 Windows 10 或 11（64 位元）和 Microsoft Edge（Windows 內建）。遊戲要用**無邊框視窗**模式。

裝在 `%LOCALAPPDATA%\Programs\temple-overlay`，不需要系統管理員權限。要移除就到 Windows「設定 → 應用程式」找「神廟浮窗」。

## 怎麼用

1. 遊戲裡打開神廟主控台，**滑鼠移到空白處**，不要停在房間上（提示框會擋住盤面）。
2. 按 **F6**，一兩秒後出現建議。
3. 每放完一張（或幾張）再按一次 **F6**，號碼會重新算，1 永遠是下一張。盤面沒變的話，按 **F6** 就是關閉；連按兩下一定會關。

| 什麼時候按 F6 | 會看到 |
|---|---|
| 放卡時 | 金色格子＋號碼：照順序放。藍框「清1、清2…」：進場後先清這些房間 |
| 進神殿後 | 金線是該打的，最後到頭目；藍線可打可不打。走到一半再按，路線會從你站的地方重畫 |
| 打完建築師 | 先點「皇家通道室」讓格子亮起來再按：金色格子放它，「可選」是還有亮格時可以放的 |
| 點開「遠古聖物密庫」的說明框時 | 清單寫出裡面是哪件傳奇 |

清單也會寫手上每個聖徽這趟該「用」還是「留」。橘色 ⚠ 代表看不清楚，或這個放法還沒在遊戲裡驗證，放之前先對一下。

![進場路線](docs/route.webp)

### 策略和天賦

在 App 視窗裡選（雙擊桌面圖示，或點右下角的阿茲里圖示）：

- **阿茲里的速通**：最快打到建築師和阿茲里，其他卡大多不放。
- **完整神廟**：把神廟蓋大，刷怪和箱子。
- **黃金熔爐**：衝鍛造類房間的階級。

輿圖天賦點了才勾。熱鍵也在這裡改。

## 自動更新

App 打開時和每 6 小時會到這個 repo 的發布頁看有沒有新版。有的話，視窗最上面會出現「⬆ 有新版本」，按 **立即更新** 就好，遊戲不用關，設定會留著。

下載的檔案要跟 GitHub 記錄的 SHA-256 一樣才會安裝；換版失敗會自動退回原本的版本。

## 安全範圍

- 每按一次熱鍵只讀一次畫面，沒有自動重複讀取。
- 不送出按鍵或點擊、不讀遊戲記憶體、不碰遊戲檔案。
- 截圖只在你的電腦處理，不上傳、不存檔。唯一的連線是到 GitHub 看新版和下載更新，不會送出個人資料。

GGG 不會替任何第三方工具背書，要不要用由你決定。

## 限制

- 只支援繁體中文客戶端。
- 建議是解算器估算的，以遊戲裡亮綠的格子為準。
- 傳奇名稱用 Windows 內建的繁體中文文字辨識，Windows 沒裝繁中語言就不會顯示。
- 房間能不能直接接頭目房還沒驗證，遇到時清單會提醒。

## 有問題時

- **按 F6 沒反應**：看 App 視窗的狀態燈。熱鍵被別的程式佔用時會直接寫出來，換一個就好。
- **「盤面被擋住了」**：滑鼠移到空白處，提示框消失後再按一次。
- 其他問題請[開 Issue](https://github.com/vaalgit/poe2_temple_ingame/issues) 並附上截圖（先遮掉角色名稱和聊天）。紀錄檔在安裝資料夾的 `log.txt`。

## 給開發者

需要 [uv](https://docs.astral.sh/uv/)。

```powershell
uv sync
```

```powershell
.venv\Scripts\python.exe run.pyw
```

```powershell
uv run python build.py
```

最後一行會做出 `dist/temple-overlay-setup.exe`（用 Windows 內建的 C# 編譯器）。測試是 `uv run pytest`，安裝檔的測試要先打包。

**發布新版**：改 `version.json` 的版號和說明，推上 `main`，再推一個同名的標籤（例如 `v1.4.0`）。GitHub Actions 會打包、測試、發布，玩家的 App 就會跳出更新。

## 來源和授權

- 解算方式、辨識和畫面風格來自[繁體中文版神廟解算器](https://github.com/hyy43433-max/poe2-temple-tw)，原作是 [HonorCodes/a-temple-solver](https://github.com/HonorCodes/a-temple-solver)。放在 `vendor/`，沒有修改。
- 程式碼採用 [MPL-2.0](LICENSE)。
- 遊戲畫面、房間和聖徽圖案屬於 Grinding Gear Games，不在 MPL-2.0 範圍內。這是玩家自製的工具，和 Grinding Gear Games 沒有關係。
