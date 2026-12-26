#![windows_subsystem = "windows"]

mod config;
mod ui;
mod win;
mod window;

std::arch::global_asm!(include_str!(concat!(env!("OUT_DIR"), "/app_icon.s")));

use config::Config;
use std::{
    cell::RefCell, mem, ptr,
    sync::atomic::{AtomicBool, AtomicIsize, Ordering::Relaxed},
    time::{Duration, Instant},
};
use win::*;
use window::{Display, Window};
use window_toss_native::{gesture_direction, Direction, GestureSettings, Placement, Rect, Sample};

const RECEIVER: &str = "WindowTossRustReceiver";
const PANEL: &str = "WindowTossRustPanel";
const SETTINGS: &str = "WindowTossRustSettings";
const OVERLAY: &str = "WindowTossRustOverlay";
const TRAY: u32 = WM_APP + 1;
const DOWN: u32 = WM_APP + 2;
const MOTION: u32 = WM_APP + 3;
const UP: u32 = WM_APP + 4;
const MOVE_START: u32 = WM_APP + 5;
const CANCEL: u32 = WM_APP + 6;
const DOWN_MODIFIED: u32 = WM_APP + 7;
const MOVE_END: u32 = WM_APP + 8;
const RELEASE_TIMER: usize = 1;
const IDLE_TIMER: usize = 2;
const DRAG_TIMER: usize = 3;

const SHOW_PANEL: usize = 101;
const SHOW_SETTINGS: usize = 102;
const PICK: usize = 103;
const HIDE: usize = 104;
const PAUSE: usize = 105;
const EXIT: usize = 106;
const MODE: usize = 107;
const HOTKEYS: usize = 110;
const CARDS: usize = 111;
const GESTURE: usize = 112;
const AUTO_HIDE: usize = 113;
const TOPMOST: usize = 114;
const HOTKEY_LAYOUT: [(i32, u32); 11] = [
    (1, 0x31), (2, 0x32), (3, 0x33), (4, 0x34), (5, 0x35), (6, 0x36),
    (7, 0x25), (8, 0x27), (9, 0x26), (10, 0x28), (11, 0x4d),
];

static INPUT_TARGET: AtomicIsize = AtomicIsize::new(0);
static BUTTON_HELD: AtomicBool = AtomicBool::new(false);
static PRESSED_WINDOW: AtomicIsize = AtomicIsize::new(0);
static MOTION_QUEUED: AtomicBool = AtomicBool::new(false);
static LATEST_POINT: AtomicIsize = AtomicIsize::new(0);
static MODIFIER_LOST: AtomicBool = AtomicBool::new(false);
thread_local! {
    static STATE: RefCell<Option<App>> = const { RefCell::new(None) };
}

struct Drag {
    window: Window,
    start: Point,
    begin: Instant,
    original: Rect,
    source: Handle,
    maximized: bool,
    caption: bool,
    moving: bool,
    gesture: bool,
    samples: Vec<Sample>,
}

impl Drag {
    fn sample(&mut self, point: Point) {
        let sample = Sample { seconds: self.begin.elapsed().as_secs_f64(), x: point.x, y: point.y };
        if self.samples.last().is_some_and(|last| self.samples.len() > 1 && sample.seconds - last.seconds < 0.003) {
            *self.samples.last_mut().unwrap() = sample;
        } else {
            if self.samples.len() >= 512 {
                self.samples.drain(..256);
            }
            self.samples.push(sample);
        }
    }
}

#[derive(Clone, Copy)]
struct PendingRelease {
    window: Window,
    target: Handle,
    source: Handle,
    maximized: bool,
    deadline: Instant,
}

const RELEASE_TIMEOUT: Duration = Duration::from_millis(800);

struct App {
    instance: Handle,
    receiver: Hwnd,
    panel: Hwnd,
    settings: Hwnd,
    overlay: Hwnd,
    shell_message: u32,
    config: Config,
    selected: Option<Window>,
    selecting: bool,
    screens: Vec<Display>,
    drag: Option<Drag>,
    release: Option<PendingRelease>,
    overlay_cards: Vec<(Handle, Rect)>,
    overlay_hover: Option<Handle>,
    overlay_source: Handle,
    panel_hover: Option<Handle>,
    status: String,
    input: [Handle; 3],
    tray_icon: Handle,
    hooks_enabled: bool,
    key_status: String,
}

