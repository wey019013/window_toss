use super::*;

const CAPTIONED: u32 = 0x00ca0000 | 0x02000000;
const PANEL_EX: u32 = WS_EX_TOOLWINDOW | 0x10000;
const SETTINGS_EX: u32 = 0x10000;

const BG: u32 = color(10, 20, 34);
const SURFACE: u32 = color(17, 32, 51);
const SURFACE_ALT: u32 = color(22, 41, 66);
const SURFACE_PRESSED: u32 = color(30, 56, 88);
const BORDER: u32 = color(37, 63, 94);
const DOT_GRID: u32 = color(28, 50, 75);
const INK: u32 = color(238, 246, 255);
const MUTED: u32 = color(138, 166, 193);
const ACCENT: u32 = color(79, 209, 245);
const ACCENT_FILL: u32 = color(14, 110, 142);
const ACCENT_PRESSED: u32 = color(18, 136, 174);
const VIOLET: u32 = color(184, 154, 255);
const VIOLET_FILL: u32 = color(38, 30, 62);
const VIOLET_PRESSED: u32 = color(54, 42, 88);
const AMBER: u32 = color(255, 196, 119);
const AMBER_FILL: u32 = color(59, 43, 23);
const MINT: u32 = color(108, 225, 181);
const MINT_FILL: u32 = color(19, 56, 47);
const SWITCH_OFF: u32 = color(36, 56, 80);
const SWITCH_THUMB_OFF: u32 = color(166, 188, 210);

const MONITOR_PALETTE: [(u32, u32, u32); 6] = [
    (color(88, 215, 245), color(20, 50, 71), color(24, 96, 126)),
    (color(184, 154, 255), color(43, 34, 66), color(84, 59, 130)),
    (color(255, 196, 119), color(59, 45, 27), color(115, 78, 30)),
    (color(108, 225, 181), color(21, 56, 49), color(30, 99, 80)),
    (color(255, 146, 178), color(61, 34, 49), color(125, 59, 86)),
    (color(140, 174, 255), color(31, 46, 74), color(54, 82, 138)),
];

const fn color(r: u32, g: u32, b: u32) -> u32 {
    r | (g << 8) | (b << 16)
}

fn box_rect(x: i32, y: i32, w: i32, h: i32) -> Rect {
    Rect { left: x, top: y, right: x + w, bottom: y + h }
}

fn width(rect: Rect) -> i32 { rect.right - rect.left }
fn height(rect: Rect) -> i32 { rect.bottom - rect.top }

pub fn contains(rect: Rect, point: Point) -> bool {
    (rect.left..rect.right).contains(&point.x) && (rect.top..rect.bottom).contains(&point.y)
}

fn scaled(value: i32, dpi: u32) -> i32 {
    (value * dpi as i32 + 48) / 96
}

fn client(hwnd: Hwnd) -> Rect {
    let mut bounds = box_rect(0, 0, 0, 0);
    unsafe { GetClientRect(hwnd, &mut bounds) };
    bounds
}

struct Font(Handle);

impl Font {
    fn new(px: i32, weight: i32) -> Self {
        let face = wide("Microsoft JhengHei UI");
        let handle = unsafe {
            CreateFontW(-px.max(10), 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, face.as_ptr())
        };
        Self(handle)
    }
}

impl Drop for Font {
    fn drop(&mut self) {
        if self.0 != 0 {
            unsafe { DeleteObject(self.0) };
        }
    }
}

fn style_window(hwnd: Hwnd, border: u32) {
    dwm_set_window_attribute(hwnd, 20, 1);
    dwm_set_window_attribute(hwnd, 19, 1);
    dwm_set_window_attribute(hwnd, 33, 2);
    dwm_set_window_attribute(hwnd, 34, border);
}

