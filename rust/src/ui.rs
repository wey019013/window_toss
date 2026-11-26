use super::*;

const CAPTIONED: u32 = 0x00ca0000 | 0x02000000;
const PANEL_EX: u32 = WS_EX_TOOLWINDOW | 0x10000;
const SETTINGS_EX: u32 = 0x10000;
const BACKGROUND: u32 = color(16, 36, 58);
const INK: u32 = color(236, 248, 254);
const MUTED: u32 = color(172, 205, 222);
const CARD_INK: u32 = color(11, 26, 43);
const CARDS_COLORS: [u32; 6] = [
    color(255, 202, 99), color(90, 189, 245), color(196, 161, 255),
    color(104, 215, 160), color(255, 146, 156), color(203, 213, 225),
];

const fn color(r: u32, g: u32, b: u32) -> u32 { r | (g << 8) | (b << 16) }

fn box_rect(x: i32, y: i32, w: i32, h: i32) -> Rect {
    Rect { left: x, top: y, right: x + w, bottom: y + h }
}

fn width(rect: Rect) -> i32 { rect.right - rect.left }
fn height(rect: Rect) -> i32 { rect.bottom - rect.top }

pub fn contains(rect: Rect, point: Point) -> bool {
    (rect.left..rect.right).contains(&point.x) && (rect.top..rect.bottom).contains(&point.y)
}

fn scaled(value: i32, dpi: u32) -> i32 { (value * dpi as i32 + 48) / 96 }

fn client(hwnd: Hwnd) -> Rect {
    let mut bounds = box_rect(0, 0, 0, 0);
    unsafe { GetClientRect(hwnd, &mut bounds) };
    bounds
}

pub fn register(instance: Handle) -> Result<(), String> {
    unsafe {
        for (name, brush) in [(RECEIVER, 0), (PANEL, 0), (SETTINGS, 16), (OVERLAY, 0)] {
            let name = wide(name);
            let class = WindowClass {
                style: 0, proc: dispatch, class_extra: 0, window_extra: 0, instance,
                icon: app_icon(instance, false),
                cursor: LoadCursorW(0, 32512usize as *const u16), brush,
                menu: ptr::null(), name: name.as_ptr(),
            };
            if RegisterClassW(&class) == 0 {
                return Err(format!("無法註冊 Win32 視窗類別（{}）", GetLastError()));
            }
        }
    }
    Ok(())
}

pub fn receiver(instance: Handle) -> Hwnd {
    unsafe {
        CreateWindowExW(WS_EX_TOOLWINDOW, wide(RECEIVER).as_ptr(), wide("Window Toss Rust").as_ptr(),
            WS_POPUP, 0, 0, 0, 0, 0, 0, instance, ptr::null())
    }
}

fn build_frame(instance: Handle, name: &str, title: &str, ex: u32, dimensions: (i32, i32)) -> Hwnd {
    unsafe {
        let hwnd = CreateWindowExW(ex, wide(name).as_ptr(), wide(title).as_ptr(), CAPTIONED,
            i32::MIN, i32::MIN, 600, 410, 0, 0, instance, ptr::null());
        if hwnd != 0 {
            let dpi = GetDpiForWindow(hwnd).max(96);
            let mut bounds = box_rect(0, 0, scaled(dimensions.0, dpi), scaled(dimensions.1, dpi));
            AdjustWindowRectExForDpi(&mut bounds, CAPTIONED, 0, ex, dpi);
            SetWindowPos(hwnd, 0, 0, 0, width(bounds), height(bounds), SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
        }
        hwnd
    }
}

fn child(parent: Hwnd, instance: Handle, class: &str, label: &str, id: usize, style: u32) -> Hwnd {
    unsafe {
        let hwnd = CreateWindowExW(0, wide(class).as_ptr(), wide(label).as_ptr(),
            WS_CHILD | WS_VISIBLE | style, 0, 0, 0, 0, parent, id as isize, instance, ptr::null());
        SendMessageW(hwnd, 0x0030, GetStockObject(17) as usize, 1);
        hwnd
    }
}

pub fn control(parent: Hwnd, id: usize) -> Hwnd {
    unsafe { GetDlgItem(parent, id as i32) }
}

pub fn build_panel(instance: Handle) -> Hwnd {
    let hwnd = build_frame(instance, PANEL, "Window Toss Rust · 視窗拋接", PANEL_EX, (540, 360));
    if hwnd == 0 {
        return 0;
    }
    for (id, title) in [(PICK, "選取視窗"), (MODE, "放置：保持原狀"), (SHOW_SETTINGS, "設定"), (HIDE, "隱藏")] {
        if child(hwnd, instance, "BUTTON", title, id, WS_TABSTOP) == 0 {
            unsafe { DestroyWindow(hwnd) };
            return 0;
        }
    }
    layout_controls(hwnd, false);
    hwnd
}

pub fn build_settings(instance: Handle) -> Hwnd {
    let hwnd = build_frame(instance, SETTINGS, "Window Toss Rust · 設定", SETTINGS_EX, (390, 256));
    if hwnd == 0 {
        return 0;
    }
    for (id, label) in [
        (PAUSE, "暫停所有拋接"), (HOTKEYS, "啟用 Ctrl + Alt 全域快捷鍵"),
        (CARDS, "拖動標題列時顯示螢幕浮窗"), (GESTURE, "啟用 Alt + Shift 甩動手勢"),
        (AUTO_HIDE, "拋接完成後自動隱藏面板"), (TOPMOST, "控制面板保持在最上層"),
    ] {
        if child(hwnd, instance, "BUTTON", label, id, WS_TABSTOP | 3) == 0 {
            unsafe { DestroyWindow(hwnd) };
            return 0;
        }
    }
    child(hwnd, instance, "STATIC", "變更會立即套用並儲存。", 120, 0);
    layout_controls(hwnd, true);
    hwnd
}

pub fn build_overlay(instance: Handle) -> Hwnd {
    unsafe {
        let hwnd = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_LAYERED | WS_EX_TRANSPARENT,
            wide(OVERLAY).as_ptr(), wide("視窗拋接目的地").as_ptr(), WS_POPUP,
            0, 0, 0, 0, 0, 0, instance, ptr::null());
        if hwnd != 0 {
            SetLayeredWindowAttributes(hwnd, 0, 245, 2);
        }
        hwnd
    }
}

