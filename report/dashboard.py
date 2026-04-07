"""
dashboard.py

Reporting Module
Takes the final JSON summary dictionary from the pipeline and renders
a beautiful, self-contained HTML dashboard using Jinja2.

Features dynamic, glassmorphic UI matching modern premium web aesthetics.
"""

import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
from jinja2 import Template

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>eDNA-Analyzer Dashboard</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-color: #0b0f19;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent-glow: #00f2fe;
            --primary: #4facfe;
            --success: #00ff87;
            --warning: #ffb86c;
            --danger: #ff4757;
        }
        
        body {
            font-family: 'Outfit', -apple-system, sans-serif;
            background: linear-gradient(135deg, var(--bg-color) 0%, #172033 100%);
            background-attachment: fixed;
            color: var(--text-main);
            margin: 0;
            padding: 2rem;
            line-height: 1.6;
        }

        /* Abstract Background Decor */
        .bg-orb-1 {
            position: fixed; top: -10%; left: -10%; width: 40vw; height: 40vw;
            background: radial-gradient(circle, rgba(79,172,254,0.15) 0%, transparent 60%);
            z-index: -1;
        }
        .bg-orb-2 {
            position: fixed; bottom: -20%; right: -10%; width: 50vw; height: 50vw;
            background: radial-gradient(circle, rgba(0,255,135,0.08) 0%, transparent 60%);
            z-index: -1;
        }
        
        .header { text-align: center; margin-bottom: 4rem; position: relative; }
        
        h1 { 
            font-size: 3.5rem; 
            font-weight: 800; 
            margin: 0;
            background: linear-gradient(to right, #4facfe 0%, #00f2fe 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            text-shadow: 0 0 20px rgba(79,172,254,0.3);
        }
        
        .header p { 
            color: var(--text-muted); 
            font-size: 1.2rem; 
            font-weight: 300;
            letter-spacing: 2px;
            text-transform: uppercase;
        }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
            gap: 2rem;
            max-width: 1400px;
            margin: 0 auto 2rem auto;
        }
        
        /* Glassmorphism Cards */
        .card {
            background: rgba(22, 30, 46, 0.4);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
            border-radius: 20px;
            padding: 2rem;
            transition: transform 0.3s ease, box-shadow 0.3s ease, border-color 0.3s ease;
            position: relative;
            overflow: hidden;
        }

        .card::before {
            content: '';
            position: absolute; top: 0; left: 0; width: 100%; height: 3px;
            background: linear-gradient(to right, transparent, rgba(255,255,255,0.1), transparent);
        }
        
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 40px 0 rgba(0, 0, 0, 0.4);
            border-color: rgba(255, 255, 255, 0.15);
        }
        
        .card h3 { 
            margin-top: 0; 
            font-weight: 600;
            font-size: 1.4rem;
            color: white;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            border-bottom: 1px solid rgba(255,255,255,0.05); 
            padding-bottom: 1rem; 
        }
        
        .metrics-row {
            display: flex; justify-content: space-between; align-items: flex-end;
            margin: 1.5rem 0;
        }
        
        .metric-block {
            display: flex; flex-direction: column; align-items: flex-start;
        }
        .metric-value { 
            font-family: 'JetBrains Mono', monospace;
            font-size: 3rem; 
            font-weight: 700; 
            line-height: 1;
            background: linear-gradient(135deg, #fff 0%, #a5b4fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .metric-label { 
            color: var(--text-muted); 
            font-size: 0.8rem; 
            text-transform: uppercase; 
            letter-spacing: 0.1em; 
            margin-top: 0.5rem;
        }
        
        .badge {
            display: inline-flex;
            align-items: center; justify-content: center;
            padding: 0.4rem 1rem;
            border-radius: 9999px;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 1px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        }
        .badge-GREEN, .badge-HEALTHY { 
            background: rgba(0, 255, 135, 0.15); 
            color: var(--success); 
            border: 1px solid rgba(0, 255, 135, 0.3);
        }
        .badge-YELLOW, .badge-DECLINING { 
            background: rgba(255, 184, 108, 0.15); 
            color: var(--warning); 
            border: 1px solid rgba(255, 184, 108, 0.3);
        }
        .badge-RED, .badge-DEPLETED { 
            background: rgba(255, 71, 87, 0.15); 
            color: var(--danger); 
            border: 1px solid rgba(255, 71, 87, 0.3);
        }
        
        table { width: 100%; border-collapse: collapse; margin-top: 1.5rem; }
        th, td { padding: 1rem 0.5rem; text-align: left; border-bottom: 1px solid rgba(255,255,255,0.05); }
        th { color: var(--text-muted); font-weight: 600; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 1px;}
        tr:last-child td { border-bottom: none; }
        
        .table-row:hover { background: rgba(255,255,255,0.02); }
        
        .score-display {
            font-family: 'JetBrains Mono', monospace;
            font-size: 5rem; 
            font-weight: 800; 
            margin: 1rem 0;
            background: linear-gradient(135deg, currentColor 0%, rgba(255,255,255,0.5) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .plot-container { width: 100%; text-align: center; margin-top: 1rem; }
        .plot-container img { max-width: 100%; height: auto; border-radius: 12px; }
        
        /* Scrollbar */
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: rgba(0,0,0,0.1); }
        ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 10px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.3); }

    </style>