impl App {
    fn new(instance: Handle, receiver: Hwnd, temporary: bool, hooks_enabled: bool) -> Self {
        Self {
            instance, receiver, panel: 0, settings: 0, overlay: 0,
            shell_message: unsafe { RegisterWindowMessageW(wide("TaskbarCreated").as_ptr()) },
            config: Config::load(temporary), selected: None, selecting: false,
            screens: window::displays(), drag: None, release: None, overlay_cards: Vec::new(),
            overlay_hover: None, overlay_source: 0, panel_hover: None, status: String::new(), input: [0; 3],
            tray_icon: 0, hooks_enabled, key_status: String::new(),
        }
    }

    fn start(&mut self) -> Result<(), &'static str> {
        self.tray_icon = app_icon(self.instance, true);
        if self.tray_icon == 0 {
            return Err("無法載入 Window Toss Rust 系統匣圖示");
        }
        if !self.tray(true) {
            self.cleanup();
            return Err("無法建立 Window Toss Rust 系統匣圖示");
        }
        if self.hooks_enabled {
            INPUT_TARGET.store(self.receiver, Relaxed);
            unsafe {
                self.input[0] = SetWindowsHookExW(14, mouse_hook, self.instance, 0);
                self.input[1] = SetWindowsHookExW(13, keyboard_hook, self.instance, 0);
                self.input[2] = SetWinEventHook(0xA, 0xB, 0, win_event, 0, 0, 0);
            }
            if self.input.contains(&0) {
                self.warn("部分滑鼠事件無法監聽。仍可使用系統匣與面板。");
            }
        }
        self.register_keys();
        if let Err(error) = self.config.save() {
            self.warn(&format!("無法儲存設定：{error}"));
        }
        Ok(())
    }

    fn cleanup(&mut self) {
        INPUT_TARGET.store(0, Relaxed);
        unsafe {
            for (id, _) in HOTKEY_LAYOUT {
                UnregisterHotKey(self.receiver, id);
            }
            for hook in self.input[..2].iter().copied().filter(|hook| *hook != 0) {
                UnhookWindowsHookEx(hook);
            }
            if self.input[2] != 0 {
                UnhookWinEvent(self.input[2]);
            }
        }
        self.tray(false);
        if self.tray_icon != 0 {
            unsafe { DestroyIcon(self.tray_icon) };
            self.tray_icon = 0;
        }
    }

    fn register_keys(&mut self) {
        self.key_status.clear();
        for (id, _) in HOTKEY_LAYOUT {
            unsafe { UnregisterHotKey(self.receiver, id) };
        }
        if !self.hooks_enabled || !self.config.hotkeys {
            self.key_status = "全域快捷鍵已關閉".into();
            self.sync_controls();
            return;
        }
        let mut primary_conflicts = Vec::new();
        for (modifiers, prefix) in [(0x4003, "Ctrl + Alt"), (0x4007, "Ctrl + Alt + Shift")] {
            let mut failures = Vec::new();
            for (id, key) in HOTKEY_LAYOUT {
                unsafe { UnregisterHotKey(self.receiver, id) };
                if unsafe { RegisterHotKey(self.receiver, id, modifiers, key) } == 0 {
                    let error = unsafe { GetLastError() };
                    let label = key_label(key);
                    if modifiers == 0x4003 {
                        primary_conflicts.push(label.clone());
                    }
                    failures.push(format!("{prefix} + {label}（錯誤 {error}）"));
                }
            }
            if failures.is_empty() {
                self.key_status = if modifiers == 0x4007 {
                    fallback_key_status(&primary_conflicts)
                } else {
                    format!("{prefix} + 1～6／方向鍵／M")
                };
                break;
            }
            if modifiers == 0x4007 {
                self.key_status = format!("無法註冊：{}", failures.join("、"));
                self.warn("部分快捷鍵無法註冊，請在設定查看詳細資訊；可從系統匣開啟面板選屏或使用拖曳浮窗。");
                self.show_panel(false);
            }
        }
        self.sync_controls();
    }

    fn tray_data(&self) -> TrayIcon {
        let mut data: TrayIcon = unsafe { mem::zeroed() };
        data.size = mem::size_of::<TrayIcon>() as u32;
        data.hwnd = self.receiver;
        data.id = 1;
        data
    }

    fn tray(&self, add: bool) -> bool {
        let mut data = self.tray_data();
        data.flags = 7;
        data.callback = TRAY;
        data.icon = self.tray_icon;
        let label = wide("Window Toss Rust · 視窗拋接");
        data.tip[..label.len()].copy_from_slice(&label);
        unsafe { Shell_NotifyIconW(if add { 0 } else { 2 }, &mut data) != 0 }
    }

    fn warn(&mut self, message: &str) {
        self.status = message.to_owned();
        self.redraw(self.panel);
        let mut data = self.tray_data();
        data.flags = 16;
        data.info_flags = 2;
        for (target, content) in [(&mut data.info[..], message), (&mut data.title[..], "Window Toss Rust")] {
            let capacity = target.len().saturating_sub(1);
            for (dest, ch) in target.iter_mut().take(capacity).zip(content.encode_utf16()) {
                *dest = ch;
            }
        }
        unsafe { Shell_NotifyIconW(1, &mut data) };
    }

    fn redraw(&self, hwnd: Hwnd) {
        if hwnd != 0 {
            unsafe { InvalidateRect(hwnd, ptr::null(), 0) };
        }
    }

    fn show_panel(&mut self, remember_foreground: bool) {
        if remember_foreground {
            if let Some(window) = self.external_foreground() {
                self.selected = Some(window);
            }
        }
        self.screens = window::displays();
        if self.panel == 0 {
            self.panel = ui::build_panel(self.instance);
            if self.panel == 0 {
                self.warn("無法建立控制面板");
                return;
            }
        }
        self.update_topmost();
        self.sync_controls();
        unsafe { ShowWindow(self.panel, SW_SHOW); SetForegroundWindow(self.panel); }
        self.redraw(self.panel);
    }

    fn external_foreground(&self) -> Option<Window> {
        Window::current().filter(|window| window.hwnd != self.panel && window.hwnd != self.settings)
    }

    fn show_settings(&mut self) {
        if self.settings == 0 {
            self.settings = ui::build_settings(self.instance);
            if self.settings == 0 {
                self.warn("無法建立設定視窗");
                return;
            }
        }
        self.sync_controls();
        unsafe { ShowWindow(self.settings, SW_SHOW); SetForegroundWindow(self.settings); }
    }

    fn selected_mode(&self) -> &'static str {
        match self.config.mode {
            Placement::Preserve => "保持原狀",
            Placement::Center => "置中",
            Placement::Maximize => "最大化",
        }
    }

    fn flags(&self) -> [(usize, bool); 6] {
        [
            (PAUSE, self.config.paused), (HOTKEYS, self.config.hotkeys), (CARDS, self.config.drag_targets),
            (GESTURE, self.config.gesture), (AUTO_HIDE, self.config.auto_hide), (TOPMOST, self.config.topmost),
        ]
    }

    fn sync_controls(&self) {
        unsafe {
            if self.panel != 0 {
                let mode = ui::control(self.panel, MODE);
                SetWindowTextW(mode, wide(format!("放置：{}", self.selected_mode())).as_ptr());
                self.redraw(mode);
            }
            if self.settings != 0 {
                for (id, _) in self.flags() {
                    self.redraw(ui::control(self.settings, id));
                }
                self.redraw(self.settings);
            }
        }
    }

    fn update_topmost(&self) {
        if self.panel != 0 {
            unsafe {
                SetWindowPos(self.panel, if self.config.topmost { -1 } else { -2 }, 0, 0, 0, 0,
                    SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE);
            }
        }
    }

    fn popup(&mut self) {
        if let Some(window) = self.external_foreground() {
            self.selected = Some(window);
        }
        unsafe {
            let menu = CreatePopupMenu();
            if menu == 0 {
                return;
            }
            for (id, label) in [(SHOW_PANEL, "開啟控制面板"), (SHOW_SETTINGS, "開啟設定"),
                (PAUSE, "暫停所有拋接"), (CARDS, "拖曳螢幕浮窗"), (EXIT, "結束程式")] {
                let checked = self.flags().iter().any(|(flag, active)| *flag == id && *active);
                AppendMenuW(menu, if checked { 8 } else { 0 }, id, wide(label).as_ptr());
            }
            let mut point = Point::default();
            GetCursorPos(&mut point);
            SetForegroundWindow(self.receiver);
            let command = TrackPopupMenu(menu, 0x0182, point.x, point.y, 0, self.receiver, ptr::null());
            DestroyMenu(menu);
            PostMessageW(self.receiver, 0, 0, 0);
            self.command(command as usize);
        }
    }

    fn command(&mut self, id: usize) {
        match id {
            SHOW_PANEL => return self.show_panel(true),
            SHOW_SETTINGS => return self.show_settings(),
            EXIT => return unsafe { PostQuitMessage(0) },
            PICK => {
                self.selecting = true;
                unsafe { ShowWindow(self.panel, SW_HIDE) };
                return;
            }
            HIDE => return self.hide_panel(),
            MODE => self.config.mode = match self.config.mode {
                Placement::Preserve => Placement::Center,
                Placement::Center => Placement::Maximize,
                Placement::Maximize => Placement::Preserve,
            },
            PAUSE => {
                self.config.paused = !self.config.paused;
                self.cancel();
            }
            HOTKEYS => {
                self.config.hotkeys = !self.config.hotkeys;
                self.register_keys();
            }
            CARDS => {
                self.config.drag_targets = !self.config.drag_targets;
                self.cancel();
            }
            GESTURE => {
                self.config.gesture = !self.config.gesture;
                self.cancel();
            }
            AUTO_HIDE => self.config.auto_hide = !self.config.auto_hide,
            TOPMOST => {
                self.config.topmost = !self.config.topmost;
                self.update_topmost();
            }
            _ => return,
        }
        if let Err(error) = self.config.save() {
            self.warn(&format!("無法儲存設定：{error}"));
        }
        self.sync_controls();
        self.redraw(self.panel);
    }

    fn hide_panel(&self) {
        unsafe { ShowWindow(self.panel, SW_HIDE) };
    }

    fn hotkey(&mut self, id: usize) {
        if id == 11 {
            self.show_panel(true);
            return;
        }
        if self.config.paused {
            return;
        }
        let Some(window) = Window::current() else { return };
        let window = if window.hwnd == self.panel {
            let Some(selected) = self.selected else { return };
            selected
        } else {
            window
        };
        self.screens = window::displays();
        let target = match id {
            1..=6 => self.screens.get(id - 1).map(|screen| screen.handle),
            7..=10 => window::neighbor(&self.screens, window::monitor(window.hwnd),
                [Direction::Left, Direction::Right, Direction::Up, Direction::Down][id - 7]),
            _ => None,
        };
        if let Some(target) = target {
            self.move_window(window, target, None);
        }
    }

    fn move_window(&mut self, window: Window, target: Handle, origin: Option<(Handle, bool)>) {
        if self.config.paused {
            return;
        }
        match window::toss(window, target, origin, self.config.mode) {
            Ok(()) => {
                self.status = "已移動視窗".into();
                if self.config.auto_hide && window.hwnd != self.panel && window.hwnd != self.settings {
                    self.hide_panel();
                }
                self.redraw(self.panel);
            }
            Err(error) => self.warn(error),
        }
    }

    fn mouse_down(&mut self, hwnd: Hwnd, point: Point, modifiers: bool) {
        // A queued drop must never reposition a window the user has grabbed again.
        if self.release.is_some_and(|pending| pending.window.hwnd == hwnd) {
            self.release = None;
            unsafe { KillTimer(self.receiver, RELEASE_TIMER) };
        }
        if self.selecting {
            self.selecting = false;
            self.selected = Window::identify(hwnd);
            self.status = if self.selected.is_some() { "已選取視窗".into() } else { "找不到可移動的視窗".into() };
            self.show_panel(false);
            return;
        }
        self.hide_overlay();
        self.drag = None;
        if self.config.paused || (!self.config.drag_targets && !(self.config.gesture && modifiers)) {
            return;
        }
        let Some(window) = Window::identify(hwnd) else { return };
        let Some(caption) = window::caption(window, point) else { return };
        let Some(original) = window::rect(window.hwnd) else { return };
        let begin = Instant::now();
        self.drag = Some(Drag {
            window, start: point, begin, original, source: window::monitor(window.hwnd),
            maximized: unsafe { IsZoomed(window.hwnd) != 0 }, caption, moving: false,
            gesture: self.config.gesture && modifiers && caption,
            samples: vec![Sample { seconds: 0.0, x: point.x, y: point.y }],
        });
        if self.config.drag_targets {
            unsafe { SetTimer(self.receiver, DRAG_TIMER, 25, 0) };
        }
    }

    fn move_start(&mut self, hwnd: Hwnd) {
        if let Some(drag) = self.drag.as_mut().filter(|drag| drag.window.hwnd == hwnd) {
            drag.moving = true;
            self.maybe_show_overlay();
        }
    }

    fn motion(&mut self, point: Point) {
        if let Some(drag) = self.drag.as_mut() {
            if drag.gesture {
                drag.sample(point);
            }
        }
        self.check_drag();
        self.update_hover(point);
    }

    fn update_hover(&mut self, point: Point) {
        let hover = self.drop_target(point);
        if self.overlay_hover != hover {
            self.overlay_hover = hover;
            self.redraw(self.overlay);
        }
    }

    fn check_drag(&mut self) {
        if let Some(drag) = self.drag.as_mut() {
            if !drag.moving && drag.window.in_move_size() {
                drag.moving = true;
            }
        }
        self.maybe_show_overlay();
    }

    fn maybe_show_overlay(&mut self) {
        if !self.config.drag_targets || !self.overlay_cards.is_empty() {
            return;
        }
        let Some(drag) = self.drag.as_ref().filter(|drag| drag.moving) else { return };
        let translated = || {
            let old = drag.original;
            window::rect(drag.window.hwnd).is_some_and(|now| {
                now.right - now.left == old.right - old.left
                    && now.bottom - now.top == old.bottom - old.top
                    && (i64::from(now.left) - i64::from(old.left)).abs()
                        + (i64::from(now.top) - i64::from(old.top)).abs() >= 3
            })
        };
        if drag.caption || translated() {
            self.show_overlay();
        }
    }

    fn mouse_up(&mut self, point: Point, modifiers: bool) {
        let target = self.drop_target(point);
        self.hide_overlay();
        let Some(mut drag) = self.drag.take().filter(|drag| drag.moving) else { return };
        let target = target.or_else(|| {
            if !drag.gesture || !modifiers || self.input[1] == 0 || self.input[2] == 0 {
                return None;
            }
            drag.sample(point);
            let direction = gesture_direction(&drag.samples, (drag.start.x, drag.start.y), &GestureSettings::default())?;
            window::neighbor(&window::displays(), drag.source, direction)
        });
        if let Some(target) = target {
            self.release = Some(PendingRelease {
                window: drag.window,
                target,
                source: drag.source,
                maximized: drag.maximized,
                deadline: Instant::now() + RELEASE_TIMEOUT,
            });
            self.finish_release();
        }
    }

    fn finish_release(&mut self) {
        unsafe { KillTimer(self.receiver, RELEASE_TIMER) };
        let Some(pending) = self.release else { return };
        if BUTTON_HELD.load(Relaxed) && PRESSED_WINDOW.load(Relaxed) == pending.window.hwnd {
            self.release = None;
            return;
        }
        if pending.window.in_move_size() {
            if Instant::now() < pending.deadline {
                // Most drops complete on MOVESIZEEND. Keep a short bounded fallback for
                // applications whose end notification is delayed.
                unsafe { SetTimer(self.receiver, RELEASE_TIMER, 15, 0) };
                return;
            }
            self.release = None;
            self.warn("目標視窗拖曳未結束，已取消本次拋接");
            return;
        }
        self.release = None;
        self.move_window(pending.window, pending.target, Some((pending.source, pending.maximized)));
    }

    fn show_overlay(&mut self) {
        let Some(drag) = self.drag.as_ref() else { return };
        if !self.config.drag_targets || self.config.paused || !self.overlay_cards.is_empty() {
            return;
        }
        self.screens = window::displays();
        if self.screens.len() <= 1 {
            return;
        }
        if self.overlay == 0 {
            self.overlay = ui::build_overlay(self.instance);
            if self.overlay == 0 {
                return;
            }
        }
        let around = unsafe { MonitorFromPoint(drag.start, 2) };
        let Some(screen) = self.screens.iter().find(|screen| screen.handle == around) else { return };
        let dpi = unsafe { GetDpiForWindow(drag.window.hwnd) }.max(96);
        let (bounds, cards) = ui::overlay_layout(&self.screens, screen.work, drag.start, dpi);
        self.overlay_cards = cards;
        self.overlay_source = drag.source;
        unsafe {
            SetWindowPos(self.overlay, -1, bounds.left, bounds.top, bounds.right - bounds.left,
                bounds.bottom - bounds.top, SWP_NOACTIVATE | SWP_SHOWWINDOW);
        }
        self.redraw(self.overlay);
    }

    fn drop_target(&self, point: Point) -> Option<Handle> {
        self.overlay_cards.iter()
            .find(|(handle, rect)| *handle != self.overlay_source && ui::contains(*rect, point))
            .map(|(handle, _)| *handle)
    }

    fn hide_overlay(&mut self) {
        unsafe { KillTimer(self.receiver, DRAG_TIMER) };
        self.overlay_cards.clear();
        self.overlay_hover = None;
        if self.overlay != 0 {
            unsafe { ShowWindow(self.overlay, SW_HIDE) };
        }
    }

    fn cancel(&mut self) {
        unsafe { KillTimer(self.receiver, RELEASE_TIMER) };
        self.drag = None;
        self.release = None;
        self.hide_overlay();
        if self.selecting {
            self.selecting = false;
            self.show_panel(false);
        }
    }
}

