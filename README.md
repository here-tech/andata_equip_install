# SophonHDMI Claude Code Integration

在算能 (Sophon/Bitmain) AI 加速卡平台 HDMI 嵌入终端中集成 Claude Code 的一键启动按钮。

## 快速开始

```bash
# 1. 应用 SophUI 二进制补丁
python3 scripts/patch_sophui.py

# 2. 追加 .bashrc 配置
cat scripts/bashrc_append.sh >> /home/linaro/.bashrc

# 3. 重启服务
sudo pkill -f SophUI
```

## 效果

- SophUI HDMI 界面中 "aⁿ Claude Code" 按钮 → 点击进入 Claude Code
- SSH 登录不受影响
- 自动检测 SophUI 终端环境

## 文件说明

| 文件 | 说明 |
|------|------|
| `andata_equip_install.md` | 完整安装文档（含架构分析、偏移量速查表） |
| `scripts/patch_sophui.py` | SophUI 二进制补丁脚本 |
| `scripts/bashrc_append.sh` | .bashrc 追加的 Claude Code 启动逻辑 |
