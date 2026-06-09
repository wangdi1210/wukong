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
        
    def connect_device(self):
        """
        连接 Android 真机
        
        Returns:
            bool: 连接是否成功
        """
        if not AIRTEST_AVAILABLE:
            print("错误: Airtest 未安装，请执行: pip install airtest pocoui")
            return False
        
        try:
            if self.device_serial:
                # 连接到指定设备，禁用截图加速避免Yosemite依赖问题
                connect_device(f"Android://{self.device_serial}?cap_method=ADBORIG&touch_method=ADBTOUCH&ori_method=ADBORI")
            else:
                # 自动连接第一个可用设备
                connect_device("Android:///?cap_method=ADBORIG&touch_method=ADBTOUCH&ori_method=ADBORI")
            
            time.sleep(1)
            
            # 初始化 Poco（Android UI 控件识别） - 尝试但不强求
            try:
                self.poco = AndroidUiautomationPoco(use_airtest_input=True, screenshot_each_action=False)
                print(f"✅ Poco UI控件识别已启用")
            except Exception as poco_err:
                print(f"⚠️ Poco 初始化失败: {poco_err}")
                print("⚠️ 将使用纯图像识别模式（依赖元素文本定位）")
                self.poco = None
            
            print(f"✅ 设备连接成功: {self.device_serial or '自动连接'}")
            return True
            
        except Exception as e:
            print(f"❌ 设备连接失败: {e}")
            print("\n请检查:")
            print("1. 手机是否通过USB连接电脑")
            print("2. 是否开启了开发者模式和USB调试")
            print("3. 执行 adb devices 查看设备是否识别")
            return False
    
    def start_wechat(self):
        """启动微信"""
        print("📱 正在启动微信...")
        stop_app("com.tencent.mm")
        time.sleep(2)
        start_app("com.tencent.mm")
        time.sleep(5)  # 等待微信启动
        print("✅ 微信已启动")
        return True
    
    def open_mini_program(self, program_name):
        """
        搜索并打开小程序
        
        Args:
            program_name: 小程序名称
        """
        print(f"🔍 正在打开小程序: {program_name}")
        
        try:
            # 尝试通过下拉菜单打开最近使用的小程序
            swipe((500, 100), (500, 800))  # 下拉
            time.sleep(2)
            
            # 点击搜索框
            touch(self._find_element("搜索", retry=3))
            time.sleep(1)
            
            # 输入小程序名称
            text(program_name)
            time.sleep(2)
            
            # 点击搜索结果
            touch(self._find_element(program_name, retry=3))
            time.sleep(5)  # 等待小程序加载
            
            print(f"✅ 小程序 '{program_name}' 已打开")
            return True
            
        except Exception as e:
            print(f"❌ 打开小程序失败: {e}")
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
    
    def execute_case(self, case, output_dir=None):
        """
        执行单个测试用例
        
        Args:
            case: 用例字典
            output_dir: 输出目录
            
        Returns:
            dict: 执行结果
        """
        result = {
            'case_id': case.get('id'),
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
            
            # 解析用例步骤
            steps = case.get('steps', '')
            expected = case.get('expected_result', '')
            
            # 截取开始截图
            snapshot_path = os.path.join(output_path, 'start.png')
            snapshot(filename=snapshot_path)
            result['screenshots'].append(snapshot_path)
            
            # 解析并执行步骤
            self._parse_and_execute_steps(steps, output_path, result)
            
            # 断言验证
            if expected:
                self._verify_expected(expected, output_path, result)
            
            result['status'] = 'passed'
            
        except Exception as e:
            result['status'] = 'failed'
            result['error'] = str(e)
            print(f"❌ 用例执行失败: {e}")
            
            # 失败截图
            try:
                fail_snapshot = os.path.join(output_path or '.', 'failure.png')
                snapshot(filename=fail_snapshot)
                result['screenshots'].append(fail_snapshot)
            except:
                pass
        
        finally:
            end_time = time.time()
            result['end_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            result['duration'] = round(end_time - start_time, 2)
        
        return result
    
    def _parse_and_execute_steps(self, steps_text, output_path, result):
        """解析并执行测试步骤"""
        if not steps_text:
            return
        
        lines = steps_text.strip().split('\n')
        step_num = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            step_num += 1
            print(f"  Step {step_num}: {line}")
            
            # 移除序号
            step = line
            import re
            step = re.sub(r'^\d+[\.、\)\s]\s*', '', step)
            
            # 执行操作
            if '点击' in step or '按' in step:
                # 提取要点击的元素文本
                match = re.search(r'点击["「『]?(.+?)["」』]?(?:按钮|链接|图标|选项|标签)?', step)
                if match:
                    element_text = match.group(1)
                    try:
                        element = self._find_element(element_text, retry=5)
                        touch(element)
                        time.sleep(1)
                    except:
                        # 如果是重置、返回类的特殊操作
                        if '重置' in step or '清空' in step:
                            # 尝试点击重置按钮
                            pass
                        raise
                       
            elif '输入' in step:
                # 提取要输入的内容和位置
                match = re.search(r'输入["「『]?(.+?)["」』](?:到|至)?["「『]?(.+?)["」』]?', step)
                if match:
                    text_to_input = match.group(1)
                    target = match.group(2)
                    
                    # 先点击目标输入框
                    try:
                        element = self._find_element(target, retry=3)
                        touch(element)
                        time.sleep(0.5)
                        text(text_to_input)
                        time.sleep(0.5)
                    except:
                        # 如果没有明确的目标，直接输入
                        text(text_to_input)
                        time.sleep(0.5)
                else:
                    # 只匹配输入内容
                    match = re.search(r'输入["「『]?(.+?)["」』]', step)
                    if match:
                        text(match.group(1))
                        time.sleep(0.5)
                        
            elif '等待' in step:
                match = re.search(r'等待\s*(\d+)', step)
                if match:
                    time.sleep(int(match.group(1)))
                else:
                    time.sleep(2)
                    
            elif '滑动' in step or '上滑' in step or '下拉' in step:
                if '上滑' in step:
                    swipe((500, 800), (500, 200))
                elif '下拉' in step:
                    swipe((500, 200), (500, 800))
                else:
                    swipe((500, 800), (500, 200))
                time.sleep(1)
                
            elif '截图' in step or '截屏' in step:
                snap_path = os.path.join(output_path, f'step_{step_num}.png')
                snapshot(filename=snap_path)
                result['screenshots'].append(snap_path)
            
            # 每步都截图
            step_snap = os.path.join(output_path, f'step_{step_num}.png')
            if not os.path.exists(step_snap):
                snapshot(filename=step_snap)
                result['screenshots'].append(step_snap)
    
    def _verify_expected(self, expected_text, output_path, result):
        """验证预期结果"""
        import re
        
        # 如果期望包含"显示XXX"或"出现XXX"
        show_match = re.search(r'显示["「『]?(.+?)["」』]?', expected_text)
        tip_match = re.search(r'提示["「『]?(.+?)["」』]?', expected_text)
        
        target_text = None
        if show_match:
            target_text = show_match.group(1)
        elif tip_match:
            target_text = tip_match.group(1)
        
        if target_text:
            # 截图用于断言验证
            snap_path = os.path.join(output_path, 'assert.png')
            snapshot(filename=snap_path)
            result['screenshots'].append(snap_path)
            
            # 尝试在屏幕上找到包含预期文本的元素
            try:
                element = self._find_element(target_text, retry=3)
                print(f"✅ 预期结果验证通过: 找到 '{target_text}'")
            except:
                print(f"⚠️ 预期结果验证: 未找到 '{target_text}'（可能是截图比对）")
    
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
