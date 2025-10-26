# Sync Clipboard

一个跨设备剪贴板同步工具，支持在多台设备间同步剪贴板内容。

## 使用说明

### 1. 下载和安装

1. 从 [Releases](https://github.com/alighhjj/sync_clipboard/releases) 页面下载最新版本
2. 下载内容包括：
   - `sync_clipboard.exe`：主程序
   - `config.json.template`：配置文件模板

### 2. 配置

1. 将 `config.json.template` 重命名为 `config.json`
2. 编辑 `config.json`，填入你的配置信息：
   ```json
   {
       "username": "你的用户名",
       "password": "你的密码",
       "server_url": "服务器地址"
   }
   ```

### 3. 运行

1. 确保 `config.json` 与 `sync_clipboard.exe` 在同一目录下
2. 双击运行 `sync_clipboard.exe`
3. 程序会在系统托盘中显示图标
4. 右键点击托盘图标可以：
   - 暂停/恢复同步
   - 退出程序

### 4. 注意事项

- 首次运行时请确保已正确配置 `config.json`
- 配置文件中的服务器地址必须包含完整的URL和端口号
- 程序启动时会自动隐藏命令行窗口
- 如果遇到连接问题，请检查：
  1. 网络连接是否正常
  2. 服务器地址是否正确
  3. 用户名和密码是否正确

## 开发说明

### 本地构建

如果你想自己构建程序，可以按以下步骤操作：

1. 安装依赖：
   ```bash
   pip install -r requirements.txt
   pip install pyinstaller
   ```

2. 使用 PyInstaller 构建：
   ```bash
   pyinstaller --noconfirm --onefile --windowed --icon=icon.ico sync_clipboard.py
   ```

### GitHub Actions 自动构建

本项目配置了 GitHub Actions 自动构建流程：

1. 当推送新的版本标签（格式如 `v1.0.0`）时会触发构建
2. 构建完成后会自动创建 Release 并上传构建产物
3. 也可以在 Actions 页面手动触发构建