pub fn register(instance: Handle) -> Result<(), String> {
    unsafe {
        for name in [RECEIVER, PANEL, SETTINGS, OVERLAY] {
            let name = wide(name);
            let class = WindowClass {
                style: 0, proc: dispatch, class_extra: 0, window_extra: 0, instance,
                icon: app_icon(instance, false),
                cursor: LoadCursorW(0, 32512usize as *const u16),
                brush: 0,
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
            i32::MIN, i32::MIN, 600, 460, 0, 0, instance, ptr::null());
        if hwnd != 0 {
            style_window(hwnd, BORDER);
            let dpi = GetDpiForWindow(hwnd).max(96);
            let mut bounds = box_rect(0, 0, scaled(dimensions.0, dpi), scaled(dimensions.1, dpi));
            AdjustWindowRectExForDpi(&mut bounds, CAPTIONED, 0, ex, dpi);
            SetWindowPos(hwnd, 0, 0, 0, width(bounds), height(bounds), SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
        }
        hwnd
    }
}

fn child(parent: Hwnd, instance: Handle, label: &str, id: usize) -> Hwnd {
    unsafe {
        CreateWindowExW(
            0, wide("BUTTON").as_ptr(), wide(label).as_ptr(),
            WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_OWNERDRAW,
            0, 0, 0, 0, parent, id as isize, instance, ptr::null(),
        )
    }
}

pub fn control(parent: Hwnd, id: usize) -> Hwnd {
    unsafe { GetDlgItem(parent, id as i32) }
}

pub fn build_panel(instance: Handle) -> Hwnd {
    let hwnd = build_frame(instance, PANEL, "Window Toss · 視窗拋接", PANEL_EX, (560, 440));
    if hwnd == 0 {
        return 0;
    }
    for (id, title) in [(PICK, "選取視窗"), (MODE, "放置：最大化"), (SHOW_SETTINGS, "設定"), (HIDE, "隱藏")] {
        if child(hwnd, instance, title, id) == 0 {
            unsafe { DestroyWindow(hwnd) };
            return 0;
        }
    }
    layout_controls(hwnd, false);
    hwnd
}

pub fn build_settings(instance: Handle) -> Hwnd {
    let hwnd = build_frame(instance, SETTINGS, "Window Toss · 設定", SETTINGS_EX, (540, 488));
    if hwnd == 0 {
        return 0;
    }
    for (id, label) in [
        (PAUSE, "暫停所有拋接"),
        (HOTKEYS, "啟用全域快捷鍵（衝突時自動切換備援組合）"),
        (CARDS, "拖動標題列時顯示螢幕浮窗"),
        (GESTURE, "啟用 Alt + Shift 甩動手勢"),
        (AUTO_HIDE, "拋接完成後自動隱藏面板"),
        (TOPMOST, "控制面板保持在最上層"),
    ] {
        if child(hwnd, instance, label, id) == 0 {
            unsafe { DestroyWindow(hwnd) };
            return 0;
        }
    }
    layout_controls(hwnd, true);
    hwnd
}

pub fn build_overlay(instance: Handle) -> Hwnd {
    unsafe {
        let hwnd = CreateWindowExW(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_LAYERED | WS_EX_TRANSPARENT,
            wide(OVERLAY).as_ptr(), wide("視窗拋接目的地").as_ptr(), WS_POPUP,
            0, 0, 0, 0, 0, 0, instance, ptr::null());
        if hwnd != 0 {
            style_window(hwnd, ACCENT);
            SetLayeredWindowAttributes(hwnd, 0, 248, 2);
        }
        hwnd
    }
}

pub fn layout_controls(hwnd: Hwnd, settings: bool) {
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let bounds = client(hwnd);
    if settings {
        let pad = scale(20);
        let row_w = (width(bounds) - 2 * pad).max(1);
        let row_h = scale(42);
        let gap = scale(8);
        let top = scale(76);
        for (index, id) in [PAUSE, HOTKEYS, CARDS, GESTURE, AUTO_HIDE, TOPMOST].into_iter().enumerate() {
            unsafe {
                MoveWindow(control(hwnd, id), pad, top + (row_h + gap) * index as i32, row_w, row_h, 1);
            }
        }
    } else {
        let pad = scale(20);
        let gap = scale(8);
        let y = (bounds.bottom - scale(56)).max(0);
        let available = (width(bounds) - 2 * pad - 3 * gap).max(4);
        let ratios = [(PICK, 25), (MODE, 37), (SHOW_SETTINGS, 20), (HIDE, 18)];
        let mut x = bounds.left + pad;
        for (index, (id, percent)) in ratios.into_iter().enumerate() {
            let w = if index == ratios.len() - 1 {
                (bounds.right - pad - x).max(1)
            } else {
                (available * percent / 100).max(1)
            };
            unsafe { MoveWindow(control(hwnd, id), x, y, w, scale(38), 1) };
            x += w + gap;
        }
    }
}

fn map_container(hwnd: Hwnd) -> Rect {
    let bounds = client(hwnd);
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let pad = scale(20);
    let top = scale(134);
    let bottom = (bounds.bottom - scale(96)).max(top + 20);
    box_rect(pad, top, (width(bounds) - 2 * pad).max(1), bottom - top)
}

pub fn panel_cards(hwnd: Hwnd, screens: &[Display]) -> Vec<(Handle, Rect)> {
    if screens.is_empty() {
        return Vec::new();
    }
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let inset = scaled(14, dpi);
    let container = map_container(hwnd);
    let canvas = box_rect(
        container.left + inset, container.top + inset,
        (width(container) - 2 * inset).max(1), (height(container) - 2 * inset).max(1),
    );
    let full = screens.iter().map(|screen| screen.geometry.rect).reduce(|a, b| Rect {
        left: a.left.min(b.left), top: a.top.min(b.top),
        right: a.right.max(b.right), bottom: a.bottom.max(b.bottom),
    }).unwrap();
    let factor = (f64::from(width(canvas)) / f64::from(width(full).max(1)))
        .min(f64::from(height(canvas)) / f64::from(height(full).max(1)));
    let map = |coordinate| (f64::from(coordinate) * factor).round() as i32;
    let left = canvas.left + (width(canvas) - map(width(full))) / 2;
    let top = canvas.top + (height(canvas) - map(height(full))) / 2;
    let gap = scaled(3, dpi);
    screens.iter().map(|screen| {
        let bounds = screen.geometry.rect;
        (
            screen.handle,
            box_rect(
                left + map(bounds.left - full.left) + gap,
                top + map(bounds.top - full.top) + gap,
                (map(width(bounds)) - 2 * gap).max(1),
                (map(height(bounds)) - 2 * gap).max(1),
            ),
        )
    }).collect()
}

pub fn overlay_layout(screens: &[Display], work: Rect, start: Point, dpi: u32) -> (Rect, Vec<(Handle, Rect)>) {
    let columns = (screens.len() as i32).clamp(1, 3);
    let rows = (screens.len() as i32 + columns - 1) / columns;
    let gap = scaled(8, dpi);
    let pad = scaled(10, dpi);
    let card_w = scaled(104, dpi).min(((width(work) - 2 * pad - (columns - 1) * gap) / columns).max(1));
    let card_h = scaled(58, dpi).min(((height(work) - 2 * pad - (rows - 1) * gap) / rows).max(1));
    let w = 2 * pad + columns * card_w + (columns - 1) * gap;
    let h = 2 * pad + rows * card_h + (rows - 1) * gap;
    let offset = scaled(26, dpi);
    let x = if start.x + offset + w <= work.right { start.x + offset } else { start.x - offset - w };
    let y = if start.y + offset + h <= work.bottom { start.y + offset } else { start.y - offset - h };
    let bounds = box_rect(
        x.clamp(work.left, (work.right - w).max(work.left)),
        y.clamp(work.top, (work.bottom - h).max(work.top)),
        w, h,
    );
    let cards = screens.iter().enumerate().map(|(index, screen)| {
        let index = index as i32;
        (
            screen.handle,
            box_rect(
                bounds.left + pad + index % columns * (card_w + gap),
                bounds.top + pad + index / columns * (card_h + gap),
                card_w, card_h,
            ),
        )
    }).collect();
    (bounds, cards)
}

unsafe fn double_buffered(hwnd: Hwnd, draw: impl FnOnce(Handle, Rect)) {
    let mut paint: Paint = mem::zeroed();
    let screen_dc = BeginPaint(hwnd, &mut paint);
    let bounds = client(hwnd);
    let w = width(bounds).max(1);
    let h = height(bounds).max(1);
    let mem_dc = CreateCompatibleDC(screen_dc);
    let bitmap = if mem_dc != 0 { CreateCompatibleBitmap(screen_dc, w, h) } else { 0 };
    if mem_dc != 0 && bitmap != 0 {
        let old_bmp = SelectObject(mem_dc, bitmap);
        SetBkMode(mem_dc, 1);
        draw(mem_dc, bounds);
        BitBlt(screen_dc, 0, 0, w, h, mem_dc, 0, 0, SRCCOPY);
        SelectObject(mem_dc, old_bmp);
        DeleteObject(bitmap);
        DeleteDC(mem_dc);
    } else {
        if mem_dc != 0 {
            DeleteDC(mem_dc);
        }
        SetBkMode(screen_dc, 1);
        draw(screen_dc, bounds);
    }
    EndPaint(hwnd, &paint);
}

unsafe fn fill_rect(dc: Handle, rect: Rect, color: u32) {
    let brush = CreateSolidBrush(color);
    if brush != 0 {
        FillRect(dc, &rect, brush);
        DeleteObject(brush);
    }
}

unsafe fn round_box(dc: Handle, rect: Rect, radius: i32, fill: u32, stroke: Option<(u32, i32)>) {
    let brush = CreateSolidBrush(fill);
    let pen = match stroke {
        Some((col, thickness)) => CreatePen(0, thickness.max(1), col),
        None => CreatePen(5, 0, 0),
    };
    let old_brush = SelectObject(dc, brush);
    let old_pen = SelectObject(dc, pen);
    let diameter = (radius * 2).min(width(rect)).min(height(rect)).max(2);
    RoundRect(dc, rect.left, rect.top, rect.right, rect.bottom, diameter, diameter);
    SelectObject(dc, old_brush);
    SelectObject(dc, old_pen);
    DeleteObject(brush);
    DeleteObject(pen);
}

unsafe fn circle(dc: Handle, rect: Rect, fill: u32) {
    let brush = CreateSolidBrush(fill);
    let pen = CreatePen(5, 0, 0);
    let old_brush = SelectObject(dc, brush);
    let old_pen = SelectObject(dc, pen);
    Ellipse(dc, rect.left, rect.top, rect.right, rect.bottom);
    SelectObject(dc, old_brush);
    SelectObject(dc, old_pen);
    DeleteObject(brush);
    DeleteObject(pen);
}

unsafe fn draw_text(dc: Handle, mut rect: Rect, text: &str, color: u32, font: &Font, flags: u32) {
    let old_font = if font.0 != 0 { SelectObject(dc, font.0) } else { 0 };
    SetTextColor(dc, color);
    DrawTextW(dc, wide(text).as_ptr(), -1, &mut rect, flags);
    if old_font != 0 {
        SelectObject(dc, old_font);
    }
}

unsafe fn draw_monitor_card(
    dc: Handle,
    bounds: Rect,
    number: usize,
    primary: bool,
    current: bool,
    hovered: bool,
    resolution: Option<(i32, i32)>,
    dpi: u32,
) {
    let (accent, fill, active_fill) = MONITOR_PALETTE[(number - 1) % MONITOR_PALETTE.len()];
    let scale = |v| scaled(v, dpi);
    let radius = scale(10);
    let bg = if hovered { active_fill } else { fill };
    let border_w = if hovered || current { scale(2).max(2) } else { 1 };
    let border_col = if hovered { INK } else { accent };
    round_box(dc, bounds, radius, bg, Some((border_col, border_w)));

    let title_font = Font::new(scale(14), 600);
    let sub_font = Font::new(scale(11), 400);
    let text_col = if hovered { INK } else { INK };

    if let Some((w, h)) = resolution {
        let title = if primary {
            format!("螢幕 {number} · 主螢幕")
        } else {
            format!("螢幕 {number}")
        };
        let sub = if current {
            format!("{w}×{h} · 目前")
        } else {
            format!("{w}×{h}")
        };
        let mid = bounds.top + height(bounds) / 2;
        let top_rect = Rect { left: bounds.left + scale(6), top: mid - scale(18), right: bounds.right - scale(6), bottom: mid + scale(2) };
        let bot_rect = Rect { left: bounds.left + scale(6), top: mid + scale(2), right: bounds.right - scale(6), bottom: mid + scale(18) };
        draw_text(dc, top_rect, &title, text_col, &title_font, 0x8025);
        draw_text(dc, bot_rect, &sub, if hovered { INK } else if current { accent } else { MUTED }, &sub_font, 0x8025);
    } else {
        let title = format!("螢幕 {number}");
        if current {
            let top_rect = Rect { left: bounds.left + scale(4), top: bounds.top + scale(8), right: bounds.right - scale(4), bottom: bounds.bottom - scale(20) };
            let bot_rect = Rect { left: bounds.left + scale(4), top: bounds.bottom - scale(22), right: bounds.right - scale(4), bottom: bounds.bottom - scale(6) };
            draw_text(dc, top_rect, &title, text_col, &title_font, 0x8025);
            draw_text(dc, bot_rect, "目前", if hovered { INK } else { accent }, &sub_font, 0x8025);
        } else {
            draw_text(dc, bounds, &title, text_col, &title_font, 0x8025);
        }
    }
}

pub fn paint_panel(app: &App) {
    let hwnd = app.panel;
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let selected = app.selected.filter(|window| window.valid());
    let current = selected.map(|window| window::monitor(window.hwnd));

    let heading_font = Font::new(scale(21), 700);
    let title_font = Font::new(scale(14), 600);
    let body_font = Font::new(scale(12), 400);
    let badge_font = Font::new(scale(11), 600);

    unsafe {
        double_buffered(hwnd, |dc, bounds| {
            fill_rect(dc, bounds, BG);

            let pad = scale(20);
            let content_w = (width(bounds) - 2 * pad).max(1);

            // Header
            draw_text(dc, box_rect(pad, scale(14), content_w - scale(96), scale(28)), "視窗拋接", INK, &heading_font, 0x8020);
            draw_text(dc, box_rect(pad, scale(43), content_w - scale(96), scale(18)), "點選下方螢幕卡片立即移動，或直接拖曳視窗標題列", MUTED, &body_font, 0x8020);

            // Running / Paused pill badge
            let badge_w = scale(76);
            let badge_h = scale(26);
            let badge_rect = box_rect(bounds.right - pad - badge_w, scale(18), badge_w, badge_h);
            let (badge_bg, badge_fg, badge_text) = if app.config.paused {
                (AMBER_FILL, AMBER, "已暫停")
            } else {
                (MINT_FILL, MINT, "運行中")
            };
            round_box(dc, badge_rect, badge_h / 2, badge_bg, Some((badge_fg, 1)));
            draw_text(dc, badge_rect, badge_text, badge_fg, &badge_font, 0x8025);

            // Target window card
            let card_rect = box_rect(pad, scale(68), content_w, scale(54));
            round_box(dc, card_rect, scale(10), SURFACE, Some((BORDER, 1)));
            let stripe = box_rect(card_rect.left + 1, card_rect.top + scale(8), scale(4), height(card_rect) - scale(16));
            round_box(dc, stripe, scale(2), ACCENT, None);

            let title = selected
                .map(|window| window::title(window.hwnd))
                .filter(|title| !title.is_empty())
                .unwrap_or_else(|| if selected.is_some() { "（無標題視窗）".into() } else { "尚未選取目標視窗".into() });
            let sub = if let Some(handle) = current {
                if let Some((idx, screen)) = app.screens.iter().enumerate().find(|(_, s)| s.handle == handle) {
                    format!("目前位於：螢幕 {} · {}", idx + 1, screen.geometry.id)
                } else {
                    "來源螢幕不可用".into()
                }
            } else {
                "請按「選取視窗」或以快捷鍵從應用程式開啟面板".into()
            };
            let text_x = card_rect.left + scale(14);
            let text_w = (width(card_rect) - scale(24)).max(1);
            draw_text(dc, box_rect(text_x, card_rect.top + scale(8), text_w, scale(20)), &title, INK, &title_font, 0x8020);
            draw_text(dc, box_rect(text_x, card_rect.top + scale(30), text_w, scale(18)), &sub, if current.is_some() { MINT } else { MUTED }, &body_font, 0x8020);

            // Monitor map container with subtle dot grid
            let container = map_container(hwnd);
            round_box(dc, container, scale(12), SURFACE, Some((BORDER, 1)));
            let step = scale(18).max(12);
            let mut gx = container.left + step;
            while gx < container.right - scale(8) {
                let mut gy = container.top + step;
                while gy < container.bottom - scale(8) {
                    SetPixelV(dc, gx, gy, DOT_GRID);
                    gy += step;
                }
                gx += step;
            }

            for (target, card_bounds) in panel_cards(hwnd, &app.screens) {
                if let Some((index, screen)) = app.screens.iter().enumerate().find(|(_, s)| s.handle == target) {
                    let is_current = Some(target) == current;
                    let is_hover = app.panel_hover == Some(target);
                    let res = (width(screen.geometry.rect), height(screen.geometry.rect));
                    draw_monitor_card(dc, card_bounds, index + 1, screen.primary, is_current, is_hover, Some(res), dpi);
                }
            }

            // Status strip
            let status_y = bounds.bottom - scale(86);
            let (status_text, status_col) = if app.config.paused {
                ("所有拋接已暫停，可從系統匣或設定恢復。", AMBER)
            } else if !app.status.is_empty() {
                (app.status.as_str(), ACCENT)
            } else {
                (app.key_status.as_str(), MUTED)
            };
            draw_text(dc, box_rect(pad, status_y, content_w, scale(22)), status_text, status_col, &body_font, 0x8020);
        });
    }
}

pub fn paint_settings(app: &App) {
    let hwnd = app.settings;
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    let heading_font = Font::new(scale(20), 700);
    let title_font = Font::new(scale(13), 600);
    let body_font = Font::new(scale(12), 400);

    unsafe {
        double_buffered(hwnd, |dc, bounds| {
            fill_rect(dc, bounds, BG);

            let pad = scale(20);
            let content_w = (width(bounds) - 2 * pad).max(1);

            // Header
            draw_text(dc, box_rect(pad, scale(16), content_w, scale(28)), "操作設定", INK, &heading_font, 0x8020);
            draw_text(dc, box_rect(pad, scale(46), content_w, scale(18)), "所有變更會立即套用並自動儲存", MUTED, &body_font, 0x8020);

            // Hotkey status info card below the 6 toggle rows
            let info_top = scale(76 + 6 * 50 + 6);
            let info_h = (bounds.bottom - info_top - scale(18)).max(scale(62));
            let info_rect = box_rect(pad, info_top, content_w, info_h);
            round_box(dc, info_rect, scale(10), SURFACE, Some((BORDER, 1)));
            let stripe = box_rect(info_rect.left + 1, info_rect.top + scale(8), scale(4), height(info_rect) - scale(16));
            round_box(dc, stripe, scale(2), VIOLET, None);

            let tx = info_rect.left + scale(14);
            let tw = (width(info_rect) - scale(24)).max(1);
            draw_text(dc, box_rect(tx, info_rect.top + scale(8), tw, scale(20)), "全域快捷鍵狀態", VIOLET, &title_font, 0x8020);
            let status = if app.key_status.is_empty() { "尚無快捷鍵狀態資訊" } else { app.key_status.as_str() };
            draw_text(dc, box_rect(tx, info_rect.top + scale(30), tw, (info_h - scale(36)).max(16)), status, INK, &body_font, 0x0010);
        });
    }
}

pub fn draw_item(app: &App, item: &DrawItemStruct, is_settings: bool) {
    let dpi = unsafe { GetDpiForWindow(item.hwnd_item) }.max(96);
    let scale = |value| scaled(value, dpi);
    let id = item.ctl_id as usize;
    let pressed = item.item_state & ODS_SELECTED != 0;
    let focused = item.item_state & ODS_FOCUS != 0;
    let rect = item.rect;
    let label = window::title(item.hwnd_item);

    unsafe {
        SetBkMode(item.dc, 1);
        fill_rect(item.dc, rect, BG);

        if is_settings {
            let checked = app.flags().iter().any(|(flag, active)| *flag == id && *active);
            let bg = if pressed { SURFACE_PRESSED } else { SURFACE };
            let border = if focused { ACCENT } else if checked { color(38, 86, 118) } else { BORDER };
            round_box(item.dc, rect, scale(9), bg, Some((border, if focused { 2 } else { 1 })));

            let font = Font::new(scale(13), 400);
            let state_font = Font::new(scale(11), 600);

            // Toggle pill on the right
            let track_w = scale(42);
            let track_h = scale(22);
            let track_x = rect.right - scale(14) - track_w;
            let track_y = rect.top + (height(rect) - track_h) / 2;
            let track_rect = box_rect(track_x, track_y, track_w, track_h);
            round_box(item.dc, track_rect, track_h / 2, if checked { ACCENT_FILL } else { SWITCH_OFF }, Some((if checked { ACCENT } else { BORDER }, 1)));

            let thumb_d = track_h - scale(6);
            let thumb_x = if checked { track_rect.right - scale(3) - thumb_d } else { track_rect.left + scale(3) };
            let thumb_y = track_rect.top + scale(3);
            circle(item.dc, box_rect(thumb_x, thumb_y, thumb_d, thumb_d), if checked { INK } else { SWITCH_THUMB_OFF });

            // ON/OFF text
            let state_w = scale(34);
            let state_rect = box_rect(track_x - state_w - scale(6), rect.top, state_w, height(rect));
            draw_text(item.dc, state_rect, if checked { "開啟" } else { "關閉" }, if checked { ACCENT } else { MUTED }, &state_font, 0x8026);

            // Label on the left
            let text_rect = Rect {
                left: rect.left + scale(14),
                top: rect.top,
                right: state_rect.left - scale(8),
                bottom: rect.bottom,
            };
            draw_text(item.dc, text_rect, &label, INK, &font, 0x8024);
        } else {
            let (bg, border, fg, weight) = match id {
                PICK => (
                    if pressed { ACCENT_PRESSED } else { ACCENT_FILL },
                    if focused { INK } else { ACCENT },
                    INK,
                    600,
                ),
                SHOW_SETTINGS => (
                    if pressed { VIOLET_PRESSED } else { VIOLET_FILL },
                    if focused { INK } else { VIOLET },
                    VIOLET,
                    600,
                ),
                MODE => (
                    if pressed { SURFACE_PRESSED } else { SURFACE_ALT },
                    if focused { ACCENT } else { color(52, 92, 126) },
                    INK,
                    600,
                ),
                _ => (
                    if pressed { SURFACE_PRESSED } else { SURFACE_ALT },
                    if focused { ACCENT } else { BORDER },
                    MUTED,
                    400,
                ),
            };
            round_box(item.dc, rect, scale(8), bg, Some((border, if focused { 2 } else { 1 })));
            let font = Font::new(scale(13), weight);
            draw_text(item.dc, rect, &label, fg, &font, 0x8025);
        }
    }
}

pub fn paint_overlay(app: &App) {
    let hwnd = app.overlay;
    let dpi = unsafe { GetDpiForWindow(hwnd) }.max(96);
    let scale = |value| scaled(value, dpi);
    unsafe {
        double_buffered(hwnd, |dc, bounds| {
            fill_rect(dc, bounds, BG);
            round_box(dc, bounds, scale(12), BG, Some((color(52, 123, 156), 1)));
            if let Some(origin) = window::rect(hwnd) {
                for (handle, card_bounds) in &app.overlay_cards {
                    if let Some((index, screen)) = app.screens.iter().enumerate().find(|(_, s)| s.handle == *handle) {
                        let relative = box_rect(
                            card_bounds.left - origin.left,
                            card_bounds.top - origin.top,
                            width(*card_bounds),
                            height(*card_bounds),
                        );
                        let hovered = app.overlay_hover == Some(*handle);
                        let current = app.overlay_source == *handle;
                        draw_monitor_card(dc, relative, index + 1, screen.primary, current, hovered, None, dpi);
                    }
                }
            }
        });
    }
}
