---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 2a6e1295e9d41367807df28aad6c5353_d1e1d6948fe111f1bec3525400826444
    ReservedCode1: JcBHBQxtDT/LqpXyljslfYxlT6iwmRL2Dh6Y2jle46tmuxZPvl4kw1ST6Y4T1fPrm/RQUqhEpHIA522fOnBPdkwAMO05TRHc1THsqyYc5DJAns5ydKnVPQIITEZGVcAzM1jT/PS3pANjZVSd2BTW8155jbG3OyL3kQ20Rxg0qifRgwFQKxpocHfyjFw=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 2a6e1295e9d41367807df28aad6c5353_d1e1d6948fe111f1bec3525400826444
    ReservedCode2: JcBHBQxtDT/LqpXyljslfYxlT6iwmRL2Dh6Y2jle46tmuxZPvl4kw1ST6Y4T1fPrm/RQUqhEpHIA522fOnBPdkwAMO05TRHc1THsqyYc5DJAns5ydKnVPQIITEZGVcAzM1jT/PS3pANjZVSd2BTW8155jbG3OyL3kQ20Rxg0qifRgwFQKxpocHfyjFw=
---

# APS 排产系统 更新日志

## 2026-08-04 — 甘特图渲染修复 & 视图筛选升级

### 修复：甘特图任务条不渲染
- **根因分析**（多轮迭代）：
  1. 初始：`encode: { y: 0 }` 映射 scheduleId 而非 equipmentIndex，超 17 设备范畴被丢弃
  2. 改数组格式后 ECharts 实例未创建：Vue.nextTick 时序不可靠，echarts 可能未加载
  3. 第三次：坐标轴渲染但条形空白 → `api.coord([d.x1, d.y])` 中 `d.y` 是索引数字，但分类轴 `api.coord` 需要分类名称字符串
- **最终修复**：
  - 数据格式：`{ value: [equipName, start, end] }` 使用设备名称作为 y 值
  - `encode: { x: [1, 2], y: 0 }` 标准维度映射
  - `renderItem` 改用 `api.value(0/1/2)` 获取编码值
  - `api.coord([timestamp, equipmentName])` 传入分类名称
  - 增加容器尺寸检查 + 延迟重试（200ms）
  - echarts 未定义时兜底返回

### 升级：甘特图视图筛选
- 甘特图 header 增加视图切换下拉：整体视图 / 按产品 / 按设备类别
- **按产品**：读取 /api/orders 获取产品列表，选择后前端过滤只显示该产品关联的设备和任务
- **按设备类别**：从设备名称关键词自动分类（冲压类/数控类/注塑类/橡胶类等），前端过滤
- 下拉支持清除回整体视图，动态刷新不重新请求 API
- 锁定/解锁/详情弹窗功能不变
- 统计信息（设备数/任务数）随筛选动态变化

### 环境修复
- 依赖包重新安装：fastapi, uvicorn, sqlalchemy, ortools, python-multipart
- 使用 Marvis 内置 Python: `C:\Program Files\Tencent\Marvis\MarvisAgent\1.0.1100.403\runtime\python311\python.exe`
- 后端 PID=25576，端口 58089

### 新增
- CHANGELOG.md 更新日志文件

---

## 2026-08-01 — 前端分页筛选 & 甘特图修复 & 四页面空白根因

### 前端改造：全局分页与筛选
- **equipment.js / process.js / material.js / order.js**：fetch 改为传 `{page, page_size}`，模板加 `el-pagination`，data 补充 `page/pageSize/total/fetch`
- **schedule.js**：新增产品名称/工序/设备/状态/锁定状态筛选栏，fetch 带过滤参数，表格加分页
- **audit-logs.js**：前端分页改造，后端 `/api/audit-logs` 增加 `action` 查询参数过滤
- **error-logs.js**：已有分页，无需改动
- **gantt.js**：新增刷新按钮，补 `loading/equipmentCount/taskCount` ref 及 `confirmUnlockAll` 方法

