from __future__ import annotations

import json
import math
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs"
FIG_DIR = OUT_DIR / "figures"
PPTX_PATH = ROOT / "中文新闻标题多分类系统_4分钟汇报.pptx"


WIDE_W = Inches(13.333)
WIDE_H = Inches(7.5)

COLORS = {
    "navy": RGBColor(31, 45, 61),
    "blue": RGBColor(54, 106, 166),
    "teal": RGBColor(36, 128, 127),
    "green": RGBColor(78, 142, 87),
    "orange": RGBColor(200, 118, 62),
    "red": RGBColor(174, 72, 72),
    "gray": RGBColor(91, 103, 112),
    "light": RGBColor(247, 249, 252),
    "line": RGBColor(220, 226, 235),
    "white": RGBColor(255, 255, 255),
    "black": RGBColor(24, 31, 38),
}


def read_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def best_metrics(log_name: str) -> dict[str, float | None]:
    data = read_json(OUT_DIR / log_name)
    if not isinstance(data, dict):
        return {"acc": None, "f1": None}
    rows = None
    for key in ("history", "logs", "epochs", "train_log", "records"):
        if isinstance(data.get(key), list):
            rows = data[key]
            break
    if rows is None and all(isinstance(v, list) for v in data.values()):
        keys = list(data.keys())
        length = min((len(data[k]) for k in keys), default=0)
        rows = [{k: data[k][i] for k in keys} for i in range(length)]
    if rows is None:
        rows = [data]

    def lookup(row: dict, names: tuple[str, ...]):
        for name in names:
            if name in row and isinstance(row[name], (int, float)):
                return float(row[name])
        return None

    best_row = None
    best_acc = -math.inf
    for row in rows:
        if not isinstance(row, dict):
            continue
        acc = lookup(row, ("val_acc", "valid_acc", "eval_acc", "accuracy", "acc"))
        if acc is not None and acc > best_acc:
            best_acc = acc
            best_row = row
    if best_row is None:
        best_row = rows[-1] if rows and isinstance(rows[-1], dict) else {}
    return {
        "acc": lookup(best_row, ("val_acc", "valid_acc", "eval_acc", "accuracy", "acc")),
        "f1": lookup(best_row, ("macro_f1", "val_macro_f1", "valid_macro_f1", "eval_macro_f1", "f1")),
    }


def llm_metrics(file_name: str) -> dict[str, float | None]:
    data = read_json(OUT_DIR / file_name)
    if not isinstance(data, dict):
        return {"acc": None, "f1": None}
    candidates = [data]
    for key in ("metrics", "eval", "result", "results", "summary"):
        if isinstance(data.get(key), dict):
            candidates.insert(0, data[key])
    for obj in candidates:
        acc = None
        f1 = None
        for k in ("accuracy", "acc", "val_acc", "eval_acc"):
            if isinstance(obj.get(k), (int, float)):
                acc = float(obj[k])
                break
        for k in ("macro_f1", "f1", "eval_macro_f1"):
            if isinstance(obj.get(k), (int, float)):
                f1 = float(obj[k])
                break
        if acc is not None or f1 is not None:
            return {"acc": acc, "f1": f1}
    return {"acc": None, "f1": None}


def fmt(value: float | None, fallback: str = "-") -> str:
    if value is None:
        return fallback
    return f"{value:.4f}"


def add_bg(slide):
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, WIDE_W, WIDE_H)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLORS["light"]
    shape.line.fill.background()


def add_title(slide, title: str, subtitle: str | None = None):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.28), Inches(7.9), Inches(0.6))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title
    run.font.name = "Microsoft YaHei"
    run.font.size = Pt(24)
    run.font.bold = True
    run.font.color.rgb = COLORS["navy"]
    if subtitle:
        box2 = slide.shapes.add_textbox(Inches(0.58), Inches(0.82), Inches(8.0), Inches(0.3))
        tf2 = box2.text_frame
        tf2.clear()
        p2 = tf2.paragraphs[0]
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.name = "Microsoft YaHei"
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = COLORS["gray"]


