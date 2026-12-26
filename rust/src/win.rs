use std::ffi::c_void;
use std::os::windows::ffi::OsStrExt;
use window_toss_native::Rect;

pub type Handle = isize;
pub type Hwnd = Handle;
pub type Proc = unsafe extern "system" fn(Hwnd, u32, usize, isize) -> isize;
pub type Hook = unsafe extern "system" fn(i32, usize, isize) -> isize;
pub type Event = unsafe extern "system" fn(Handle, u32, Hwnd, i32, i32, u32, u32);
pub type MonitorProc = unsafe extern "system" fn(Handle, Handle, *mut Rect, isize) -> i32;

#[derive(Clone, Copy, Default)]
#[repr(C)]
pub struct Point {
    pub x: i32,
    pub y: i32,
}

#[repr(C)]
pub struct Msg {
    pub hwnd: Hwnd,
    pub message: u32,
    pub wparam: usize,
    pub lparam: isize,
    pub time: u32,
    pub point: Point,
    pub private: u32,
}

#[repr(C)]
pub struct GuiThreadInfo {
    pub size: u32,
    pub flags: u32,
    pub active: Hwnd,
    pub focus: Hwnd,
    pub capture: Hwnd,
    pub menu_owner: Hwnd,
    pub move_size: Hwnd,
    pub caret: Hwnd,
    pub caret_rect: Rect,
}

#[repr(C)]
pub struct WindowClass {
    pub style: u32,
    pub proc: Proc,
    pub class_extra: i32,
    pub window_extra: i32,
    pub instance: Handle,
    pub icon: Handle,
    pub cursor: Handle,
    pub brush: Handle,
    pub menu: *const u16,
    pub name: *const u16,
}

#[repr(C)]
pub struct MonitorInfo {
    pub size: u32,
    pub monitor: Rect,
    pub work: Rect,
    pub flags: u32,
    pub device: [u16; 32],
}

#[repr(C)]
pub struct Placement {
    pub length: u32,
    pub flags: u32,
    pub show: u32,
    pub minimum: Point,
    pub maximum: Point,
    pub normal: Rect,
}

#[repr(C)]
pub struct Paint {
    pub dc: Handle,
    pub erase: i32,
    pub rect: Rect,
    pub restore: i32,
    pub update: i32,
    pub reserved: [u8; 32],
}

#[repr(C)]
pub struct MouseInput {
    pub point: Point,
    pub data: u32,
    pub flags: u32,
    pub time: u32,
    pub extra: usize,
}

#[repr(C)]
pub struct DrawItemStruct {
    pub ctl_type: u32,
    pub ctl_id: u32,
    pub item_id: u32,
    pub item_action: u32,
    pub item_state: u32,
    pub hwnd_item: Hwnd,
    pub dc: Handle,
    pub rect: Rect,
    pub item_data: usize,
}

#[repr(C)]
pub struct TrackMouseEventInfo {
    pub size: u32,
    pub flags: u32,
    pub hwnd_track: Hwnd,
    pub hover_time: u32,
}

#[repr(C)]
pub struct TrayIcon {
    pub size: u32,
    pub hwnd: Hwnd,
    pub id: u32,
    pub flags: u32,
    pub callback: u32,
    pub icon: Handle,
    pub tip: [u16; 128],
    pub state: u32,
    pub state_mask: u32,
    pub info: [u16; 256],
    pub version: u32,
    pub title: [u16; 64],
    pub info_flags: u32,
    pub guid: [u8; 16],
    pub balloon_icon: Handle,
}

pub fn wide(value: impl AsRef<std::ffi::OsStr>) -> Vec<u16> {
    value.as_ref().encode_wide().chain(Some(0)).collect()
}

pub fn text(buffer: &[u16]) -> String {
    String::from_utf16_lossy(&buffer[..buffer.iter().position(|ch| *ch == 0).unwrap_or(buffer.len())])
}

pub fn app_icon(instance: Handle, small: bool) -> Handle {
    let id = env!("WINDOW_TOSS_ICON_ID").parse::<usize>().unwrap();
    unsafe {
        if small {
            let dpi = GetDpiForSystem();
            LoadImageW(instance, id as *const u16, 1, GetSystemMetricsForDpi(49, dpi),
                GetSystemMetricsForDpi(50, dpi), 0)
        } else {
            LoadIconW(instance, id as *const u16)
        }
    }
}

