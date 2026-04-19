import sqlite3
import json

conn = sqlite3.connect('/Users/chriscai/WorkBuddy/20260419032853/supply_chain_db/supply_chain.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 获取核心企业
cur.execute("SELECT * FROM core_companies ORDER BY market_cap_trillion DESC")
core_companies = [dict(row) for row in cur.fetchall()]

# 获取v2公司数据
cur.execute("SELECT * FROM companies_v2")
all_companies = {row['name']: dict(row) for row in cur.fetchall()}

# 获取v2关系数据
cur.execute("SELECT * FROM supply_chain_relations_v2")
all_relations = [dict(row) for row in cur.fetchall()]

# 核心企业名称列表
core_names = [c['name'] for c in core_companies]

# 层级名称
tier_names = {0: '原材料', 1: '核心芯片/零部件', 2: '模组/制造/组装', 3: '品牌/平台', 4: '渠道/云/基础设施', 5: '终端/用户'}
tier_colors = {0: '#8B4513', 1: '#E74C3C', 2: '#F39C12', 3: '#3498DB', 4: '#9B59B6', 5: '#2ECC71'}

core_colors = {
    'SpaceX': '#FF6B6B', 'NVIDIA': '#76B900', 'Google': '#4285F4',
    'Meta': '#0668E1', 'Apple': '#A2AAAD', 'Tesla': '#CC0000',
    '阿里巴巴': '#FF6600', '腾讯': '#0052D9', '百度': '#2932E1'
}

def get_node_color(name, is_core):
    if is_core:
        return core_colors.get(name, '#fbbf24')
    comp = all_companies.get(name, {})
    country = comp.get('country', '')
    if '台湾' in country:
        return '#fbbf24'  # 台湾用黄色
    if country == '中国':
        return '#E74C3C'  # 中国用红色
    if country == '美国':
        return '#3498DB'  # 美国用蓝色
    if country == '韩国':
        return '#9B59B6'  # 韩国用紫色
    if country == '日本':
        return '#F39C12'  # 日本用橙色
    return '#94a3b8'

def build_graph_data(company):
    """为指定核心企业构建层级图数据"""
    nodes = []
    edges = []
    node_set = set()
    
    rels = [r for r in all_relations if r['core_company'] == company]
    
    # 收集所有节点
    for rel in rels:
        for name in [rel['from_company'], rel['to_company']]:
            if name not in node_set:
                is_core = name in core_names
                tier = all_companies.get(name, {}).get('tier', 2)
                if is_core:
                    tier = 3  # 核心企业固定在品牌层
                country = all_companies.get(name, {}).get('country', '')
                
                # 财务数据
                comp_data = all_companies.get(name, {})
                fin = {
                    'stock_price': comp_data.get('stock_price'),
                    'pe': comp_data.get('pe_ratio'),
                    'pb': comp_data.get('pb_ratio'),
                    'gross_margin': comp_data.get('gross_margin'),
                    'net_margin': comp_data.get('net_margin'),
                    'revenue': comp_data.get('revenue'),
                    'roe': comp_data.get('roe'),
                    'debt_ratio': comp_data.get('debt_ratio'),
                }

                nodes.append({
                    'id': name,
                    'name': name,
                    'tier': tier,
                    'tierName': tier_names.get(tier, ''),
                    'isCore': is_core,
                    'country': country,
                    'symbolSize': 55 if is_core else 22,
                    'itemStyle': {'color': get_node_color(name, is_core)},
                    'label': {'show': True, 'fontSize': 12 if is_core else 10, 'fontWeight': 'bold' if is_core else 'normal'},
                    **fin
                })
                node_set.add(name)
    
    for rel in rels:
        dep = rel['dependency_score']
        upow = rel['upstream_power']
        dpow = rel['downstream_power']
        
        # 强势方颜色: 上游强=红, 下游强=蓝, 均衡=灰
        if upow - dpow >= 2:
            edge_color = '#E74C3C'  # 上游强势
            power_text = f"上游强势({upow})"
        elif dpow - upow >= 2:
            edge_color = '#3498DB'  # 下游强势
            power_text = f"下游强势({dpow})"
        else:
            edge_color = '#94a3b8'  # 均衡
            power_text = f"势均力敌"
        
        edges.append({
            'source': rel['from_company'],
            'target': rel['to_company'],
            'relation': '上游供应' if rel['relation_type'] == 'upstream' else '下游客户',
            'product': rel['product_service'],
            'dependency': dep,
            'substitutability': rel['substitutability'],
            'upstreamPower': upow,
            'downstreamPower': dpow,
            'powerText': power_text,
            'isExclusive': rel['is_exclusive'],
            'isCritical': rel['is_critical'],
            'lineStyle': {
                'color': edge_color,
                'width': 1 + dep * 0.4,  # 依赖度越高线越粗
                'curveness': 0.1
            }
        })
    
    return {'nodes': nodes, 'edges': edges}

# 构建所有核心企业的图数据
graph_data = {}
for cc in core_names:
    graph_data[cc] = build_graph_data(cc)

# 全部图谱
def build_all_graph():
    nodes = []
    edges = []
    node_set = set()
    for rel in all_relations:
        for name in [rel['from_company'], rel['to_company']]:
            if name not in node_set:
                is_core = name in core_names
                tier = all_companies.get(name, {}).get('tier', 2)
                if is_core:
                    tier = 3
                nodes.append({
                    'id': name,
                    'name': name,
                    'tier': tier,
                    'tierName': tier_names.get(tier, ''),
                    'isCore': is_core,
                    'symbolSize': 45 if is_core else 14,
                    'itemStyle': {'color': get_node_color(name, is_core)},
                    'label': {'show': True, 'fontSize': 10 if is_core else 8}
                })
                node_set.add(name)
        
        dep = rel['dependency_score']
        upow = rel['upstream_power']
        dpow = rel['downstream_power']
        if upow - dpow >= 2:
            edge_color = '#E74C3C'
        elif dpow - upow >= 2:
            edge_color = '#3498DB'
        else:
            edge_color = '#64748b'
        
        edges.append({
            'source': rel['from_company'],
            'target': rel['to_company'],
            'relation': '上游供应' if rel['relation_type'] == 'upstream' else '下游客户',
            'product': rel['product_service'],
            'dependency': dep,
            'upstreamPower': upow,
            'downstreamPower': dpow,
            'lineStyle': {
                'color': edge_color,
                'width': 1 + dep * 0.3,
                'curveness': 0.1
            }
        })
    return {'nodes': nodes, 'edges': edges}

graph_data['全部'] = build_all_graph()

# 构建详情表格数据
table_data = {}
for cc in core_names:
    upstream = []
    downstream = []
    for rel in all_relations:
        if rel['core_company'] != cc:
            continue
        item = {
            'company': rel['from_company'],
            'product': rel['product_service'],
            'detail': rel['relation_detail'],
            'country': all_companies.get(rel['from_company'], {}).get('country', '-'),
            'tier': all_companies.get(rel['from_company'], {}).get('tier', 2),
            'tierName': tier_names.get(all_companies.get(rel['from_company'], {}).get('tier', 2), ''),
            'dependency': rel['dependency_score'],
            'substitutability': rel['substitutability'],
            'upstreamPower': rel['upstream_power'],
            'downstreamPower': rel['downstream_power'],
            'isExclusive': rel['is_exclusive'],
            'isCritical': rel['is_critical'],
            'powerBalance': rel['upstream_power'] - rel['downstream_power']
        }
        if rel['relation_type'] == 'upstream':
            upstream.append(item)
        else:
            downstream.append(item)
    # 按依赖度排序
    upstream.sort(key=lambda x: -x['dependency'])
    downstream.sort(key=lambda x: -x['dependency'])
    table_data[cc] = {'upstream': upstream, 'downstream': downstream}

# 统计：各核心企业的关键供应商数量
critical_stats = {}
for cc in core_names:
    ups = [r for r in all_relations if r['core_company'] == cc and r['relation_type'] == 'upstream']
    exclusive = sum(1 for r in ups if r['is_exclusive'])
    critical = sum(1 for r in ups if r['is_critical'])
    strong_upstream = sum(1 for r in ups if r['upstream_power'] > r['downstream_power'])
    strong_downstream = sum(1 for r in ups if r['downstream_power'] > r['upstream_power'])
    avg_dep = sum(r['dependency_score'] for r in ups) / len(ups) if ups else 0
    critical_stats[cc] = {
        'upstreamCount': len(ups),
        'downstreamCount': len([r for r in all_relations if r['core_company'] == cc and r['relation_type'] == 'downstream']),
        'exclusive': exclusive,
        'critical': critical,
        'strongUpstream': strong_upstream,
        'strongDownstream': strong_downstream,
        'avgDependency': round(avg_dep, 1)
    }

# 国家统计
cur.execute("SELECT country, tier, COUNT(*) as cnt FROM companies_v2 WHERE company_type != 'core' GROUP BY country, tier ORDER BY cnt DESC")
tier_country_stats = [dict(row) for row in cur.fetchall()]

conn.close()

# 供应商财务数据（预处理：tier 统一转整数）
supplier_financial_for_js = {}
for name, d in all_companies.items():
    if d.get('stock_price') is not None:
        clean_d = {k: v for k, v in d.items() if v is not None}
        # tier: "L1" -> 1
        tier_val = d.get('tier', 2)
        if isinstance(tier_val, str):
            try:
                clean_d['tier'] = int(tier_val.replace('L', ''))
            except:
                clean_d['tier'] = 2
        else:
            clean_d['tier'] = int(tier_val) if tier_val else 2
        supplier_financial_for_js[name] = clean_d

# ========== 生成HTML ==========
html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>全球科技巨头产业链强势度分析图谱</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', sans-serif; background: #0a0e1a; color: #e2e8f0; }
.header { background: linear-gradient(135deg, #0f172a 0%, #1a1f3a 100%); padding: 28px; text-align: center; border-bottom: 1px solid #1e293b; }
.header h1 { font-size: 26px; color: #f8fafc; margin-bottom: 6px; }
.header p { color: #64748b; font-size: 13px; }
.stats-bar { display: flex; justify-content: center; gap: 32px; padding: 18px; background: #0f172a; flex-wrap: wrap; border-bottom: 1px solid #1e293b; }
.stat-item { text-align: center; }
.stat-item .num { font-size: 26px; font-weight: bold; color: #38bdf8; }
.stat-item .label { font-size: 11px; color: #64748b; margin-top: 3px; }
.container { max-width: 1480px; margin: 0 auto; padding: 16px; }

/* Tier legend */
.tier-legend { display: flex; justify-content: center; gap: 16px; margin-bottom: 16px; flex-wrap: wrap; font-size: 12px; }
.tier-item { display: flex; align-items: center; gap: 5px; padding: 4px 10px; border-radius: 4px; background: #1e293b; }
.tier-dot { width: 10px; height: 10px; border-radius: 2px; }

/* Power legend */
.power-legend { display: flex; justify-content: center; gap: 20px; margin-bottom: 12px; font-size: 12px; flex-wrap: wrap; }
.power-item { display: flex; align-items: center; gap: 6px; }
.power-line { width: 24px; height: 3px; border-radius: 2px; }

/* Tabs */
.tabs { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; }
.tab { padding: 8px 16px; border-radius: 6px; background: #1e293b; border: 1px solid #334155; color: #94a3b8; cursor: pointer; font-size: 13px; transition: all 0.2s; }
.tab.active { background: #38bdf8; color: #0f172a; border-color: #38bdf8; font-weight: bold; }
.tab:hover:not(.active) { border-color: #64748b; color: #e2e8f0; }

/* Chart */
.chart-container { background: #0f172a; border-radius: 10px; border: 1px solid #1e293b; padding: 14px; margin-bottom: 20px; }
.chart-title { font-size: 15px; font-weight: bold; color: #f8fafc; margin-bottom: 10px; padding-left: 8px; border-left: 3px solid #38bdf8; }
#networkChart { width: 100%; height: 680px; }

/* Critical cards */
.critical-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; margin-bottom: 20px; }
.crit-card { background: #0f172a; border-radius: 10px; padding: 16px; border: 1px solid #1e293b; }
.crit-card .name { font-size: 16px; font-weight: bold; color: #f8fafc; margin-bottom: 2px; }
.crit-card .sub { font-size: 11px; color: #64748b; margin-bottom: 10px; }
.crit-row { display: flex; justify-content: space-between; margin-bottom: 6px; font-size: 12px; }
.crit-row .k { color: #94a3b8; }
.crit-row .v { font-weight: 600; }
.crit-row .v.red { color: #f87171; }
.crit-row .v.green { color: #34d399; }
.crit-row .v.blue { color: #38bdf8; }
.crit-bar { height: 6px; background: #1e293b; border-radius: 3px; margin-top: 4px; overflow: hidden; }
.crit-bar-fill { height: 100%; border-radius: 3px; transition: width 0.5s; }

/* Tables */
.tables-section { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }
@media (max-width: 900px) { .tables-section { grid-template-columns: 1fr; } }
.table-panel { background: #0f172a; border-radius: 10px; border: 1px solid #1e293b; overflow: hidden; }
.table-panel .panel-header { padding: 14px; font-size: 14px; font-weight: bold; color: #f8fafc; background: #131c2e; display: flex; justify-content: space-between; align-items: center; }
.table-panel .panel-header.up { border-bottom: 2px solid #f87171; }
.table-panel .panel-header.down { border-bottom: 2px solid #34d399; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { background: #0a0f1a; color: #64748b; padding: 8px 10px; text-align: left; font-weight: 500; font-size: 11px; }
td { padding: 8px 10px; border-bottom: 1px solid #1e293b; color: #cbd5e1; }
tr:hover td { background: #131c2e; }
.tier-badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px; }
.power-badge { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px; }
.power-up { background: #3f1d1d; color: #fca5a5; }
.power-down { background: #1d3f2e; color: #86efac; }
.power-eq { background: #2e2e3f; color: #d1d5db; }
.exc-badge { background: #3f2e18; color: #fcd34d; font-size: 10px; padding: 1px 5px; border-radius: 3px; margin-left: 4px; }
.country-tag { display: inline-block; padding: 1px 6px; border-radius: 3px; font-size: 10px; }

.footer { text-align: center; padding: 16px; color: #475569; font-size: 11px; border-top: 1px solid #1e293b; }
</style>
</head>
<body>
<div class="header">
<h1>全球科技巨头产业链强势度分析图谱</h1>
<p>覆盖层级结构 + 依赖度 + 议价能力 + 可替代性 · 一眼识别产业链强弱</p>
</div>

<div class="stats-bar">
<div class="stat-item"><div class="num">9</div><div class="label">核心企业</div></div>
<div class="stat-item"><div class="num">161</div><div class="label">关联公司</div></div>
<div class="stat-item"><div class="num">206</div><div class="label">供应链关系</div></div>
<div class="stat-item"><div class="num">'''+str(sum(1 for r in all_relations if r['is_exclusive']))+'''</div><div class="label">独家供应</div></div>
<div class="stat-item"><div class="num">'''+str(sum(1 for r in all_relations if r['is_critical']))+'''</div><div class="label">关键供应</div></div>
<div class="stat-item"><div class="num" style="color:#fcd34d">'''+str(len([c for c in all_companies.values() if c.get('gross_margin',0) and c.get('gross_margin',0) >= 25]))+'''</div><div class="label">高毛利(≥25%)</div></div>
<div class="stat-item"><div class="num" style="color:#34d399">'''+str(len([c for c in all_companies.values() if c.get('net_margin',0) and c.get('net_margin',0) >= 10]))+'''</div><div class="label">高净利(≥10%)</div></div>
</div>

<div class="container">

<div class="tier-legend">
<div class="tier-item"><div class="tier-dot" style="background:#8B4513"></div><span>L0 原材料</span></div>
<div class="tier-item"><div class="tier-dot" style="background:#E74C3C"></div><span>L1 核心芯片/零部件</span></div>
<div class="tier-item"><div class="tier-dot" style="background:#F39C12"></div><span>L2 模组/制造/组装</span></div>
<div class="tier-item"><div class="tier-dot" style="background:#3498DB"></div><span>L3 品牌/平台</span></div>
<div class="tier-item"><div class="tier-dot" style="background:#9B59B6"></div><span>L4 渠道/云/基础设施</span></div>
<div class="tier-item"><div class="tier-dot" style="background:#2ECC71"></div><span>L5 终端/用户</span></div>
</div>

<div class="power-legend">
<div class="power-item"><div class="power-line" style="background:#E74C3C;height:4px"></div><span>粗线+红线 = 上游强势</span></div>
<div class="power-item"><div class="power-line" style="background:#3498DB;height:4px"></div><span>粗线+蓝线 = 下游强势</span></div>
<div class="power-item"><div class="power-line" style="background:#64748b;height:2px"></div><span>细线+灰线 = 可替代/均衡</span></div>
<div class="power-item">💡 线越粗 = 依赖度越高</div>
</div>

<div class="tabs">
<div class="tab active" onclick="switchTab('全部')">全部图谱</div>
'''

for c in core_companies:
    html += f'<div class="tab" onclick="switchTab(\'{c["name"]}\')">{c["name"]}</div>'

html += '''</div>

<div class="chart-container">
<div class="chart-title" id="chartTitle">全部产业链层级图谱</div>
<div id="networkChart"></div>
</div>

<div id="criticalCards"></div>

<div id="tablesContainer"></div>

<!-- 财务数据表格 -->
<div id="financialTable" style="margin-top:20px"></div>

</div>

<div class="footer">
<p>数据来源：公开资料整理 · 层级与强势度评分基于行业常识模型 · 仅供研究参考</p>
</div>

<script>
const graphData = ''' + json.dumps(graph_data, ensure_ascii=False) + ''';
const tableData = ''' + json.dumps(table_data, ensure_ascii=False) + ''';
const criticalStats = ''' + json.dumps(critical_stats, ensure_ascii=False) + ''';
const tierNames = ''' + json.dumps(tier_names, ensure_ascii=False) + ''';
const coreNames = ''' + json.dumps(core_names, ensure_ascii=False) + ''';

// 供应商财务数据（从 companies_v2 读取，tier 统一转为整数）
const supplierFinancialData = ''' + json.dumps(supplier_financial_for_js, ensure_ascii=False) + ''';

let currentChart = null;

// 财务表格渲染
function renderFinancialTable(sortKey='gross_margin', ascending=false) {
    const container = document.getElementById('financialTable');
    if (!container) return;
    const companies = Object.entries(supplierFinancialData)
        .filter(([name, d]) => d.stock_price && d.gross_margin)
        .map(([name, d]) => ({ name, ...d }));

    if (companies.length === 0) { container.innerHTML = ''; return; }

    companies.sort((a, b) => {
        const av = a[sortKey] ?? -9999;
        const bv = b[sortKey] ?? -9999;
        return ascending ? av - bv : bv - av;
    });

    const sortArrow = (key) => sortKey === key ? (ascending ? ' ↑' : ' ↓') : '';

    let html = `<div class="table-panel" style="margin-top:20px">
<div class="panel-header" style="border-bottom:2px solid #fcd34d">
    供应商财务数据（利润分层视图）<span style="font-size:11px;color:#64748b;margin-left:12px">点击表头排序</span>
</div>
<table>
<thead><tr>
    <th onclick="renderFinancialTable('name',true)">公司</th>
    <th onclick="renderFinancialTable('tier',false)">层级${sortArrow('tier')}</th>
    <th onclick="renderFinancialTable('stock_price',false)">股价${sortArrow('stock_price')}</th>
    <th onclick="renderFinancialTable('pe_ratio',true)">市盈率${sortArrow('pe_ratio')}</th>
    <th onclick="renderFinancialTable('gross_margin',false)">毛利率${sortArrow('gross_margin')}</th>
    <th onclick="renderFinancialTable('net_margin',false)">净利率${sortArrow('net_margin')}</th>
    <th onclick="renderFinancialTable('roe',false)">ROE${sortArrow('roe')}</th>
    <th onclick="renderFinancialTable('revenue',false)">营收(亿)${sortArrow('revenue')}</th>
    <th onclick="renderFinancialTable('debt_ratio',true)">负债率${sortArrow('debt_ratio')}</th>
</tr></thead><tbody>`;

    for (const c of companies) {
        const gmClass = c.gross_margin >= 25 ? 'green' : c.gross_margin >= 15 ? 'blue' : 'red';
        const nmClass = c.net_margin >= 10 ? 'green' : c.net_margin >= 5 ? 'blue' : 'red';
        const tierBadge = getTierBadge(c.tier || 2);
        html += `<tr>
            <td><b>${c.name}</b></td>
            <td>${tierBadge}</td>
            <td>¥${Number(c.stock_price).toFixed(1)}</td>
            <td>${c.pe_ratio ? Number(c.pe_ratio).toFixed(1)+'x' : '-'}</td>
            <td class="v ${gmClass}">${c.gross_margin ? c.gross_margin.toFixed(1)+'%' : '-'}</td>
            <td class="v ${nmClass}">${c.net_margin ? c.net_margin.toFixed(1)+'%' : '-'}</td>
            <td>${c.roe ? c.roe.toFixed(1)+'%' : '-'}</td>
            <td>${c.revenue ? Number(c.revenue).toFixed(1) : '-'}</td>
            <td>${c.debt_ratio ? c.debt_ratio.toFixed(1)+'%' : '-'}</td>
        </tr>`;
    }
    html += '</tbody></table></div>';
    container.innerHTML = html;
}

function renderChart(company) {
    const dom = document.getElementById('networkChart');
    if (currentChart) currentChart.dispose();
    currentChart = echarts.init(dom);
    
    const data = graphData[company] || graphData['全部'];
    
    // 为层级布局准备位置
    const tierNodes = {0: [], 1: [], 2: [], 3: [], 4: [], 5: []};
    data.nodes.forEach(n => tierNodes[n.tier].push(n));
    
    // 如果节点太少用force，否则用层级布局
    const useTierLayout = company !== '全部';
    
    if (useTierLayout) {
        // 手动设置层级位置：Y轴按tier分层
        const tierY = {0: 90, 1: 70, 2: 50, 3: 30, 4: 15, 5: 0};
        const tierXSpacing = {0: 200, 1: 150, 2: 120, 3: 100, 4: 130, 5: 180};
        
        Object.keys(tierNodes).forEach(tier => {
            const nodes = tierNodes[tier];
            const count = nodes.length;
            if (count === 0) return;
            const spacing = tierXSpacing[tier] || 140;
            const totalWidth = (count - 1) * spacing;
            const startX = 500 - totalWidth / 2;
            nodes.forEach((n, i) => {
                n.x = startX + i * spacing;
                n.y = tierY[tier] || 50;
                n.fixed = true;
            });
        });
    }
    
    const option = {
        backgroundColor: 'transparent',
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                if (params.dataType === 'edge') {
                    const d = params.data;
                    return `<b>${d.source}</b> → <b>${d.target}</b><br/>`
                        + `类型: ${d.relation}<br/>`
                        + `产品: ${d.product}<br/>`
                        + `依赖度: ${d.dependency}/10<br/>`
                        + `可替代性: ${d.substitutability}/10<br/>`
                        + `强势方: ${d.powerText}`;
                }
                const n = params.data;
                let s = `<b>${n.name}</b>`;
                if (n.tierName) s += `<br/>层级: ${n.tierName}`;
                if (n.country) s += `<br/>地区: ${n.country}`;
                // 财务数据
                if (n.stock_price) {
                    s += `<br/>─────────────`;
                    s += `<br/>股价: ¥${Number(n.stock_price).toFixed(2)}`;
                    if (n.pe) s += `<br/>市盈率: ${Number(n.pe).toFixed(1)}x`;
                    if (n.pb) s += `<br/>市净率: ${Number(n.pb).toFixed(2)}x`;
                    if (n.gross_margin) s += `<br/>毛利率: ${Number(n.gross_margin).toFixed(1)}%`;
                    if (n.net_margin) s += `<br/>净利率: ${Number(n.net_margin).toFixed(1)}%`;
                    if (n.roe) s += `<br/>ROE: ${Number(n.roe).toFixed(1)}%`;
                    if (n.revenue) s += `<br/>营收: ${Number(n.revenue).toFixed(1)}亿`;
                    if (n.debt_ratio) s += `<br/>负债率: ${Number(n.debt_ratio).toFixed(1)}%`;
                }
                return s;
            },
            backgroundColor: 'rgba(10, 14, 26, 0.95)',
            borderColor: '#1e293b',
            textStyle: { color: '#e2e8f0', fontSize: 12 }
        },
        series: [{
            type: 'graph',
            layout: useTierLayout ? 'none' : 'force',
            roam: true,
            draggable: !useTierLayout,
            label: {
                show: true,
                position: 'bottom',
                color: '#e2e8f0',
                fontSize: 10
            },
            edgeSymbol: ['none', 'arrow'],
            edgeSymbolSize: [0, 8],
            data: data.nodes,
            links: data.edges,
            force: useTierLayout ? undefined : {
                repulsion: 250,
                gravity: 0.08,
                edgeLength: 100,
                layoutAnimation: true
            },
            emphasis: {
                focus: 'adjacency',
                lineStyle: { width: 4 }
            },
            lineStyle: {
                opacity: 0.7
            }
        }]
    };
    
    currentChart.setOption(option);
}

function getPowerBadge(item) {
    if (item.powerBalance >= 2) return '<span class="power-badge power-up">上游强</span>';
    if (item.powerBalance <= -2) return '<span class="power-badge power-down">下游强</span>';
    return '<span class="power-badge power-eq">均衡</span>';
}

function getExcBadge(item) {
    if (item.isExclusive) return '<span class="exc-badge">独家</span>';
    if (item.isCritical) return '<span class="exc-badge" style="background:#1d3f2e;color:#86efac">关键</span>';
    return '';
}

function getTierBadge(tier) {
    const colors = {0: '#8B4513', 1: '#E74C3C', 2: '#F39C12', 3: '#3498DB', 4: '#9B59B6', 5: '#2ECC71'};
    return `<span class="tier-badge" style="background:${colors[tier] || '#64748b'}20;color:${colors[tier] || '#94a3b8'}">L${tier}</span>`;
}

function getCountryClass(c) {
    if (c.includes('中国') && !c.includes('台湾')) return 'country-tag';
    return 'country-tag';
}

function renderCriticalCards(company) {
    const container = document.getElementById('criticalCards');
    if (company === '全部') {
        let html = '<h3 style="font-size:16px;color:#f8fafc;margin-bottom:12px;padding-left:8px;border-left:3px solid #38bdf8;">各企业供应链风险画像</h3>';
        html += '<div class="critical-cards">';
        for (const [name, s] of Object.entries(criticalStats)) {
            const riskLevel = s.avgDependency > 7 ? 'red' : s.avgDependency > 5 ? 'blue' : 'green';
            html += `<div class="crit-card">
                <div class="name">${name}</div>
                <div class="sub">平均依赖度 ${s.avgDependency} · 上游 ${s.upstreamCount} 下游 ${s.downstreamCount}</div>
                <div class="crit-row"><span class="k">独家/关键供应商</span><span class="v ${riskLevel}">${s.exclusive} / ${s.critical}</span></div>
                <div class="crit-row"><span class="k">上游强势关系</span><span class="v red">${s.strongUpstream}</span></div>
                <div class="crit-row"><span class="k">下游强势关系</span><span class="v blue">${s.strongDownstream}</span></div>
                <div class="crit-bar"><div class="crit-bar-fill" style="width:${s.avgDependency * 10}%;background:${riskLevel === 'red' ? '#f87171' : riskLevel === 'blue' ? '#38bdf8' : '#34d399'}"></div></div>
            </div>`;
        }
        html += '</div>';
        container.innerHTML = html;
    } else {
        const s = criticalStats[company];
        if (!s) { container.innerHTML = ''; return; }
        const riskLevel = s.avgDependency > 7 ? 'red' : s.avgDependency > 5 ? 'blue' : 'green';
        let html = `<h3 style="font-size:16px;color:#f8fafc;margin-bottom:12px;padding-left:8px;border-left:3px solid #38bdf8;">${company} 供应链风险画像</h3>`;
        html += '<div class="critical-cards">';
        html += `<div class="crit-card">
            <div class="name">${company}</div>
            <div class="sub">平均依赖度 ${s.avgDependency} · 上游 ${s.upstreamCount} 下游 ${s.downstreamCount}</div>
            <div class="crit-row"><span class="k">独家供应商</span><span class="v ${riskLevel}">${s.exclusive}</span></div>
            <div class="crit-row"><span class="k">关键供应商</span><span class="v ${riskLevel}">${s.critical}</span></div>
            <div class="crit-row"><span class="k">上游强势关系</span><span class="v red">${s.strongUpstream} (供应商占上风)</span></div>
            <div class="crit-row"><span class="k">下游强势关系</span><span class="v blue">${s.strongDownstream} (核心企业占上风)</span></div>
            <div style="margin-top:8px;font-size:11px;color:#64748b">依赖度越高 + 上游强势越多 = 供应链风险越大</div>
            <div class="crit-bar"><div class="crit-bar-fill" style="width:${s.avgDependency * 10}%;background:${riskLevel === 'red' ? '#f87171' : riskLevel === 'blue' ? '#38bdf8' : '#34d399'}"></div></div>
        </div>`;
        html += '</div>';
        container.innerHTML = html;
    }
}

function renderTables(company) {
    const container = document.getElementById('tablesContainer');
    if (company === '全部') { container.innerHTML = ''; return; }
    
    const data = tableData[company];
    if (!data) return;
    
    let html = `<h3 style="font-size:16px;color:#f8fafc;margin-bottom:12px;padding-left:8px;border-left:3px solid #38bdf8;">${company} 产业链详情 (按依赖度排序)</h3>`;
    html += '<div class="tables-section">';
    
    // Upstream
    html += '<div class="table-panel"><div class="panel-header up">上游供应商 · 谁在卡脖子?</div>';
    html += '<table><thead><tr><th>公司</th><th>层级</th><th>依赖</th><th>强势方</th><th>产品/服务</th></tr></thead><tbody>';
    for (const item of data.upstream) {
        html += `<tr>
            <td>${item.company} ${getExcBadge(item)}</td>
            <td>${getTierBadge(item.tier)}</td>
            <td>${item.dependency}/10</td>
            <td>${getPowerBadge(item)}</td>
            <td>${item.product}</td>
        </tr>`;
    }
    html += '</tbody></table></div>';
    
    // Downstream
    html += '<div class="table-panel"><div class="panel-header down">下游客户 · 谁在买单?</div>';
    html += '<table><thead><tr><th>公司</th><th>层级</th><th>依赖</th><th>强势方</th><th>产品/服务</th></tr></thead><tbody>';
    for (const item of data.downstream) {
        html += `<tr>
            <td>${item.company} ${getExcBadge(item)}</td>
            <td>${getTierBadge(item.tier)}</td>
            <td>${item.dependency}/10</td>
            <td>${getPowerBadge(item)}</td>
            <td>${item.product}</td>
        </tr>`;
    }
    html += '</tbody></table></div>';
    
    html += '</div>';
    container.innerHTML = html;
}

function switchTab(company) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    event.target.classList.add('active');
    document.getElementById('chartTitle').textContent = company === '全部' ? '全部产业链层级图谱' : company + ' 产业链层级图谱';
    renderChart(company);
    renderCriticalCards(company);
    renderTables(company);
    renderFinancialTable();
}

renderChart('全部');
renderCriticalCards('全部');
renderFinancialTable();

window.addEventListener('resize', () => {
    if (currentChart) currentChart.resize();
});
</script>
</body>
</html>'''

with open('/Users/chriscai/WorkBuddy/20260419032853/supply_chain_viz/index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Tier-based visualization generated successfully")
