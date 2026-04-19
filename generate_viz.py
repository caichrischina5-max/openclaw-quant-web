import sqlite3
import json

conn = sqlite3.connect('/Users/chriscai/WorkBuddy/20260419032853/supply_chain_db/supply_chain.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# 获取核心企业
cur.execute("SELECT * FROM core_companies ORDER BY market_cap_trillion DESC")
core_companies = [dict(row) for row in cur.fetchall()]

# 获取所有公司
cur.execute("SELECT * FROM companies")
all_companies = {row['name']: dict(row) for row in cur.fetchall()}

# 获取所有关系
cur.execute("SELECT * FROM supply_chain_relations")
all_relations = [dict(row) for row in cur.fetchall()]

# 按核心企业分组的关系
cur.execute("SELECT core_company, relation_type, COUNT(*) as cnt FROM supply_chain_relations GROUP BY core_company, relation_type")
rel_stats_raw = cur.fetchall()
rel_stats = {}
for row in rel_stats_raw:
    cc = row['core_company']
    rt = row['relation_type']
    if cc not in rel_stats:
        rel_stats[cc] = {}
    rel_stats[cc][rt] = row['cnt']

# 国家统计
cur.execute("SELECT country, COUNT(*) as cnt FROM companies WHERE company_type != 'core' GROUP BY country ORDER BY cnt DESC")
country_stats = [dict(row) for row in cur.fetchall()]

# sector统计
cur.execute("SELECT sector, COUNT(*) as cnt FROM companies WHERE company_type != 'core' GROUP BY sector ORDER BY cnt DESC LIMIT 15")
sector_stats = [dict(row) for row in cur.fetchall()]

conn.close()

# 构建图数据
core_names = [c['name'] for c in core_companies]

# 为每个核心企业构建节点和边
graph_data = {}
for cc in core_names:
    nodes = []
    edges = []
    node_set = set()
    
    # 添加核心节点
    core_color = {
        'SpaceX': '#FF6B6B', 'NVIDIA': '#76B900', 'Google': '#4285F4',
        'Meta': '#0668E1', 'Apple': '#555555', 'Tesla': '#CC0000',
        '阿里巴巴': '#FF6600', '腾讯': '#0052D9', '百度': '#2932E1'
    }
    
    nodes.append({
        'id': cc,
        'name': cc,
        'category': 'core',
        'symbolSize': 60,
        'itemStyle': {'color': core_color.get(cc, '#999')}
    })
    node_set.add(cc)
    
    for rel in all_relations:
        if rel['core_company'] != cc:
            continue
        from_c = rel['from_company']
        to_c = rel['to_company']
        
        if from_c not in node_set:
            is_cn = all_companies.get(from_c, {}).get('country', '') in ['中国', '中国台湾']
            color = '#E74C3C' if is_cn else '#3498DB'
            nodes.append({
                'id': from_c,
                'name': from_c,
                'category': rel['relation_type'],
                'symbolSize': 25,
                'itemStyle': {'color': color}
            })
            node_set.add(from_c)
        
        edges.append({
            'source': from_c,
            'target': to_c,
            'relation': rel['relation_type'],
            'product': rel['product_service']
        })
    
    graph_data[cc] = {'nodes': nodes, 'edges': edges}

# 全部数据的图
all_nodes = []
all_edges = []
node_set = set()
for rel in all_relations:
    from_c = rel['from_company']
    to_c = rel['to_company']
    cc = rel['core_company']
    
    if from_c not in node_set:
        is_core = from_c in core_names
        is_cn = all_companies.get(from_c, {}).get('country', '') in ['中国', '中国台湾']
        if is_core:
            color = core_color.get(from_c, '#999')
            size = 50
        else:
            color = '#E74C3C' if is_cn else '#3498DB'
            size = 18
        all_nodes.append({
            'id': from_c,
            'name': from_c,
            'category': 'core' if is_core else rel['relation_type'],
            'symbolSize': size,
            'itemStyle': {'color': color}
        })
        node_set.add(from_c)
    
    all_edges.append({
        'source': from_c,
        'target': to_c,
        'relation': rel['relation_type'],
        'product': rel['product_service']
    })

graph_data['全部'] = {'nodes': all_nodes, 'edges': all_edges}

# 准备详细表格数据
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
            'country': all_companies.get(rel['from_company'], {}).get('country', '-')
        }
        if rel['relation_type'] == 'upstream':
            upstream.append(item)
        else:
            downstream.append(item)
    table_data[cc] = {'upstream': upstream, 'downstream': downstream}