pub fn layout_controls(hwnd: Hwnd, settings: bool) {
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let bounds = client(hwnd);
    if settings {
        for (index, id) in [PAUSE, HOTKEYS, CARDS, GESTURE, AUTO_HIDE, TOPMOST, 120].into_iter().enumerate() {
            unsafe { MoveWindow(control(hwnd, id), scale(20), scale(17 + 32 * index as i32),
                (width(bounds) - scale(40)).max(1), scale(26), 1) };
        }
    } else {
        let pad = scale(16);
        let y = (bounds.bottom - scale(55)).max(0);
        let available = (width(bounds) - 2 * pad).max(1);
        let labels = [(PICK, 24), (MODE, 36), (SHOW_SETTINGS, 20), (HIDE, 20)];
        let mut x = bounds.left + pad;
        for (id, percent) in labels {
            let w = available * percent / 100;
            unsafe { MoveWindow(control(hwnd, id), x, y, (w - scale(6)).max(1), scale(31), 1) };
            x += w;
        }
    }
}

pub fn panel_cards(hwnd: Hwnd, screens: &[Display]) -> Vec<(Handle, Rect)> {
    if screens.is_empty() {
        return Vec::new();
    }
    let bounds = client(hwnd);
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let canvas = box_rect(scale(28), scale(84), (width(bounds) - scale(56)).max(1),
        (height(bounds) - scale(166)).max(1));
    let full = screens.iter().map(|screen| screen.geometry.rect).reduce(|a, b| Rect {
        left: a.left.min(b.left), top: a.top.min(b.top),
        right: a.right.max(b.right), bottom: a.bottom.max(b.bottom),
    }).unwrap();
    let factor = (f64::from(width(canvas)) / f64::from(width(full).max(1)))
        .min(f64::from(height(canvas)) / f64::from(height(full).max(1)));
    let map = |coordinate| (f64::from(coordinate) * factor).round() as i32;
    let left = canvas.left + (width(canvas) - map(width(full))) / 2;
    let top = canvas.top + (height(canvas) - map(height(full))) / 2;
    screens.iter().map(|screen| {
        let bounds = screen.geometry.rect;
        (
            screen.handle,
            box_rect(left + map(bounds.left - full.left) + 2, top + map(bounds.top - full.top) + 2,
                (map(width(bounds)) - 4).max(1), (map(height(bounds)) - 4).max(1)),
        )
    }).collect()
}

pub fn overlay_layout(screens: &[Display], work: Rect, start: Point, dpi: u32) -> (Rect, Vec<(Handle, Rect)>) {
    let columns = (screens.len() as i32).clamp(1, 4);
    let rows = (screens.len() as i32 + columns - 1) / columns;
    let gap = scaled(6, dpi);
    let pad = scaled(8, dpi);
    let card_w = scaled(90, dpi).min(((width(work) - 2 * pad - (columns - 1) * gap) / columns).max(1));
    let card_h = scaled(48, dpi).min(((height(work) - 2 * pad - (rows - 1) * gap) / rows).max(1));
    let w = 2 * pad + columns * card_w + (columns - 1) * gap;
    let h = 2 * pad + rows * card_h + (rows - 1) * gap;
    let offset = scaled(26, dpi);
    let x = if start.x + offset + w <= work.right { start.x + offset } else { start.x - offset - w };
    let y = if start.y + offset + h <= work.bottom { start.y + offset } else { start.y - offset - h };
    let bounds = box_rect(x.clamp(work.left, (work.right - w).max(work.left)),
        y.clamp(work.top, (work.bottom - h).max(work.top)), w, h);
    let cards = screens.iter().enumerate().map(|(index, screen)| {
        let index = index as i32;
        (screen.handle, box_rect(bounds.left + pad + index % columns * (card_w + gap),
            bounds.top + pad + index / columns * (card_h + gap), card_w, card_h))
    }).collect();
    (bounds, cards)
}

