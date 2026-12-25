fn main() {
    println!(
        "cargo:rustc-env=MANAGER_TARGET={}",
        std::env::var("TARGET").unwrap()
    );
    println!("cargo:rustc-check-cfg=cfg(has_payload)");
    println!("cargo:rerun-if-changed=resources");
    let packaged = [
        "resources/payload.json",
        "resources/python.zip",
        "resources/skill.zip",
    ]
    .iter()
    .all(|p| std::path::Path::new(p).is_file());
    if packaged {
        println!("cargo:rustc-cfg=has_payload");
    } else if std::env::var("PROFILE").as_deref() == Ok("release") {
        panic!("Run python tools/build_runtime.py before packaging the Manager");
    }
    tauri_build::build()
}
