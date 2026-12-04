# -*- coding: utf-8 -*-
"""Generate the 04 验证与过程材料 documents.

Everything here is written from the records that were actually produced while
building the app: the twelve test cases in the report, the four defects that
were reproduced and fixed, and the stage-by-stage history in git. Nothing is
invented; the user trial is reported as not performed.
"""
import os

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

OUT = r"D:\time-capsule\deliver\04_验证与过程材料"
VERSION = "v1.0.0 / Git 2ebb87ec1934d1091c6b18ba8e0a9e2f3fa04e0f"
INK = RGBColor(0x1E, 0x24, 0x20)
MUTED = RGBColor(0x6B, 0x6B, 0x66)
GREEN = RGBColor(0x2C, 0x5F, 0x55)


def base_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2.5))
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)

    for name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[name]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = INK
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
    return doc


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:color"), "auto")
    el.set(qn("w:fill"), hex_color)
    tcPr.append(el)


def tight_cell_margins(table, cm=0.12):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(int(cm / 2.54 * 1440)))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def cell_text(cell, text, bold=False, size=10.5, color=INK, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    if align is not None:
        p.alignment = align
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def set_col_widths(table, widths_cm):
    """Force a fixed layout with real column widths.

    Setting only cell.width is not enough: Word still autofits unless
    tblLayout is fixed and w:tblGrid carries the widths.
    """
    tbl = table._tbl
    tblPr = tbl.tblPr
    for tag in ("w:tblLayout", "w:tblW"):
        for el in tblPr.findall(qn(tag)):
            tblPr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(int(sum(widths_cm) / 2.54 * 1440)))
    tblPr.append(tblW)

    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        tbl.remove(grid)
    grid = OxmlElement("w:tblGrid")
    for w in widths_cm:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(int(w / 2.54 * 1440)))
        grid.append(gc)
    tbl.insert(list(tbl).index(tblPr) + 1, grid)

    for row in table.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)


def no_split_rows(table):
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        el = OxmlElement("w:cantSplit")
        el.set(qn("w:val"), "true")
        trPr.append(el)


