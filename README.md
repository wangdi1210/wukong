# 职悟空 UI 自动化测试管理台

基于 Airtest 的微信小程序真机 UI 自动化测试框架。

## 特性

- 📱 **真机/模拟器测试** - 无需源码，直接在手机上测试线上小程序
- 📝 **自然语言用例** - 用中文写测试步骤，AI 自动生成执行脚本
- 🎯 **Web 管理台** - 用例管理、执行记录、测试报告一站式搞定
- 📊 **可视化报告** - Chart.js 图表展示通过率、历史趋势
- 🔄 **定时执行** - 支持定时任务自动运行回归测试

## 快速开始

### 1. 环境要求

- Python 3.8+
- Android 手机（开启 USB 调试）或安卓模拟器
- USB 数据线

### 2. 安装依赖

```bash
cd /d D:\WorkBuddy\知识库\职悟空\ui_auto_test
pip install airtest pocoui flask flask-cors
```

### 3. 安装 ADB

ADB (Android Debug Bridge) 用于连接和控制 Android 设备。

#### 方式一：自动下载（推荐）

```bash
cd /d D:\WorkBuddy\知识库\职悟空\ui_auto_test

:: 下载 ADB
powershell -Command "Invoke-WebRequest -Uri 'https://dl.google.com/android/repository/platform-tools-latest-windows.zip' -OutFile 'platform-tools.zip'"

:: 解压
powershell -Command "Expand-Archive -LiteralPath 'platform-tools.zip' -DestinationPath '.' -Force"

:: 清理
rm platform-tools.zip
```

#### 方式二：手动下载

1. 访问 https://developer.android.com/studio/releases/platform-tools
2. 下载 Windows 版本
3. 解压到项目目录下的 `platform-tools` 文件夹

#### 方式三：添加到系统 PATH

如果系统中已有 ADB，确保它在 PATH 中可用：

```bash
adb version
```

### 4. 配置系统 PATH（ADB）

**步骤：**

1. 按 `Win + R` → 输入 `sysdm.cpl` → 回车
2. 点击 **"高级"** 页签
3. 点击 **"环境变量"**
4. 在 **系统变量** 中找到 **Path** → 双击编辑
5. 点击 **"新建"**
6. 粘贴 ADB 路径（根据你的安装方式选择）：
   - 如果是项目内安装：`D:\WorkBuddy\知识库\职悟空\ui_auto_test\platform-tools`
   - 如果是 Android Studio 自带：`C:\Users\你的用户名\AppData\Local\Android\Sdk\platform-tools`
7. 全部点击 **"确定"** 关闭窗口

**验证：**

重新打开 CMD，执行：
```bash
adb version
```

看到版本信息表示成功：
```
Android Debug Bridge version x.x.x
```

### 5. 准备手机

**启用开发者模式：**

1. 打开手机 **设置**
2. 找到 **关于手机**
3. 连续点击 **版本号** 7次（直到提示"您已处于开发者模式"）
4. 返回设置，找到 **开发者选项**
5. 开启 **USB 调试**

**连接手机：**

1. 用 USB 数据线连接手机和电脑
2. 手机上选择 **"传输文件"** 或 **"MTP"** 模式
3. 手机上弹出 **"允许 USB 调试吗？"** → 点击 **确定**

**验证连接：**

```bash
adb devices
```

看到类似输出表示成功：
```
List of devices attached
94b63a3b        device
```

### 6. 启动服务

```bash
cd /d D:\WorkBuddy\知识库\职悟空\ui_auto_test
python backend\app.py
```

看到以下输出表示启动成功：
```
==================================================
职悟空 UI自动化测试管理台 (Airtest版)
==================================================
服务地址: http://localhost:5000
==================================================
```

### 7. 访问管理台

浏览器打开：http://localhost:5000

点击 **"📱 设备"** 页签 → 点击 **"检查环境"**

看到三个绿灯 ✅ 表示环境配置完成！

## 使用指南

### 创建测试用例

1. 点击 **"用例管理"** 页签
2. 点击 **"+ 新增用例"**
3. 填写用例信息：
   - 用例标题：例如"登录页手机号格式校验"
   - 模块：例如"登录"
   - 小程序名称：例如"职悟空"
   - 前置条件：例如"已打开微信"
   - 测试步骤：例如"1. 点击搜索 2. 输入'职悟空' 3. 点击小程序"
   - 预期结果：例如"提示手机号格式错误"
4. 点击 **保存**

### 执行测试

**方式一：在管理台执行**

1. 在 **用例管理** 页面，勾选要执行的用例
2. 点击 **"执行选中"**
3. 系统会自动：连接手机 → 打开微信 → 搜索小程序 → 执行操作 → 截图 → 生成报告

**方式二：直接运行脚本（调试）**

```bash
cd /d D:\WorkBuddy\知识库\职悟空\ui_auto_test
python airtest_scripts\test_zhizunkong.py
```

### 查看报告

- **执行记录**：点击 **"执行记录"** 页签，查看历史执行
- **测试报告**：点击 **"测试报告"** 页签，查看通过率趋势、模块分布
- **截图报告**：执行完成后，截图保存在 `reports/airtest/` 目录

## 项目结构

```
ui_auto_test/
├── backend/
│   ├── app.py                  # Flask 主程序
│   ├── airtest_runner.py       # Airtest 执行引擎
│   └── ai_airtest_generator.py # AI 脚本生成器
├── frontend/
│   ├── index.html              # 用例管理
│   ├── execute.html            # 执行记录
│   ├── report.html             # 测试报告
│   └── device.html             # 设备管理
├── airtest_scripts/
│   └── test_zhizunkong.py      # 示例测试脚本
├── reports/                    # 测试报告输出
├── platform-tools/             # ADB 工具（可选）
├── check_env.py                # 环境检查脚本
├── start_server.bat            # 一键启动脚本
└── requirements.txt            # 依赖清单
```

## 常见问题

### Q: adb devices 提示"未找到命令"
**A:** ADB 未添加到系统 PATH。按照"配置系统 PATH"步骤操作，然后重新打开 CMD。

### Q: 检查环境显示 ADB 未安装，但 CMD 里 adb version 正常
**A:** Python 进程启动时 PATH 环境变量还没更新。关闭后端 CMD 窗口，重新打开新的 CMD 再启动。

### Q: 手机已连接但设备检测不到
**A:** 
1. 确认手机已开启 USB 调试
2. 确认手机上点击了"允许 USB 调试"
3. 尝试换一根 USB 线
4. 尝试换 USB 接口

### Q: 执行测试时手机没反应
**A:**
1. 确认手机屏幕亮着（不要锁屏）
2. 确认微信已经安装
3. 确认小程序名称正确
4. 查看 CMD 窗口的输出日志

### Q: 截图保存在哪里？
**A:** 截图保存在 `reports/airtest/` 目录下，按执行时间和用例 ID 组织。

## 技术栈

- **后端**: Python + Flask
- **前端**: HTML + CSS + JavaScript
- **自动化**: Airtest + Poco
- **图表**: Chart.js
- **数据库**: SQLite

## 贡献

欢迎提交 Issue 和 PR！

## 许可证

MIT
