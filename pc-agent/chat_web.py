#!/usr/bin/env python3
"""
小智AI 聊天网页服务器 (PC 端)

用法1 (独立运行):
  python chat_web.py --port 9000

用法2 (嵌入 mcp_pipe):
  from chat_web import start_server, add_message
  start_server(9000)
  add_message("user", "你好", "text")

手机/电脑浏览器打开:
  同一网络: http://<PC的IP>:9000
  公网访问: 用 ngrok 或 frp 隧道穿透
"""

import json
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

MAX_MESSAGES = 100
_messages = []
_msg_id = 0
_lock = threading.Lock()


def add_message(role: str, content: str, msg_type: str = "text"):
    global _msg_id
    with _lock:
        _msg_id += 1
        _messages.append({
            "id": _msg_id,
            "role": role,
            "content": content,
            "type": msg_type,
            "timestamp": int(time.time())
        })
        if len(_messages) > MAX_MESSAGES:
            _messages.pop(0)


def get_messages():
    with _lock:
        return list(_messages)


CHAT_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>小智AI 对话</title>
<style>
:root,[data-theme="dark"]{
  --bg:linear-gradient(160deg,#0f0c29 0%,#1a1040 50%,#0f0c29 100%);
  --side-bg:hsla(248,40%,6%,0.75);--chat-bg:hsla(248,40%,4%,0.4);
  --text:#e8e8ed;--text2:hsla(248,20%,75%,0.7);--text3:hsla(248,10%,55%,0.5);
  --accent:#a78bfa;--border:hsla(255,15%,50%,0.08);--dot:#22c55e;
  --user-bg:linear-gradient(135deg,#7c3aed,#8b5cf6);--ai-bg:hsla(248,30%,25%,0.5);
  --card-bg:hsla(255,30%,30%,0.12)
}
[data-theme="light"]{
  --bg:linear-gradient(160deg,#fafafa 0%,#f5f3ff 50%,#fafafa 100%);
  --side-bg:hsla(0,0%,100%,0.78);--chat-bg:hsla(0,0%,98%,0.5);
  --text:#1a1a2e;--text2:hsla(248,10%,40%,0.65);--text3:hsla(248,10%,60%,0.5);
  --accent:#6d28d9;--border:hsla(248,15%,60%,0.08);--dot:#16a34a;
  --user-bg:linear-gradient(135deg,#7c3aed,#8b5cf6);--ai-bg:hsla(0,0%,96%,0.85);
  --card-bg:hsla(248,20%,60%,0.06)
}
*{margin:0;padding:0;box-sizing:border-box}
html,body{height:100%;overflow:hidden;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;color:var(--text)}
body{background:var(--bg);background-attachment:fixed;transition:background .8s}
#app{display:flex;height:100%}
.sidebar{width:260px;flex-shrink:0;display:flex;flex-direction:column;gap:4px;backdrop-filter:blur(24px);-webkit-backdrop-filter:blur(24px);background:var(--side-bg);border-right:1px solid var(--border);padding:0 0 12px;overflow-y:auto}
.sidebar .profile{display:flex;align-items:center;gap:12px;padding:22px 18px 16px;border-bottom:1px solid var(--border)}
.sidebar .av{width:44px;height:44px;border-radius:14px;background:linear-gradient(135deg,#7c3aed,#ec4899);display:flex;align-items:center;justify-content:center;font-size:22px}
.sidebar .name{font-size:16px;font-weight:650}.sidebar .ip{font-size:11px;color:var(--text2);margin-top:2px}
.sidebar .sec{padding:12px 18px;border-radius:12px;margin:2px 10px;background:var(--card-bg);transition:background .3s}
.sidebar .sec-label{font-size:9px;text-transform:uppercase;letter-spacing:.7px;color:var(--text3);margin-bottom:8px;font-weight:600}
.theme-row{display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:10px;cursor:pointer;transition:all .2s;background:var(--card-bg)}
.theme-row:hover{opacity:.8}
.theme-row .toggle{margin-left:auto;width:40px;height:22px;border-radius:11px;background:var(--card-bg);position:relative;transition:background .3s}
.theme-row .toggle::after{content:'';position:absolute;top:2px;left:2px;width:18px;height:18px;border-radius:50%;background:var(--accent);transition:transform .3s cubic-bezier(.34,1.56,.64,1)}
[data-theme="light"] .theme-row .toggle::after{transform:translateX(18px)}
.sidebar .hint{margin-top:auto;padding:16px 18px;font-size:10px;color:var(--text3);text-align:center}
.main{flex:1;display:flex;flex-direction:column;min-width:0;backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);background:var(--chat-bg);transition:background .5s}
.msgs{flex:1;overflow-y:auto;padding:20px 24px;display:flex;flex-direction:column;gap:12px;-webkit-overflow-scrolling:touch;scrollbar-width:thin;scrollbar-color:var(--border) transparent}
.msgs::-webkit-scrollbar{width:4px}.msgs::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px}
.msg{display:flex;gap:10px;max-width:78%;animation:in .35s cubic-bezier(.16,1,.3,1)}
.msg.user{align-self:flex-end;flex-direction:row-reverse}
.msg.ai{align-self:flex-start}
.ma{width:30px;height:30px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:11px;flex-shrink:0;font-weight:700}
.msg.user .ma{background:linear-gradient(135deg,#7c3aed,#a855f7);color:#fff}
.msg.ai .ma{background:var(--ai-bg);border:1px solid var(--border);color:var(--accent)}
.mb{padding:10px 14px;border-radius:14px;line-height:1.55;font-size:14px;word-break:break-word;white-space:pre-wrap}
.msg.user .mb{background:var(--user-bg);color:#fff;border-bottom-right-radius:6px}
.msg.ai .mb{background:var(--ai-bg);border:1px solid var(--border);border-bottom-left-radius:6px}
.mt{font-size:10px;color:var(--text3);padding:2px 8px 0}.msg.user .mt{text-align:right}
@keyframes in{from{opacity:0;transform:translateY(12px) scale(.97)}to{opacity:1;transform:translateY(0) scale(1)}}
.empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;color:var(--text2);gap:14px}
.empty-ring{width:80px;height:80px;border-radius:50%;border:2px solid var(--border);display:flex;align-items:center;justify-content:center;font-size:36px;animation:float 4s ease-in-out infinite}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
.empty h3{font-size:17px;font-weight:600}.empty p{font-size:12px;text-align:center;line-height:1.5;color:var(--text2);max-width:260px}
.foot{font-size:10px;color:var(--text3);text-align:center;padding:8px;flex-shrink:0}
@media(max-width:767px){.sidebar{display:none}}
</style>
</head>
<body>
<div id="app">
  <aside class="sidebar">
    <div class="profile"><div class="av">智</div><div><div class="name">小智AI</div><div class="ip" id="ipInfo">PC 端</div></div></div>
    <div class="sec"><div class="sec-label">外观</div>
      <div class="theme-row" id="themeBtn"><span>🌙</span><span>深色模式</span><span class="toggle"></span></div>
    </div>
    <div class="hint" id="msgHint">PC 端网页 · 实时同步</div>
  </aside>
  <main class="main">
    <div class="msgs" id="msgs"></div>
    <div class="empty" id="empty"><div class="empty-ring">💻</div><h3>小智AI PC 端</h3><p>对话消息将实时显示在这里</p></div>
    <div class="foot">消息实时同步</div>
  </main>
</div>
<script>
(function(){
  var lastId=0,theme='dark';
  var msgsEl=document.getElementById('msgs'),emptyEl=document.getElementById('empty');

  function applyTheme(t){
    theme=t;document.documentElement.setAttribute('data-theme',t);
    document.getElementById('themeBtn').children[0].textContent=t==='dark'?'🌙':'☀️';
    document.getElementById('themeBtn').children[1].textContent=t==='dark'?'深色模式':'浅色模式';
    localStorage.setItem('xzt',t);
  }
  document.getElementById('themeBtn').onclick=function(){applyTheme(theme==='dark'?'light':'dark')};

  function fmt(ts){
    var d=new Date(ts*1000);
    return [d.getHours(),d.getMinutes()].map(function(x){return String(x).padStart(2,'0')}).join(':');
  }
  function esc(s){var d=document.createElement('div');d.textContent=s;return d.innerHTML}

  function add(m){
    if(document.querySelector('.msg[data-id="'+m.id+'"]')) return;
    var d=document.createElement('div'),isU=m.role==='user';
    d.className='msg '+(isU?'user':'ai');d.setAttribute('data-id',m.id);
    d.innerHTML='<div class="ma">'+(isU?'我':'智')+'</div><div><div class="mb">'+esc(m.content)+'</div><div class="mt">'+fmt(m.timestamp)+'</div></div>';
    msgsEl.appendChild(d);msgsEl.scrollTop=msgsEl.scrollHeight;
  }

  function poll(){
    fetch('/api/messages').then(function(r){return r.ok?r.json():null}).then(function(d){
      if(!d||!d.messages) return;
      d.messages.forEach(function(m){if(m.id>lastId){lastId=m.id;add(m)}});
      if(d.messages.length){emptyEl.style.display='none';}
    })['catch'](function(){})['finally'](function(){setTimeout(poll,1000)});
  }

  applyTheme(localStorage.getItem('xzt')||'dark');
  document.getElementById('ipInfo').textContent='PC: '+window.location.hostname;
  poll();
})();
</script>
</body>
</html>"""


class ChatHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        p = urlparse(self.path).path
        if p == "/api/messages":
            self._json(get_messages_json())
        elif p == "/health":
            self._json('{"status":"ok","messages":' + str(len(_messages)) + '}')
        else:
            self._html(CHAT_HTML)

    def do_POST(self):
        p = urlparse(self.path).path
        if p == "/api/add":
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length))
                add_message(data.get("role", "system"), data.get("content", ""), data.get("type", "text"))
                self._json('{"ok":true}')
            except Exception as e:
                self.send_response(400)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def _json(self, s):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(s.encode() if isinstance(s, str) else s)

    def _html(self, s):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        self.wfile.write(s.encode())


def start_server(port=9000):
    """在后台线程启动 HTTP 服务器"""
    server = HTTPServer(("0.0.0.0", port), ChatHandler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server


def get_messages_json():
    return json.dumps({"messages": get_messages()}, ensure_ascii=False)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()

    print(f"小智AI 聊天网页启动")
    print(f"  本地: http://localhost:{args.port}")
    print(f"  其他设备连同一WiFi后访问: http://<你的IP>:{args.port}")
    print(f"  公网: 用 ngrok http {args.port} 穿透")
    print(f"  按 Ctrl+C 停止")
    print()

    server = HTTPServer(("0.0.0.0", args.port), ChatHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("已停止")
        server.shutdown()
