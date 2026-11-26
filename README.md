# Window Toss V1.1

繁體中文 Windows 10／11 x64 多螢幕視窗拋接工具，提供獨立的 Python／PyQt5 版與原生 Rust／Win32 試用版。兩版皆支援全域快捷鍵、面板選屏、標題列拖曳浮窗及 Alt+Shift 甩動。

## 原生 Rust 版

已建置的 `rust/target/release/window-toss-native.exe` 可直接在 Windows 10／11 x64 執行。轉交他人時只需複製這支 EXE，圖示已內嵌。雙擊後程式會在系統匣啟動，按 **Ctrl+Alt+M** 開啟控制面板。

從原始碼建置需要 Rust Windows 工具鏈。在專案根目錄執行：

```powershell
cargo build --release --locked --offline --manifest-path rust/Cargo.toml
.\rust\target\release\window-toss-native.exe --panel
```

兩版共用單一實例鎖，切換前請從系統匣結束目前執行的版本。Rust 版的操作、設定位置和功能差異請見 [Rust 使用說明](rust/README.md)。版本紀錄見 [發行說明](docs/RELEASE_NOTES.md)。

## Python 版安裝與執行

正式開發目標為 **Python 3.12 64-bit**。本機已安裝的 Python 3.11.3 + PyQt5 5.15.11 也已實際通過啟動及介面整合驗證，可先直接在專案目錄執行 `python main.pyw`。若建立新環境，建議使用 Python 3.12：

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.pyw
```

若依賴已裝在目前 Python，直接 `python main.pyw` 即可。預設啟動至右下角系統匣，可能位於 Windows 的隱藏圖示清單。雙擊圖示或按 **Ctrl+Alt+M** 開啟控制面板。首次請先用測試視窗確認操作。

## Python 版操作

- **快捷鍵**：Ctrl+Alt+1～6 移到對應的「自訂編號」螢幕；Ctrl+Alt+方向鍵依實際排列選擇方向最接近的螢幕；Ctrl+Alt+M 開面板並保留原前景視窗。
- **面板**：選取視窗 → 點一下要移動的應用程式 → 點面板內的目標螢幕。也可從前景應用程式按快捷鍵開面板。選擇保持原狀、置中或最大化。
- **滑鼠**：先按住 Alt+Shift，再按住標準視窗標題列，向左／右／上／下快速拖動後放開左鍵。預設總距離至少 100 實體 px，最後 150 ms 速度至少 800 px/s，方向容許 ±35°。放開任一修飾鍵即取消本次手勢。
- **設定**：系統匣右鍵 → 開啟設定。有效變更於約 650 ms 後自動儲存。可修改所有手勢參數、快捷鍵、介面、預設移動模式及登入啟動。無效快捷鍵不會覆寫設定；作業系統註冊衝突另以系統匣通知提示。
- **面板拖曳**：拖動面板的標準標題列。關閉面板只會隱藏；程式退出須選系統匣「結束程式」。
- **暫停**：系統匣「暫停所有拋接」。面板仍能開啟，但三種入口均停止移動視窗。

螢幕編號為程式自訂，主螢幕優先，再按 Windows 裝置名稱排序。**不宣稱與 Windows 顯示設定編號相同**。熱插拔後編號可能變動，請依面板內裝置名稱確認。內部使用裝置名稱識別螢幕，不使用自訂編號保存移動目標。

## Python 版設定、日誌與登入啟動

資料預設位於 `%APPDATA%\WindowToss`：

- `config.json`：自動以暫存檔及原子替換保存。缺少欄位補上預設；損壞或不支援的版本備份為 `config.invalid-*.json` 後載入預設。
- `window-toss.log`：輪替日誌，單檔 1 MiB、保留三份備份。不記錄視窗標題或一般按鍵輸入。
- 自動啟動使用目前使用者的 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，值名稱 `WindowToss`。僅勾選設定時建立，取消勾選時刪除此值。移動專案或 Python 環境後請關閉再重開此選項以更新路徑。
- 可用 `python main.pyw --data-dir <資料夾>` 使用獨立設定測試；此選項不會隔離全域單一實例鎖與登入啟動登錄值。
- `python main.pyw --tray` 強制本次啟動至系統匣。

## Python 版驗證指令

```powershell
python -m unittest discover -s tests -t . -v
python main.pyw --diagnose
python tests/native_probe.py
python main.pyw --smoke-test --data-dir work/smoke-data
python tests/ui_probe.py
python tests/input_probe.py
python tests/lifecycle_probe.py
python tests/conflict_probe.py
python tests/resource_probe.py
```

單元測試含明確標示的模擬測試與小型 Win32 整合測試，不能代替多螢幕實機驗收。`native_probe.py` 只建立並移動它自己的測試視窗，最後正常關閉。`ui_probe.py` 會短暫顯示測試面板、設定與測試視窗，再釋放監聽及快捷鍵。測試前請先退出正在使用的 Window Toss，避免快捷鍵占用。

詳見 [TEST_PLAN.md](TEST_PLAN.md) 的 T01～T27 及 [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md) 的 Phase 1～6 紀錄。尚未實測的案例都不算驗收通過。

## Python 版已知限制

- 僅支援可由一般權限操作的頂層桌面視窗。最小化視窗明確拒絕；桌面、工作列與拖曳目的地浮窗排除；本工具的控制面板與設定頁可拋接。
- 管理員權限較高的程式、受保護視窗、獨佔全螢幕遊戲、拒絕外部移動的視窗不保證支援。不會自動提權或注入目標程序。
- 特殊自繪標題列若無法同時通過標題列命中與 WinEvent 移動開始辨識，會安全略過滑鼠拋接，仍可嘗試面板或快捷鍵。
- 混合 DPI 應用可能自行決定視窗大小；核心移動後只進行一次邊界修正，拒絕修正則報錯並盡可能回復。
- 不修改顯示設定、工作列位置或其他應用的置頂狀態。面板的「永遠置頂」僅作用於本工具。
- 本機 PyQt5 版背景閒置 30 秒，工作集約 42.5 MiB、handle 維持 260，Windows 累積 CPU 時間無可測增量。這是短測，不能代替長期／跨機器保證；反應延遲與 8 小時穩定性仍未測。
- 隱藏面板時停止 UI 刷新；輸入事件透過佇列訊號喚醒，不使用固定頻率背景輪詢。仍保留每 5 秒一次的顯示器重偵測。

## 專案結構

- `main.pyw`、`app/` 和 `tests/` 是 Python 版的入口、原始碼與測試。
- `rust/` 是獨立的原生 Rust 版，含 Win32 介面、圖示資源及 Cargo 建置設定。
- `docs/` 保存規格、驗證紀錄與發行說明。


## Python 版拖曳螢幕浮窗（2026-11-06 更新）

直接按住一般視窗的**標題列**開始拖動，不必按 Alt／Shift，起拖位置旁便會出現「螢幕1、螢幕2…」卡片。浮窗固定在旁邊，不跟著游標跑，也不搶焦點。把仍按住左鍵的滑鼠移到目標螢幕卡片，亮起後放開，即以共用移動核心拋接。拖在卡片外放開不會額外拋接；目前所在螢幕只標示位置，不作為新的目標。Esc取消浮窗。

設定 → 滑鼠 →「拖動標題列時顯示螢幕浮窗」可開關；系統匣也提供此選項。它與原有「修飾鍵甩動手勢」分開控制，「暫停所有拋接」則一併停用。邊框縮放、一般點擊、桌面／工作列不顯示浮窗。特殊自繪標題列若未通過Windows標題列命中檢查會安全略過。

介面採用統一的深藍控制台／冰藍高亮，也保留淺色模式。浮窗只在拖曳期間用25ms計時器更新目標高亮，隱藏後停止；背景仍採事件喚醒。


更新程式後，請先從系統匣選「結束程式」，再執行 `python main.pyw`；已執行中的舊程序不會自動重載。拖曳浮窗保持簡潔，只列螢幕編號，目標卡片移入後亮起；設定中的開關使用白色勾號及「開啟／關閉」文字，不需猜測深淺。


### 檔案總管與本程式視窗

已支援Windows檔案總管的新式標題列，包括「拖曳時只顯示外框」的Windows設定，不需調整系統選項。請拖標題列空白處；拖檔案、資料夾或分頁本身不等同移動整個視窗。最大化時開始拋接，預設「保持原狀」會保留起拖時的最大化狀態。

Window Toss 的控制面板、設定頁也能以左鍵拖出卡片並移到其他螢幕。拖曳目的地浮窗、系統匣選單等內部視窗仍不作為移動目標；開啟面板取得焦點也不會自動取代之前選取的外部應用。


介面配色更新：主視窗使用深藍至紫色的靜態漸層；滑鼠／快捷鍵／視窗與介面／系統分頁以青藍、紫、橙、綠區分。螢幕1～6有各自的青藍、紫、橙、綠、粉、藍辨識色，面板預覽與精簡拖曳卡片使用相同配色。開關仍保留白色勾號與開啟／關閉文字。深色與淺色皆提供對應配色。
