// ============ 后端接入点：设为你的 API 地址即切换为真实数据 ============
const API_BASE = ''; // 例如 'http://localhost:8080/api'，留空则用内置示例数据

// 表配置：定义每张表的中文名、列以及列渲染方式
const TABLES = {
  users: { label: '用户', icon: '👤', cols: [
    { k: 'id' }, { k: 'username', t: '用户名' }, { k: 'nickname', t: '昵称' },
    { k: 'email', t: '邮箱' }, { k: 'status', t: '状态', render: v => tag(v===1?'on':v===0?'off':'warn', {1:'正常',0:'禁用',2:'未激活'}[v]) },
    { k: 'last_login_at', t: '最后登录', mono: 1 }, { k: 'created_at', t: '创建时间', mono: 1 },
  ]},
  devices: { label: '设备', icon: '📟', cols: [
    { k: 'id' }, { k: 'device_name', t: '设备名' }, { k: 'mac_address', t: 'MAC', mono: 1 },
    { k: 'chip_model', t: '芯片' }, { k: 'firmware_version', t: '固件', mono: 1 },
    { k: 'protocol', t: '协议' },
    { k: 'activation_status', t: '激活', render: v => tag(v?'on':'off', v?'已激活':'未激活') },
    { k: 'online_status', t: '在线', render: v => tag(v?'on':'off', v?'在线':'离线') },
    { k: 'last_online_at', t: '最后在线', mono: 1 },
  ]},
  user_devices: { label: '用户-设备绑定', icon: '🔗', cols: [
    { k: 'id' }, { k: 'user_id', t: '用户ID' }, { k: 'device_id', t: '设备ID' },
    { k: 'role', t: '角色', render: v => tag('info', {1:'owner',2:'admin',3:'member'}[v]) },
    { k: 'remark', t: '备注' }, { k: 'created_at', t: '绑定时间', mono: 1 },
  ]},
  agents: { label: 'AI智能体', icon: '🤖', cols: [
    { k: 'id' }, { k: 'name', t: '名称' }, { k: 'llm_model', t: '模型', mono: 1 },
    { k: 'tts_voice', t: '音色', mono: 1 }, { k: 'language', t: '语言' },
    { k: 'wake_word', t: '唤醒词' }, { k: 'temperature', t: '温度' },
    { k: 'is_enabled', t: '启用', render: v => tag(v?'on':'off', v?'启用':'禁用') },
  ]},
  device_agents: { label: '设备智能体配置', icon: '⚙️', cols: [
    { k: 'id' }, { k: 'device_id', t: '设备ID' }, { k: 'agent_id', t: '智能体ID' },
    { k: 'is_default', t: '默认', render: v => v?tag('on','默认'):tag('off','否') },
    { k: 'created_at', t: '创建时间', mono: 1 },
  ]},
  chat_sessions: { label: '聊天会话', icon: '💬', cols: [
    { k: 'id' }, { k: 'session_uuid', t: '会话UUID', mono: 1 }, { k: 'title', t: '标题' },
    { k: 'user_id', t: '用户' }, { k: 'device_id', t: '设备' },
    { k: 'status', t: '状态', render: v => tag(v===1?'info':v===2?'on':'err', {1:'进行中',2:'已结束',3:'异常中断'}[v]) },
    { k: 'message_count', t: '消息数' }, { k: 'started_at', t: '开始', mono: 1 }, { k: 'ended_at', t: '结束', mono: 1 },
  ]},
  chat_messages: { label: '聊天消息', icon: '📝', cols: [
    { k: 'id' }, { k: 'session_id', t: '会话' }, { k: 'seq', t: '顺序' },
    { k: 'role', t: '角色', render: v => tag({user:'role-user',assistant:'role-ai',system:'role-sys',tool:'role-tool'}[v]||'off', v) },
    { k: 'msg_type', t: '类型', render: v => tag('info', v) },
    { k: 'content', t: '内容' }, { k: 'emotion', t: '情绪' },
    { k: 'status', t: '状态', render: v => tag(v===1?'on':v===0?'err':'warn', {0:'失败',1:'成功',2:'处理中'}[v]) },
    { k: 'token_count', t: 'Token' }, { k: 'created_at', t: '时间', mono: 1 },
  ]},
  firmware_versions: { label: '固件版本', icon: '💾', cols: [
    { k: 'id' }, { k: 'name', t: '名称' }, { k: 'version', t: '版本', mono: 1 },
    { k: 'board_type', t: '开发板', mono: 1 }, { k: 'file_size', t: '大小', render: v => (v/1024/1024).toFixed(2)+' MB' },
    { k: 'force_update', t: '强制', render: v => v?tag('err','强制'):tag('off','否') },
    { k: 'release_status', t: '发布', render: v => tag(v===1?'on':v===0?'off':'warn', {0:'草稿',1:'已发布',2:'已下线'}[v]) },
    { k: 'released_at', t: '发布时间', mono: 1 },
  ]},
  ota_records: { label: 'OTA升级记录', icon: '⬆️', cols: [
    { k: 'id' }, { k: 'device_id', t: '设备' }, { k: 'from_version', t: '原版本', mono: 1 },
    { k: 'target_firmware_id', t: '目标固件ID' },
    { k: 'status', t: '状态', render: v => tag({0:'off',1:'info',2:'on',3:'err'}[v], {0:'待升级',1:'升级中',2:'成功',3:'失败'}[v]) },
    { k: 'progress', t: '进度', render: v => v+'%' }, { k: 'fail_reason', t: '失败原因' },
    { k: 'finished_at', t: '完成时间', mono: 1 },
  ]},
  device_status_logs: { label: '设备状态日志', icon: '📊', cols: [
    { k: 'id' }, { k: 'device_id', t: '设备' },
    { k: 'online_status', t: '在线', render: v => tag(v?'on':'off', v?'在线':'离线') },
    { k: 'free_heap', t: '剩余内存', render: v => v?(v/1024).toFixed(0)+' KB':'-' },
    { k: 'battery', t: '电量', render: v => v!=null?tag(v<20?'err':v<50?'warn':'on', v+'%'):'-' },
    { k: 'network_type', t: '网络' }, { k: 'signal_strength', t: '信号', render: v => v!=null?v+' dBm':'-' },
    { k: 'ip_address', t: 'IP', mono: 1 }, { k: 'error_code', t: '错误码' }, { k: 'reported_at', t: '上报时间', mono: 1 },
  ]},
  mcp_tools: { label: 'MCP工具', icon: '🛠️', cols: [
    { k: 'id' }, { k: 'tool_code', t: '编码', mono: 1 }, { k: 'name', t: '名称' },
    { k: 'tool_type', t: '类型', render: v => tag('info', v) }, { k: 'description', t: '描述' },
    { k: 'param_schema', t: '参数定义', mono: 1 },
    { k: 'is_enabled', t: '启用', render: v => tag(v?'on':'off', v?'启用':'禁用') },
  ]},
  mcp_call_logs: { label: 'MCP调用记录', icon: '📞', cols: [
    { k: 'id' }, { k: 'tool_id', t: '工具' }, { k: 'device_id', t: '设备' }, { k: 'user_id', t: '用户' },
    { k: 'session_id', t: '会话' }, { k: 'request_params', t: '请求参数', mono: 1 },
    { k: 'status', t: '状态', render: v => tag(v===1?'on':v===0?'err':'warn', {0:'失败',1:'成功',2:'超时'}[v]) },
    { k: 'error_message', t: '错误' }, { k: 'duration_ms', t: '耗时', render: v => v!=null?v+' ms':'-' },
    { k: 'called_at', t: '调用时间', mono: 1 },
  ]},
  device_activation_records: { label: '设备激活记录', icon: '🔑', cols: [
    { k: 'id' }, { k: 'device_id', t: '设备' }, { k: 'activation_code_hash', t: '激活码哈希', mono: 1 },
    { k: 'status', t: '状态', render: v => tag({0:'off',1:'on',2:'warn',3:'err'}[v], {0:'待激活',1:'已激活',2:'已过期',3:'失败'}[v]) },
    { k: 'applied_at', t: '申请', mono: 1 }, { k: 'expired_at', t: '过期', mono: 1 }, { k: 'fail_reason', t: '失败原因' },
  ]},
};

