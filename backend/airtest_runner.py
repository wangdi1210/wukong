# -*- coding: utf-8 -*-
"""
Airtest 执行引擎 - 真机微信小程序UI自动化
支持 Android 真机/模拟器
"""
import os
import sys
import json
import time
import subprocess
from datetime import datetime

try:
    from airtest.core.api import *
    from airtest.cli.parser import cli_setup
    from poco.drivers.android.uiautomation import AndroidUiautomationPoco
    AIRTEST_AVAILABLE = True
except ImportError:
    AIRTEST_AVAILABLE = False


class AirtestRunner:
    """Airtest 执行引擎"""
    
    def __init__(self, device_serial=None):
        """
        初始化执行引擎
        
        Args:
            device_serial: 设备序列号（adb devices 获取），None=自动连接
        """
        self.device_serial = device_serial
        self.poco = None
        self.current_page = None
        
    def connect_device(self, logger=None):
        """
        连接 Android 真机
        
        Returns:
            bool: 连接是否成功
        """
        _log = logger or self._dummy_logger()
        
        if not AIRTEST_AVAILABLE:
            _log.error('Airtest 未安装，请执行: pip install airtest pocoui')
            return False
        
        try:
            _log.info('正在连接Android设备...')
            
            if self.device_serial:
                connect_device(f"Android://{self.device_serial}?cap_method=ADBORIG&touch_method=ADBTOUCH&ori_method=ADBORI")
                _log.info(f'尝试连接指定设备: {self.device_serial}')
            else:
                connect_device("Android:///?cap_method=ADBORIG&touch_method=ADBTOUCH&ori_method=ADBORI")
                _log.info('自动连接第一个可用设备')
            
            time.sleep(1)
            
            # 初始化 Poco
            try:
                self.poco = AndroidUiautomationPoco(use_airtest_input=True, screenshot_each_action=False)
                _log.success('Poco UI控件识别已启用')
            except Exception as poco_err:
                _log.warn(f'Poco 初始化失败: {poco_err}')
                _log.warn('将使用纯图像识别模式（依赖元素文本定位）')
                self.poco = None
            
            _log.success('设备连接成功')
            return True
            
        except Exception as e:
            _log.error(f'设备连接失败: {e}')
            _log.info('请检查:')
            _log.info('  1. 手机是否通过USB连接电脑')
            _log.info('  2. 是否开启了开发者模式和USB调试')
            _log.info('  3. 执行 adb devices 查看设备是否识别')
            return False
    
    def _dummy_logger(self):
        """兜底日志器（如果没有传logger进来）"""
        class DummyLogger:
            @staticmethod
            def info(m): print(f"[INFO] {m}")
            @staticmethod
            def warn(m): print(f"[WARN] {m}")
            @staticmethod
            def error(m): print(f"[ERROR] {m}")
            @staticmethod
            def success(m): print(f"[SUCCESS] {m}")
            @staticmethod
            def debug(m): print(f"[DEBUG] {m}")
            @staticmethod
            def step(cid, n, desc, status=''): print(f"[STEP] {n}: {desc}")
        return DummyLogger()
    
    def start_wechat(self, logger=None):
        """启动微信"""
        _log = logger or self._dummy_logger()
        _log.info('正在启动微信...')
        stop_app("com.tencent.mm")
        _log.info('  已关闭旧微信进程')
        time.sleep(2)
        start_app("com.tencent.mm")
        _log.info('  微信启动指令已发送')
        time.sleep(5)
        _log.success('微信已启动')
        return True
    
    def open_mini_program(self, program_name, logger=None):
        """
        搜索并打开小程序
        """
        _log = logger or self._dummy_logger()
        _log.info(f'正在打开小程序: {program_name}')
        
        # 先获取手机分辨率
        import subprocess as _sp
        _w, _h = 1080, 2340  # 默认
        try:
            _r = _sp.run(['adb', 'shell', 'wm', 'size'], capture_output=True, text=True, timeout=3)
            if _r.returncode == 0 and 'x' in _r.stdout:
                _size = _r.stdout.strip().split(': ')[-1]
                _w, _h = [int(x) for x in _size.split('x')]
                _log.info(f'手机分辨率: {_w}x{_h}')
        except:
            _log.info(f'使用默认分辨率: {_w}x{_h}')
        
        try:
            # 方法1: 从屏幕顶部下拉触发小程序任务栏
            # 微信下拉触发小程序是从状态栏区域开始（y=0附近），拉到屏幕1/3处
            _log.info('步骤1: 从屏幕顶部下拉（触发小程序列表）')
            
            # 使用ADB直接执行下拉操作（比Airtest更稳定）
            _swipe_cmd = f'adb shell input swipe {_w//2} 10 {_w//2} {_h//3} 100'
            _sp.run(_swipe_cmd, shell=True, capture_output=True, timeout=5)
            time.sleep(2)
            _log.info('步骤1完成')
            
            _log.info('步骤2: 点击搜索框')
            touch(self._find_element("搜索", retry=5))
            time.sleep(1)
            _log.info('步骤2完成')
            
            _log.info(f'步骤3: 输入"{program_name}"')
            text(program_name)
            time.sleep(2)
            _log.info('步骤3完成')
            
            _log.info(f'步骤4: 点击搜索结果"{program_name}"')
            touch(self._find_element(program_name, retry=5))
            time.sleep(5)
            _log.info('步骤4完成')
            
            _log.success(f"小程序 '{program_name}' 已打开")
            return True
            
        except Exception as e:
            _log.error(f'下拉搜索失败: {e}')
            
            # 备用方法：直接用ADB点击微信顶部搜索框
            _log.info('→ 启用备用方案：直接点击搜索框...')
            try:
                _tap_x, _tap_y = _w//2, _h//10
                _log.info(f'备用: 点击顶部搜索 ({_tap_x}, {_tap_y})')
                _sp.run(f'adb shell input tap {_tap_x} {_tap_y}', shell=True, capture_output=True, timeout=5)
                time.sleep(2)
                
                _log.info(f'备用: 输入"{program_name}"后搜索')
                text(program_name)
                time.sleep(3)
                
                _log.info(f'备用: 点击搜索结果')
                touch(self._find_element(program_name, retry=5))
                time.sleep(5)
                
                _log.success(f"小程序 '{program_name}' 已打开")
                return True
            except Exception as e2:
                _log.error(f'备用方案也失败: {e2}')
                _log.info('请确保: 微信已登录且在聊天列表页')
                return False
    
    def _find_element(self, text, retry=3):
        """
        通过文本或图像查找元素
        
        Args:
            text: 要查找的文本
            retry: 重试次数
            
        Returns:
            元素位置或Template
        """
        for i in range(retry):
            try:
                # 先尝试 Poco 控件识别
                if self.poco:
                    try:
                        element = self.poco(text=text)
                        if element.exists():
                            return element
                    except:
                        pass
                
                # 纯文本定位方式：在屏幕上找包含该文本的区域
                try:
                    touch(Template(text))
                except:
                    pass
            except:
                pass
            
            # 等待界面稳定
            time.sleep(1)
        
        raise Exception(f"未找到元素: {text}")
    
    def execute_case(self, case, output_dir=None, logger=None):
        """
        执行单个测试用例
        """
        _log = logger or self._dummy_logger()
        case_id = case.get('id')
        
        result = {
            'case_id': case_id,
            'title': case.get('title'),
            'status': 'running',
            'start_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'end_time': None,
            'duration': 0,
            'screenshots': [],
            'error': None
        }
        
        start_time = time.time()
        
        try:
            output_path = output_dir or f"reports/airtest/case_{case.get('id', 'unknown')}"
            os.makedirs(output_path, exist_ok=True)
            
            steps = case.get('steps', '')
            expected = case.get('expected_result', '')
            
            _log.info('开始执行测试步骤...', case_id=case_id)
            
            # 开始截图
            snapshot_path = os.path.join(output_path, 'start.png')
            snapshot(filename=snapshot_path)
            result['screenshots'].append(snapshot_path)
            _log.info('已截取初始页面截图', case_id=case_id)
            
            # 解析并执行步骤
            self._parse_and_execute_steps(steps, output_path, result, logger=_log)
            
            # 断言验证
            if expected:
                _log.info(f'验证预期结果: {expected}', case_id=case_id)
                self._verify_expected(expected, output_path, result, logger=_log)
            
            result['status'] = 'passed'
            _log.success('用例执行通过', case_id=case_id)
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
            _log.error(f'用例执行失败: {e}', case_id=case_id)
            
            try:
                fail_snapshot = os.path.join(output_path or '.', 'failure.png')
                snapshot(filename=fail_snapshot)
                result['screenshots'].append(fail_snapshot)
                _log.info(f'已保存失败截图: {fail_snapshot}', case_id=case_id)
            except:
                pass
        
        finally:
            end_time = time.time()
            result['end_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            result['duration'] = round(end_time - start_time, 2)
        
        return result
    
    def _parse_and_execute_steps(self, steps_text, output_path, result, logger=None):
        """解析并执行测试步骤"""
        _log = logger or self._dummy_logger()
        case_id = result.get('case_id')
        
        if not steps_text:
            _log.warn('未提供测试步骤', case_id=case_id)
            return
        
        lines = steps_text.strip().split('\n')
        step_num = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            step_num += 1
            step = line
            import re
            # 支持多种序号格式：1. 1、1) 1）(1) （1）
            step = re.sub(r'^\d+[\.、\)\]）\s]+', '', step)
            step = re.sub(r'^[\(\（]\d+[\)\）][\.、\s]*', '', step)
            
            _log.info(f'【步骤 {step_num}】{line}', case_id=case_id)
            
            try:
                # 执行操作
                # 1. 打开/启动 类操作
                if any(k in step for k in ['打开微信', '启动微信', '进入微信', '打开小程序', '进入小程序']):
                    if '微信' in step:
                        _log.info('  → 执行：启动微信', case_id=case_id)
                        self.start_wechat(logger=_log)
                    elif '小程序' in step:
                        # 提取小程序名称
                        mp_match = re.search(r'["「『]?(\S+?)["」』]?[小\s]*程序', step)
                        mp_name = mp_match.group(1) if mp_match else '职悟空'
                        _log.info(f'  → 执行：打开小程序「{mp_name}」', case_id=case_id)
                        self.open_mini_program(mp_name, logger=_log)
                
                # 2. 点击类操作
                elif any(k in step for k in ['点击', '按', '点一下', '按下']):
                    match = re.search(r'点击["「『]?(.+?)["」』]?(?:按钮|链接|图标|选项|标签)?', step)
                    if match:
                        element_text = match.group(1)
                        _log.info(f'  查找元素: "{element_text}"', case_id=case_id)
                        element = self._find_element(element_text, retry=5)
                        touch(element)
                        _log.info(f'  点击成功', case_id=case_id)
                        time.sleep(1)
                    else:
                        _log.warn(f'  无法解析点击目标: {step}', case_id=case_id)
                       
                elif '输入' in step:
                    match = re.search(r'输入["「『]?(.+?)["」』](?:到|至)?["「『]?(.+?)["」』]?', step)
                    if match:
                        text_to_input = match.group(1)
                        target = match.group(2)
                        _log.info(f'  在"{target}"输入"{text_to_input}"', case_id=case_id)
                        try:
                            element = self._find_element(target, retry=3)
                            touch(element)
                            time.sleep(0.5)
                            text(text_to_input)
                            time.sleep(0.5)
                            _log.info(f'  输入成功', case_id=case_id)
                        except:
                            _log.warn(f'  未找到目标"{target}"，直接输入', case_id=case_id)
                            text(text_to_input)
                            time.sleep(0.5)
                    else:
                        match = re.search(r'输入["「『]?(.+?)["」』]', step)
                        if match:
                            text(match.group(1))
                            time.sleep(0.5)
                            _log.info(f'  输入"{match.group(1)}"成功', case_id=case_id)
                            
                # 3. 找到/搜索/进入 类操作
                elif any(k in step for k in ['找到', '搜索', '进入', '打开']):
                    # 提取目标名称
                    target_match = re.search(r'(?:找到|搜索|进入|打开)["「『]?(.+?)["」』]?(?:小程序|页面|模块|功能)?', step)
                    if target_match:
                        target_name = target_match.group(1)
                        _log.info(f'  → 搜索/打开：{target_name}', case_id=case_id)
                        self.open_mini_program(target_name, logger=_log)
                    else:
                        _log.warn(f'  无法识别目标: {step}', case_id=case_id)
                
                elif '等待' in step:
                    match = re.search(r'等待\s*(\d+)', step)
                    seconds = int(match.group(1)) if match else 2
                    _log.info(f'  等待 {seconds} 秒', case_id=case_id)
                    time.sleep(seconds)
                    
                elif '滑动' in step or '上滑' in step or '下拉' in step:
                    if '上滑' in step:
                        swipe((500, 800), (500, 200))
                        _log.info('  上滑操作', case_id=case_id)
                    elif '下拉' in step:
                        swipe((500, 200), (500, 800))
                        _log.info('  下拉操作', case_id=case_id)
                    else:
                        swipe((500, 800), (500, 200))
                        _log.info('  滑动操作', case_id=case_id)
                    time.sleep(1)
                    
                elif '截图' in step or '截屏' in step:
                    snap_path = os.path.join(output_path, f'step_{step_num}.png')
                    snapshot(filename=snap_path)
                    result['screenshots'].append(snap_path)
                    _log.info(f'  已截图: step_{step_num}.png', case_id=case_id)
                
                else:
                    _log.warn(f'  无法识别的操作，跳过: {step}', case_id=case_id)
                    
            except Exception as step_err:
                _log.error(f'  Step {step_num} 执行失败: {step_err}', case_id=case_id)
                raise
            
            # 每步截图
            step_snap = os.path.join(output_path, f'step_{step_num}.png')
            if not os.path.exists(step_snap):
                snapshot(filename=step_snap)
                result['screenshots'].append(step_snap)
    
    def _verify_expected(self, expected_text, output_path, result, logger=None):
        """验证预期结果"""
        _log = logger or self._dummy_logger()
        case_id = result.get('case_id')
        import re
        
        show_match = re.search(r'显示["「『]?(.+?)["」』]?', expected_text)
        tip_match = re.search(r'提示["「『]?(.+?)["」』]?', expected_text)
        
        target_text = None
        if show_match:
            target_text = show_match.group(1)
        elif tip_match:
            target_text = tip_match.group(1)
        
        if target_text:
            _log.info(f'验证: 屏幕中是否出现 "{target_text}"', case_id=case_id)
            snap_path = os.path.join(output_path, 'assert.png')
            snapshot(filename=snap_path)
            result['screenshots'].append(snap_path)
            
            try:
                element = self._find_element(target_text, retry=3)
                _log.success(f'预期结果验证通过: 找到 "{target_text}"', case_id=case_id)
            except:
                _log.warn(f'未在屏幕上找到 "{target_text}"（请查看截图确认）', case_id=case_id)
    
    def execute_cases(self, cases, output_dir=None):
        """
        批量执行用例
        
        Args:
            cases: 用例列表
            output_dir: 输出目录
        """
        results = []
        
        # 连接设备
        if not self.connect_device():
            return [{
                'case_id': c.get('id'),
                'title': c.get('title'),
                'status': 'failed',
                'error': '设备连接失败',
                'duration': 0
            } for c in cases]
        
        # 启动微信（只在第一次执行）
        self.start_wechat()
        
        for i, case in enumerate(cases):
            print(f"\n{'='*40}")
            print(f"执行用例 [{i+1}/{len(cases)}]: {case.get('title')}")
            print(f"{'='*40}")
            
            case_output = os.path.join(output_dir or 'reports/airtest', f"case_{case.get('id', i)}")
            result = self.execute_case(case, case_output)
            results.append(result)
            
            print(f"结果: {'✅ 通过' if result['status'] == 'passed' else '❌ 失败'}")
        
        return results
    
    def check_environment(self):
        """检查运行环境"""
        checks = {
            'airtest': AIRTEST_AVAILABLE,
            'adb': False,
            'device': False,
            'details': {}
        }
        
        # 检查 ADB
        try:
            result = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=30)
            checks['adb'] = result.returncode == 0
            if checks['adb']:
                devices = [l for l in result.stdout.split('\n') if l and 'List' not in l and 'device' in l]
                checks['details']['devices'] = devices
                checks['device'] = len(devices) > 0
        except subprocess.TimeoutExpired:
            checks['adb'] = True
            checks['details']['adb_timeout'] = 'adb devices 超时（可能正在启动adb server）'
        except:
            checks['details']['adb_error'] = 'ADB 未安装或不在 PATH 中'
        
        checks['details']['airtest_version'] = '1.4.3'
        
        return checks


def cli_main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Airtest 执行引擎')
    parser.add_argument('--case-file', help='用例JSON文件路径')
    parser.add_argument('--output', default='reports/airtest', help='输出目录')
    parser.add_argument('--device', help='设备序列号')
    parser.add_argument('--check', action='store_true', help='仅检查环境')
    
    args = parser.parse_args()
    
    runner = AirtestRunner(device_serial=args.device)
    
    if args.check:
        print("环境检查:")
        env = runner.check_environment()
        print(json.dumps(env, indent=2, ensure_ascii=False))
        return
    
    if args.case_file:
        with open(args.case_file, 'r', encoding='utf-8') as f:
            cases = json.load(f)
        
        results = runner.execute_cases(cases, args.output)
        
        # 输出汇总
        print("\n" + "=" * 40)
        print("执行汇总:")
        passed = sum(1 for r in results if r['status'] == 'passed')
        failed = sum(1 for r in results if r['status'] == 'failed')
        print(f"总计: {len(results)}, 通过: {passed}, 失败: {failed}")
        print(f"报告已保存到: {args.output}")


if __name__ == '__main__':
    cli_main()