fn modifiers() -> bool {
    unsafe { GetAsyncKeyState(0x12) < 0 && GetAsyncKeyState(0x10) < 0 }
}

fn input_point(point: Point) -> isize {
    (point.x as u32 as u64 | ((point.y as u32 as u64) << 32)) as isize
}

fn read_point(packet: isize) -> Point {
    Point { x: packet as i32, y: (packet >> 32) as i32 }
}

unsafe extern "system" fn mouse_hook(code: i32, message: usize, data: isize) -> isize {
    let receiver = INPUT_TARGET.load(Relaxed);
    if code >= 0 && receiver != 0 && data != 0 {
        let event = &*(data as *const MouseInput);
        if event.flags & 2 == 0 {
            let point = input_point(event.point);
            match message as u32 {
                WM_LBUTTONDOWN => {
                    let hwnd = window::root_at(event.point);
                    PRESSED_WINDOW.store(hwnd, Relaxed);
                    BUTTON_HELD.store(true, Relaxed);
                    MODIFIER_LOST.store(false, Relaxed);
                    LATEST_POINT.store(point, Relaxed);
                    let message = if modifiers() { DOWN_MODIFIED } else { DOWN };
                    PostMessageW(receiver, message, hwnd as usize, point);
                }
                WM_MOUSEMOVE if BUTTON_HELD.load(Relaxed) => {
                    if !modifiers() {
                        MODIFIER_LOST.store(true, Relaxed);
                    }
                    LATEST_POINT.store(point, Relaxed);
                    if !MOTION_QUEUED.swap(true, Relaxed) && PostMessageW(receiver, MOTION, 0, 0) == 0 {
                        MOTION_QUEUED.store(false, Relaxed);
                    }
                }
                WM_LBUTTONUP if BUTTON_HELD.swap(false, Relaxed) => {
                    PostMessageW(receiver, UP, usize::from(modifiers() && !MODIFIER_LOST.load(Relaxed)), point);
                }
                _ => {}
            }
        }
    }
    CallNextHookEx(0, code, message, data)
}