pub fn point(value: isize) -> Point {
    Point { x: value as i16 as i32, y: (value >> 16) as i16 as i32 }
}

pub fn pack(point: Point) -> isize {
    (point.x as u16 as isize) | ((point.y as u16 as isize) << 16)
}

pub const WM_SIZE: u32 = 0x0005;
pub const WM_PAINT: u32 = 0x000f;
pub const WM_CLOSE: u32 = 0x0010;
pub const WM_ERASEBKGND: u32 = 0x0014;
pub const WM_DRAWITEM: u32 = 0x002b;
pub const WM_DISPLAYCHANGE: u32 = 0x007e;
pub const WM_NCHITTEST: u32 = 0x0084;
pub const WM_COMMAND: u32 = 0x0111;
pub const WM_TIMER: u32 = 0x0113;
pub const WM_MOUSEMOVE: u32 = 0x0200;
pub const WM_LBUTTONDOWN: u32 = 0x0201;
pub const WM_LBUTTONUP: u32 = 0x0202;
pub const WM_LBUTTONDBLCLK: u32 = 0x0203;
pub const WM_RBUTTONUP: u32 = 0x0205;
pub const WM_MOUSELEAVE: u32 = 0x02a3;
pub const WM_HOTKEY: u32 = 0x0312;
pub const WM_DPICHANGED: u32 = 0x02e0;
pub const WM_APP: u32 = 0x8000;
pub const BS_OWNERDRAW: u32 = 0x0000000b;
pub const ODS_SELECTED: u32 = 0x0001;
pub const ODS_FOCUS: u32 = 0x0010;
pub const SRCCOPY: u32 = 0x00cc0020;
pub const WS_CHILD: u32 = 0x40000000;
pub const WS_VISIBLE: u32 = 0x10000000;
pub const WS_TABSTOP: u32 = 0x00010000;
pub const WS_POPUP: u32 = 0x80000000;
pub const WS_EX_TOOLWINDOW: u32 = 0x80;
pub const WS_EX_LAYERED: u32 = 0x80000;
pub const WS_EX_NOACTIVATE: u32 = 0x08000000;
pub const WS_EX_TRANSPARENT: u32 = 0x20;
pub const SWP_NOSIZE: u32 = 1;
pub const SWP_NOMOVE: u32 = 2;
pub const SWP_NOZORDER: u32 = 4;
pub const SWP_NOACTIVATE: u32 = 16;
pub const SWP_SHOWWINDOW: u32 = 64;
pub const SW_HIDE: i32 = 0;
pub const SW_SHOW: i32 = 5;
pub const SW_MAXIMIZE: i32 = 3;
pub const SW_RESTORE: i32 = 9;

