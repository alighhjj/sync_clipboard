import time
import pyperclip
import requests
import json
import os
import sys
import wx
import wx.adv
import ctypes
import threading
import base64

def load_config():
    """
    从配置文件加载配置信息
    """
    try:
        # 优先尝试从执行目录加载
        config_path = os.path.join(os.path.dirname(sys.executable), 'config.json')
        if not os.path.exists(config_path):
            # 如果找不到，尝试从当前脚本目录加载
            config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
            # 如果还找不到，尝试加载模板
            if not os.path.exists(config_path):
                template_path = os.path.join(os.path.dirname(sys.executable), 'config.json.template')
                if os.path.exists(template_path):
                    config_path = template_path
        
        with open(config_path, 'r') as f:
            config = json.load(f)
            username = config.get('username')
            password = config.get('password')
            server_url = config.get('server_url')
            if not all([username, password, server_url]):
                raise ValueError("配置文件中缺少必要的配置项（username、password、server_url）")
            return {
                'auth': f"{username}:{password}",
                'server_url': server_url
            }
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
        print(f"读取配置文件失败: {str(e)}")
        return None

# 从配置文件加载配置信息
config = load_config()
if config is None:
    print("无法加载配置文件，程序将退出")
    sys.exit(1)

SERVER_URL = config['server_url']
encoded_data = base64.b64encode(config['auth'].encode('utf-8'))
encoded_data = encoded_data.decode('utf-8')

def upload_clipboard_content(content):
    """
    将剪贴板内容上传到服务器
    """
    payload = json.dumps({
        "File": "",
        "Clipboard": content,
        "Type": "File"
    })
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': 'Basic ' + encoded_data
    }

    try:
        response = requests.put(SERVER_URL, headers=headers, data=payload, timeout=5)
        response.raise_for_status()
        print(f"上传响应状态码：{response.status_code}")
        print(f"上传剪贴板内容: {content}")
    except requests.exceptions.RequestException as e:
        print(f"上传剪贴板内容失败: {str(e)}")

def download_clipboard_content():
    """
    从服务器下载剪贴板内容和 SyncClipboard.json 文件的内容
    """
    headers = {
        'Content-Type': 'application/json',
        'Authorization': 'Basic ' + encoded_data
    }
    try:
        response = requests.get(SERVER_URL, headers=headers, timeout=5)
        response.raise_for_status()
        data = json.loads(response.text)
        server_clipboard_content = data.get('Clipboard')
        print(f"下载响应状态码: {response.status_code}")
        print(f"下载剪贴板内容: {server_clipboard_content}")
        return server_clipboard_content
    except (requests.exceptions.RequestException, json.JSONDecodeError) as e:
        print(f"下载剪贴板内容失败: {str(e)}")
        return None

class SystemTrayApp(wx.App):
    def __init__(self, icon_path):
        super().__init__(clearSigInt=True)
        if not os.path.exists(icon_path):
            raise FileNotFoundError(f"Icon input file {icon_path} not found")
        self.icon = wx.adv.TaskBarIcon()
        self.icon.SetIcon(wx.Icon(icon_path), "Sync Clipboard")
        self.Bind(wx.adv.EVT_TASKBAR_LEFT_DOWN, self.on_left_down)
        self.create_menu()
        self.running = True
        self.paused = False

    def create_menu(self):
        menu = wx.Menu()
        self.pause_resume_item = menu.Append(wx.ID_ANY, "点击暂停")
        exit_item = menu.Append(wx.ID_EXIT, "退出")
        self.Bind(wx.EVT_MENU, self.on_pause_resume, self.pause_resume_item)
        self.Bind(wx.EVT_MENU, self.on_exit, exit_item)
        self.icon.Bind(wx.adv.EVT_TASKBAR_RIGHT_DOWN, lambda event: self.icon.PopupMenu(menu))

    def on_left_down(self, event):
        pass

    def on_pause_resume(self, event):
        self.paused = not self.paused
        if self.paused:
            self.pause_resume_item.SetItemLabel("点击恢复")
        else:
            self.pause_resume_item.SetItemLabel("点击暂停")

    def on_exit(self, event):
        self.running = False
        self.icon.RemoveIcon()
        self.icon.Destroy()
        wx.CallAfter(self.Exit)

def monitor_clipboard(app, local_clipboard, server_clipboard, base_clipboard):
    while app.running:
        if not app.paused:
            try:
                # 获取本地剪贴板内容
                local_clipboard["text_content"] = pyperclip.paste()
                
                # 尝试下载服务器剪贴板内容，最多重试3次
                retry_count = 0
                while retry_count < 3:
                    try:
                        server_clipboard["text_content"] = download_clipboard_content()
                        break
                    except Exception as e:
                        print(f"网络连接失败，重试中... ({retry_count + 1}/3)")
                        time.sleep(5)  # 等待5秒后重试
                        retry_count += 1
                        if retry_count == 3:
                            print("无法连接服务器，请检查网络连接")
                            server_clipboard["text_content"] = None
                            break

                # 更新时间戳
                if local_clipboard["text_content"] != base_clipboard["text_content"]:
                    local_clipboard["time"] = time.time()
                if server_clipboard["text_content"] and server_clipboard["text_content"] != base_clipboard["text_content"]:
                    server_clipboard["time"] = time.time()

                # 同步逻辑
                if local_clipboard["text_content"] != server_clipboard["text_content"]:
                    if server_clipboard["text_content"] is None:
                        # 如果服务器不可用，只上传本地内容
                        base_clipboard = local_clipboard.copy()
                        upload_clipboard_content(local_clipboard["text_content"])
                    elif local_clipboard["time"] > server_clipboard["time"]:
                        base_clipboard = local_clipboard.copy()
                        upload_clipboard_content(local_clipboard["text_content"])
                    else:
                        if server_clipboard["text_content"] is not None:
                            base_clipboard = server_clipboard.copy()
                            pyperclip.copy(server_clipboard["text_content"])
                            print("本地剪贴板内容已更新为云端内容")
            except Exception as e:
                print(f"发生未处理的异常: {str(e)}")
                time.sleep(10)  # 发生异常后等待10秒再继续

        wx.Yield()
        time.sleep(3)

def main():
    """
    监控剪贴板内容的变化并同步到服务器
    """
    # 隐藏命令行窗口
    ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)

    # 尝试多个位置查找图标文件
    icon_paths = [
        os.path.join(os.path.dirname(sys.executable), 'icon.ico'),  # exe 目录
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.ico'),  # 脚本目录
        "icon.ico"  # 当前工作目录
    ]
    
    icon_path = None
    for path in icon_paths:
        if os.path.exists(path):
            icon_path = path
            break
            
    if not icon_path:
        print("找不到图标文件，将使用默认图标")
        # 使用一个空图标或默认图标
        icon_path = os.path.join(os.path.dirname(sys.executable), 'icon.ico')
    app = SystemTrayApp(icon_path)
    local_clipboard = {"text_content": pyperclip.paste(), "time": time.time()}
    server_clipboard = {"text_content": download_clipboard_content(), "time": time.time()}
    base_clipboard = local_clipboard.copy()

    monitor_thread = threading.Thread(target=monitor_clipboard, args=(app, local_clipboard, server_clipboard, base_clipboard))
    monitor_thread.start()
    app.MainLoop()
    monitor_thread.join()

if __name__ == "__main__":
    main()