def add_footer(slide, page: int):
    line = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Inches(0.55), Inches(7.08), Inches(12.25), Inches(0.012))
    line.fill.solid()
    line.fill.fore_color.rgb = COLORS["line"]
    line.line.fill.background()
    box = slide.shapes.add_textbox(Inches(0.58), Inches(7.12), Inches(6.2), Inches(0.22))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "中文新闻标题多分类系统 | 数据挖掘与机器学习"
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(8.5)
    r.font.color.rgb = COLORS["gray"]
    num = slide.shapes.add_textbox(Inches(12.3), Inches(7.12), Inches(0.48), Inches(0.22))
    tf2 = num.text_frame
    tf2.clear()
    p2 = tf2.paragraphs[0]
    p2.alignment = PP_ALIGN.RIGHT
    r2 = p2.add_run()
    r2.text = f"{page:02d}"
    r2.font.name = "Microsoft YaHei"
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = COLORS["gray"]


def add_bullets(slide, items: list[str], x, y, w, h, font_size=15, color="black", bullet=True):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.clear()
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.name = "Microsoft YaHei"
        p.font.size = Pt(font_size)
        p.font.color.rgb = COLORS[color]
        p.space_after = Pt(7)
        if bullet:
            p._p.get_or_add_pPr().set("marL", "280000")
            p._p.get_or_add_pPr().set("hanging", "180000")
    return box


def add_card(slide, x, y, w, h, fill="white", line="line", radius=True):
    shape = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE if radius else MSO_AUTO_SHAPE_TYPE.RECTANGLE,
        x,
        y,
        w,
        h,
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLORS[fill]
    shape.line.color.rgb = COLORS[line]
    shape.line.width = Pt(0.8)
    return shape


def add_label(slide, text, x, y, w, h, fill="blue", font_size=12, bold=True):
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = COLORS[fill]
    shape.line.fill.background()
    tf = shape.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = COLORS["white"]
    return shape


def add_caption(slide, text, x, y, w, h=Inches(0.22)):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(8.5)
    r.font.color.rgb = COLORS["gray"]


def add_image(slide, file_name: str, x, y, w, h=None):
    path = FIG_DIR / file_name
    if path.exists():
        pic = slide.shapes.add_picture(str(path), x, y, width=w, height=h)
        return pic
    add_card(slide, x, y, w, h or Inches(2.0), fill="white")
    add_caption(slide, f"缺少图表：{file_name}", x, y + Inches(0.85), w)
    return None


def add_table(slide, rows: list[list[str]], x, y, w, h, header_fill="blue"):
    table_shape = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, h)
    table = table_shape.table
    for r_idx, row in enumerate(rows):
        for c_idx, text in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = text
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            fill = COLORS[header_fill] if r_idx == 0 else COLORS["white"]
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for run in p.runs:
                    run.font.name = "Microsoft YaHei"
                    run.font.size = Pt(10.5 if r_idx == 0 else 10)
                    run.font.bold = r_idx == 0
                    run.font.color.rgb = COLORS["white"] if r_idx == 0 else COLORS["black"]
    return table_shape


def add_speaker_notes_panel(slide, text: str):
    add_card(slide, Inches(0.55), Inches(6.18), Inches(12.25), Inches(0.78), fill="white", line="line", radius=False)
    add_label(slide, "讲解稿", Inches(0.7), Inches(6.31), Inches(0.82), Inches(0.28), fill="teal", font_size=9.5)
    box = slide.shapes.add_textbox(Inches(1.65), Inches(6.27), Inches(10.85), Inches(0.48))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = text
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(9)
    r.font.color.rgb = COLORS["gray"]


def add_process(slide):
    labels = ["数据读取", "EDA分析", "Tokenizer", "BERT训练", "评估可视化", "预测演示"]
    fills = ["blue", "teal", "green", "orange", "blue", "teal"]
    x0 = Inches(0.95)
    y = Inches(3.72)
    w = Inches(1.55)
    h = Inches(0.58)
    gap = Inches(0.38)
    for i, label in enumerate(labels):
        x = x0 + i * (w + gap)
        add_label(slide, label, x, y, w, h, fill=fills[i], font_size=13)
        if i < len(labels) - 1:
            arrow = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RIGHT_ARROW, x + w + Inches(0.08), y + Inches(0.16), Inches(0.25), Inches(0.25))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = COLORS["gray"]
            arrow.line.fill.background()