#[link(name = "user32")]
extern "system" {
    pub fn SetProcessDpiAwarenessContext(context: Handle) -> i32;
    pub fn RegisterClassW(class: *const WindowClass) -> u16;
    pub fn CreateWindowExW(ex: u32, class: *const u16, title: *const u16, style: u32,
        x: i32, y: i32, width: i32, height: i32, parent: Hwnd, menu: Handle,
        instance: Handle, data: *const c_void) -> Hwnd;
    pub fn DefWindowProcW(hwnd: Hwnd, message: u32, wparam: usize, lparam: isize) -> isize;
    pub fn GetMessageW(msg: *mut Msg, hwnd: Hwnd, min: u32, max: u32) -> i32;
    pub fn TranslateMessage(msg: *const Msg) -> i32;
    pub fn IsDialogMessageW(hwnd: Hwnd, msg: *mut Msg) -> i32;
    pub fn DispatchMessageW(msg: *const Msg) -> isize;
    pub fn PostQuitMessage(code: i32);
    pub fn PostMessageW(hwnd: Hwnd, message: u32, wparam: usize, lparam: isize) -> i32;
    pub fn SendMessageTimeoutW(hwnd: Hwnd, message: u32, wparam: usize, lparam: isize,
        flags: u32, timeout: u32, result: *mut usize) -> isize;
    pub fn RegisterWindowMessageW(name: *const u16) -> u32;
    pub fn DestroyWindow(hwnd: Hwnd) -> i32;
    pub fn IsWindowVisible(hwnd: Hwnd) -> i32;
    pub fn IsIconic(hwnd: Hwnd) -> i32;
    pub fn IsZoomed(hwnd: Hwnd) -> i32;
    pub fn GetAncestor(hwnd: Hwnd, flag: u32) -> Hwnd;
    pub fn GetForegroundWindow() -> Hwnd;
    pub fn SetForegroundWindow(hwnd: Hwnd) -> i32;
    pub fn GetWindowThreadProcessId(hwnd: Hwnd, process: *mut u32) -> u32;
    pub fn GetGUIThreadInfo(thread: u32, info: *mut GuiThreadInfo) -> i32;
    pub fn WindowFromPoint(point: Point) -> Hwnd;
    pub fn GetClassNameW(hwnd: Hwnd, output: *mut u16, max: i32) -> i32;
    pub fn GetWindowTextW(hwnd: Hwnd, output: *mut u16, max: i32) -> i32;
    pub fn SetWindowTextW(hwnd: Hwnd, text: *const u16) -> i32;
    pub fn GetWindowRect(hwnd: Hwnd, rect: *mut Rect) -> i32;
    pub fn GetClientRect(hwnd: Hwnd, rect: *mut Rect) -> i32;
    pub fn GetDlgItem(hwnd: Hwnd, id: i32) -> Hwnd;
    pub fn GetWindowPlacement(hwnd: Hwnd, placement: *mut Placement) -> i32;
    pub fn SetWindowPlacement(hwnd: Hwnd, placement: *const Placement) -> i32;
    pub fn ShowWindow(hwnd: Hwnd, command: i32) -> i32;
    pub fn SetWindowPos(hwnd: Hwnd, after: Hwnd, x: i32, y: i32, w: i32, h: i32, flags: u32) -> i32;
    pub fn SetLayeredWindowAttributes(hwnd: Hwnd, key: u32, alpha: u8, flags: u32) -> i32;
    pub fn EnumDisplayMonitors(dc: Handle, clip: *const Rect, proc: MonitorProc, data: isize) -> i32;
    pub fn GetMonitorInfoW(monitor: Handle, info: *mut MonitorInfo) -> i32;
    pub fn MonitorFromWindow(hwnd: Hwnd, flags: u32) -> Handle;
    pub fn MonitorFromPoint(point: Point, flags: u32) -> Handle;
    pub fn GetDpiForWindow(hwnd: Hwnd) -> u32;
    pub fn AdjustWindowRectExForDpi(rect: *mut Rect, style: u32, menu: i32, ex: u32, dpi: u32) -> i32;
    pub fn LoadCursorW(instance: Handle, name: *const u16) -> Handle;
    pub fn LoadIconW(instance: Handle, name: *const u16) -> Handle;
    pub fn LoadImageW(instance: Handle, name: *const u16, kind: u32, width: i32, height: i32, flags: u32) -> Handle;
    pub fn GetDpiForSystem() -> u32;
    pub fn GetSystemMetricsForDpi(index: i32, dpi: u32) -> i32;
    pub fn DestroyIcon(icon: Handle) -> i32;
    pub fn CreatePopupMenu() -> Handle;
    pub fn AppendMenuW(menu: Handle, flags: u32, id: usize, label: *const u16) -> i32;
    pub fn TrackPopupMenu(menu: Handle, flags: u32, x: i32, y: i32, reserved: i32, hwnd: Hwnd, rect: *const Rect) -> i32;
    pub fn DestroyMenu(menu: Handle) -> i32;
    pub fn GetCursorPos(point: *mut Point) -> i32;
    pub fn GetAsyncKeyState(key: i32) -> i16;
    pub fn RegisterHotKey(hwnd: Hwnd, id: i32, mods: u32, key: u32) -> i32;
    pub fn UnregisterHotKey(hwnd: Hwnd, id: i32) -> i32;
    pub fn SetWindowsHookExW(kind: i32, proc: Hook, module: Handle, thread: u32) -> Handle;
    pub fn CallNextHookEx(hook: Handle, code: i32, wparam: usize, lparam: isize) -> isize;
    pub fn UnhookWindowsHookEx(hook: Handle) -> i32;
    pub fn SetWinEventHook(min: u32, max: u32, module: Handle, event: Event, pid: u32, tid: u32, flags: u32) -> Handle;
    pub fn UnhookWinEvent(hook: Handle) -> i32;
    pub fn BeginPaint(hwnd: Hwnd, paint: *mut Paint) -> Handle;
    pub fn EndPaint(hwnd: Hwnd, paint: *const Paint) -> i32;
    pub fn FillRect(dc: Handle, rect: *const Rect, brush: Handle) -> i32;
    pub fn DrawTextW(dc: Handle, text: *const u16, count: i32, rect: *mut Rect, format: u32) -> i32;
    pub fn InvalidateRect(hwnd: Hwnd, rect: *const Rect, erase: i32) -> i32;
    pub fn MoveWindow(hwnd: Hwnd, x: i32, y: i32, width: i32, height: i32, redraw: i32) -> i32;
    pub fn SetTimer(hwnd: Hwnd, id: usize, millis: u32, callback: usize) -> usize;
    pub fn KillTimer(hwnd: Hwnd, id: usize) -> i32;
    pub fn TrackMouseEvent(info: *mut TrackMouseEventInfo) -> i32;
    pub fn MessageBoxW(hwnd: Hwnd, message: *const u16, title: *const u16, flags: u32) -> i32;
}

