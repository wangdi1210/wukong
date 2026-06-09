# -*- coding: utf-8 -*-
"""
环境检查脚本 - 检查ADB设备和Airtest环境
运行: python check_env.py
"""
import sys
import subprocess
import json

print("=" * 60)
print("职悟空UI自动化测试 - 环境检查")
print("=" * 60)

# 1. 检查 Python
print(f"\n1️⃣ Python 版本")
print(f"   Python: {sys.version}")
print(f"   ✅ Python 检查通过")

# 2. 检查 Airtest
print(f"\n2️⃣ Airtest 安装")
try:
    import airtest
    print(f"   Airtest: {airtest.__version__}")
    print(f"   ✅ Airtest 已安装")
except ImportError:
    print(f"   ❌ Airtest 未安装")
    print(f"   请执行: pip install airtest")

# 3. 检查 Poco
print(f"\n3️⃣ Poco 安装")
try:
    import poco
    print(f"   Poco: {poco.__version__}")
    print(f"   ✅ Poco 已安装")
except ImportError:
    print(f"   ❌ Poco 未安装")
    print(f"   请执行: pip install pocoui")

# 4. 检查 ADB
print(f"\n4️⃣ ADB (Android Debug Bridge)")
try:
    result = subprocess.run(['adb', 'version'], capture_output=True, text=True, timeout=5)
    if result.returncode == 0:
        version_line = result.stdout.strip().split('\n')[0]
        print(f"   ADB: {version_line}")
        print(f"   ✅ ADB 已安装")
    else:
        print(f"   ❌ ADB 命令返回异常")
except FileNotFoundError:
    print(f"   ❌ ADB 未安装或不在 PATH 中")
    print(f"   请安装 Android SDK 或单独下载 adb: https://developer.android.com/studio/releases/platform-tools")

# 5. 检查已连接的设备
print(f"\n5️⃣ Android 设备")
try:
    result = subprocess.run(['adb', 'devices'], capture_output=True, text=True, timeout=5)
    if result.returncode == 0:
        output = result.stdout.strip()
        print(f"   命令输出:")
        for line in output.split('\n'):
            print(f"   {line}")
        
        lines = output.split('\n')
        devices = [l.split('\t')[0] for l in lines[1:] if l.strip() and 'device' in l and 'offline' not in l]
        
        if devices:
            print(f"   ✅ 已连接 {len(devices)} 台设备:")
            for d in devices:
                print(f"      - {d}")
        else:
            print(f"   ❌ 未连接任何设备")
            print(f"   请检查:")
            print(f"     1. 手机通过USB连接电脑")
            print(f"     2. 开启开发者模式（设置 → 关于手机 → 连续点击版本号7次）")
            print(f"     3. 开启USB调试（设置 → 开发者选项 → USB调试）")
            print(f"     4. 手机上点击'允许USB调试'确认")
    else:
        print(f"   ❌ ADB 执行失败")
except FileNotFoundError:
    print(f"   ❌ ADB 未安装")
except Exception as e:
    print(f"   ❌ 检查出错: {e}")

print("\n" + "=" * 60)
print("环境检查完成")
print("=" * 60)