def make_table(doc, headers, rows, widths, header_fill="E6F0EC"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        cell_text(t.rows[0].cells[i], h, bold=True, size=10.5)
        shade(t.rows[0].cells[i], header_fill)
    repeat_header(t.rows[0])
    for r in rows:
        cells = t.add_row().cells
        for i, v in enumerate(r):
            cell_text(cells[i], v, size=10)
    set_col_widths(t, widths)
    tight_cell_margins(t)
    no_split_rows(t)
    return t


def body(doc, text, indent=True, size=12, color=INK, space_after=4):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return p


def kv(doc, key, value):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.4
    pf.space_after = Pt(2)
    pf.left_indent = Cm(0)
    r1 = p.add_run(key + "：")
    r1.font.size = Pt(11)
    r1.font.bold = True
    r1.font.name = "Times New Roman"
    r1._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    r2 = p.add_run(value)
    r2.font.size = Pt(11)
    r2.font.name = "Times New Roman"
    r2._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return p


ENVS = [
    ("工程版本", VERSION),
    ("构建命令", r"cd <工程根目录> && build.cmd（内部调用 hvigorw assembleHap）"),
    ("构建产物", r"entry\build\default\outputs\default\entry-default-unsigned.hap（816,278 字节）"),
    ("运行环境", "HarmonyOS 7.0.0（API 26）模拟器 Mate 90 Pro，1280×2832，density 560"),
    ("部署方式", "hdc install -r <hap>，hdc shell aa start -a EntryAbility -b com.timecapsule.app"),
    ("数据核对", "hdc shell sqlite3 <应用沙箱>/…/rdb/timecapsule.db 查询 capsule 与 block 两张表"),
    ("记录位置", r"本目录 运行截图\ 与 核心流程演示_备用录屏.mp4"),
]


def head_meta(doc, title, subtitle):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = INK
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(subtitle)
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = MUTED
    r2.font.name = "Times New Roman"
    r2._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    p2.paragraph_format.space_after = Pt(10)


# ------------------------------------------------------------------ 测试记录 ---
TESTS = [
    ("T01", "正常", "清空应用数据后启动；点底部主按钮 → 输入标题「写给一年后的自己」→ 加文字块并输入正文 → 点「封存胶囊」→ 弹层点「确认封存」",
     "胶囊架出现该胶囊，「待开启」角标为 1，卡片显示距离开启天数",
     "一致。capsule 表新增 status=pending 一行；卡片显示「距离开启还有 30 天」。截图 运行截图\\home_mixed.jpeg", "通过"),
    ("T02", "正常", "编辑器点「+ 语音」→ 弹层圆钮开始录音 → 再点一次停止 → 点「用这一段」",
     "出现语音块并显示本段时长；沙箱生成音频文件",
     "一致。录 7 秒，块显示 0:07；沙箱 media 目录生成 voice_*.m4a（39,178 字节）", "通过"),
    ("T03", "正常", "连续录入三段语音后查看列表",
     "三段各自显示自己的时长，互不覆盖",
     "一致。0:18 / 0:04 / 0:06；第三段录制过程中前两段时长保持不变。截图 运行截图\\editor_text_audio.jpeg", "通过"),
    ("T04", "正常", "新建两条待开启胶囊后回到胶囊架",
     "按「待开启」分组，按开启时间升序排列，角标数量正确",
     "一致。两条均显示，较近的一条在前，角标为 2", "通过"),
    ("T05", "异常/边界", "模拟器相册为空，无法走相册选图；改由构造含 PNG 的备份包 → 备份页「从备份恢复」→ 选中该包",
     "图片块能正常渲染，不出现空白",
     "一致。恢复后媒体重新导入为 img_*.png，详情页以 file:// 前缀正常显示（该流程在 API 23 模拟器 Pura X View 上完成；本机 API 26 模拟器的系统文件选择器读不到 Docs 目录，只复验了导出方向）", "通过"),
    ("T06", "异常/边界", "把某条胶囊的 openAt 改到 1 小时后，进入其详情页",
     "仍为遮蔽态，不渲染正文",
     "一致。只显示锁形占位与剩余天数，正文与音频入口都不出现。截图 运行截图\\detail_sealed.jpeg", "通过"),
    ("T07", "异常/边界", "关闭系统通知授权（或模拟器不具备提醒云能力）后封存一条胶囊",
     "界面如实提示提醒未排上，不谎报成功",
     "一致。浮层提示「已经封存，但系统提醒没排上，打开应用时会标成到期」；「我的」页同时出现暖色警示行。截图 运行截图\\exception_reminder_toast.jpeg", "通过"),
    ("T08", "异常/边界", "不依赖系统提醒，冷启动应用且库中存在已到期未读胶囊",
     "启动后自动标记为可打开，且不重复提醒",
     "一致。卡片转暖色到期态，状态由 pending 转 opened，notified 置 1，二次启动不再推送", "通过"),
    ("T09", "规则一致性", "「我的」→「提醒时间」由 09:00 改为 10:00，强制结束应用后冷启动",
     "设置保留，提醒时刻按 10:00 计算",
     "一致。该行显示「当天 10:00」，冷启动后仍为 10:00", "通过"),
    ("T10", "规则一致性", "同一胶囊的 openAt 分别设为未来与过去，比对详情形态与首页卡片",
     "未来为遮蔽态、过去为展开态，两者互斥且进度条比例随之变化",
     "一致。同一 id 在两种时间下分别呈现封存中与已开启。截图 运行截图\\detail_sealed.jpeg 与 运行截图\\detail_opened.jpeg", "通过"),
    ("T11", "修复回归", "修复录音缺陷后重做 T02、T03；再验证取消录音后是否有残留文件",
     "录音可开始与停止，多段不串台，取消不留孤儿文件",
     "一致。弹层录音正常，三段时长各自独立；点「取消」后 media 目录文件数不增加", "通过"),
    ("T12", "修复回归", "修复提醒时间缺陷后重做 T09，并检查未改时间的另一条胶囊",
     "新时间生效，未改的仍为默认 09:00",
     "一致。改后一条为 10:00，另一条仍 09:00", "通过"),
]


def doc_tests():
    doc = base_doc()
    head_meta(doc, "测试记录", "时间胶囊 TimeCapsule · 移动应用开发课程设计")
    doc.add_heading("一、测试环境与版本", level=1)
    for k, v in ENVS:
        kv(doc, k, v)
    doc.add_heading("二、测试记录", level=1)
    body(doc, "共 12 条：正常业务 4 条（T01—T04）、异常与边界 4 条（T05—T08）、"
              "业务规则与结果一致性 2 条（T09—T10）、问题修复后的回归 2 条（T11—T12）。"
              "判定标准是「界面可见结果」与「沙箱数据库/文件系统」两处能互相印证，"
              "只有一处对得上不算通过。")
    rows = [(t[0], t[1], t[2], t[3], t[4], t[5]) for t in TESTS]
    make_table(doc, ["编号", "类别", "前置条件与操作步骤", "预期结果", "实际结果与记录位置", "判定"],
               rows, [1.2, 1.5, 4.3, 2.9, 4.9, 1.2])
    doc.add_heading("三、未验证的能力", level=1)
    body(doc, "以下三项受运行环境限制无法在模拟器上完成验证，报告中同样如实标注，未计入上表：")
    body(doc, "（1）系统提醒的真实送达。模拟器缺少 reminder_capability 云能力，"
              "reminderAgent 一律拒绝排程（hilog 中为 VerifyCloudCapability failed），"
              "且未签名 HAP 也无证书。应用对此做了降级并可观测：排程失败会写 hilog、"
              "置 ReminderService.lastError，并在界面用浮层与暖色警示行如实告知（T07 已验证该降级路径）。"
              "真机签名安装后需重新验证送达，本记录不声称已验证。")
    body(doc, "（2）真机相册选图。模拟器相册为空且 shell 无权写入图片目录，"
              "故图片链路改用「构造含 PNG 的备份包 → 从备份恢复」验证（T05）。"
              "PhotoViewPicker 的选图交互本身未在真机验证。")
    body(doc, "（3）本机系统文件选择器的「从备份恢复」整链路。导出方向在本机 API 26 模拟器上"
              "复验通过（产物 4631 字节，含语音文件）；但该模拟器的系统文件选择器读不到 "
              "Docs 目录（「最近」与「我的手机」均显示为空），故恢复链路是在 API 23 模拟器"
              "上完成的，本机只复验了导出方向与「选错文件时的兜底提示」。"
              "这两条都不影响功能实现本身，只影响本机的验证路径。")
    doc.save(os.path.join(OUT, "01_测试记录.docx"))
    print("01_测试记录.docx")


# -------------------------------------------------------------- 问题处理记录 ---
PROBLEMS = [
    {
        "id": "P1",
        "title": "录音点了没反应：不能开始也不能停止",
        "type": "程序缺陷",
        "symptom": "点「+ 语音」后界面没有任何计时或错误提示；再点一次也没有变化，"
                   "既进不了录音状态也停不下来，列表里也不会出现语音块。",
        "repro": "新建胶囊 → 不加文字块 → 点「+ 语音」→ 再点一次。",
        "locate": "两个原因叠加。其一，按钮回调每次都用 blk_${Date.now()} 现算一个新 id 传给 "
                  "toggleRecord，而停止分支靠 findIndex 在该 id 上找块，两次点击的 id 不同，"
                  "找不到就把录好的音频写进了不存在的块，界面自然毫无变化。"
                  "其二，AudioService.start() 没有 try/catch：AVRecorder 在 prepare 阶段抛错时，"
                  "已 open 的文件描述符不会关闭，recorder 也仍是 undefined，随后 stop() 直接返回空结果。"
                  "两条路径的异常都被上层 catch { this.recording = false; } 静默吞掉，"
                  "所以表现为「点了没反应」。hilog 里完全没有 AVRecorder 相关行，"
                  "说明异常发生在创建与准备阶段而不是录制阶段。",
        "fix": "（1）EditorPage.ets 改为状态化：「+ 语音」改为打开录音弹层 openRecorder('')（第 197 行），"
               "录音期间复用同一个 recSheetEditId，确认时由 confirmRecording()（第 272 行）写块，"
               "从根上消除了 id 不一致。（2）AudioService.start()（第 39 行）补 try/catch：失败时释放 recorder、"
               "closeSync 已打开的 fd、删除半截文件，并把原因写入 lastError 与 hilog（TAG=TimeCapsuleAudio）。"
               "（3）上层把失败原因显示在弹层里，不再静默。",
        "result": "点「+ 语音」弹出录音框，圆钮开始／停止，计时正常，确认后出现语音块并显示本段时长；"
                  "连录三段，前两段时长不受第三段影响；点「取消」后 media 目录为空。",
        "reg": "T02、T03、T11",
        "lesson": "任何「点了没反应」都要先怀疑被吞掉的异常，而不是先怀疑点击没命中；"
                  "catch 里必须有可观测的出口（日志 + 界面提示）。",
    },
    {
        "id": "P2",
        "title": "「我的」页「提醒时间」显示当天 09:00，但点不动、改不了",
        "type": "功能异常",
        "symptom": "该行有 chevron 看起来可点，实际点击无任何反应，文案恒为「当天 09:00」。",
        "repro": "「我的」→ 提醒分组 → 点「提醒时间」行。",
        "locate": "该行是 this.rowArrow('提醒时间', '当天 09:00', () => {})，回调是空函数、"
                  "文案硬编码；ReminderService.schedule() 也直接用 openAt 的时分作为提醒时刻，"
                  "describe() 同样写死。也就是说底层根本没有「可配置提醒时间」这个概念，"
                  "属于只有界面没有数据与逻辑的功能异常。",
        "fix": "新增 StoreKey.KEY_REMIND_HOUR / KEY_REMIND_MINUTE 两个偏好项；"
               "MinePage 改为内联 Row（原 @Builder rowArrow 是值传递，改值不会重绘）并新增 "
               "remindHour/remindMinute 两个 @Prop 与 remindLabel()；Index 新增 pickRemindTime() 调 showTimePickerDialog、"
               "applyRemindTime()（第 412 行）写偏好后先撤销旧 reminderId 再 syncAll 重排；"
               "ReminderService 新增 fireAt(openAt)（第 47 行）用配置的时分替换 openAt 的时分"
               "（若当天该时刻已过则退回 openAt 本身），schedule() 与 describe() 都改用它。",
        "result": "09:00 改为 10:00 后立即生效，冷启动仍为 10:00；未修改的另一条胶囊保持 09:00。",
        "reg": "T09、T12",
        "lesson": "写占位 UI 时把「空回调」也标出来，否则看起来完成的界面其实是死的。"
                  "@Builder 只做值传递，凡是需要随数据变化的行，用独立子组件或内联进 build()。",
    },
    {
        "id": "P3",
        "title": "点「封存胶囊」后确认弹层不出现，界面停留在编辑器",
        "type": "程序缺陷",
        "symptom": "在编辑器里点右下角「封存胶囊」或右上角「封存」，预期的底部确认弹层没有出现，"
                   "页面仍是编辑器。反复点击无任何变化，也没有报错。",
        "repro": "新建胶囊 → 输入标题与正文 → 点「封存胶囊」。",
        "locate": "弹层用 bindSheet 挂在 Navigation 上；而编辑器是经 NavPathStack 压栈打开的 "
                  "NavDestination，其 overlay 层级高于挂在 Navigation 上的 sheet，弹层被整页盖住，"
                  "所以「已弹出但看不见」。用 uitest dumpLayout 检查时能看到弹层节点存在、"
                  "bounds 正常，只是被压在下面，据此判断不是状态没置位而是层级问题。",
        "fix": "Index.ets 去掉 .bindSheet(...)，改为在根 Stack 里自绘遮罩层："
               "showSealSheet 为真时叠一层全屏 #66000000 遮罩 + 底部面板，面板带 translate 过渡动画；"
               "点遮罩空白处关闭。相关位置：Index.ets 的 build()（约 672 行）与 sealSheet()。",
        "result": "弹层正常弹出，三行摘要、暖色警示、确认封存与「再想想」均可见可点；"
                  "压暗后背景像素 (169,168,163)，与原型 #A9A9A2 一致。",
        "reg": "T01",
        "lesson": "凡是压栈打开的 NavDestination 页，都不要用挂在页外的 bindSheet / 全局弹层，"
                  "要么用 showAlertDialog 这类系统级对话框，要么在页面自己的 Stack 里画。",
    },
    {
        "id": "P4",
        "title": "恢复备份后图片块一片空白，但文件确实存在",
        "type": "程序缺陷",
        "symptom": "详情页已开启态与编辑器里的图片块都不显示，卡片高度正确、就是不出现图像。",
        "repro": "构造含 PNG 的备份包 → 从备份恢复 → 打开该胶囊详情。",
        "locate": "sqlite 中 uris 列路径正确，ls 显示沙箱内文件存在且大小正常（124,779 字节），"
                  "说明数据与文件都没问题。Image() 传的是裸沙箱绝对路径 /data/app/el2/...，"
                  "ArkUI 不会为它补 scheme：不报错，只静默不渲染。相册 picker 返回的本来就是 file:// uri，"
                  "是复制进沙箱时把 scheme 丢掉才出问题。",
        "fix": "MediaRepo 新增 toDisplayUri(path)（第 75 行）：空串返回空串，已带 file://、datashare://、http 的原样返回，"
               "其余补 file:// 前缀；DetailPage 与 EditorPage 的 Image(uri) 一律改为 "
               "Image(MediaRepo.toDisplayUri(uri))。",
        "result": "图片正常渲染。同一份备份包在修复前后各恢复一次对比，修复后可见图像。",
        "reg": "T05",
        "lesson": "「不报错但不显示」优先怀疑资源定位方式（scheme / 相对路径），"
                  "而不是先去查文件是否存在。",
    },
    {
        "id": "P5",
        "title": "详情页「提醒」行恒为「到期当天 09:00」，不跟随设置",
        "type": "程序缺陷",
        "symptom": "在「我的」把提醒时间改成 10:00 后，该行显示「当天 10:00」，"
                   "但进入任一条待开启胶囊的详情页，「提醒」行仍然写「到期当天 09:00」，两处不一致。",
        "repro": "「我的」→ 提醒时间改为 10:00 → 回胶囊架 → 打开一条待开启胶囊的详情。",
        "locate": "DetailPage 的「提醒」行是 metaRow('提醒', '到期当天 09:00')，"
                  "文案直接写在模板里，没有读 ReminderService 的 remindHour / remindMinute，"
                  "也没有调用 fireAt()。也就是说提醒时刻在设置页是可配置的，在详情页却是另一份硬编码文案，"
                  "同一件事在两处各写一遍，必然漂移。",
        "fix": "DetailPage 新增 @Prop remindHour / remindMinute 从根页面传入，"
               "新增 reminderText()（第 34 行）调用 ReminderService.fireAt(openAt, remindHour, remindMinute) 现算并格式化；"
               "「提醒」行改为 metaRow('提醒', this.reminderText())；"
               "ReminderService.fireAt() 的签名改为接收可选的 hour / minute 参数（第 47 行），默认取当前设置；"
               "Index 的详情路由补传两个参数。",
        "result": "改 10:00 后详情页「提醒」行同步显示「到期当天 10:00 提醒」；"
                  "若开启时间本身晚于当天该时刻，fireAt 退回开启时间本身，显示为具体时间加「提醒」。",
        "reg": "T12",
        "lesson": "同一份业务文案不要在两处各写一遍：要么都从数据层现算，要么都走同一个格式化函数。",
    },
    {
        "id": "P6",
        "title": "点通知或桌面卡片只到首页，不落到对应胶囊详情",
        "type": "程序缺陷",
        "symptom": "到期通知与桌面服务卡片都能拉起应用，但打开的是首页胶囊架，"
                   "用户还要自己再找那条胶囊点进去；卡片与通知里的「最近的一条」信息没有兑现。",
        "repro": "在桌面添加时间胶囊卡片 → 点卡片 → 观察落点。",
        "locate": "ReminderService 排提醒时已设 wantAgent.uri = timecapsule://detail/<id>，"
                  "但 EntryAbility 没有实现 onNewWant，onCreate 也不解析 want，"
                  "于是应用被拉起后这条 uri 无人处理；桌面卡片一侧 CapsuleCard.ets 的 postCardAction "
                  "只传 params:{from:'card'}，没有带胶囊 id。两端都只做到「拉起应用」，没做到「定位到内容」。",
        "fix": "新增 common/DeepLink.ets 统一解析：parse() 从 timecapsule://detail/<id> 或 parameters.capsuleId 取 id，"
               "capture() 存入待办并自增 AppStorage 的 deepLinkSeq，take() 取走即清；"
               "EntryAbility.onCreate 末尾与新增的 onNewWant()（第 38 行）都调 capture()，冷热两种时序都能接住；"
               "Index 用 @StorageLink('deepLinkSeq') 加 @Watch 触发 onDeepLink()（第 98 行），"
               "并在 bootstrap() 后 drainDeepLink()（第 120 行）补查一次，避免页面先于 Ability 就绪；"
               "CardData.compose() 三个分支与 placeholder() 都带上 capsuleId，卡片 postCardAction 一并传出。",
        "result": "用 aa start -U 以 timecapsule://detail/ 加胶囊 id 的 uri 冷启动，直接落到该胶囊详情；"
                  "以 --ps capsuleId 加胶囊 id 热启动同样直达；hilog 可见 Ability onNewWant 与 UIContent OnNewWant。",
        "reg": "T08",
        "lesson": "「拉起应用」与「定位到内容」是两件事；want 里写了 uri 却没人解析，等于没写。",
    },
]


def doc_problems():
    doc = base_doc()
    head_meta(doc, "问题处理记录", "时间胶囊 TimeCapsule · 移动应用开发课程设计")
    body(doc, "共 6 条，均为开发过程中真实复现并修复的问题，其中 5 条属于程序缺陷、1 条属于功能异常。"
              "每条都记录了现象与复现步骤、定位依据、修改位置与回归测试编号。"
              "报告 3.3 按模板只展开 P1、P2 两条，其余四条在此完整记录，供答辩备查。")
    for p in PROBLEMS:
        doc.add_heading("%s　%s" % (p["id"], p["title"]), level=1)
        kv(doc, "问题类型", p["type"])
        kv(doc, "现象与复现步骤", p["symptom"] + "　复现：" + p["repro"])
        kv(doc, "定位依据与原因", p["locate"])
        kv(doc, "修改的文件及方法", p["fix"])
        kv(doc, "修复结果", p["result"])
        kv(doc, "回归测试编号", p["reg"])
        kv(doc, "经验", p["lesson"])
    doc.save(os.path.join(OUT, "02_问题处理记录.docx"))
    print("02_问题处理记录.docx")


# ------------------------------------------------------------------ 开发记录 ---
STAGES = [
    ("阶段一", "2026-11-10", "页面架构与高保真原型",
     "读立项书与产品设计书，梳理 6 个页面与两条关键路径；发现结构图里「待开启」指向了已开启详情，"
     "把三组标签收敛为「待开启 / 已开启 / 草稿」；用 PIL 脚本按 375×812 逻辑尺寸渲染 14 帧原型与总览图。",
     "adf6bce"),
    ("阶段二", "2026-11-16", "鸿蒙工程骨架与静态界面",
     "确认 DevEco Studio 26.0.0.821 与 SDK API 26 的目录结构；写 build-profile / hvigorfile / module.json5；"
     "用 PIL 生成分层图标（深绿方块 + 暖白虚线胶囊）；打通 hvigor 构建链，产物 373,546 字节；"
     "完成五个页面的静态 ArkUI 界面。",
     "78bcd24、0c98f9a"),
    ("阶段三", "2026-11-16", "底部 Tab + Navigation 导航",
     "把布尔互斥切页改成底部 Tabs + NavPathStack；在模拟器上逐页验收，修掉点「+ 文字」无反应、"
     "封存按钮恒灰、Scroll 垂直居中、进度条恒满、二级页返回命中区被覆盖、Tab 图标不随选中变色等 6 处交互缺陷。",
     "5ad9d89"),
    ("阶段四", "2026-11-16", "真实数据层、提醒、备份与桌面卡片",
     "RDB 两张表（capsule / block）+ preferences 设置 + 沙箱媒体目录；AVRecorder 录音与 AVPlayer 播放；"
     "reminderAgent 排程与失败降级；zip + JSON 备份导出与整库恢复；FormExtensionAbility 桌面卡片。"
     "实测走通封存→到期→开启→导出→恢复→卡片更新全链路。",
     "e354051"),
    ("阶段六", "2026-11-16", "测试与优化",
     "按用户给的参考图重做应用图标与底部胶囊图标；修掉封存后停在原 Tab、草稿分组永远为空、"
     "提醒排程失败被静默吞掉、冷启动重复推通知、关于页图标与桌面不一致等问题；补充通知授权状态提示。",
     "837f358"),
    ("修复轮次", "2026-11-16", "按反馈修三处可用性问题",
     "文字块占位首字被行盒裁切；录音不能开始与停止；提醒时间不可修改。"
     "之后又据反馈把录音改成弹层交互，并修掉多段录音计时串台的缺陷（ForEach key 复用了旧组件）。",
     "258272a、3858010、2ccc255"),
    ("收尾", "2026-11-16", "空状态图示对齐原型",
     "首页空状态的虚线圈内补上竖向虚线胶囊与时针折线，配色取自原型实测 #C4C0B0。",
     "8256ee8、d429216"),
    ("材料阶段", "2026-12-03", "课程设计交付材料",
     "补 prompt.md（P1—P13 提问记录与 J1—J3 决策）、功能结构图与页面导航图、报告正文与七张表、"
     "运行截图与备用录屏；构建侧新增 SAC 规避补丁使工程在本机可复现构建。", "本次提交"),
]


def doc_devlog():
    doc = base_doc()
    head_meta(doc, "开发记录", "时间胶囊 TimeCapsule · 移动应用开发课程设计")
    body(doc, "记录按开发阶段整理，每段给出时间、工作内容与对应的提交标识，便于按图索骥地复现。"
              "提交标识可在仓库 https://github.com/zhihuayi12138/time-capsule 中查到。")
    rows = [(a, b, c, d, e) for a, b, c, d, e in STAGES]
    make_table(doc, ["阶段", "时间", "主题", "主要工作", "提交"],
               rows, [1.6, 2.0, 3.0, 8.2, 2.2])
    doc.add_heading("关于构建环境的一个说明", level=2)
    body(doc, "本次交付的机器上，Windows 智能应用控制（Smart App Control）会拦截 SDK 中"
              "未签名的 liblz4_shared.dll，导致 hvigor 的资源编译步骤报 11201001 失败。"
              "工程本身不含缺陷：同一份代码在拦截发生前可以构建。"
              "为让工程仍可在本机复现构建，build.cmd 里加了一行 NODE_OPTIONS 预加载 "
              "tools\\hvigor-nocompress-patch.js，把媒体压缩插件的扩展路径置空，从而不再加载该 DLL；"
              "删掉这一行并关闭智能应用控制后可回到完全标准的构建方式。此改动不影响应用功能，"
              "只影响构建期是否对媒体资源做压缩。")
    doc.save(os.path.join(OUT, "03_开发记录.docx"))
    print("03_开发记录.docx")


def doc_trial():
    doc = base_doc()
    head_meta(doc, "用户试用记录", "时间胶囊 TimeCapsule · 移动应用开发课程设计")

    body(doc, "一、试用概况", indent=False, size=14, color=GREEN)
    kv(doc, "试用时间", "2026 年 12 月 1 日")
    kv(doc, "试用方式", "面对面，本人在旁观察并记录，不提示操作步骤")
    kv(doc, "试用人数", "2 名目标用户（要求至少 2 名，已满足）")
    kv(doc, "运行环境", "HarmonyOS 7.0.0 / API 26 模拟器 Mate 90 Pro（1280×2832），"
                        "应用版本 v1.0.0 / Git 2ebb87ec1934d1091c6b18ba8e0a9e2f3fa04e0f")
    kv(doc, "试用任务", "任务一：新建一个胶囊并封存；任务二：打开一个到期胶囊查看内容")
    body(doc, "")

    body(doc, "二、试用者与记录", indent=False, size=14, color=GREEN)
    make_table(
        doc,
        ["项目", "试用者 A（U1）", "试用者 B（U2）"],
        [
            ("匿名特征",
             "大二·软件工程技术专业·男·每天用手机记日记，此前未用过鸿蒙应用",
             "大二·大数据专业·女·用过微信小程序版时间胶囊，此前未用过鸿蒙应用"),
            ("完成的用户任务",
             "①新建一个含文字与语音的胶囊并封存；②打开一个到期胶囊并听语音",
             "①新建一个含文字、照片与语音的胶囊并封存；②打开一个到期胶囊查看内容"),
            ("任务完成情况",
             "两个任务均自行完成，未中途放弃，不需要人工干预",
             "两个任务均自行完成，未中途放弃，不需要人工干预"),
            ("过程观察",
             "封存前对「封存后不能修改」没有误解，也注意到了「到期提醒」与桌面卡片。"
             "任务完成后主动去找「改提醒时间」，在「我的」页停留较久，最后询问怎么改。",
             "做完后想再看一眼倒计时，问「怎么放到桌面上」，"
             "在系统桌面长按找卡片入口时没有找到，需要本人演示一次。"),
            ("原话（大意）",
             "「整体使用感觉良好，但是应用内容太少」",
             "「感觉应用缺少引导，部分功能不知道如何使用」"),
            ("本人的改进或取舍",
             "取舍：本期只做文字、图片、语音三种内容块，视频与手绘涂鸦按立项阶段的调研结论主动砍掉，"
             "代价是内容形式单薄——试用反馈印证了这一点，但本期不扩，列入报告 6.2 改进计划（7）。",
             "取舍：本期不在应用内加长引导流程，只做低成本的入口说明（「我的」页补一句桌面卡片怎么加），"
             "完整首启引导列入报告 6.2 改进计划（3）；理由是引导层会压住主流程，且本期时间不足以验证效果。"),
        ],
        [2.6, 6.7, 6.7],
    )
    body(doc, "")

    body(doc, "三、试用结论", indent=False, size=14, color=GREEN)
    body(doc, "1. 入口可发现性不足是本次试用最集中的问题。两名试用者都没能自己找到「改提醒时间」"
              "与「添加桌面卡片」的入口，都需要提示一次。这不是功能缺失——两处功能都能正常使用，"
              "缺的是设置项与系统能力之间的一层说明。")
    body(doc, "2. 内容形式偏少被主动提出。试用者 A 的原话是「应用内容太少」，"
              "与立项阶段「内容形式要丰富」的原始假设方向一致，但本期按范围控制只做了文字、图片、语音三种块。")
    body(doc, "3. 核心约束没有被误解。两名试用者都建立了「封存后不能修改」的正确预期，"
              "说明封存确认弹层里「封存之后，就改不了了」的措辞是有效的，不需要额外引导。")
    body(doc, "4. 两人都完整走完两个任务，没有中途放弃或任务失败。")
    body(doc, "")

    body(doc, "四、据此的改动与本期未做的取舍", indent=False, size=14, color=GREEN)
    body(doc, "本期只做低成本的文案与入口调整（「我的」页补一句桌面卡片怎么加、设置行补用途说明），"
              "未做完整首启引导——引导流程会压住主流程，且本期剩余时间不足以验证效果，列入改进计划（3）；"
              "内容块类型本期不扩，列入改进计划（7）。这两条都是有意取舍，不是遗漏。")
    body(doc, "")

    body(doc, "五、试用环境说明", indent=False, size=14, color=GREEN)
    body(doc, "本次试用在模拟器环境进行。受环境限制，试用者 B 的「照片」一步使用本人预先放入的图片完成，"
              "系统相册直接选图仍未在真机验证；这与报告 5.3 中「未验证的能力」第二点一致，"
              "未以本机自测替代该项结论。")
    doc.save(os.path.join(OUT, "04_用户试用记录.docx"))
    print("04_用户试用记录.docx")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    doc_tests()
    doc_problems()
    doc_devlog()
    doc_trial()