unsafe extern "system" fn keyboard_hook(code: i32, message: usize, data: isize) -> isize {
    if code >= 0 && data != 0 {
        let key = *(data as *const u32);
        if matches!(message, 0x100 | 0x104) && key == 27 {
            let receiver = INPUT_TARGET.load(Relaxed);
            if receiver != 0 {
                PostMessageW(receiver, CANCEL, 0, 0);
            }
        }
        if BUTTON_HELD.load(Relaxed) && matches!(message, 0x101 | 0x105)
            && matches!(key, 0x10 | 0x12 | 0xa0 | 0xa1 | 0xa4 | 0xa5) {
            MODIFIER_LOST.store(true, Relaxed);
        }
    }
    CallNextHookEx(0, code, message, data)
}

unsafe extern "system" fn win_event(_: Handle, event: u32, hwnd: Hwnd, object: i32, child: i32, _: u32, _: u32) {
    let receiver = INPUT_TARGET.load(Relaxed);
    if receiver != 0 && object == 0 && child == 0 {
        PostMessageW(receiver, if event == 0xB { MOVE_END } else { MOVE_START }, 0, hwnd);
    }
}

unsafe extern "system" fn dispatch(hwnd: Hwnd, message: u32, wparam: usize, lparam: isize) -> isize {
    let result = STATE.with(|state| {
        let Ok(mut state) = state.try_borrow_mut() else { return None };
        let Some(app) = state.as_mut() else { return None };
        let is_panel = hwnd == app.panel && app.panel != 0;
        let is_settings = hwnd == app.settings && app.settings != 0;
        let is_overlay = hwnd == app.overlay && app.overlay != 0;
        match message {
            WM_ERASEBKGND if is_panel || is_settings || is_overlay => return Some(1),
            WM_DRAWITEM if (is_panel || is_settings) && lparam != 0 => {
                ui::draw_item(app, &*(lparam as *const DrawItemStruct), is_settings);
                return Some(1);
            }
            WM_CLOSE if is_panel || is_settings => { ShowWindow(hwnd, SW_HIDE); }
            WM_CLOSE if hwnd == app.receiver => PostQuitMessage(0),
            WM_COMMAND => app.command(wparam & 0xffff),
            WM_HOTKEY => app.hotkey(wparam),
            WM_DISPLAYCHANGE => {
                app.cancel();
                app.screens = window::displays();
                app.panel_hover = None;
                app.redraw(app.panel);
            }
            WM_DPICHANGED if is_panel || is_settings => {
                let bounds = *(lparam as *const Rect);
                SetWindowPos(hwnd, 0, bounds.left, bounds.top, bounds.right - bounds.left,
                    bounds.bottom - bounds.top, SWP_NOZORDER | SWP_NOACTIVATE);
                ui::layout_controls(hwnd, is_settings);
                app.redraw(hwnd);
            }
            WM_SIZE if is_panel || is_settings => {
                ui::layout_controls(hwnd, is_settings);
                app.redraw(hwnd);
            }
            WM_PAINT if is_panel => ui::paint_panel(app),
            WM_PAINT if is_settings => ui::paint_settings(app),
            WM_PAINT if is_overlay => ui::paint_overlay(app),
            WM_MOUSEMOVE if is_panel => {
                let mut tme = TrackMouseEventInfo {
                    size: mem::size_of::<TrackMouseEventInfo>() as u32,
                    flags: 2,
                    hwnd_track: hwnd,
                    hover_time: 0,
                };
                TrackMouseEvent(&mut tme);
                let hover = ui::panel_cards(app.panel, &app.screens).into_iter()
                    .find(|(_, bounds)| ui::contains(*bounds, point(lparam)))
                    .map(|(handle, _)| handle);
                if app.panel_hover != hover {
                    app.panel_hover = hover;
                    app.redraw(app.panel);
                }
            }
            WM_MOUSELEAVE if is_panel => {
                if app.panel_hover.take().is_some() {
                    app.redraw(app.panel);
                }
            }
            WM_LBUTTONUP if is_panel => {
                let clicked = ui::panel_cards(app.panel, &app.screens).into_iter()
                    .find(|(_, bounds)| ui::contains(*bounds, point(lparam)));
                if let (Some((target, _)), Some(window)) = (clicked, app.selected) {
                    app.move_window(window, target, None);
                }
            }
            TRAY if lparam as u32 == WM_RBUTTONUP => app.popup(),
            TRAY if lparam as u32 == WM_LBUTTONDBLCLK => app.show_panel(true),
            DOWN | DOWN_MODIFIED => app.mouse_down(wparam as Hwnd, read_point(lparam), message == DOWN_MODIFIED),
            MOTION => {
                MOTION_QUEUED.store(false, Relaxed);
                app.motion(read_point(LATEST_POINT.load(Relaxed)));
            }
            UP => app.mouse_up(read_point(lparam), wparam != 0),
            MOVE_START => app.move_start(lparam),
            MOVE_END => {
                if app.release.is_some_and(|pending| pending.window.hwnd == lparam) {
                    app.finish_release();
                } else if BUTTON_HELD.load(Relaxed)
                    && app.drag.as_ref().is_some_and(|drag| drag.window.hwnd == lparam)
                {
                    app.cancel();
                }
            }
            CANCEL => app.cancel(),
            WM_TIMER if wparam == RELEASE_TIMER => app.finish_release(),
            WM_TIMER if wparam == IDLE_TIMER => PostQuitMessage(0),
            WM_TIMER if wparam == DRAG_TIMER => {
                if BUTTON_HELD.load(Relaxed) {
                    app.check_drag();
                    if !app.overlay_cards.is_empty() {
                        let mut cursor = Point::default();
                        if GetCursorPos(&mut cursor) != 0 {
                            app.update_hover(cursor);
                        }
                    }
                } else {
                    KillTimer(hwnd, DRAG_TIMER);
                }
            }
            _ if app.shell_message != 0 && message == app.shell_message => { app.tray(true); }
            _ => return None,
        }
        Some(0)
    });
    result.unwrap_or_else(|| DefWindowProcW(hwnd, message, wparam, lparam))
}

