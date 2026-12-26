# Window Toss

繁體中文 Windows 10／11 x64 原生 Rust／Win32 多螢幕視窗拋接工具。支援全域快捷鍵、控制面板選屏、標題列拖曳浮窗及 Alt+Shift 甩動手勢，採用深色現代化儀表介面。

## 執行方式

建置後的 `rust/target/release/window-toss-native.exe` 可直接在 Windows 10／11 x64 執行。轉交他人時只需複製這支 EXE，圖示已內嵌。雙擊後程式會在系統匣啟動，按 **Ctrl+Alt+M** 或雙擊系統匣圖示開啟控制面板。

## 操作方式

- **全域快捷鍵**：
  - `Ctrl + Alt + 1～6`：將視窗移至對應自訂編號的螢幕。
  - `Ctrl + Alt + 方向鍵`：依螢幕實際排列向對應方向移動。
  - `Ctrl + Alt + M`：開啟控制面板並保留原前景視窗。
  - 若原快捷鍵被其他程式占用，會自動整組改試 `Ctrl + Alt + Shift + 1～6／方向鍵／M`，並於設定頁顯示實際狀態。
- **控制面板**：點選「選取視窗」指定目標應用程式，再點選螢幕圖上的目的螢幕卡片，並可切換「保持原狀」、「置中」或「最大化」。
- **標題列拖曳浮窗**：直接按住一般視窗標題列拖動（不需修飾鍵），起拖位置旁會出現目的螢幕卡片；將游標移到目標卡片上放開左鍵即可拋接。按 `Esc` 可取消浮窗。
- **Alt + Shift 甩動手勢**：按住 `Alt + Shift` 並快速甩動視窗標題列後放開左鍵即可依方向拋接；中途放開修飾鍵會取消本次手勢。
- **設定與系統匣**：右鍵系統匣圖示可開啟控制面板、開啟設定、暫停所有拋接、開關拖曳浮窗或結束程式。設定儲存在 `%APPDATA%\WindowTossRust\settings.ini`。

## 建置與測試

從原始碼建置需要 Rust 1.77 以上 Windows 工具鏈。若使用本機可攜式工具鏈（位於 `work\rust-toolchain\toolchain\bin`），可先加入目前 PowerShell 工作階段的 `Path`：

```powershell
$rustBin = (Resolve-Path '.\work\rust-toolchain\toolchain\bin').Path
$env:Path = "$rustBin;$env:Path"
```

接著在專案根目錄執行測試與建置：

```powershell
cargo test --locked --offline --manifest-path rust/Cargo.toml
cargo build --release --locked --offline --manifest-path rust/Cargo.toml
.\rust\target\release\window-toss-native.exe --panel
```

常用啟動參數：
- `--panel`：啟動時直接顯示控制面板。
- `--smoke-test`：開啟控制面板與設定視窗後於 1.5 秒內自動結束。
- `--temporary`：使用預設設定且不寫入 `settings.ini`。
- `--diagnose`：列出偵測到的螢幕與工作區資訊後結束。
- `--exit-after-ms <毫秒>`：限時執行後自動退出。

## 專案結構

- `rust/`：原生 Rust／Win32 原始碼、圖示資源與 Cargo 建置設定，詳見 [Rust 使用說明](rust/README.md)。
- `docs/`：歷史規格、驗證紀錄與 [發行說明](docs/RELEASE_NOTES.md)。
