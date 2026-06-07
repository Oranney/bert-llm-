# 评估脚本输出结果汇总

本文档整理项目中各个评估脚本的已有输出结果。结果主要来自 `outputs/` 目录下已经保存的日志、JSON 结果文件和可视化图片，没有重新运行模型评估。

需要注意：BERT 结果来自验证集全量评估；Qwen zero-shot 与 Qwen LoRA SFT 结果来自验证集随机抽样 200 条。因此大模型结果和 BERT 全量验证结果不能直接做严格横向比较，只能作为方法对比参考。

## 1. `src/evaluate.py`

**功能：** 加载 BERT checkpoint，在验证集上计算 Accuracy、Macro F1，并保存混淆矩阵。

**典型运行命令：**

```bash
python src/evaluate.py --pool cls
```

**结果来源：**

- 训练日志：`outputs/train_log_cls.json`
- 混淆矩阵：`outputs/figures/confusion_matrix_cls.png`

**控制台结果摘要：**

```text
Checkpoint: outputs/checkpoints/best_cls.pt
pooling: cls

epoch=2
val accuracy : 0.5667
val macro F1 : 0.5562

混淆矩阵已保存 -> outputs/figures/confusion_matrix_cls.png
```

**训练过程指标：**

| Epoch | Train Loss | Val Accuracy | Val Macro F1 |
|---:|---:|---:|---:|
| 1 | 1.4380 | 0.5537 | 0.5337 |
| 2 | 1.0542 | 0.5667 | 0.5562 |
| 3 | 0.8358 | 0.5632 | 0.5555 |

**结论：**

- `BERT + CLS` 的最佳验证集准确率为 `0.5667`，最佳 Macro F1 为 `0.5562`。
- 第 2 轮达到最高验证集准确率，第 3 轮训练损失继续下降，但验证集准确率没有继续提升，说明继续训练的收益有限。
- Macro F1 与 Accuracy 接近但略低，说明类别不均衡和少数类表现仍然会影响整体分类质量。

**结果图：**

![BERT CLS 混淆矩阵](outputs/figures/confusion_matrix_cls.png)

## 2. `src/compare_class_weight.py`

**功能：** 对比普通 `CrossEntropyLoss` 和 class weight 加权 `CrossEntropyLoss` 的分类效果，并生成对比图。

**典型运行命令：**

```bash
python src/compare_class_weight.py --pool cls
```

**结果来源：**

- 普通 Loss 日志：`outputs/train_log_cls.json`
- 加权 Loss 日志：`outputs/train_log_cls_weighted.json`
- 对比图：`outputs/figures/compare_class_weight.png`

**控制台结果摘要：**

```text
普通 Loss  -> epoch=2, val_acc=0.5667
加权 Loss  -> epoch=3, val_acc=0.5617

整体指标对比
Accuracy : 0.5667 -> 0.5617, 差值 -0.0050
Macro F1 : 0.5562 -> 0.5571, 差值 +0.0009

对比图已保存 -> outputs/figures/compare_class_weight.png
```

**训练过程指标对比：**

| 方法 | Epoch | Train Loss | Val Accuracy | Val Macro F1 |
|---|---:|---:|---:|---:|
| 普通 Loss | 1 | 1.4380 | 0.5537 | 0.5337 |
| 普通 Loss | 2 | 1.0542 | 0.5667 | 0.5562 |
| 普通 Loss | 3 | 0.8358 | 0.5632 | 0.5555 |
| 加权 Loss | 1 | 1.4524 | 0.5485 | 0.5326 |
| 加权 Loss | 2 | 1.0373 | 0.5520 | 0.5437 |
| 加权 Loss | 3 | 0.8057 | 0.5617 | 0.5571 |

**结论：**

- 加权 Loss 没有提高整体 Accuracy，最佳准确率从 `0.5667` 降到 `0.5617`。
- 加权 Loss 的 Macro F1 从 `0.5562` 小幅提升到 `0.5571`。
- 这说明类别加权对整体准确率帮助有限，但可能改善了部分类别的均衡表现。是否值得使用，需要结合各类别 Recall 和具体业务目标判断。

**结果图：**

![普通 Loss 与类别加权 Loss 对比](outputs/figures/compare_class_weight.png)

## 3. `src_llm/classify_llm.py`

**功能：** 使用本地 `Qwen2-0.5B-Instruct` 进行 zero-shot 新闻标题分类，并保存逐样本预测结果。

**典型运行命令：**

```bash
python src_llm/classify_llm.py --num_samples 200 --seed 42
```

**结果来源：**

