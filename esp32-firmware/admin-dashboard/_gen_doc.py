# -*- coding: utf-8 -*-
"""生成《ESP32 AI语音助手数据库设计》Word文档"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

doc = Document()
# 正文默认样式：宋体小四
st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
st.font.size = Pt(12)

def _cnfont(run, font='宋体', size=12, bold=False, color=None):
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color: run.font.color.rgb = RGBColor(*color)

def title(text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _cnfont(p.add_run(text), '黑体', 22, True)

def h1(text):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10)
    _cnfont(p.add_run(text), '黑体', 16, True, (0x1F,0x49,0x7D))

def h2(text):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(6)
    _cnfont(p.add_run(text), '黑体', 13, True, (0x2E,0x74,0xB5))

def para(text, size=12):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.5
    _cnfont(p.add_run(text), '宋体', size)
    return p

def code(text):
    for line in text.split('\n'):
        p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else ' ')
        r.font.name = 'Consolas'; r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x1a,0x1a,0x1a)

def add_table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Light Grid Accent 1'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.paragraphs[0].clear()
        _cnfont(c.paragraphs[0].add_run(h), '黑体', 10, True)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].paragraphs[0].clear()
            _cnfont(cells[i].paragraphs[0].add_run(str(v)), '宋体', 9)
    doc.add_paragraph()
    return t

# ==================== 封面 ====================
doc.add_paragraph('\n\n')
title('基于ESP32的AI语音助手')
title('设备管理与对话记录系统')
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
_cnfont(p.add_run('—— 数据库设计文档 ——'), '黑体', 16, True, (0x59,0x59,0x59))
doc.add_paragraph('\n')
for line in ['数据库：MySQL 8.0', '字符集：utf8mb4', '存储引擎：InnoDB', '设计日期：2026年7月']:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _cnfont(p.add_run(line), '宋体', 13)
doc.add_page_break()

# ==================== 第一部分 需求分析 ====================
h1('第一部分  需求分析')
h2('1.1 核心业务')
para('系统本质是"用户—设备—AI智能体—对话"四方协同的物联网+AI平台。ESP32作为边缘采集端，'
     '服务器承担语音识别(STT)、大语言模型(LLM)、语音合成(TTS)、设备管理与数据持久化的全部职责。')
h2('1.2 核心实体')
para('用户(User)、设备(Device)、智能体(Agent)、会话(Session)、消息(Message)、'
     '固件(Firmware)、OTA升级记录、MCP工具及调用记录、设备状态日志、设备激活记录。')
h2('1.3 主要业务流程')
para('注册登录 → 设备激活 → 绑定设备 → 配置智能体并设默认 → 发起语音对话 → 创建会话 → '
     '逐条落库消息(STT/LLM/TTS) → 可选触发MCP工具 → 记录调用结果 → 会话结束。'
     '运维侧：设备周期上报状态；固件发布 → 设备OTA升级 → 记录升级过程。')
h2('1.4 数据库设计边界')
para('纳入MySQL：结构化业务数据、关系数据、需事务一致性与复杂统计的数据。'
     '排除项：原始/TTS音频交对象存储(仅存URL)；实时在线状态、验证码、会话缓存交Redis；'
     '海量状态日志用分区表并定期归档。')

# ==================== 第二部分 ER关系 ====================
doc.add_page_break()
h1('第二部分  ER关系设计')
para('系统实体间关系类型如下表：')
add_table(['关系', '类型', '实现方式'], [
    ['用户 ↔ 设备', '多对多', '通过 user_devices 中间表'],
    ['设备 ↔ 智能体', '多对多', 'device_agents 中间表，is_default 控制默认'],
    ['用户 → 智能体', '一对多', 'agents.user_id'],
    ['会话 → 消息', '一对多', 'chat_messages.session_id'],
    ['固件 → 升级记录', '一对多', 'ota_records.target_firmware_id'],
    ['设备 → 各类日志', '一对多', '各日志表 device_id'],
])
para('说明：核心多对多关系(用户-设备、设备-智能体)均通过独立中间表实现，'
     '既满足业务扩展(角色、默认标记)，又符合数据库规范化要求。')

# ==================== 第三部分 数据表清单 ====================
doc.add_page_break()
h1('第三部分  数据表清单')
add_table(['表名', '中文名称', '主要作用', '主要关系'], [
    ['users', '用户表', '账号与认证主体', '被多表引用'],
    ['devices', '设备表', 'ESP32设备档案', '被多表引用'],
    ['user_devices', '用户设备绑定表', '用户与设备多对多', 'users+devices'],
    ['agents', 'AI智能体表', 'AI人格配置', '属于users'],
    ['device_agents', '设备智能体配置表', '设备可用智能体及默认', 'devices+agents'],
    ['chat_sessions', '聊天会话表', '一次完整对话', '属于user/device/agent'],
    ['chat_messages', '聊天消息表', '会话内逐条消息', '属于chat_sessions'],
    ['firmware_versions', '固件版本表', 'OTA固件仓库', '被ota_records引用'],
    ['ota_records', 'OTA升级记录表', '设备升级过程', 'devices+firmware'],
    ['device_status_logs', '设备状态日志表', '设备周期状态上报', '属于devices'],
    ['mcp_tools', 'MCP工具表', '可调用工具定义', '被mcp_call_logs引用'],
    ['mcp_call_logs', 'MCP调用记录表', '工具调用日志', '关联多表'],
    ['device_activation_records', '设备激活记录表', '激活码与激活过程', '属于devices'],
])

# ==================== 第四部分 数据字典 ====================
doc.add_page_break()
h1('第四部分  数据字典')
para('注：created_at/updated_at 为所有业务表通用审计字段；deleted_at 仅软删除表含有。以下重点列出业务字段。')
DH = ['字段', '类型', '空', '默认', '说明']

def dict_table(name_cn, name_en, rows):
    h2(f'{name_cn}  {name_en}')
    add_table(DH, rows)

dict_table('4.1 用户表', 'users', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['username','VARCHAR(50)','否','-','登录名，唯一'],
    ['password_hash','VARCHAR(255)','否','-','密码哈希，禁明文'],
    ['nickname','VARCHAR(50)','是','NULL','昵称'],
    ['email','VARCHAR(100)','是','NULL','邮箱，唯一'],
    ['status','TINYINT','否','1','0=禁用 1=正常 2=未激活'],
    ['last_login_at','DATETIME','是','NULL','最后登录时间'],
])
dict_table('4.2 设备表', 'devices', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['device_uuid','CHAR(36)','否','-','设备唯一UUID，唯一'],
    ['mac_address','VARCHAR(17)','否','-','MAC地址，唯一'],
    ['serial_no','VARCHAR(64)','是','NULL','序列号，唯一'],
    ['device_name','VARCHAR(64)','是','NULL','设备名称'],
    ['board_type','VARCHAR(64)','是','NULL','开发板型号'],
    ['chip_model','VARCHAR(32)','是','NULL','芯片型号'],
    ['firmware_version','VARCHAR(32)','是','NULL','当前固件版本'],
    ['protocol','VARCHAR(16)','否','websocket','通信协议:websocket/mqtt'],
    ['activation_status','TINYINT','否','0','0=未激活 1=已激活'],
    ['online_status','TINYINT','否','0','0=离线 1=在线'],
    ['last_online_at','DATETIME','是','NULL','最后在线时间'],
])
dict_table('4.3 用户设备绑定表', 'user_devices', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['user_id','BIGINT UNSIGNED','否','-','→users.id'],
    ['device_id','BIGINT UNSIGNED','否','-','→devices.id'],
    ['role','TINYINT','否','3','1=owner 2=admin 3=member'],
])
dict_table('4.4 AI智能体表', 'agents', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['user_id','BIGINT UNSIGNED','否','-','→users.id 创建者'],
    ['name','VARCHAR(64)','否','-','智能体名称'],
    ['llm_model','VARCHAR(64)','否','-','大模型名称'],
    ['system_prompt','TEXT','是','NULL','系统提示词'],
    ['tts_voice','VARCHAR(64)','是','NULL','TTS音色'],
    ['wake_word','VARCHAR(32)','是','NULL','唤醒词'],
    ['temperature','DECIMAL(3,2)','否','0.70','温度参数'],
    ['is_enabled','TINYINT','否','1','0=禁用 1=启用'],
])

dict_table('4.5 设备智能体配置表', 'device_agents', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['device_id','BIGINT UNSIGNED','否','-','→devices.id'],
    ['agent_id','BIGINT UNSIGNED','否','-','→agents.id'],
    ['is_default','TINYINT','否','0','0=否 1=默认'],
    ['default_flag','TINYINT(生成列)','是','-','is_default=1时为1否则NULL，用于唯一约束'],
])
dict_table('4.6 聊天会话表', 'chat_sessions', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['session_uuid','CHAR(36)','否','-','会话UUID，唯一'],
    ['user_id','BIGINT UNSIGNED','否','-','→users.id'],
    ['device_id','BIGINT UNSIGNED','否','-','→devices.id'],
    ['agent_id','BIGINT UNSIGNED','是','NULL','→agents.id'],
    ['title','VARCHAR(128)','是','NULL','会话标题'],
    ['status','TINYINT','否','1','1=进行中 2=已结束 3=异常中断'],
    ['message_count','INT UNSIGNED','否','0','消息数量冗余计数'],
    ['started_at','DATETIME','否','当前','开始时间'],
    ['ended_at','DATETIME','是','NULL','结束时间'],
])
dict_table('4.7 聊天消息表', 'chat_messages', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['session_id','BIGINT UNSIGNED','否','-','→chat_sessions.id'],
    ['role','VARCHAR(16)','否','-','user/assistant/system/tool'],
    ['msg_type','VARCHAR(16)','否','text','stt/llm/tts/text/mcp/alert'],
    ['content','TEXT','是','NULL','文本内容'],
    ['audio_url','VARCHAR(512)','是','NULL','对象存储音频地址'],
    ['emotion','VARCHAR(32)','是','NULL','AI情绪'],
    ['seq','INT UNSIGNED','否','-','会话内消息顺序'],
    ['status','TINYINT','否','1','0=失败 1=成功 2=处理中'],
    ['token_count','INT UNSIGNED','是','0','Token数量'],
])
dict_table('4.8 固件版本表', 'firmware_versions', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['name','VARCHAR(64)','否','-','固件名称'],
    ['version','VARCHAR(32)','否','-','版本号'],
    ['board_type','VARCHAR(64)','否','-','适用开发板'],
    ['download_url','VARCHAR(512)','否','-','对象存储下载地址'],
    ['file_size','BIGINT UNSIGNED','是','0','文件字节数'],
    ['sha256','CHAR(64)','否','-','SHA256校验值'],
    ['force_update','TINYINT','否','0','0=否 1=强制升级'],
    ['release_status','TINYINT','否','0','0=草稿 1=已发布 2=已下线'],
    ['released_at','DATETIME','是','NULL','发布时间'],
])

dict_table('4.9 OTA升级记录表', 'ota_records', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['device_id','BIGINT UNSIGNED','否','-','→devices.id'],
    ['from_version','VARCHAR(32)','是','NULL','原固件版本'],
    ['target_firmware_id','BIGINT UNSIGNED','否','-','→firmware_versions.id'],
    ['status','TINYINT','否','0','0=待升级 1=升级中 2=成功 3=失败'],
    ['progress','TINYINT UNSIGNED','否','0','进度百分比0~100'],
    ['fail_reason','VARCHAR(255)','是','NULL','失败原因'],
    ['started_at','DATETIME','是','NULL','开始时间'],
    ['finished_at','DATETIME','是','NULL','完成时间'],
])
dict_table('4.10 设备状态日志表', 'device_status_logs', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['device_id','BIGINT UNSIGNED','否','-','设备ID'],
    ['online_status','TINYINT','否','0','0=离线 1=在线'],
    ['run_status','TINYINT','是','NULL','0=空闲 1=对话中 2=升级中 3=异常'],
    ['free_heap','INT UNSIGNED','是','NULL','剩余内存(字节)'],
    ['battery','TINYINT UNSIGNED','是','NULL','电量百分比0~100'],
    ['network_type','VARCHAR(16)','是','NULL','wifi/4g/eth'],
    ['signal_strength','SMALLINT','是','NULL','信号强度dBm'],
    ['ip_address','VARCHAR(45)','是','NULL','IP(兼容IPv6)'],
    ['error_code','VARCHAR(32)','是','NULL','错误代码'],
    ['reported_at','DATETIME','否','当前','上报时间'],
])
dict_table('4.11 MCP工具表', 'mcp_tools', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['tool_code','VARCHAR(64)','否','-','工具编码，唯一'],
    ['name','VARCHAR(64)','否','-','工具名称'],
    ['description','VARCHAR(255)','是','NULL','工具描述'],
    ['param_schema','JSON','是','NULL','参数定义(JSON Schema)'],
    ['tool_type','VARCHAR(32)','否','-','volume/light/motor/gpio/home'],
    ['is_enabled','TINYINT','否','1','0=禁用 1=启用'],
])
dict_table('4.12 MCP调用记录表', 'mcp_call_logs', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['tool_id','BIGINT UNSIGNED','否','-','→mcp_tools.id'],
    ['device_id','BIGINT UNSIGNED','是','NULL','→devices.id'],
    ['user_id','BIGINT UNSIGNED','是','NULL','→users.id'],
    ['session_id','BIGINT UNSIGNED','是','NULL','→chat_sessions.id'],
    ['message_id','BIGINT UNSIGNED','是','NULL','→chat_messages.id'],
    ['request_params','JSON','是','NULL','请求参数'],
    ['response_result','JSON','是','NULL','返回结果'],
    ['status','TINYINT','否','0','0=失败 1=成功 2=超时'],
    ['duration_ms','INT UNSIGNED','是','NULL','执行耗时(毫秒)'],
    ['called_at','DATETIME','否','当前','调用时间'],
])
dict_table('4.13 设备激活记录表', 'device_activation_records', [
    ['id','BIGINT UNSIGNED','否','自增','主键'],
    ['device_id','BIGINT UNSIGNED','否','-','→devices.id'],
    ['activation_code_hash','VARCHAR(255)','否','-','激活码哈希，禁明文'],
    ['status','TINYINT','否','0','0=待激活 1=已激活 2=已过期 3=失败'],
    ['applied_at','DATETIME','否','当前','申请时间'],
    ['activated_at','DATETIME','是','NULL','激活时间'],
    ['expired_at','DATETIME','是','NULL','过期时间'],
    ['fail_reason','VARCHAR(255)','是','NULL','失败原因'],
])

# ==================== 第五部分 完整建表SQL ====================
doc.add_page_break()
h1('第五部分  完整建表SQL')
para('以下SQL按外键依赖顺序排列，可在MySQL 8.0直接执行。')

code('''SET NAMES utf8mb4;

-- 1. 用户表
CREATE TABLE users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  username VARCHAR(50) NOT NULL COMMENT '登录用户名',
  password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希,禁明文',
  nickname VARCHAR(50) DEFAULT NULL COMMENT '昵称',
  email VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
  status TINYINT NOT NULL DEFAULT 1 COMMENT '0=禁用,1=正常,2=未激活',
  last_login_at DATETIME DEFAULT NULL COMMENT '最后登录时间',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at DATETIME DEFAULT NULL COMMENT '软删除',
  PRIMARY KEY (id),
  UNIQUE KEY uk_username (username),
  UNIQUE KEY uk_email (email),
  KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 2. 设备表
CREATE TABLE devices (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  device_uuid CHAR(36) NOT NULL COMMENT '设备唯一UUID',
  mac_address VARCHAR(17) NOT NULL COMMENT 'MAC地址',
  serial_no VARCHAR(64) DEFAULT NULL COMMENT '序列号',
  device_name VARCHAR(64) DEFAULT NULL COMMENT '设备名称',
  board_type VARCHAR(64) DEFAULT NULL COMMENT '开发板型号',
  chip_model VARCHAR(32) DEFAULT NULL COMMENT '芯片型号',
  firmware_version VARCHAR(32) DEFAULT NULL COMMENT '当前固件版本',
  language VARCHAR(16) NOT NULL DEFAULT 'zh-CN' COMMENT '语言',
  protocol VARCHAR(16) NOT NULL DEFAULT 'websocket' COMMENT '协议',
  activation_status TINYINT NOT NULL DEFAULT 0 COMMENT '0=未激活,1=已激活',
  online_status TINYINT NOT NULL DEFAULT 0 COMMENT '0=离线,1=在线',
  last_online_at DATETIME DEFAULT NULL COMMENT '最后在线时间',
  activated_at DATETIME DEFAULT NULL COMMENT '激活时间',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at DATETIME DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_device_uuid (device_uuid),
  UNIQUE KEY uk_mac_address (mac_address),
  UNIQUE KEY uk_serial_no (serial_no),
  KEY idx_online_last (online_status, last_online_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ESP32设备表';''')

code('''-- 3. 用户设备绑定表
CREATE TABLE user_devices (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL COMMENT '用户ID',
  device_id BIGINT UNSIGNED NOT NULL COMMENT '设备ID',
  role TINYINT NOT NULL DEFAULT 3 COMMENT '1=owner,2=admin,3=member',
  remark VARCHAR(100) DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_device (user_id, device_id) COMMENT '防止重复绑定',
  KEY idx_device_id (device_id),
  CONSTRAINT fk_ud_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ud_device FOREIGN KEY (device_id) REFERENCES devices (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户设备绑定表';

-- 4. AI智能体表
CREATE TABLE agents (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL COMMENT '创建者',
  name VARCHAR(64) NOT NULL COMMENT '智能体名称',
  llm_model VARCHAR(64) NOT NULL COMMENT '大模型名称',
  system_prompt TEXT DEFAULT NULL COMMENT '系统提示词',
  tts_voice VARCHAR(64) DEFAULT NULL COMMENT 'TTS音色',
  language VARCHAR(16) NOT NULL DEFAULT 'zh-CN',
  wake_word VARCHAR(32) DEFAULT NULL COMMENT '唤醒词',
  temperature DECIMAL(3,2) NOT NULL DEFAULT 0.70 COMMENT '温度参数',
  is_enabled TINYINT NOT NULL DEFAULT 1 COMMENT '0=禁用,1=启用',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at DATETIME DEFAULT NULL,
  PRIMARY KEY (id),
  KEY idx_user_id (user_id),
  CONSTRAINT fk_agent_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='AI智能体配置表';

-- 5. 设备智能体配置表(生成列保证唯一默认)
CREATE TABLE device_agents (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  agent_id BIGINT UNSIGNED NOT NULL,
  is_default TINYINT NOT NULL DEFAULT 0 COMMENT '0=否,1=默认',
  default_flag TINYINT GENERATED ALWAYS AS (IF(is_default=1,1,NULL)) STORED,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_device_agent (device_id, agent_id),
  UNIQUE KEY uk_device_default (device_id, default_flag) COMMENT '每设备仅一默认',
  KEY idx_agent_id (agent_id),
  CONSTRAINT fk_da_device FOREIGN KEY (device_id) REFERENCES devices (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_da_agent FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='设备智能体配置表';''')

code('''-- 6. 聊天会话表
CREATE TABLE chat_sessions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  session_uuid CHAR(36) NOT NULL COMMENT '会话UUID',
  user_id BIGINT UNSIGNED NOT NULL,
  device_id BIGINT UNSIGNED NOT NULL,
  agent_id BIGINT UNSIGNED DEFAULT NULL,
  title VARCHAR(128) DEFAULT NULL COMMENT '会话标题',
  status TINYINT NOT NULL DEFAULT 1 COMMENT '1=进行中,2=已结束,3=异常中断',
  message_count INT UNSIGNED NOT NULL DEFAULT 0 COMMENT '消息数量',
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ended_at DATETIME DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at DATETIME DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_session_uuid (session_uuid),
  KEY idx_user_started (user_id, started_at),
  KEY idx_device_started (device_id, started_at),
  CONSTRAINT fk_cs_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_cs_device FOREIGN KEY (device_id) REFERENCES devices (id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_cs_agent FOREIGN KEY (agent_id) REFERENCES agents (id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天会话表';

-- 7. 聊天消息表
CREATE TABLE chat_messages (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  session_id BIGINT UNSIGNED NOT NULL,
  role VARCHAR(16) NOT NULL COMMENT 'user/assistant/system/tool',
  msg_type VARCHAR(16) NOT NULL DEFAULT 'text' COMMENT 'stt/llm/tts/text/mcp/alert',
  content TEXT DEFAULT NULL,
  audio_url VARCHAR(512) DEFAULT NULL COMMENT '对象存储音频地址',
  emotion VARCHAR(32) DEFAULT NULL COMMENT 'AI情绪',
  seq INT UNSIGNED NOT NULL COMMENT '会话内顺序',
  status TINYINT NOT NULL DEFAULT 1 COMMENT '0=失败,1=成功,2=处理中',
  token_count INT UNSIGNED DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_session_seq (session_id, seq) COMMENT '保证消息顺序',
  CONSTRAINT fk_cm_session FOREIGN KEY (session_id) REFERENCES chat_sessions (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';

-- 8. 固件版本表
CREATE TABLE firmware_versions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(64) NOT NULL,
  version VARCHAR(32) NOT NULL,
  board_type VARCHAR(64) NOT NULL,
  chip_model VARCHAR(32) DEFAULT NULL,
  download_url VARCHAR(512) NOT NULL COMMENT '对象存储地址',
  file_size BIGINT UNSIGNED DEFAULT 0,
  sha256 CHAR(64) NOT NULL COMMENT 'SHA256校验',
  force_update TINYINT NOT NULL DEFAULT 0 COMMENT '0=否,1=强制',
  release_status TINYINT NOT NULL DEFAULT 0 COMMENT '0=草稿,1=已发布,2=已下线',
  released_at DATETIME DEFAULT NULL,
  release_notes TEXT DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_board_version (board_type, version),
  KEY idx_board_status (board_type, release_status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='OTA固件版本表';''')

#___MARK___

import os
out = os.path.join(os.path.expanduser('~'), 'Desktop', 'ESP32-AI语音助手-数据库设计文档.docx')
doc.save(out)
print('已保存:', out)
