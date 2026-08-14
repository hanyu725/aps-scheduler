---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 2a6e1295e9d41367807df28aad6c5353_ad298ce88a5711f1a00c525400826444
    ReservedCode1: kPdY63avQCHpE9pH3X/fi1nLkAvYmia649AIo7o0Q60uhZL+wBkl+kma9N1DfkspIVF8DDzKDbWm48PS9uV0QK+wdT/70wxBDlVAfu5VEh70tRi66wn36zE4QFmO8fBbPYVYAySDute6Y7tIULGk/E72QfJHBSXKabcW2JPrhAtt9bn/ypSujZehXPE=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 2a6e1295e9d41367807df28aad6c5353_ad298ce88a5711f1a00c525400826444
    ReservedCode2: kPdY63avQCHpE9pH3X/fi1nLkAvYmia649AIo7o0Q60uhZL+wBkl+kma9N1DfkspIVF8DDzKDbWm48PS9uV0QK+wdT/70wxBDlVAfu5VEh70tRi66wn36zE4QFmO8fBbPYVYAySDute6Y7tIULGk/E72QfJHBSXKabcW2JPrhAtt9bn/ypSujZehXPE=
---

# APS 排产系统 — 常见错误排查指南

## 1. CSV 导入错误

| 错误现象 | 可能原因 | 解决方案 |
|---------|---------|---------|
| "CSV 文件解析失败，请确认为 UTF-8 编码" | 文件编码非 UTF-8 | 用记事本打开 CSV 另存为 UTF-8 编码 |
| "CSV 缺少必填列: XX" | 表头列名不匹配 | 检查 CSV 表头是否包含所有必填列 |
| "行X: 产能不是有效数字" | 数值列包含非数字字符 | 检查该行数字字段是否包含空格/符号 |
| "行X: 设备编号为空" | 必填字段缺失 | 补充对应的必填字段值 |
| "行X: 数据库写入失败" | 数据库约束冲突或连接问题 | 检查是否有重复主键、数据库文件是否可写 |

## 2. 端口占用

| 错误现象 | 解决方案 |
|---------|---------|
| `Address already in use` / 端口 58089 被占用 | 执行 `netstat -ano \| findstr :58089` 找到占用进程 PID，`taskkill /PID <PID> /F` 结束它；或修改 config.py 中的 PORT |
| 前端 Vite 开发服务器 5173 被占用 | 同上，替换端口号为 5173 |

## 3. 依赖缺失

| 错误现象 | 解决方案 |
|---------|---------|
| `ModuleNotFoundError: No module named 'fastapi'` | 运行 `pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'sqlalchemy'` | 运行 `pip install sqlalchemy` |
| `ModuleNotFoundError: No module named 'uvicorn'` | 运行 `pip install uvicorn` |

## 4. 数据库锁定

| 错误现象 | 解决方案 |
|---------|---------|
| `database is locked` (SQLite) | 关闭其他正在访问 aps.db 的进程；多进程并发写入时考虑迁移到 PostgreSQL |
| `unable to open database file` | 检查 data/ 目录权限，确保 APS 有读写权限 |

## 5. 排产超时 / 计算失败

| 错误现象 | 可能原因 | 解决方案 |
|---------|---------|---------|
| 排产请求返回超时 | 订单/工序数量过大，计算时间过长 | 分批排产；优化算法参数 |
| "排产引擎内部错误" | 算法依赖数据缺失 | 检查设备/工序/物料/订单数据是否完整导入 |
| ECharts 甘特图渲染空白 | 排产结果为空或数据格式异常 | 检查 /api/schedule/gantt 返回数据 |

## 6. 前端资源加载失败

| 错误现象 | 解决方案 |
|---------|---------|
| Element Plus 组件未定义 | 检查 CDN 网络连通性，确认 unpkg.com 可访问 |
| Vue/ECharts 未加载 | 同上，检查浏览器控制台 404 错误 |
| 页面空白 | 打开浏览器开发者工具 Console 查看 JS 错误 |
*（内容由AI生成，仅供参考）*
