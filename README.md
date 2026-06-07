# 中文新闻标题多分类系统

本项目是《数据挖掘与机器学习》课程大作业，基于 CLUE/TNEWS 中文新闻标题分类数据集，实现一个新闻标题多分类系统。任务目标是输入一条中文新闻标题，预测其所属新闻类别，并输出 Top-K 分类结果与置信度。

项目覆盖了一个相对完整的机器学习实验流程：数据下载与预处理、探索性数据分析、BERT fine-tuning、类别不均衡改进、混淆矩阵与指标评估、大模型 zero-shot/SFT 对比，以及单条标题预测演示。

## 任务定义

输入是一条中文新闻标题，输出为 15 个类别之一：

| id | 类别 | id | 类别 | id | 类别 |
|---:|---|---:|---|---:|---|
| 0 | 故事 | 5 | 房产 | 10 | 旅游 |
| 1 | 文化 | 6 | 汽车 | 11 | 国际 |
| 2 | 娱乐 | 7 | 教育 | 12 | 证券 |
| 3 | 体育 | 8 | 科技 | 13 | 农业 |
| 4 | 财经 | 9 | 军事 | 14 | 电竞 |

当前数据规模：

| 数据划分 | 样本数 |
|---|---:|
| train | 53,360 |
| val | 10,000 |
| test | 10,000 |

## 项目特点

- 使用 `bert-base-chinese` 作为主模型基础。
- 自定义 `BertModel + Pooling + Dropout + Linear` 分类结构，而不是直接调用 `BertForSequenceClassification`。
- 支持 `CLS`、`Mean`、`Max` 三种池化策略。
- 针对类别不均衡问题，实现 class weight 加权 `CrossEntropyLoss`。
- 使用 Qwen2-0.5B-Instruct 进行 zero-shot 新闻分类对比。
- 使用 LoRA 对 Qwen2-0.5B-Instruct 进行参数高效 SFT。
- 提供数据分布图、长度分布图、混淆矩阵、类别加权对比图。
- 支持命令行预测演示，输出 Top-3 类别和置信度。

## 项目结构

```text
.
├── data/
│   ├── train.json
│   ├── val.json
│   ├── test.json
│   └── label_map.json
├── outputs/
│   ├── figures/
│   │   ├── label_dist_train.png
│   │   ├── label_dist_val.png
│   │   ├── char_length_train.png
│   │   ├── token_length_train.png
│   │   ├── length_by_label_train.png
│   │   ├── confusion_matrix_cls.png
│   │   └── compare_class_weight.png
│   ├── train_log_cls.json
│   ├── train_log_cls_weighted.json
│   ├── train_log_sft.json
│   ├── llm_zero_shot_results.json
│   └── llm_sft_results.json
├── src/
│   ├── download_data.py
│   ├── explore_data.py
│   ├── dataset.py
│   ├── model.py
│   ├── train.py
│   ├── evaluate.py
│   ├── compare_class_weight.py
│   └── predict.py
├── src_llm/
│   ├── classify_llm.py
│   ├── train_sft.py
│   └── evaluate_sft.py
├── scripts/
│   └── generate_defense_ppt.py
├── ARCHITECTURE.md
├── USAGE_GUIDE.md
├── requirements.txt
└── 中文新闻标题多分类系统_4分钟汇报.pptx
```

说明：`outputs/sft_adapter/` 是 LoRA SFT 训练得到的适配器，体积较小，已保留在仓库中。`pretrain_models/` 和 `outputs/checkpoints/` 包含本地预训练模型和 BERT checkpoint，单文件较大，已通过 `.gitignore` 排除，没有直接上传到 GitHub。

## 环境准备

建议使用 Python 3.10 或更高版本。

```bash
pip install -r requirements.txt
```

主要依赖包括：

- `torch`
- `transformers`
- `datasets`
- `scikit-learn`
- `matplotlib`
- `seaborn`
- `tqdm`
- `peft`，用于 LoRA SFT

如果需要运行 BERT 或 Qwen 实验，需要在本地准备预训练模型目录：

```text
pretrain_models/
├── bert-base-chinese/
└── Qwen2-0.5B-Instruct/
```

BERT fine-tuning 产生的 checkpoint 默认保存在 `outputs/checkpoints/`，其中 `.pt` 文件约 390 MB，超过 GitHub 普通仓库单文件限制，建议通过 GitHub Release、Git LFS、Hugging Face Hub 或网盘单独保存。

## 数据处理与探索分析

下载或整理 TNEWS 数据：

```bash
python src/download_data.py
```

生成类别分布、文本长度、token 长度等可视化结果：

```bash
python src/explore_data.py
```

探索分析的主要发现：

- 新闻标题整体较短，适合使用较小的 `max_length`，减少无效 padding。
- 类别分布不完全均衡，少数类别样本更少，例如证券类。
- 类别不均衡会影响少数类召回率，因此后续加入 class weight 加权损失进行对比。

## 模型方法

### 1. BERT Fine-tuning 主模型

BERT 主模型位于 `src/model.py`，核心结构为：

```text
input_ids / attention_mask
        ↓
bert-base-chinese
        ↓
CLS / Mean / Max pooling
        ↓
Dropout
        ↓
Linear classifier
        ↓
15-class logits
```

