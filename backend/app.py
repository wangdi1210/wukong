"""
职悟空 UI 自动化测试管理台 - Flask后端 (Airtest版)
"""
import os
import sys
import json
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

app = Flask(__name__, static_folder='../frontend')
CORS(app)

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database.db')

# 初始化日志表
from execution_logger import init_logs_table, ExecutionLogger
init_logs_table()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            module TEXT,
            priority TEXT DEFAULT 'P2',
            pre_condition TEXT,
            steps TEXT,
            expected_result TEXT,
            status TEXT DEFAULT 'active',
            mini_program TEXT DEFAULT '职悟空',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS executions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_ids TEXT,
            status TEXT,
            total_count INTEGER DEFAULT 0,
            pass_count INTEGER DEFAULT 0,
            fail_count INTEGER DEFAULT 0,
            report_path TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS execution_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id INTEGER,
            case_id INTEGER,
            status TEXT,
            error_message TEXT,
            screenshot_path TEXT,
            execution_time REAL,
            FOREIGN KEY (execution_id) REFERENCES executions(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

init_db()

# ==================== 用例管理 API ====================

@app.route('/api/cases', methods=['GET'])
def get_cases():
    conn = get_db()
    cursor = conn.cursor()
    
    module = request.args.get('module', '')
    query = 'SELECT * FROM cases'
    params = []
    
    if module:
        query += ' WHERE module = ?'
        params.append(module)
    
    query += ' ORDER BY created_at DESC'
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    conn.close()
    return jsonify({'code': 0, 'data': [dict(row) for row in rows]})

@app.route('/api/cases', methods=['POST'])
def create_case():
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO cases (title, module, priority, pre_condition, steps, expected_result, status, mini_program, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now','localtime'), datetime('now','localtime'))
    ''', (data.get('title',''), data.get('module',''), data.get('priority','P2'),
          data.get('pre_condition',''), data.get('steps',''), data.get('expected_result',''),
          data.get('status','active'), data.get('mini_program','职悟空')))
    case_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return jsonify({'code': 0, 'message': '用例创建成功', 'data': {'id': case_id}})

@app.route('/api/cases/<int:case_id>', methods=['PUT'])
def update_case(case_id):
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE cases SET title=?, module=?, priority=?, pre_condition=?, steps=?, expected_result=?, status=?, mini_program=?, updated_at=datetime('now','localtime')
        WHERE id=?
    ''', (data.get('title',''), data.get('module',''), data.get('priority','P2'),
          data.get('pre_condition',''), data.get('steps',''), data.get('expected_result',''),
          data.get('status','active'), data.get('mini_program','职悟空'), case_id))
    conn.commit()
    conn.close()
    return jsonify({'code': 0, 'message': '用例更新成功'})

@app.route('/api/cases/<int:case_id>', methods=['DELETE'])
def delete_case(case_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM cases WHERE id=?', (case_id,))
    conn.commit()
    conn.close()
    return jsonify({'code': 0, 'message': '用例删除成功'})

# ==================== 执行管理 API ====================

@app.route('/api/execute', methods=['POST'])
def execute_cases():
    """执行选中的用例 - 使用Airtest"""
    data = request.json
    case_ids = data.get('case_ids', [])
    device_serial = data.get('device_serial', '')
    
    if not case_ids:
        return jsonify({'code': 1, 'message': '未选择用例'})
    
    # 获取用例数据
    conn = get_db()
    cursor = conn.cursor()
    
    placeholders = ','.join(['?'] * len(case_ids))
    cursor.execute(f'SELECT * FROM cases WHERE id IN ({placeholders})', case_ids)
    cases = [dict(row) for row in cursor.fetchall()]
    
    if not cases:
        conn.close()
        return jsonify({'code': 1, 'message': '未找到用例'})
    
    # 创建执行记录
    cursor.execute('''
        INSERT INTO executions (case_ids, status, total_count, created_at) VALUES (?, 'running', ?, datetime('now','localtime'))
    ''', (json.dumps(case_ids), len(case_ids)))
    execution_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # 创建日志器
    log = ExecutionLogger(execution_id)
    log.info(f'执行启动: {len(cases)} 个用例')
    for c in cases:
        log.info(f'  用例 #{c["id"]}: {c["title"]}', case_id=c['id'])
    
    # 后台线程执行
    import threading
    def run_tests():
        try:
            from airtest_runner import AirtestRunner
            
            log.section('连接设备')
            
            runner = AirtestRunner(device_serial=device_serial if device_serial else None)
            
            # 连接设备
            if not runner.connect_device(logger=log):
                log.error('设备连接失败，终止执行')
                conn2 = get_db()
                cursor2 = conn2.cursor()
                cursor2.execute('UPDATE executions SET status=? WHERE id=?', ('failed', execution_id))
                conn2.commit()
                conn2.close()
                return
            
            log.success('设备连接成功')
            
            # 启动微信
            log.section('启动微信')
            
            runner.start_wechat(logger=log)
            log.success('微信已启动')
            
            # 执行每个用例
            log.section(f'执行测试 ({len(cases)} 个用例)')
            
            results = []
            for i, case in enumerate(cases):
                case_id = case['id']
                log.info(f'开始执行 —— {case["title"]}', case_id=case_id)
                
                output_dir = f"reports/airtest/exec_{execution_id}/case_{case['id']}"
                
                try:
                    result = runner.execute_case(case, output_dir, logger=log)
                    results.append(result)
                    
                    if result['status'] == 'passed':
                        log.success(f'用例执行通过 ✅ (耗时: {result.get("duration", 0)}s)', case_id=case_id)
                    else:
                        log.error(f'用例执行失败 ❌: {result.get("error", "未知错误")}', case_id=case_id)
                    
                    # 保存截图路径
                    screenshots = result.get('screenshots', [])
                    if screenshots:
                        log.info(f'截图: {screenshots[-1]}', case_id=case_id)
                    
                except Exception as case_err:
                    log.error(f'用例执行异常: {case_err}', case_id=case_id)
                    results.append({
                        'case_id': case_id,
                        'status': 'failed',
                        'error': str(case_err),
                        'duration': 0,
                        'screenshots': []
                    })
                
                # 保存执行详情
                conn2 = get_db()
                cursor2 = conn2.cursor()
                r = results[-1]
                screenshots = json.dumps(r.get('screenshots', []))
                cursor2.execute('''
                    INSERT INTO execution_details (execution_id, case_id, status, error_message, screenshot_path, execution_time)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (execution_id, case_id, r['status'], r.get('error',''), screenshots, r.get('duration',0)))
                conn2.commit()
                conn2.close()
            
            # 更新执行结果
            conn2 = get_db()
            cursor2 = conn2.cursor()
            pass_count = sum(1 for r in results if r['status'] == 'passed')
            fail_count = len(results) - pass_count
            cursor2.execute('''
                UPDATE executions SET status='completed', pass_count=?, fail_count=? WHERE id=?
            ''', (pass_count, fail_count, execution_id))
            conn2.commit()
            conn2.close()
            
            # 汇总日志
            log.info('')
            log.section('执行完成')
            rate = round(pass_count/len(results)*100, 1) if results else 0
            log.info(f'总计: {len(results)}  |  通过: {pass_count}  |  失败: {fail_count}  |  通过率: {rate}%')
            
            # 恢复原始输入法（Yosemite会霸占输入法）
            log.section('清理')
            runner.disconnect_device(logger=log)
            
        except Exception as e:
            log.error(f'执行异常: {e}')
            import traceback
            log.debug(traceback.format_exc())
            try:
                conn2 = get_db()
                cursor2 = conn2.cursor()
                cursor2.execute('UPDATE executions SET status=? WHERE id=?', ('failed', execution_id))
                conn2.commit()
                conn2.close()
                # 异常也尝试恢复输入法
                try:
                    runner.disconnect_device(logger=log)
                except:
                    pass
            except:
                pass
    
    t = threading.Thread(target=run_tests, daemon=True)
    t.start()
    
    return jsonify({
        'code': 0,
        'message': '执行已启动',
        'data': {
            'execution_id': execution_id,
            'total': len(cases),
            'cases': [{'id': c['id'], 'title': c['title']} for c in cases]
        }
    })

@app.route('/api/executions', methods=['GET'])
def get_executions():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM executions ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    return jsonify({'code': 0, 'data': [dict(row) for row in rows]})

@app.route('/api/executions/<int:execution_id>', methods=['GET'])
def get_execution_detail(execution_id):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM executions WHERE id=?', (execution_id,))
    execution = cursor.fetchone()
    if not execution:
        return jsonify({'code': 1, 'message': '执行记录不存在'})
    
    cursor.execute('''
        SELECT d.*, c.title, c.module
        FROM execution_details d
        LEFT JOIN cases c ON d.case_id = c.id
        WHERE d.execution_id=?
    ''', (execution_id,))
    details = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return jsonify({'code': 0, 'data': {'execution': dict(execution), 'details': details}})

# ==================== 执行日志 API ====================

@app.route('/api/executions/<int:execution_id>/logs', methods=['GET'])
def get_execution_logs(execution_id):
    """获取执行日志"""
    case_id = request.args.get('case_id', type=int)
    logs = ExecutionLogger.get_logs_api(execution_id, case_id)
    summary = ExecutionLogger(execution_id).get_summary()
    return jsonify({'code': 0, 'data': {'logs': logs, 'summary': summary}})

@app.route('/api/modules', methods=['GET'])
def get_modules():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT module FROM cases WHERE module IS NOT NULL')
    modules = [row['module'] for row in cursor.fetchall() if row['module']]
    conn.close()
    return jsonify({'code': 0, 'data': modules})

# ==================== 环境检查 API ====================

@app.route('/api/env/check', methods=['GET'])
def check_environment():
    """检查运行环境"""
    import subprocess
    
    result = {
        'airtest': False,
        'adb': False,
        'device': False,
        'yosemite': False,
        'device_list': []
    }
    
    try:
        import airtest
        result['airtest'] = True
    except:
        pass
    
    result['adb_path'] = 'adb'
    
    try:
        r = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            result['adb'] = True
            lines = r.stdout.strip().split('\n')
            for line in lines[1:]:
                if line.strip() and 'device' in line and 'offline' not in line:
                    serial = line.split('\t')[0]
                    result['device_list'].append(serial)
            result['device'] = len(result['device_list']) > 0
    except subprocess.TimeoutExpired:
        # adb devices 可能因为启动adb server而超时
        result['adb'] = True  # 至少 adb 命令找到了
        result['device'] = False
    except:
        pass
    
    # 检查Yosemite中文输入法
    try:
        r2 = subprocess.run(
            'adb shell settings get secure default_input_method',
            shell=True, capture_output=True, text=True, timeout=5
        )
        if 'yosemite' in r2.stdout.lower():
            result['yosemite'] = True
    except:
        pass
    
    return jsonify({'code': 0, 'data': result})

@app.route('/api/env/adb_devices', methods=['GET'])
def get_adb_devices():
    """获取ADB设备列表"""
    import subprocess
    
    try:
        r = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=5)
        output = r.stdout.strip()
        return jsonify({'code': 0, 'data': output})
    except Exception as e:
        return jsonify({'code': 1, 'message': str(e)})

# ==================== 前端 ====================

@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('../frontend', path)

if __name__ == '__main__':
    print("=" * 50)
    print("职悟空 UI自动化测试管理台 (Airtest版)")
    print("=" * 50)
    print("服务地址: http://localhost:5000")
    print("=" * 50)
    app.run(debug=False, host='0.0.0.0', port=5000)
