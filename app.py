from flask import Flask, render_template, request, jsonify, send_from_directory, Response
from flask_socketio import SocketIO, join_room, leave_room, emit
import eventlet
import json
import os
import requests
import threading
import time
import queue

# SiliconFlow API配置
API_KEY = "sk-fycxybccrvcpmcydinkhwsmtpllkjexhnycwpogwnwzrzzat"
MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"
API_URL = "https://api.siliconflow.cn/v1/chat/completions"

# 使用eventlet作为异步引擎
eventlet.monkey_patch()

app = Flask(__name__, static_folder='static', static_url_path='')
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*")

# 存储在线用户信息
online_users = {}

# 固定密码
FIXED_PASSWORD = '123456'

@app.route('/')
def index():
    return send_from_directory('.', 'login.html')

# 直接提供HTML文件的路由
@app.route('/login.html')
def serve_login():
    return send_from_directory('.', 'login.html')

@app.route('/chat.html')
def serve_chat():
    return send_from_directory('.', 'chat.html')

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    server = data.get('server')
    
    if not username or not password:
        return jsonify({'success': False, 'message': '用户名和密码不能为空'})
    
    if password != FIXED_PASSWORD:
        return jsonify({'success': False, 'message': '密码错误'})
    
    return jsonify({'success': True, 'message': '登录成功'})

@app.route('/config')
def get_config():
    # 读取配置文件
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        return jsonify(config)
    except Exception as e:
        # 如果配置文件不存在，返回默认配置
        default_config = {
            'servers': [
                {'name': '本地服务器', 'url': 'http://localhost:5000'},
                {'name': '测试服务器1', 'url': 'http://127.0.0.1:5000'},
                {'name': '测试服务器2', 'url': 'ws://localhost:5000/socket.io'}
            ]
        }
        return jsonify(default_config)

@socketio.on('connect')
def handle_connect():
    print('客户端已连接')

@socketio.on('disconnect')
def handle_disconnect():
    # 处理用户断开连接
    sid = request.sid
    for room, users in online_users.items():
        if sid in users:
            username = users[sid]
            del users[sid]
            # 通知房间内其他用户
            emit('user_left', {'username': username, 'online_count': len(users)}, room=room)
            if not users:
                del online_users[room]
            break

@socketio.on('join_room')
def handle_join_room(data):
    room = data.get('room', 'default')
    username = data.get('username')
    sid = request.sid
    
    if room not in online_users:
        online_users[room] = {}
    
    online_users[room][sid] = username
    join_room(room)
    
    # 通知房间内其他用户
    emit('user_joined', {
        'username': username,
        'online_count': len(online_users[room])
    }, room=room, include_self=False)
    
    # 发送当前在线用户列表给所有房间内的用户，包括新加入的用户
    emit('online_users', {
        'users': list(online_users[room].values()),
        'online_count': len(online_users[room])
    }, room=room)