// ============ 工具函数 ============
function tag(cls, text) { return `<span class="tag ${cls}">${text==null?'-':text}</span>`; }
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function fmt(v) { return (v===null||v===undefined||v==='') ? '<span style="color:#cbd5e1">null</span>' : esc(v); }

let currentTable = 'dashboard';
let currentData = [];
let searchKeyword = '';

// 数据获取：有 API_BASE 走后端，否则用内置示例
async function fetchData(table) {
  if (!API_BASE) return MOCK[table] || [];
  const res = await fetch(`${API_BASE}/${table}`);
  if (!res.ok) throw new Error('HTTP ' + res.status);
  const json = await res.json();
  return Array.isArray(json) ? json : (json.data || json.list || []);
}

// ============ 渲染菜单 ============
function renderMenu() {
  const groups = [
    { title: '总览', items: [['dashboard', '数据总览', '📈']] },
    { title: '核心业务', items: [['users','','' ],['devices','',''],['user_devices','',''],['agents','',''],['device_agents','','']] },
    { title: '对话数据', items: [['chat_sessions','',''],['chat_messages','','']] },
    { title: '运维与扩展', items: [['firmware_versions','',''],['ota_records','',''],['device_status_logs','',''],['mcp_tools','',''],['mcp_call_logs','',''],['device_activation_records','','']] },
  ];
  let html = '';
  for (const g of groups) {
    html += `<div class="nav-title">${g.title}</div>`;
    for (const [key] of g.items) {
      if (key === 'dashboard') {
        html += `<div class="nav-item" data-table="dashboard" onclick="switchTable('dashboard')"><span>📈 数据总览</span></div>`;
      } else {
        const cfg = TABLES[key];
        const cnt = (MOCK[key] || []).length;
        html += `<div class="nav-item" data-table="${key}" onclick="switchTable('${key}')">
          <span>${cfg.icon} ${cfg.label}</span><span class="badge">${cnt}</span></div>`;
      }
    }
  }
  document.getElementById('navMenu').innerHTML = html;
}

