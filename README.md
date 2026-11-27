# Overleaf 同步小工具

在 Windows 终端里，用简短的中文指令下载 Overleaf 项目，或把本地修改上传回 Overleaf。

## 开始使用

### 准备环境

- 安装 Python 3.13 和 Node.js。
- 在 PowerShell 中安装 [olcli](https://www.npmjs.com/package/@aloth/olcli)，并按它的说明登录 Overleaf。

```powershell
npm install -g @aloth/olcli
```

### 首次运行

在终端中进入存放脚本的文件夹，运行：

```powershell
python .\overleaf_sync.py
```

第一次运行时，工具会询问论文项目要放在哪个文件夹。输入完整路径，例如 `D:\论文`，然后按回车。工具会记住这个设置，下次运行时自动使用。

## 下载和上传

| 想做什么 | 在工具里输入 | 接下来会发生什么 |
| --- | --- | --- |
| 下载论文 | `下载` | 输入 Overleaf 项目名或 ID，再输入本地子文件夹名 |
| 上传修改 | `上传` | 输入之前下载时使用的子文件夹名，核对预览，再输入「上传」确认 |
| 退出工具 | `退出` | 结束本次运行 |

例如，首次选择的目录是 `D:\论文`，下载时给项目取名 `ACL-paper`，论文文件就会放在 `D:\论文\ACL-paper`。之后编辑这个文件夹里的文件，上传时仍然输入 `ACL-paper`。

## 更换项目目录

1. 退出小工具。
2. 按 `Win + R`，输入 `%LOCALAPPDATA%\OverleafSync` 并回车。
3. 删除里面的 `project-folder.txt`，再运行小工具，它会重新询问项目总目录。

这一步只重置目录设置。已有论文仍然保存在原来的文件夹里。