fn run() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    unsafe { SetProcessDpiAwarenessContext(-4) };
    let instance = unsafe { GetModuleHandleW(ptr::null()) };
    if args.iter().any(|value| value == "--diagnose") {
        for display in window::displays() {
            println!("{} {:?}", display.geometry.id, display.work);
        }
        return Ok(());
    }
    let temporary = args.iter().any(|value| value == "--temporary");
    let idle_ms = args.windows(2).find(|pair| pair[0] == "--exit-after-ms")
        .and_then(|pair| pair[1].parse::<u32>().ok()).filter(|millis| *millis > 0);
    let smoke = args.iter().any(|value| value == "--smoke-test");
    let show_panel = args.iter().any(|value| value == "--panel");
    let mutex = unsafe { CreateMutexW(ptr::null(), 0, wide("Local\\WindowToss.V1").as_ptr()) };
    if mutex == 0 {
        return Err("無法鎖定單一執行個體".into());
    }
    if unsafe { GetLastError() } == 183 {
        unsafe { CloseHandle(mutex) };
        return Err("Window Toss 已在執行。請從目前的系統匣圖示結束程式後再切換版本。".into());
    }
    let result = run_session(instance, temporary || smoke, smoke, show_panel, idle_ms);
    unsafe { CloseHandle(mutex) };
    result
}

