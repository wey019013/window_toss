# Window Toss Rust

Windows 10／11 64 位元的原生 Win32 試用版。EXE 可直接執行，設定存在 `%APPDATA%\WindowTossRust\settings.ini`。

## 開啟

執行 `target\release\window-toss-native.exe`。預設縮到系統匣，雙擊圖示開啟控制面板。兩版共用單一實例鎖，切換版本前請從目前的系統匣選單結束程式。

轉交到另一台 Windows x64 電腦時，只需複製 `window-toss-native.exe`。圖示已內嵌，執行端使用 Windows 系統 DLL。需要沿用偏好設定時，再將 `%APPDATA%\WindowTossRust\settings.ini` 複製到新電腦的同一路徑。

- **Ctrl + Alt + M** 開啟面板並選取原前景視窗。在面板點選螢幕圖可移動視窗。「選取視窗」可改選另一個視窗。
- **Ctrl + Alt + 1～6** 依面板編號選螢幕，**Ctrl + Alt + 方向鍵** 依螢幕方位移動。
- 若上述快捷鍵被占用，程式會整組改試 **Ctrl + Alt + Shift + 1～6／方向鍵／M**。面板顯示實際組合，設定頁列出仍無法註冊的組合與 Windows 錯誤碼。
- 拖動標題列後，將游標移到浮窗目的卡片的粗框內再放開。卡片底色對應螢幕，按 Esc 可清除此次浮窗。
- 按住 **Alt + Shift** 甩動標題列也可移動。拖曳時若放開修飾鍵，甩動判定會取消。
- 面板可切換保持原狀、置中、最大化。右鍵系統匣可開設定或暫停拋接。

預設在拋接後最大化。升級前以舊設定「保持原狀」執行的版本，首次啟動會改用最大化並儲存；之後可在面板切換回保持原狀。已選擇置中的舊設定會繼續使用置中。

試用版使用固定快捷鍵與甩動門檻。Python 版的自訂按鍵、手勢參數、主題、透明度、記住面板位置、登入啟動和日誌尚未移植。

## 建置

已有 Rust 1.77 以上 Windows 工具鏈的環境，可在專案根目錄執行：

```powershell
cargo build --release --locked --offline --manifest-path rust/Cargo.toml
.\rust\target\release\window-toss-native.exe --panel
```

本機的可攜式工具鏈位於 `work\rust-toolchain\toolchain\bin`，可用下列指令加入目前的 PowerShell 工作階段：

```powershell
$rustBin = (Resolve-Path '.\work\rust-toolchain\toolchain\bin').Path
$env:Path = "$rustBin;$env:Path"
```

`--smoke-test` 開啟面板與設定後自動結束。`--temporary` 使用預設設定並停用設定檔寫入。`--exit-after-ms 35000` 可供限時量測。
