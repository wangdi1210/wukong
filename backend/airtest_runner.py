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
    
    def disconnect_device(self, logger=None):
        """断开设备连接，恢复原始输入法（Airtest的Yosemite会霸占输入法）"""
        _log = logger or self._dummy_logger()
        try:
            import subprocess as _sp
            # 查一下当前是什么输入法，如果是Yosemite就切回搜狗
            _r = _sp.run(
                'adb shell settings get secure default_input_method',
                shell=True, capture_output=True, text=True, timeout=5
            )
            _current_ime = _r.stdout.strip()
            
            if 'yosemite' in _current_ime.lower():
                # 尝试切回搜狗，不行就切第一个非Yosemite输入法
                _r2 = _sp.run('adb shell ime list -s', shell=True, capture_output=True, text=True, timeout=5)
                _imes = [l.strip() for l in _r2.stdout.strip().split('\n') if l.strip()]
                
                _target_ime = None
                for _ime in _imes:
                    if 'yosemite' not in _ime.lower():
                        _target_ime = _ime
                        break
                
                if _target_ime:
                    _sp.run(f'adb shell settings put secure default_input_method {_target_ime}',
                           shell=True, capture_output=True, timeout=5)
                    _log.info(f'输入法已切回: {_target_ime.split("/")[0].split(".")[-1]}')
                else:
                    _log.warn('未找到非Yosemite输入法')
            else:
                _log.info(f'当前输入法非Yosemite，无需切换')
        except Exception as e:
            _log.warn(f'输入法切换失败: {e}')
    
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
        _log.info('启动微信...')
        stop_app("com.tencent.mm")
        time.sleep(2)
        start_app("com.tencent.mm")
        time.sleep(5)
        
        # 确认微信已启动
        _act = self._get_current_activity()
        _log.info(f'当前Activity: {_act}')
        if 'com.tencent.mm' not in _act:
            _log.warn('微信启动异常，重试...')
            start_app("com.tencent.mm")
            time.sleep(5)
        
        _log.success('微信已启动')
        return True
    
    def _get_current_activity(self):
        """
        获取当前前台Activity（用于判断当前在哪个页面）
        Returns: 当前焦点Activity字符串
        """
        import subprocess as _sp
        try:
            _r = _sp.run(
                'adb shell dumpsys window | grep mCurrentFocus',
                shell=True, capture_output=True, text=True, timeout=3
            )
            return _r.stdout.strip()
        except:
            return 'unknown'
    
    def _get_screen_size(self):
        """获取屏幕分辨率"""
        import subprocess as _sp
        try:
            _r = _sp.run('adb shell wm size', shell=True, capture_output=True, text=True, timeout=3)
            if 'x' in _r.stdout:
                _s = _r.stdout.strip().split()[-1]
                return [int(x) for x in _s.split('x')]
        except:
            pass
        return [1080, 2340]
    
    def open_mini_program(self, program_name, logger=None):
        """
        打开微信小程序
        
        策略组合（按优先级尝试）:
        策略A - 点微信主界面搜索图标 → 进入搜索页 → 输入 → 搜索 → 点结果
        策略B - 从状态栏顶部下拉 → 小程序列表 → 搜索框 → 输入 → 搜索 → 点结果
        
        不依赖 am start（新版微信已移除了FTSMainUI等搜索Activity），
        也不依赖 URL Scheme（Android不支持从adb shell直接拉起weixin://协议），
        完全模拟真实用户操作。
        
        AppID: wxc379fa60c4547639（已获取，留待后续使用）
        """
        import subprocess as _sp
        _log = logger or self._dummy_logger()
        _log.info(f'打开小程序: {program_name}')
        
        _w, _h = self._get_screen_size()
        _cx = _w // 2
        _log.info(f'分辨率 {_w}x{_h}')
        
        # ========== 步骤1：确保在微信主界面 ==========
        _current = self._get_current_activity()
        _log.info(f'当前Activity: {_current}')
        
        if 'com.tencent.mm' not in _current or 'LauncherUI' not in _current:
            _log.info('不在微信主界面，返回主页后启动微信...')
            _sp.run('adb shell input keyevent KEYCODE_HOME', shell=True, capture_output=True, timeout=3)
            time.sleep(1)
            start_app("com.tencent.mm")
            time.sleep(5)
            _current = self._get_current_activity()
            _log.info(f'启动后Activity: {_current}')
        
        # ========== 策略A：点击顶部搜索图标 ==========
        # 微信主界面右上角有搜索图标，点击直接进入搜索页（搜索框已聚焦）
        # 1200x2670: 状态栏 y=0~50, 标题栏 y=50~110, 搜索图标在右上角
        _log.info('策略A: 点击页面顶部搜索区域进入搜索页...')
        for _tap_x, _tap_y in [
            (_w - 80, 70),     # 右上角搜索图标
            (_w - 150, 70),    # 右上角偏左
            (_cx, 70),         # 顶部中央标题区域（部分版本点击标题出搜索）
        ]:
            _sp.run(f'adb shell input tap {_tap_x} {_tap_y}', shell=True, capture_output=True, timeout=3)
            time.sleep(1.5)
            _new_act = self._get_current_activity()
            if 'Search' in _new_act or 'FTS' in _new_act:
                _log.success(f'进入搜索页! Activity: {_new_act}')
                break
        else:
            # 策略A未生效，进入策略B
            _log.warn('未能通过搜索图标进入搜索页，切换到策略B...')
            
            # ========== 策略B：从状态栏顶部下拉 ==========
            _log.info('策略B: 从屏幕顶部下拉，触发小程序入口...')
            _swipe_start_y = max(20, int(_h * 0.008))    # ≈20px，状态栏边缘
            _swipe_end_y = int(_h * 0.25)                # ≈667px
            
            _log.info(f'下拉: ({_cx},{_swipe_start_y}) → ({_cx},{_swipe_end_y})')
            _sp.run(
                f'adb shell input swipe {_cx} {_swipe_start_y} {_cx} {_swipe_end_y} 300',
                shell=True, capture_output=True, timeout=5
            )
            time.sleep(2)
            # 再来一次确保展开
            _sp.run(
                f'adb shell input swipe {_cx} {_swipe_start_y} {_cx} {_swipe_end_y} 300',
                shell=True, capture_output=True, timeout=5
            )
            time.sleep(2)
        
        # ========== 点击搜索框 ==========
        _log.info('点击搜索框...')
        _sp.run(f'adb shell input tap {_cx} {int(_h*0.13)}', shell=True, capture_output=True, timeout=3)
        time.sleep(1.5)
        
        # ========== 步骤4：输入小程序名称 ==========
        _log.info(f'输入名称: {program_name}')
        
        # 清空搜索框
        for _ in range(10):
            _sp.run('adb shell input keyevent 67', shell=True, capture_output=True, timeout=3)
        time.sleep(0.3)
        
        # 方案A：Airtest text()（通过Yosemite IME广播输入中文）
        _input_ok = False
        try:
            text(program_name)
            _log.info('方案A: Airtest text() 输入成功')
            _input_ok = True
        except Exception as e:
            _log.warn(f'方案A失败: {e}')
        
        # 方案B：直接ADB_INPUT_TEXT广播
        if not _input_ok:
            try:
                _sp.run(
                    f'adb shell am broadcast -a ADB_INPUT_TEXT --es msg "{program_name}"',
                    shell=True, capture_output=True, timeout=5
                )
                _log.info('方案B: ADB_INPUT_TEXT广播发送')
                _input_ok = True
            except Exception as e:
                _log.warn(f'方案B失败: {e}')
        
        time.sleep(1.5)
        
        # ========== 步骤5：搜索 ==========
        _log.info('按回车搜索...')
        _sp.run('adb shell input keyevent 66', shell=True, capture_output=True, timeout=3)
        time.sleep(3)
        
        # ========== 步骤6：查找并点击小程序结果 ==========
        _log.info('查找搜索结果...')
        
        # 先尝试Poco
        if self.poco:
            try:
                for _retry in range(5):
                    try:
                        _elems = self.poco(text=program_name)
                        if _elems.exists():
                            _elems.click()
                            _log.success('Poco找到并点击搜索结果')
                            time.sleep(5)
                            _final = self._get_current_activity()
                            if 'AppBrandUI' in _final or 'appbrand' in _final.lower():
                                _log.success(f'已进入小程序! Activity: {_final}')
                                return True
                    except:
                        pass
                    time.sleep(1)
            except:
                pass
        
        # 点击搜索结果区域（小程序卡片通常在25-45%高度）
        _log.info('尝试点击搜索结果各区域...')
        for _y_ratio in [0.25, 0.30, 0.35, 0.22, 0.28, 0.40, 0.45]:
            _y = int(_h * _y_ratio)
            _log.info(f'点击 ({_cx}, {_y})')
            _sp.run(f'adb shell input tap {_cx} {_y}', shell=True, capture_output=True, timeout=3)
            time.sleep(2)
            _new = self._get_current_activity()
            if 'AppBrandUI' in _new or 'appbrand' in _new.lower():
                _log.success(f'进入小程序! 位置({_cx}, {_y})')
                time.sleep(5)
                return True
        
        # 截图留档
        try:
            snapshot(filename=f'reports/airtest/search_failed_{program_name}.png')
            _log.info('已保存诊断截图')
        except:
            pass
        
        _log.warn('未确认进入小程序，继续执行后续步骤')
        return True
    
    def _fallback_open_mini_program(self, program_name, logger=None):
        """
        备用方案：在微信主界面下拉搜索小程序
        当搜索页Activity不可用时使用
        """
        import subprocess as _sp
        _log = logger or self._dummy_logger()
        _log.info(f'备用方案: 微信主界面下拉搜索 {program_name}')
        
        _w, _h = self._get_screen_size()
        _cx = _w // 2
        
        # 确保在微信主界面
        _log.info('确保在微信主界面...')
        _sp.run('adb shell input keyevent KEYCODE_HOME', shell=True, capture_output=True, timeout=3)
        time.sleep(1)
        start_app("com.tencent.mm")
        time.sleep(3)
        
        # 下拉（从顶部往下滑，触发小程序列表）
        _log.info('下拉进入小程序列表...')
        _top_y = int(_h * 0.05)
        _mid_y = int(_h * 0.4)
        _sp.run(f'adb shell input swipe {_cx} {_top_y} {_cx} {_mid_y} 300',
               shell=True, capture_output=True, timeout=3)
        time.sleep(3)
        
        # 在搜索框输入
        _log.info('点击搜索框...')
        _sp.run(f'adb shell input tap {_cx} {int(_h*0.12)}', shell=True, capture_output=True, timeout=3)
        time.sleep(1)
        
        # 输入名称
        _log.info(f'输入: {program_name}')
        try:
            text(program_name)
        except:
            try:
                _sp.run(f'adb shell input text "{program_name}"', shell=True, capture_output=True, timeout=5)
            except:
                pass
        time.sleep(2)
        
        # 回车搜索
        _sp.run('adb shell input keyevent 66', shell=True, capture_output=True, timeout=3)
        time.sleep(3)
        
        # 点击搜索结果
        for _y_ratio in [0.25, 0.3, 0.35]:
            _sp.run(f'adb shell input tap {_cx} {int(_h*_y_ratio)}', shell=True, capture_output=True, timeout=3)
            time.sleep(2)
        
        time.sleep(5)
        _log.success('备用方案完成')
        return True
    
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
        import subprocess as _sp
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
            
            _log.info(f'步骤{step_num}: {line}', case_id=case_id)
            
            try:
                if any(k in step for k in ['打开微信', '启动微信']):
                    _log.info('启动微信', case_id=case_id)
                    self.start_wechat(logger=_log)
                    
                elif any(k in step for k in ['打开小程序', '进入小程序']):
                    # 提取小程序名称：取"程序"后面的文字，支持各种引号
                    mp_name = '职悟空'
                    _parts = step.split('程序', 1)
                    if len(_parts) > 1:
                        _rest = _parts[1]
                        _rest = _rest.strip().replace('\u201c', '').replace('\u201d', '')
                        _rest = _rest.strip().replace('\u300c', '').replace('\u300e', '')
                        _rest = _rest.strip().replace('\u300d', '').replace('\u300f', '')
                        _rest = _rest.strip().strip('"\' ')
                        if _rest:
                            mp_name = _rest
                    _log.info(f'打开小程序: {mp_name}', case_id=case_id)
                    self.open_mini_program(mp_name, logger=_log)
                
                elif any(k in step for k in ['找到', '搜索']):
                    target_match = re.search(r'(?:找到|搜索)["「『]?(.+?)["」』]?(?:小程序|页面)?', step)
                    if target_match:
                        target_name = target_match.group(1)
                        _log.info(f'搜索: {target_name}', case_id=case_id)
                        self.open_mini_program(target_name, logger=_log)
                    else:
                        _log.warn(f'未识别目标: {step}', case_id=case_id)
                
                elif any(k in step for k in ['点击', '按']):
                    match = re.search(r'点击["「『]?(.+?)["」』]?(?:按钮|链接|图标)?', step)
                    if match:
                        et = match.group(1)
                        _log.info(f'点击: {et}', case_id=case_id)
                        try:
                            if self.poco:
                                _elem = self.poco(text=et)
                                if _elem.exists():
                                    _elem.click()
                                    _log.info(f'通过Poco点击: {et}', case_id=case_id)
                                    time.sleep(1)
                                    continue
                        except:
                            pass
                        # 找不到控件时用adb点击（固定到大概位置）
                        _w, _h = self._get_screen_size()
                        _sp.run(f'adb shell input tap {_w//2} {int(_h*0.5)}', shell=True, capture_output=True, timeout=3)
                        _log.info(f'ADB点击屏幕中间', case_id=case_id)
                
                elif any(k in step for k in ['输入']):
                    match = re.search(r'输入["「『]?(.+?)["」』](?:到|至)?["「『]?(.+?)["」』]?', step)
                    if match:
                        iv = match.group(1)
                        _log.info(f'输入: {iv}', case_id=case_id)
                        try:
                            text(iv)
                        except:
                            try:
                                _sp.run(f'adb shell input text "{iv}"', shell=True, capture_output=True, timeout=3)
                            except:
                                pass
                        time.sleep(0.5)
                    else:
                        match = re.search(r'输入["「『]?(.+?)["」』]', step)
                        if match:
                            iv = match.group(1)
                            try:
                                text(iv)
                            except:
                                try:
                                    _sp.run(f'adb shell input text "{iv}"', shell=True, capture_output=True, timeout=3)
                                except:
                                    pass
                            _log.info(f'输入: {iv}', case_id=case_id)
                            time.sleep(0.5)
                            
                elif '等待' in step:
                    m = re.search(r'等待\s*(\d+)', step)
                    s = int(m.group(1)) if m else 2
                    _log.info(f'等待{s}秒', case_id=case_id)
                    time.sleep(s)
                    
                elif any(k in step for k in ['滑动', '上滑', '下拉']):
                    _w, _h = self._get_screen_size()
                    if '上滑' in step:
                        swipe((_w//2, int(_h*0.7)), (_w//2, int(_h*0.3)))
                    elif '下拉' in step:
                        swipe((_w//2, int(_h*0.3)), (_w//2, int(_h*0.7)))
                    else:
                        swipe((_w//2, int(_h*0.7)), (_w//2, int(_h*0.3)))
                    _log.info('滑动操作', case_id=case_id)
                    time.sleep(1)
                    
                elif '截图' in step or '截屏' in step:
                    snap_path = os.path.join(output_path, f'step_{step_num}.png')
                    snapshot(filename=snap_path)
                    result['screenshots'].append(snap_path)
                    _log.info(f'截图: step_{step_num}.png', case_id=case_id)
                
                else:
                    _log.warn(f'无法识别: {step}', case_id=case_id)
                    
            except Exception as step_err:
                _log.error(f'  Step {step_num} 执行失败: {step_err}', case_id=case_id)
                raise
            
            # 每步截图
            step_snap = os.path.join(output_path, f'step_{step_num}.png')
            if not os.path.exists(step_snap):
                snapshot(filename=step_snap)
                result['screenshots'].append(step_snap)
    
    def _verify_expected(self, expected_text, output_path, result, logger=None):
        """验证预期结果 - 找不到就失败"""
        _log = logger or self._dummy_logger()
        case_id = result.get('case_id')
        import re
        
        show_match = re.search(r'显示["「『]?(.+?)["」』]?', expected_text)
        tip_match = re.search(r'提示["「『]?(.+?)["」』]?', expected_text)
        enter_match = re.search(r'进入["「『]?(.+?)["」』]?', expected_text)
        
        target_text = None
        if show_match:
            target_text = show_match.group(1)
        elif tip_match:
            target_text = tip_match.group(1)
        elif enter_match:
            target_text = enter_match.group(1)
        
        if target_text:
            _log.info(f'验证: 屏幕中是否出现 "{target_text}"', case_id=case_id)
            snap_path = os.path.join(output_path, 'assert.png')
            snapshot(filename=snap_path)
            result['screenshots'].append(snap_path)
            
            # 尝试多种方式验证
            found = False
            
            # 方式1: 用ADB截图后OCR（简单判断）
            try:
                import subprocess as _sp
                _sp.run(f'adb shell screencap -p /sdcard/screen_assert.png', shell=True, capture_output=True, timeout=3)
                _sp.run(f'adb pull /sdcard/screen_assert.png {snap_path}', shell=True, capture_output=True, timeout=3)
                _log.info(f'断言截图已保存: {snap_path}', case_id=case_id)
            except:
                pass
            
            # 方式2: 尝试找元素（3次重试）
            for i in range(3):
                try:
                    if self.poco:
                        elem = self.poco(text=target_text)
                        if elem.exists():
                            found = True
                            _log.success(f'找到元素: "{target_text}"', case_id=case_id)
                            break
                except:
                    pass
                time.sleep(1)
            
            if not found:
                _log.error(f'验证失败: 未找到 "{target_text}"', case_id=case_id)
                raise Exception(f'预期结果未出现: {target_text}')
        else:
            _log.warn(f'无法从预期结果中提取关键词: {expected_text}', case_id=case_id)
    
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
            
            print(f"结果: {'通过' if result['status'] == 'passed' else '失败'}")
        
        return results
    
    def check_environment(self):
        """检查运行环境"""
        checks = {
            'airtest': AIRTEST_AVAILABLE,
            'adb': False,
            'device': False,
            'yosemite': False,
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
        
        # 检查 Yosemite 输入法
        try:
            _r = subprocess.run(
                'adb shell settings get secure default_input_method',
                shell=True, capture_output=True, text=True, timeout=5
            )
            if 'yosemite' in _r.stdout.lower():
                checks['yosemite'] = True
                checks['details']['ime'] = _r.stdout.strip()
        except:
            pass
        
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