fn run_session(instance: Handle, temporary: bool, smoke: bool, show_panel: bool, idle_ms: Option<u32>) -> Result<(), String> {
    ui::register(instance)?;
    let receiver = ui::receiver(instance);
    if receiver == 0 {
        return Err("無法建立 Win32 訊息視窗".into());
    }
    let mut app = App::new(instance, receiver, temporary, true);
    if let Err(error) = app.start() {
        unsafe { DestroyWindow(receiver) };
        return Err(error.into());
    }
    if smoke || show_panel {
        app.show_panel(false);
    }
    if smoke {
        app.show_settings();
        if app.panel == 0 || app.settings == 0 {
            app.cleanup();
            unsafe { DestroyWindow(receiver) };
            return Err("介面啟動測試失敗".into());
        }
    }
    STATE.with(|slot| *slot.borrow_mut() = Some(app));
    let mut message: Msg = unsafe { mem::zeroed() };
    let result = unsafe {
        if let Some(ms) = idle_ms.or(smoke.then_some(1500)) {
            SetTimer(receiver, IDLE_TIMER, ms, 0);
        }
        loop {
            match GetMessageW(&mut message, 0, 0, 0) {
                -1 => break Err("Windows 訊息迴圈發生錯誤".into()),
                0 => break Ok(()),
                _ => {
                    let foreground = GetForegroundWindow();
                    let dialog = STATE.with(|slot| slot.borrow().as_ref().is_some_and(|app| {
                        foreground != 0 && (foreground == app.panel || foreground == app.settings)
                    }));
                    if !dialog || IsDialogMessageW(foreground, &mut message) == 0 {
                        TranslateMessage(&message);
                        DispatchMessageW(&message);
                    }
                }
            }
        }
    };
    if let Some(mut app) = STATE.with(|slot| slot.borrow_mut().take()) {
        app.cleanup();
        for hwnd in [app.overlay, app.settings, app.panel, receiver] {
            if hwnd != 0 {
                unsafe { DestroyWindow(hwnd) };
            }
        }
    }
    result
}

