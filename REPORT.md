# Cross-check report: Rust vs Python

The Rust implementation is validated against an independent Python implementation
of the same directory walk (the `oracle/` directory in this repository).
Both programs scan the **same tree with the same keyword**, their hit lists are
compared **line by line**, and the totals and timings are compared.

All numbers below were measured on Windows (Python 3.12.10, Rust release build)
on 2026-11-28. The commands are given at the end so every result is reproducible.

## Results

| Tree | Hits (Rust / Python) | Entries visited (Rust / Python) | Time, warm cache (Rust / Python) |
| --- | --- | --- | --- |
| `D:\MY_PROJECT` | 25 / 26 | 1410 / 1411 | 0.049 s / 0.042 s |
| `D:\` (root) | 2158 / 2159 | 511953 / 511958 | **7.23 s / 7.63 s** |

Hit-list comparison, both trees: **every line matches byte-for-byte except one**:

```
> 🎯 命中: 文件  : D:\MY_PROJECT\finder\_probe\jt_link\target_main.exe
```

That single extra Python hit is **not a bug** — it is the one known semantic
difference between the two implementations (next section). On a junction-free
tree the two hit lists are identical.

The `bad` lists differ by 2 entries on `D:\` (`6` vs `8`); both extra entries are
`.pnpm-store` directories reached by Python through a junction, which then failed
to open. Same root cause as the hit-list difference.

Timing: Rust is ~5% faster on the warm-cache run over 512k entries. The first
(cold-cache) Rust run took 13.7 s — **always warm the cache (run once) before
comparing timings**, otherwise the first program pays for everyone's disk reads.

## The one semantic difference: junctions

A Windows junction (reparse point, tag `0xa0000003`) is seen differently:

| | Rust `file_finder` | Python oracle |
| --- | --- | --- |
| `is_dir`-style check | `entry.file_type()` → junction is `is_symlink() == true` → **not followed** | `entry.is_dir(follow_symlinks=False)` → still `True` on Python 3.12 (lstat sees a directory) → **followed** |
| consequence | junction target never visited | target visited; dangling junctions land in `bad` |

So on trees that contain junctions, Python counts a few extra entries (and can
collect extra `bad` entries inside junction targets). This was verified with a
controlled probe on 2026-11-27 and re-confirmed by the single-line hit-list
difference above: the extra hit sits inside `_probe\jt_link\`, a test junction.

`file_finder` deliberately **does not follow links** — that is the safe choice
(a link cycle would loop forever). `bad` in the Rust version therefore contains
only directories whose `read_dir` failed (permissions etc.), never links.

## Disk churn caveat

`D:\` is a live disk: two consecutive runs minutes apart visited
511951 → 511953 entries. Single-digit entry-count differences between runs are
disk churn, not implementation drift. For strict list-level comparison use a
frozen tree (e.g. a copied snapshot); for counting-level comparison the live
disk is fine.

## History

First cross-check run (2026-11-27, same method, older two-argument version):
hits 1903 / 1906, entries 510956 / 511248, Rust 6.4 s vs Python 6.9 s —
same picture: hit lists identical up to junction artifacts, Rust slightly faster.

## How to reproduce

```
# Rust side (this repository)
cargo build --release
./target/release/file_finder.exe "D:/" main 999 > rust_out.txt

# Python side (oracle)
python oracle/file_finder.py "D:/" main > py_out.txt
# on Windows set PYTHONIOENCODING=utf-8 when redirecting, so emoji survive

# line-by-line hit comparison
diff <(grep "🎯 命中" rust_out.txt) <(grep "🎯 命中" py_out.txt)
```

Expected on a junction-free tree: empty diff, equal totals.
Expected on `D:\`: exactly one extra Python hit inside a junction target
(unless the probe junction has been removed since).
