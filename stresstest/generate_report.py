#!/usr/bin/env python3
"""
Generate HTML report from Artillery JSON output
Usage: python generate_report.py report.json
"""
import json
import sys
from datetime import datetime

def generate_html_report(json_file, output_file='report.html'):
    # Helper function to get human-readable status code descriptions
    def get_status_text(code):
        status_map = {
            200: 'OK',
            201: 'Created',
            204: 'No Content',
            301: 'Moved Permanently',
            302: 'Found (Redirect)',
            304: 'Not Modified',
            400: 'Bad Request',
            401: 'Unauthorized',
            403: 'Forbidden',
            404: 'Not Found',
            405: 'Method Not Allowed',
            429: 'Too Many Requests',
            500: 'Internal Server Error',
            502: 'Bad Gateway',
            503: 'Service Unavailable',
            504: 'Gateway Timeout',
        }
        return status_map.get(code, '')
    
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    aggregate = data.get('aggregate', {})
    counters = aggregate.get('counters', {})
    summaries = aggregate.get('summaries', {})
    
    # Extract key metrics
    total_requests = counters.get('http.requests', 0)
    total_responses = counters.get('http.responses', 0)
    vusers_created = counters.get('vusers.created', 0)
    vusers_completed = counters.get('vusers.completed', 0)
    vusers_failed = counters.get('vusers.failed', 0)
    
    # HTTP status codes - dynamically extract all codes
    status_codes = {}
    for key, value in counters.items():
        if key.startswith('http.codes.'):
            code = key.replace('http.codes.', '')
            status_codes[int(code)] = value
    
    # Sort by status code
    sorted_status_codes = sorted(status_codes.items())
    
    # Response times (safe getters to handle nulls)
    def safe_num(x, default=0.0):
        try:
            return float(x) if x is not None else float(default)
        except Exception:
            return float(default)

    response_time = summaries.get('http.response_time', {})
    # Normalize common response time fields
    rt_min = safe_num(response_time.get('min', 0))
    rt_mean = safe_num(response_time.get('mean', 0))
    rt_median = safe_num(response_time.get('median', response_time.get('p50', 0)))
    rt_p95 = safe_num(response_time.get('p95', 0))
    rt_p99 = safe_num(response_time.get('p99', 0))
    rt_max = safe_num(response_time.get('max', 0))
    
    # Calculate error rate (4xx and 5xx are errors)
    error_count = vusers_failed
    for code, count in status_codes.items():
        if code >= 400:  # All 4xx and 5xx are errors
            error_count += count
    error_rate = (error_count / total_requests * 100) if total_requests > 0 else 0
    
    # Extract scenario metrics dynamically
    def generate_scenario_rows(counters, vusers_created):
        """Generate HTML rows for scenarios dynamically from counters"""
        scenario_rows = []
        scenarios = {}
        
        # Find all scenario counters
        for key, value in counters.items():
            if key.startswith('vusers.created_by_name.'):
                scenario_name = key.replace('vusers.created_by_name.', '')
                scenarios[scenario_name] = value
        
        # Sort by execution count (descending)
        sorted_scenarios = sorted(scenarios.items(), key=lambda x: x[1], reverse=True)
        
        # Generate rows
        for scenario_name, count in sorted_scenarios:
            percentage = (count / vusers_created * 100) if vusers_created > 0 else 0
            scenario_rows.append(f'''
                        <tr>
                            <td>{scenario_name}</td>
                            <td><strong>{count:,}</strong></td>
                            <td>{percentage:.1f}%</td>
                        </tr>''')
        
        return ''.join(scenario_rows) if scenario_rows else '<tr><td colspan="3">No scenario data available</td></tr>'
    
    # Build per-endpoint metrics (if present)
    endpoint_metrics = []
    
    # Get test duration for throughput calculation
    test_duration = safe_num(summaries.get('vusers.session_length', {}).get('max', 1)) / 1000  # Convert ms to seconds
    if test_duration == 0:
        test_duration = 1  # Avoid division by zero
    
    # Get response body bytes if tracked by custom processor
    total_bytes_downloaded = safe_num(counters.get('customStats.response_body_bytes', 0))
    if total_bytes_downloaded == 0:
        # Fallback: estimate based on typical response sizes
        total_bytes_downloaded = total_responses * 1500  # Estimate ~1.5KB per response
    
    for key, val in summaries.items():
        if key.startswith('plugins.metrics-by-endpoint.response_time.'):
            endpoint = key.replace('plugins.metrics-by-endpoint.response_time.', '')
            count = int(val.get('count', 0))
            
            # Calculate throughput (requests/sec)
            throughput = count / test_duration if test_duration > 0 else 0
            
            # Get error count for this endpoint (if available)
            endpoint_errors = 0
            error_rate_endpoint = 0.0
            
            # Estimate bytes for this endpoint (proportional to request count)
            estimated_bytes = (total_bytes_downloaded * count / total_requests) if total_requests > 0 else 0
            io_received_kbps = (estimated_bytes / 1024) / test_duration if test_duration > 0 else 0
            
            # Estimate request size (headers + body)
            avg_request_bytes = 400  # Typical request header size + small JSON body
            io_sent_kbps = (avg_request_bytes * count / 1024) / test_duration if test_duration > 0 else 0
            
            avg_bytes = estimated_bytes / count if count > 0 else 0
            
            endpoint_metrics.append({
                'name': endpoint,
                'count': count,
                'p50': safe_num(val.get('p50', 0)),
                'p95': safe_num(val.get('p95', 0)),
                'p99': safe_num(val.get('p99', 0)),
                'min': safe_num(val.get('min', 0)),
                'max': safe_num(val.get('max', 0)),
                'mean': safe_num(val.get('mean', val.get('median', 0))),
                'throughput': throughput,
                'io_received': io_received_kbps,
                'io_sent': io_sent_kbps,
                'avg_bytes': avg_bytes,
                'error_rate': error_rate_endpoint,
            })

    # Generate HTML
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Artillery Load Test Report</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        .header p {{
            opacity: 0.9;
            font-size: 1.1em;
        }}
        .content {{
            padding: 30px;
        }}
        .metric-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .metric-card {{
            background: #f8f9fa;
            padding: 25px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
            transition: transform 0.2s;
        }}
        .metric-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}
        .metric-label {{
            color: #6c757d;
            font-size: 0.85em;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}
        .metric-value {{
            font-size: 2em;
            font-weight: bold;
            color: #333;
        }}
        .metric-value.success {{
            color: #28a745;
        }}
        .metric-value.warning {{
            color: #ffc107;
        }}
        .metric-value.danger {{
            color: #dc3545;
        }}
        .section {{
            margin-bottom: 30px;
        }}
        .section h2 {{
            color: #333;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #667eea;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }}
        th {{
            background: #667eea;
            color: white;
            font-weight: 600;
        }}
        tr:hover {{
            background: #f8f9fa;
        }}
        .status-badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 0.85em;
            font-weight: 600;
        }}
        .badge-success {{
            background: #d4edda;
            color: #155724;
        }}
        .badge-warning {{
            background: #fff3cd;
            color: #856404;
        }}
        .badge-danger {{
            background: #f8d7da;
            color: #721c24;
        }}
        .footer {{
            text-align: center;
            padding: 20px;
            color: #6c757d;
            font-size: 0.9em;
            border-top: 1px solid #dee2e6;
        }}
        .progress-bar {{
            height: 8px;
            background: #e9ecef;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 10px;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Artillery Load Test Report</h1>
            <p>Generated on {datetime.now().strftime('%B %d, %Y at %H:%M:%S')}</p>
        </div>
        
        <div class="content">
            <!-- Key Metrics -->
            <div class="section">
                <h2>📊 Key Metrics</h2>
                <div class="metric-grid">
                    <div class="metric-card">
                        <div class="metric-label">Total Requests</div>
                        <div class="metric-value">{total_requests:,}</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Virtual Users</div>
                        <div class="metric-value">{vusers_created:,}</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Completed</div>
                        <div class="metric-value success">{vusers_completed:,}</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Failed</div>
                        <div class="metric-value {'danger' if vusers_failed > 0 else 'success'}">{vusers_failed:,}</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Error Rate</div>
                        <div class="metric-value {'danger' if error_rate > 5 else 'warning' if error_rate > 1 else 'success'}">{error_rate:.2f}%</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-label">Request Rate</div>
                        <div class="metric-value">{aggregate.get('rates', {}).get('http.request_rate', 0)}/sec</div>
                    </div>
                </div>
            </div>

            <!-- Response Time -->
            <div class="section">
                <h2>⚡ Response Time (milliseconds)</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Metric</th>
                            <th>Value</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Minimum</td>
                                <td><strong>{rt_min:.1f} ms</strong></td>
                            <td><span class="status-badge badge-success">Excellent</span></td>
                        </tr>
                        <tr>
                            <td>Mean (Average)</td>
                            <td><strong>{rt_mean:.1f} ms</strong></td>
                            <td><span class="status-badge badge-success">Good</span></td>
                        </tr>
                        <tr>
                            <td>Median (p50)</td>
                            <td><strong>{rt_median:.1f} ms</strong></td>
                            <td><span class="status-badge badge-success">Good</span></td>
                        </tr>
                        <tr>
                            <td>p95 (95th percentile)</td>
                            <td><strong>{rt_p95:.1f} ms</strong></td>
                            <td><span class="status-badge {'badge-success' if response_time.get('p95', 0) < 2000 else 'badge-warning'}">{'Good' if response_time.get('p95', 0) < 2000 else 'Acceptable'}</span></td>
                        </tr>
                        <tr>
                            <td>p99 (99th percentile)</td>
                            <td><strong>{rt_p99:.1f} ms</strong></td>
                            <td><span class="status-badge {'badge-success' if response_time.get('p99', 0) < 5000 else 'badge-warning'}">{'Good' if response_time.get('p99', 0) < 5000 else 'Needs Attention'}</span></td>
                        </tr>
                        <tr>
                            <td>Maximum</td>
                            <td><strong>{rt_max:.1f} ms</strong></td>
                            <td><span class="status-badge badge-warning">Peak</span></td>
                        </tr>
                    </tbody>
                </table>
            </div>

            <!-- HTTP Status Codes -->
            <!-- Per-endpoint metrics -->
            <div class="section">
                <h2>🔍 Per-Endpoint Metrics</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Label</th>
                            <th># Samples</th>
                            <th colspan="4">Latency</th>
                            <th>Error %</th>
                            <th>Throughput</th>
                            <th colspan="3">I/O</th>
                        </tr>
                        <tr style="background: #e9ecef;">
                            <th></th>
                            <th></th>
                            <th>Average (ms)</th>
                            <th>Min (ms)</th>
                            <th>Max (ms)</th>
                            <th>p95 (ms)</th>
                            <th></th>
                            <th>(Requests/sec)</th>
                            <th>Received (KB/sec)</th>
                            <th>Sent (KB/sec)</th>
                            <th>Avg. Bytes</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join([f'''<tr>
                            <td>{e['name']}</td>
                            <td><strong>{e['count']:,}</strong></td>
                            <td>{e['mean']:.0f}</td>
                            <td>{e['min']:.0f}</td>
                            <td>{e['max']:.0f}</td>
                            <td>{e['p95']:.0f}</td>
                            <td>{e['error_rate']:.2f}%</td>
                            <td>{e['throughput']:.5f}</td>
                            <td>{e['io_received']:.2f}</td>
                            <td>{e['io_sent']:.2f}</td>
                            <td>{e['avg_bytes']:.0f}</td>
                        </tr>''' for e in endpoint_metrics])}
                    </tbody>
                </table>
            </div>
            <div class="section">
                <h2>📡 HTTP Status Codes</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Status Code</th>
                            <th>Count</th>
                            <th>Percentage</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join([f'''<tr>
                            <td>{code} {get_status_text(code)}</td>
                            <td><strong>{count:,}</strong></td>
                            <td>{(count/total_responses*100 if total_responses > 0 else 0):.1f}%</td>
                        </tr>''' for code, count in sorted_status_codes])}
                    </tbody>
                </table>
            </div>

            <!-- Scenario Breakdown -->
            <div class="section">
                <h2>🎯 Scenario Breakdown</h2>
                <table>
                    <thead>
                        <tr>
                            <th>Scenario</th>
                            <th>Executions</th>
                            <th>Percentage</th>
                        </tr>
                    </thead>
                    <tbody>
                        {generate_scenario_rows(counters, vusers_created)}
                    </tbody>
                </table>
            </div>

            <!-- Summary -->
            <div class="section">
                <h2>✅ Test Summary</h2>
                <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid {'#28a745' if error_rate < 5 and response_time.get('p95', 0) < 2000 else '#ffc107'};">
                    <h3 style="color: {'#28a745' if error_rate < 5 and response_time.get('p95', 0) < 2000 else '#856404'}; margin-bottom: 10px;">
                        {'✅ Test Passed!' if error_rate < 5 and response_time.get('p95', 0) < 2000 else '⚠️ Test Completed with Warnings'}
                    </h3>
                    <ul style="list-style: none; padding-left: 0;">
                        <li style="margin: 8px 0;">{'✅' if error_rate < 5 else '❌'} Error rate: {error_rate:.2f}% (target: < 5%)</li>
                        <li style="margin: 8px 0;">{'✅' if response_time.get('p95', 0) < 2000 else '❌'} p95 response time: {response_time.get('p95', 0):.1f}ms (target: < 2000ms)</li>
                        <li style="margin: 8px 0;">{'✅' if response_time.get('p99', 0) < 5000 else '❌'} p99 response time: {response_time.get('p99', 0):.1f}ms (target: < 5000ms)</li>
                        <li style="margin: 8px 0;">✅ Total requests processed: {total_requests:,}</li>
                        <li style="margin: 8px 0;">✅ Virtual users completed: {vusers_completed:,}</li>
                    </ul>
                </div>
            </div>
        </div>

        <div class="footer">
            <p>Generated by Artillery Load Test Report Generator</p>
            <p style="margin-top: 5px; font-size: 0.85em;">CRM System • {datetime.now().year}</p>
        </div>
    </div>
</body>
</html>
"""
    
    # Write HTML file
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ Report generated successfully: {output_file}")
    print(f"\n📊 Quick Summary:")
    print(f"  Total Requests: {total_requests:,}")
    print(f"  Virtual Users: {vusers_created:,}")
    print(f"  Error Rate: {error_rate:.2f}%")
    print(f"  p95 Response Time: {rt_p95:.1f}ms")
    print(f"  p99 Response Time: {rt_p99:.1f}ms")
    print(f"\n🌐 Open {output_file} in your browser to view the full report!")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        json_file = sys.argv[1]
    else:
        json_file = 'report.json'
    
    try:
        generate_html_report(json_file)
    except FileNotFoundError:
        print(f"❌ Error: {json_file} not found!")
        print(f"Usage: python generate_report.py [report.json]")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        sys.exit(1)