与直接使用 `BertForSequenceClassification` 相比，这种实现方式更便于控制池化策略，也方便加入后续实验对比。

### 2. 池化策略

项目支持三种池化方式：

| 池化方式 | 说明 |
|---|---|
| `cls` | 使用 `[CLS]` 位置向量作为标题表示 |
| `mean` | 对有效 token 的 hidden states 求平均 |
| `max` | 对有效 token 的 hidden states 取最大值 |

训练示例：

```bash
python src/train.py --pool cls
python src/train.py --pool mean
python src/train.py --pool max
```

### 3. 类别加权 Loss

针对 TNEWS 类别不均衡问题，项目使用 `sklearn.utils.class_weight.compute_class_weight` 计算类别权重，并传入 `CrossEntropyLoss`：

```bash
python src/train.py --pool cls --use_class_weight
```

这样少数类别在训练损失中会获得更高权重。实验结果显示，加权 Loss 并没有显著提高整体准确率，但 Macro F1 略有提升，说明它对类别均衡表现有一定帮助。

### 4. 大模型扩展实验

项目还加入了 Qwen2-0.5B-Instruct 对比实验：

- zero-shot：直接通过指令提示让模型完成 15 类分类。
- LoRA SFT：冻结大部分原模型参数，只训练低秩适配参数，体现参数高效微调。

运行示例：

```bash
python src_llm/classify_llm.py
python src_llm/train_sft.py
python src_llm/evaluate_sft.py
```

## 实验结果

当前仓库保留的实验日志如下：

| 方法 | 验证/评估设置 | Accuracy | Macro F1 | 说明 |
|---|---|---:|---:|---|
| BERT + CLS | val 全量 | 0.5667 | 0.5562 | 普通 CrossEntropyLoss，最佳 epoch=2 |
| BERT + CLS + Class Weight | val 全量 | 0.5617 | 0.5571 | 加权 CrossEntropyLoss，最佳 epoch=3 |
| Qwen2-0.5B Zero-shot | val 抽样 200 条 | 0.3600 | - | 直接指令分类 |
| Qwen2-0.5B LoRA SFT | val 抽样 200 条 | 0.5800 | - | LoRA 参数高效微调 |

结果需要谨慎解读：

- BERT + CLS 的整体准确率约为 0.57，说明模型能学习到一定的类别区分能力，但效果并不算高。
- 类别加权 Loss 的准确率略低于普通 Loss，但 Macro F1 略高，说明它可能改善了少数类别的整体平衡性。
- Qwen zero-shot 只依赖提示词和模型原有能力，表现有限。
- LoRA SFT 在 200 条验证抽样上达到 0.58，但该结果与 BERT 全量验证集结果不是完全同一评估设置，不能简单绝对比较。

## 结果贴图

### 类别分布

训练集类别分布：

![训练集类别分布](outputs/figures/label_dist_train.png)

验证集类别分布：

![验证集类别分布](outputs/figures/label_dist_val.png)

### 文本长度分析

字符长度分布：

![字符长度分布](outputs/figures/char_length_train.png)

Token 长度分布：

![Token长度分布](outputs/figures/token_length_train.png)

不同类别标题长度分布：

![不同类别标题长度分布](outputs/figures/length_by_label_train.png)

### 分类效果分析

BERT + CLS 混淆矩阵：

![BERT CLS混淆矩阵](outputs/figures/confusion_matrix_cls.png)

普通 Loss 与类别加权 Loss 对比：

![类别加权Loss对比](outputs/figures/compare_class_weight.png)

## 评估与预测

评估 BERT checkpoint：

```bash
python src/evaluate.py --pool cls
```

生成类别加权对比图：

```bash
python src/compare_class_weight.py
```

单条标题预测：

```bash
python src/predict.py --text "美联储宣布维持利率不变，全球市场反应平稳"
```

输出会包含 Top-K 预测类别和对应置信度。默认 `top_k=3`，可通过参数调整：

```bash
python src/predict.py --text "中国女排公布新一期集训名单" --top_k 3
```

批量预测：

```bash
python src/predict.py --input_file data/test.json --output_file outputs/predict_test.json
```

## 汇报 PPT

仓库中包含一份 4 分钟课程汇报 PPT：

```text
中文新闻标题多分类系统_4分钟汇报.pptx
```

也可以通过脚本重新生成：

```bash
python scripts/generate_defense_ppt.py
```

## 局限与后续改进

- 新闻标题文本较短，单条标题包含的信息有限，类别边界容易模糊。
- 财经/证券、国际/军事等类别在语义上可能接近，混淆矩阵中需要重点分析。
- 当前 LoRA SFT 结果基于抽样评估，与 BERT 全量验证结果不完全可比。
- 后续可以补充更严格的多次随机种子实验，减少偶然性。
- 可以进一步尝试更强的中文预训练模型、更细致的数据增强或 focal loss 等不均衡处理方法。

## 相关文档

- [ARCHITECTURE.md](ARCHITECTURE.md)：项目架构与模块说明。
- [USAGE_GUIDE.md](USAGE_GUIDE.md)：更详细的运行说明。
