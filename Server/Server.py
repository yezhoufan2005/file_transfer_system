import socket
import threading
import psycopg2
import logging

# 配置数据库参数
db_config={
    "host": "localhost", # 数据库地址为localhost本地地址
    "port": "54321", # 数据库端口为54321
    "database": "socket", # 数据库名称为socket
    "user": "system", # 连接用户为system系统用户
    "password": "yzf20050310" # 用户密码
}
# 配置服务器参数
server_host='0.0.0.0' # 服务器IP地址为0.0.0.0即所有可用网络接口
server_port=55555 # 服务器端口号为55555
max_connections=5 # 服务器最大连接数为5
buffer_size=4096 # 服务器窗口大小为4KB
# 配置日志样式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class Server:
    def __init__(self):
        self.server_socket=None
        self.credentials={}
        self.running=False
        self.users()

    def users(self):
        """加载用户信息"""
        conn=psycopg2.connect(**db_config) # 创建连接
        cursor=conn.cursor() # 创建游标
        cursor.execute("SELECT name,password FROM users") # 执行SQL语句
        self.credentials={row[0]:row[1] for row in cursor.fetchall()} # 存储对应数据
        logging.info(f"服务器加载{len(self.credentials)}条用户信息") # 服务器端显示对应日志
        cursor.close() # 关闭游标
        conn.close() # 关闭连接

    def run(self):
        """启动服务器程序"""
        self.server_socket=socket.socket(socket.AF_INET,socket.SOCK_STREAM) # 调用socket创建套接字对象，AF_INET表示使用IPv4协议，SOCK_STREAM表示面向TCP协议
        self.server_socket.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1) # 调用setsockopt允许端口复用，解决服务器重启时因端口未释放导致的绑定失败
        self.server_socket.bind((server_host,server_port)) # 调用bind将套接字绑定到指定的地址和端口,0.0.0.0为所有可用网络接口,55555为指定端口
        self.server_socket.listen(max_connections) # 调用listen收听客户端连接请求，准备接受客户端连接
        self.running=True # 设置服务器运行状态
        logging.info(f"服务器启动，收听{server_host}:{server_port}") # 服务器端显示对应日志
        while self.running: # 服务器运行状态正确则循环执行
            client_socket,addr=self.server_socket.accept() # 调用accept接受客户端连接请求，获取客户端套接字和地址端口
            logging.info(f"客户端连接，接受{addr[0]}:{addr[1]}") # 服务器端显示对应日志
            client_connection=threading.Thread( # 创建线程
                target=self.client, # 线程执行client函数
                args=(client_socket,) # 将客户端套接字传递给client函数的参数
            )
            client_connection.start() # 启动线程，实现并发处理

    def client(self,client_socket):
        """处理客户端连接"""
        if not self.login(client_socket): # 如果身份验证错误则返回
            return
        while True: # 身份验证成功则循环执行
            action=client_socket.recv(1024).decode() # 获取客户端发送的操作
            if action=='upload': # 如果为上传文件操作则执行upload函数
                self.upload(client_socket)
            elif action=='download': # 如果为下载文件操作则执行download函数
                self.download(client_socket)

    def login(self,client_socket):
        """处理身份验证"""
        try:
            identity=client_socket.recv(1024).decode() # 获取客户端发送的身份信息，其中recv(1024)获取最多1024字节的数据，decode()将字节流转换为字符串
            name,password=identity.split(':',1) # 获取对应用户名和密码
            # 用户名错误
            if name not in self.credentials:
                client_socket.send("用户名错误".encode()) # 向客户端发送错误
                logging.warning(f"用户{name}用户名错误") # 服务器端显示对应日志
                return False
            # 密码错误
            if self.credentials[name]!=password:
                client_socket.send("密码错误".encode()) # 向客户端发送错误
                logging.warning(f"用户{name}密码错误") # 服务器端显示对应日志
                return False
            # 登录成功
            client_socket.send("登录成功".encode()) # 向客户端发送成功
            logging.info(f"用户{name}登录成功") # 服务器端显示对应日志
            return True
        except Exception as e:
            logging.error(f"用户登录失败:{str(e)}") # 服务器端显示对应日志
            return False

    def upload(self,client_socket):
        """处理文件上传"""
        try:
            file_info=client_socket.recv(1024).decode() # 获取客户端发送的需要上传的文件信息
            file_name,file_size=file_info.split(':',1) # 获取对应文件名和文件大小
            file_size=int(file_size) # 设置文件大小为整型
            max_file_size=100*1024*1024 # 最大文件大小为100B*1024*1024=100MB
            if file_size>max_file_size: # 添加安全限制,文件最大不能超过100MB
                client_socket.send("文件大小超出限制".encode()) # 向客户端发送错误
                return
            with open(file_name,'wb') as f: # 打开对应文件为wb模式
                received=0 # 初始接受数据量置0
                while received<file_size: # 当接受数据量小于文件大小时持续接受文件数据
                    data=client_socket.recv(buffer_size) # 获取客户端发送的文件数据
                    if not data: # 没有数据后退出接受数据
                        break
                    f.write(data) # 将接受到的数据写入文件中
                    received+=len(data) # 接受数据量加上已接受数据
            if received==file_size: # 如果接受数据量等于文件大小，说明文件完整
                client_socket.send("文件上传成功".encode()) # 向客户端发送成功
                logging.info(f"接收文件成功:{file_name}({file_size}bytes)") # 服务器端显示对应日志
            else: # 否则说明文件缺失
                client_socket.send("文件上传缺失".encode()) # 向客户端发送错误
                logging.warning(f"接收文件缺失:{file_name}") # 服务器端显示对应日志
        except Exception as e: # 操作错误
            client_socket.send(f"上传文件错误:{str(e)}".encode()) # 向客户端发送错误
            logging.error(f"接受文件错误:{str(e)}") # 服务器端显示对应日志

    def download(self,client_socket):
        """处理文件下载"""
        try:
            file_name=client_socket.recv(1024).decode() # 获取客户端发送的需要下载的文件名
            with open(file_name,'rb') as f: # 打开对应文件为rb模式
                file_data=f.read() # 读取文件数据
                file_size=len(file_data) # 获取文件大小
                client_socket.send(f"{file_size}".encode()) # 向客户端发送文件大小
                client_socket.sendall(file_data) # 向客户端发送所有文件数据
                logging.info(f"发送文件成功:{file_name}({file_size}bytes)") # 服务器端显示对应日志
        except FileNotFoundError: # 文件不存在
            client_socket.send("下载文件不存在".encode()) # 向客户端发送错误
            logging.warning(f"发送文件不存在:{file_name}") # 服务器端显示对应日志
        except Exception as e: # 操作错误
            client_socket.send(f"下载文件错误:{str(e)}".encode()) # 向客户端发送错误
            logging.error(f"发送文件错误:{str(e)}") # 服务器端显示对应日志

if __name__=="__main__":
    server=Server()
    server.run()
