use std::{env, fmt::Write as _, fs, path::PathBuf};

const APP_ICON: u32 = 101;
const RESOURCE_ROOT: &str = "window_toss_icon_resources";

fn word(bytes: &[u8], at: usize) -> usize {
    u16::from_le_bytes(bytes[at..at + 2].try_into().unwrap()) as usize
}

fn dword(bytes: &[u8], at: usize) -> usize {
    u32::from_le_bytes(bytes[at..at + 4].try_into().unwrap()) as usize
}

fn directory(asm: &mut String, name: &str, entries: &[(u32, String, bool)]) {
    writeln!(asm, "{name}:\n.zero 14\n.short {}", entries.len()).unwrap();
    for (id, label, child_directory) in entries {
        let directory_flag = if *child_directory { " + 0x80000000" } else { "" };
        writeln!(asm, ".long {id}, {label} - {RESOURCE_ROOT}{directory_flag}").unwrap();
    }
}

fn image_data(asm: &mut String, label: &str, data: &[u8]) {
    writeln!(asm, ".balign 4\n{label}_image:").unwrap();
    for chunk in data.chunks(24) {
        let bytes = chunk.iter().map(u8::to_string).collect::<Vec<_>>().join(",");
        writeln!(asm, ".byte {bytes}").unwrap();
    }
}

fn main() {
    let asset = "assets/window-toss.ico";
    println!("cargo:rerun-if-changed={asset}");
    println!("cargo:rustc-env=WINDOW_TOSS_ICON_ID={APP_ICON}");
    let ico = fs::read(asset).expect("read application icon");
    assert_eq!(&ico[..4], &[0, 0, 1, 0], "expected a Windows ICO file");

    // An ICO becomes one group resource plus an RT_ICON resource per resolution.
    // LLVM assembles the PE resource tree as COFF for both Windows toolchains.
    let count = word(&ico, 4);
    let mut group = ico[..6].to_vec();
    let mut images = Vec::with_capacity(count + 1);
    for index in 0..count {
        let entry = 6 + 16 * index;
        let size = dword(&ico, entry + 8);
        let offset = dword(&ico, entry + 12);
        group.extend_from_slice(&ico[entry..entry + 12]);
        group.extend_from_slice(&((index + 1) as u16).to_le_bytes());
        images.push((format!("icon_{}", index + 1), &ico[offset..offset + size]));
    }
    images.push(("icon_group".into(), &group));

    let mut asm = format!(".section .rsrc,\"dr\"\n.globl {RESOURCE_ROOT}\n.balign 4\n");
    directory(&mut asm, RESOURCE_ROOT, &[(3, "icon_type".into(), true), (14, "group_type".into(), true)]);
    let icons: Vec<_> = (1..=count).map(|id| (id as u32, format!("icon_{id}"), true)).collect();
    directory(&mut asm, "icon_type", &icons);
    directory(&mut asm, "group_type", &[(APP_ICON, "icon_group".into(), true)]);
    for (label, _) in &images {
        directory(&mut asm, label, &[(0, format!("{label}_entry"), false)]);
    }
    for (label, bytes) in &images {
        writeln!(asm, "{label}_entry:\n.rva {label}_image\n.long {}, 0, 0", bytes.len()).unwrap();
    }
    for (label, bytes) in &images {
        image_data(&mut asm, label, bytes);
    }

    let output = PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("app_icon.s");
    fs::write(output, asm).expect("write Windows resource assembly");
    let retain = if env::var("CARGO_CFG_TARGET_ENV").as_deref() == Ok("msvc") {
        format!("/INCLUDE:{RESOURCE_ROOT}")
    } else {
        format!("-Wl,--undefined={RESOURCE_ROOT}")
    };
    println!("cargo:rustc-link-arg-bin=window-toss-native={retain}");
}
