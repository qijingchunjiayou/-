// 示例数据 —— 结构与 MySQL 建表完全对应，接入后端后可删除本文件
const MOCK = {
  users: [
    { id: 1, username: 'alice', nickname: '爱丽丝', email: 'alice@demo.com', status: 1, last_login_at: '2026-07-10 09:12:30', created_at: '2026-06-01 10:00:00' },
    { id: 2, username: 'bob', nickname: '小鲍', email: 'bob@demo.com', status: 1, last_login_at: '2026-07-09 21:45:10', created_at: '2026-06-03 14:20:00' },
    { id: 3, username: 'carol', nickname: '卡罗', email: 'carol@demo.com', status: 0, last_login_at: '2026-06-28 08:00:00', created_at: '2026-06-10 09:30:00' },
  ],
  devices: [
    { id: 1, device_uuid: 'a1b2c3d4-0001-4e5f-8a9b-000000000001', mac_address: '3C:71:BF:00:00:01', serial_no: 'XZ-2026-0001', device_name: '客厅音箱', board_type: 'esp32-s3-devkitc', chip_model: 'ESP32-S3', firmware_version: '1.2.0', language: 'zh-CN', protocol: 'websocket', activation_status: 1, online_status: 1, last_online_at: '2026-07-10 10:30:00' },
    { id: 2, device_uuid: 'a1b2c3d4-0002-4e5f-8a9b-000000000002', mac_address: '3C:71:BF:00:00:02', serial_no: 'XZ-2026-0002', device_name: '卧室助手', board_type: 'esp32-s3-box', chip_model: 'ESP32-S3', firmware_version: '1.1.5', language: 'zh-CN', protocol: 'mqtt', activation_status: 1, online_status: 0, last_online_at: '2026-07-09 23:10:00' },
    { id: 3, device_uuid: 'a1b2c3d4-0003-4e5f-8a9b-000000000003', mac_address: '3C:71:BF:00:00:03', serial_no: 'XZ-2026-0003', device_name: '书房设备', board_type: 'esp32-c3-devkitm', chip_model: 'ESP32-C3', firmware_version: '1.0.0', language: 'en-US', protocol: 'websocket', activation_status: 0, online_status: 0, last_online_at: null },
  ],
  user_devices: [
    { id: 1, user_id: 1, device_id: 1, role: 1, remark: '主人设备', created_at: '2026-06-02 10:00:00' },
    { id: 2, user_id: 1, device_id: 2, role: 1, remark: '', created_at: '2026-06-05 11:00:00' },
    { id: 3, user_id: 2, device_id: 1, role: 3, remark: '共享使用', created_at: '2026-06-06 12:00:00' },
    { id: 4, user_id: 3, device_id: 3, role: 1, remark: '', created_at: '2026-06-11 09:00:00' },
  ],
  agents: [
    { id: 1, user_id: 1, name: '小智', llm_model: 'gpt-4o', tts_voice: 'zh-CN-XiaoxiaoNeural', language: 'zh-CN', wake_word: '你好小智', temperature: 0.70, is_enabled: 1, system_prompt: '你是一个友好的家庭AI助手...' },
    { id: 2, user_id: 1, name: '英语外教', llm_model: 'gpt-4o', tts_voice: 'en-US-JennyNeural', language: 'en-US', wake_word: 'hey teacher', temperature: 0.50, is_enabled: 1, system_prompt: 'You are an English tutor...' },
    { id: 3, user_id: 2, name: '故事大王', llm_model: 'claude-sonnet-5', tts_voice: 'zh-CN-YunxiNeural', language: 'zh-CN', wake_word: '讲故事', temperature: 0.90, is_enabled: 0, system_prompt: '你擅长讲儿童故事...' },
  ],
  device_agents: [
    { id: 1, device_id: 1, agent_id: 1, is_default: 1, created_at: '2026-06-02 10:05:00' },
    { id: 2, device_id: 1, agent_id: 2, is_default: 0, created_at: '2026-06-04 10:00:00' },
    { id: 3, device_id: 2, agent_id: 1, is_default: 1, created_at: '2026-06-05 11:10:00' },
  ],
  chat_sessions: [
    { id: 1, session_uuid: 'sess-0001-aaaa', user_id: 1, device_id: 1, agent_id: 1, title: '今天天气如何', status: 2, message_count: 4, started_at: '2026-07-10 09:00:00', ended_at: '2026-07-10 09:03:00' },
    { id: 2, session_uuid: 'sess-0002-bbbb', user_id: 1, device_id: 1, agent_id: 1, title: '设置一个闹钟', status: 1, message_count: 2, started_at: '2026-07-10 10:15:00', ended_at: null },
    { id: 3, session_uuid: 'sess-0003-cccc', user_id: 2, device_id: 1, agent_id: 1, title: '播放音乐', status: 3, message_count: 3, started_at: '2026-07-09 20:00:00', ended_at: '2026-07-09 20:02:00' },
  ],
  chat_messages: [
    { id: 1, session_id: 1, role: 'user', msg_type: 'stt', content: '今天天气怎么样？', emotion: null, seq: 1, status: 1, token_count: 8, created_at: '2026-07-10 09:00:05' },
    { id: 2, session_id: 1, role: 'assistant', msg_type: 'llm', content: '今天晴，气温25到32度，适合出行。', emotion: 'happy', seq: 2, status: 1, token_count: 24, created_at: '2026-07-10 09:00:08' },
    { id: 3, session_id: 1, role: 'assistant', msg_type: 'tts', content: '(音频已合成)', emotion: 'happy', seq: 3, status: 1, token_count: 0, created_at: '2026-07-10 09:00:09' },
    { id: 4, session_id: 1, role: 'user', msg_type: 'stt', content: '谢谢', emotion: null, seq: 4, status: 1, token_count: 2, created_at: '2026-07-10 09:02:50' },
    { id: 5, session_id: 2, role: 'user', msg_type: 'stt', content: '帮我设个7点的闹钟', emotion: null, seq: 1, status: 1, token_count: 10, created_at: '2026-07-10 10:15:03' },
    { id: 6, session_id: 2, role: 'tool', msg_type: 'mcp', content: '调用闹钟工具 set_alarm(07:00)', emotion: null, seq: 2, status: 1, token_count: 0, created_at: '2026-07-10 10:15:04' },
  ],
  firmware_versions: [
    { id: 1, name: '小智固件', version: '1.2.0', board_type: 'esp32-s3-devkitc', chip_model: 'ESP32-S3', file_size: 1843200, sha256: 'e3b0c44298fc1c149afbf4c8996fb924...', force_update: 0, release_status: 1, released_at: '2026-07-01 10:00:00', release_notes: '优化唤醒响应速度' },
    { id: 2, name: '小智固件', version: '1.1.5', board_type: 'esp32-s3-devkitc', chip_model: 'ESP32-S3', file_size: 1802240, sha256: 'a1b2c3d4e5f6...', force_update: 0, release_status: 2, released_at: '2026-06-15 10:00:00', release_notes: '修复偶发断连' },
    { id: 3, name: 'C3精简固件', version: '1.0.0', board_type: 'esp32-c3-devkitm', chip_model: 'ESP32-C3', file_size: 1048576, sha256: 'ffee00112233...', force_update: 1, release_status: 1, released_at: '2026-07-05 10:00:00', release_notes: '首个正式版' },
  ],
  ota_records: [
    { id: 1, device_id: 1, from_version: '1.1.5', target_firmware_id: 1, status: 2, progress: 100, fail_reason: null, started_at: '2026-07-02 08:00:00', finished_at: '2026-07-02 08:02:30' },
    { id: 2, device_id: 2, from_version: '1.1.0', target_firmware_id: 2, status: 3, progress: 45, fail_reason: '下载超时，网络中断', started_at: '2026-06-16 09:00:00', finished_at: '2026-06-16 09:05:00' },
    { id: 3, device_id: 3, from_version: '0.9.0', target_firmware_id: 3, status: 1, progress: 60, fail_reason: null, started_at: '2026-07-10 10:20:00', finished_at: null },
  ],
  device_status_logs: [
    { id: 1, device_id: 1, online_status: 1, run_status: 1, free_heap: 145200, battery: 88, network_type: 'wifi', signal_strength: -52, ip_address: '192.168.1.20', error_code: null, reported_at: '2026-07-10 10:30:00' },
    { id: 2, device_id: 1, online_status: 1, run_status: 0, free_heap: 150300, battery: 90, network_type: 'wifi', signal_strength: -50, ip_address: '192.168.1.20', error_code: null, reported_at: '2026-07-10 10:25:00' },
    { id: 3, device_id: 2, online_status: 0, run_status: 3, free_heap: 98000, battery: 12, network_type: 'wifi', signal_strength: -78, ip_address: '192.168.1.21', error_code: 'E_LOW_BATT', reported_at: '2026-07-09 23:10:00' },
  ],
  mcp_tools: [
    { id: 1, tool_code: 'set_volume', name: '音量控制', description: '调节设备音量', tool_type: 'volume', param_schema: '{"level":"int 0-100"}', is_enabled: 1 },
    { id: 2, tool_code: 'set_light', name: '灯光控制', description: '控制智能灯开关与亮度', tool_type: 'light', param_schema: '{"on":"bool","brightness":"int"}', is_enabled: 1 },
    { id: 3, tool_code: 'set_alarm', name: '闹钟设置', description: '设置定时闹钟', tool_type: 'gpio', param_schema: '{"time":"HH:mm"}', is_enabled: 1 },
    { id: 4, tool_code: 'motor_ctrl', name: '电机控制', description: '控制电机转动', tool_type: 'motor', param_schema: '{"dir":"str","speed":"int"}', is_enabled: 0 },
  ],
  mcp_call_logs: [
    { id: 1, tool_id: 3, device_id: 1, user_id: 1, session_id: 2, message_id: 6, request_params: '{"time":"07:00"}', response_result: '{"ok":true}', status: 1, error_message: null, duration_ms: 120, called_at: '2026-07-10 10:15:04' },
    { id: 2, tool_id: 1, device_id: 1, user_id: 2, session_id: 3, message_id: null, request_params: '{"level":60}', response_result: '{"ok":true}', status: 1, error_message: null, duration_ms: 45, called_at: '2026-07-09 20:00:30' },
    { id: 3, tool_id: 2, device_id: 1, user_id: 1, session_id: null, message_id: null, request_params: '{"on":true}', response_result: null, status: 0, error_message: '灯光设备离线', duration_ms: 3000, called_at: '2026-07-08 19:00:00' },
  ],
  device_activation_records: [
    { id: 1, device_id: 1, activation_code_hash: '$2b$10$abc...(哈希)', status: 1, applied_at: '2026-06-02 09:55:00', activated_at: '2026-06-02 09:56:00', expired_at: '2026-06-02 10:55:00', fail_reason: null },
    { id: 2, device_id: 3, activation_code_hash: '$2b$10$xyz...(哈希)', status: 0, applied_at: '2026-07-10 10:00:00', activated_at: null, expired_at: '2026-07-10 11:00:00', fail_reason: null },
    { id: 3, device_id: 2, activation_code_hash: '$2b$10$def...(哈希)', status: 2, applied_at: '2026-06-04 10:00:00', activated_at: null, expired_at: '2026-06-04 11:00:00', fail_reason: '激活码已过期' },
  ],
};