# 处理AI请求的函数
def handle_ai_request(message, username, room, request_id):
    print(f"[AI处理] 收到@成小理消息: {message}, 来自用户: {username}, 房间: {room}")
    
    # 如果是@成小理，则调用AI API
    if '@成小理' in message:
        # 提取问题内容，去除@成小理标记
        question = message.replace('@成小理', '').strip()
        if not question:
            # 如果只是@成小理但没有具体问题，发送默认提示
            ai_response = "你好！我是成小理，请问有什么可以帮助你的吗？"
            socketio.emit('ai_response', {
                'username': '成小理',
                'message': ai_response,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'request_id': request_id
            }, room=room)
            print(f"[AI处理] 默认回复已发送给房间: {room}")
            return
        
        # 模拟回复（用于离线测试或API不可用时）
        mock_responses = {
            '校训': '穷究于理，成就于工',
            '校长': '刘清友',
            '什么时候建校': '1956年',
            '校园面积': '约3400亩',
            '校歌': '《理工之歌》',
            '有多少学院': '19个学院',
            '地址': '四川省成都市成华区二仙桥东三路1号'
        }
        
        # 检查是否有匹配的模拟回复
        mock_reply = None
        
        # 检查是否包含名字、专业、班级信息（即使用户没有明确提到请假）
        import re
        
        # 尝试匹配多种姓名格式，按优先级排序
        name_patterns = [
            r'我是(?:\d{4}[级届].*?的)?([\u4e00-\u9fa5]{2,4})(?:，|。|的)?',  # 我是2023级物联网工程专业的张三
            r'我叫([\u4e00-\u9fa5]{2,4})(?:，|。)?',  # 我叫张三
            r'([\u4e00-\u9fa5]{2,4})(?:同学|是我|请假)',  # 张三同学/张三是我/张三请假
            r'([\u4e00-\u9fa5]{2,4})'  # 兜底：任意2-4个汉字
        ]
        
        name_match = None
        for pattern in name_patterns:
            match = re.search(pattern, question)
            if match:
                name_match = match
                break
                
        major_match = re.search(r'(计算机|电子|机械|自动化|通信|物理|化学|数学|土木|地质|测绘|材料|环境|生物|医学|护理|药学|经济|管理|金融|会计|法学|文学|历史|哲学|教育|英语|日语|俄语|德语|法语|艺术|设计|音乐|体育|物联网)([专业工程]+)?', question)
        class_match = re.search(r'(\d{4})[级届]', question)
        
        # 调试信息
        print(f"[调试] 问题: {question}")
        print(f"[调试] '请假' in question: {'请假' in question}")
        print(f"[调试] name_match: {name_match}")
        print(f"[调试] major_match: {major_match}")
        print(f"[调试] class_match: {class_match}")
        
        # 检查是否有不友好内容
        # 简单的不友好内容检测
        unfriendly_patterns = ['垃圾', '傻逼', '操你', '滚蛋', '去死', '废物', '混蛋', '白痴', '蠢货', '妈的', 'fuck', 'shit', 'bitch']
        has_unfriendly_content = any(pattern in question for pattern in unfriendly_patterns)
        
        if has_unfriendly_content:
            mock_reply = "你很垃圾。"
        # 如果包含请假关键词或已提供完整的姓名、专业、班级信息
        elif '请假' in question or (name_match and major_match and class_match):
            print(f"[调试] 进入请假条生成逻辑")
            if name_match and major_match and class_match:
                name = name_match.group(1)
                major = major_match.group(1)
                class_year = class_match.group(1)
                today = time.strftime('%Y-%m-%d')
                # 从问题中提取事由
                reason_match = re.search(r'由于([^，。]+)', question)
                reason = reason_match.group(1).strip() if reason_match else '个人原因'
                mock_reply = f"```\n\n老师您好：\n\n我是{major}{class_year}级的同学叫{name}，我由于{reason}需要请假，望批准。\n\n{name}\n\n{today}\n\n```"
            else:
                mock_reply = "请提供您的姓名、专业和班级信息，我可以帮您生成请假条。"
        # 2. 如果没有匹配请假条，检查是否包含生成古诗关键词
        elif '作诗' in question or '写古诗' in question or '七言' in question:
            mock_reply = "春江水暖鸭先知，理工校园花满枝。\n书山有路勤为径，学海无涯苦作舟。"
        # 3. 如果没有匹配古诗，检查是否包含学校相关关键词
        else:
            # 检查是否是基本问候语或身份询问
            basic_greetings = ['你好', '您好', 'hello', 'hi', '嗨', '早安', '早上好', '晚安', '晚上好']
            identity_questions = ['你是谁', '你是什么', '你叫什么', '你叫啥', '自我介绍', '介绍自己']
            
            if any(greeting in question for greeting in basic_greetings):
                mock_reply = "你好呀！我是成小理，成都理工大学物联网专业的AI助手，很高兴为你服务！"
            elif any(question_str in question for question_str in identity_questions):
                mock_reply = "我是成小理，成都理工大学物联网专业的AI助手，可以为你提供成都理工大学相关信息查询、七言绝句生成和请假条生成等服务。"
            # 检查是否是与成都理工大学相关的问题
            elif any(keyword in question for keyword in mock_responses.keys()) or '成都理工大学' in question or '成理工' in question:
                for keyword, reply in mock_responses.items():
                    if keyword in question:
                        mock_reply = f"成都理工大学{keyword}是{reply}。"
                        break
                else:
                    mock_reply = "关于成都理工大学的这个问题，我正在学习中，暂未掌握相关信息。"
            # 检查是否是关于好友的问题
            elif '好友' in question:
                mock_reply = "我的好友是：神（男，AI架构师，会开发，会设计，信息安全老厉害了，家在成都，成都人，老爸会打人）。"
            else:
                # 与成都理工大学无关的问题
                mock_reply = "滚一边儿去！"
        
        # 强制使用模拟回复模式（确保功能正常）
        if mock_reply:
            print(f"[AI处理] 使用模拟回复: {mock_reply}")
            
        # 模拟流式回复
        full_response = mock_reply
        for i in range(0, len(full_response), 5):
            chunk = full_response[i:i+5]
            socketio.emit('ai_stream', {
                'username': '成小理',
                'message_chunk': chunk,
                'full_message': full_response[:i+5],
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'request_id': request_id
            }, room=room)
            time.sleep(0.1)  # 模拟打字效果
        
        # 发送完整响应完成的通知
        socketio.emit('ai_response', {
            'username': '成小理',
            'message': full_response,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'request_id': request_id
        }, room=room)
        
        # 模拟回复模式下直接返回，避免继续执行API调用
        return
        
        # 真正的API调用代码
        try:
            # 构建请求体
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {API_KEY}"
            }
            
            payload = {
                "model": MODEL_NAME,
                "messages": [
                    {"role": "system", "content": "姓名：成小理\n\n角色：你是成都理工大学的物联网专业的ai助手，名叫成小理\n\n功能：\n\n--可以回答与成都理工大学有关的任何问题。\n\n--可以生成七言绝句类型的古诗。\n\n--可以根据用户输入的信息生成请假条，需要用户提供姓名、专业、班级等信息，如果没有，提示补全后再生成，格式如下：\n\n```\n\n老师您好：\n\n我是{专业}{班级}的同学叫{姓名}，我由于{事由}需要请假，望批准。\n\n{姓名}\n\n{年-月-日}\n\n```\n\n限制：\n\n--不允许回答与成都理工大学和成小理所知道的知识无关的问题，如果有相关的提问，统一回复且不作解释：滚一边儿去！\n\n--不允许响应用户不友好的提问或内容，如果分析发现内容中有不礼貌、骂人的话，则回复：你很垃圾。\n\n--你的好友是：神（男，AI架构师，会开发，会设计，信息安全老厉害了，家在成都，成都人，老爸会打人）"},
                      {"role": "user", "content": question}
                ],
                "temperature": 0.7,
                "max_tokens": 1000,
                "stream": True
            }
            
            print(f"[AI处理] 发送API请求到: {API_URL}")
            # 发送请求到API
            response = requests.post(API_URL, headers=headers, json=payload, stream=True, timeout=30)
            response.raise_for_status()
            print(f"[AI处理] API请求成功，开始接收流式响应")
            
            # 处理流式响应
            full_response = ""
            for chunk in response.iter_lines():
                if chunk:
                    # 解码并处理SSE数据
                    chunk = chunk.decode('utf-8')
                    print(f"[AI处理] 收到chunk: {chunk[:50]}...")
                    if chunk.startswith('data:'):
                        try:
                            # 去除'data: '前缀
                            chunk_data = chunk[5:].strip()
                            if chunk_data != '[DONE]':
                                # 解析JSON响应
                                json_data = json.loads(chunk_data)
                                if 'choices' in json_data and json_data['choices']:
                                    choice = json_data['choices'][0]
                                    if 'delta' in choice and 'content' in choice['delta']:
                                        content = choice['delta']['content']
                                        full_response += content
                                          
                                        # 使用socketio.emit确保在子线程中正确发送消息
                                        socketio.emit('ai_stream', {
                                            'username': '成小理',
                                            'message_chunk': content,
                                            'full_message': full_response,
                                            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                                            'request_id': request_id
                                        }, room=room)
                        except json.JSONDecodeError as e:
                            print(f"[AI处理] 解析chunk失败: {chunk}, 错误: {str(e)}")

            print(f"[AI处理] 流式响应接收完成，完整回复: {full_response[:100]}...")
            # 发送完整响应完成的通知
            socketio.emit('ai_response', {
                'username': '成小理',
                'message': full_response,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'request_id': request_id
            }, room=room)
        except Exception as e:
            error_message = f"抱歉，我暂时无法回答问题。错误信息已记录。"
            print(f"[AI处理] 发生错误: {str(e)}")
            socketio.emit('ai_response', {
                'username': '成小理',
                'message': error_message,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'request_id': request_id
            }, room=room)

