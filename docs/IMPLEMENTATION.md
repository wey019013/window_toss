# Phase 1～6 開發與驗證紀錄

日期：2026-11-06（Asia/Taipei）。專案：`D:\Desktop\Window Toss`。原對話正式規格保存在 ORIGINAL_SPEC.md，根目錄 SPEC.md 為去除聊天包裝後的正式規格。

## Phase 1：共用 Win32 核心

完成實作：EnumDisplayMonitors、工作區／DPI／裝置 ID、視窗頂層及程序排除、WindowRef 身分重驗證、比例中心映射、必要縮限、最大化保留、失敗回復、移動結果確認、PMv2。核心以實體像素運算；Qt 面板位置用邏輯座標保存，互不混用。

驗證：Python 3.12.14 的 native_probe 在 2880×1800 與 3840×2160、200% 縮放、上方螢幕負座標的現場配置，使用自建視窗進行一般／置中／最大化／跨螢幕最大化／過大視窗縮限／最小化拒絕測試。原生探測通過。移動並未套用到使用者既有視窗。

## Phase 2：全域快捷鍵

完成實作：獨立訊息執行緒 RegisterHotKey、MOD_NOREPEAT、指定螢幕及方向、面板快捷鍵、設定語法與重複檢查、原生註冊失敗提示、重註冊及退出解除。捕捉快捷鍵當下的前景視窗，避免 Qt 取得焦點後改變目標。

驗證：真實 RegisterHotKey 衝突、解除與再註冊測試通過。Ctrl+Alt+方向鍵及數字的整條人工操作流程仍須依 TEST_PLAN 驗收。

## Phase 3：PyQt5 面板

完成實作：螢幕實際排列預覽、自訂編號與裝置名稱、目標標題及來源螢幕、保留目標、點選視窗、保持／置中／最大化、標題列拖曳、透明度、置頂、自動隱藏、記憶位置、深淺主題及繁體中文介面。控制器共用 toss_window；沒有獨立的第二套移動邏輯。

介面整合測試結果見 TEST_PLAN 與 test-results；沒有跑過的部分不能視為已完成實機驗收。

## Phase 4：滑鼠手勢

完成實作：WH_MOUSE_LL 收集限定的滑鼠資料、WinEvent MOVESIZESTART 確認移動、WM_NCHITTEST 確認標題列、來源螢幕在按下時鎖定、最後時間區間速度／總距離／方向角度、每次一次、修飾鍵取消鎖存、注入滑鼠事件略過、安全跳過特殊標題列。WH_KEYBOARD_LL 僅辨識修飾鍵放開，不留存一般按鍵。額外監測視窗銷毀。

低階 callback 不執行命中測試、視窗移動或 UI 工作；使用固定容量的樣本、事件佇列與非同步 UI 傳遞。高頻滑鼠樣本以約 4 ms 合併，避免無限累積。視窗命中測試在 callback 外以 30 ms timeout 執行。

驗證：手勢門檻、慢速、非標題列、缺少移動事件、修飾鍵放開、重複釋放、斜向拒絕、尾端速度、佇列容量等回歸測試通過。人工 Alt+Shift 甩動及特殊應用程式相容性未測。

## Phase 5：背景服務

完成實作：JSON 型別／範圍驗證、缺欄位補預設、壞檔備份、原子寫入、輪替日誌、系統匣選單、暫停與恢復、目前使用者登入啟動、Windows named mutex 單一實例、正常結束解除所有監聽與快捷鍵。

驗證：設定保存／重新讀取／壞檔恢復／欄位遷移／未來版本拒絕／單一實例鎖釋放測試通過。真實 Windows 登出登入自動啟動未測，未擅自更動目前使用者的啟動設定。

## Phase 6：整合與驗收

完成實作：螢幕與電源／裝置事件後重偵測、5 秒保底重新列舉、面板位置離開可用畫面時復位、目標關閉清除、失敗提示及日誌、文件與 27 項驗收表。

尚待硬體與人工驗收：3／4／6 螢幕、125%／150%／混合 DPI、熱插拔、睡眠恢復、管理員目標、主要第三方程式、人工手勢、8 小時與效能分位數。這些屬於未測，不宣稱正式驗收全數完成。

## 專案尋找與位置修正

起初在聊天的 Documents/Codex 工作區搜尋，未發現舊程式，因而建立新專案。使用者指出 Window Toss 資料夾仍為空後，透過 Codex 專案清單確認真正位置為 `D:\Desktop\Window Toss`，確認空目錄後移入。後續以此位置為唯一原始碼主本，沒有覆寫既有檔案。

## Win32 技術依據

- [SetWinEventHook](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwineventhook)：out-of-context hook 的事件與註冊執行緒訊息循環。
- [High DPI desktop application development](https://learn.microsoft.com/en-gb/windows/win32/hidpi/high-dpi-desktop-application-development-on-windows)：PMv2 與跨螢幕座標處理。

## 最後修訂與補測

依使用者最新指示，GUI由PySide6改用本機現有PyQt5；原對話不變，SPEC.md開頭記錄此修訂。已修正Qt5的QAction模組與滑鼠座標API差異、設定高DPI旗標，並完成真實啟動與面板整合。39項核心測試於Python3.12.14通過；GUI於現有Python3.11.3驗證通過。

補測：真實Ctrl+Alt+1移動、完整程序單一實例／正常退出／重啟／設定保留、原生快捷鍵衝突傳至Qt通知與解除後恢復，均通過。背景30秒測試工作集42.54MiB、handle260未變、CPU無可測增量。輸入固定20ms輪詢已改為事件喚醒，面板隱藏停止UI更新。未測項目仍依TEST_PLAN列示。


## Explorer與自身視窗相容性修訂

WindowManager以明確登記的自身HWND清單代替全面排除同程序，Controller在面板原生handle或設定頁建立時更新清單。WinEvent不再略過自身程序，輸入Hook與Qt仍分執行緒。拖曳浮窗始終未登記為可移動視窗。

Explorer的HTCLIENT標題區搭配原生移動事件可直接辨識，兼容只顯示拖曳外框的系統選項；其他自訂視窗另以位移且尺寸不變作保守確認。針對最大化拖曳保存起拖狀態，在preserve模式使用共用核心的maximize模式落到目標螢幕。真實Explorer普通／最大化、自己的面板／設定頁四項桌面整合均已通過。