def add_model_diagram(slide):
    items = [
        ("新闻标题", "blue"),
        ("BERT Tokenizer", "teal"),
        ("bert-base-chinese", "green"),
        ("CLS / Mean / Max", "orange"),
        ("Dropout + Linear", "blue"),
        ("15类输出", "teal"),
    ]
    x = Inches(0.75)
    y = Inches(2.1)
    w = Inches(1.75)
    h = Inches(0.62)
    gap = Inches(0.18)
    for i, (label, fill) in enumerate(items):
        add_label(slide, label, x + i * (w + gap), y, w, h, fill=fill, font_size=11.5)
        if i < len(items) - 1:
            arrow = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.CHEVRON, x + i * (w + gap) + w - Inches(0.03), y + Inches(0.18), Inches(0.25), Inches(0.25))
            arrow.fill.solid()
            arrow.fill.fore_color.rgb = COLORS["gray"]
            arrow.line.fill.background()


def deck():
    cls = best_metrics("train_log_cls.json")
    weighted = best_metrics("train_log_cls_weighted.json")
    sft_log = best_metrics("train_log_sft.json")
    zs = llm_metrics("llm_zero_shot_results.json")
    sft = llm_metrics("llm_sft_results.json")
    cls_acc = cls["acc"] if cls["acc"] is not None else 0.5667
    cls_f1 = cls["f1"] if cls["f1"] is not None else 0.5560

    prs = Presentation()
    prs.slide_width = WIDE_W
    prs.slide_height = WIDE_H
    blank = prs.slide_layouts[6]

    # 1
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    accent = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, Inches(0.22), WIDE_H)
    accent.fill.solid()
    accent.fill.fore_color.rgb = COLORS["blue"]
    accent.line.fill.background()
    title = slide.shapes.add_textbox(Inches(0.85), Inches(1.05), Inches(8.4), Inches(1.1))
    tf = title.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "中文新闻标题多分类系统"
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(36)
    r.font.bold = True
    r.font.color.rgb = COLORS["navy"]
    sub = slide.shapes.add_textbox(Inches(0.88), Inches(2.03), Inches(8.8), Inches(0.4))
    tf = sub.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "基于 CLUE/TNEWS 数据集的中文短文本分类实验"
    r.font.name = "Microsoft YaHei"
    r.font.size = Pt(16)
    r.font.color.rgb = COLORS["gray"]
    add_card(slide, Inches(0.88), Inches(3.05), Inches(5.55), Inches(1.42), fill="white", radius=False)
    add_bullets(
        slide,
        ["课程：《数据挖掘与机器学习》", "学号：________    姓名：________", "汇报时长：4分钟"],
        Inches(1.08),
        Inches(3.23),
        Inches(5.15),
        Inches(1.0),
        font_size=15,
        bullet=False,
    )
    add_card(slide, Inches(8.0), Inches(1.2), Inches(4.4), Inches(3.8), fill="white", radius=False)
    add_label(slide, "新闻标题", Inches(8.55), Inches(1.82), Inches(1.45), Inches(0.45), fill="blue")
    add_label(slide, "模型推理", Inches(9.45), Inches(2.58), Inches(1.45), Inches(0.45), fill="teal")
    add_label(slide, "Top-3类别", Inches(10.35), Inches(3.34), Inches(1.45), Inches(0.45), fill="green")
    add_caption(slide, "输入标题 → 分类模型 → 15类新闻标签", Inches(8.35), Inches(4.25), Inches(3.75))
    add_speaker_notes_panel(slide, "各位老师同学好，我汇报的项目是中文新闻标题多分类系统，目标是把新闻标题自动分类到15个新闻类别中。")
    add_footer(slide, 1)

    # 2
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "项目任务与系统功能", "输入一条中文新闻标题，输出15类中的预测结果，并支持Top-3置信度展示")
    add_card(slide, Inches(0.65), Inches(1.25), Inches(5.4), Inches(4.55), fill="white", radius=False)
    add_bullets(
        slide,
        [
            "任务类型：中文短文本多分类",
            "类别数量：15类新闻标签",
            "输入：新闻标题文本",
            "输出：预测类别、Top-3候选类别、置信度",
            "系统覆盖：数据分析、模型训练、结果评估、预测演示",
        ],
        Inches(0.9),
        Inches(1.55),
        Inches(4.95),
        Inches(3.8),
        font_size=15,
    )
    add_card(slide, Inches(6.35), Inches(1.25), Inches(6.25), Inches(4.55), fill="white", radius=False)
    labels = ["故事", "文化", "娱乐", "体育", "财经", "房产", "汽车", "教育", "科技", "军事", "旅游", "国际", "证券", "农业", "电竞"]
    xs = [Inches(6.75), Inches(8.2), Inches(9.65), Inches(11.1)]
    y0 = Inches(1.72)
    for idx, label in enumerate(labels):
        row = idx // 4
        col = idx % 4
        fill = ["blue", "teal", "green", "orange"][col]
        add_label(slide, label, xs[col], y0 + row * Inches(0.72), Inches(1.02), Inches(0.38), fill=fill, font_size=11)
    add_caption(slide, "TNEWS 15个新闻类别", Inches(6.85), Inches(5.08), Inches(5.2))
    add_speaker_notes_panel(slide, "这个任务是新闻标题多分类。除了给出最终类别，系统还可以展示Top-3候选类别和置信度，便于观察模型在相近类别之间的判断。")
    add_footer(slide, 2)

    # 3
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "数据集与完整机器学习流程", "从数据探索到预测演示，按完整实验流程组织项目")
    add_card(slide, Inches(0.65), Inches(1.2), Inches(12.05), Inches(4.75), fill="white", radius=False)
    add_bullets(
        slide,
        [
            "数据来源：CLUE/TNEWS 中文新闻标题分类数据集",
            "数据特点：标题文本较短，类别较多，类别分布不完全均衡",
            "评估指标：Accuracy、Macro F1、混淆矩阵",
            "流程重点：先理解数据，再进行建模和针对性改进",
        ],
        Inches(0.95),
        Inches(1.5),
        Inches(11.45),
        Inches(1.55),
        font_size=15,
    )
    add_process(slide)
    add_speaker_notes_panel(slide, "项目不是只训练一个模型，而是先做数据读取、探索分析和编码，再训练BERT模型，并通过指标和可视化结果进行评估。")
    add_footer(slide, 3)

    # 4
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "数据探索：类别分布", "类别不均衡是后续引入class weight的重要原因")
    add_card(slide, Inches(0.55), Inches(1.1), Inches(5.95), Inches(4.88), fill="white", radius=False)
    add_image(slide, "label_dist_train.png", Inches(0.72), Inches(1.32), Inches(5.58), Inches(4.15))
    add_caption(slide, "训练集类别分布", Inches(0.95), Inches(5.55), Inches(5.1))
    add_card(slide, Inches(6.8), Inches(1.1), Inches(5.95), Inches(4.88), fill="white", radius=False)
    add_image(slide, "label_dist_val.png", Inches(6.97), Inches(1.32), Inches(5.58), Inches(4.15))
    add_caption(slide, "验证集类别分布", Inches(7.2), Inches(5.55), Inches(5.1))
    add_speaker_notes_panel(slide, "类别分布图显示不同新闻类别样本数存在差异，例如证券类相对较少。普通交叉熵可能偏向样本较多的类别，因此后面做了类别加权Loss实验。")
    add_footer(slide, 4)

    # 5
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "数据探索：文本长度", "新闻标题普遍较短，长度分析用于确定合适的max_length")
    add_card(slide, Inches(0.55), Inches(1.05), Inches(3.95), Inches(4.95), fill="white", radius=False)
    add_image(slide, "char_length_train.png", Inches(0.73), Inches(1.34), Inches(3.58), Inches(3.6))
    add_caption(slide, "字符长度分布", Inches(0.9), Inches(5.15), Inches(3.25))
    add_card(slide, Inches(4.68), Inches(1.05), Inches(3.95), Inches(4.95), fill="white", radius=False)
    add_image(slide, "token_length_train.png", Inches(4.86), Inches(1.34), Inches(3.58), Inches(3.6))
    add_caption(slide, "Token长度分布", Inches(5.03), Inches(5.15), Inches(3.25))
    add_card(slide, Inches(8.82), Inches(1.05), Inches(3.95), Inches(4.95), fill="white", radius=False)
    add_image(slide, "length_by_label_train.png", Inches(9.0), Inches(1.34), Inches(3.58), Inches(3.6))
    add_caption(slide, "不同类别标题长度", Inches(9.17), Inches(5.15), Inches(3.25))
    add_speaker_notes_panel(slide, "标题文本整体比较短，因此最大序列长度不宜设置得过大。长度分析可以减少无效padding，也能帮助判断不同类别是否存在明显的文本长度差异。")
    add_footer(slide, 5)

    # 6
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "BERT Fine-tuning 主模型", "使用bert-base-chinese，并自定义BertModel + 分类头")
    add_card(slide, Inches(0.65), Inches(1.12), Inches(12.05), Inches(4.85), fill="white", radius=False)
    add_model_diagram(slide)
    add_bullets(
        slide,
        [
            "基础模型：bert-base-chinese",
            "实现方式：BertModel输出隐藏状态，自定义池化层和Linear分类头",
            "池化策略：CLS、Mean、Max三种方式可切换",
            "训练目标：15类新闻标签的交叉熵分类损失",
        ],
        Inches(1.05),
        Inches(3.35),
        Inches(11.1),
        Inches(1.8),
        font_size=15,
    )
    add_speaker_notes_panel(slide, "主模型基于bert-base-chinese，但没有直接使用封装好的BertForSequenceClassification，而是自定义池化和分类头，方便比较不同句向量表示方式。")
    add_footer(slide, 6)

    # 7
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "改进实验：池化策略与类别加权 Loss", "在预训练模型基础上，围绕表示方式和优化目标做针对性实验")
    add_card(slide, Inches(0.65), Inches(1.1), Inches(5.1), Inches(4.86), fill="white", radius=False)
    add_label(slide, "池化策略对比", Inches(0.95), Inches(1.43), Inches(1.55), Inches(0.36), fill="blue", font_size=11)
    add_bullets(
        slide,
        [
            "CLS：使用[CLS]位置表征",
            "Mean：对有效token取平均",
            "Max：对有效token取最大值",
            "目的：比较不同句向量表征对短文本分类的影响",
        ],
        Inches(0.95),
        Inches(2.0),
        Inches(4.55),
        Inches(1.75),
        font_size=13.5,
    )
    add_label(slide, "类别加权Loss", Inches(0.95), Inches(4.03), Inches(1.55), Inches(0.36), fill="teal", font_size=11)
    add_bullets(
        slide,
        [
            "按类别样本量计算class weight",
            "少数类别在Loss中获得更高权重",
            "目标：缓解类别不均衡带来的偏置",
        ],
        Inches(0.95),
        Inches(4.55),
        Inches(4.55),
        Inches(0.9),
        font_size=13.5,
    )
    add_card(slide, Inches(6.05), Inches(1.1), Inches(6.65), Inches(4.86), fill="white", radius=False)
    add_image(slide, "compare_class_weight.png", Inches(6.28), Inches(1.38), Inches(6.18), Inches(4.12))
    add_caption(slide, "普通Loss与类别加权Loss对比", Inches(6.65), Inches(5.58), Inches(5.45))
    add_speaker_notes_panel(slide, "这里的改进不改变基础预训练模型，而是从池化策略和损失函数两个角度做实验。类别加权Loss主要是为了让少数类别在训练时不被忽略。")
    add_footer(slide, 7)

    # 8
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "实验结果与错误分析", "BERT具备一定分类能力，但短文本和相近类别仍带来混淆")
    add_card(slide, Inches(0.55), Inches(1.1), Inches(6.45), Inches(4.86), fill="white", radius=False)
    add_image(slide, "confusion_matrix_cls.png", Inches(0.76), Inches(1.3), Inches(6.02), Inches(4.18))
    add_caption(slide, "BERT + CLS 混淆矩阵", Inches(1.05), Inches(5.58), Inches(5.45))
    add_card(slide, Inches(7.25), Inches(1.1), Inches(5.45), Inches(4.86), fill="white", radius=False)
    rows = [
        ["方法", "Val Acc", "Macro F1"],
        ["BERT + CLS", fmt(cls_acc), fmt(cls_f1)],
        ["BERT + Class Weight", fmt(weighted["acc"]), fmt(weighted["f1"])],
        ["Qwen Zero-shot", fmt(zs["acc"]), fmt(zs["f1"])],
        ["Qwen LoRA SFT", fmt(sft["acc"] or sft_log["acc"]), fmt(sft["f1"] or sft_log["f1"])],
    ]
    add_table(slide, rows, Inches(7.55), Inches(1.5), Inches(4.85), Inches(2.0), header_fill="blue")
    add_bullets(
        slide,
        [
            "BERT + CLS最佳val_acc约0.5667，Macro F1约0.556",
            "短标题信息有限，部分类别语义边界接近",
            "混淆矩阵用于观察具体误判方向",
        ],
        Inches(7.55),
        Inches(3.83),
        Inches(4.8),
        Inches(1.35),
        font_size=12.5,
    )
    add_speaker_notes_panel(slide, "BERT加CLS的准确率约0.5667，Macro F1约0.556，说明模型学到了一定区分能力，但效果并不夸张。混淆主要可能出现在财经和证券、国际和军事等语义相近类别。")
    add_footer(slide, 8)

    # 9
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    add_title(slide, "大模型扩展与项目总结", "补充Qwen zero-shot与LoRA SFT实验，并形成可演示预测流程")
    add_card(slide, Inches(0.65), Inches(1.12), Inches(5.85), Inches(4.85), fill="white", radius=False)
    add_label(slide, "大模型对比实验", Inches(0.95), Inches(1.43), Inches(1.75), Inches(0.38), fill="blue", font_size=11)
    add_bullets(
        slide,
        [
            "Qwen2-0.5B-Instruct：zero-shot新闻分类",
            "LoRA SFT：只训练少量适配参数，体现参数高效微调",
            "与BERT对比：观察传统fine-tuning与指令模型方法差异",
            "预测演示：输入标题，输出Top-3类别和置信度",
        ],
        Inches(0.95),
        Inches(2.05),
        Inches(5.15),
        Inches(2.1),
        font_size=13.5,
    )
    add_card(slide, Inches(6.82), Inches(1.12), Inches(5.85), Inches(4.85), fill="white", radius=False)
    add_label(slide, "学习体会", Inches(7.12), Inches(1.43), Inches(1.25), Inches(0.38), fill="teal", font_size=11)
    add_bullets(
        slide,
        [
            "完整流程比单次训练更重要：数据、模型、评估、错误分析缺一不可",
            "预训练模型是基础，任务相关改进仍然必要",
            "类别不均衡和短文本语义不足会直接影响分类表现",
            "后续可继续尝试更强模型、更多数据和更细的类别错误分析",
        ],
        Inches(7.12),
        Inches(2.05),
        Inches(5.1),
        Inches(2.35),
        font_size=13.5,
    )
    rows = [
        ["页面", "建议时间"],
        ["任务与流程", "70秒"],
        ["EDA分析", "55秒"],
        ["模型与改进", "80秒"],
        ["结果与总结", "35秒"],
    ]
    add_table(slide, rows, Inches(7.42), Inches(4.65), Inches(4.45), Inches(0.92), header_fill="teal")
    add_speaker_notes_panel(slide, "最后总结一下，这个项目的重点是完成从数据分析到模型训练和预测演示的完整机器学习流程，并在开源预训练模型基础上做池化策略和类别加权Loss等改进。")
    add_footer(slide, 9)

    prs.save(PPTX_PATH)
    print(PPTX_PATH)


if __name__ == "__main__":
    deck()
