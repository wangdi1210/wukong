# -*- coding: utf-8 -*-
"""
执行日志模块 - 将执行过程日志写入数据库，可在Web端查看
"""
import os
import sqlite3
import json
from datetime import datetime

LOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'database.db')


class ExecutionLogger:
    """执行日志记录器"""
    
    def __init__(self, execution_id):
        self.execution_id = execution_id
        self._ensure_table()
    
    def _get_conn(self):
        conn = sqlite3.connect(DB_PATH)
        return conn
    
    def _ensure_table(self):
        conn = self._get_conn()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS execution_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id INTEGER NOT NULL,
                case_id INTEGER,
                level TEXT DEFAULT 'INFO',
                message TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime')),
                FOREIGN KEY (execution_id) REFERENCES executions(id)
            )
        ''')
        conn.commit()
        conn.close()
    
    def info(self, message, case_id=None):
        self._write('INFO', message, case_id)
    
    def step(self, case_id, step_num, description, status='running'):
        self._write('STEP', f'步骤{step_num}: {description}', case_id)
    
    def warn(self, message, case_id=None):
        self._write('WARN', message, case_id)
    
    def error(self, message, case_id=None):
        self._write('ERROR', message, case_id)
    
    def fail(self, message, case_id=None):
        """直接用中文错误"""
        self._write('ERROR', f'失败: {message}', case_id)
    
    def success(self, message, case_id=None):
        self._write('SUCCESS', message, case_id)
    
    def debug(self, message, case_id=None):
        self._write('DEBUG', message, case_id)
    
    def section(self, title):
        """分隔标题"""
        self._write('INFO', f'═══ {title} ═══')
    
    def _write(self, level, message, case_id=None):
        try:
            conn = self._get_conn()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO execution_logs (execution_id, case_id, level, message, created_at)
                VALUES (?, ?, ?, ?, datetime('now','localtime'))
            ''', (self.execution_id, case_id, level, message[:500]))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[LogError] {e}")
    
    def get_all_logs(self, case_id=None):
        conn = self._get_conn()
        cursor = conn.cursor()
        if case_id:
            cursor.execute('''
                SELECT * FROM execution_logs 
                WHERE execution_id=? AND case_id=?
                ORDER BY id ASC
            ''', (self.execution_id, case_id))
        else:
            cursor.execute('''
                SELECT * FROM execution_logs 
                WHERE execution_id=?
                ORDER BY id ASC
            ''', (self.execution_id,))
        rows = cursor.fetchall()
        conn.close()
        
        columns = ['id', 'execution_id', 'case_id', 'level', 'message', 'created_at']
        return [dict(zip(columns, row)) for row in rows] if rows else []
    
    def get_summary(self):
        logs = self.get_all_logs()
        return {
            'total': len(logs),
            'errors': len([l for l in logs if l['level'] == 'ERROR']),
            'warnings': len([l for l in logs if l['level'] == 'WARN']),
            'successes': len([l for l in logs if l['level'] == 'SUCCESS']),
            'steps': len([l for l in logs if l['level'] == 'STEP']),
        }
    
    def get_errors(self):
        logs = self.get_all_logs()
        return [l for l in logs if l['level'] in ('ERROR', 'WARN')]
    
    @classmethod
    def get_logs_api(cls, execution_id, case_id=None):
        log = cls(execution_id)
        return log.get_all_logs(case_id)


def init_logs_table():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS execution_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id INTEGER NOT NULL,
            case_id INTEGER,
            level TEXT DEFAULT 'INFO',
            message TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (execution_id) REFERENCES executions(id)
        )
    ''')
    conn.commit()
    conn.close()


if __name__ == '__main__':
    # 测试日志模块
    init_logs_table()
    
    log = ExecutionLogger(1)
    log.info('测试开始')
    log.step(1, '1', '点击登录按钮', 'running')
    log.step(1, '2', '输入手机号', 'running')
    log.success('操作完成', case_id=1)
    log.warn('元素查找较慢，耗时3秒', case_id=1)
    log.error('设备连接超时', case_id=1)
    
    print("\n日志列表:")
    for l in log.get_all_logs():
        print(f"  [{l['level']:7}] {l['message']}")
    
    print(f"\n摘要: {json.dumps(log.get_summary(), ensure_ascii=False)}")
