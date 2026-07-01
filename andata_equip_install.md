# SophonHDMI 集成 Claude Code 安装说明

> 目标设备: 算能 (Sophon/Bitmain) AI 加速卡平台  
> 日期: 2026-07-01  
> 目标: 在 HDMI 嵌入显示终端的 SophUI 中增加 "aⁿ Claude Code" 按钮，点击直接启动 Claude Code

---

## 一、背景

SophonHDMI 是算能平台的 **HDMI 信息展示系统**，核心组件 SophUI 是一个 **闭源 Qt5 ARM64 二进制**（UPX 压缩），在 framebuffer (linuxfb) 上运行。其中"进入内嵌终端"按钮通过 QTermWidget 启动嵌入式 bash 终端。

本次修改将"进入内嵌终端"按钮替换为"aⁿ Claude Code"按钮，点击后自动进入 Claude Code 项目并运行 `bun run dev`。

## 二、架构概览

```
SophUI (Qt5 C++, 闭源, UPX-packed)
  ├─ 按钮文字 "aⁿ Claude Code" (二进制补丁替换)
  ├─ QTermWidget (Konsole 终端控件)
  │     └─ 执行 login → bash (linaro 用户)
  │           └─ ~/.bashrc (检测 SophUI → cd 项目 → exec bun run dev)
  └─ QTermWidget 背景: transparent (继承 MainWindow #000000 黑色)
```

**调用链**: 点击按钮 → QTermWidget 启动 bash → `.bashrc` 检测到 SophUI 终端 → 自动启动 Claude Code

## 三、修改清单

### 3.1 SophUI 二进制补丁

**文件**: `/bm_services/SophonHDMI/SophUI` (ARM64 ELF, UPX 3.94 压缩)

**备份文件**:
| 文件 | 说明 |
|------|------|
| `SophUI.bak` | 原始二进制（首次修改前备份） |
| `SophUI.bak2` | "aⁿ Claude Code" 按钮补丁后的版本 |

**补丁 1 — 按钮文字替换** (UTF-8 编码):

```
原: 进入内嵌终端  (18 字节, 6个中文字×3字节)
新: aⁿ Claude Code (16 字节, a=1, ⁿ=3, 空格=1, Claude Code=11)
```

| 位置 | 偏移量 | 类型 | 修改内容 |
|------|--------|------|----------|
| 位置 1 | `0x6d1b8` | C 字符串 | 18B 内容 → 16B + 6B null padding = 22B |
| 位置 2 | `0x1d8176` | 长度前缀 (LE) | `0x0012` (18) → `0x0010` (16) |
| 位置 2 | `0x1d8178` | 内容字符串 | 18B 内容 → 16B + 9B null padding = 25B |

> **重要**: 所有偏移量基于 **UPX 解压后** 的二进制。补丁操作流程：`upx -d → 字节替换 → upx 重压缩`

**补丁 2 — QTermWidget 背景色** (未应用，保留原因见第四节):

```
background-color: transparent; (30 字节, offset 0x6d2c0)
→ 未修改 (保持透明，由 MainWindow 背景 #000000 决定终端底色)
```

### 3.2 Shell 配置

**文件**: `/home/linaro/.bashrc` (追加块)

```bash
# === SophUI Claude Code embedded terminal ===
if [ -z "$SSH_TTY" ] && [ "$TERM" != "linux" ] && pgrep -x SophUI > /dev/null 2>&1; then
    export TERM=xterm-256color
    printf '\033]11;#000035\007'
    printf '\033]10;#FFFFFF\007'
    printf '\033[48;2;0;0;53m\033[38;2;255;255;255m'
    printf '\033[2J\033[H\033[3J'
    cd /data/claude-code-andata-zhenyu || exit 1
    exec bun run dev
fi
```

**检测逻辑（三重条件，确保只在内嵌终端中触发）**:
| 条件 | 含义 | 排除场景 |
|------|------|----------|
| `-z "$SSH_TTY"` | SSH_TTY 为空 | SSH 远程登录 |
| `"$TERM" != "linux"` | TERM 不是 linux | 本地 tty 控制台 |
| `pgrep -x SophUI` | SophUI 进程在运行 | 其他终端模拟器 |

**终端初始化**:
1. `TERM=xterm-256color` — 声明 256 色支持（Claude Code TUI 依赖）
2. `\033]11;#000035\007` — OSC 11 设置终端默认背景为深蓝 (rgb 0,0,53)
3. `\033]10;#FFFFFF\007` — OSC 10 设置终端默认前景为白色
4. `\033[48;2;0;0;53m` — 真彩色 SGR 活性背景
5. `\033[38;2;255;255;255m` — 真彩色 SGR 活性前景
6. `\033[2J\033[H\033[3J` — 清屏+清滚动缓冲

### 3.3 systemd 服务（未修改）

两个已存在服务无需改动：

```
SophonHDMIStatus.service  → hdmi_status.sh   (HDMI 热插拔监控)
SophonHDMI.service        → run_hdmi_show.sh  (主显示服务, 循环启动 SophUI)
```

