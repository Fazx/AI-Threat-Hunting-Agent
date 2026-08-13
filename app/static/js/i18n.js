/**
 * THagent - Internationalization (i18n)
 * Language toggle with localStorage persistence.
 */

const I18N = {
  zh: {
    // -- Navigation --
    'nav.projects': '📋 项目列表',
    'nav.new_hunt': '🎯 新建狩猎',
    'nav.settings': '⚙️ 系统设置',
    'lang.toggle': 'EN',
    'lang.label': '中',

    // -- Projects page --
    'projects.title': '📋 狩猎项目',
    'projects.new': '+ 新建狩猎',
    'projects.empty_title': '暂无狩猎项目',
    'projects.empty_desc': '点击右上角"新建狩猎"开始你的第一次威胁狩猎',
    'projects.start': '开始狩猎',
    'projects.label_keywords': '关键词',
    'projects.label_mode': '模式',
    'projects.label_time': '时间范围',
    'projects.created_label': '创建',
    'projects.updated_label': '更新',
    'projects.mode.keyword': '🔍 关键词狩猎',
    'projects.mode.random': '🎲 自由狩猎',

    // -- Status labels --
    'status.created': '待执行',
    'status.running': '执行中',
    'status.waiting_approval': '⏳ 等待审批',
    'status.stopped': '⏹️ 已停止',
    'status.completed': '已完成',
    'status.failed': '失败',

    // -- Step status --
    'step_status.running': '执行中',
    'step_status.success': '✅ 成功',
    'step_status.failed': '❌ 失败',
    'step_status.skipped': '⏭️ 跳过',

    // -- Project detail --
    'detail.back': '← 返回列表',
    'detail.mode.manual': '👤 人工确认',
    'detail.mode.auto': '⚡ 自动执行',
    'detail.waiting_spl': '⏳ 等待审批SPL',
    'detail.stop': '⏹️ 停止',
    'detail.restart': '🔄 重新开始',
    'detail.delete': '🗑️ 删除',
    'detail.confirm_delete': '确认删除此项目？/ Delete this project?',
    'detail.timeline_title': '🤖 Agent 执行轨迹',
    'detail.waiting_start': '等待开始...',
    'detail.loading': '加载中...',

    // -- SPL section --
    'spl.title': '⚙️ SPL 查询',
    'spl.execute_selected': '✅ 执行已选中的查询',
    'spl.select_all': '全选',
    'spl.deselect_all': '取消全选',
    'spl.status.pending': '待确认',
    'spl.status.approved': '已批准',
    'spl.status.rejected': '已拒绝',
    'spl.status.completed': '完成',
    'spl.status.failed': '失败',
    'spl.status.skipped': '跳过',
    'spl.results_count': '条结果',
    'spl.data_source': '数据源',

    // -- IOC section --
    'ioc.title': '🧬 威胁指标 (IOC)',
    'ioc.th.type': '类型',
    'ioc.th.value': '值',
    'ioc.th.confidence': '置信度',
    'ioc.th.description': '描述',

    // -- Sources section --
    'sources.title': '📚 情报来源',
    'sources.unnamed': '未命名来源',

    // -- Report section --
    'report.title': '📋 狩猎报告',
    'report.export': '📥 导出',
    'report.export_title': '导出 Markdown 报告',
    'report.generating': '报告生成中...',
    'report.waiting_spl': '⏳ 请先审批 SPL 查询后继续',
    'report.loading': '报告加载中...',
    'report.placeholder': '报告将在狩猎完成后生成',

    // -- New hunt page --
    'hunt.title': '🎯 新建威胁狩猎',
    'hunt.mode_title': '狩猎模式',
    'hunt.mode.keyword_name': '指定关键词',
    'hunt.mode.keyword_desc': '输入CVE编号、威胁组织、恶意软件等',
    'hunt.mode.random_name': '自由狩猎',
    'hunt.mode.random_desc': '让AI自动选择当前热门威胁进行狩猎',
    'hunt.keywords_title': '狩猎关键词',
    'hunt.keywords_placeholder': '例如：APT29, CVE-2024-xxxxx, LockBit, Exchange RCE',
    'hunt.quick_select': '快速选择：',
    'hunt.spl_title': 'SPL 执行模式',
    'hunt.spl.manual_name': '人工确认',
    'hunt.spl.manual_desc': '生成SPL后需人工确认再执行',
    'hunt.spl.auto_name': '自动执行',
    'hunt.spl.auto_desc': '生成SPL后自动执行所有查询',
    'hunt.options_title': '可选配置',
    'hunt.time_range': '时间范围',
    'hunt.time.1h': '最近 1 小时',
    'hunt.time.6h': '最近 6 小时',
    'hunt.time.24h': '最近 24 小时',
    'hunt.time.7d': '最近 7 天',
    'hunt.time.30d': '最近 30 天',
    'hunt.time.90d': '最近 90 天',
    'hunt.splunk_index': 'Splunk Index',
    'hunt.splunk_index_placeholder': '留空使用默认 index',
    'hunt.submit': '🚀 开始狩猎',

    // -- Settings page --
    'settings.title': '⚙️ 系统设置',
    'settings.splunk_title': '💾 Splunk 连接配置',
    'settings.splunk_url': 'Splunk API 地址',
    'settings.splunk_url_hint': '包含端口号，例如 https://192.168.1.100:8089',
    'settings.splunk_token': '认证 Token',
    'settings.splunk_token_hint': '支持 Bearer Token 或 用户名:密码 格式',
    'settings.default_index': '默认 Index',
    'settings.ssl_verify': 'SSL 验证',
    'settings.ssl.off': '关闭（自签证书）',
    'settings.ssl.on': '开启',
    'settings.test_conn': '🔗 测试连接',
    'settings.ai_title': '🤖 AI 模型配置',
    'settings.api_key': 'API Key',
    'settings.api_key_hint': 'OpenAI 兼容格式的 API Key，支持百炼、OpenAI、DeepSeek 等',
    'settings.base_url': 'API Base URL',
    'settings.model_name': '模型名称',
    'settings.limits_title': '🔒 查询限制',
    'settings.default_time': '默认时间范围',
    'settings.time.1h': '最近 1 小时',
    'settings.time.6h': '最近 6 小时',
    'settings.time.24h': '最近 24 小时',
    'settings.time.7d': '最近 7 天',
    'settings.time.30d': '最近 30 天',
    'settings.max_results': '最大结果数',
    'settings.max_search_time': '最大查询时间（秒）',
    'settings.spl_blacklist': 'SPL 禁止命令（逗号分隔）',
    'settings.spl_blacklist_hint': '这些命令在生成的SPL中会被自动过滤',
    'settings.save': '💾 保存设置',

    // -- app.js dynamic strings --
    'js.panel.prompts': '📝 提示词',
    'js.panel.reasoning': '🧠 思考过程',
    'js.panel.input': '输入',
    'js.panel.output': '输出',
    'js.panel.detail': '详情',
    'js.loading': '加载中...',
    'js.spl.alert_no_select': '请至少选择一条查询 / Please select at least one query',
    'js.spl.op_failed': '操作失败 / Operation failed',
    'js.stop_confirm': '确定要停止当前执行吗？/ Stop current execution?',
    'js.restart_confirm': '确定要重新开始吗？当前所有结果将被清除。\nRestart? All current results will be cleared.',
    'js.spl.results': '条结果',
    'js.spl.count': '{count} 条结果',
    'js.test.testing': '测试中...',
    'js.test.failed': '请求失败',
  },

  en: {
    // -- Navigation --
    'nav.projects': '📋 Projects',
    'nav.new_hunt': '🎯 New Hunt',
    'nav.settings': '⚙️ Settings',
    'lang.toggle': '中',
    'lang.label': 'EN',

    // -- Projects page --
    'projects.title': '📋 Hunt Projects',
    'projects.new': '+ New Hunt',
    'projects.empty_title': 'No Hunting Projects',
    'projects.empty_desc': 'Click "New Hunt" to start your first threat hunt',
    'projects.start': 'Start Hunting',
    'projects.label_keywords': 'Keywords',
    'projects.label_mode': 'Mode',
    'projects.label_time': 'Time Range',
    'projects.created_label': 'Created',
    'projects.updated_label': 'Updated',
    'projects.mode.keyword': '🔍 Keyword Hunt',
    'projects.mode.random': '🎲 Free Roam',

    // -- Status labels --
    'status.created': 'Pending',
    'status.running': 'Running',
    'status.waiting_approval': '⏳ Awaiting Approval',
    'status.stopped': '⏹️ Stopped',
    'status.completed': 'Completed',
    'status.failed': 'Failed',

    // -- Step status --
    'step_status.running': 'Running',
    'step_status.success': '✅ Success',
    'step_status.failed': '❌ Failed',
    'step_status.skipped': '⏭️ Skipped',

    // -- Project detail --
    'detail.back': '← Back to List',
    'detail.mode.manual': '👤 Manual Approval',
    'detail.mode.auto': '⚡ Auto Execute',
    'detail.waiting_spl': '⏳ Awaiting SPL Approval',
    'detail.stop': '⏹️ Stop',
    'detail.restart': '🔄 Restart',
    'detail.delete': '🗑️ Delete',
    'detail.confirm_delete': 'Delete this project? / 确认删除此项目？',
    'detail.timeline_title': '🤖 Agent Timeline',
    'detail.waiting_start': 'Waiting to start...',
    'detail.loading': 'Loading...',

    // -- SPL section --
    'spl.title': '⚙️ SPL Queries',
    'spl.execute_selected': '✅ Execute Selected',
    'spl.select_all': 'Select All',
    'spl.deselect_all': 'Deselect All',
    'spl.status.pending': 'Pending',
    'spl.status.approved': 'Approved',
    'spl.status.rejected': 'Rejected',
    'spl.status.completed': 'Done',
    'spl.status.failed': 'Failed',
    'spl.status.skipped': 'Skipped',
    'spl.results_count': 'results',
    'spl.data_source': 'Source',

    // -- IOC section --
    'ioc.title': '🧬 Indicators of Compromise (IOC)',
    'ioc.th.type': 'Type',
    'ioc.th.value': 'Value',
    'ioc.th.confidence': 'Confidence',
    'ioc.th.description': 'Description',

    // -- Sources section --
    'sources.title': '📚 Intel Sources',
    'sources.unnamed': 'Unnamed Source',

    // -- Report section --
    'report.title': '📋 Hunt Report',
    'report.export': '📥 Export',
    'report.export_title': 'Export Markdown Report',
    'report.generating': 'Generating report...',
    'report.waiting_spl': '⏳ Please approve SPL queries to continue',
    'report.loading': 'Loading report...',
    'report.placeholder': 'Report will be generated after hunting completes',

    // -- New hunt page --
    'hunt.title': '🎯 New Threat Hunt',
    'hunt.mode_title': 'Hunting Mode',
    'hunt.mode.keyword_name': 'Keyword',
    'hunt.mode.keyword_desc': 'Enter CVE number, threat group, malware, etc.',
    'hunt.mode.random_name': 'Free Roam',
    'hunt.mode.random_desc': 'Let AI pick a trending threat to hunt',
    'hunt.keywords_title': 'Hunting Keywords',
    'hunt.keywords_placeholder': 'e.g. APT29, CVE-2024-xxxxx, LockBit, Exchange RCE',
    'hunt.quick_select': 'Quick pick:',
    'hunt.spl_title': 'SPL Execution Mode',
    'hunt.spl.manual_name': 'Manual Approval',
    'hunt.spl.manual_desc': 'Review and approve SPL before execution',
    'hunt.spl.auto_name': 'Auto Execute',
    'hunt.spl.auto_desc': 'Execute all generated SPL queries automatically',
    'hunt.options_title': 'Options',
    'hunt.time_range': 'Time Range',
    'hunt.time.1h': 'Last 1 hour',
    'hunt.time.6h': 'Last 6 hours',
    'hunt.time.24h': 'Last 24 hours',
    'hunt.time.7d': 'Last 7 days',
    'hunt.time.30d': 'Last 30 days',
    'hunt.time.90d': 'Last 90 days',
    'hunt.splunk_index': 'Splunk Index',
    'hunt.splunk_index_placeholder': 'Leave empty for default index',
    'hunt.submit': '🚀 Start Hunting',

    // -- Settings page --
    'settings.title': '⚙️ System Settings',
    'settings.splunk_title': '💾 Splunk Connection',
    'settings.splunk_url': 'Splunk API URL',
    'settings.splunk_url_hint': 'Include port, e.g. https://192.168.1.100:8089',
    'settings.splunk_token': 'Auth Token',
    'settings.splunk_token_hint': 'Supports Bearer Token or username:password format',
    'settings.default_index': 'Default Index',
    'settings.ssl_verify': 'SSL Verification',
    'settings.ssl.off': 'Off (self-signed cert)',
    'settings.ssl.on': 'On',
    'settings.test_conn': '🔗 Test Connection',
    'settings.ai_title': '🤖 AI Model Configuration',
    'settings.api_key': 'API Key',
    'settings.api_key_hint': 'OpenAI-compatible API Key (Bailian, OpenAI, DeepSeek, etc.)',
    'settings.base_url': 'API Base URL',
    'settings.model_name': 'Model Name',
    'settings.limits_title': '🔒 Query Limits',
    'settings.default_time': 'Default Time Range',
    'settings.time.1h': 'Last 1 hour',
    'settings.time.6h': 'Last 6 hours',
    'settings.time.24h': 'Last 24 hours',
    'settings.time.7d': 'Last 7 days',
    'settings.time.30d': 'Last 30 days',
    'settings.max_results': 'Max Results',
    'settings.max_search_time': 'Max Search Time (seconds)',
    'settings.spl_blacklist': 'SPL Blacklist (comma-separated)',
    'settings.spl_blacklist_hint': 'These commands will be filtered from generated SPL',
    'settings.save': '💾 Save Settings',

    // -- app.js dynamic strings --
    'js.panel.prompts': '📝 Prompts',
    'js.panel.reasoning': '🧠 Reasoning',
    'js.panel.input': 'Input',
    'js.panel.output': 'Output',
    'js.panel.detail': 'Detail',
    'js.loading': 'Loading...',
    'js.spl.alert_no_select': 'Please select at least one query / 请至少选择一条查询',
    'js.spl.op_failed': 'Operation failed / 操作失败',
    'js.stop_confirm': 'Stop current execution? / 确定要停止当前执行吗？',
    'js.restart_confirm': 'Restart? All current results will be cleared.\n确定要重新开始吗？当前所有结果将被清除。',
    'js.spl.results': 'results',
    'js.spl.count': '{count} results',
    'js.test.testing': 'Testing...',
    'js.test.failed': 'Request failed',
  }
};

