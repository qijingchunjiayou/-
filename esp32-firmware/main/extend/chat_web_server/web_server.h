#pragma once

// 启动聊天网页服务器 (端口 9000)
void start_web_server(void);

// 停止服务器
void stop_web_server(void);

// 转发对话消息到网页前端
void forward_chat_message(const char *role, const char *content, const char *type);

// 获取本机IP地址
const char* get_local_ip(void);
