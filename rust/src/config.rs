use crate::win::{wide, MoveFileExW};
use std::{env, fs, io, path::PathBuf};
use window_toss_native::Placement;

pub struct Config {
    path: Option<PathBuf>,
    pub paused: bool,
    pub hotkeys: bool,
    pub drag_targets: bool,
    pub gesture: bool,
    pub auto_hide: bool,
    pub topmost: bool,
    pub mode: Placement,
}

impl Config {
    pub fn load(temporary: bool) -> Self {
        let path = if temporary { None } else {
            env::var_os("APPDATA").map(|root| PathBuf::from(root).join("WindowTossRust").join("settings.ini"))
        };
        Self::load_from(path)
    }

    fn load_from(path: Option<PathBuf>) -> Self {
        let mut config = Self {
            path, paused: false, hotkeys: true, drag_targets: true, gesture: true,
            auto_hide: true, topmost: true, mode: Placement::Maximize,
        };
        if let Some(data) = config.path.as_ref().and_then(|path| fs::read_to_string(path).ok()) {
            let legacy = !data.lines().any(|line| line == "placement_revision=2");
            for line in data.lines() {
                let Some((key, value)) = line.split_once('=') else { continue };
                let flag = match value { "1" => Some(true), "0" => Some(false), _ => None };
                match (key, flag) {
                    ("paused", Some(value)) => config.paused = value,
                    ("hotkeys", Some(value)) => config.hotkeys = value,
                    ("drag_targets", Some(value)) => config.drag_targets = value,
                    ("gesture", Some(value)) => config.gesture = value,
                    ("auto_hide", Some(value)) => config.auto_hide = value,
                    ("topmost", Some(value)) => config.topmost = value,
                    ("mode", _) => config.mode = match value {
                        "center" => Placement::Center,
                        "maximize" => Placement::Maximize,
                        _ => Placement::Preserve,
                    },
                    _ => {}
                }
            }
            if legacy && config.mode == Placement::Preserve {
                config.mode = Placement::Maximize;
            }
        }
        config
    }

    pub fn save(&self) -> io::Result<()> {
        let Some(path) = &self.path else { return Ok(()) };
        let mode = match self.mode {
            Placement::Preserve => "preserve",
            Placement::Center => "center",
            Placement::Maximize => "maximize",
        };
        if let Some(parent) = path.parent() {
            fs::create_dir_all(parent)?;
        }
        let pending = path.with_extension("tmp");
        fs::write(&pending, format!(
            "placement_revision=2\npaused={}\nhotkeys={}\ndrag_targets={}\ngesture={}\nauto_hide={}\ntopmost={}\nmode={mode}\n",
            u8::from(self.paused), u8::from(self.hotkeys), u8::from(self.drag_targets),
            u8::from(self.gesture), u8::from(self.auto_hide), u8::from(self.topmost),
        ))?;
        if unsafe { MoveFileExW(wide(&pending).as_ptr(), wide(path).as_ptr(), 0x9) } == 0 {
            let error = io::Error::last_os_error();
            let _ = fs::remove_file(&pending);
            return Err(error);
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn temp_config(name: &str) -> PathBuf {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        env::temp_dir().join(format!("window-toss-test-{name}-{stamp}.ini"))
    }

    #[test]
    fn roundtrip_preserves_explicit_preserve_mode() {
        let path = temp_config("roundtrip");
        let mut config = Config::load_from(Some(path.clone()));
        config.paused = true;
        config.hotkeys = false;
        config.mode = Placement::Preserve;
        config.save().unwrap();

        let reloaded = Config::load_from(Some(path.clone()));
        assert!(reloaded.paused);
        assert!(!reloaded.hotkeys);
        assert_eq!(reloaded.mode, Placement::Preserve);
        let _ = fs::remove_file(path);
    }

    #[test]
    fn legacy_preserve_migrates_to_maximize_but_center_stays() {
        let path = temp_config("legacy-preserve");
        fs::write(&path, "mode=preserve\npaused=0\n").unwrap();
        let migrated = Config::load_from(Some(path.clone()));
        assert_eq!(migrated.mode, Placement::Maximize);
        let _ = fs::remove_file(path);

        let path_center = temp_config("legacy-center");
        fs::write(&path_center, "mode=center\n").unwrap();
        let kept = Config::load_from(Some(path_center.clone()));
        assert_eq!(kept.mode, Placement::Center);
        let _ = fs::remove_file(path_center);
    }
}
