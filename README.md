# file_finder

Scan a directory tree and find files and folders whose **name** contains a keyword.
Matching is case-insensitive. The output shows every hit, the totals, and the time taken.

Written in Rust with **no third-party dependencies**.

## Quick start

```bash
cargo build --release
cargo run --release -- <directory> <keyword>
```

Example — find names containing `main` inside `src`:

```console
$ cargo run --release -- src main
🎯 命中: 文件  : src\main.rs
--------------------------------------------------------------------------------
rust : src -> main

✅ 搜索完毕！共找到 1 / 2 个文件及文件夹及文件夹

⏱️ 总耗时: 0.000315 秒
--------------------------------------------------------------------------------
bad = 0 :

--------------------------------------------------------------------------------
```

## Arguments

| # | Argument | Meaning |
| --- | --- | --- |
| 1 | `<directory>` | Root of the search. Must be an existing directory, otherwise the program prints an error and stops. |
| 2 | `<keyword>` | The keyword. Case-insensitive, matched against the name of each entry as a substring. |

## Output

| Line | Meaning |
| --- | --- |
| `🎯 命中: 文件 / 文件夹 / 链接` | One hit: the path of the entry. |
| `共找到 N / M` | N = number of hits, M = number of entries visited. |
| `⏱️ 总耗时` | Total time of the walk. |
| `bad = K` and the list below it | Directories that could not be read (no permission, for example). The walk continues anyway. |

> The output contains emoji. On a Windows console using code page 936 (GBK) they may look
> broken. Run `chcp 65001` first to fix it.

## How it works

- **Links are not followed.** On Windows, `DirEntry::file_type()` reports a junction or
  reparse point as `is_symlink() == true`, so the walk never enters a link and cannot
  loop forever.
- **Zero dependencies.** Only `std::fs`, `std::path` and `std::time` are used.
- **Links are reported apart.** A hit on a link is printed as `链接` (link), not as a
  normal file.

## Layout

```
src/main.rs     the whole program: walk + output
_retired/       old versions from before the rewrite, kept as archive
```

## Build notes

`Cargo.toml` has no dependencies, so the build also works without network:

```bash
cargo build --release --offline
```

## Status

Single-file version, rewritten on 2026-11-27. The earlier multi-file version
(library + CLI + ctypes FFI + a Python cross-check script) is kept in `_retired/`.
