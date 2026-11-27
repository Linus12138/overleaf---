"""Download and upload Overleaf projects using short Chinese instructions."""

import os
import re
import shutil
import subprocess
import urllib.request
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

CONFIG_FILE = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "OverleafSync" / "project-folder.txt"


def load_project_folder():
    if CONFIG_FILE.is_file():
        saved = Path(CONFIG_FILE.read_text(encoding="utf-8").strip())
        if saved.is_absolute() and saved.is_dir():
            return saved

    while True:
        raw = input(r"请输入项目总目录的完整路径（例如 D:\My-paper）：")
        raw = raw.strip().strip('"').strip()
        folder = Path(raw).expanduser()

        if not folder.is_absolute():
            print("请输入完整路径，例如 D:\\项目总目录。")
            continue

        try:
            folder.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(str(folder), encoding="utf-8")
        except OSError as error:
            print(f"无法使用这个目录或保存设置：{error}")
            continue

        return folder

def olcli_command():
    cmd = shutil.which("olcli.cmd")
    if cmd:
        entry = Path(cmd).parent / "node_modules" / "@aloth" / "olcli" / "dist" / "cli.js"
        bundled_node = Path(cmd).with_name("node.exe")
        node = str(bundled_node) if bundled_node.is_file() else shutil.which("node")
        if node and entry.is_file():
            return [node, str(entry)]
        raise RuntimeError("找不到 olcli 的 Node.js 程序，请检查 npm 安装。")
    executable = shutil.which("olcli")
    if executable:
        return [executable]
    raise RuntimeError("找不到 olcli。请先运行 npm install -g @aloth/olcli。")


def parse_request(request):
    quoted = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
    values = [match.group(1) or match.group(2) for match in quoted.finditer(request)]
    instruction = quoted.sub("", request).casefold()
    download = re.search(r"下载|拉取|\bpull\b", instruction)
    upload = re.search(r"上传|推送|传回|\bpush\b", instruction)
    if bool(download) == bool(upload) or len(values) > (2 if download else 1):
        raise ValueError("每次输入一个操作。项目名和文件夹可以用引号标出。")
    return ("pull" if download else "push"), values


def select_folder(value):
    name = value.strip().strip('"“”').strip()
    if not name or name.endswith(".") or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or os.path.isreserved(name):
        raise ValueError("请输入 项目总目录 下的一级子文件夹名称，例如 ACL-paper。")
    folder = PROJECT_FOLDER / name
    if folder.is_symlink() or folder.is_junction():
        raise ValueError(f"请选择 项目总目录 下的普通文件夹：{folder}")
    return folder


def download_project(command, project, folder, run):
    if folder.exists() and not folder.is_dir():
        raise ValueError(f"下载位置不是文件夹：{folder}")
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".overleaf-pull-", dir=folder.parent) as staging:
        source = Path(staging)
        metadata = source / ".olcli.json"
        run([*command, "pull", project, str(source)], check=True)
        files = sorted(file for file in source.rglob("*") if file.is_file() and file != metadata)
        if not metadata.is_file() or not files:
            raise ValueError(f"下载返回后未找到完整的项目文件：{folder}")

        pending = []
        for file in [*files, metadata]:
            relative = file.relative_to(source)
            target = folder / relative
            parents = [folder / parent for parent in relative.parents]
            if target.is_symlink() or any(
                parent.is_symlink() or (parent.exists() and not parent.is_dir())
                for parent in parents
            ):
                raise ValueError(f"下载文件的路径与已有内容冲突：{target}")
            if target.exists():
                if not target.is_file() or target.read_bytes() != file.read_bytes():
                    raise ValueError(f"已有同名文件且内容不同，原文件已保留：{target}")
            else:
                pending.append((file, target))

        for file, target in pending:
            target.parent.mkdir(parents=True, exist_ok=True)
            with file.open("rb") as incoming, target.open("xb") as outgoing:
                shutil.copyfileobj(incoming, outgoing)


def execute(command, action, values, ask=input, run=subprocess.run):
    if action == "pull":
        project = (values[0] if values else ask("Overleaf 项目名或 ID：")).strip()
        if not project or project.startswith("-"):
            raise ValueError("请输入有效的项目名或 ID。")
        folder = select_folder(values[1] if len(values) == 2 else ask("下载到 项目总目录 里的哪个子文件夹："))
        download_project(command, project, folder, run)
        print(f"下载完成：{folder}")
        return

    folder = select_folder(values[0] if values else ask("上传 项目总目录 里的哪个子文件夹："))
    if not (folder / ".olcli.json").is_file():
        raise ValueError("此文件夹没有项目关联信息。请选用 olcli 下载时的项目文件夹。")
    run([*command, "push", str(folder), "--dry-run"], check=True)
    if ask("核对上面的项目和文件后，输入「上传」确认：").strip() == "上传":
        run([*command, "push", str(folder)], check=True)
        print("上传完成。")
    else:
        print("已取消上传。")


def main():
    global PROJECT_FOLDER
    PROJECT_FOLDER = load_project_folder()
    command = [*olcli_command(), "--timeout", "20000"]
    env = os.environ.copy()
    if os.name == "nt" and not any(env.get(key) for key in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY")):
        proxies = urllib.request.getproxies_registry()
        proxy = proxies.get("https") or proxies.get("http")
        if proxy:
            env["HTTPS_PROXY"] = proxy
    run = partial(subprocess.run, env=env)
    print(f"项目总目录：{PROJECT_FOLDER}")
    print('例如：把“我的论文”下载到“ACL-paper”，或把“ACL-paper”上传回 Overleaf。')
    print("也可以只输入「下载」或「上传」，按提示选择子文件夹。输入「退出」结束。")
    while True:
        try:
            request = input("\n你想做什么？ ").strip()
            if request in {"退出", "exit", "quit"}:
                return
            action, values = parse_request(request)
            execute(command, action, values, run=run)
        except ValueError as error:
            print(error)
        except subprocess.CalledProcessError as error:
            print(f"操作失败（退出码 {error.returncode}）。请查看上方 olcli 的错误信息。")
        except OSError as error:
            print(f"无法执行操作：{error}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n已退出。")
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
