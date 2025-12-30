import socket
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# 配置客户端参数
server_host='127.0.0.1' # 服务器IP地址为本地回环地址
server_port=55555 # 服务器端口号为55555
buffer_size=4096 # 客户端窗口大小为4KB

class Client:
    def __init__(self,root):
        self.root=root
        self.client_socket=None
        self.logged_in=False
        self.setup_ui()

    def setup_ui(self):
        """初始化用户界面"""
        self.root.title("基于socket的TCP文件传输程序") # 设置窗口标题
        self.root.geometry("500x250+100+100") # 设置窗口尺寸和位置
        self.root.configure(bg="#F0F0F0") # 设置窗口背景

        # 用户登录模块
        auth_frame=ttk.LabelFrame(self.root,text="用户登录")
        auth_frame.pack(pady=10,padx=15,fill="x")

        ttk.Label(auth_frame,text="用户名:").grid(row=0,column=0,padx=5)
        self.name_entry=ttk.Entry(auth_frame)
        self.name_entry.grid(row=0,column=1,padx=5)

        ttk.Label(auth_frame,text="密码:").grid(row=1,column=0,padx=5)
        self.password_entry=ttk.Entry(auth_frame,show="*")
        self.password_entry.grid(row=1,column=1,padx=5)

        self.login_btn=ttk.Button(auth_frame,text="登录",command=self.login,width=8)
        self.login_btn.grid(row=0,column=2,rowspan=2,padx=10)

        # 文件传输模块
        file_frame=ttk.LabelFrame(self.root,text="文件传输")
        file_frame.pack(pady=10,padx=15,fill="x")

        self.upload_btn=ttk.Button(
            file_frame,
            text="上传文件",
            command=self.upload,
            state=tk.DISABLED,
            width=12
        )
        self.upload_btn.pack(side=tk.LEFT, padx=5)

        download_frame=ttk.Frame(file_frame)
        download_frame.pack(side=tk.LEFT,padx=0)
        ttk.Label(download_frame,text="下载文件名:").pack(side=tk.LEFT)
        self.download_entry=ttk.Entry(download_frame,width=20)
        self.download_entry.pack(side=tk.LEFT,padx=5)

        self.download_btn=ttk.Button(
            download_frame,
            text="下载文件",
            command=self.download,
            state=tk.DISABLED,
            width=12
        )
        self.download_btn.pack(side=tk.LEFT, padx=5)

        # 退出程序按钮
        exit_frame=ttk.Frame(self.root)
        exit_frame.pack(side=tk.RIGHT, pady=30)
        self.exit_btn=ttk.Button(
            exit_frame,
            text="退出程序",
            command=self.root.destroy,
            style="Danger.TButton",
            width=12
        )
        self.exit_btn.pack(side=tk.RIGHT,padx=55)

        # 状态栏
        self.status = ttk.Label(
            self.root,
            text="就绪",
            anchor=tk.W,
            relief=tk.SUNKEN
        )
        self.status.pack(side=tk.BOTTOM,fill=tk.X,padx=15)

        # 样式配置
        style=ttk.Style()
        style.configure("Danger.TButton",foreground="red")

    def login(self):
        """处理用户登录"""
        name=self.name_entry.get() # 获取输入的用户名
        password=self.password_entry.get() # 获取输入的密码
        if not name or not password: # 如果用户名或密码为空
            messagebox.showwarning("输入错误","用户名和密码不能为空") # 弹出提示窗口
            return
        try:
            self.client_socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM) # 调用socket创建套接字对象，AF_INET表示使用IPv4协议，SOCK_STREAM表示面向TCP协议
            self.client_socket.connect((server_host,server_port)) # 调用connect请求连接服务器，127.0.0.1为本地回环地址,55555为指定端口
            self.client_socket.send(f"{name}:{password}".encode()) # 向服务器发送输入的用户名和密码
            response=self.client_socket.recv(1024).decode() # 接收服务器发送的回应

            if response=="登录成功": # 如果身份验证通过，接收到的回应为登录成功
                self.logged_in = True # 设置登录状态为True已登录
                self.update_status("登录成功") # 更新状态栏为登录成功
                self.toggle_buttons(True) # 转换按钮状态
            else: # 如果身份验证未通过，接收到的回应为登录失败
                messagebox.showerror("登录失败", response) # 弹出警告窗口
                self.client_socket.close() # 释放连接并撤销client_socket
        except Exception as e:
            messagebox.showerror("连接错误",f"连接失败:{str(e)}") # 弹出警告窗口
            self.client_socket.close()

    def toggle_buttons(self,enabled):
        """转换按钮状态"""
        state=tk.NORMAL if enabled else tk.DISABLED
        self.upload_btn.config(state=state) # 上传文件按钮可运行
        self.download_btn.config(state=state) # 下载文件按钮可运行
        self.login_btn.config(state=tk.DISABLED if enabled else tk.NORMAL)

    def upload(self):
        """处理文件上传"""
        file_path=filedialog.askopenfilename() # 获取需要上传的文件路径
        if not file_path: # 如果上传文件路径为空则退出函数
            messagebox.showwarning("输入错误","请选择文件路径") # 弹出提醒窗口
            return
        try:
            self.client_socket.send("upload".encode()) # 向服务器端发送upload操作
            file_name=os.path.basename(file_path) # 获取文件名
            file_size=os.path.getsize(file_path) # 获取文件大小
            self.client_socket.send(f"{file_name}:{file_size}".encode()) # 向服务器端发送文件名和文件大小
            with open(file_path,'rb') as f: # 打开对应文件为rb模式
                while True: # 如果文件未读完则循环执行
                    data=f.read(4096) # 读取文件数据
                    if not data: # 如果文件中没有数据量了则跳出循环
                        break
                    self.client_socket.send(data) # 向服务器端发送上传文件的数据
            response=self.client_socket.recv(1024).decode() # 接收服务器端的回应
            self.update_status(f"文件上传结果:{response}") # 根据服务器端回应更新状态栏
        except Exception as e:
            messagebox.showerror("文件上传错误",str(e)) # 弹出警告窗口

    def download(self):
        """处理文件下载"""
        file_name=self.download_entry.get() # 获取需要下载的文件名
        if not file_name: # 如果上传文件路径为空则退出函数
            messagebox.showwarning("输入错误","请输入文件名") # 弹出提醒窗口
            return
        try:
            self.client_socket.send("download".encode()) # 向服务器端发送download操作
            self.client_socket.send(file_name.encode()) # 向服务器端发送文件名
            file_size=self.client_socket.recv(1024).decode() # 接收服务器端发送的文件大小
            if file_size=="下载文件不存在": # 如果服务器端发送的文件大小为下载文件不存在
                messagebox.showerror("错误","文件不存在") # 说明没有该文件弹出提醒窗口
                return
            file_size=int(file_size) # 设置文件大小为整型
            save_path=filedialog.asksaveasfilename( # 让用户选择保存路径
                initialfile=file_name,
                title="保存文件"
            )
            if not save_path: # 如果没有保存路径
                messagebox.showwarning("错误","请选择保存路径") # 弹出警告窗口
                return
            with open(save_path,'wb') as f: # 打开对应文件为wb模式
                received=0 # 初始接受数据量置0
                while received<file_size: # 当接受数据量小于文件大小时持续接受文件数据
                    data=self.client_socket.recv(buffer_size) # 获取服务器端发送的文件数据
                    f.write(data) # 将接受到的数据写入文件中
                    received+=len(data) # 接受数据量加上已接受数据
            self.update_status(f"文件已下载至:{save_path}") # 根据保存路径更新状态栏
        except Exception as e:
            messagebox.showerror("文件下载错误",str(e)) # 弹出警告窗口

    def update_status(self,message):
        """更新状态栏"""
        self.status.config(text=message) # 更新状态栏内容为message

if __name__=="__main__":
    root=tk.Tk()
    client=Client(root)
    root.mainloop()
