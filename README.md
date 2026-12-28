# fanrensl 反编译分析

## 概述

本项目对 `fanrensl.exe`（凡人修仙传 SL）Windows 程序进行逆向分析和反编译。该程序由 Python 编写，使用 PyInstaller 打包，并采用 PyArmor 8 "VAX" 模式加密。

## 分析结果

### 程序信息

- **文件**: `fanrensl.exe` (60MB)
- **格式**: PE32+ x86-64 Windows executable
- **打包工具**: PyInstaller
- **Python 版本**: 3.14.4
- **加密保护**: PyArmor 8 (Virtual Armoring eXtreme)
- **调试语言**: 凡人修仙传 SL V4.3 试用版

### 提取内容

使用 `pyinstxtractor-ng` 提取 exe 后获得:

| 类型 | 数量 | 状态 |
|------|------|------|
| 干净 .pyc 文件 | 366 | 已反汇编为 .pyasm |
| PyArmor 加密文件 | 3 | 无法解密 |
| 总文件数 | ~495 | - |

### PyArmor 加密文件

以下 3 个文件受到 PyArmor 8 VAX 模式加密保护，无法静态解密:

1. **`run.pyc`** - 程序入口点 (38 字节 VAX stub)
2. **`fanren.pyc`** - 主应用代码 (155KB 加密 payload)
3. **`pyarmor_runtime_000000/__init__.pyc`** - PyArmor 运行时 Python 端

### PyArmor 8 VAX 技术分析

PyArmor 8 "VAX" (Virtual Armoring eXtreme) 模式具有以下特点:

- **AES-256 加密**: 原始 Python 字节码使用 AES-256 加密
- **VAX 自定义虚拟机**: 即使解密成功，得到的是 VAX 自定义字节码，而非标准 Python 字节码
- **多层保护**: 包含反调试、完整性校验等机制
- **运行时解密**: 密钥嵌入在 `pyarmor_runtime.pyd` 中，仅在运行时解密

### 潜在密钥发现

在 `pyarmor_runtime.pyd` 的 `.data` 段中 (偏移 0x84064) 发现潜在嵌入密钥:
```
nmdfpocmjdmkfflfhqncgfopindg0
```
此密钥可能是 PyArmor 的注册码或嵌入认证信息。

### PyArmor Runtime 分析

- **`pyarmor_runtime.pyd`**: Windows DLL，包含 VAX 虚拟机解释器和 AES 解密逻辑
- **加密库**: libtomcrypt (AES, SHA-256, MD5, ECC, PKCS1)
- **导出函数**: 包含 PyArmor 初始化、解密、VM 执行等内部函数

## 目录结构

```
fanrensl/
├── fanrensl.exe                    # 原始 exe 文件
├── disassemble_all.py              # 批量反汇编脚本
├── extracted/
│   └── fanrensl.exe_extracted/     # pyinstxtractor-ng 提取内容
│       ├── run.pyc                 # [加密] 入口点
│       ├── fanren.pyc              # [加密] 主应用代码
│       ├── pyarmor_runtime_000000/ # PyArmor 运行时
│       │   ├── __init__.pyc        # [加密] Python 端运行时
│       │   └── pyarmor_runtime.pyd # Windows DLL 运行时
│       └── *.pyc                   # 366 个干净的 Python 3.14 .pyc 文件
└── disassembly/
    └── *.pyasm                     # 366 个反汇编输出文件
```

## 反汇编方法

使用 Python 3.14 自带的 `dis` 模块对干净 .pyc 文件进行反汇编:

```bash
source venv/bin/activate
python3 disassemble_all.py
```

输出格式为 `.pyasm` 文件，包含:
- 代码对象名称和源文件
- 常量表 (Constants)
- 名称表 (Names)
- 变量表 (Varnames)
- 完整的字节码反汇编（包括嵌套代码对象）

## 限制和后续工作

### 当前限制

1. **Python 3.14 字节码**: 2026年5月时，所有主流 Python 反编译器 (pycdc, uncompyle6, decompyle3) 均不支持 Python 3.14
2. **PyArmor 8 VAX**: VAX 自定义虚拟机字节码无法直接还原为 Python 源代码
3. **静态分析局限**: 完全恢复 `fanren.pyc` 和 `run.pyc` 的源代码需要:
   - 动态分析: 在 Windows 上运行 exe，用调试器 dump 内存中解密后的字节码
   - 或者逆向工程 `pyarmor_runtime.pyd` 中的 VAX 虚拟机，编写 VAX->Python 字节码转换器

### 可能的后续方向

1. **等待工具更新**: pycdc 等工具添加 Python 3.14 支持后重新反编译
2. **动态分析**: 在 Windows 环境下使用 x64dbg/WinDbg attach 到运行中的进程 dump 解密后的字节码
3. **VAX 逆向**: 深入逆向 `pyarmor_runtime.pyd`，理解 VAX 指令集并编写转换工具

## 关键发现

- 程序依赖包括: cv2 (OpenCV), numpy, PIL/Pillow, 多个标准库模块
- PyArmor 保护级别较高，但仍有 97% 以上的代码未被加密
- 干净的 Python 3.14 .pyc 文件可以被 `dis` 模块完整反汇编

## 免责声明

本项目仅用于学习和研究目的。请尊重软件版权，不要将分析结果用于商业用途或软件盗版。

## 许可

本项目原创的分析脚本与文档采用 MITNC-1.0，见 [LICENSE](LICENSE)；仓库内被分析与反汇编的第三方程序内容仍归原权利人所有，不在本许可覆盖范围内。