// ============ 切换表 ============
async function switchTable(table) {
  currentTable = table;
  searchKeyword = '';
  document.getElementById('searchBox').value = '';
  document.querySelectorAll('.nav-item').forEach(el =>
    el.classList.toggle('active', el.dataset.table === table));

  if (table === 'dashboard') { renderDashboard(); return; }

  const cfg = TABLES[table];
  document.getElementById('pageTitle').textContent = cfg.icon + ' ' + cfg.label + ' 表';
  document.getElementById('pageDesc').textContent = '数据表：' + table;
  document.getElementById('content').innerHTML = '<div class="table-wrap"><div class="empty">加载中...</div></div>';
  try {
    currentData = await fetchData(table);
    renderTable();
  } catch (e) {
    document.getElementById('content').innerHTML =
      `<div class="table-wrap"><div class="empty">加载失败：${esc(e.message)}<br>请检查 API_BASE 或后端服务</div></div>`;
  }
}

// ============ 渲染数据表格 ============
function renderTable() {
  const cfg = TABLES[currentTable];
  let rows = currentData;
  if (searchKeyword) {
    const kw = searchKeyword.toLowerCase();
    rows = rows.filter(r => Object.values(r).some(v => String(v).toLowerCase().includes(kw)));
  }
  let thead = cfg.cols.map(c => `<th>${c.t || c.k}</th>`).join('');
  let tbody = rows.map(r => '<tr>' + cfg.cols.map(c => {
    const raw = r[c.k];
    const cell = c.render ? c.render(raw) : fmt(raw);
    return `<td class="${c.mono?'mono':''}">${cell}</td>`;
  }).join('') + '</tr>').join('');
  const body = rows.length ? tbody : `<tr><td colspan="${cfg.cols.length}"><div class="empty">无匹配数据</div></td></tr>`;
  document.getElementById('content').innerHTML =
    `<div class="table-wrap"><div class="table-scroll"><table>
      <thead><tr>${thead}</tr></thead><tbody>${body}</tbody></table></div></div>
     <div class="footer-note">共 ${rows.length} 条记录</div>`;
}

// ============ 搜索 ============
function onSearch(v) {
  searchKeyword = v.trim();
  if (currentTable !== 'dashboard') renderTable();
}

// ============ 数据总览 ============
function renderDashboard() {
  document.getElementById('pageTitle').textContent = '📈 数据总览';
  document.getElementById('pageDesc').textContent = '系统关键指标统计';
  const d = MOCK;
  const onlineCount = (d.devices||[]).filter(x => x.online_status === 1).length;
  const cards = [
    ['blue', (d.users||[]).length, '注册用户'],
    ['green', (d.devices||[]).length, '设备总数'],
    ['green', onlineCount, '在线设备'],
    ['purple', (d.agents||[]).length, 'AI智能体'],
    ['orange', (d.chat_sessions||[]).length, '聊天会话'],
    ['blue', (d.chat_messages||[]).length, '消息总数'],
    ['purple', (d.firmware_versions||[]).length, '固件版本'],
    ['orange', (d.mcp_call_logs||[]).length, 'MCP调用'],
  ];
  const stats = cards.map(([c,n,l]) =>
    `<div class="card"><div class="num ${c}">${n}</div><div class="label">${l}</div></div>`).join('');
  document.getElementById('content').innerHTML =
    `<div class="stats">${stats}</div>
     <div class="table-wrap"><div class="empty">
       ← 从左侧选择数据表查看详细存储信息<br><br>
       本后台展示了 13 张核心业务表的存储数据，与 MySQL 建表结构一一对应。
     </div></div>`;
}

// ============ 初始化 ============
if (API_BASE) document.getElementById('modeTip').style.display = 'none';
renderMenu();
switchTable('dashboard');

