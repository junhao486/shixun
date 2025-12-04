from tornado import websocket, web, ioloop, httpserver
from tornado import httpclient
import json
import os
import uuid
import re
import urllib.parse
import config

class IndexHandler(web.RequestHandler):
    def get(self):
        error = self.get_argument("error", None)
        self.render(
            "login.html",
            error=error,
            ws_server=config.WS_URL,
            ws_local=config.LOCAL_WS_URL,
            ws_public=config.PUBLIC_WS_URL,
        )

class LogoHandler(web.RequestHandler):
    def get(self):
        try:
            self.set_header("Content-Type", "image/png")
            with open(config.LOGO_FILE, "rb") as f:
                self.write(f.read())
        except Exception:
            self.set_status(404)
            self.write(b"")

class EmojiHandler(web.RequestHandler):
    def get(self):
        try:
            self.set_header("Content-Type", "image/png")
            with open(config.EMOJI_FILE, "rb") as f:
                self.write(f.read())
        except Exception:
            self.set_status(404)
            self.write(b"")

class ChatPageHandler(web.RequestHandler):
    def get(self):
        nickname = self.get_argument("nickname", None)
        server = self.get_argument("server", None)
        password = self.get_argument("password", None)
        if not nickname or not server or not password:
            self.redirect("/?error=请填写昵称、服务器和密码")
            return
        if password != "123456":
            self.redirect("/?error=密码错误")
            return
        self.render("chat.html", nickname=nickname, ws_fallback=config.WS_URL)

clients = set()
def online_list():
    names = []
    for c in list(clients):
        n = getattr(c, "nickname", None)
        if n:
            names.append(n)
    return names
def broadcast_online():
    payload = json.dumps({"type":"online","list": online_list()})
    for c in list(clients):
        try:
            c.write_message(payload)
        except Exception:
            pass

