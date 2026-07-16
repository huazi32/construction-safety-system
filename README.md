# 施工工地人员安全规范监管系统

本项目面向施工现场安全监管场景，核心目标是对现场人员与安全帽佩戴情况进行识别、统计与告警，适合作为课程设计、毕业设计和答辩演示项目。

## 项目亮点

- 聚焦两个核心目标：`person` 和 `helmet`
- 支持图片上传后自动检测人员数量与安全帽佩戴情况
- 自动生成合规率、未佩戴人数、告警信息等监管结果
- 提供 Web 可视化界面，适合现场演示
- 支持 YOLO 模型训练、推理与结果落库
- 内置答辩材料与演讲稿，便于项目展示

## 技术栈

- 后端：FastAPI
- 前端：HTML、CSS、JavaScript
- 数据库：SQLite
- 检测模型：YOLOv8
- 训练框架：Ultralytics

## 目录结构

```text
construction-safety-system/
  app/                 FastAPI 主程序与业务逻辑
  data/                运行数据目录
  models/              模型目录
  reports/             答辩文档、讲稿、PPT 内容
  scripts/             环境安装、训练、启动脚本
  tests/               测试文件
  requirements.txt
  requirements-ml.txt
```

## 环境准备

推荐环境：

- Windows 10 或 Windows 11
- Python 3.11
- Conda 虚拟环境 `site-safety`

安装依赖：

```powershell
conda activate site-safety
pip install -r requirements.txt
pip install -r requirements-ml.txt
```

## 数据集准备

如果已经下载好 SFCHD 数据集，可执行：

```powershell
cd D:\xiangmu\construction-safety-system
python .\scripts\prepare_sfchd.py --class-mode helmet-person --reset-prepared
```

该步骤会将训练任务聚焦为两类：

- `person`
- `helmet`

生成的数据配置文件为：

```text
datasets/sfchd/sfchd_helmet_person.yaml
```

## 模型训练

推荐使用项目内置训练脚本：

```powershell
cd D:\xiangmu\construction-safety-system
powershell -ExecutionPolicy Bypass -File .\scripts\start_helmet_person_train.ps1
```

也可以手动执行训练：

```powershell
python .\scripts\train_yolo.py --data .\datasets\sfchd\sfchd_helmet_person.yaml --model yolov8n.pt --preset fast --device 0 --name gpu_helmet_person_fast512
```

训练完成后的最佳权重路径通常为：

```text
runs/gpu_helmet_person_fast512/weights/best.pt
```

## 启动系统

执行启动脚本：

```powershell
cd D:\xiangmu\construction-safety-system
powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1
```

浏览器访问：

```text
http://127.0.0.1:8000
```

如果 8000 端口已被占用，可执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_app.ps1 -ForceRestart
```

## 关键接口

- `/health`：检查服务与模型加载状态
- `/api/analyze`：上传图片并执行检测分析
- `/api/dashboard`：查看监管统计结果
- `/api/rules`：查看当前监管规则

## 当前识别重点

- 施工人员识别
- 安全帽识别
- 未佩戴安全帽告警

## 运行建议

- 答辩演示时优先使用清晰、人员数量适中的工地图像
- 若模型未训练完成，系统可回退到 mock 模式，避免页面直接报错
- 训练日志可在 `logs/` 目录下查看
- 答辩材料位于 `reports/` 目录，可直接用于整理 PPT 和讲稿

## 说明

为避免仓库体积过大，以下内容默认不会上传到 GitHub：

- 数据集文件
- 训练输出目录
- 日志文件
- 上传图片
- 模型权重
- 本地数据库

如需完整复现实验，请在本地重新下载数据集并训练模型。