</head>
<body>
    <div class="bg-orb-1"></div>
    <div class="bg-orb-2"></div>

    <div class="header">
        <h1>eDNA-Analyzer</h1>
        <p>Premium Marine Biodiversity Dashboard</p>
    </div>

    <div class="grid">
        <!-- Dashboard Summary -->
        <div class="card">
            <h3>&#128202; Pipeline Summary</h3>
            <div class="metrics-row">
                <div class="metric-block">
                    <div class="metric-value">{{ total_reads }}</div>
                    <div class="metric-label">Total Reads Analyzed</div>
                </div>
                <div class="metric-block" style="text-align: right; align-items: flex-end;">
                    <div class="metric-value" style="background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%); -webkit-background-clip: text;">{{ novel_clusters }}</div>
                    <div class="metric-label" style="color: var(--accent-glow);">Novel Clusters</div>
                </div>
            </div>
            
            <h4 style="margin-top: 2rem; color: var(--text-muted); text-transform: uppercase;">Diversity Indexes</h4>
            <table>
                <tr class="table-row"><td>Shannon Diversity &alpha;</td><td style="text-align: right; font-family: 'JetBrains Mono';"><b>{{ shannon | round(2) }}</b></td></tr>
                <tr class="table-row"><td>Simpson Index</td><td style="text-align: right; font-family: 'JetBrains Mono';"><b>{{ simpson | round(3) }}</b></td></tr>
                <tr class="table-row"><td>Novelty Index</td><td style="text-align: right; font-family: 'JetBrains Mono';"><b>{{ novelty | round(4) }}</b></td></tr>
            </table>
        </div>

        <!-- Reef Health Score -->
        <div class="card" style="text-align: center; display: flex; flex-direction: column; align-items: center; justify-content: center;">
            <h3 style="width: 100%; border-bottom: none; justify-content: center;">&#127811; Reef Health Score</h3>
            {% set base_class = 'badge-GREEN' %}
            {% set text_color = 'var(--success)' %}
            {% if reef.score_0_to_100 < 40 %}
                {% set base_class = 'badge-RED' %}
                {% set text_color = 'var(--danger)' %}
            {% elif reef.score_0_to_100 < 70 %}
                {% set base_class = 'badge-YELLOW' %}
                {% set text_color = 'var(--warning)' %}
            {% endif %}
            
            <div class="score-display" style="color: {{ text_color }};">
                {{ reef.score_0_to_100 }}
            </div>
            <div class="badge {{ base_class }}">{{ reef.status }}</div>
            
            <table style="margin-top: 2rem; text-align: left; width: 80%;">
                <tr class="table-row"><td style="color:var(--text-muted)">Diversity Contribution</td><td style="text-align: right; color:var(--success);">+{{ reef.metrics.diversity_contribution }}</td></tr>
                <tr class="table-row"><td style="color:var(--text-muted)">Stressor Penalty</td><td style="text-align: right; color: var(--danger);">-{{ reef.metrics.stressor_penalty_deduction }}</td></tr>
            </table>
        </div>
    </div>

    <div class="grid">
        <!-- HAB Warning -->
        <div class="card">
            <h3>&#9888;&#65039; Harmful Algal Bloom Alert</h3>
            <div style="margin: 1rem 0 2rem 0;">
                <span class="badge badge-{{ hab.alert_level }}" style="padding: 0.6rem 1.5rem; font-size: 1rem;">{{ hab.alert_level }} ALERT</span>
            </div>
            {% if hab.flagged_species %}
            <div style="max-height: 250px; overflow-y: auto;">
                <table>
                    <tr><th>Species</th><th>Est. %</th><th>Risk</th></tr>
                    {% for sp in hab.flagged_species %}
                    <tr class="table-row">
                        <td style="font-style: italic;">{{ sp.species | replace('_', ' ') }}</td>
                        <td style="font-family: 'JetBrains Mono';">{{ sp.percentage }}%</td>
                        <td><span class="badge badge-{{ sp.risk_level }}" style="font-size:0.7rem; padding: 0.2rem 0.6rem">{{ sp.risk_level }}</span></td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
            {% else %}
            <div style="display:flex; align-items:center; justify-content:center; height: 150px; flex-direction:column; color:var(--text-muted); font-style: italic;">
                <p>All target taxa are within safe limits.</p>
            </div>
            {% endif %}
        </div>

        <!-- Fisheries Health -->
        <div class="card">
            <h3>&#128031; Fisheries Stock Health</h3>
            <div style="max-height: 300px; overflow-y: auto; overflow-x: auto;">
                <table>
                    <tr><th>Species</th><th>Count/Exp</th><th>Status</th></tr>
                    {% for sp, data in fisheries.stocks.items() %}
                    <tr class="table-row">
                        <td style="font-style: italic;">{{ sp | replace('_', ' ') }}</td>
                        <td style="font-family: 'JetBrains Mono';">{{ data.current_count }}/{{ data.baseline_expected }}</td>
                        <td>
                            {% if 'DECLINING' in data.status %}
                                <span class="badge badge-DECLINING" style="font-size:0.6rem;">DECLINING</span>
                            {% elif 'DEPLETED' in data.status %}
                                <span class="badge badge-DEPLETED" style="font-size:0.6rem;">DEPLETED</span>
                            {% else %}
                                <span class="badge badge-HEALTHY" style="font-size:0.6rem;">HEALTHY</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </div>

    <div class="grid">
        <!-- Bioprospecting Targets -->
        <div class="card">
            <h3>&#128300; Bioprospecting Highlights</h3>
            <p style="color:var(--text-muted);">Station Commercial Potential: <b style="color:var(--success); font-family: 'JetBrains Mono'; text-transform: uppercase;">{{ bioprospecting.potential_rating }}</b></p>
            <div style="max-height: 250px; overflow-y: auto;">
                <table>
                    <tr><th>Cluster ID</th><th>Size</th><th>Nearest Taxon</th></tr>
                    {% for cluster in bioprospecting.target_clusters %}
                    <tr class="table-row">
                        <td style="font-family: 'JetBrains Mono';">{{ cluster.id }}</td>
                        <td style="font-family: 'JetBrains Mono';">{{ cluster.size }}</td>
                        <td style="color: var(--text-muted); font-size: 0.85rem;"><i>{{ cluster.nearest_relative }}</i></td>
                    </tr>
                    {% else %}
                    <tr><td colspan="3" style="text-align: center; color: var(--text-muted);">No robust novel clusters found</td></tr>
                    {% endfor %}
                </table>
            </div>
        </div>

        <!-- Abundance Plot -->
        <div class="card">
            <h3>&#128200; Community Composition Details</h3>
            <div class="plot-container">
                <img src="data:image/svg+xml;base64,{{ abundance_plot_b64 }}" alt="Abundance Plot" style="box-shadow: 0 4px 20px rgba(0,0,0,0.3);">
            </div>
        </div>
    </div>
    
    {% if mpa %}
    <div class="grid">
        <div class="card" style="grid-column: 1 / -1; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;">
            <div>
                <h3>&#128737;&#65039; MPA Effectiveness Review</h3>
                <p style="color:var(--text-muted); max-width:400px;">Comparing community variance between Inner and Outer Marine Protection Area stations.</p>
            </div>
            <div style="display: flex; gap: 4rem; align-items: center; flex-wrap: wrap;">
                <div style="text-align: center;">
                    <div class="metric-value">{{ mpa.bray_curtis_dissimilarity }}</div>
                    <div class="metric-label">Bray-Curtis Dissimilarity</div>
                </div>
                <div style="text-align: right;">
                    <p style="margin: 0.2rem;">Shannon Inner: <b style="font-family: 'JetBrains Mono';">{{ mpa.shannon_inside }}</b></p>
                    <p style="margin: 0.2rem;">Shannon Outer: <b style="font-family: 'JetBrains Mono';">{{ mpa.shannon_outside }}</b></p>
                    <div style="margin-top: 1rem;"><span class="badge badge-HEALTHY" style="border-width: 0; background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); color: #000;">{{ mpa.effectiveness_status }}</span></div>
                </div>
            </div>
        </div>
    </div>
    {% endif %}

