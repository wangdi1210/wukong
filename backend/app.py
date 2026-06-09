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

# ADB 路径
ADB_PATH = None
_project_dir = os.path.dirname(os.path.dirname(__file__))
_candidate_paths = [
    os.path.join(_project_dir, 'platform-tools', 'adb.exe'),
    r"C:\Users\wang.di\AppData\Local\Android\Sdk\platform-tools\adb.exe",
    r"C:\Program Files (x86)\Android\android-sdk\platform-tools\adb.exe",
]
for _p in _candidate_paths:
    if os.path.exists(_p):
        ADB_PATH = _p
        break
if ADB_PATH is None:
    # 最后尝试从系统 PATH 找
    import shutil
    ADB_PATH = shutil.which('adb') or 'adb'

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
        INSERT INTO cases (title, module, priority, pre_condition, steps, expected_result, status, mini_program)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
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
        UPDATE cases SET title=?, module=?, priority=?, pre_condition=?, steps=?, expected_result=?, status=?, mini_program=?, updated_at=CURRENT_TIMESTAMP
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
    device_serial = data.get('device_serial', '')  # 可选：指定设备
    
    if not case_ids:
        return jsonify({'code': 1, 'message': '未选择用例'})
    
    # 获取用例数据
    conn = get_db()
    cursor = conn.cursor()
    
    placeholders = ','.join(['?'] * len(case_ids))
    cursor.execute(f'SELECT * FROM cases WHERE id IN ({placeholders})', case_ids)
    cases = [dict(row) for row in cursor.fetchall()]
    
    if not cases:
        return jsonify({'code': 1, 'message': '未找到用例'})
    
    # 创建执行记录
    cursor.execute('''
        INSERT INTO executions (case_ids, status, total_count) VALUES (?, 'running', ?)
    ''', (json.dumps(case_ids), len(case_ids)))
    execution_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    # 启动后台执行（这里先模拟，实际会用Airtest）
    import threading
    def run_tests():
        try:
            from airtest_runner import AirtestRunner
            runner = AirtestRunner(device_serial=device_serial if device_serial else None)
            
            # 连接设备
            if not runner.connect_device():
                # 更新为失败
                conn2 = get_db()
                cursor2 = conn2.cursor()
                cursor2.execute('UPDATE executions SET status=? WHERE id=?', ('failed', execution_id))
                conn2.commit()
                conn2.close()
                return
            
            # 启动微信并打开小程序
            mini_program = cases[0].get('mini_program', '职悟空')
            runner.start_wechat()
            runner.open_mini_program(mini_program)
            
            # 执行每个用例
            results = []
            for case in cases:
                output_dir = f"reports/airtest/exec_{execution_id}/case_{case['id']}"
                result = runner.execute_case(case, output_dir)
                results.append(result)
                
                # 保存执行详情
                conn2 = get_db()
                cursor2 = conn2.cursor()
                screenshots = json.dumps(result.get('screenshots', []))
                cursor2.execute('''
                    INSERT INTO execution_details (execution_id, case_id, status, error_message, screenshot_path, execution_time)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (execution_id, case['id'], result['status'], result.get('error',''), screenshots, result.get('duration',0)))
                conn2.commit()
                conn2.close()
            
            # 更新执行记录
            conn2 = get_db()
            cursor2 = conn2.cursor()
            pass_count = sum(1 for r in results if r['status'] == 'passed')
            cursor2.execute('''
                UPDATE executions SET status='completed', pass_count=?, fail_count=? WHERE id=?
            ''', (pass_count, len(results) - pass_count, execution_id))
            conn2.commit()
            conn2.close()
            
        except Exception as e:
            print(f"执行失败: {e}")
            conn2 = get_db()
            cursor2 = conn2.cursor()
            cursor2.execute('UPDATE executions SET status=? WHERE id=?', ('failed', execution_id))
            conn2.commit()
            conn2.close()
    
    # 启动后台线程执行
    t = threading.Thread(target=run_tests, daemon=True)
    t.start()
    
    return jsonify({
        'code': 0,
        'message': '执行已启动',
        'data': {'execution_id': execution_id, 'total': len(cases)}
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
        'device_list': []
    }
    
    try:
        import airtest
        result['airtest'] = True
    except:
        pass
    
    result['adb_path'] = ADB_PATH
    
    try:
        r = subprocess.run([ADB_PATH, 'devices'], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            result['adb'] = True
            lines = r.stdout.strip().split('\n')
            for line in lines[1:]:
                if line.strip() and 'device' in line and 'offline' not in line:
                    serial = line.split('\t')[0]
                    result['device_list'].append(serial)
            result['device'] = len(result['device_list']) > 0
    except:
        pass
    
    return jsonify({'code': 0, 'data': result})

@app.route('/api/env/adb_devices', methods=['GET'])
def get_adb_devices():
    """获取ADB设备列表"""
    import subprocess
    
    try:
        r = subprocess.run([ADB_PATH, 'devices'], capture_output=True, text=True, timeout=5)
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
    app.run(debug=True, host='0.0.0.0', port=5000)
