"""
AI 脚本生成器 - 将自然语言用例转换为 Minium 脚本
"""
import os
import re
from datetime import datetime

class AIScriptGenerator:
    """AI 脚本生成器"""
    
    # 常见的UI操作映射
    ACTION_PATTERNS = {
        '点击': 'click',
        '输入': 'input',
        '选择': 'select',
        '滑动': 'swipe',
        '长按': 'long_press',
        '返回': 'navigate_back',
        '等待': 'wait',
        '截图': 'capture',
    }
    
    # 常见的元素类型
    ELEMENT_TYPES = {
        '按钮': 'button',
        '输入框': 'input',
        '文本': 'text',
        '图片': 'image',
        '列表': 'list',
        '弹窗': 'dialog',
    }
    
    def __init__(self):
        self.template = '''# -*- coding: utf-8 -*-
"""
Minium 自动化测试脚本
用例标题: {title}
模块: {module}
优先级: {priority}
生成时间: {generate_time}
"""

import minium
import time

class Test{test_class_name}(minium.MiniTest):
    """
    {title}
    
    前置条件:
    {pre_condition}
    
    测试步骤:
    {steps}
    
    预期结果:
    {expected_result}
    """
    
    def test_{test_method_name}(self):
        """执行测试"""
        # 开始截图
        self.capture("test_start")
        
{test_code}
        
        # 结束截图
        self.capture("test_end")
'''
    
    def generate_script(self, case):
        """
        根据用例生成 Minium 脚本
        
        Args:
            case: 用例字典
            
        Returns:
            str: 生成的脚本代码
        """
        title = case.get('title', '未命名用例')
        module = case.get('module', '默认模块')
        priority = case.get('priority', 'P2')
        pre_condition = case.get('pre_condition', '无')
        steps = case.get('steps', '')
        expected_result = case.get('expected_result', '')
        
        # 生成类名和方法名
        test_class_name = self._to_class_name(title)
        test_method_name = self._to_method_name(title)
        
        # 解析步骤生成代码
        test_code = self._parse_steps(steps)
        
        # 添加断言
        assertion_code = self._generate_assertion(expected_result)
        if assertion_code:
            test_code += "\n        # 断言验证\n" + assertion_code
        
        # 填充模板
        script = self.template.format(
            title=title,
            module=module,
            priority=priority,
            generate_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            pre_condition=pre_condition,
            steps=steps,
            expected_result=expected_result,
            test_class_name=test_class_name,
            test_method_name=test_method_name,
            test_code=test_code
        )
        
        return script
    
    def _parse_steps(self, steps_text):
        """
        解析测试步骤文本，生成对应的代码
        
        Args:
            steps_text: 步骤文本
            
        Returns:
            str: 生成的代码
        """
        if not steps_text:
            return "        # 未提供测试步骤\n        pass"
        
        lines = steps_text.strip().split('\n')
        code_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 尝试匹配 "1. 点击XXX按钮" 这样的格式
            step_code = self._parse_single_step(line)
            if step_code:
                code_lines.append(step_code)
            else:
                # 无法解析的步骤，添加注释
                code_lines.append(f"        # TODO: {line}")
        
        return '\n'.join(code_lines) if code_lines else "        pass"
    
    def _parse_single_step(self, step_text):
        """
        解析单步操作
        
        Args:
            step_text: 单步文本
            
        Returns:
            str: 代码或None
        """
        # 移除序号（如 "1. " "2. "）
        step = re.sub(r'^\d+[\.、]\s*', '', step_text)
        
        # 匹配"点击XXX"
        click_match = re.search(r'点击["\']?(.+?)["\']?(?:按钮|链接|图标)?', step)
        if click_match:
            element = click_match.group(1)
            return f'''        # {step}
        self.page.get_element("{element}").click()
        time.sleep(0.5)'''
        
        # 匹配"输入XXX到YYY"
        input_match = re.search(r'输入["\']?(.+?)["\']?(?:到|至|进)?["\']?(.+?)["\']?(?:输入框|框)?', step)
        if input_match:
            text = input_match.group(1)
            element = input_match.group(2)
            return f'''        # {step}
        self.page.get_element("{element}").input("{text}")
        time.sleep(0.3)'''
        
        # 匹配"等待X秒"
        wait_match = re.search(r'等待\s*(\d+)\s*秒', step)
        if wait_match:
            seconds = wait_match.group(1)
            return f'''        # {step}
        time.sleep({seconds})'''
        
        # 匹配"返回"
        if '返回' in step or '返回上一页' in step:
            return f'''        # {step}
        self.page.navigate_back()'''
        
        # 匹配"截图"
        if '截图' in step or '截屏' in step:
            return f'''        # {step}
        self.capture("screenshot")'''
        
        return None
    
    def _generate_assertion(self, expected_result):
        """
        根据预期结果生成断言代码
        
        Args:
            expected_result: 预期结果文本
            
        Returns:
            str: 断言代码
        """
        if not expected_result:
            return ""
        
        code_lines = []
        
        # 匹配"显示XXX"
        show_match = re.search(r'显示["\']?(.+?)["\']?', expected_result)
        if show_match:
            text = show_match.group(1)
            code_lines.append(f'''        # 验证预期结果: {expected_result}
        element = self.page.get_element("text", inner_text="{text}")
        self.assertTrue(element is not None, "未找到预期的文本: {text}")''')
        
        # 匹配"提示XXX"
        tip_match = re.search(r'提示["\']?(.+?)["\']?', expected_result)
        if tip_match:
            text = tip_match.group(1)
            code_lines.append(f'''        # 验证预期结果: {expected_result}
        # TODO: 添加具体的断言验证
        # element = self.page.get_element("xxx")
        # self.assertIn("{text}", element.inner_text)''')
        
        if not code_lines:
            code_lines.append(f'''        # 验证预期结果: {expected_result}
        # TODO: 请根据实际情况添加断言
        pass''')
        
        return '\n'.join(code_lines)
    
    def _to_class_name(self, text):
        """将文本转换为类名"""
        # 取前10个字符，转为驼峰命名
        words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)[:3]
        return ''.join(w.title() for w in words if w) or 'TestCase'
    
    def _to_method_name(self, text):
        """将文本转换为方法名"""
        # 取前10个字符，转为小写下划线命名
        words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)[:3]
        return '_'.join(w.lower() for w in words if w) or 'test_case'
    
    def save_script(self, case, output_dir='../minium_scripts'):
        """
        保存生成的脚本到文件
        
        Args:
            case: 用例字典
            output_dir: 输出目录
            
        Returns:
            str: 文件路径
        """
        script = self.generate_script(case)
        
        # 确保目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成文件名
        filename = f"test_{self._to_method_name(case.get('title', 'case'))}.py"
        filepath = os.path.join(output_dir, filename)
        
        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(script)
        
        return filepath


if __name__ == '__main__':
    # 测试脚本生成器
    generator = AIScriptGenerator()
    
    test_case = {
        'id': 1,
        'title': '登录页手机号格式校验',
        'module': '登录模块',
        'priority': 'P1',
        'pre_condition': '用户已打开小程序，处于登录页面',
        'steps': '''1. 进入登录页
2. 点击手机号输入框
3. 输入"abc"到手机号输入框
4. 点击提交按钮
5. 等待1秒''',
        'expected_result': '提示手机号格式错误'
    }
    
    print("=" * 60)
    print("AI 脚本生成器测试")
    print("=" * 60)
    
    script = generator.generate_script(test_case)
    print("\n生成的脚本:\n")
    print(script)
    
    # 保存到文件
    filepath = generator.save_script(test_case)
    print(f"\n脚本已保存到: {filepath}")
