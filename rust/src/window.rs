use crate::win::*;
use std::{mem, ptr};
use window_toss_native::{destination, directional_monitor, Direction, Monitor, Placement, Rect};

pub struct Display {
    pub handle: Handle,
    pub geometry: Monitor,
    pub work: Rect,
    pub primary: bool,
}

pub fn displays() -> Vec<Display> {
    unsafe extern "system" fn collect(handle: Handle, _: Handle, _: *mut Rect, data: isize) -> i32 {
        let mut info: MonitorInfo = mem::zeroed();
        info.size = mem::size_of::<MonitorInfo>() as u32;
        if GetMonitorInfoW(handle, &mut info) != 0 {
            (*(data as *mut Vec<Display>)).push(Display {
                handle,
                geometry: Monitor { id: text(&info.device), rect: info.monitor },
                work: info.work,
                primary: info.flags & 1 != 0,
            });
        }
        1
    }
    let mut result: Vec<Display> = Vec::new();
    unsafe { EnumDisplayMonitors(0, ptr::null(), collect, &mut result as *mut _ as isize) };
    result.sort_by(|a, b| b.primary.cmp(&a.primary).then_with(|| a.geometry.id.cmp(&b.geometry.id)));
    result
}

pub fn rect(hwnd: Hwnd) -> Option<Rect> {
    let mut bounds: Rect = unsafe { mem::zeroed() };
    (unsafe { GetWindowRect(hwnd, &mut bounds) } != 0).then_some(bounds)
}

pub fn monitor(hwnd: Hwnd) -> Handle {
    unsafe { MonitorFromWindow(hwnd, 2) }
}

pub fn neighbor(displays: &[Display], source: Handle, direction: Direction) -> Option<Handle> {
    let id = &displays.iter().find(|item| item.handle == source)?.geometry.id;
    let geometry: Vec<_> = displays.iter().map(|item| Monitor {
        id: item.geometry.id.clone(), rect: item.geometry.rect,
    }).collect();
    let selected = directional_monitor(&geometry, id, direction, 65.0)?;
    displays.iter().find(|item| item.geometry.id == selected.id).map(|item| item.handle)
}

pub fn class_name(hwnd: Hwnd) -> String {
    let mut buffer = [0; 256];
    unsafe { GetClassNameW(hwnd, buffer.as_mut_ptr(), buffer.len() as i32) };
    text(&buffer)
}