unsafe fn fill(dc: Handle, rect: Rect, color: u32) {
    let brush = CreateSolidBrush(color);
    if brush != 0 {
        FillRect(dc, &rect, brush);
        DeleteObject(brush);
    }
}

unsafe fn label(dc: Handle, mut rect: Rect, label: &str, color: u32, centered: bool) {
    SetTextColor(dc, color);
    let align = u32::from(centered);
    DrawTextW(dc, wide(label).as_ptr(), -1, &mut rect, 0x8824 | align);
}

unsafe fn card(dc: Handle, bounds: Rect, number: usize, outline: i32, current: bool) {
    let base = CARDS_COLORS[(number - 1) % CARDS_COLORS.len()];
    fill(dc, bounds, base);
    let outline = outline.min(width(bounds).min(height(bounds)) / 5);
    if outline > 0 {
        let keyline = (outline / 2).max(1);
        let inset = |delta| box_rect(bounds.left + delta, bounds.top + delta,
            width(bounds) - 2 * delta, height(bounds) - 2 * delta);
        fill(dc, bounds, INK);
        fill(dc, inset(outline), CARD_INK);
        fill(dc, inset(outline + keyline), base);
    }
    let text = if current { format!("螢幕 {number} · 目前") } else { format!("螢幕 {number}") };
    label(dc, bounds, &text, CARD_INK, true);
}

pub fn paint_panel(app: &App) {
    let hwnd = app.panel;
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let bounds = client(hwnd);
    let selected = app.selected.filter(|window| window.valid());
    let current = selected.map(|window| window::monitor(window.hwnd));
    unsafe {
        let mut paint: Paint = mem::zeroed();
        let dc = BeginPaint(hwnd, &mut paint);
        fill(dc, bounds, BACKGROUND);
        SelectObject(dc, GetStockObject(17));
        SetBkMode(dc, 1);
        let x = scale(16);
        let w = (width(bounds) - 2 * x).max(1);
        let title = selected.map(|window| window::title(window.hwnd)).filter(|title| !title.is_empty())
            .unwrap_or_else(|| if selected.is_some() { "無標題視窗".into() } else { "尚未選取視窗".into() });
        label(dc, box_rect(x, scale(11), w, scale(24)), &title, INK, false);
        label(dc, box_rect(x, scale(39), w, scale(25)),
            "選取視窗後，點選螢幕圖上的目的地。", MUTED, false);
        for (target, card_bounds) in panel_cards(hwnd, &app.screens) {
            if let Some(index) = app.screens.iter().position(|screen| screen.handle == target) {
                let active = Some(target) == current;
                card(dc, card_bounds, index + 1, if active { 2 } else { 0 }, active);
            }
        }
        let status = if app.config.paused { "拋接已暫停" }
            else if app.status.is_empty() { "Ctrl + Alt + M 開啟面板" } else { &app.status };
        label(dc, box_rect(x, bounds.bottom - scale(83), w, scale(22)), status, MUTED, false);
        EndPaint(hwnd, &paint);
    }
}

pub fn paint_overlay(app: &App) {
    let hwnd = app.overlay;
    unsafe {
        let mut paint: Paint = mem::zeroed();
        let dc = BeginPaint(hwnd, &mut paint);
        fill(dc, client(hwnd), BACKGROUND);
        SelectObject(dc, GetStockObject(17));
        SetBkMode(dc, 1);
        if let Some(origin) = window::rect(hwnd) {
            let outline = scaled(4, GetDpiForWindow(hwnd).max(96));
            for (handle, bounds) in &app.overlay_cards {
                if let Some(index) = app.screens.iter().position(|screen| screen.handle == *handle) {
                    let relative = box_rect(bounds.left - origin.left, bounds.top - origin.top,
                        width(*bounds), height(*bounds));
                    let hovered = app.overlay_hover == Some(*handle);
                    card(dc, relative, index + 1, if hovered { outline } else { 0 }, app.overlay_source == *handle);
                }
            }
        }
        EndPaint(hwnd, &paint);
    }
}