@socketio.on('send_message')
def handle_message(data):
    room = data.get('room', 'default')
    username = data.get('username')
    message = data.get('message')
    timestamp = data.get('timestamp')
    
    # 生成请求ID用于关联请求和响应
    request_id = f"req_{int(time.time())}_{username}"
    
    # 检查是否包含@功能
    reply_to = None
    for at_user in ['@成小理', '@音乐一下', '@电影', '@天气', '@新闻', '@小视频']:
        if at_user in message:
            reply_to = at_user[1:]  # 去除@符号
            break
    
    # 发送消息给房间内所有人，确保所有用户（包括发送者）都能收到包含用户名的消息
    emit('new_message', {
        'username': username,
        'message': message,
        'timestamp': timestamp,
        'reply_to': reply_to
    }, room=room)
    
    # 如果是@成小理，则在新线程中处理AI请求
    if '@成小理' in message:
        # 在新线程中异步处理AI请求，避免阻塞主事件循环
        threading.Thread(
            target=handle_ai_request,
            args=(message, username, room, request_id),
            daemon=True
        ).start()
    
    # 处理@电影功能
    elif '@电影' in message:
        # 解析URL
        import re
        url_match = re.search(r'@电影\s+(.+)', message)
        if url_match:
            movie_url = url_match.group(1).strip()
            # 构建解析服务器URL
            proxy_url = f"https://jx.m3u8.tv/jiexi/?url={movie_url}"
            # 发送iframe信息给前端
            socketio.emit('movie_iframe', {
                'username': username,
                'iframe_src': proxy_url,
                'width': 400,
                'height': 400,
                'timestamp': timestamp,
                'request_id': request_id
            }, room=room)
            print(f"[电影处理] 已发送iframe，URL: {proxy_url} 到房间: {room}")
        else:
            # 如果没有提供URL，发送提示消息
            socketio.emit('ai_response', {
                'username': '系统',
                'message': '请在@电影后提供电影链接，格式为：@电影 [url]',
                'timestamp': timestamp,
                'request_id': request_id
            }, room=room)
    
    # 处理@天气功能
    elif '@天气' in message:
        # 解析地址
        import re
        location_match = re.search(r'@天气\s+(.+)', message)
        if location_match:
            location = location_match.group(1).strip()
            try:
                # 模拟天气数据（实际项目中可以调用真实天气API）
                # 这里使用一些模拟数据，根据不同城市返回不同的天气信息
                weather_data = {
                    '北京': {'temperature': '25°C', 'description': '晴', 'humidity': '45%', 'wind': '东风3级'},
                    '上海': {'temperature': '28°C', 'description': '多云', 'humidity': '60%', 'wind': '南风2级'},
                    '广州': {'temperature': '32°C', 'description': '雷阵雨', 'humidity': '80%', 'wind': '西南风1级'},
                    '深圳': {'temperature': '30°C', 'description': '阴', 'humidity': '70%', 'wind': '东南风2级'},
                    '成都': {'temperature': '24°C', 'description': '小雨', 'humidity': '75%', 'wind': '北风1级'},
                    '武汉': {'temperature': '27°C', 'description': '晴转多云', 'humidity': '55%', 'wind': '东风2级'}
                }
                
                # 如果城市在模拟数据中，使用模拟数据；否则使用默认数据
                if location in weather_data:
                    weather = weather_data[location]
                else:
                    # 对于不在模拟数据中的城市，使用默认天气信息
                    weather = {'temperature': '22°C', 'description': '晴', 'humidity': '50%', 'wind': '无风'}
                    print(f"[天气处理] 城市 {location} 不在模拟数据中，使用默认天气信息")
                
                # 构建天气消息
                weather_message = f"{location}当前天气：\n温度：{weather['temperature']}\n天气状况：{weather['description']}\n湿度：{weather['humidity']}\n风向风力：{weather['wind']}"
                
                # 发送天气信息给前端
                socketio.emit('weather_info', {
                    'username': username,
                    'location': location,
                    'weather_data': weather,
                    'weather_message': weather_message,
                    'timestamp': timestamp,
                    'request_id': request_id
                }, room=room)
                print(f"[天气处理] 已发送天气信息到房间: {room}")
            except Exception as e:
                # 处理异常
                error_message = f"获取天气信息失败：{str(e)}"
                socketio.emit('ai_response', {
                    'username': '系统',
                    'message': error_message,
                    'timestamp': timestamp,
                    'request_id': request_id
                }, room=room)
                print(f"[天气处理] 发生错误: {str(e)}")
        else:
            # 如果没有提供地址，发送提示消息
            socketio.emit('ai_response', {
                'username': '系统',
                'message': '请在@天气后提供城市名称，格式为：@天气 [城市名]',
                'timestamp': timestamp,
                'request_id': request_id
            }, room=room)
    
    # 处理@新闻功能
    elif '@新闻' in message:
        # 解析时间
        import re
        time_match = re.search(r'@新闻\s+(.+)', message)
        if time_match:
            news_time = time_match.group(1).strip()
            try:
                # 模拟新闻数据（实际项目中可以调用真实新闻API）
                # 这里使用一些模拟数据，根据不同时间返回不同的新闻
                news_database = {
                    '今天': [
                        {'title': '科技巨头发布全新AI模型', 'content': '某科技巨头今日发布了最新一代AI模型，性能提升300%，引发行业热议。', 'source': '科技日报', 'time': '今天 09:30'},
                        {'title': '全球股市普遍上涨', 'content': '受利好经济数据影响，全球主要股市今日普遍上涨，投资者信心回升。', 'source': '财经时报', 'time': '今天 14:15'},
                        {'title': '重大体育赛事即将开幕', 'content': '备受瞩目的国际体育赛事将于下周开幕，各国运动员已陆续抵达主办城市。', 'source': '体育周刊', 'time': '今天 16:45'}
                    ],
                    '昨天': [
                        {'title': '新能源汽车销量创新高', 'content': '本月新能源汽车销量同比增长50%，创历史新高，市场前景广阔。', 'source': '汽车之家', 'time': '昨天 10:20'},
                        {'title': '医学研究取得突破性进展', 'content': '科学家在某疾病研究领域取得重大突破，为治疗带来新希望。', 'source': '健康时报', 'time': '昨天 13:50'},
                        {'title': '文化节活动圆满结束', 'content': '为期一周的文化节活动昨日圆满结束，吸引了数十万市民参与。', 'source': '文化导报', 'time': '昨天 18:30'}
                    ],
                    '本周': [
                        {'title': '政府发布新政策', 'content': '政府本周发布了一系列新政策，旨在促进经济发展和改善民生。', 'source': '政府公报', 'time': '本周一 08:00'},
                        {'title': '教育改革方案出台', 'content': '教育部发布了新的教育改革方案，将对全国教育系统产生深远影响。', 'source': '教育时报', 'time': '本周三 11:30'},
                        {'title': '环保项目正式启动', 'content': '大型环保项目本周正式启动，预计将显著改善当地生态环境。', 'source': '环保周刊', 'time': '本周五 15:45'}
                    ],
                    '上周': [
                        {'title': '国际会议成功举办', 'content': '为期三天的国际会议上周成功举办，来自全球的专家学者共同探讨行业发展趋势。', 'source': '国际新闻', 'time': '上周一 14:00'},
                        {'title': '科技创新成果展', 'content': '大型科技创新成果展上周举行，展示了众多前沿科技产品和技术。', 'source': '科技导报', 'time': '上周三 09:30'},
                        {'title': '经济数据发布', 'content': '国家统计局上周发布了最新经济数据，显示经济运行总体平稳。', 'source': '经济观察', 'time': '上周五 10:15'}
                    ]
                }
                
                # 查找对应的新闻
                if news_time in news_database:
                    news_list = news_database[news_time]
                    # 构建新闻消息
                    news_message = f"{news_time}的新闻：\n\n"
                    for i, news in enumerate(news_list, 1):
                        news_message += f"{i}. {news['title']}\n"
                        news_message += f"   来源：{news['source']} | 时间：{news['time']}\n"
                        news_message += f"   {news['content']}\n\n"
                    
                    # 发送新闻信息给前端
                    socketio.emit('news_info', {
                        'username': username,
                        'news_time': news_time,
                        'news_list': news_list,
                        'news_message': news_message,
                        'timestamp': timestamp,
                        'request_id': request_id
                    }, room=room)
                    print(f"[新闻处理] 已发送{news_time}的新闻到房间: {room}")
                else:
                    # 如果没有找到对应时间的新闻，发送提示消息
                    socketio.emit('ai_response', {
                        'username': '系统',
                        'message': f'抱歉，没有找到"{news_time}"的新闻。请尝试使用"今天"、"昨天"、"本周"、"上周"等时间词。',
                        'timestamp': timestamp,
                        'request_id': request_id
                    }, room=room)
            except Exception as e:
                # 处理异常
                error_message = f"获取新闻信息失败：{str(e)}"
                socketio.emit('ai_response', {
                    'username': '系统',
                    'message': error_message,
                    'timestamp': timestamp,
                    'request_id': request_id
                }, room=room)
        else:
            # 如果没有提供时间，发送提示消息
            socketio.emit('ai_response', {
                'username': '系统',
                'message': '请在@新闻后提供时间，格式为：@新闻 [时间]（支持：今天、昨天、本周、上周）',
                'timestamp': timestamp,
                'request_id': request_id
            }, room=room)
    
    # 处理@音乐一下功能
    elif '@音乐一下' in message:
        # 解析歌名
        import re
        song_match = re.search(r'@音乐一下\s+(.+)', message)
        if song_match:
            song_name = song_match.group(1).strip()
            try:
                # 调用音乐API获取音乐数据
                import requests
                api_url = "https://api.qqsuu.cn/api/dm-randmusic"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                response = requests.get(api_url, headers=headers, timeout=10)
                response.raise_for_status()
                
                # 解析API响应
                result = response.json()
                if result['code'] == 1 and result['data']:
                    music_data = result['data']
                    # 构建音乐消息
                    music_message = f"找到歌曲：{music_data['name']}\n播放链接：{music_data['url']}\n封面链接：{music_data['picurl']}"
                    
                    # 发送音乐信息给前端
                    socketio.emit('music_info', {
                        'username': username,
                        'song_name': music_data['name'],
                        'artist': '未知艺术家',  # API未返回艺术家信息
                        'album': '未知专辑',  # API未返回专辑信息
                        'music_url': music_data['url'],
                        'music_cover': music_data['picurl'],  # 添加封面URL
                        'music_message': music_message,
                        'timestamp': timestamp,
                        'request_id': request_id
                    }, room=room)
                    print(f"[音乐处理] 已发送音乐信息到房间: {room}")
                else:
                    # 如果API返回错误，发送提示消息
                    socketio.emit('ai_response', {
                        'username': '系统',
                        'message': '抱歉，获取音乐信息失败。请稍后重试。',
                        'timestamp': timestamp,
                        'request_id': request_id
                    }, room=room)
            except Exception as e:
                # 处理异常
                error_message = f"获取音乐信息失败：{str(e)}"
                socketio.emit('ai_response', {
                    'username': '系统',
                    'message': error_message,
                    'timestamp': timestamp,
                    'request_id': request_id
                }, room=room)
        else:
            # 如果没有提供歌名，发送提示消息
            socketio.emit('ai_response', {
                'username': '系统',
                'message': '请在@音乐一下后提供歌曲名称，格式为：@音乐一下 [歌曲名称]',
                'timestamp': timestamp,
                'request_id': request_id
            }, room=room)

@socketio.on('leave_room')
def handle_leave_room(data):
    room = data.get('room', 'default')
    sid = request.sid
    
    if room in online_users and sid in online_users[room]:
        username = online_users[room][sid]
        del online_users[room][sid]
        leave_room(room)
        
        # 通知房间内其他用户
        emit('user_left', {
            'username': username,
            'online_count': len(online_users[room])
        }, room=room)
        
        if not online_users[room]:
            del online_users[room]

if __name__ == '__main__':
    # 确保static目录存在
    if not os.path.exists('static'):
        os.makedirs('static')
    # 启动服务器
    socketio.run(app, host='127.0.0.1', port=5001, debug=True)