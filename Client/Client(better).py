import socket
import threading
import os
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

# 客户端配置
SERVER_ADDRESS = ('127.0.0.1', 55555)
BUFFER_SIZE = 4096
MAX_RETRIES = 3


class EnhancedFileTransferClient:
    def __init__(self, root):
        self.root = root
        self.client_socket = None
        self.logged_in = False
        self.transfer_active = False
        self.setup_ui()
        self.setup_style()
        self.transfer_history = []

    def setup_ui(self):
        """初始化增强版用户界面"""
        self.root.title("基于socket的TCP文件传输程序")
        self.root.geometry("1000x800+10+10")
        self.root.resizable(True, True)

        # 主容器
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 认证模块
        auth_frame = ttk.LabelFrame(main_frame, text="用户认证", padding=10)
        auth_frame.pack(fill=tk.X, pady=5)

        ttk.Label(auth_frame, text="用户名:").grid(row=0, column=0, padx=5, sticky='e')
        self.username_entry = ttk.Entry(auth_frame, width=25)
        self.username_entry.grid(row=0, column=1, padx=5, sticky='w')

        ttk.Label(auth_frame, text="密　码:").grid(row=1, column=0, padx=5, sticky='e')
        self.password_entry = ttk.Entry(auth_frame, show="*", width=25)
        self.password_entry.grid(row=1, column=1, padx=5, sticky='w')

        self.login_btn = ttk.Button(
            auth_frame,
            text="登录",
            command=self.login,
            width=8
        )
        self.login_btn.grid(row=0, column=2, rowspan=2, padx=10, sticky='ns')

        # 文件操作模块
        transfer_frame = ttk.LabelFrame(main_frame, text="文件传输", padding=10)
        transfer_frame.pack(fill=tk.X, pady=10)

        # 上传组件
        upload_frame = ttk.Frame(transfer_frame)
        upload_frame.pack(fill=tk.X, pady=5)
        self.upload_btn = ttk.Button(
            upload_frame,
            text="选择文件上传",
            command=self.init_upload,
            state=tk.DISABLED
        )
        self.upload_btn.pack(side=tk.LEFT, padx=5)
        self.upload_info = ttk.Label(upload_frame, text="未选择文件", width=60)
        self.upload_info.pack(side=tk.LEFT, padx=5)

        # 下载组件
        download_frame = ttk.Frame(transfer_frame)
        download_frame.pack(fill=tk.X, pady=5)
        ttk.Label(download_frame, text="下载文件名:").pack(side=tk.LEFT)
        self.download_entry = ttk.Entry(download_frame, width=25)
        self.download_entry.pack(side=tk.LEFT, padx=5)
        self.download_btn = ttk.Button(
            download_frame,
            text="下载文件",
            command=self.init_download,
            state=tk.DISABLED
        )
        self.download_btn.pack(side=tk.LEFT)
        self.download_info = ttk.Label(download_frame, text="", width=40)
        self.download_info.pack(side=tk.LEFT, padx=5)

        # 进度条
        self.progress = ttk.Progressbar(
            main_frame,
            orient=tk.HORIZONTAL,
            mode='determinate'
        )
        self.progress.pack(fill=tk.X, pady=10)

        # 传输记录
        history_frame = ttk.LabelFrame(main_frame, text="传输记录", padding=10)
        history_frame.pack(fill=tk.BOTH, expand=True)

        columns = ('time', 'type', 'filename', 'path')
        self.history_tree = ttk.Treeview(
            history_frame,
            columns=columns,
            show='headings',
            selectmode='browse'
        )
        self.history_tree.heading('time', text='时间')
        self.history_tree.heading('type', text='类型')
        self.history_tree.heading('filename', text='文件名')
        self.history_tree.heading('path', text='路径')
        self.history_tree.column('time', width=160, anchor='center')
        self.history_tree.column('type', width=100, anchor='center')
        self.history_tree.column('filename', width=180)
        self.history_tree.column('path', width=400)

        vsb = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        hsb = ttk.Scrollbar(history_frame, orient="horizontal", command=self.history_tree.xview)
        self.history_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.history_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        history_frame.grid_columnconfigure(0, weight=1)
        history_frame.grid_rowconfigure(0, weight=1)

        # 控制按钮
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=10)
        self.cancel_btn = ttk.Button(
            control_frame,
            text="取消传输",
            command=self.cancel_transfer,
            state=tk.DISABLED
        )
        self.cancel_btn.pack(side=tk.LEFT)

        ttk.Button(
            control_frame,
            text="退出程序",
            command=self.safe_exit,
            style='Danger.TButton'
        ).pack(side=tk.RIGHT, padx=5)

        self.logout_btn = ttk.Button(
            control_frame,
            text="退出登录",
            command=self.logout,
            state=tk.DISABLED,
            style='Warning.TButton'
        )
        self.logout_btn.pack(side=tk.RIGHT, padx=5)

        self.root.protocol("WM_DELETE_WINDOW", self.safe_exit)

    def setup_style(self):
        """配置界面样式"""
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TLabel', padding=5)
        style.configure('TButton', padding=5, font=('微软雅黑', 10))
        style.configure('TEntry', font=('微软雅黑', 10))
        style.configure('Treeview', font=('微软雅黑', 9), rowheight=28)
        style.configure('Treeview.Heading', font=('微软雅黑', 10, 'bold'))
        style.map('Treeview', background=[('selected', '#0078D7')])
        style.configure('Danger.TButton', foreground='white', background='#dc3545')
        style.configure('Warning.TButton', foreground='white', background='#ffc107')

    def add_transfer_record(self, transfer_type, filename, path):
        """添加传输记录"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.transfer_history.append((timestamp, transfer_type, filename, path))
        self.history_tree.insert(
            '', 'end',
            values=(timestamp, transfer_type.upper(), filename, path)
        )
        self.history_tree.see(self.history_tree.get_children()[-1])

    def toggle_controls(self, state):
        """切换控件状态"""
        state = tk.NORMAL if state else tk.DISABLED
        self.upload_btn.config(state=state)
        self.download_btn.config(state=state)
        self.login_btn.config(state=tk.DISABLED if self.logged_in else tk.NORMAL)
        self.logout_btn.config(state=tk.NORMAL if self.logged_in else tk.DISABLED)

    def login(self):
        """处理用户登录"""
        def attempt_login():
            for _ in range(MAX_RETRIES):
                try:
                    self.client_socket = socket.socket()
                    self.client_socket.settimeout(5)
                    self.client_socket.connect(SERVER_ADDRESS)

                    username = self.username_entry.get()
                    password = self.password_entry.get()

                    if not (username and password):
                        messagebox.showwarning("输入错误", "用户名和密码不能为空")
                        return

                    self.client_socket.send(f"{username}:{password}".encode())
                    response = self.client_socket.recv(1024).decode()

                    if response == "登录成功":
                        self.logged_in = True
                        self.toggle_controls(True)
                        self.add_transfer_record("系统", "登录成功", "")
                        return
                    else:
                        messagebox.showerror("登录失败", response)
                except socket.timeout:
                    messagebox.showwarning("超时", "连接服务器超时")
                except Exception as e:
                    messagebox.showerror("连接错误", str(e))
                    break
            messagebox.showerror("错误", "无法连接到服务器")
            self.safe_exit()

        threading.Thread(target=attempt_login, daemon=True).start()

    def init_upload(self):
        """初始化文件上传"""
        file_path = filedialog.askopenfilename()
        if file_path:
            self.upload_info.config(
                text=f"已选择文件：{os.path.basename(file_path)}")
            self.progress['value'] = 0
            self.toggle_transfer_controls(True)
            threading.Thread(
                target=self.upload_file,
                args=(file_path,),
                daemon=True
            ).start()

    def upload_file(self, file_path):
        """执行文件上传"""
        try:
            self.client_socket.send(b'upload')
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)

            # 发送文件信息
            self.client_socket.send(f"{file_name}:{file_size}".encode())

            # 传输文件内容
            uploaded = 0
            start_time = time.time()
            with open(file_path, 'rb') as f:
                while not self.transfer_active and uploaded < file_size:
                    data = f.read(BUFFER_SIZE)
                    self.client_socket.send(data)
                    uploaded += len(data)
                    progress = (uploaded / file_size) * 100
                    self.root.after(50, self.progress.configure, {'value': progress})

            if uploaded == file_size:
                response = self.client_socket.recv(1024).decode()
                self.add_transfer_record("上传", file_name, file_path)
            else:
                self.add_transfer_record("上传取消", file_name, file_path)

        except Exception as e:
            self.add_transfer_record("上传错误", file_name, str(e))
        finally:
            self.toggle_transfer_controls(False)
            self.upload_info.config(text="未选择文件")

    def init_download(self):
        """初始化文件下载"""
        file_name = self.download_entry.get()
        if file_name:
            self.download_info.config(text=f"正在下载：{file_name}")
            self.progress['value'] = 0
            self.toggle_transfer_controls(True)
            threading.Thread(
                target=self.download_file,
                args=(file_name,),
                daemon=True
            ).start()

    def download_file(self, file_name):
        """执行文件下载"""
        try:
            self.client_socket.send(b'download')
            self.client_socket.send(file_name.encode())

            response = self.client_socket.recv(1024).decode()
            if response.startswith('-'):
                code, _, message = response.partition(':')
                self.add_transfer_record("下载错误", file_name, message)
                return

            file_size = int(response)
            save_path = filedialog.asksaveasfilename(
                initialfile=file_name,
                title="保存文件"
            )
            if not save_path:
                return

            received = 0
            start_time = time.time()
            with open(save_path, 'wb') as f:
                while not self.transfer_active and received < file_size:
                    data = self.client_socket.recv(BUFFER_SIZE)
                    f.write(data)
                    received += len(data)
                    progress = (received / file_size) * 100
                    self.root.after(50, self.progress.configure, {'value': progress})

            if received == file_size:
                self.add_transfer_record("下载", file_name, save_path)
            else:
                self.add_transfer_record("下载取消", file_name, save_path)

        except Exception as e:
            self.add_transfer_record("下载错误", file_name, str(e))
        finally:
            self.toggle_transfer_controls(False)
            self.download_entry.delete(0, tk.END)
            self.download_info.config(text="")

    def toggle_transfer_controls(self, active):
        """切换传输控件状态"""
        self.transfer_active = not active
        state = tk.NORMAL if active else tk.DISABLED
        self.cancel_btn.config(state=state)
        self.upload_btn.config(state=tk.DISABLED if active else tk.NORMAL)
        self.download_btn.config(state=tk.DISABLED if active else tk.NORMAL)

    def logout(self):
        """退出登录"""
        if self.transfer_active:
            if not messagebox.askyesno("确认退出登录", "当前有传输任务，确定要退出登录吗？"):
                return

        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        self.logged_in = False
        self.toggle_controls(False)
        self.username_entry.delete(0, tk.END)
        self.password_entry.delete(0, tk.END)
        self.add_transfer_record("系统", "用户注销", "")

    def cancel_transfer(self):
        """取消当前传输"""
        self.transfer_active = True
        self.add_transfer_record("系统", "传输取消", "")

    def safe_exit(self):
        """安全退出程序"""
        if self.transfer_active:
            if not messagebox.askyesno("确认退出", "当前有传输任务，确定要退出吗？"):
                return

        if self.client_socket:
            try:
                self.client_socket.close()
            except:
                pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = EnhancedFileTransferClient(root)
    root.mainloop()