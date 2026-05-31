# 量化交易平台 - Quant Trading UI

> 策略管理 · 回测分析 · 模拟交易 · 可视化仪表板

## 项目结构

```
quant-trading-ui/
├── backend/                    # 后端 (FastAPI + Python)
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── strategies.py  # 策略管理 API
│   │   │   ├── backtest.py    # 回测分析 API
│   │   │   └── dashboard.py   # 仪表板 API
│   │   ├── core/
│   │   │   └── config.py      # 配置文件
│   │   ├── models/
│   │   │   └── schemas.py     # 数据模型
│   │   ├── services/
│   │   │   ├── store.py       # 数据存储
│   │   │   └── backtest.py    # 回测引擎
│   │   ├── strategies/
│   │   │   └── builtin.py     # 内置策略 (RSI/MACD/布林带/网格)
│   │   └── main.py            # FastAPI 入口
│   ├── data/                  # 数据缓存
│   └── requirements.txt       # Python 依赖
├── frontend/                  # 前端 (Vue 3 + ECharts + TailwindCSS)
│   └── index.html             # 单文件前端应用
├── start.sh                   # 一键启动脚本
└── README.md
```

## 快速启动

### 方法一：一键启动
```bash
chmod +x start.sh
./start.sh
```

### 方法二：分别启动

**启动后端：**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

**启动前端：**
```bash
cd frontend
python -m http.server 8080
```

### 访问地址
- 🌐 **前端界面**: http://localhost:8080
- 📚 **API 文档**: http://localhost:8080/docs (Swagger UI)

## 功能说明

### 📊 仪表板
- 策略数量统计、运行中策略数
- 总收益、胜率等关键指标
- 策略表现排名表
- 最近交易记录

### 🧠 策略管理
- **创建策略**: 选择策略类型、设置参数
- **启动/停止**: 控制策略运行状态
- **支持策略**:
  - RSI 超买超卖策略
  - MACD 金叉死叉策略
  - 布林带突破策略
  - 网格交易策略

### 📈 回测分析
- 选择策略运行历史回测
- **权益曲线图**: 可视化资金变化
- **月度收益柱状图**: 分析每月表现
- **交易明细**: 每笔交易详情
- **关键指标**: 收益率、胜率、Sharpe比率、最大回撤

### 💹 市场行情
- 模拟 K 线数据展示
- 支持多交易对切换
- 价格与成交量图表

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | FastAPI, NumPy, Pandas |
| 前端 | Vue 3, ECharts, TailwindCSS |
| 数据 | JSON 持久化存储 |
| 策略引擎 | 自研 (支持 RSI/MACD/BB/Grid) |

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/dashboard/overview` | 仪表板概览 |
| GET | `/api/strategies/` | 策略列表 |
| POST | `/api/strategies/` | 创建策略 |
| PUT | `/api/strategies/{id}` | 更新策略 |
| DELETE | `/api/strategies/{id}` | 删除策略 |
| POST | `/api/strategies/{id}/start` | 启动策略 |
| POST | `/api/strategies/{id}/stop` | 停止策略 |
| POST | `/api/backtest/run` | 执行回测 |
| GET | `/api/backtest/{id}` | 回测结果 |
| GET | `/api/dashboard/candles/{pair}` | K线数据 |
