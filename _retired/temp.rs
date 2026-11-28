use std::fs;
use std::path::Path;

// dir: 借用进来的路径切片(&Path)，只读不拥有 → 递归不复制
// needle: 借用的字符串切片(&str)，搜索关键词
fn walk(dir: &Path, needle: &str) {
    let entries = match fs::read_dir(dir) {   // 打开目录 → Result<ReadDir, Error>
        Ok(e) => e,                           // 成功：取目录读取器
        Err(_) => return,                     // 失败（无权限/被删）：跳过该目录
    };
    for entry in entries.flatten() {          // 每项是 Result<DirEntry,_>；flatten = 是 Ok 才进循环，Err 直接丢
        let path = entry.path();              // 完整路径 PathBuf（拥有所有权）
        let name = path.file_name().unwrap().to_string_lossy(); // 文件名 OsString → &str，单条目读不了名就崩
        if name.contains(needle) {
            println!("{}", path.display());   // display(): Path 的可打印包装
        }
        if path.is_dir() {                    // 是目录才递归（注意：匹配到名字的目录也会被进入）
            walk(&path, needle);
        }
    }
}

fn main() {
    let needle = std::env::args().nth(1).expect("usage: file_finder <query>"); // 第1个命令行参数
    walk(Path::new("D:\\MY_PROJECT"), &needle); // Path::new: 字面量 → &Path
}