### 验证
- 后端重启后全量 API 分页验证通过：
  - equipment total=17, orders total=8, schedule/results total=70, audit-logs total=368, error-logs total=106
- dashboard.js 兼容修复：`eqRes.data` 兼容数组或 `{items}` 格式，catch 中增加前端错误上报

### Bug：四页面空白（排产计划/甘特图/审计日志/错误日志）
- **根因**：schedule.js 模板中 `el-table` 的 `v-if` 与 `el-pagination` 之间插入了 `<div>` 元素，导致 Vue `v-if/v-else` 不相邻（compiler-30），组件编译失败后污染路由状态，使审计/错误日志经菜单跳转时也渲染空白
- **修复**：schedule.js 用 `<template v-if>` 包裹表格+分页，el-empty 用 `v-else`；gantt.js 补 ref 与方法声明

### Bug：甘特图数据映射错误
- **现象**：X/Y 轴渲染但任务条不显示
- **根因**：`encode: { y: 0 }` 指向数据维度 0（scheduleId，值 1~70），而 y 轴只有 17 个设备分类，超出范围的索引导致 ECharts 丢弃渲染
- **修复方向**：重构为 `[equipmentIndex, start, end]` 数组格式 + `meta` 元数据分离，确保 `encode: { x: [1,2], y: 0 }` 中 y 使用 equipmentIndex（0~16）
- **状态**：修复后 ECharts 实例未创建，时序/加载问题待查（见下次更新）

### 技术债务
- gantt.js `renderGantt` 依赖 `Vue.nextTick` + `echarts.init` 时序耦合，建议改为 `watchEffect` 或直接 `onMounted` 内同步渲染
- 前端组件间缺乏统一的分页/筛选模式，各组件写法不一致

---

## 2026-07-29 — APS 排产系统核心功能

### 后端
- **技术栈**：Python FastAPI + SQLite + OR-Tools，运行于 127.0.0.1:58089
- **数据模型**：设备/工序/物料/订单/排产结果（ScheduleResult）/审计日志（AuditLog）/错误日志（ErrorLog）
- **排产引擎**：22 条排产规则，OR-Tools CP-SAT 求解器
- **CSV 导入导出**：设备/工序/物料/订单支持 CSV 批量导入
- **审计日志**：记录所有 CRUD 操作（创建/更新/删除/导入），含时间戳、操作人、详情
- **错误日志**：前端错误自动上报 `POST /api/error-logs`，后端异常捕获写入 `ErrorLog` 表
- **锁定功能**：ScheduleResult 增加 `is_locked`，支持 `POST /api/schedule/lock|unlock`，前端可锁定/解锁/全部解锁
- **种子数据**：橡胶行业场景，设备 10 台、工序 10 道、物料 15 种、订单 3 个

### 前端
- **技术栈**：Vue 3 (CDN) + Vue Router (Hash) + Element Plus (CDN) + Axios + ECharts
- **静态托管**：FastAPI `StaticFiles` 挂载 `frontend/src/` 于根路径
- **页面**：仪表盘 / 设备管理 / 工序管理 / 物料管理 / 订单管理 / 排产计划 / 规则配置 / 甘特图 / 审计日志 / 错误日志
- **甘特图**：ECharts custom series，设备维度横向时间轴，点击任务条弹详情，支持锁定/解锁操作

### 已知限制
- 前端 CDN 依赖 unpkg.com，内网环境可能不可用
- 后端单进程，高并发场景需 uvicorn workers
- 甘特图仅展示设备维度，无产品/工序维度切换

---

## 模板

### YYYY-MM-DD — 更新标题

#### 新增
- 功能/页面描述

#### 修复
- Bug 描述 + 根因 + 修复方式

#### 变更
- 接口/数据结构/配置变更

#### 已知问题
- 待修复项及影响范围
*（内容由AI生成，仅供参考）*