## 四、已知问题与设计决策

### 4.1 字体颜色对比度问题

**现象**: Claude Code 中部分暗色 UI 元素（`rgb(55,55,55)` ~ `rgb(80,80,80)`）在深蓝终端背景上对比度不足。

**根因**: Claude Code dark 主题为 **纯黑终端背景** (`#000000`) 设计。其 `userMessageBackground`、`bashMessageBackgroundColor`、`memoryBackgroundColor` 等暗色背景值在深蓝 `#000035` 上融为一体。

**尝试的修复**:
- 方案 A: 二进制改 QTermWidget 背景为 `#000000` → 用户要求回退（保留深蓝）
- ANSI OSC 11/10 转义码在 QTermWidget 中可能不被完全支持

### 4.2 按钮文字 `ⁿ` 字符

`ⁿ` (U+207F SUPERSCRIPT LATIN SMALL LETTER N) 在 DejaVu Sans Mono 字体中**缺失字形**。SophUI 使用系统字体渲染，若无法显示则回退为方块或空白。

**备选方案**: 将按钮文字改为 `An Claude Code` (纯 ASCII, 14 字节)，补丁时修改长度前缀: `0x0012` → `0x000E`。

## 五、补丁操作手册

### 5.1 按钮文字重新补丁

```bash
# 1. 从原始备份恢复
cp /bm_services/SophonHDMI/SophUI.bak /bm_services/SophonHDMI/SophUI

# 2. 解压
upx -d /bm_services/SophonHDMI/SophUI

# 3. Python 字节替换 (示例: 改为 "An Claude Code")
python3 << 'EOF'
NEW = "An Claude Code".encode()  # 14 字节
with open("/bm_services/SophonHDMI/SophUI", "r+b") as f:
    # 位置 1: C string at 0x6d1b8
    f.seek(0x6d1b8)
    f.write(NEW + b"\x00" * 8)  # 14B + 8B null = 22B

    # 位置 2: 长度前缀 at 0x1d8176
    f.seek(0x1d8176)
    f.write(len(NEW).to_bytes(2, "little"))  # 0x000E

    # 位置 2: 内容 at 0x1d8178
    f.seek(0x1d8178)
    f.write(NEW + b"\x00" * 11)  # 14B + 11B null = 25B
EOF

# 4. 重压缩
upx /bm_services/SophonHDMI/SophUI
```

### 5.2 强制重启服务

```bash
sudo pkill -f "SophUI"        # 杀死 SophUI, run_hdmi_show.sh 循环自动重启
# 或
sudo systemctl restart SophonHDMI
```

### 5.3 验证

```bash
# 验证按钮文字
upx -d /tmp/SophUI_check && strings /tmp/SophUI_check | grep Claude

# 验证服务状态
systemctl status SophonHDMI
ps aux | grep SophUI

# 验证 SSH 不受影响
bash -c '[ -z "$SSH_TTY" ] && pgrep SophUI >/dev/null && echo TRIGGER || echo SAFE'
# 应输出: SAFE
```

### 5.4 回滚

```bash
cp /bm_services/SophonHDMI/SophUI.bak /bm_services/SophonHDMI/SophUI
sudo pkill -f "SophUI"
```

## 六、关键文件清单

| 文件 | 用途 |
|------|------|
| `/bm_services/SophonHDMI/SophUI` | 已打补丁的 Qt5 二进制 (aⁿ Claude Code 按钮) |
| `/bm_services/SophonHDMI/SophUI.bak` | 原始二进制备份 |
| `/bm_services/SophonHDMI/SophUI.bak2` | 按钮补丁版备份 |
| `/bm_services/SophonHDMI/run_hdmi_show.sh` | 主启动脚本 (未修改) |
| `/home/linaro/.bashrc` | Shell 配置 (追加 Claude Code 启动逻辑) |
| `/etc/systemd/system/SophonHDMI.service` | systemd 服务定义 (未修改) |
| `/data/claude-code-andata-zhenyu/` | Claude Code 项目目录 |

## 七、二进制关键偏移速查表

以下偏移量均基于 **UPX 解压后** 的 SophUI (2190760 字节)。

| 偏移量 | 内容 | 字节数 | 说明 |
|--------|------|--------|------|
| `0x6d1b8` | 按钮文字 (C string) | 22 (18+4null) | 位置 1, 无长度前缀 |
| `0x1d8176` | 按钮文字长度前缀 | 2 (LE uint16) | 位置 2, 默认 0x0012=18 |
| `0x1d8178` | 按钮文字 (length-prefixed) | 25 (18+7null) | 位置 2, 在 Qt metadata 区 |
| `0x6d2c0` | QTermWidget background-color | 30 | `background-color: transparent;` |
| `0x6d7e0` | MainWindow background-color | -- | `MainWindow { ... background-color: #000000;}` |
| `0x6d260` | 信息面板文字颜色 | 27 | `color: rgb(211, 215, 207);` (非终端, 勿改) |
| `0x6d368` | 信息面板文字颜色 2 | 27 | 同上, INFO_3 标签 (勿改) |