- `outputs/llm_zero_shot_results.json`

**控制台结果摘要：**

```text
Zero-Shot LLM 分类结果（Qwen2-0.5B-Instruct）

样本数   : 200
准确率   : 72/200 = 0.3600
无法解析 : 58 条 (29.0%)
结果已保存 -> outputs/llm_zero_shot_results.json
```

**核心指标：**

| 方法 | 样本数 | 正确数 | Accuracy | 无法解析数 | 无法解析比例 |
|---|---:|---:|---:|---:|---:|
| Qwen2-0.5B zero-shot | 200 | 72 | 0.3600 | 58 | 29.0% |

**结论：**

- zero-shot 准确率为 `0.3600`，明显低于 BERT fine-tuning 的验证集准确率。
- 无法解析比例达到 `29.0%`，说明小参数量指令模型在严格输出 15 个固定类别时稳定性不足。
- zero-shot 结果体现了大模型无需训练即可完成任务的能力，但在本任务上仍不如有监督 fine-tuning 稳定。

## 4. `src_llm/evaluate_sft.py`

**功能：** 加载 Qwen2-0.5B-Instruct 的 LoRA SFT adapter，在验证集抽样样本上评估分类准确率，并与 zero-shot 结果对比。

**典型运行命令：**

```bash
python src_llm/evaluate_sft.py --num_samples 200 --seed 42
```

**结果来源：**

- SFT 评估结果：`outputs/llm_sft_results.json`
- SFT 训练日志：`outputs/train_log_sft.json`
- zero-shot 对比结果：`outputs/llm_zero_shot_results.json`

**控制台结果摘要：**

```text
LLM SFT 分类结果

样本数    : 200
准确率    : 116/200 = 0.5800
无法解析  : 2 条 (1.0%)
结果已保存 -> outputs/llm_sft_results.json

三方对比（val 集随机采样，seed=42）
Qwen2-0.5B zero-shot : 0.3600（200 条）
Qwen2-0.5B SFT LoRA  : 0.5800
```

**核心指标：**

| 方法 | 样本数 | 正确数 | Accuracy | 无法解析数 | 无法解析比例 |
|---|---:|---:|---:|---:|---:|
| Qwen2-0.5B zero-shot | 200 | 72 | 0.3600 | 58 | 29.0% |
| Qwen2-0.5B LoRA SFT | 200 | 116 | 0.5800 | 2 | 1.0% |

**SFT 训练 Loss：**

| Epoch | Train Loss |
|---:|---:|
| 1 | 0.7318 |
| 2 | 0.6115 |
| 3 | 0.5184 |

**结论：**

- LoRA SFT 后，抽样 Accuracy 从 zero-shot 的 `0.3600` 提升到 `0.5800`。
- 无法解析比例从 `29.0%` 降到 `1.0%`，说明指令微调显著改善了输出格式稳定性。
- LoRA 只训练少量适配参数，适合作为参数高效微调实验。
- 该结果基于 200 条抽样验证，不应直接认为 LoRA SFT 一定优于 BERT 全量验证结果；更严格比较应使用同一验证集、同一评估口径。

## 5. 总体结果对比

| 脚本 | 方法 | 评估数据 | Accuracy | Macro F1 | 备注 |
|---|---|---|---:|---:|---|
| `src/evaluate.py` | BERT + CLS | val 全量 | 0.5667 | 0.5562 | 普通 CrossEntropyLoss |
| `src/compare_class_weight.py` | BERT + CLS + Class Weight | val 全量 | 0.5617 | 0.5571 | Macro F1 略有提升 |
| `src_llm/classify_llm.py` | Qwen2-0.5B zero-shot | val 抽样 200 条 | 0.3600 | - | 无法解析比例较高 |
| `src_llm/evaluate_sft.py` | Qwen2-0.5B LoRA SFT | val 抽样 200 条 | 0.5800 | - | 输出格式稳定性提升明显 |

## 6. 结果解读

从当前实验看，BERT fine-tuning 是本项目中较稳定的主方法，能够在全量验证集上取得约 `0.57` 的准确率。类别加权 Loss 没有提升整体准确率，但 Macro F1 略有提升，说明它对类别均衡表现可能有一定帮助。

大模型实验中，Qwen2-0.5B zero-shot 的结果较低，主要问题之一是输出格式不稳定，导致无法解析样本较多。LoRA SFT 后，模型在抽样验证集上的准确率和可解析性都有明显改善，说明监督微调对该任务有效。不过由于 BERT 和 LLM 的评估样本范围不同，当前结果更适合用于说明方法差异，而不是作为严格性能排名。
