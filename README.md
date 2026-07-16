# 施工工地人员安全规范监管系统

基于 YOLOv8 的施工现场人员与安全帽识别系统，面向工地安全巡检、违规告警和结果留档场景，适合作为课程设计、毕业设计和答辩演示项目。

## 项目概述

传统工地安全巡检主要依赖人工观察，存在效率低、遗漏风险高、留痕能力弱等问题。本项目围绕“人员识别 + 安全帽识别”两个最核心的监管目标，构建了一套从图像检测、违规判断到结果展示与数据库存储的完整闭环系统。

系统支持：

- 上传施工现场图片后自动识别人员数量
- 判断人员是否规范佩戴安全帽
- 生成合规率、风险等级和整改建议
- 将巡检结果保存到 SQLite 数据库
- 通过 Web 页面完成演示和交互

## 效果亮点

- 聚焦 `person` 与 `helmet` 两类目标，答辩讲解更清晰
- 采用“先识别人，再匹配头部安全帽”的识别逻辑，更贴近实际业务
- 前后端联动完整，既有模型，也有页面、接口和数据留存
- 训练、启动、测试脚本齐全，便于复现和演示

## 技术栈

| 模块 | 技术 |
|---|---|
| 后端 | FastAPI |
| 前端 | HTML + CSS + JavaScript |
| 数据库 | SQLite |
| 检测模型 | YOLOv8 |
| 训练框架 | Ultralytics |
| 运行环境 | Python 3.11 / Windows |

## 核心功能

| 功能模块 | 说明 |
|---|---|
| 图片上传 | 上传工地现场图片并发起检测 |
| 目标检测 | 识别施工人员与安全帽 |
| 合规判断 | 判断每位人员是否佩戴安全帽 |
| 风险预警 | 输出未佩戴人数、风险等级、整改建议 |
| 结果看板 | 显示总人数、佩戴人数、未佩戴人数、合规率 |
| 数据留痕 | 保存巡检记录，便于回看与答辩展示 |

## 模型方案

本项目将原始 PPE 检测任务简化为两类目标检测任务：

- `person`
- `helmet`

同时在业务层增加头部区域匹配逻辑：

1. 先用 YOLOv8 检测 `person`
2. 再检测 `helmet`
3. 计算人员头部区域
4. 判断安全帽检测框是否落在对应头部区域
5. 输出该人员是否合规

这样比单纯统计安全帽框数量更稳，更适合施工安全监管场景。

## 训练结果

当前答辩版本使用的训练任务为 `gpu_helmet_person_fast512`，核心指标如下：

| 指标 | 数值 |
|---|---:|
| Precision | 0.9124 |
| Recall | 0.8427 |
| mAP@0.5 | 0.9053 |
| mAP@0.5:0.95 | 0.6222 |

分类别结果：

| 类别 | Precision | Recall | mAP@0.5 | mAP@0.5:0.95 |
|---|---:|---:|---:|---:|
| person | 0.921 | 0.920 | 0.953 | 0.693 |
| helmet | 0.904 | 0.765 | 0.858 | 0.551 |

当前系统默认使用的最佳权重路径：

```text
runs/gpu_helmet_person_fast512/weights/best.pt
```

## 项目结构

```text
construction-safety-system/
  app/                 FastAPI 主程序、接口与业务逻辑
  data/                运行时数据目录
  models/              模型目录
  reports/             答辩文档、讲稿、PPT 内容
  scripts/             环境安装、训练、启动脚本
  tests/               测试代码
  requirements.txt
  requirements-ml.txt
```

## 快速开始

### 1. 安装依赖

```powershell
conda activate site-safety
pip install -r requirements.txt
pip install -r requirements-ml.txt
```

### 2. 准备数据集

如果已经下载好 SFCHD 数据集，执行：

```powershell
cd D:\xiangmu\construction-safety-system
python .\scripts\prepare_sfchd.py --class-mode helmet-person --reset-prepared
```

会生成训练配置文件：

```text
datasets/sfchd/sfchd_helmet_person.yaml
```

### 3. 启动训练

推荐直接使用项目脚本：

```powershell
cd D:\xiangmu\construction-safety-system
powershell -ExecutionPolicy Bypass -File .\scripts\start_helmet_person_train.ps1
```

也可以手动执行：

```powershell
python .\scripts\train_yolo.py --data .\datasets\sfchd\sfchd_helmet_person.yaml --model yolov8n.pt --preset fast --device 0 --name gpu_helmet_person_fast512
```

### 4. 启动系统

```powershell
cd D:\xiangmu\construction-safety-system
powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1
```

浏览器访问：

```text
http://127.0.0.1:8000
```

如果 8000 端口已被占用：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1 -ForceRestart
```

## 接口说明

| 接口 | 说明 |
|---|---|
| `/health` | 查看服务与模型加载状态 |
| `/api/analyze` | 上传图片并执行检测分析 |
| `/api/dashboard` | 查看统计结果 |
| `/api/rules` | 查看当前监管规则 |

## 答辩展示建议

如果你是把这个仓库作为毕业设计或课程设计展示页，建议答辩时重点强调这几点：

- 不是只做了一个检测模型，而是做成了完整监管系统
- 不是泛化做全部 PPE，而是聚焦最有价值的“人 + 安全帽”
- 不是只输出框，而是进一步做了合规判断和风险告警
- 不是单次演示，而是支持结果留痕和历史记录查询

推荐答辩表达：

> 本系统聚焦施工现场最常见的安全违规问题，即人员未规范佩戴安全帽。系统以 YOLOv8 为核心，完成了人员与安全帽检测，并通过头部区域匹配实现按人判断是否合规，最终形成从检测、判断、展示到留档的完整安全监管闭环。

## 效果展示位

如需让 GitHub 首页更有展示感，建议把以下截图放到 `reports/assets/` 后再补充到 README：

- 系统首页截图
- 检测结果页截图
- 训练指标曲线图
- 典型识别样例图

可直接使用下面的 Markdown 模板替换图片路径：

```md
![系统首页](reports/assets/homepage.png)
![检测结果](reports/assets/result-demo.png)
![训练曲线](reports/assets/train-results.png)
```

## 已完成内容

- 完成施工人员识别
- 完成安全帽识别
- 完成未佩戴安全帽告警逻辑
- 完成 Web 端图片上传与结果展示
- 完成 SQLite 巡检记录存储
- 完成训练、部署与答辩材料整理

## 后续可扩展方向

- 支持视频流检测与摄像头实时巡检
- 增加反光衣、吸烟、闯入危险区域等规则
- 支持报表导出和监管统计分析
- 支持多角色后台管理
- 支持移动端巡检记录同步

## 仓库说明

为了避免仓库体积过大，下列内容默认不会上传到 GitHub：

- 数据集文件
- 训练输出目录
- 日志文件
- 上传图片
- 模型权重
- 本地数据库

如需完整复现实验，请在本地重新下载数据集并训练模型。