// ---- Language state ----

var CURRENT_LANG = 'zh';

function detectLang() {
  var saved = localStorage.getItem('thagent_lang');
  if (saved === 'zh' || saved === 'en') return saved;
  var browser = (navigator.language || '').toLowerCase();
  return browser.startsWith('zh') ? 'zh' : 'en';
}

function t(key) {
  return (I18N[CURRENT_LANG] || I18N.zh)[key] || (I18N.zh[key] || key);
}

function applyLang(lang) {
  CURRENT_LANG = lang;
  localStorage.setItem('thagent_lang', lang);
  document.documentElement.lang = lang === 'zh' ? 'zh' : 'en';

  // Update toggle button
  var btn = document.querySelector('.lang-toggle');
  if (btn) {
    btn.textContent = t('lang.toggle');
    btn.title = lang === 'zh' ? 'Switch to English' : '切换到中文';
  }

  // Text content: data-i18n="key"
  document.querySelectorAll('[data-i18n]').forEach(function(el) {
    var key = el.getAttribute('data-i18n');
    var text = t(key);
    if (text) el.textContent = text;
  });

  // Placeholder: data-i18n-ph="key"
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el) {
    var key = el.getAttribute('data-i18n-ph');
    var text = t(key);
    if (text) el.placeholder = text;
  });

  // Title attribute: data-i18n-title="key"
  document.querySelectorAll('[data-i18n-title]').forEach(function(el) {
    var key = el.getAttribute('data-i18n-title');
    var text = t(key);
    if (text) el.title = text;
  });

  // Inner HTML (for elements with child markup): data-i18n-html="key"
  document.querySelectorAll('[data-i18n-html]').forEach(function(el) {
    var key = el.getAttribute('data-i18n-html');
    var text = t(key);
    if (text) el.innerHTML = text;
  });
}

function toggleLang() {
  applyLang(CURRENT_LANG === 'zh' ? 'en' : 'zh');
}

// Auto-apply on load
document.addEventListener('DOMContentLoaded', function() {
  applyLang(detectLang());
});