</body>
</html>
"""

def create_abundance_plot(abundance_dict: dict) -> str:
    """Generates a top-10 abundance bar plot and returns it as a base64 SVG string."""
    plt.style.use('dark_background')
    
    # Enable slightly transparent figure background matching our glass theme
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)
    
    sorted_items = sorted(abundance_dict.items(), key=lambda x: x[1], reverse=True)[:10]
    if not sorted_items:
        return ""
        
    labels = [k.replace('_', ' ') for k, v in sorted_items]
    values = [v for k, v in sorted_items]
    
    sns.barplot(x=values, y=labels, ax=ax, color='#00f2fe', alpha=0.9, width=0.6, edgecolor='white', linewidth=0.5)
    ax.set_xlabel('Read Count', color='#94a3b8')
    ax.set_title('Top 10 Taxa Abundance', color='#f8fafc', weight='bold')
    ax.tick_params(colors='#94a3b8', labelsize=9)
    for spine in ax.spines.values():
        spine.set_edgecolor((1.0, 1.0, 1.0, 0.1))
        
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="svg", transparent=True, bbox_inches='tight')
    plt.close(fig)
    
    buf.seek(0)
    b64_str = base64.b64encode(buf.read()).decode('utf-8')
    return b64_str

def generate_dashboard(result_payload: dict, output_path: str = "outputs/dashboard.html"):
    template = Template(HTML_TEMPLATE)
    
    plot_b64 = create_abundance_plot(result_payload.get("species_abundance", {}))
    
    html_content = template.render(
        total_reads=result_payload.get("total_reads", 0),
        known_species_count=result_payload.get("known_species_count", 0),
        novel_clusters=result_payload.get("novel_clusters_count", 0),
        
        shannon=result_payload.get("diversity", {}).get("shannon", 0),
        simpson=result_payload.get("diversity", {}).get("simpson", 0),
        novelty=result_payload.get("diversity", {}).get("novelty_index", 0),
        
        reef=result_payload.get("reef_health", {}),
        hab=result_payload.get("hab_warning", {}),
        fisheries=result_payload.get("fisheries", {}),
        bioprospecting=result_payload.get("bioprospecting", {}),
        mpa=result_payload.get("mpa_monitor", None),
        
        abundance_plot_b64=plot_b64
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
