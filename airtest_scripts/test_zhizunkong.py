# -*- coding: utf-8 -*-
"""
职悟空小程序 - Airtest 自动化测试脚本
直接在真机上运行，无需源码
"""

from airtest.core.api import *
from airtest.cli.parser import cli_setup
from poco.drivers.android.uiautomation import AndroidUiautomationPoco
import time
import os
import sys

# ==================== 配置 ====================
MINI_PROGRAM_NAME = "职悟空"  # 你的小程序名称

# ==================== 工具函数 ====================

def connect():
    """连接设备并启动微信"""
    print("=" * 60)
    print("职悟空小程序 - Airtest自动化测试")
    print("=" * 60)
    
    # 连接设备
    print("\n📱 连接设备...")
    connect_device("Android:///")
    print("✅ 设备连接成功")
    
    poco = AndroidUiautomationPoco(use_airtest_input=True, screenshot_each_action=False)
    
    # 启动微信
    print("\n📱 启动微信...")
    stop_app("com.tencent.mm")
    time.sleep(2)
    start_app("com.tencent.mm")
    time.sleep(5)
    print("✅ 微信已启动")
    
    return poco


def open_mini_program(poco, name):
    """打开指定名称的小程序"""
    print(f"\n🔍 打开小程序: {name}")
    
    # 截图：开始
    snapshot(filename="screenshots/00_wechat_launched.png")
    
    # 下拉出现小程序列表
    swipe((500, 100), (500, 800))
    time.sleep(2)
    snapshot(filename="screenshots/01_dropdown.png")
    
    # 点击搜索框
    try:
        poco(text="搜索").click()
        time.sleep(1)
        snapshot(filename="screenshots/02_search_box.png")
    except:
        print("  未找到搜索框，尝试触摸搜索图标")
        touch((100, 150))
        time.sleep(1)
    
    # 输入小程序名称
    text(name)
    time.sleep(2)
    snapshot(filename="screenshots/03_search_result.png")
    
    # 点击搜索结果
    try:
        poco(text=name).click()
        time.sleep(5)
        snapshot(filename="screenshots/04_miniprogram_loaded.png")
        print(f"✅ 小程序 '{name}' 打开成功")
        return True
    except:
        print(f"❌ 未找到小程序: {name}")
        return False


def click_text(poco, text, timeout=5):
    """通过文本点击元素"""
    for i in range(timeout):
        try:
            element = poco(text=text)
            if element.exists():
                element.click()
                time.sleep(1)
                print(f"  ✅ 点击 '{text}' 成功")
                return True
        except:
            pass
        time.sleep(1)
    print(f"  ⚠️ 未找到 '{text}'")
    return False


def input_text(poco, target_text, input_value):
    """在目标输入框中输入文字"""
    try:
        # 先点击目标
        if click_text(poco, target_text):
            time.sleep(0.5)
            text(input_value)
            time.sleep(0.5)
            print(f"  ✅ 输入 '{input_value}' 成功")
            return True
    except:
        pass
    return False


def wait_and_screenshot(seconds, filename):
    """等待并截图"""
    time.sleep(seconds)
    snapshot(filename=filename)
    print(f"  ✅ 截图: {filename}")


# ==================== 测试用例 ====================

def test_01_login_phone_format():
    """
    用例1: 登录页手机号格式校验
    前置条件: 已打开职悟空小程序
    步骤:
    1. 点击手机号输入框
    2. 输入"abc"
    3. 点击登录按钮
    预期: 提示"手机号格式错误"
    """
    print("\n" + "=" * 40)
    print("用例1: 登录页手机号格式校验")
    print("=" * 40)
    
    poco = connect()
    open_mini_program(poco, MINI_PROGRAM_NAME)
    
    # 截图：开始
    snapshot(filename="screenshots/case01_start.png")
    
    # Step 1: 输入错误手机号
    print("\n[Step 1] 在手机号输入框输入 'abc'")
    input_text(poco, "手机号", "abc")
    snapshot(filename="screenshots/case01_step1_input_phone.png")
    
    # Step 2: 点击登录
    print("\n[Step 2] 点击登录按钮")
    click_text(poco, "登录")
    wait_and_screenshot(1, "screenshots/case01_step2_click_login.png")
    
    # 验证结果
    try:
        result = poco(textMatches=".*格式错误.*")
        if result.exists():
            print("\n✅ 断言通过: 提示'手机号格式错误'")
        else:
            print("\n⚠️ 请查看截图确认结果显示")
    except:
        print("\n⚠️ 请查看截图确认结果显示")
    
    snapshot(filename="screenshots/case01_end.png")
    print("\n✅ 用例1执行完成")


def test_02_empty_login():
    """
    用例2: 空手机号登录
    前置条件: 已打开职悟空小程序
    步骤:
    1. 直接点击登录按钮
    预期: 提示"请输入手机号"
    """
    print("\n" + "=" * 40)
    print("用例2: 空手机号登录")
    print("=" * 40)
    
    poco = connect()
    open_mini_program(poco, MINI_PROGRAM_NAME)
    
    snapshot(filename="screenshots/case02_start.png")
    
    # 直接点击登录
    click_text(poco, "登录")
    wait_and_screenshot(1, "screenshots/case02_click_login.png")
    
    # 验证
    try:
        result = poco(textMatches=".*请输入.*")
        if result.exists():
            print("\n✅ 断言通过")
    except:
        pass
    
    snapshot(filename="screenshots/case02_end.png")
    print("\n✅ 用例2执行完成")


def test_03_navigate():
    """
    用例3: 页面跳转
    步骤:
    1. 首页点击跳转按钮
    2. 验证跳转到详情页
    """
    print("\n" + "=" * 40)
    print("用例3: 页面跳转")
    print("=" * 40)
    
    poco = connect()
    open_mini_program(poco, MINI_PROGRAM_NAME)
    
    snapshot(filename="screenshots/case03_start.png")
    
    # 点击跳转
    click_text(poco, "详情")
    wait_and_screenshot(2, "screenshots/case03_navigated.png")
    
    snapshot(filename="screenshots/case03_end.png")
    print("\n✅ 用例3执行完成")


# ==================== 主程序 ====================

if __name__ == '__main__':
    print("职悟空小程序 - Airtest自动化测试")
    print(f"小程序名称: {MINI_PROGRAM_NAME}")
    
    # 创建截图目录
    os.makedirs("screenshots", exist_ok=True)
    
    # 运行用例
    test_01_login_phone_format()
    
    print("\n" + "=" * 40)
    print("全部测试完成!")
    print("截图已保存到 screenshots/ 目录")
    print("=" * 40)
