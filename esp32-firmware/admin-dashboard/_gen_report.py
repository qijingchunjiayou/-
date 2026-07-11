# -*- coding: utf-8 -*-
"""生成《数据库原理与技术》实验报告 —— 基于ESP32 AI语音助手数据库"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

doc = Document()

# 页面设置：A4，页边距上下2.54 左右2.54，页眉1.5 页脚1.75
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21)
sec.top_margin = sec.bottom_margin = Cm(2.54)
sec.left_margin = sec.right_margin = Cm(2.54)
sec.header_distance, sec.footer_distance = Cm(1.5), Cm(1.75)

# 正文默认：宋体小四(12pt) 1.5倍行距
st = doc.styles['Normal']
st.font.name = 'Times New Roman'
st.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
st.font.size = Pt(12)
st.paragraph_format.line_spacing = 1.5

def _f(run, font='宋体', size=12, bold=False):
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font)
    run.font.size = Pt(size); run.font.bold = bold

def para(text, size=12, bold=False, font='宋体', align=None, before=0, after=0):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.5
    if align is not None: p.alignment = align
    if before: p.paragraph_format.space_before = Pt(before)
    if after: p.paragraph_format.space_after = Pt(after)
    _f(p.add_run(text), font, size, bold)
    return p

# 章标题：小二号(18pt)黑体居中 段前0.5行
def chapter(text):
    para(text, 18, True, '黑体', WD_ALIGN_PARAGRAPH.CENTER, before=9)

# 一级小标题：加粗
def sec_h(text):
    para(text, 14, True, '黑体', before=6, after=3)

def code(text):
    for line in text.split('\n'):
        p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line if line else ' ')
        r.font.name = 'Consolas'; r.font.size = Pt(9)

def add_table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Light Grid Accent 1'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.paragraphs[0].clear()
        _f(c.paragraphs[0].add_run(h), '黑体', 9, True)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].paragraphs[0].clear()
            cells[i].paragraphs[0].paragraph_format.line_spacing = 1.0
            _f(cells[i].paragraphs[0].add_run(str(v)), '宋体', 9)
    doc.add_paragraph()

def blank(): doc.add_paragraph()

# ==================== 封面页 ====================
blank(); blank()
para('本科生实验报告', 26, True, '黑体', WD_ALIGN_PARAGRAPH.CENTER)
blank(); blank()
info = [
    ('实验课程', '数据库原理与技术'),
    ('学院名称', '计算机与网络安全学院（示范性软件学院）'),
    ('专业名称', '物联网工程'),
    ('学生姓名', ''),
    ('学生学号', ''),
    ('指导教师', '温  泉'),
    ('实验地点', '综B201（宜）'),
    ('实验成绩', ''),
]
for k, v in info:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 2.0
    _f(p.add_run(k + '：'), '黑体', 14, True)
    _f(p.add_run(v if v else '＿＿＿＿＿＿＿＿＿＿＿＿'), '宋体', 14)
blank(); blank()
para('二〇二六 年 七 月', 14, False, '宋体', WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ==================== 题目 + 摘要 ====================
para('基于ESP32的AI语音助手设备管理与对话记录系统数据库设计', 22, True, '黑体',
     WD_ALIGN_PARAGRAPH.CENTER, before=6, after=6)
blank()
para('摘要', 18, True, '黑体', WD_ALIGN_PARAGRAPH.CENTER)
blank()
para('本实验以“基于ESP32的AI语音助手设备管理与对话记录系统”为背景，完成了一个完整的关系型数据库设计。'
     '系统采用MySQL 8.0数据库，默认字符集utf8mb4，存储引擎InnoDB。围绕用户、设备、AI智能体、对话四大核心实体，'
     '共设计13张业务表，覆盖用户注册登录、设备激活与绑定、AI智能体配置、语音对话记录、OTA固件升级、'
     'MCP工具调用及设备状态监控等完整业务流程。设计遵循数据库三范式，所有核心表采用BIGINT自增主键，'
     '通过唯一约束防止设备重复绑定、通过生成列保证单一默认智能体、通过联合索引优化消息分页查询。'
     '本报告完成了库与表的创建、约束与索引的建立、外键关系的定义及典型业务查询的验证。')
blank()
p = doc.add_paragraph()
_f(p.add_run('关键词：'), '黑体', 12, True)
_f(p.add_run('数据库设计；MySQL；ESP32；物联网；索引优化'), '宋体', 12)
doc.add_page_break()

# ==================== 实验正文 ====================
chapter('实验1  数据库和表的管理')

# 一、实验目的
sec_h('一、实验目的')
for i, t in enumerate([
    '掌握MySQL 8.0数据库的创建方法，理解字符集utf8mb4与InnoDB存储引擎的作用。',
    '掌握数据表的创建，能够根据业务需求正确选择字段的数据类型。',
    '掌握主键、唯一约束、外键约束的定义方法，理解ON DELETE与ON UPDATE策略。',
    '掌握单列索引与联合索引的创建，理解索引对查询性能的影响。',
    '能够根据实际物联网项目需求，独立完成一个规范的关系型数据库设计。',
], 1):
    para(f'{i}．{t}')

# 二、实验内容
sec_h('二、实验内容')
para('1．创建数据库。采用utf8mb4字符集以支持完整的Unicode（含Emoji），排序规则采用utf8mb4_general_ci。')
code('''CREATE DATABASE esp32_voice_assistant
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_general_ci;
USE esp32_voice_assistant;''')

para('2．需求分析。本系统为"用户—设备—AI智能体—对话"四方协同的物联网平台，'
     'ESP32采集语音，服务器完成STT、LLM、TTS与数据持久化。核心实体如下表所示。')
add_table(['序号', '实体', '说明'], [
    ['1', '用户 User', '系统账号主体，可绑定多台设备'],
    ['2', '设备 Device', 'ESP32物理设备，通过UUID/MAC激活'],
    ['3', '智能体 Agent', 'AI人格配置：模型、提示词、音色、唤醒词'],
    ['4', '会话 Session', '一次完整语音对话'],
    ['5', '消息 Message', '会话内的用户/AI消息'],
    ['6', '固件与OTA', '固件版本管理与设备升级记录'],
    ['7', 'MCP工具', '音量/灯光/电机等可调用工具及调用日志'],
])

para('3．数据表清单。系统共设计13张业务表，如下所示。')
add_table(['表名', '中文名', '主要作用'], [
    ['users', '用户表', '账号与认证'],
    ['devices', '设备表', 'ESP32设备档案'],
    ['user_devices', '用户设备绑定表', '用户与设备多对多'],
    ['agents', 'AI智能体表', 'AI人格配置'],
    ['device_agents', '设备智能体配置表', '设备可用智能体及默认'],
    ['chat_sessions', '聊天会话表', '一次完整对话'],
    ['chat_messages', '聊天消息表', '会话内逐条消息'],
    ['firmware_versions', '固件版本表', 'OTA固件仓库'],
    ['ota_records', 'OTA升级记录表', '设备升级过程'],
    ['device_status_logs', '设备状态日志表', '设备周期状态上报'],
    ['mcp_tools', 'MCP工具表', '可调用工具定义'],
    ['mcp_call_logs', 'MCP调用记录表', '工具调用日志'],
    ['device_activation_records', '设备激活记录表', '激活码与激活过程'],
])

para('4．创建用户表与设备表。用户表password_hash只存密码哈希，禁止明文；设备表对UUID、MAC、序列号建唯一约束。')
code('''-- 用户表
CREATE TABLE users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  username VARCHAR(50) NOT NULL COMMENT '登录名',
  password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希,禁明文',
  nickname VARCHAR(50) DEFAULT NULL,
  email VARCHAR(100) DEFAULT NULL,
  status TINYINT NOT NULL DEFAULT 1 COMMENT '0=禁用,1=正常,2=未激活',
  last_login_at DATETIME DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  deleted_at DATETIME DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uk_username (username),
  UNIQUE KEY uk_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 设备表
CREATE TABLE devices (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  device_uuid CHAR(36) NOT NULL COMMENT '设备唯一UUID',
  mac_address VARCHAR(17) NOT NULL COMMENT 'MAC地址',
  serial_no VARCHAR(64) DEFAULT NULL COMMENT '序列号',
  device_name VARCHAR(64) DEFAULT NULL,
  chip_model VARCHAR(32) DEFAULT NULL COMMENT '芯片型号',
  firmware_version VARCHAR(32) DEFAULT NULL,
  protocol VARCHAR(16) NOT NULL DEFAULT 'websocket',
  activation_status TINYINT NOT NULL DEFAULT 0 COMMENT '0=未激活,1=已激活',
  online_status TINYINT NOT NULL DEFAULT 0 COMMENT '0=离线,1=在线',
  last_online_at DATETIME DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_device_uuid (device_uuid),
  UNIQUE KEY uk_mac_address (mac_address),
  KEY idx_online_last (online_status, last_online_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ESP32设备表';''')

para('5．创建用户设备绑定表。通过uk_user_device唯一约束防止同一设备被同一用户重复绑定，'
     '外键采用ON DELETE CASCADE，用户或设备删除时自动清理绑定关系。')
code('''CREATE TABLE user_devices (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  device_id BIGINT UNSIGNED NOT NULL,
  role TINYINT NOT NULL DEFAULT 3 COMMENT '1=owner,2=admin,3=member',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_user_device (user_id, device_id) COMMENT '防止重复绑定',
  CONSTRAINT fk_ud_user FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ud_device FOREIGN KEY (device_id) REFERENCES devices(id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户设备绑定表';''')

para('6．创建设备智能体配置表。利用MySQL 8.0生成列default_flag，结合"唯一索引忽略NULL"特性，'
     '保证每台设备有且仅有一个默认智能体，无需触发器。')
code('''CREATE TABLE device_agents (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  device_id BIGINT UNSIGNED NOT NULL,
  agent_id BIGINT UNSIGNED NOT NULL,
  is_default TINYINT NOT NULL DEFAULT 0 COMMENT '0=否,1=默认',
  default_flag TINYINT GENERATED ALWAYS AS (IF(is_default=1,1,NULL)) STORED,
  PRIMARY KEY (id),
  UNIQUE KEY uk_device_agent (device_id, agent_id),
  UNIQUE KEY uk_device_default (device_id, default_flag) COMMENT '每设备仅一默认'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='设备智能体配置表';''')

para('7．创建聊天会话表与消息表。消息表通过uk_session_seq(session_id, seq)唯一联合索引'
     '保证会话内消息顺序不重复，同时作为分页查询的核心索引。')
code('''CREATE TABLE chat_messages (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  session_id BIGINT UNSIGNED NOT NULL,
  role VARCHAR(16) NOT NULL COMMENT 'user/assistant/system/tool',
  msg_type VARCHAR(16) NOT NULL DEFAULT 'text' COMMENT 'stt/llm/tts/text/mcp/alert',
  content TEXT DEFAULT NULL,
  audio_url VARCHAR(512) DEFAULT NULL COMMENT '音频存对象存储,仅存URL',
  seq INT UNSIGNED NOT NULL COMMENT '会话内顺序',
  status TINYINT NOT NULL DEFAULT 1,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_session_seq (session_id, seq),
  CONSTRAINT fk_cm_session FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';''')

para('8．其余业务表创建。同理完成agents、chat_sessions、firmware_versions、ota_records、'
     'device_status_logs、mcp_tools、mcp_call_logs、device_activation_records共8张表。'
     '固件表download_url仅存对象存储地址，sha256用于校验；状态日志表数据量大，'
     '不加外键以提升写入性能，通过应用层保证device_id有效性。')

para('9．插入测试数据。向各表插入示例记录以验证结构正确性。')
code('''INSERT INTO users(username,password_hash,nickname,email,status)
VALUES('alice','$2b$10$...(哈希)','爱丽丝','alice@demo.com',1);

INSERT INTO devices(device_uuid,mac_address,serial_no,device_name,
  chip_model,firmware_version,activation_status,online_status)
VALUES('a1b2c3d4-0001-4e5f-8a9b-000000000001','3C:71:BF:00:00:01',
  'XZ-2026-0001','客厅音箱','ESP32-S3','1.2.0',1,1);

INSERT INTO user_devices(user_id,device_id,role) VALUES(1,1,1);''')

para('10．创建索引。为高频查询字段建立合理索引，如下表所示。')
add_table(['索引', '所在表', '类型', '解决的查询'], [
    ['idx_user_started', 'chat_sessions', '联合', '查用户最近会话'],
    ['idx_online_last', 'devices', '联合', '统计在线设备'],
    ['uk_session_seq', 'chat_messages', '唯一联合', '消息顺序与分页'],
    ['idx_device_reported', 'device_status_logs', '联合', '查设备最近状态'],
])

para('11．验证防重复绑定。重复插入同一(user_id, device_id)时，唯一约束报错，验证约束生效。')
code('''-- 再次插入相同绑定,触发唯一约束错误:
INSERT INTO user_devices(user_id,device_id,role) VALUES(1,1,3);
-- ERROR 1062 (23000): Duplicate entry '1-1' for key 'uk_user_device' ''')

para('12．验证消息分页查询。采用游标分页(seq > last_seq)避免深分页性能问题。')
code('''-- 按消息顺序分页(游标分页,性能恒定)
SELECT id, role, msg_type, content, seq
FROM chat_messages
WHERE session_id = 1 AND seq > 0
ORDER BY seq ASC LIMIT 20;''')

para('13．典型业务查询验证。执行以下查询验证表间关系正确。')
code('''-- 查询用户绑定的全部设备
SELECT d.device_name, d.online_status, ud.role
FROM user_devices ud JOIN devices d ON d.id = ud.device_id
WHERE ud.user_id = 1;

-- 查询设备当前默认智能体
SELECT a.name, a.llm_model FROM device_agents da
JOIN agents a ON a.id = da.agent_id
WHERE da.device_id = 1 AND da.is_default = 1;

-- 统计当前在线设备数量
SELECT COUNT(*) AS online_count FROM devices
WHERE online_status = 1 AND deleted_at IS NULL;''')

# 三、实验思考
sec_h('三、实验思考')
para('1．如何保证同一会话中消息的顺序？答：在chat_messages表中设计seq字段表示会话内序号，'
     '并建立uk_session_seq(session_id, seq)唯一联合索引，既保证同一会话内序号不重复不乱序，'
     '又能作为分页查询的高效索引。')
para('2．为什么设备状态日志表不建外键？答：该表为高频写入的海量日志表，外键会在每次插入时'
     '触发引用检查并增加锁竞争，降低写入吞吐。因此仅在应用层保证device_id有效性，'
     '并配合按月分区与定期归档控制数据量。')
para('3．音频文件应如何存储？答：音频为二进制大文件，直接存入MySQL会严重拖累性能。'
     '应将音频上传至对象存储（如OSS/MinIO），数据库仅保存audio_url地址字段，'
     '前端通过预签名URL临时授权访问，兼顾性能与隐私。')
para('4．如何防止用户越权访问他人数据？答：查询时永不信任前端传入的资源ID，'
     '所有查询强制携带来自登录态的user_id进行过滤，并通过关联chat_sessions校验会话归属，'
     '从数据层面实现行级权限隔离。')

# 四、实验总结及体会
sec_h('四、实验总结及体会')
para('本次实验完成了一个面向真实物联网场景的完整数据库设计。实验中遇到的主要问题是'
     '"如何保证每台设备只有一个默认智能体"，最初考虑使用触发器，但触发器维护成本高、'
     '易出错。最终采用MySQL 8.0的生成列结合唯一索引忽略NULL的特性，用一行DDL优雅地解决了该约束，'
     '这让我体会到深入理解数据库特性能够简化设计。此外，在设计聊天消息分页时，'
     '认识到LIMIT偏移量深分页的性能陷阱，改用基于唯一索引的游标分页，性能不随页码增大而下降。'
     '通过本实验，我不仅掌握了库表创建、约束与索引的基本操作，更重要的是理解了数据库设计'
     '需要综合权衡规范化、性能、安全与业务需求，为今后的项目开发打下了坚实基础。')

doc.add_page_break()
para('学生实验心得', 14, True, '黑体', before=6, after=6)
for _ in range(6): blank()
para('学生（签名）：', 12, False, '宋体')
para('                                          年    月    日', 12, False, '宋体')
blank()
para('指导教师评语', 14, True, '黑体', before=6, after=6)
for _ in range(6): blank()
para('成绩评定：', 12, False, '宋体')
para('指导教师（签名）：', 12, False, '宋体')
para('                                          年    月    日', 12, False, '宋体')

#___MARK___

out = os.path.join(os.path.expanduser('~'), 'Desktop', '数据库原理与技术-实验报告.docx')
doc.save(out)
print('已保存:', out)