# 生成HTML
html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>全球科技巨头产业链图谱</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Hiragino Sans GB', sans-serif; background: #0f172a; color: #e2e8f0; }}
.header {{ background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%); padding: 30px; text-align: center; border-bottom: 1px solid #334155; }}
.header h1 {{ font-size: 28px; color: #f8fafc; margin-bottom: 8px; }}
.header p {{ color: #94a3b8; font-size: 14px; }}
.stats-bar {{ display: flex; justify-content: center; gap: 40px; padding: 20px; background: #1e293b; flex-wrap: wrap; }}
.stat-item {{ text-align: center; }}
.stat-item .num {{ font-size: 28px; font-weight: bold; color: #38bdf8; }}
.stat-item .label {{ font-size: 12px; color: #94a3b8; margin-top: 4px; }}
.container {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}
.core-cards {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; margin-bottom: 24px; }}
.core-card {{ background: #1e293b; border-radius: 12px; padding: 20px; border: 1px solid #334155; transition: transform 0.2s; cursor: pointer; }}
.core-card:hover {{ transform: translateY(-4px); border-color: #38bdf8; }}
.core-card .name {{ font-size: 18px; font-weight: bold; color: #f8fafc; margin-bottom: 4px; }}
.core-card .ticker {{ font-size: 12px; color: #64748b; }}
.core-card .cap {{ font-size: 24px; font-weight: bold; color: #38bdf8; margin: 10px 0; }}
.core-card .sector {{ font-size: 12px; color: #94a3b8; background: #334155; padding: 4px 10px; border-radius: 12px; display: inline-block; }}
.core-card .rel-count {{ display: flex; gap: 12px; margin-top: 12px; font-size: 12px; }}
.core-card .rel-count span {{ color: #94a3b8; }}
.core-card .rel-count .up {{ color: #f87171; }}
.core-card .rel-count .down {{ color: #34d399; }}
.tabs {{ display: flex; gap: 8px; margin-bottom: 20px; flex-wrap: wrap; }}
.tab {{ padding: 10px 20px; border-radius: 8px; background: #1e293b; border: 1px solid #334155; color: #94a3b8; cursor: pointer; font-size: 14px; transition: all 0.2s; }}
.tab.active {{ background: #38bdf8; color: #0f172a; border-color: #38bdf8; font-weight: bold; }}
.tab:hover:not(.active) {{ border-color: #64748b; color: #e2e8f0; }}
.chart-container {{ background: #1e293b; border-radius: 12px; border: 1px solid #334155; padding: 16px; margin-bottom: 24px; height: 700px; }}
.chart-title {{ font-size: 16px; font-weight: bold; color: #f8fafc; margin-bottom: 12px; padding-left: 8px; border-left: 3px solid #38bdf8; }}
#networkChart {{ width: 100%; height: 640px; }}
.tables-section {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 24px; }}
@media (max-width: 900px) {{ .tables-section {{ grid-template-columns: 1fr; }} }}
.table-panel {{ background: #1e293b; border-radius: 12px; border: 1px solid #334155; overflow: hidden; }}
.table-panel .panel-header {{ padding: 16px; font-size: 15px; font-weight: bold; color: #f8fafc; background: #252f47; }}
.table-panel .panel-header.up {{ border-bottom: 2px solid #f87171; }}
.table-panel .panel-header.down {{ border-bottom: 2px solid #34d399; }}
table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
th {{ background: #1a2332; color: #94a3b8; padding: 10px 12px; text-align: left; font-weight: 500; }}
td {{ padding: 10px 12px; border-bottom: 1px solid #2d3748; color: #cbd5e1; }}
tr:hover td {{ background: #252f47; }}
.country-tag {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; }}
.cn {{ background: #7f1d1d; color: #fca5a5; }}
.us {{ background: #1e3a5f; color: #93c5fd; }}
.tw {{ background: #3f2e18; color: #fcd34d; }}
.kr {{ background: #1a3f2a; color: #86efac; }}
.jp {{ background: #3f1840; color: #f0abfc; }}
.other {{ background: #374151; color: #d1d5db; }}
.stats-section {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 24px; }}
@media (max-width: 900px) {{ .stats-section {{ grid-template-columns: 1fr; }} }}
.stats-panel {{ background: #1e293b; border-radius: 12px; border: 1px solid #334155; padding: 16px; }}
.stats-panel h3 {{ font-size: 15px; color: #f8fafc; margin-bottom: 12px; padding-left: 8px; border-left: 3px solid #38bdf8; }}
.bar-item {{ display: flex; align-items: center; margin-bottom: 10px; }}
.bar-label {{ width: 80px; font-size: 12px; color: #94a3b8; text-align: right; margin-right: 10px; flex-shrink: 0; }}
.bar-track {{ flex: 1; height: 20px; background: #252f47; border-radius: 4px; overflow: hidden; position: relative; }}
.bar-fill {{ height: 100%; border-radius: 4px; transition: width 0.5s; }}
.bar-value {{ position: absolute; right: 6px; top: 50%; transform: translateY(-50%); font-size: 11px; color: #e2e8f0; }}
.legend {{ display: flex; gap: 20px; justify-content: center; margin-bottom: 16px; font-size: 12px; flex-wrap: wrap; }}
.legend-item {{ display: flex; align-items: center; gap: 6px; }}
.legend-dot {{ width: 12px; height: 12px; border-radius: 50%; }}
.footer {{ text-align: center; padding: 20px; color: #64748b; font-size: 12px; border-top: 1px solid #334155; }}
</style>
</head>
<body>
<div class="header">
<h1>🌐 全球科技巨头产业链图谱</h1>
<p>覆盖 SpaceX · NVIDIA · Google · Meta · Apple · Tesla · 阿里 · 腾讯 · 百度 等9家核心企业</p>
</div>

<div class="stats-bar">
<div class="stat-item"><div class="num">9</div><div class="label">核心企业</div></div>
<div class="stat-item"><div class="num">161</div><div class="label">关联公司</div></div>
<div class="stat-item"><div class="num">206</div><div class="label">供应链关系</div></div>
<div class="stat-item"><div class="num">55</div><div class="label">中国供应商</div></div>
<div class="stat-item"><div class="num">35</div><div class="label">美国供应商</div></div>
</div>

<div class="container">
<div class="core-cards">
'''

for c in core_companies:
    cap_str = f"${c['market_cap_trillion']:.2f}T" if c['market_cap_trillion'] >= 1 else f"${c['market_cap_trillion']*1000:.0f}B"
    up_cnt = rel_stats.get(c['name'], {}).get('upstream', 0)
    down_cnt = rel_stats.get(c['name'], {}).get('downstream', 0)
    ticker = c['ticker'] or 'Private'
    html += f'''<div class="core-card" onclick="switchTab('{c['name']}')">
<div class="name">{c['name']}</div>
<div class="ticker">{ticker} · {c['exchange'] or '-'}</div>
<div class="cap">{cap_str}</div>
<div class="sector">{c['sector']}</div>
<div class="rel-count">
<span class="up">↑ 上游 {up_cnt}</span>
<span class="down">↓ 下游 {down_cnt}</span>
</div>
</div>'''

html += '''</div>

<div class="tabs">
<div class="tab active" onclick="switchTab('全部')">全部图谱</div>
'''
for c in core_companies:
    html += f'<div class="tab" onclick="switchTab(\'{c["name"]}\')">{c["name"]}</div>'
html += '''</div>

<div class="chart-container">
<div class="chart-title" id="chartTitle">全部产业链图谱</div>
<div class="legend">
<div class="legend-item"><div class="legend-dot" style="background:#E74C3C"></div><span>中国/中国台湾</span></div>
<div class="legend-item"><div class="legend-dot" style="background:#3498DB"></div><span>美国/其他</span></div>
<div class="legend-item"><div class="legend-dot" style="background:#fbbf24"></div><span>核心企业</span></div>
</div>
<div id="networkChart"></div>
</div>

<div class="stats-section">
<div class="stats-panel">
<h3>按国家/地区分布</h3>
'''

max_cnt = max([s['cnt'] for s in country_stats]) if country_stats else 1
colors = ['#E74C3C', '#3498DB', '#fbbf24', '#10b981', '#a855f7', '#f97316', '#06b6d4', '#84cc16']
for i, s in enumerate(country_stats):
    pct = s['cnt'] / max_cnt * 100
    html += f'''<div class="bar-item">
<div class="bar-label">{s['country']}</div>
<div class="bar-track">
<div class="bar-fill" style="width:{pct}%;background:{colors[i % len(colors)]}"></div>
<div class="bar-value">{s['cnt']}</div>
</div>
</div>'''

html += '''</div>
<div class="stats-panel">
<h3>按行业分布 (TOP15)</h3>
'''
for i, s in enumerate(sector_stats):
    pct = s['cnt'] / max([x['cnt'] for x in sector_stats]) * 100
    html += f'''<div class="bar-item">
<div class="bar-label">{s['sector']}</div>
<div class="bar-track">
<div class="bar-fill" style="width:{pct}%;background:{colors[i % len(colors)]}"></div>
<div class="bar-value">{s['cnt']}</div>
</div>
</div>'''

html += '''</div>
</div>

<div id="tablesContainer">
</div>

</div>

<div class="footer">
<p>数据来源：公开资料整理 · 市值数据截至2025年 · 仅供研究参考</p>
</div>

<script>
const graphData = ''' + json.dumps(graph_data, ensure_ascii=False) + ''';
const tableData = ''' + json.dumps(table_data, ensure_ascii=False) + ''';
const coreNames = ''' + json.dumps(core_names, ensure_ascii=False) + ''';

let currentChart = null;

function getCountryClass(country) {
    if (country.includes('中国') && !country.includes('台湾')) return 'cn';
    if (country.includes('台湾')) return 'tw';
    if (country.includes('美国')) return 'us';
    if (country.includes('韩国')) return 'kr';
    if (country.includes('日本')) return 'jp';
    return 'other';
}

function renderChart(company) {
    const dom = document.getElementById('networkChart');
    if (currentChart) currentChart.dispose();
    currentChart = echarts.init(dom);
    
    const data = graphData[company] || graphData['全部'];
    
    const option = {
        backgroundColor: 'transparent',
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                if (params.dataType === 'edge') {
                    return `<b>${params.data.source}</b> → <b>${params.data.target}</b><br/>类型: ${params.data.relation === 'upstream' ? '上游供应' : '下游客户'}<br/>产品: ${params.data.product}`;
                }
                return `<b>${params.data.name}</b><br/>类型: ${params.data.category === 'core' ? '核心企业' : params.data.category === 'upstream' ? '上游供应商' : '下游客户'}`;
            },
            backgroundColor: 'rgba(30, 41, 59, 0.95)',
            borderColor: '#334155',
            textStyle: { color: '#e2e8f0' }
        },
        series: [{
            type: 'graph',
            layout: 'force',
            roam: true,
            draggable: true,
            label: {
                show: true,
                position: 'right',
                color: '#e2e8f0',
                fontSize: 11
            },
            edgeSymbol: ['circle', 'arrow'],
            edgeSymbolSize: [4, 10],
            data: data.nodes,
            links: data.edges.map(e => ({
                source: e.source,
                target: e.target,
                relation: e.relation,
                product: e.product,
                lineStyle: {
                    color: e.relation === 'upstream' ? '#f87171' : '#34d399',
                    width: 1.5,
                    curveness: 0.1
                }
            })),
            force: {
                repulsion: 300,
                gravity: 0.1,
                edgeLength: 120,
                layoutAnimation: true
            },
            emphasis: {
                focus: 'adjacency',
                lineStyle: { width: 3 }
            }
        }]
    };
    
    currentChart.setOption(option);
}

function renderTables(company) {
    const container = document.getElementById('tablesContainer');
    if (company === '全部') {
        container.innerHTML = '';
        return;
    }
    
    const data = tableData[company];
    if (!data) return;
    
    let html = `<h3 style="font-size:18px;color:#f8fafc;margin-bottom:16px;padding-left:8px;border-left:3px solid #38bdf8;">${company} 产业链详情</h3>`;
    html += '<div class="tables-section">';
    
    // Upstream
    html += '<div class="table-panel"><div class="panel-header up">上游供应商</div><table><thead><tr><th>公司</th><th>国家/地区</th><th>产品/服务</th></tr></thead><tbody>';
    for (const item of data.upstream) {
        const cls = getCountryClass(item.country);
        html += `<tr><td>${item.company}</td><td><span class="country-tag ${cls}">${item.country}</span></td><td>${item.product}</td></tr>`;
    }
    html += '</tbody></table></div>';
    
    // Downstream
    html += '<div class="table-panel"><div class="panel-header down">下游客户</div><table><thead><tr><th>公司</th><th>国家/地区</th><th>产品/服务</th></tr></thead><tbody>';
    for (const item of data.downstream) {
        const cls = getCountryClass(item.country);
        html += `<tr><td>${item.company}</td><td><span class="country-tag ${cls}">${item.country}</span></td><td>${item.product}</td></tr>`;
    }
    html += '</tbody></table></div>';
    
    html += '</div>';
    container.innerHTML = html;
}

function switchTab(company) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    event.target.classList.add('active');
    document.getElementById('chartTitle').textContent = company === '全部' ? '全部产业链图谱' : company + ' 产业链图谱';
    renderChart(company);
    renderTables(company);
}

renderChart('全部');

window.addEventListener('resize', () => {
    if (currentChart) currentChart.resize();
});
</script>
</body>
</html>'''

with open('/Users/chriscai/WorkBuddy/20260419032853/supply_chain_viz/index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Visualization generated: /Users/chriscai/WorkBuddy/20260419032853/supply_chain_viz/index.html")
