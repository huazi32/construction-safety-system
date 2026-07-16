<<<<<<< HEAD
# 施工工地人员安全规范监管系统

这是一个面向施工现场答辩展示的安全监管系统，当前重点聚焦在“施工人员识别 + 安全帽佩戴识别”。

## 项目亮点

- 只关注人与安全帽，逻辑更清晰，答辩更容易讲明白。
- 支持上传现场图片，自动识别人员数量和安全帽佩戴情况。
- 结果页只保留核心指标：总人数、已戴安全帽人数、未戴安全帽人数、合规率、告警。
- 已接入 SQLite，巡检记录可以直接保存和回看。
- 支持 YOLO 模型训练，训练完成后自动替换到 `models/ppe_yolo.pt`。

## 答辩版口径

你可以直接这样介绍：

- 本项目用于施工现场人员安全规范监管。
- 系统先识别施工人员，再根据头部区域判断安全帽佩戴情况。
- 对外只展示“人”和“安全帽”两个重点，减少干扰项。
- 训练数据也可以裁剪成 `person` 和 `helmet` 两类，更符合当前演示目标。

## 环境准备

- Windows 10/11
- Conda
- Python 3.11
- 推荐环境：`site-safety`

安装依赖：

```powershell
conda activate site-safety
pip install -r requirements.txt
pip install -r requirements-ml.txt
```

## 数据集准备

如果你已经下载好了 SFCHD 数据集，直接执行：

```powershell
cd D:\xiangmu\construction-safety-system
python .\scripts\prepare_sfchd.py --class-mode helmet-person --reset-prepared
```

这一步会把数据整理成 2 类：

- `person`
- `helmet`

生成的训练配置文件是：

```text
datasets/sfchd/sfchd_helmet_person.yaml
```

## 训练模型

推荐直接用专门的训练脚本：

```powershell
cd D:\xiangmu\construction-safety-system
powershell -ExecutionPolicy Bypass -File .\scripts\start_helmet_person_train.ps1
```

如果你想手动训练，也可以直接运行：

```powershell
python .\scripts\train_yolo.py --data .\datasets\sfchd\sfchd_helmet_person.yaml --model yolov8n.pt --preset fast --device 0 --name gpu_helmet_person_fast512
```

训练完成后，系统默认直接使用最佳权重：

```text
runs/gpu_helmet_person_fast512/weights/best.pt
```

## 启动系统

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

## 关键接口

- `/health`：查看模型加载状态
- `/api/analyze`：上传图片并分析
- `/api/dashboard`：查看统计面板
- `/api/rules`：查看当前规则

## 项目结构

```text
construction-safety-system/
  app/
  datasets/
  logs/
  models/
  scripts/
  requirements.txt
  requirements-ml.txt
```

## 现在的识别重点

- 人员识别
- 安全帽佩戴识别
- 未戴安全帽告警

## 运行建议

- 答辩演示时优先上传清晰、人数不太多的现场图片。
- 如果模型还没训练好，系统会自动回退到 mock 模式，不会直接报死。
- 训练过程日志可看 `logs/` 目录。
=======
# construction-safety-system
施工工地人员安全规范监管系统
>>>>>>> faa254d22c933a3f99e395d4f323b7a2342464ce