#[link(name = "gdi32")]
extern "system" {
    pub fn CreateSolidBrush(color: u32) -> Handle;
    pub fn CreatePen(style: i32, width: i32, color: u32) -> Handle;
    pub fn CreateFontW(
        height: i32, width: i32, escapement: i32, orientation: i32, weight: i32,
        italic: u32, underline: u32, strikeout: u32, charset: u32, out_precision: u32,
        clip_precision: u32, quality: u32, pitch_and_family: u32, face: *const u16,
    ) -> Handle;
    pub fn CreateCompatibleDC(dc: Handle) -> Handle;
    pub fn CreateCompatibleBitmap(dc: Handle, width: i32, height: i32) -> Handle;
    pub fn BitBlt(dst: Handle, x: i32, y: i32, width: i32, height: i32, src: Handle, sx: i32, sy: i32, rop: u32) -> i32;
    pub fn DeleteDC(dc: Handle) -> i32;
    pub fn RoundRect(dc: Handle, left: i32, top: i32, right: i32, bottom: i32, width: i32, height: i32) -> i32;
    pub fn Ellipse(dc: Handle, left: i32, top: i32, right: i32, bottom: i32) -> i32;
    pub fn SetPixelV(dc: Handle, x: i32, y: i32, color: u32) -> i32;
    pub fn DeleteObject(object: Handle) -> i32;
    pub fn SelectObject(dc: Handle, object: Handle) -> Handle;
    pub fn SetTextColor(dc: Handle, color: u32) -> u32;
    pub fn SetBkMode(dc: Handle, mode: i32) -> i32;
}

pub fn dwm_set_window_attribute(hwnd: Hwnd, attribute: u32, value: u32) {
    type DwmFn = unsafe extern "system" fn(Hwnd, u32, *const c_void, u32) -> i32;
    unsafe {
        let module = LoadLibraryW(wide("dwmapi.dll").as_ptr());
        if module == 0 {
            return;
        }
        let proc = GetProcAddress(module, b"DwmSetWindowAttribute\0".as_ptr());
        if !proc.is_null() {
            let func: DwmFn = std::mem::transmute(proc);
            let _ = func(hwnd, attribute, &value as *const u32 as *const c_void, 4);
        }
    }
}

#[link(name = "kernel32")]
extern "system" {
    pub fn GetModuleHandleW(name: *const u16) -> Handle;
    pub fn LoadLibraryW(name: *const u16) -> Handle;
    pub fn GetProcAddress(module: Handle, name: *const u8) -> *const c_void;
    pub fn CreateMutexW(attributes: *const c_void, initial: i32, name: *const u16) -> Handle;
    pub fn GetLastError() -> u32;
    pub fn CloseHandle(handle: Handle) -> i32;
    pub fn MoveFileExW(from: *const u16, to: *const u16, flags: u32) -> i32;
}

#[link(name = "shell32")]
extern "system" {
    pub fn Shell_NotifyIconW(message: u32, data: *mut TrayIcon) -> i32;
}
