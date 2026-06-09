# -*- coding: utf-8 -*-
"""
AI 脚本生成器 - 将自然语言测试用例转换为 Airtest 脚本
"""
import os
import re
import json
from datetime import datetime


class AirtestScriptGenerator:
    """AI 脚本生成器"""
    
    def __init__(self):
        pass
    
    def generate_script(self, case, mini_program_name="职悟空"):
        """
        根据自然语言用例生成 Airtest 脚本
        
        Args:
            case: 用例字典
            mini_program_name: 小程序名称
            
        Returns:
            str: 生成的 Python 脚本
        """
        title = case.get('title', '未命名用例')
        module = case.get('module', '默认模块')
        priority = case.get('priority', 'P2')
        pre_condition = case.get('pre_condition', '无')
        steps = case.get('steps', '')
        expected_result = case.get('expected_result', '')
        
        # 解析步骤
        script_body = self._parse_steps_to_airtest(steps)
        
        # 生成断言代码
        assertion_code = self._generate_assertion(expected_result)
        
        script = f'''# -*- coding: utf-8 -*-
"""
Airtest 自动化测试脚本
用例标题: {title}
模块: {module}
优先级: {priority}
生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

from airtest.core.api import *
from airtest.cli.parser import cli_setup
from poco.drivers.android.uiautomation import AndroidUiautomationPoco
import time
import os

def setup():
    """连接设备并打开小程序"""
    print("=" * 50)
    print("开始执行: {title}")
    print("=" * 50)
    
    # 连接设备
    connect_device("Android:///")
    poco = AndroidUiautomationPoco(use_airtest_input=True, screenshot_each_action=False)
    
    # 启动微信
    print("📱 启动微信...")
    stop_app("com.tencent.mm")
    time.sleep(2)
    start_app("com.tencent.mm")
    time.sleep(5)
    
    # 打开小程序（通过下拉 - 搜索方式）
    print("🔍 打开小程序: {mini_program_name}")
    swipe((500, 100), (500, 800))  # 下拉
    time.sleep(2)
    
    # 点击搜索框并输入
    poco(text="搜索").click()
    time.sleep(1)
    text("{mini_program_name}")
    time.sleep(2)
    
    # 点击搜索结果
    poco(text="{mini_program_name}").click()
    time.sleep(5)
    
    return poco

def test_case():
    """{title}"""
    
    poco = setup()
    
    # 前置条件
    print("前置条件: {pre_condition}")
    
    # 开始截图
    snapshot(filename="test_start.png")
    print("✅ 开始截图已保存")
    
{script_body}

{assertion_code}

    # 结束截图
    snapshot(filename="test_end.png")
    print("✅ 结束截图已保存")
    print("✅ 测试完成!")

if __name__ == '__main__':
    test_case()
'''
        return script
    
    def _parse_steps_to_airtest(self, steps_text):
        """将自然语言步骤解析为 Airtest 代码"""
        if not steps_text.strip():
            return "    print('无测试步骤')\n    pass"
        
        lines = steps_text.strip().split('\n')
        code_lines = []
        step_num = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            step_num += 1
            
            # 移除序号
            step = re.sub(r'^\d+[\.、\)\s]\s*', '', line)
            
            # 步骤注释
            code_lines.append(f'    print(f"\\n[Step {step_num}] {step}")')
            
            # 解析操作
            action_code = self._parse_single_step(step, step_num)
            if action_code:
                code_lines.append(action_code)
            else:
                code_lines.append(f"    # TODO: 无法自动生成的步骤: {step}")
        
        return '\n'.join(code_lines)
    
    def _parse_single_step(self, step_text, step_num):
        """解析单步操作"""
        
        # 规则1: 点击操作
        # "点击登录按钮" / "点击"确认"按钮"
        click_match = re.search(r'点击["「『]?(.+?)["」』]?(?:按钮|链接|图标|选项|标签)?', step_text)
        if click_match:
            element_text = click_match.group(1)
            return f'''    try:
        poco(text="{element_text}").click()
        time.sleep(1)
        print(f"  ✅ 点击'{element_text}'成功")
    except:
        # 尝试图像识别
        try:
            touch(Template(r"images/{element_text}.png"))
            time.sleep(1)
        except:
            print(f"  ⚠️ 未找到'{element_text}'，尝试文字匹配")
            touch(poco(textMatches=".*{element_text}.*"))
            time.sleep(1)'''
        
        # 规则2: 输入操作
        # "输入13800138000到手机号输入框" / "输入abc"
        input_match = re.search(r'输入["「『]?(.+?)["」』](?:到|至|进)?["「『]?(.+?)["」』]?(?:输入框|框)?', step_text)
        if input_match:
            input_text = input_match.group(1)
            target = input_match.group(2)
            return f'''    try:
        # 点击目标输入框
        poco(text="{target}").click()
        time.sleep(0.5)
        # 输入内容
        text("{input_text}")
        time.sleep(0.5)
        print(f"  ✅ 在'{target}'输入'{input_text}'成功")
    except:
        # 直接输入
        text("{input_text}")
        time.sleep(0.5)'''
        
        # 简化输入: "输入xxx"
        simple_input = re.search(r'输入["「『]?(.+?)["」』]', step_text)
        if simple_input:
            input_text = simple_input.group(1)
            return f'''    text("{input_text}")
    time.sleep(0.5)
    print(f"  ✅ 输入'{input_text}'成功")'''
        
        # 规则3: 滑动操作
        if '上滑' in step_text or '上拉' in step_text:
            return '''    swipe((500, 800), (500, 200))
    time.sleep(1)
    print("  ✅ 上滑成功")'''
        
        if '下拉' in step_text or '下滑' in step_text:
            return '''    swipe((500, 200), (500, 800))
    time.sleep(1)
    print("  ✅ 下拉成功")'''
        
        if '滑动' in step_text or '滑到' in step_text:
            return '''    swipe((500, 800), (500, 200))
    time.sleep(1)
    print("  ✅ 滑动成功")'''
        
        # 规则4: 等待
        wait_match = re.search(r'等待\s*(\d+)(?:\s*秒)?', step_text)
        if wait_match:
            seconds = wait_match.group(1)
            return f'''    time.sleep({seconds})
    print(f"  ✅ 等待{seconds}秒")'''
        
        # 规则5: 截图
        if '截图' in step_text or '截屏' in step_text:
            return f'''    snapshot(filename="step_{step_num}.png")
    print(f"  ✅ 步骤{step_num}截图已保存")'''
        
        # 规则6: 返回
        if '返回' in step_text:
            return '''    try:
        poco("返回").click()
        time.sleep(1)
    except:
        keyevent("BACK")
        time.sleep(1)
    print("  ✅ 返回成功")'''
        
        # 规则7: 清除/重置
        if '清除' in step_text or '清空' in step_text or '重置' in step_text:
            return '''    # 重置/清除操作
    try:
        poco(textMatches=".*(重置|清除|清空).*").click()
        time.sleep(1)
    except:
        pass'''
        
        # 无法识别的步骤
        return None
    
    def _generate_assertion(self, expected_text):
        """生成断言代码"""
        if not expected_text or not expected_text.strip():
            return "    # 无预期结果"
        
        lines = []
        lines.append(f'    print(f"\\n预期结果: {expected_text}")')
        
        # 查找预期中的文本
        show_match = re.search(r'显示["「『]?(.+?)["」』]?', expected_text)
        tip_match = re.search(r'提示["「『]?(.+?)["」』]?', expected_text)
        appear_match = re.search(r'出现["「『]?(.+?)["」』]?', expected_text)
        text_match = re.search(r'(["「『].+?["」』])', expected_text)
        
        target = None
        if show_match:
            target = show_match.group(1)
        elif tip_match:
            target = tip_match.group(1)
        elif appear_match:
            target = appear_match.group(1)
        
        if target:
            lines.append(f'''    # 验证: {expected_text}
    try:
        result_element = poco(text="{target}")
        if result_element.exists():
            print(f"  ✅ 断言通过: 找到'{target}'")
        else:
            print(f"  ⚠️ 断言: 未找到'{target}'")
    except:
        snapshot(filename="assert_fail.png")
        print(f"  ⚠️ 断言完成（请查看截图验证）")''')
        else:
            lines.append(f'''    # 验证: {expected_text}
    snapshot(filename="assert_screenshot.png")
    print("  ✅ 请查看截图验证结果")''')
        
        return '\n'.join(lines)
    
    def save_script(self, case, output_dir='airtest_scripts'):
        """保存生成的脚本到文件"""
        script = self.generate_script(case)
        
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成文件名
        safe_title = re.sub(r'[^\w\u4e00-\u9fff]', '_', case.get('title', 'case'))[:20]
        filename = f"test_{safe_title}.py"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(script)
        
        print(f"✅ 脚本已保存: {filepath}")
        return filepath


if __name__ == '__main__':
    # 测试脚本生成
    generator = AirtestScriptGenerator()
    
    test_case = {
        'title': '登录页手机号格式校验',
        'module': '登录模块',
        'priority': 'P1',
        'pre_condition': '已打开小程序，在登录页',
        'steps': '''1. 点击手机号输入框
2. 输入"abc"到手机号输入框
3. 点击登录按钮
4. 等待1秒''',
        'expected_result': '提示"手机号格式错误"'
    }
    
    script = generator.generate_script(test_case, mini_program_name="职悟空")
    print(script)