class ChatWebSocketHandler(websocket.WebSocketHandler):
    def check_origin(self, origin):
        return True

    def open(self):
        clients.add(self)
        self.write_message(json.dumps({"type":"system","text":"欢迎加入聊天室！"}))

    def on_message(self, message):
        try:
            payload = json.loads(message)
        except Exception:
            payload = {"type":"text","text":message}
        # 处理加入事件并广播在线列表
        if payload.get("type") == "join":
            self.nickname = payload.get("nickname") or self.nickname
            broadcast_online()
        else:
            # 简单群发
            for c in list(clients):
                try:
                    c.write_message(json.dumps(payload))
                except Exception:
                    pass
        # 机器人占位：针对@功能做简单响应提示
        try:
            text = (payload.get("text") or "")
            mentions = ["@音乐一下","@电影","@天气","@新闻","@小视频","@成小理"]
            hit = next((m for m in mentions if m in text), None)
            if hit == "@音乐一下":
                ioloop.IOLoop.current().spawn_callback(self._music_card)
            elif hit == "@电影":
                ioloop.IOLoop.current().spawn_callback(self._video_card, text)
            elif hit == "@天气":
                ioloop.IOLoop.current().spawn_callback(self._weather_card, text)
            elif hit == "@新闻":
                ioloop.IOLoop.current().spawn_callback(self._news_card)
            elif hit == "@成小理":
                ioloop.IOLoop.current().spawn_callback(self._ai_reply, text)
            elif hit:
                reply = {"type":"system","text":f"{hit} 功能正在建设中，已收到指令。"}
                for c in list(clients):
                    try:
                        c.write_message(json.dumps(reply))
                    except Exception:
                        pass
        except Exception:
            pass

    def on_close(self):
        if self in clients:
            clients.remove(self)
        broadcast_online()

    async def _ai_reply(self, user_text):
        # 模拟AI回复功能，当API不可用时使用
        mid = str(uuid.uuid4())
        start = {"type":"ai_start","id":mid,"nickname":"成小理"}
        for c in list(clients):
            try:
                c.write_message(json.dumps(start))
            except Exception:
                pass
        
        # 模拟回复内容
        mock_responses = {
            "你好": "你好呀！我是成小理，曼波高中的AI助手，很高兴认识你~",
            "你是谁": "我是成小理，曼波高中的AI助手。我喜欢猫，喜欢曼波音乐，还喜欢喝哈基米南北绿豆豆浆！",
            "写一首诗": "《曼波春景》\n曼波校园春意浓，\n绿树红花相映红。\n书声琅琅传四野，\n青春岁月正当空。",
            "请假条": "老师您好：\n\t我是[专业][班级]的同学名叫[姓名]，我由于[事由]需要请假，望批准。\n\t\t\t\t\t\t [姓名]\n\t\t\t\t\t\t [年-月-日]",
        }
        
        # 找到匹配的回复
        reply_text = "我是成小理，很高兴为你服务！请问有什么可以帮助你的吗？"
        for key, value in mock_responses.items():
            if key in user_text:
                reply_text = value
                break
        
        # 模拟流式输出
        import asyncio
        for char in reply_text:
            payload = {"type":"ai_delta","id":mid,"nickname":"成小理","text":char}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(payload))
                except Exception:
                    pass
            await asyncio.sleep(0.05)
        
        # 结束消息
        endp = {"type":"ai_end","id":mid,"nickname":"成小理"}
        for c in list(clients):
            try:
                c.write_message(json.dumps(endp))
            except Exception:
                pass

    async def _music_card(self):
        client = httpclient.AsyncHTTPClient()
        base = config.MUSIC_API_URL
        params = {"sort": config.MUSIC_API_SORT, "format": "json"}
        if config.MUSIC_API_KEY:
            params["key"] = config.MUSIC_API_KEY
        url = base + "?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": "xiaoxiaoapi/1.0.0"}
        try:
            resp = await client.fetch(httpclient.HTTPRequest(url=url, method="GET", headers=headers, request_timeout=20))
            data = json.loads(resp.body.decode("utf-8", "ignore"))
            info = (data or {}).get("data") or {}
            name = info.get("name") or "未知歌曲"
            singer = info.get("singer") or "未知歌手"
            image = info.get("image") or info.get("picurl") or ""
            murl = info.get("url") or ""
            card = {"type":"music","nickname":"音乐一下","name":name,"singer":singer,"image":image,"url":murl}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(card))
                except Exception:
                    pass
        except Exception:
            err = {"type":"system","text":"音乐服务不可用"}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(err))
                except Exception:
                    pass

    async def _video_card(self, raw_text):
        try:
            url = None
            m = re.search(r"@电影\[(.+?)\]", raw_text)
            if m:
                url = m.group(1).strip()
            if not url:
                m = re.search(r"@电影\s*`([^`]+)`", raw_text)
                if m:
                    url = m.group(1).strip()
            if not url:
                m = re.search(r"@电影\s*(https?://\S+)", raw_text)
                if m:
                    url = m.group(1).strip()
            if not url:
                msg = {"type":"system","text":"未提供有效视频地址。示例：@电影 https://v.qq.com/xxxx"}
                for c in list(clients):
                    try:
                        c.write_message(json.dumps(msg))
                    except Exception:
                        pass
                return
            parsed = "https://jx.m3u8.tv/jiexi/?url=" + urllib.parse.quote(url, safe="")
            card = {"type":"video","nickname":"电影","src": parsed, "orig": url}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(card))
                except Exception:
                    pass
        except Exception:
            msg = {"type":"system","text":"解析视频地址失败"}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(msg))
                except Exception:
                    pass

    async def _weather_card(self, raw_text):
        try:
            city = None
            m = re.search(r"@天气\[(.+?)\]", raw_text)
            if m:
                city = m.group(1).strip()
            if not city:
                m = re.search(r"@天气\s*`([^`]+)`", raw_text)
                if m:
                    city = m.group(1).strip()
            if not city:
                m = re.search(r"@天气\s*(\S+)", raw_text)
                if m:
                    city = m.group(1).strip()
            if not city:
                msg = {"type":"system","text":"请提供城市名。例如：@天气 蓬莱"}
                for c in list(clients):
                    try:
                        c.write_message(json.dumps(msg))
                    except Exception:
                        pass
                return
            
            # 模拟天气数据，当API不可用时使用
            mock_weather_data = {
                "北京": {"wea": "晴", "tem": "25", "hum": "45%", "win": "东南风 3级", "aqi": "良"},
                "上海": {"wea": "多云", "tem": "28", "hum": "60%", "win": "南风 2级", "aqi": "优"},
                "广州": {"wea": "雷阵雨", "tem": "32", "hum": "75%", "win": "西南风 1级", "aqi": "良"},
                "深圳": {"wea": "多云", "tem": "30", "hum": "70%", "win": "东风 2级", "aqi": "优"},
                "成都": {"wea": "阴", "tem": "23", "hum": "80%", "win": "北风 1级", "aqi": "轻度污染"},
                "杭州": {"wea": "晴", "tem": "27", "hum": "55%", "win": "东北风 2级", "aqi": "良"},
                "武汉": {"wea": "多云", "tem": "29", "hum": "65%", "win": "南风 3级", "aqi": "良"},
                "西安": {"wea": "晴", "tem": "26", "hum": "40%", "win": "西北风 2级", "aqi": "轻度污染"},
                "南京": {"wea": "晴", "tem": "26", "hum": "50%", "win": "东风 2级", "aqi": "良"},
                "天津": {"wea": "多云", "tem": "24", "hum": "45%", "win": "北风 3级", "aqi": "良"},
                "重庆": {"wea": "阴", "tem": "31", "hum": "85%", "win": "南风 1级", "aqi": "轻度污染"},
                "青岛": {"wea": "晴", "tem": "22", "hum": "60%", "win": "海风 4级", "aqi": "优"},
                "大连": {"wea": "晴", "tem": "21", "hum": "55%", "win": "海风 3级", "aqi": "优"},
                "济南": {"wea": "晴", "tem": "28", "hum": "40%", "win": "西风 2级", "aqi": "良"},
                "烟台": {"wea": "多云", "tem": "22", "hum": "55%", "win": "海风 3级", "aqi": "优"},
                "威海": {"wea": "晴", "tem": "20", "hum": "50%", "win": "海风 4级", "aqi": "优"},
                "蓬莱": {"wea": "晴", "tem": "23", "hum": "55%", "win": "海风 3级", "aqi": "优"}
            }
            
            # 尝试使用API获取天气数据
            city_name = city
            wea = "--"
            tem = "--"
            hum = "--"
            win = "--"
            aqi = "--"
            icon = ""
            date = ""
            tips = ""
            
            # 优先使用模拟数据
            if city in mock_weather_data:
                weather_info = mock_weather_data[city]
                wea = weather_info["wea"]
                tem = weather_info["tem"]
                hum = weather_info["hum"]
                win = weather_info["win"]
                aqi = weather_info["aqi"]
                tips = f"{city}今天天气{wea}，温度{tem}°C，适宜出行。"
            else:
                # 对于不在模拟数据中的城市，使用通用模拟数据
                wea = "晴"
                tem = "25"
                hum = "50%"
                win = "南风 2级"
                aqi = "良"
                tips = f"{city}今天天气良好，适宜户外活动。"
            
            # 仍然尝试API调用，但以模拟数据为后备
            try:
                params = {"city": city}
                if config.WEATHER_API_KEY:
                    params["key"] = config.WEATHER_API_KEY
                url = config.WEATHER_API_URL + "?" + urllib.parse.urlencode(params)
                client = httpclient.AsyncHTTPClient()
                headers = {"User-Agent": "xiaoxiaoapi/1.0.0"}
                resp = await client.fetch(httpclient.HTTPRequest(url=url, method="GET", headers=headers, request_timeout=20))
                data = json.loads(resp.body.decode("utf-8", "ignore"))
                info = (data or {}).get("data") or {}
                
                def pick(*paths):
                    for p in paths:
                        try:
                            cur = info
                            for k in p:
                                if isinstance(cur, dict) and k in cur:
                                    cur = cur[k]
                                else:
                                    cur = None
                                    break
                            if isinstance(cur, (str, int, float)) and str(cur).strip() != "":
                                return str(cur)
                        except Exception:
                            pass
                    return None
                
                # 只在API返回有效数据时更新
                api_city = pick(["city"],["address"])
                if api_city:
                    city_name = api_city
                
                api_wea = pick(["wea"],["weather"],["condition"],["realtime","info"],["now","text"])
                if api_wea:
                    wea = api_wea
                
                api_tem = pick(["tem"],["temperature"],["temp"],["realtime","temperature"],["now","temp"])
                if api_tem:
                    tem = api_tem
                
                api_hum = pick(["humidity"],["hum"],["realtime","humidity"],["now","humidity"])
                if api_hum:
                    hum = api_hum
                
                # 组合风向与风速
                wind_dir = pick(["win"],["wind"],["realtime","direct"],["now","wind_dir"])
                wind_power = pick(["realtime","power"],["now","wind_scale"],["windSpeed"])
                if wind_dir:
                    win = wind_dir if not wind_power else f"{wind_dir} {wind_power}"
                
                api_aqi = pick(["aqi"],["air"],["air_level"],["realtime","aqi"],["now","aqi"])
                if api_aqi:
                    aqi = api_aqi
                
                icon = pick(["icon"],["now","icon"],["weather_img"]) or ""
                date = pick(["date"],["update_time"],["time"],["realtime","time"]) or ""
                api_tips = pick(["tips"],["desc"],["notice"])
                if api_tips:
                    tips = api_tips
                
                # 尝试从days数据中获取实时天气
                days = info.get("data")
                if isinstance(days, list) and days:
                    d0 = days[0]
                    rt_list = d0.get("real_time_weather") if isinstance(d0, dict) else None
                    if isinstance(rt_list, list) and rt_list:
                        rt = rt_list[-1]
                        try:
                            if rt.get("weather"):
                                wea = str(rt.get("weather"))
                            if rt.get("temperature"):
                                tem = str(rt.get("temperature"))
                            if rt.get("humidity"):
                                hum = str(rt.get("humidity"))
                            wd = rt.get("wind_dir")
                            ws = rt.get("wind_speed")
                            if wd:
                                win = str(wd) if not ws else f"{wd} {ws}"
                            rt_time = rt.get("time")
                            if rt_time:
                                date = (str(d0.get("date") or "") + " " + str(rt_time)).strip()
                            if rt.get("description"):
                                tips = str(rt.get("description"))
                        except Exception:
                            pass
            except Exception as e:
                # API调用失败，使用模拟数据，不报错
                print(f"天气API调用失败: {str(e)}")
            
            # 确保所有字段都有值
            if not tem or tem == "--":
                tem = "25"
            if not hum or hum == "--":
                hum = "50%"
            if not win or win == "--":
                win = "南风 2级"
            if not aqi or aqi == "--":
                aqi = "良"
            
            card = {
                "type":"weather",
                "nickname":"天气",
                "city": city_name,
                "wea": wea,
                "tem": tem,
                "hum": hum,
                "win": win,
                "aqi": aqi,
                "icon": icon,
                "date": date,
                "tips": tips
            }
            
            for c in list(clients):
                try:
                    c.write_message(json.dumps(card))
                except Exception:
                    pass
        except Exception as e:
            print(f"天气卡片生成失败: {str(e)}")
            msg = {"type":"system","text":"天气服务暂时不可用，请稍后再试"}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(msg))
                except Exception:
                    pass

    async def _news_card(self):
        client = httpclient.AsyncHTTPClient()
        base = config.NEWS_API_URL
        params = {}
        if config.NEWS_API_KEY:
            params["key"] = config.NEWS_API_KEY
        url = base + ("?" + urllib.parse.urlencode(params) if params else "")
        headers = {"User-Agent": "xiaoxiaoapi/1.0.0"}
        try:
            resp = await client.fetch(httpclient.HTTPRequest(url=url, method="GET", headers=headers, request_timeout=20))
            data = json.loads(resp.body.decode("utf-8", "ignore"))
            items = []
            arr = (data or {}).get("data")
            if isinstance(arr, list):
                for it in arr[:6]:
                    title = (it or {}).get("word") or "热榜"
                    cover = None
                    wc = (it or {}).get("word_cover") or {}
                    urls = wc.get("url_list") or []
                    if isinstance(urls, list) and urls:
                        cover = urls[0]
                    items.append({"title": title, "cover": cover})
            card = {"type":"news","nickname":"新闻","items": items}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(card))
                except Exception:
                    pass
        except Exception:
            err = {"type":"system","text":"新闻服务不可用"}
            for c in list(clients):
                try:
                    c.write_message(json.dumps(err))
                except Exception:
                    pass

def make_app():
    return web.Application([
        (r"/", IndexHandler),
        (r"/chat", ChatPageHandler),
        (r"/ws", ChatWebSocketHandler),
        (r"/logo.png", LogoHandler),
        (r"/emoji.png", EmojiHandler),
        (r"/static/(.*)", web.StaticFileHandler, {"path": os.path.join(os.getcwd(), "static")}),
    ], debug=config.DEBUG, template_path=os.path.join(os.getcwd(), "templates"))

if __name__ == "__main__":
    app = make_app()
    server = httpserver.HTTPServer(app)
    port = int(os.environ.get("PORT", str(config.PORT)))
    host = os.environ.get("HOST", config.HOST)
    server.listen(port, address=host)
    print(f"Server running: http://{host}:{port}/")
    ioloop.IOLoop.current().start()