pub fn title(hwnd: Hwnd) -> String {
    let mut buffer = [0; 512];
    unsafe { GetWindowTextW(hwnd, buffer.as_mut_ptr(), buffer.len() as i32) };
    text(&buffer)
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub struct Window {
    pub hwnd: Hwnd,
    thread: u32,
    process: u32,
}

impl Window {
    pub fn identify(hwnd: Hwnd) -> Option<Self> {
        unsafe {
            if hwnd == 0 || IsWindowVisible(hwnd) == 0 || IsIconic(hwnd) != 0 || GetAncestor(hwnd, 2) != hwnd {
                return None;
            }
            if matches!(class_name(hwnd).as_str(),
                "Progman" | "WorkerW" | "Shell_TrayWnd" | "Shell_SecondaryTrayWnd" |
                "WindowTossRustReceiver" | "WindowTossRustOverlay") {
                return None;
            }
            let mut process = 0;
            let thread = GetWindowThreadProcessId(hwnd, &mut process);
            (thread != 0).then_some(Self { hwnd, thread, process })
        }
    }

    pub fn current() -> Option<Self> {
        Self::identify(unsafe { GetForegroundWindow() })
    }

    pub fn valid(self) -> bool {
        Self::identify(self.hwnd) == Some(self)
    }

    pub fn in_move_size(self) -> bool {
        let mut info: GuiThreadInfo = unsafe { mem::zeroed() };
        info.size = mem::size_of::<GuiThreadInfo>() as u32;
        (unsafe { GetGUIThreadInfo(self.thread, &mut info) } != 0)
            && info.flags & 2 != 0
            && info.move_size == self.hwnd
    }
}

pub fn root_at(point: Point) -> Hwnd {
    unsafe { GetAncestor(WindowFromPoint(point), 2) }
}

pub fn caption(window: Window, point: Point) -> Option<bool> {
    let mut result = 0;
    if unsafe { SendMessageTimeoutW(window.hwnd, WM_NCHITTEST, 0, pack(point), 2, 35, &mut result) } == 0 {
        return Some(false);
    }
    match result {
        2 => Some(true),
        8..=17 | 20 | 21 => None,
        _ => {
            let bounds = rect(window.hwnd)?;
            let dpi = unsafe { GetDpiForWindow(window.hwnd) }.max(96) as i32;
            let local_x = point.x - bounds.left;
            let local_y = point.y - bounds.top;
            let explorer = matches!(class_name(window.hwnd).as_str(), "CabinetWClass" | "ExploreWClass");
            Some(explorer && (16 * dpi / 96..bounds.right - bounds.left - 140 * dpi / 96).contains(&local_x)
                && (8 * dpi / 96..48 * dpi / 96).contains(&local_y))
        }
    }
}

fn place(hwnd: Hwnd, bounds: Rect) -> bool {
    unsafe {
        SetWindowPos(hwnd, 0, bounds.left, bounds.top, bounds.right - bounds.left,
            bounds.bottom - bounds.top, SWP_NOZORDER | SWP_NOACTIVATE) != 0
    }
}

pub fn toss(window: Window, target: Handle, origin: Option<(Handle, bool)>, mode: Placement) -> Result<(), &'static str> {
    let screens = displays();
    let target = screens.iter().find(|item| item.handle == target).ok_or("找不到目標螢幕")?;
    if !window.valid() {
        return Err("目標視窗已關閉或最小化");
    }
    let hwnd = window.hwnd;
    let source_handle = origin.map_or_else(|| monitor(hwnd), |(handle, _)| handle);
    let source = screens.iter().find(|item| item.handle == source_handle).ok_or("找不到來源螢幕")?;
    let mut answer = 0;
    if unsafe { SendMessageTimeoutW(hwnd, 0, 0, 0, 2, 100, &mut answer) } == 0 {
        return Err("目標視窗無回應或拒絕存取");
    }
    let old_rect = rect(hwnd).ok_or("讀取視窗位置失敗")?;
    let mut old: crate::win::Placement = unsafe { mem::zeroed() };
    old.length = mem::size_of::<crate::win::Placement>() as u32;
    if unsafe { GetWindowPlacement(hwnd, &mut old) } == 0 {
        return Err("讀取視窗狀態失敗");
    }
    let maximized = unsafe { IsZoomed(hwnd) != 0 };
    let restore_maximized = origin.map_or(maximized, |(_, state)| state);
    let moved = (|| {
        if maximized {
            unsafe { ShowWindow(hwnd, SW_RESTORE) };
        }
        let normal = rect(hwnd)?;
        // Windows already moved a caption drag before delivering the release event.
        let source_work = if origin.is_some() {
            screens.iter().find(|item| item.handle == monitor(hwnd)).map_or(source.work, |item| item.work)
        } else {
            source.work
        };
        let bounds = destination(normal, source_work, target.work, mode)?;
        if !window.valid() || !place(hwnd, bounds) {
            return None;
        }
        if mode == Placement::Maximize || (mode == Placement::Preserve && restore_maximized) {
            unsafe { ShowWindow(hwnd, SW_MAXIMIZE) };
        } else {
            let actual = rect(hwnd)?;
            let corrected = destination(actual, target.work, target.work, Placement::Preserve)?;
            if actual != corrected && !place(hwnd, corrected) {
                return None;
            }
            let actual = rect(hwnd)?;
            if actual.left < target.work.left - 2 || actual.top < target.work.top - 2
                || actual.right > target.work.right + 2 || actual.bottom > target.work.bottom + 2 {
                return None;
            }
        }
        (monitor(hwnd) == target.handle).then_some(())
    })();
    if moved.is_some() {
        return Ok(());
    }
    if window.valid() {
        unsafe { SetWindowPlacement(hwnd, &old) };
        if !maximized {
            place(hwnd, old_rect);
        }
    }
    Err("未能確認跨螢幕移動")
}
