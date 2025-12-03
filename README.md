# 实时聊天应用

一个基于Flask和Socket.IO的实时聊天应用，支持音乐播放、天气查询和新闻获取等功能。

## 功能特性

- ✅ 用户登录认证
- ✅ 实时聊天功能
- ✅ 多房间支持
- ✅ 音乐播放功能（通过`@音乐一下 歌名`命令）
- ✅ 天气查询功能（通过`@天气 城市`命令）
- ✅ 新闻获取功能（通过`@新闻 时间`命令）
- ✅ 响应式设计
- ✅ 支持WebSocket和长轮询两种通信方式

## 技术栈

### 后端
- **Flask**: Python Web框架
- **Flask-SocketIO**: 实时通信支持
- **Eventlet**: 异步网络库

### 前端
- **HTML5**: 页面结构
- **CSS3**: 样式设计
- **JavaScript**: 交互逻辑
- **Socket.IO Client**: 实时通信客户端

## 项目结构

```
├── AI页面1 (1).html    # AI功能原型页面
├── AI页面1.html        # AI功能原型页面
├── app.py              # 后端主程序
├── chat.html           # 聊天页面
├── chatui.png          # 聊天界面设计图
├── config.json         # 配置文件
├── login.html          # 登录页面
├── loginui.png         # 登录界面设计图
├── requirements.txt    # 依赖包列表
├── static/             # 静态资源目录
├── test_api.py         # AI API测试脚本
└── venv/               # Python虚拟环境
```

- **AI页面1.html**：AI功能的原型页面，用于测试和演示AI交互功能
- **chatui.png/loginui.png**：界面设计图，展示了应用的视觉设计和布局规划

## 环境要求

- Python 3.7+
- pip 20.0+

## 安装和启动

### 1. 克隆或下载项目

### 2. 创建并激活虚拟环境

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 启动服务器

```bash
python app.py
```

服务器将在 `http://127.0.0.1:5000` 启动。

### 5. 访问应用

在浏览器中访问 `http://127.0.0.1:5000`，使用默认密码 `123456` 登录。

## 配置说明

### 配置文件

应用使用 `config.json` 文件进行配置，包含以下内容：

```json
{
  "servers": [
    {
      "name": "本地服务器",
      "url": "http://localhost:5000"
    },
    {
      "name": "测试服务器1",
      "url": "http://127.0.0.1:5000"
    },
    {
      "name": "测试服务器2",
      "url": "ws://localhost:5000/socket.io"
    }
  ]
}
```

### 修改端口

若需修改服务器端口，可在 `app.py` 文件末尾修改：

```python
if __name__ == '__main__':
    socketio.run(app, host='127.0.0.1', port=5000, debug=True)
```

### 修改密码

默认登录密码为 `123456`，可在 `app.py` 文件中修改：

```python
# 固定密码
FIXED_PASSWORD = '123456'
```

### SiliconFlow AI API配置

应用中包含了SiliconFlow AI API的配置，可用于后续扩展AI功能：

```python
# SiliconFlow API配置
API_KEY = "sk-fycxybccrvcpmcydinkhwsmtpllkjexhnycwpogwnwzrzzat"
MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
API_URL = "https://api.siliconflow.cn/v1/chat/completions"
```

如需使用AI功能，可替换为有效的API密钥，并在代码中调用该API。

### AI API测试脚本

项目中包含了`test_api.py`脚本，用于测试SiliconFlow AI API的连接和功能：

```bash
python test_api.py
```

测试示例：
```
正在测试API连接...

测试成功！
问题: 成都理工大学的校训是什么？
回答: 厚德博学，求实创新。
```

该脚本会测试一个关于成都理工大学校训的问题，并返回AI的回答，帮助你验证API配置是否正确。

## 使用指南

### 基本聊天

1. 登录后进入聊天页面
2. 选择或输入房间名称
3. 输入消息并发送

### 音乐播放

使用 `@音乐一下 歌名` 命令播放音乐，例如：

```
@音乐一下 成都
```

### 天气查询

使用 `@天气 城市` 命令查询天气，例如：

```
@天气 北京
```

### 新闻获取

使用 `@新闻 时间` 命令获取新闻，支持的时间参数：
- 今天
- 昨天
- 本周
- 上周

例如：

```
@新闻 今天
```

## 开发指南

### 添加新功能

#### 1. 后端开发

在 `app.py` 中添加新的Socket.IO事件处理函数：

```python
@socketio.on('new_event')
def handle_new_event(data):
    # 处理事件逻辑
    emit('event_response', {'data': response_data}, room=data['room'])
```

#### 2. 前端开发

在 `chat.html` 中添加事件监听和处理：

```javascript
socket.on('event_response', function(data) {
    // 处理服务器响应
});
```

### 数据库集成

当前项目使用模拟数据，如需集成数据库：

1. 安装数据库依赖（如SQLAlchemy）
2. 配置数据库连接
3. 创建数据模型
4. 替换模拟数据为数据库查询

### 扩展功能建议

- ✅ 用户注册功能
- ✅ 私聊功能
- ✅ 文件传输功能
- ✅ 表情系统
- ✅ 聊天记录保存
- ✅ 用户头像设置
- ✅ 深色主题支持

## 部署说明

### 本地部署

按照「安装和启动」部分的步骤即可。

### 服务器部署

1. 安装依赖
2. 配置生产环境（关闭debug模式）
3. 使用WSGI服务器（如Gunicorn）运行
4. 配置反向代理（如Nginx）

### 内网穿透

如需在外部访问本地服务器，可使用内网穿透工具（如ngrok）：

```bash
ngrok http 5000
```

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎通过以下方式联系：
- 项目地址：[GitHub Repository]
- 作者：[Your Name]