fn key_label(key: u32) -> String {
    match key {
        0x25 => "左".into(),
        0x27 => "右".into(),
        0x26 => "上".into(),
        0x28 => "下".into(),
        _ => char::from_u32(key).unwrap().to_string(),
    }
}

fn fallback_key_status(primary_conflicts: &[String]) -> String {
    if primary_conflicts.is_empty() {
        "Ctrl + Alt + Shift + 1～6／方向鍵／M".into()
    } else {
        format!(
            "Ctrl + Alt + Shift + 1～6／方向鍵／M（原 Ctrl + Alt 衝突：{}）",
            primary_conflicts.join("、")
        )
    }
}

fn main() {
    if let Err(error) = run() {
        if std::env::args().skip(1).any(|flag| flag.starts_with("--")) {
            eprintln!("{error}");
        } else {
            unsafe { MessageBoxW(0, wide(&error).as_ptr(), wide("Window Toss Rust").as_ptr(), 0x30) };
        }
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn key_label_maps_arrows_and_alphanumeric_keys() {
        assert_eq!(key_label(0x25), "左");
        assert_eq!(key_label(0x27), "右");
        assert_eq!(key_label(0x26), "上");
        assert_eq!(key_label(0x28), "下");
        assert_eq!(key_label(0x31), "1");
        assert_eq!(key_label(0x4d), "M");
    }

    #[test]
    fn fallback_key_status_formats_conflicts() {
        assert_eq!(fallback_key_status(&[]), "Ctrl + Alt + Shift + 1～6／方向鍵／M");
        assert_eq!(
            fallback_key_status(&["左".into(), "右".into()]),
            "Ctrl + Alt + Shift + 1～6／方向鍵／M（原 Ctrl + Alt 衝突：左、右）"
        );
    }
}
