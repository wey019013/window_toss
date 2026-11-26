//! Window placement and gesture calculations in physical pixels.

#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Rect {
    pub left: i32,
    pub top: i32,
    pub right: i32,
    pub bottom: i32,
}

impl Rect {
    fn dimensions(self) -> (f64, f64) {
        (
            f64::from(self.right) - f64::from(self.left),
            f64::from(self.bottom) - f64::from(self.top),
        )
    }

    fn center(self) -> (f64, f64) {
        (
            (f64::from(self.left) + f64::from(self.right)) / 2.0,
            (f64::from(self.top) + f64::from(self.bottom)) / 2.0,
        )
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Placement {
    Preserve,
    Center,
    Maximize,
}

/// Calculates the normal window rectangle. Win32 applies maximization separately.
pub fn destination(rect: Rect, source: Rect, target: Rect, mode: Placement) -> Option<Rect> {
    let (width, height) = rect.dimensions();
    let (source_width, source_height) = source.dimensions();
    let (target_width, target_height) = target.dimensions();
    let width = width.min(target_width);
    let height = height.min(target_height);
    if width <= 0.0 || height <= 0.0 || source_width <= 0.0 || source_height <= 0.0 {
        return None;
    }

    let (center_x, center_y) = rect.center();
    let (relative_x, relative_y) = match mode {
        Placement::Center => (0.5, 0.5),
        Placement::Preserve | Placement::Maximize => (
            (center_x - f64::from(source.left)) / source_width,
            (center_y - f64::from(source.top)) / source_height,
        ),
    };
    let left = (f64::from(target.left) + relative_x * target_width - width / 2.0)
        .round_ties_even()
        .clamp(f64::from(target.left), f64::from(target.right) - width);
    let top = (f64::from(target.top) + relative_y * target_height - height / 2.0)
        .round_ties_even()
        .clamp(f64::from(target.top), f64::from(target.bottom) - height);
    Some(Rect {
        left: left as i32,
        top: top as i32,
        right: (left + width) as i32,
        bottom: (top + height) as i32,
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Direction {
    Left,
    Right,
    Up,
    Down,
}

impl Direction {
    fn projection(self, x: f64, y: f64) -> f64 {
        match self {
            Self::Left => -x,
            Self::Right => x,
            Self::Up => -y,
            Self::Down => y,
        }
    }
}

pub struct Monitor {
    pub id: String,
    pub rect: Rect,
}

pub fn directional_monitor<'a>(
    monitors: &'a [Monitor],
    source_id: &str,
    direction: Direction,
    maximum_angle: f64,
) -> Option<&'a Monitor> {
    let (source_x, source_y) = monitors.iter().find(|m| m.id == source_id)?.rect.center();
    monitors
        .iter()
        .filter(|monitor| monitor.id != source_id)
        .filter_map(|monitor| {
            let (x, y) = monitor.rect.center();
            let dx = x - source_x;
            let dy = y - source_y;
            let projection = direction.projection(dx, dy);
            if projection <= 0.0 {
                return None;
            }
            let distance = dx.hypot(dy);
            let angle = (projection / distance).clamp(-1.0, 1.0).acos().to_degrees();
            (angle <= maximum_angle).then_some((angle, distance, monitor))
        })
        .min_by(|a, b| {
            a.0.total_cmp(&b.0)
                .then_with(|| a.1.total_cmp(&b.1))
                .then_with(|| a.2.id.cmp(&b.2.id))
        })
        .map(|(_, _, monitor)| monitor)
}

#[repr(C)]
pub struct Sample {
    pub seconds: f64,
    pub x: i32,
    pub y: i32,
}

#[repr(C)]
pub struct GestureSettings {
    pub minimum_distance: f64,
    pub minimum_speed: f64,
    pub interval_ms: u32,
    pub angle: f64,
}

impl Default for GestureSettings {
    fn default() -> Self {
        Self {
            minimum_distance: 100.0,
            minimum_speed: 800.0,
            interval_ms: 150,
            angle: 35.0,
        }
    }
}

pub fn gesture_direction(
    samples: &[Sample],
    start: (i32, i32),
    settings: &GestureSettings,
) -> Option<Direction> {
    let end = samples.last()?;
    let cutoff = end.seconds - f64::from(settings.interval_ms) / 1000.0;
    let first = samples.iter().find(|sample| sample.seconds >= cutoff)?;
    let elapsed = end.seconds - first.seconds;
    let dx = f64::from(end.x) - f64::from(first.x);
    let dy = f64::from(end.y) - f64::from(first.y);
    let total_dx = f64::from(end.x) - f64::from(start.0);
    let total_dy = f64::from(end.y) - f64::from(start.1);
    if elapsed <= 0.0
        || dx.hypot(dy) / elapsed < settings.minimum_speed
        || total_dx.hypot(total_dy) < settings.minimum_distance
    {
        return None;
    }

    let direction = if dx.abs() >= dy.abs() {
        if dx >= 0.0 {
            Direction::Right
        } else {
            Direction::Left
        }
    } else if dy >= 0.0 {
        Direction::Down
    } else {
        Direction::Up
    };
    let deviation = dx.abs().min(dy.abs()).atan2(dx.abs().max(dy.abs()));
    (deviation.to_degrees() <= settings.angle).then_some(direction)
}
