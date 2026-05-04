"""
Da Liu Ren (大六壬) — Zero-dependency Web Server with Interpretation.

Uses only Python stdlib (http.server). No pip install needed.

Usage:
    python web_simple.py                    # http://localhost:8080
    python web_simple.py --port 9000        # custom port
    python web_simple.py --public           # bind to all interfaces (LAN sharing)
"""

import json
import argparse
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime
import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _safe_print(*args, **kwargs):
    """Print safely on Windows consoles that don't support UTF-8."""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Fallback: strip non-ASCII characters
        safe_args = []
        for a in args:
            if isinstance(a, str):
                a = a.encode('ascii', errors='replace').decode('ascii')
            safe_args.append(a)
        print(*safe_args, **kwargs)

_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>森森 · 大六壬 & 六爻 占课排盘</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; background: #0d1117; color: #c9d1d9; min-height: 100vh; }
.header { background: linear-gradient(135deg, #161b22, #1a2332); padding: 24px; text-align: center; border-bottom: 2px solid #30363d; }
.header .logo { display: flex; align-items: center; justify-content: center; gap: 12px; margin-bottom: 8px; }
.header .logo-icon { width: 48px; height: 48px; background: linear-gradient(135deg, #f0c040, #e8a030); border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: bold; color: #0d1117; }
.header h1 { font-size: 28px; color: #f0c040; letter-spacing: 4px; }
.header .brand { color: #58a6ff; font-size: 14px; letter-spacing: 2px; margin-top: 2px; }
.header p { color: #8b949e; margin-top: 6px; }
.tabs { display: flex; justify-content: center; gap: 0; margin: 20px auto 0; max-width: 520px; }
.tab-btn { flex: 1; padding: 12px 20px; background: #161b22; border: 1px solid #30363d; color: #8b949e; cursor: pointer; font-size: 16px; letter-spacing: 2px; transition: all .2s; }
.tab-btn:first-child { border-radius: 8px 0 0 8px; }
.tab-btn:last-child { border-radius: 0 8px 8px 0; }
.tab-btn.active { background: #238636; color: #fff; border-color: #238636; }
.tab-content { display: none; }
.tab-content.active { display: block; }
.form-box { max-width: 520px; margin: 32px auto; padding: 24px; background: #161b22; border-radius: 12px; border: 1px solid #30363d; }
.form-box label { display: block; color: #e6edf3; margin-bottom: 4px; font-size: 14px; }
.form-box input, .form-box select, .form-box textarea { width: 100%; padding: 10px 12px; background: #0d1117; border: 1px solid #30363d; border-radius: 6px; color: #e6edf3; font-size: 15px; margin-bottom: 14px; outline: none; transition: border-color .2s; }
.form-box input:focus, .form-box select:focus, .form-box textarea:focus { border-color: #58a6ff; }
.form-box textarea { resize: vertical; min-height: 44px; }
.form-box button { width: 100%; padding: 12px; background: #238636; color: #fff; border: none; border-radius: 6px; font-size: 16px; cursor: pointer; letter-spacing: 2px; font-weight: bold; transition: background .2s; }
.form-box button:hover { background: #2ea043; }
.form-box button:active { background: #196c2e; }
.form-box .btn-liuyao { background: #1f6feb; }
.form-box .btn-liuyao:hover { background: #388bfd; }
.result { max-width: 760px; margin: 24px auto; display: none; }
.result.show { display: block; }
.card { background: #161b22; border: 1px solid #30363d; border-radius: 10px; padding: 18px; margin-bottom: 14px; }
.card h3 { font-size: 16px; color: #f0c040; margin-bottom: 10px; border-bottom: 1px solid #21262d; padding-bottom: 8px; }
.card .row { display: flex; flex-wrap: wrap; gap: 8px 18px; line-height: 2; }
.card .tag { display: inline-block; background: #1f2937; color: #58a6ff; padding: 2px 8px; border-radius: 4px; font-size: 13px; margin: 1px; }
.card .tag-red { color: #ff7b72; background: #2a1f20; }
.card .tag-green { color: #7ee787; background: #1a2a1e; }
.card .tag-yellow { color: #f0c040; background: #2a2510; }
.card .tag-purple { color: #d2a8ff; background: #2a1a3e; }
.card .hl { color: #f0c040; font-weight: bold; }
.card .hl-blue { color: #58a6ff; font-weight: bold; }
.card .hl-red { color: #ff7b72; font-weight: bold; }
.card .hl-green { color: #7ee787; font-weight: bold; }
.interpret { background: linear-gradient(135deg, #1a2332, #1c2530); border: 2px solid #f0c040; border-radius: 12px; padding: 24px; margin-bottom: 14px; }
.interpret h3 { font-size: 20px; color: #f0c040; margin-bottom: 16px; text-align: center; letter-spacing: 3px; }
.interpret h4 { font-size: 15px; color: #58a6ff; margin: 14px 0 6px; border-bottom: 1px solid #21262d; padding-bottom: 6px; }
.interpret p { line-height: 2; margin: 2px 0; white-space: pre-wrap; }
.interpret .good { color: #7ee787; }
.interpret .warn { color: #f0c040; }
.interpret .bad { color: #ff7b72; }
.interpret .section-summary { background: #0d1117; border-left: 3px solid #f0c040; padding: 12px 16px; margin: 12px 0; border-radius: 0 8px 8px 0; }
/* Hexagram visualization */
.hexagram-viz { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 10px; background: #0d1117; border-radius: 8px; margin: 8px 0; font-family: monospace; }
.hexagram-line { display: flex; align-items: center; gap: 12px; padding: 4px 8px; border-radius: 4px; width: 100%; max-width: 500px; }
.hexagram-line.changing { background: rgba(240,192,64,0.1); border: 1px solid rgba(240,192,64,0.3); }
.hexagram-line .yao-symbol { font-size: 24px; min-width: 60px; text-align: center; }
.hexagram-line .yao-info { font-size: 13px; color: #8b949e; flex: 1; }
.hexagram-gua-name { font-size: 22px; color: #f0c040; text-align: center; letter-spacing: 3px; margin: 8px 0; }
#loading { text-align: center; padding: 24px; color: #8b949e; display: none; }
#loading.show { display: block; }
.footer { text-align: center; color: #484f58; padding: 24px; font-size: 12px; }
</style>
</head>
<body>
<div class="header">
  <div class="logo">
    <div class="logo-icon">森</div>
    <div>
      <h1>大 六 壬  &  六 爻 占 课</h1>
      <div class="brand">— 森 森 出 品 —</div>
    </div>
  </div>
  <p>输入日期时间及所问之事，排出课盘并解读吉凶 | 支持真太阳时 & 活时</p>
</div>

<!-- Tab navigation -->
<div class="tabs">
  <button class="tab-btn active" onclick="switchTab('liuren', this)">🔮 大六壬</button>
  <button class="tab-btn" onclick="switchTab('liuyao', this)">🪷 六爻问事</button>
</div>

<!-- ===== 大六壬 Tab ===== -->
<div id="tab-liuren" class="tab-content active">
<div class="form-box">
  <label>📅 日期</label>
  <input type="date" id="dateInput" required>

  <label>⏰ 时间</label>
  <input type="time" id="timeInput" required>

  <label>🎯 所问类别</label>
  <select id="questionType">
    <option value="综合">综合 (不指定)</option>
    <option value="事业">事业 / 工作</option>
    <option value="财运">财运 / 生意</option>
    <option value="感情">感情 / 婚姻</option>
    <option value="健康">健康 / 疾病</option>
    <option value="考试">考试 / 学业</option>
    <option value="出行">出行 / 远行</option>
    <option value="合作">合作 / 竞争</option>
    <option value="子女">子女 / 生育</option>
  </select>

  <label>💬 具体问题 (可选)</label>
  <textarea id="questionDetail" placeholder="如：这次跳槽能成功吗？"></textarea>

  <details style="margin-bottom:14px; color:#8b949e; font-size:13px;">
    <summary style="cursor:pointer; padding:6px 0; color:#58a6ff;">⚙ 高级设置：真太阳时 & 活时</summary>
    <div style="padding: 8px 0;">
      <label style="font-size:13px; color:#8b949e;">📍 所在地 (用于真太阳时校正)</label>
      <select id="citySelect" onchange="onCityChange()" style="margin-bottom:6px;">
        <option value="">不校正 (使用标准时间)</option>
        <option value="北京">北京 (116.4°E)</option>
        <option value="上海">上海 (121.5°E)</option>
        <option value="广州">广州 (113.3°E)</option>
        <option value="深圳">深圳 (114.1°E)</option>
        <option value="成都">成都 (104.1°E)</option>
        <option value="重庆">重庆 (106.5°E)</option>
        <option value="武汉">武汉 (114.3°E)</option>
        <option value="南京">南京 (118.8°E)</option>
        <option value="杭州">杭州 (120.2°E)</option>
        <option value="西安">西安 (108.9°E)</option>
        <option value="昆明">昆明 (102.7°E)</option>
        <option value="乌鲁木齐">乌鲁木齐 (87.6°E)</option>
        <option value="拉萨">拉萨 (91.1°E)</option>
        <option value="沈阳">沈阳 (123.4°E)</option>
        <option value="厦门">厦门 (118.1°E)</option>
        <option value="长沙">长沙 (113.0°E)</option>
        <option value="郑州">郑州 (113.7°E)</option>
        <option value="青岛">青岛 (120.4°E)</option>
        <option value="哈尔滨">哈尔滨 (126.6°E)</option>
        <option value="其他">其他 (手动输入经度)</option>
      </select>
      <label style="font-size:12px; color:#8b949e;">经度 (东经为正，如：116.4)</label>
      <input type="number" id="longitudeInput" placeholder="120" step="0.1" min="75" max="135" value="" style="margin-bottom:10px;" disabled>

      <label style="font-size:13px; color:#8b949e;">🎲 活时 (分钟偏移，±59)</label>
      <input type="number" id="flexibleHour" placeholder="0" step="1" min="-59" max="59" value="0" style="margin-bottom:4px;">
      <span style="font-size:11px; color:#8b949e;">填入数字可微调或跨越时辰，改变排盘结果。不同数字可能产生不同课盘。留空或填0则不调整。</span>
    </div>
  </details>

  <button onclick="calculate()">🔮 开 始 占 课</button>
</div>
</div>

<!-- ===== 六爻 Tab ===== -->
<div id="tab-liuyao" class="tab-content">
<div class="form-box">
  <label>📅 日期</label>
  <input type="date" id="lyDateInput" required>

  <label>⏰ 时间</label>
  <input type="time" id="lyTimeInput" required>

  <label>🎯 所问类别</label>
  <select id="lyQuestionType">
    <option value="综合">综合 (不指定)</option>
    <option value="事业">事业 / 工作</option>
    <option value="财运">财运 / 生意</option>
    <option value="感情">感情 / 婚姻</option>
    <option value="健康">健康 / 疾病</option>
    <option value="考试">考试 / 学业</option>
    <option value="出行">出行 / 远行</option>
    <option value="合作">合作 / 竞争</option>
    <option value="子女">子女 / 生育</option>
  </select>

  <label>💬 具体问题 (可选)</label>
  <textarea id="lyQuestionDetail" placeholder="如：这次投资能赚钱吗？什么时候能找到工作？"></textarea>

  <details style="margin-bottom:14px; color:#8b949e; font-size:13px;">
    <summary style="cursor:pointer; padding:6px 0; color:#58a6ff;">⚙ 高级设置：真太阳时 & 活时</summary>
    <div style="padding: 8px 0;">
      <label style="font-size:13px; color:#8b949e;">📍 所在地 (用于真太阳时校正)</label>
      <select id="lyCitySelect" onchange="onLYCityChange()" style="margin-bottom:6px;">
        <option value="">不校正 (使用标准时间)</option>
        <option value="北京">北京 (116.4°E)</option>
        <option value="上海">上海 (121.5°E)</option>
        <option value="广州">广州 (113.3°E)</option>
        <option value="深圳">深圳 (114.1°E)</option>
        <option value="成都">成都 (104.1°E)</option>
        <option value="重庆">重庆 (106.5°E)</option>
        <option value="武汉">武汉 (114.3°E)</option>
        <option value="南京">南京 (118.8°E)</option>
        <option value="杭州">杭州 (120.2°E)</option>
        <option value="西安">西安 (108.9°E)</option>
        <option value="昆明">昆明 (102.7°E)</option>
        <option value="乌鲁木齐">乌鲁木齐 (87.6°E)</option>
        <option value="拉萨">拉萨 (91.1°E)</option>
        <option value="沈阳">沈阳 (123.4°E)</option>
        <option value="厦门">厦门 (118.1°E)</option>
        <option value="长沙">长沙 (113.0°E)</option>
        <option value="郑州">郑州 (113.7°E)</option>
        <option value="青岛">青岛 (120.4°E)</option>
        <option value="哈尔滨">哈尔滨 (126.6°E)</option>
        <option value="其他">其他 (手动输入经度)</option>
      </select>
      <label style="font-size:12px; color:#8b949e;">经度 (东经为正，如：116.4)</label>
      <input type="number" id="lyLongitudeInput" placeholder="120" step="0.1" min="75" max="135" value="" style="margin-bottom:10px;" disabled>

      <label style="font-size:13px; color:#8b949e;">🎲 活时 (分钟偏移，±59)</label>
      <input type="number" id="lyFlexibleHour" placeholder="0" step="1" min="-59" max="59" value="0" style="margin-bottom:4px;">
      <span style="font-size:11px; color:#8b949e;">不同数字可能产生不同的六爻卦象。留空或填0则不调整。</span>
    </div>
  </details>

  <button onclick="calculateLiuyao()" class="btn-liuyao">🪷 开 始 起 卦</button>
</div>
</div>

<div id="loading">占课中...</div>
<div id="result" class="result"></div>
<div class="footer">森森 · 大六壬 & 六爻 占课排盘 · Python 实现 · 仅供研究参考</div>

<script>
const CITY_LONGITUDE = {
  '北京': 116.4, '上海': 121.5, '广州': 113.3, '深圳': 114.1,
  '成都': 104.1, '重庆': 106.5, '武汉': 114.3, '南京': 118.8,
  '杭州': 120.2, '西安': 108.9, '昆明': 102.7, '乌鲁木齐': 87.6,
  '拉萨': 91.1, '沈阳': 123.4, '厦门': 118.1, '长沙': 113.0,
  '郑州': 113.7, '青岛': 120.4, '哈尔滨': 126.6,
};

const now = new Date();
document.getElementById('dateInput').value = now.toISOString().slice(0, 10);
document.getElementById('timeInput').value = now.toTimeString().slice(0, 5);
document.getElementById('lyDateInput').value = now.toISOString().slice(0, 10);
document.getElementById('lyTimeInput').value = now.toTimeString().slice(0, 5);

function switchTab(name, btn) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
  document.getElementById('result').classList.remove('show');
  document.getElementById('result').innerHTML = '';
}

function onCityChange() {
  const city = document.getElementById('citySelect').value;
  const lngInput = document.getElementById('longitudeInput');
  if (city === '其他') {
    lngInput.disabled = false;
    lngInput.placeholder = '请输入经度 (如116.4)';
    lngInput.value = '';
  } else if (city && CITY_LONGITUDE[city]) {
    lngInput.disabled = false;
    lngInput.value = CITY_LONGITUDE[city];
  } else {
    lngInput.disabled = true;
    lngInput.value = '';
  }
}

function onLYCityChange() {
  const city = document.getElementById('lyCitySelect').value;
  const lngInput = document.getElementById('lyLongitudeInput');
  if (city === '其他') {
    lngInput.disabled = false;
    lngInput.placeholder = '请输入经度 (如116.4)';
    lngInput.value = '';
  } else if (city && CITY_LONGITUDE[city]) {
    lngInput.disabled = false;
    lngInput.value = CITY_LONGITUDE[city];
  } else {
    lngInput.disabled = true;
    lngInput.value = '';
  }
}

async function calculateLiuyao() {
  const date = document.getElementById('lyDateInput').value;
  const time = document.getElementById('lyTimeInput').value;
  const questionType = document.getElementById('lyQuestionType').value;
  const questionDetail = document.getElementById('lyQuestionDetail').value.trim();
  const flexibleHour = document.getElementById('lyFlexibleHour').value || '0';
  const city = document.getElementById('lyCitySelect').value;
  const manualLng = document.getElementById('lyLongitudeInput').value;

  if (!date || !time) return alert('请选择日期和时间');

  document.getElementById('loading').classList.add('show');
  document.getElementById('result').classList.remove('show');
  window.scrollTo({ top: 0, behavior: 'smooth' });

  try {
    const params = new URLSearchParams({ date, time, question_type: questionType, flexible_hour: flexibleHour });
    if (questionDetail) params.set('question_detail', questionDetail);
    if (city && CITY_LONGITUDE[city]) {
      params.set('longitude', String(CITY_LONGITUDE[city]));
      params.set('use_solar_time', '1');
    } else if (city === '其他' && manualLng) {
      params.set('longitude', manualLng);
      params.set('use_solar_time', '1');
    }
    const resp = await fetch('/api/liuyao?' + params);
    const data = await resp.json();
    if (data.error) {
      document.getElementById('result').innerHTML = '<div class="card" style="color:#ff7b72;">' + data.error + '</div>';
    } else {
      document.getElementById('result').innerHTML = renderLiuyaoChart(data);
    }
  } catch (e) {
    document.getElementById('result').innerHTML = '<div class="card" style="color:#ff7b72;">请求失败: ' + e.message + '</div>';
  }

  document.getElementById('loading').classList.remove('show');
  document.getElementById('result').classList.add('show');
  document.getElementById('result').scrollIntoView({ behavior: 'smooth' });
}

function renderLiuyaoChart(d) {
  let html = '';

  // Interpretation first
  if (d.interpretation) {
    html += renderLiuyaoInterpretation(d.interpretation);
  }

  // Header info
  html += '<div class="card"><h3>📋 基本信息</h3><div class="row">';
  html += '<span>公历: <b class="hl">' + d.datetime + '</b></span>';
  html += '<span>日柱: <b class="hl">' + d.day_pillar + '</b></span>';
  html += '<span>起卦方式: <b class="hl-blue">时间起卦法</b></span>';
  if (d.true_solar) html += '<span style="color:#7ee787;">✓ 已校正真太阳时</span>';
  if (d.flexible_hour && d.flexible_hour !== '0') html += '<span style="color:#f0c040;">活时: ' + d.flexible_hour + '分钟</span>';
  html += '</div></div>';

  // Original Hexagram (本卦)
  html += '<div class="card"><h3>🪷 本卦 — ' + d.original_gua_name + '</h3>';
  html += '<div class="hexagram-viz">';
  html += '<div style="font-size:20px;color:#f0c040;letter-spacing:3px;">' + d.original_gua_symbol + ' ' + d.original_gua_name + '</div>';
  html += '<div style="font-size:13px;color:#8b949e;">' + d.original_palace + '宫（属' + d.original_palace_wx + '） | 世爻: 第' + d.shi_position + '爻 | 应爻: 第' + d.ying_position + '爻</div>';
  for (const line of d.original_lines) {
    const cls = line.is_changing ? 'hexagram-line changing' : 'hexagram-line';
    html += '<div class="' + cls + '">';
    html += '<span class="yao-symbol">' + line.yao_symbol + '</span>';
    html += '<span class="yao-info">' + line.position_name + ' | ' + line.gan_zhi + '（' + line.wuxing + '）| <b>' + line.liuqin + '</b> | ' + line.liushen;
    if (line.shi_ying) html += ' | <span class="hl">' + line.shi_ying + '爻</span>';
    if (line.is_changing) html += ' | <span class="hl-red">★动爻</span>';
    html += '</span></div>';
  }
  html += '</div></div>';

  // Changed Hexagram (变卦) if any
  if (d.changed_gua_name) {
    html += '<div class="card"><h3>🔄 变卦 — ' + d.changed_gua_name + ' <span class="tag tag-green">第' + d.changing_lines.join('、') + '爻动</span></h3>';
    html += '<div class="hexagram-viz">';
    html += '<div style="font-size:20px;color:#58a6ff;letter-spacing:3px;">' + d.changed_gua_symbol + ' ' + d.changed_gua_name + '</div>';
    html += '<div style="font-size:13px;color:#8b949e;">' + d.changed_palace + '宫（属' + d.changed_palace_wx + '）</div>';
    for (const line of d.changed_lines) {
      html += '<div class="hexagram-line">';
      html += '<span class="yao-symbol">' + line.yao_symbol + '</span>';
      html += '<span class="yao-info">' + line.position_name + ' | ' + line.gan_zhi + '（' + line.wuxing + '）| <b>' + line.liuqin + '</b> | ' + line.liushen;
      html += '</span></div>';
    }
    html += '</div></div>';
  }

  // Mutual Hexagram (互卦)
  if (d.mutual_gua_name) {
    html += '<div class="card"><h3>🔗 互卦 — ' + d.mutual_gua_name + '</h3>';
    html += '<p style="color:#8b949e;">' + d.mutual_gua_desc + '</p></div>';
  }

  // Line details table
  html += '<div class="card"><h3>📊 六爻详表</h3><div style="overflow-x:auto;font-size:13px;">';
  html += '<table style="width:100%;border-collapse:collapse;text-align:center;">';
  html += '<tr style="background:#21262d;"><th style="padding:6px;">爻位</th><th>阴阳</th><th>纳甲</th><th>五行</th><th>六亲</th><th>六神</th><th>十二长生</th><th>世应</th><th>动变</th></tr>';
  for (const line of d.original_lines) {
    html += '<tr style="border-bottom:1px solid #21262d;">';
    html += '<td style="padding:6px;">' + line.position_name + '</td>';
    html += '<td>' + line.yao_symbol + '</td>';
    html += '<td>' + line.gan_zhi + '</td>';
    html += '<td>' + line.wuxing + '</td>';
    html += '<td><b>' + line.liuqin + '</b></td>';
    html += '<td>' + line.liushen + '</td>';
    html += '<td>' + line.chang_sheng + '</td>';
    html += '<td>' + (line.shi_ying ? '<span class="hl">' + line.shi_ying + '</span>' : '—') + '</td>';
    html += '<td>' + (line.is_changing ? '<span class="hl-red">' + (line.is_yang ? '老阳→阴' : '老阴→阳') + '</span>' : '静') + '</td>';
    html += '</tr>';
  }
  html += '</table></div></div>';

  return html;
}

function renderLiuyaoInterpretation(interp) {
  let html = '<div class="interpret"><h3>🪷 六 爻 解 卦</h3>';

  if (interp.gua_overview) {
    html += '<h4>📌 卦象总览</h4>';
    html += '<p>' + interp.gua_overview + '</p>';
  }
  if (interp.gua_ci_analysis) {
    html += '<h4>📖 卦辞解读</h4>';
    html += '<p>' + interp.gua_ci_analysis + '</p>';
  }
  if (interp.dongyao_analysis) {
    html += '<h4>⚡ 动爻详解</h4>';
    html += '<p>' + interp.dongyao_analysis + '</p>';
  }
  if (interp.yongshen_analysis) {
    html += '<h4>🎯 用神分析</h4>';
    html += '<p>' + interp.yongshen_analysis + '</p>';
  }
  if (interp.shiying_analysis) {
    html += '<h4>👤 世应分析</h4>';
    html += '<p>' + interp.shiying_analysis + '</p>';
  }
  if (interp.liushen_analysis) {
    html += '<h4>🐉 六神提示</h4>';
    html += '<p>' + interp.liushen_analysis + '</p>';
  }
  if (interp.yingqi_prediction) {
    html += '<div style="background:#0d1117;border:2px solid #58a6ff;border-radius:8px;padding:16px;margin:12px 0;">';
    html += '<h4 style="color:#58a6ff;font-size:16px;">⏳ 应期推断 (具体时间预测)</h4>';
    html += '<p>' + interp.yingqi_prediction + '</p></div>';
  }
  if (interp.action_advice) {
    html += '<div class="section-summary"><h4 style="color:#f0c040;">💡 行动建议</h4>';
    html += '<p>' + interp.action_advice + '</p></div>';
  }

  html += '</div>';
  return html;
}
</script>
</body>
</html>"""


class LiurenHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/" or parsed.path == "/index.html":
            self._serve_html(_HTML_TEMPLATE)
        elif parsed.path == "/api/calculate":
            self._handle_api(urllib.parse.parse_qs(parsed.query))
        elif parsed.path == "/api/liuyao":
            self._handle_liuyao_api(urllib.parse.parse_qs(parsed.query))
        else:
            self.send_error(404)

    def _serve_html(self, content: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))

    def _serve_json(self, data: dict):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))

    def _handle_api(self, params: dict):
        date_str = params.get("date", [None])[0]
        time_str = params.get("time", [None])[0]
        question_type = params.get("question_type", ["综合"])[0]
        question_detail = params.get("question_detail", [""])[0]
        flexible_hour_str = params.get("flexible_hour", ["0"])[0]
        longitude_str = params.get("longitude", [None])[0]
        use_solar_time_str = params.get("use_solar_time", ["0"])[0]

        if not date_str or not time_str:
            self._serve_json({"error": "缺少日期或时间参数"})
            return

        try:
            dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        except ValueError:
            self._serve_json({"error": "日期或时间格式错误"})
            return

        # Parse 活时 (flexible hour) — minute offset to differentiate same-time charts
        try:
            flexible_hour = int(flexible_hour_str)
        except (ValueError, TypeError):
            flexible_hour = 0

        # Parse 真太阳时 parameters
        use_solar_time = use_solar_time_str == "1"
        longitude = 120.0
        if longitude_str:
            try:
                longitude = float(longitude_str)
            except (ValueError, TypeError):
                pass

        try:
            from daliuren.chart import calculate_chart
            from daliuren.constants import STEM_NAMES, BRANCH_NAMES, BRANCH_ORDER, MONTH_GENERAL_NAMES
            from daliuren.hidden_stems import compute_hidden_stems
            from daliuren.six_relations import compute_six_relations, compute_lesson_liuqin
            from daliuren.interpretation import interpret

            chart = calculate_chart(
                dt,
                flexible_hour=flexible_hour if flexible_hour != 0 else None,
                use_true_solar=use_solar_time,
                longitude=longitude,
            )
            P = chart.four_pillars
            L = chart.four_lessons
            T = chart.three_transmissions
            hidden = compute_hidden_stems(P.day)
            rels = compute_six_relations(P.day.stem, T, hidden)

            # Run interpretation
            interp = interpret(chart, question_type, question_detail)

            def sname(s):
                return STEM_NAMES.get(s, "?") if s else "空"
            def bname(b):
                return BRANCH_NAMES.get(b, "?")

            def get_jiang(branch):
                for p in chart.positions:
                    if p.earth_branch == branch:
                        return p.tian_jiang
                return ""

            # Build response with interpretation
            result = {
                "datetime": chart.input_datetime.strftime("%Y-%m-%d %H:%M"),
                "solar_term": chart.solar_term_name,
                "zhong_qi": chart.zhong_qi_name,
                "month_general": bname(chart.month_general) + "(" + MONTH_GENERAL_NAMES.get(chart.month_general, "") + ")",
                "divination_hour": bname(chart.divination_hour),
                "four_pillars": {
                    "year": str(P.year), "month": str(P.month),
                    "day": str(P.day), "hour": str(P.hour),
                },
                "four_lessons": {
                    "gan_yang": bname(L.gan_yang) + "(" + sname(hidden.get(L.gan_yang)) + ")" + " [" + (compute_lesson_liuqin(P.day.stem, L.gan_yang, hidden) or "—") + "]",
                    "gan_yin": bname(L.gan_yin) + "(" + sname(hidden.get(L.gan_yin)) + ")" + " [" + (compute_lesson_liuqin(P.day.stem, L.gan_yin, hidden) or "—") + "]",
                    "zhi_yang": bname(L.zhi_yang) + "(" + sname(hidden.get(L.zhi_yang)) + ")" + " [" + (compute_lesson_liuqin(P.day.stem, L.zhi_yang, hidden) or "—") + "]",
                    "zhi_yin": bname(L.zhi_yin) + "(" + sname(hidden.get(L.zhi_yin)) + ")" + " [" + (compute_lesson_liuqin(P.day.stem, L.zhi_yin, hidden) or "—") + "]",
                },
                "three_transmissions": {
                    "school": T.school_name,
                    "sub_school": T.sub_school,
                    "chu_chuan": bname(T.chu_chuan) + "(" + sname(hidden.get(T.chu_chuan)) + ") [" + get_jiang(T.chu_chuan) + "] [" + (rels.get("初传", "—") or "—") + "]" + (" [空亡]" if T.chu_chuan in chart.kong_wang else ""),
                    "zhong_chuan": bname(T.zhong_chuan) + "(" + sname(hidden.get(T.zhong_chuan)) + ") [" + get_jiang(T.zhong_chuan) + "] [" + (rels.get("中传", "—") or "—") + "]" + (" [空亡]" if T.zhong_chuan in chart.kong_wang else ""),
                    "mo_chuan": bname(T.mo_chuan) + "(" + sname(hidden.get(T.mo_chuan)) + ") [" + get_jiang(T.mo_chuan) + "] [" + (rels.get("末传", "—") or "—") + "]" + (" [空亡]" if T.mo_chuan in chart.kong_wang else ""),
                },
                "nobleman": {
                    "earth": bname(chart.nobleman_earth),
                    "direction": chart.nobleman_direction,
                },
                "kong_wang": [bname(chart.kong_wang[0]), bname(chart.kong_wang[1])],
                "positions": [
                    {
                        "earth": bname(p.earth_branch),
                        "tian_jiang": p.tian_jiang,
                        "shensha": p.shensha_tags,
                    }
                    for p in chart.positions
                ],
                "interpretation": {
                    "school_analysis": interp.school_analysis,
                    "three_trans_analysis": interp.three_trans_analysis,
                    "four_lessons_analysis": interp.four_lessons_analysis,
                    "nobleman_analysis": interp.nobleman_analysis,
                    "liuqin_judgment": interp.liuqin_judgment,
                    "shensha_hints": interp.shensha_hints,
                    "overall_summary": interp.overall_summary,
                },
            }

            self._serve_json(result)

        except Exception as e:
            import traceback
            traceback.print_exc()
            self._serve_json({"error": f"计算失败: {e}"})

    def _handle_liuyao_api(self, params: dict):
        date_str = params.get("date", [None])[0]
        time_str = params.get("time", [None])[0]
        question_type = params.get("question_type", ["综合"])[0]
        question_detail = params.get("question_detail", [""])[0]
        flexible_hour_str = params.get("flexible_hour", ["0"])[0]
        longitude_str = params.get("longitude", [None])[0]
        use_solar_time_str = params.get("use_solar_time", ["0"])[0]

        if not date_str or not time_str:
            self._serve_json({"error": "缺少日期或时间参数"})
            return

        try:
            dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        except ValueError:
            self._serve_json({"error": "日期或时间格式错误"})
            return

        try:
            flexible_hour = int(flexible_hour_str)
        except (ValueError, TypeError):
            flexible_hour = 0

        use_solar_time = use_solar_time_str == "1"
        longitude = 120.0
        if longitude_str:
            try:
                longitude = float(longitude_str)
            except (ValueError, TypeError):
                pass

        try:
            from daliuren.chart import calculate_chart
            from daliuren.constants import STEM_NAMES, BRANCH_NAMES
            from daliuren.liuyao import cast_liuyao, compute_yongshen_analysis
            from daliuren.liuyao_data import (
                TRIGRAM_NAMES, TRIGRAM_SYMBOL, TRIGRAM_WUXING,
                BRANCH_WUXING_MAP, STEM_WUXING_MAP,
            )
            from daliuren.liuyao_interpretation import interpret as ly_interpret

            # First compute the Da Liu Ren chart for the four pillars
            from daliuren.calendar_utils import to_true_solar_time

            # Apply true solar time for 六爻 too
            calc_dt = dt
            if use_solar_time:
                calc_dt = to_true_solar_time(dt, longitude)

            chart = calculate_chart(
                dt,
                flexible_hour=flexible_hour if flexible_hour != 0 else None,
                use_true_solar=use_solar_time,
                longitude=longitude,
            )

            # Build four_pillars dict for liuyao
            pillars = {
                'year': chart.four_pillars.year,
                'month': chart.four_pillars.month,
                'day': chart.four_pillars.day,
                'hour': chart.four_pillars.hour,
            }

            # Cast Liu Yao
            ly_chart = cast_liuyao(
                dt,
                pillars,
                use_true_solar=use_solar_time,
                longitude=longitude,
                flexible_hour=flexible_hour if flexible_hour != 0 else 0,
            )

            # Interpret
            interp = ly_interpret(ly_chart, question_type, question_detail)

            # Build response
            og = ly_chart.original_gua
            og_upper = og.upper_trigram
            og_lower = og.lower_trigram

            def bname(b):
                return BRANCH_NAMES.get(b, "?")

            # Build original lines data
            orig_lines_data = []
            for line in ly_chart.original_lines:
                orig_lines_data.append({
                    "position": line.position,
                    "position_name": line.position_name,
                    "is_yang": line.is_yang,
                    "is_changing": line.is_changing,
                    "yao_symbol": line.yao_label,
                    "gan_zhi": f"{line.gan}{line.zhi}",
                    "wuxing": line.line_wuxing,
                    "liuqin": line.liuqin,
                    "liushen": line.liushen,
                    "chang_sheng": line.chang_sheng,
                    "shi_ying": line.shi_ying,
                    "yao_ci": line.yao_ci,
                })

            # Build changed lines data
            changed_lines_data = []
            if ly_chart.changed_gua:
                for line in ly_chart.changed_lines:
                    changed_lines_data.append({
                        "position": line.position,
                        "position_name": line.position_name,
                        "is_yang": line.is_yang,
                        "yao_symbol": "少阳⚊" if line.is_yang else "少阴⚋",
                        "gan_zhi": f"{line.gan}{line.zhi}",
                        "wuxing": line.line_wuxing,
                        "liuqin": line.liuqin,
                        "liushen": line.liushen,
                        "chang_sheng": line.chang_sheng,
                        "shi_ying": "",
                    })

            result = {
                "datetime": ly_chart.input_datetime.strftime("%Y-%m-%d %H:%M"),
                "day_pillar": str(pillars['day']),
                "true_solar": use_solar_time,
                "flexible_hour": str(flexible_hour),
                "original_gua_name": og.name,
                "original_gua_symbol": f"{TRIGRAM_SYMBOL[og_upper]}{TRIGRAM_SYMBOL[og_lower]}",
                "original_palace": og.palace_name,
                "original_palace_wx": og.palace_wuxing,
                "original_gua_number": og.number,
                "shi_position": og.shi,
                "ying_position": og.ying,
                "original_lines": orig_lines_data,
                "changed_gua_name": ly_chart.changed_gua.name if ly_chart.changed_gua else "",
                "changed_gua_symbol": (
                    f"{TRIGRAM_SYMBOL[ly_chart.changed_gua.upper_trigram]}{TRIGRAM_SYMBOL[ly_chart.changed_gua.lower_trigram]}"
                    if ly_chart.changed_gua else ""
                ),
                "changed_palace": ly_chart.changed_gua.palace_name if ly_chart.changed_gua else "",
                "changed_palace_wx": ly_chart.changed_gua.palace_wuxing if ly_chart.changed_gua else "",
                "changed_lines": changed_lines_data,
                "changing_lines": ly_chart.changing_lines,
                "mutual_gua_name": ly_chart.mutual_gua_name,
                "mutual_gua_desc": ly_chart.mutual_gua_desc,
                "interpretation": {
                    "gua_overview": interp.gua_overview,
                    "gua_ci_analysis": interp.gua_ci_analysis,
                    "dongyao_analysis": interp.dongyao_analysis,
                    "yongshen_analysis": interp.yongshen_analysis,
                    "shiying_analysis": interp.shiying_analysis,
                    "liushen_analysis": interp.liushen_analysis,
                    "yingqi_prediction": interp.yingqi_prediction,
                    "action_advice": interp.action_advice,
                },
            }

            self._serve_json(result)

        except Exception as e:
            import traceback
            traceback.print_exc()
            self._serve_json({"error": f"六爻起卦失败: {e}"})

    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="大六壬 Web Server (零依赖，含解读)")
    parser.add_argument("--port", "-p", type=int, default=8080, help="端口 (默认 8080)")
    parser.add_argument("--public", action="store_true",
                        help="绑定到所有网络接口 (局域网内他人可访问)")
    args = parser.parse_args()

    # Respect PORT env var (for cloud deployment like Render)
    env_port = os.environ.get("PORT")
    port = int(env_port) if env_port else args.port
    host = "0.0.0.0" if args.public or os.environ.get("PORT") else "127.0.0.1"

    server = HTTPServer((host, port), LiurenHandler)

    # Use safe prints for Windows console
    safe_print = _safe_print

    safe_print("")
    safe_print("  ╔══════════════════════════════════════╗")
    safe_print("  ║    Da Liu Ren · Web PaiPan + JieDu  ║")
    safe_print("  ╚══════════════════════════════════════╝")
    safe_print("")
    safe_print(f"  Local: http://127.0.0.1:{port}")
    if args.public:
        import socket
        try:
            local_ip = socket.gethostbyname(socket.gethostname())
            safe_print(f"  LAN:   http://{local_ip}:{port}")
        except Exception:
            pass
    safe_print("")
    safe_print("  Press Ctrl+C to stop")
    safe_print("")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  已停止。")
        server.shutdown()


if __name__ == "__main__":
    main()
