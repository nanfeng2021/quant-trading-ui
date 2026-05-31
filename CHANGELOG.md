# 量化交易平台 - 更新说明

## 🎯 新增功能

### 1. AI 策略助手 (Ctrl+K 快捷键)
- **AI 策略生成**：支持 OpenRouter API，可选择多种 AI 模型
  - DeepSeek Chat
  - Gemini 2.5 Flash
  - Claude 3 Haiku
  - Llama 4 Maverick
- **智能对话**：与 AI 讨论策略设计、参数调优
- **一键导入**：AI 生成的策略可直接导入到策略管理

### 2. UI/UX 改进
- **加载状态**：所有操作都有加载提示
- **错误处理**：统一的错误提示系统
- **键盘快捷键**：
  - `Ctrl+K` - 打开 AI 助手
  - `Esc` - 关闭弹窗
- **响应式设计**：优化了移动端适配

### 3. 新增页面
- **AI 助手**：策略生成和智能对话
- **策略说明**：各种策略类型详细介绍

## 📊 功能模块

### 仪表板
- 策略统计卡片
- 策略表现表格
- 最近交易记录

### 策略管理
- 创建/启动/停止/删除策略
- 支持 4 种策略类型：RSI、MACD、布林带、网格
- 参数自定义配置

### 回测分析
- 选择策略和参数
- 权益曲线图表
- 月度收益柱状图
- 交易明细列表
- Sharpe 比率、最大回撤统计

### 市场行情
- K 线图展示
- 成交量柱状图
- 多交易对切换

### AI 助手
- 配置 API Key 和模型
- 选择交易对和风险偏好
- 智能对话生成策略
- 一键导入生成的策略

## 🚀 启动方式

### Windows
双击 `G:\Project\quant-trading-ui\启动.bat`

### 手动启动
```cmd
# 后端
cd G:\Project\quant-trading-ui\backend
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000

# 前端
cd G:\Project\quant-trading-ui\frontend
python -m http.server 8080
```

### 访问地址
- 前端界面：http://localhost:8080
- API 文档：http://localhost:8000/docs

## 🔧 技术栈

### 后端
- **FastAPI** - 高性能 Web 框架
- **Pydantic** - 数据验证
- **NumPy** - 数值计算

### 前端
- **Vue 3** - 响应式 UI 框架
- **ECharts** - 图表可视化
- **TailwindCSS** - 原子化 CSS

## 📝 API 接口

### 策略管理
- `POST /api/strategies/` - 创建策略
- `GET /api/strategies/` - 获取策略列表
- `POST /api/strategies/{id}/start` - 启动策略
- `POST /api/strategies/{id}/stop` - 停止策略
- `DELETE /api/strategies/{id}` - 删除策略

### 回测
- `POST /api/backtest/run` - 运行回测

### 仪表板
- `GET /api/dashboard/overview` - 获取概览数据
- `GET /api/dashboard/pairs` - 获取交易对列表
- `GET /api/dashboard/candles/{pair}` - 获取 K 线数据

### 健康检查
- `GET /api/health` - 服务健康状态

## 🎨 设计特点

- **深色主题**：专业交易界面风格
- **毛玻璃效果**：现代 UI 设计
- **渐变色彩**：视觉层次分明
- **流畅动画**：提升用户体验

## 📈 下一步计划

1. **真实数据接入**
   - 连接 OKX API 获取实时数据
   - 实现 WebSocket 实时推送

2. **更多策略类型**
   - 双均线策略
   - KDJ 策略
   - 成交量策略

3. **高级功能**
   - 策略组合优化
   - 风险管理模块
   - 自动止损止盈

4. **用户系统**
   - 登录注册
   - 策略收藏
   - 社区分享
