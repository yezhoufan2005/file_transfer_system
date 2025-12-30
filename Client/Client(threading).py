import socket
import threading
import os
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

class Client:
    def __init__(self,root):
        self.root=root
        self.client_socket=None
        self.logged_in=False
        self.active_threads=[]
        self.setup_ui()

    # 用户界面
    def setup_ui(self):
        self.root.title("文件传输客户端")
        self.root.geometry("500x250+100+100")
        self.root.configure(bg="#F0F0F0")

        # 用户登录模块
        auth_frame=ttk.LabelFrame(self.root,text="用户登录")
        auth_frame.pack(pady=10,padx=15,fill="x")
        # 用户名控件
        ttk.Label(auth_frame,text="用户名:").grid(row=0,column=0,padx=5)
        self.username_entry=ttk.Entry(auth_frame)
        self.username_entry.grid(row=0,column=1,padx=5)
        # 密码控件
        ttk.Label(auth_frame,text="密码:").grid(row=1,column=0,padx=5)
        self.password_entry=ttk.Entry(auth_frame,show="*")
        self.password_entry.grid(row=1,column=1,padx=5)
        #登录控件
        self.login_btn=ttk.Button(auth_frame,text="登录",command=self.login,width=8)
        self.login_btn.grid(row=0,column=2,rowspan=2,padx=10)

        # 文件传输模块
        file_frame=ttk.LabelFrame(self.root,text="文件传输")
        file_frame.pack(pady=10,padx=15,fill="x")
        # 上传控件
        self.upload_btn=ttk.Button(
            file_frame,
            text="上传文件",
            command=self.upload_file,
            state=tk.DISABLED,
            width=12
        )
        self.upload_btn.pack(side=tk.LEFT,padx=5)
        # 下载内容
        download_frame=ttk.Frame(file_frame)
        download_frame.pack(side=tk.LEFT,padx=0)
        ttk.Label(download_frame,text="下载文件名:").pack(side=tk.LEFT)
        self.download_entry=ttk.Entry(download_frame,width=20)
        self.download_entry.pack(side=tk.LEFT,padx=5)
        # 下载控件
        self.download_btn=ttk.Button(
            download_frame,
            text="下载文件",
            command=self.download_file,
            state=tk.DISABLED,
            width=12
        )
        self.download_btn.pack(side=tk.LEFT,padx=5)
        # 退出控件
        exit_frame=ttk.Frame(self.root)
        exit_frame.pack(side=tk.RIGHT,pady=30)
        self.exit_btn=ttk.Button(
            exit_frame,
            text="退出程序",
            command=self.safe_exit,
            style="Danger.TButton",
            width=12
        )
        self.exit_btn.pack(side=tk.RIGHT,padx=55)

        # 状态栏模块
        self.status=ttk.Label(
            self.root,
            text="就绪",
            anchor=tk.W,
            relief=tk.SUNKEN
        )
        self.status.pack(side=tk.BOTTOM,fill=tk.X,padx=15)

        # 样式配置
        style=ttk.Style()
        style.configure("Danger.TButton",foreground="red")

        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW",self.safe_exit)

    # 用户登录
    def login(self):
        def attempt_login():
            try: # 尝试与服务器端建立连接
                self.client_socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                self.client_socket.connect(('127.0.0.1',55555)) # 127.0.0.1回环地址，端口号为44444
                username=self.username_entry.get() # 获取输入的用户名
                password=self.password_entry.get() # 获取输入的密码
                # 用户名和密码为空
                if not username or not password:
                    messagebox.showwarning("输入错误","用户名和密码不能为空")
                    return
                # 发送用户名和密码给服务器端
                self.client_socket.send(f"{username}:{password}".encode())
                response=self.client_socket.recv(1024).decode()
                # 客服端得到回应后操作
                if response=="登录成功":
                    self.logged_in=True
                    self.update_status("登录成功")
                    self.toggle_buttons(True)
                else:
                    messagebox.showerror("登录失败",response)
                    self.client_socket.close()
            except Exception as e:
                messagebox.showerror("连接错误",f"连接失败: {str(e)}")
                if self.client_socket:
                    self.client_socket.close()

        self.start_thread(attempt_login)

    # 登录按钮切换为不可操作
    def toggle_buttons(self,enabled):
        state=tk.NORMAL if enabled else tk.DISABLED
        self.upload_btn.config(state=state)
        self.download_btn.config(state=state)
        self.login_btn.config(state=tk.DISABLED if enabled else tk.NORMAL)

    # 上传文件操作
    def upload_file(self):
        file_path=filedialog.askopenfilename() # 获取上传文件路径
        if not file_path:
            messagebox.showwarning("输入错误","请输入文件路径")
            return
        def do_upload():
            try:
                self.client_socket.send("upload".encode())
                file_name=os.path.basename(file_path)
                file_size=os.path.getsize(file_path)

                # 发送文件信息
                self.client_socket.send(f"{file_name}:{file_size}".encode())

                # 发送文件内容
                progress=0
                with open(file_path,'rb') as f:
                    while True:
                        data=f.read(4096)
                        if not data:
                            break
                        self.client_socket.send(data)
                        progress+=len(data)
                        self.update_status(f"上传中: {progress}/{file_size} bytes")

                response=self.client_socket.recv(1024).decode()
                self.update_status(f"上传结果: {response}")

            except Exception as e:
                messagebox.showerror("上传错误",str(e))
                self.safe_exit()

        self.start_thread(do_upload)

    # 下载文件操作
    def download_file(self):
        file_name=self.download_entry.get() # 获取下载文件名
        if not file_name:
            messagebox.showwarning("输入错误","请输入文件名")
            return
        def do_download():
            try:
                self.client_socket.send("download".encode())
                self.client_socket.send(file_name.encode())

                file_size=self.client_socket.recv(1024).decode()
                if file_size.startswith("-"):
                    if file_size=="-1":
                        messagebox.showerror("错误","文件不存在")
                    else:
                        _,msg=file_size.split(":",1)
                        messagebox.showerror("错误",msg)
                    return

                file_size=int(file_size)
                save_path=filedialog.asksaveasfilename(
                    initialfile=file_name,
                    title="保存文件"
                )
                if not save_path:
                    return

                received=0
                with open(save_path,'wb') as f:
                    while received<file_size:
                        data=self.client_socket.recv(4096)
                        f.write(data)
                        received+=len(data)
                        self.update_status(f"下载中: {received}/{file_size} bytes")

                self.update_status(f"文件已保存至: {save_path}")

            except Exception as e:
                messagebox.showerror("下载错误",str(e))
                self.safe_exit()

        self.start_thread(do_download)

    # 安全退出
    def safe_exit(self):
        # 检查活跃线程
        active=any(t.is_alive() for t in self.active_threads)
        if active:
            confirm=messagebox.askyesno(
                "确认退出",
                "仍有传输任务进行中，确定要退出吗？",
                icon="warning"
            )
            if not confirm:
                return

        # 关闭连接
        if self.client_socket:
            try:
                self.client_socket.shutdown(socket.SHUT_RDWR)
                self.client_socket.close()
            except:
                pass

        # 清理资源
        self.root.destroy()

    # 多线程运行
    def start_thread(self,target):
        thread=threading.Thread(target=target)
        thread.daemon=True
        self.active_threads.append(thread)
        thread.start()

    # 更新状态
    def update_status(self,message):
        self.root.after(0,lambda: self.status.config(text=message))

if __name__=="__main__":
    root=tk.Tk()
    app=Client(root)
    root.mainloop()
