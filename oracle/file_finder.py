import os
import time
import sys

sum = [0]
bad = []
skipped_links = []
def search_folder(current_path, Allkeyword):

    try:
        it = os.scandir(current_path)
    except (PermissionError, OSError):
        bad.append(current_path)
        return 0

    count = 0
    with it:
        for entry in it:
            sum[0] += 1
            if entry.is_dir(follow_symlinks = False):
                cur_count = search_folder(entry.path, Allkeyword)
                name = entry.name
                for keyword in Allkeyword:
                    if keyword in name.lower():
                        count += 1
                        print(f"🎯 命中: 文件夹: {entry.path}")
                        break
                count += cur_count

            elif entry.is_file():
                for keyword in Allkeyword:
                    if keyword in entry.name.lower():
                        print(f"🎯 命中: 文件  : {entry.path}")
                        count += 1
                        break
            elif entry.is_junction():
                skipped_links.append(entry.path)

    return count


def main():
    if len(sys.argv) < 3:
        print("用法: python file_finder.py <目标路径> <关键词>")
        return

    path, names = sys.argv[1], sys.argv[2:]
    names = [i.lower() for i in names]

    start_time = time.time()
    total_found = search_folder(path, names)
    end_time = time.time()

    print("----" * 20)
    print(f"Python : {path} -> {' || '.join(names)}")
    print(f"\n✅ 搜索完毕！共找到 {total_found} / {sum[0]} 个文件及文件夹\n")
    print(f"⏱️ 总耗时: {end_time - start_time:.6f} 秒\n")
    print("----" * 20)

    print(f"\nskipped_links = {len(skipped_links)} :")
    print("----" * 20)
    print('\n'.join(skipped_links))
    print("----" * 20)

    print(f"\nbad = {len(bad)} :")
    print("----" * 20)
    print('\n'.join(bad))
    print("----" * 20)

if __name__ == '__main__':
    main()
