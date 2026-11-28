use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;

struct Stats {
    visited: u32,
    bad: Vec<PathBuf>,
}


fn walk(path: &Path, needle: &str, stats: &mut Stats) -> u32
{
    let mut count: u32 = 0;
    let entries = match fs::read_dir(path) {
        Ok(e) =>
            e,
        Err(_) => { stats.bad.push(path.to_path_buf());
            return 0
        }
    };

    for entry in entries.flatten() {
        stats.visited += 1;

        let cur_path = entry.path();
        let name = match cur_path.file_name() {
            Some(n) =>
                n.to_string_lossy().to_lowercase(),
            None =>
                continue
        };
        let file_type =  match entry.file_type() {
            Ok(t) => t,
            Err(_) => continue
        };

        count += if file_type.is_dir() {
            walk(&cur_path, needle, stats) +
            if name.contains(needle) { println!("🎯 命中: 文件夹: {}", cur_path.display());
                1 } else { 0 }

        } else if name.contains(needle) {
                                            if file_type.is_file() { println!("🎯 命中: 文件  : {}", cur_path.display()); }
                                            else if cur_path.is_symlink() { println!("🎯 命中: 链接  : {}", cur_path.display()); }
            1 } else { 0 }
    }
    count
}

fn main() {

    let mut args = std::env::args().skip(1);
    let dir = match args.next() {
        Some(d) => PathBuf::from(d),
        None => { eprintln!("用法: file_finder <目录> <关键词> <最大bad数量>"); std::process::exit(1); }
    };
    let needle = match args.next() {
        Some(n) => n.to_lowercase(),
        None => { eprintln!("用法: file_finder <目录> <关键词> <最大bad数量>"); std::process::exit(1); }
    };
    let badsum = match args.next() {
        Some(b) => match b.trim().parse::<i64>() {
            Ok(v) => v,
            Err(_) => {
                eprintln!("❌ 最大bad数量必须是整数: {}", b);
                std::process::exit(1);
            }
        },
        None => { eprintln!("用法: file_finder <目录> <关键词> <最大bad数量>"); std::process::exit(1); }
    };
    if !dir.is_dir() {
        eprintln!("❌ 不是有效目录: {}", dir.display());
        std::process::exit(1);
    }

    let mut stats: Stats = Stats { visited: 0, bad: Vec::new() };

    let begin = Instant::now();
    let find_sum = walk(&dir, &needle, &mut stats);
    let used_time = begin.elapsed();



    for _ in 0..20 { print!("----");} println!();
    println!("rust : {} -> {}", dir.display(), needle);
    println!();
    println!("✅ 搜索完毕！共找到 {} / {} 个文件及文件夹及链接", find_sum, stats.visited);
    println!();
    println!("⏱️ 总耗时: {:.6} 秒", used_time.as_secs_f64());
    for _ in 0..20 { print!("----"); } println!();
    println!("bad = {} :", stats.bad.len());
    println!();
    let mut indx: i64 = 0;
    for i in &stats.bad {
        if badsum > 0 && indx >= badsum { println!("......"); break; }
        println!("{}", i.display());
        indx += 1;
    }
    for _ in 0..20 { print!("----"); }
}
