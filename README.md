# file_finder

Scan a directory tree and find files and folders whose **name** contains a keyword.
Matching is case-insensitive. The output shows every hit, the totals, and the time taken.

Written in Rust with **no third-party dependencies**.

Correctness is validated against an independent Python implementation:
see [REPORT.md](REPORT.md) for the cross-check method and measured results
(hits agree line by line; Rust is slightly faster).

## Quick start

```bash
cargo build --release
cargo run --release -- <directory> <keyword> <max-bad-list>
```

Example — find names containing `main` inside `src`:

```console
$ cargo run --release -- src main 5
🎯 命中: 文件  : src\main.rs
--------------------------------------------------------------------------------
rust : src -> main

✅ 搜索完毕！共找到 1 / 2 个文件及文件夹及链接

⏱️ 总耗时: 0.000356 秒
--------------------------------------------------------------------------------
bad = 0 :

--------------------------------------------------------------------------------
```

## Arguments

| # | Argument | Meaning |
| --- | --- | --- |
| 1 | `<directory>` | Root of the search. Must be an existing directory, otherwise the program prints an error and stops. |
| 2 | `<keyword>` | The keyword. Case-insensitive, matched against the name of each entry as a substring. |
| 3 | `<max-bad-list>` | How many unreadable directories to print. Required. `0` or a negative value means "print all of them". |

## Output

| Line | Meaning |
| --- | --- |
| `🎯 命中: 文件 / 文件夹 / 链接` | One hit: the path of the entry. |
| `共找到 N / M` | N = number of hits, M = number of entries visited. |
| `⏱️ 总耗时` | Total time of the walk. |
| `bad = K` and the list below it | Directories that could not be read (no permission, for example). The walk continues anyway. |

The `bad` list is cut off at `<max-bad-list>` entries. When entries were dropped, a
`......` line marks the end of the printed part. The number after `bad =` is always the
**total** count of unreadable directories, not the number that was printed.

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
```

The code before the rewrite (library + CLI + ctypes FFI + a Python cross-check script)
is kept locally under `_retired/`, but it is **not** part of this repository.

## Build notes

`Cargo.toml` has no dependencies, so the build also works without network:

```bash
cargo build --release --offline
```

## Status

Single-file version, rewritten on 2026-11-27.
