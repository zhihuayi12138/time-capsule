# -*- coding: utf-8 -*-
"""按 03_本科课程设计报告模板.docx 填表：只填内容，不改表格结构与样式。

所有定位按段落文本匹配（模板段落索引会随删页漂移，不能用硬编号）。
"""
import os
import copy
import docx
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

SRC = r'C:\Users\13090\Downloads\03_本科课程设计报告模板.docx'
OUT_DIR = r'D:\time-capsule\deliver\02_课程设计报告'
OUT = os.path.join(OUT_DIR, '时间胶囊-移动应用开发课程设计报告.docx')
FIG = r'D:\time-capsule\deliver\figures'
SHOT = r'D:\time-capsule\deliver\shots'

VER = 'v1.0.0 / Git 提交 2ebb87ec1934d1091c6b18ba8e0a9e2f3fa04e0f'
FIGW = 7.2      # 手机截图宽度 cm

STYLE = {s.name: s.style_id for s in docx.Document(SRC).styles}

d = docx.Document(SRC)


def drop(el):
    el.getparent().remove(el)


def set_runs(p, text):
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        drop(r._element)


def set_caption(p, text):
    """题注含 SEQ 域，只改最后一 run 的名称，保留域。"""
    if len(p.runs) >= 2 and p.runs[0].text.strip() in ('图', '表'):
        p.runs[-1].text = ' ' + text
    else:
        set_runs(p, text)


def set_cell(cell, text):
    for p in cell.paragraphs[1:]:
        drop(p._p)
    set_runs(cell.paragraphs[0], text)


def new_para_after(el, style_name, text=''):
    np = OxmlElement('w:p')
    pPr = OxmlElement('w:pPr')
    ps = OxmlElement('w:pStyle')
    ps.set(qn('w:val'), STYLE[style_name])
    pPr.append(ps)
    np.append(pPr)
    if text:
        r = OxmlElement('w:r')
        t = OxmlElement('w:t')
        t.set(qn('xml:space'), 'preserve')
        t.text = text
        r.append(t)
        np.append(r)
    el.addnext(np)
    return np


def add_body_before(paras, prefix, lines):
    anchor = None
    for p in paras:
        if p.text.strip().startswith(prefix):
            anchor = p
            break
    if anchor is None:
        return
    for text in lines:
        new_p = OxmlElement('w:p')
        anchor._p.addprevious(new_p)
        para = Paragraph(new_p, anchor._parent)
        para.style = STYLE['Form Text']
        pf = para.paragraph_format
        pf.line_spacing = 1.5
        pf.first_line_indent = Pt(24)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        para.add_run(text)


def add_body_after(p, lines):
    el = p._p if hasattr(p, '_p') else p
    for ln in lines:
        el = new_para_after(el, 'Form Text', ln)
    return el


def add_code_after(p, lines):
    el = p._p if hasattr(p, '_p') else p
    for ln in lines:
        el = new_para_after(el, 'Code', ln)
    return el


def find(pred, paras, start=0):
    for i in range(start, len(paras)):
        if pred(paras[i]):
            return i
    raise KeyError('paragraph not found')


def pick(paras, prefix, nth=0):
    hits = [p for p in paras if p.text.startswith(prefix)]
    if len(hits) <= nth:
        raise KeyError('%s #%d (found %d)' % (prefix, nth, len(hits)))
    return hits[nth]


def table_after_caption(prefix):
    tgt = None
    for p in d.paragraphs:
        if p.text.startswith(prefix):
            tgt = p
            break
    if tgt is None:
        raise KeyError('caption not found: ' + prefix)
    el = tgt._p.getnext()
    while el is not None:
        if el.tag == qn('w:tbl'):
            for tb in d.tables:
                if tb._element is el:
                    return tb
        el = el.getnext()
    raise KeyError('table after ' + prefix)


# ============ 1. 删除「模板使用与排版说明」整页（标题→本人声明）+ 该页排版要求表 ============
paras = d.paragraphs
i_start = find(lambda p: p.text.strip() == '模板使用与排版说明', paras)
i_end = find(lambda p: p.text.strip() == '本人声明', paras)
for el in (p._p for p in paras[i_start:i_end]):
    drop(el)
for tb in list(d.tables):
    if len(tb.rows) == 7 and '格式要求' in tb.rows[0].cells[1].text:
        drop(tb._element)

# ============ 2. 删除所有 Instruction 提示段 ============
for p in list(d.paragraphs):
    if p.style.name == 'Instruction':
        drop(p._p)

paras = d.paragraphs

# ============ 3. 封面 ============
set_runs(pick(paras, '【填写实际应用名称】'), '时间胶囊 TimeCapsule')
set_runs(pick(paras, '学校名称：'), '学校名称：\t深圳职业技术大学')
set_runs(pick(paras, '班级：'), '班级：\t25软件本1班')
set_runs(pick(paras, '学号：'), '学号：\t250410079')
set_runs(pick(paras, '姓名：'), '姓名：\t张恒毅')
set_runs(pick(paras, '完成日期：'), '完成日期：\t2026年12月3日')

# ============ 4. 本人声明 ============
set_runs(pick(paras, '工程最终版本标识：'), '工程最终版本标识：' + VER)
# 签名由本人手写，这里只落日期，保证重新生成时与签好的版本一致
set_runs(pick(paras, '本人签名：'), '本人签名：________________    日期：2026年12月3日')

# ============ 5. 第1章 ============
set_runs(pick(paras, '项目定位：'),
    '项目定位：时间胶囊是一款鸿蒙原生（HarmonyOS / ArkTS / Stage 模型）应用，主界面叫「胶囊架」。'
    '用户把一段话、几张照片或一段录音封进一个胶囊，指定一个未来的开启时间；到期之前，胶囊内容在界面上完全不可见，'
    '到点后才能打开。一句话定位是「把话锁进时间里」。它不追求记录效率，要解决的是「延迟」带来的心理价值：'
    '写的时候知道对方（往往是未来的自己）看不到，因此更像一封真正的信。'
    '目标用户是高中生与大学生，典型场景是升学、毕业、换城市、一段关系开始或结束时给未来的自己留话。')

set_runs(pick(paras, '调研依据与结论：'),
    '调研依据与结论：立项阶段完成 11 份问卷与 5 次半结构访谈。最初假设是「内容形式要足够丰富」，'
    '准备把图片、语音、视频、手写涂鸦全做进去。调研否定了这个假设：受访者提到最多的不是「可以放什么」，'
    '而是「放进去之后还能不能改」和「到那天会不会忘了」。有位受访者说「如果能随时打开看，那就没意思了；'
    '但我又怕到时候真忘了」。据此把重心从内容形态移到两件事：封存必须不可逆，到期必须能被提醒，'
    '并确立了不做社交、不做社区、不做排行榜的清单。')

set_runs(pick(paras, '与立项相比的调整及原因：'),
    '与立项相比的调整及原因：立项书列了四个状态（草稿、已封存、待开启、已开启），实现时收敛为三个（待开启、已开启、草稿），'
    '因为「已封存」与「待开启」在用户视角是同一件事，并列会让首页出现语义重叠的标签。'
    '另外立项书的页面结构图把「待开启」指向「详情·已开启」，按定义该状态内容应被遮蔽，应指向「详情·封存中」，'
    '实现时按后者处理。第三处调整在提醒上：立项书假设系统日历提醒可用，实机验证发现模拟器排程失败，'
    '因此补了「打开应用比对时间」的兜底路径，并在界面上如实告知提醒是否真的排上。')

t1 = [
    ('R1', '11 位受访者中有 9 人提到「怕自己提前打开」，需要一种封住就改不了的约束',
     'F1 胶囊封存：封存确认后内容不可编辑、不可提前打开',
     '封存后进入「详情·封存中」，只显示锁形占位与倒计时，正文不参与渲染；重启应用后仍是遮蔽态'),
    ('R2', '5 次访谈中有 4 人明确担心「到那天忘了」，需要到期被提醒',
     'F2 到期提醒：系统日历提醒 + 冷启动比对时间兜底 + 桌面卡片倒计时',
     '到期卡片变暖色「今天到期 · 可以打开了」，点击后状态转为已开启；提醒未排上时「我的」页出现暖色警示行'),
    ('R3', '受访者希望把照片和语音一起留下，单一文字不足以承载当时的场景',
     'F3 多形态内容：文字、图片、语音三种内容块可任意组合',
     '一个胶囊内可同时存在文字块、图片块与语音块；图片正常渲染；语音可录可放，多段时长互不串台'),
]
tb1 = table_after_caption('表1 ')
for r, row in enumerate(t1, start=1):
    for c, val in enumerate(row):
        set_cell(tb1.cell(r, c), val)

# ============ 6. 第2章 ============
p_fig1 = pick(paras, '【在此插入功能结构图】')
set_runs(p_fig1, '')
p_fig1.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig1.add_run().add_picture(os.path.join(FIG, 'fig1_function.png'), width=Cm(15.6))
add_body_after(pick(paras, '图1 功能结构图'), [
    '图 1 按功能域给出模块划分。六列功能中 F1 胶囊封存、F2 到期提醒、F3 多形态内容为核心功能，'
    'F4 胶囊架为重要功能，F5 备份与迁移为扩展功能，桌面服务卡片作为 F2 的延伸单独列出。'
    '最下方「数据与支撑」一行不是页面，而是被多个功能共用的能力：本地存储、提醒能力、备份格式与卡片进程。',
])

p_fig2 = pick(paras, '【在此插入页面导航图】')
set_runs(p_fig2, '')
p_fig2.alignment = WD_ALIGN_PARAGRAPH.CENTER
p_fig2.add_run().add_picture(os.path.join(FIG, 'fig2_navigation.png'), width=Cm(15.4))
add_body_after(pick(paras, '图2 页面导航图'), [
    '图 2 给出页面与跳转关系。一级入口是底部 Tab 的两个页面（胶囊架、我的）；二级页通过 Navigation 压栈打开，'
    '返回时上一级状态保留。封存确认与录音弹层不是独立页面，而是覆盖在当前页上的自绘遮罩层——原因是二级页'
    '已被压进 Navigation 栈，用系统 bindSheet 会被栈顶页面盖住，这一点在开发中实际踩到过。',
])

t2 = [
    ('首页·胶囊架（HomePage）', '按三组标签展示胶囊、显示倒计时与到期态、统计条数并生成副标题',
     '读 capsule 表的 title / status / openAt；按 tab 过滤并排序',
     '接收 Index 传入的胶囊数组；点击卡片回调 openCapsule，底部按钮回调 startNew'),
    ('约定时间（EditorPage）', '编辑标题、开启时间与内容块；添加文字/图片/语音；取消时按是否有内容决定存草稿或丢弃',
     '读入 draft（Capsule）的副本；页面内用 @State 维护 blocks 与 openAt，编辑期间不直接落库',
     '通过 onRequestSeal / onSaveDraft / onCancel 三个回调把结果交回 Index，由 Index 统一持久化'),
    ('数据层（CapsuleRepo / MediaRepo / BackupService）', '胶囊与内容块增删改查、媒体文件入沙箱、备份 zip 的导出与恢复',
     '写 capsule 与 block 两张表；写 filesDir/media 下的媒体文件；备份包内为 capsules.json + media',
     '被 Index 调用；BackupService 调用 CapsuleRepo.saveAll 与 MediaRepo.importUri'),
]
tb2 = table_after_caption('表2 ')
for r, row in enumerate(t2, start=1):
    for c, val in enumerate(row):
        set_cell(tb2.cell(r, c), val)

# ============ 7. 第3章 3.1 ============
set_runs(pick(paras, '代表性核心功能及用户任务：'),
    '代表性核心功能及用户任务：以「封一个带文字与语音的胶囊，并在到期后打开」为主流程。'
    '输入是标题、一个未来的开启时间、一到多个内容块；可观察结果是：封存后首页出现带倒计时的卡片，'
    '详情页内容处于遮蔽状态；把开启时间改到过去并重启后，卡片变为暖色到期态，点击能读到正文并播放语音。')

p = pick(paras, '源码位置及必要片段：')
set_runs(p, '源码位置及必要片段：状态迁移集中在 entry/src/main/ets/pages/Index.ets 的 confirmSeal()（第 262 行）'
    '与 bootstrap()（第 143 行）。封存时必须先落库再排提醒，顺序不能反，否则可能出现提醒排好、数据却没存住：')
add_code_after(p, [
    '// entry/src/main/ets/pages/Index.ets  confirmSeal()',
    'await this.persistOne(c);                                                  // 先落库',
    'const rid = this.notifyEnabled ? await ReminderService.schedule(c) : undefined;',
    'if (rid !== undefined) { c.reminderId = rid; await this.persistOne(c); }     // 再排提醒',
    '',
    '// entry/src/main/ets/pages/Index.ets  bootstrap()  冷启动兜底判定到期',
    'const due = list.filter(c => c.status === CapsuleStatus.Pending',
    '                            && !c.notified && TimeUtil.isDue(c.openAt));',
    'for (const c of due) { c.notified = true; await ReminderService.notifyNow(c); await this.persistOne(c); }',
])

set_runs(pick(paras, '执行过程与测试结果：'),
    '执行过程与测试结果：输入标题「写给三年后的自己」、开启时间设在 30 天后、加入一个文字块与一段 15 秒语音，'
    '点「封存胶囊」→ 弹层二次确认 → 落库（capsule 表 status=pending，block 表两条，语音块记录 voice_*.m4a 与 duration=15）'
    '→ 返回胶囊架，「待开启」角标为 1，卡片显示「距离开启还有 30 天」。用 sqlite 把 openAt 改到过去并重启，'
    '首页卡片转暖色到期态，点开详情显示「已等待 0 天 · 刚刚开启」、正文与内嵌语音条，状态转为 opened。'
    '内容遮蔽不是权限控制，而是界面层不可达：DetailPage.ets 在 status 为 Pending 时只渲染锁形占位与倒计时，'
    '不遍历 blocks，因此正文与媒体路径不会进入界面树。对应测试记录 T01、T06、T10。')

# ============ 8. 3.2 ============
set_runs(pick(paras, '技术选择与需求：'),
    '技术选择与需求：三项关键技术。一是 ArkData 的 relationalStore 做结构化持久化，对应 R1 与 R4，'
    '选它是因为胶囊与内容块是一对多关系、需要按状态与时间过滤排序，键值型存储做不了这种查询；'
    '二是 media 的 AVRecorder / AVPlayer 做录音与回放，对应 R3，选它是因为需要控制输出格式与写入位置'
    '（写入沙箱文件而不是系统相册）；三是 reminderAgent 加系统通知做到期提醒，对应 R2。'
    '界面层采用底部 Tabs 加 Navigation 栈的结构，理由见 J1。')

set_runs(pick(paras, '相关实现：'),
    '相关实现：核心状态迁移代码见 3.1。媒体文件统一经 entry/src/main/ets/data/MediaRepo.ets 的 importUri()（第 39 行）'
    '复制进 filesDir/media，显示时经 toDisplayUri()（第 75 行）补上 file:// 前缀——ArkUI 的 Image 组件对裸沙箱路径'
    '不报错但不出图，这是实测结论。备份由 entry/src/main/ets/data/BackupService.ets 的 exportAll()（第 31 行）与 '
    'importFrom()（第 107 行）实现：前者把胶囊序列化为 capsules.json 连同被引用的媒体压成 zip，后者解压后整库替换。')

set_runs(pick(paras, '方案比较与验证结果：'),
    '方案比较与验证结果：（1）存储：A 用 RDB 建两张表，B 用 preferences 存一段 JSON。选 A，理由是胶囊会增长到几十条、'
    '内容块与胶囊一对多，B 每次全量读写且无法按时间排序。验证：两条胶囊五个内容块读写正确（T04、T05）。'
    '（2）提醒：A 只依赖 reminderAgent，B 只在前台轮询，C 双通道。选 C，理由见 J3。验证：模拟器上 reminderAgent '
    '排程失败，兜底路径仍能把到期胶囊标为可打开（T08）。（3）备份：A 直接拷数据库文件，B 导出 zip。选 B，理由是'
    '数据库文件跨版本结构可能变化，JSON 带 formatVersion 便于迁移。验证：导出 zip 结构为 capsules.json 加 media 目录，恢复后胶囊、内容块与语音文件均还原（T05）；导出方向在 API 26 模拟器上复验，产物 4631 字节且包含语音文件。')

# ============ 9. 3.3 问题 P1 / P2 ============
P1 = [
    '现象与复现步骤：在约定时间页点「+ 语音」，界面没有任何变化，既没有录音计时也无法停止；多次点击后 hilog 里'
    '没有任何 AVRecorder 相关记录，media 目录下不生成文件。复现：新建胶囊 → 不加文字块 → 点「+ 语音」。',

    '定位依据与原因：两个缺陷叠加。其一，EditorPage 的「+ 语音」每次点击都用 blk_${Date.now()} 现算新 id 传给'
    'toggleRecord()，停止分支要按这个 id 去 blocks 里 findIndex，第二次点击的 id 与第一次不同，找不到目标块，'
    '音频被写进不存在的块，界面看不出变化。其二，AudioService.start() 没有异常处理：先 fs.openSync 拿 fd 再调'
    'prepare()，若 prepare 抛错，fd 不会关闭、recorder 也没赋值，随后 stop() 直接返回 { path: "", duration: 0 }，'
    '整个过程又被 catch 静默吞掉。定位依据是 hilog 中完全没有录音日志、media 目录没有生成文件。',

    '修改的文件及方法：entry/src/main/ets/pages/EditorPage.ets——「+ 语音」改为打开录音弹层 openRecorder("")（第 197 行），'
    '录音期间复用同一个 recSheetEditId，确认时由 confirmRecording()（第 272 行）写块，取消时由 closeRecorder()'
    '（第 210 行）删除未确认文件；entry/src/main/ets/data/AudioService.ets——start()（第 39 行）加 try/catch，'
    '失败时释放 recorder、fs.closeSync 关闭 fd、删掉半成品文件并写 lastError 与 hilog；'
    'stop()（第 101 行）末尾用 fs.statSync 检查文件大小，为 0 时按失败处理。',

    '修复结果与回归测试编号：点「+ 语音」弹出录音框，圆钮开始／停止，计时正常，确认后出现语音块并显示本段时长；'
    '连录三段，前两段时长不受第三段影响；点「取消」后 media 目录为空。回归测试 T02、T03、T11 通过。',
]
P2 = [
    '现象与复现步骤：进入「我的」页点「提醒时间」，没有任何反应，文案固定显示「当天 09:00」。'
    '复现：「我的」→ 提醒分组 → 点「提醒时间」行。',

    '定位依据与原因：该行的点击回调是空函数 () => {}，文案是写死的字符串；ReminderService.schedule() 直接取'
    'capsule.openAt 的时分作为提醒时刻，describe() 也同样写死。也就是说这一项只有界面、没有数据与逻辑，'
    '属于功能异常而非显示问题。',

    '修改的文件及方法：entry/src/main/ets/pages/MinePage.ets——提醒时间行改为内联 Row（不用 @Builder，避免值传递'
    '不重绘），新增 @Prop remindHour / remindMinute 与 remindLabel()；entry/src/main/ets/pages/Index.ets——新增'
    'pickRemindTime() 与 applyRemindTime(hh, mm)（第 412 行），用 showTimePickerDialog 取值，写 preferences 后'
    '撤销所有旧 reminderId 再 syncAll 重排；entry/src/main/ets/data/ReminderService.ets——新增 remindHour / '
    'remindMinute 与 fireAt(openAt)（第 47 行），把「开启那天的某个时刻」与 openAt 取较晚者，schedule() 与 '
    'describe() 都改走它。',

    '修复结果与回归测试编号：改成 10:00 后该行显示「当天 10:00」，冷启动后仍保留；把某条胶囊的 openAt 设在当天'
    '且已过 10:00 时，fireAt 退回 openAt 而不会排到过去。回归测试 T09、T12 通过。',
]
for k, txt in enumerate(P1):
    set_runs(pick(paras, ['现象与复现步骤：', '定位依据与原因：', '修改的文件及方法：', '修复结果与回归测试编号：'][k], 0), txt)
for k, txt in enumerate(P2):
    set_runs(pick(paras, ['现象与复现步骤：', '定位依据与原因：', '修改的文件及方法：', '修复结果与回归测试编号：'][k], 1), txt)

# ============ 10. 3.4 ============
t3 = [
    ('需求与页面架构、14 帧高保真原型、图1 与图2 示意图',
     'Python 3 与 Pillow（自绘原型与结构图）；立项书 DOCX 作为输入',
     '本人：确定页面清单与两条关键路径；核对配色、字号与立项书原稿一致；逐帧目视验收',
     '14 帧均为 537×1163，与立项书原稿同尺寸；取色与原稿一致'),
    ('ArkTS 业务代码（27 个 .ets，共 4889 行）与模拟器验收',
     'DevEco Studio 26.0.0.821、hvigor 6.26.4、hdc；AI 编码助手按需求生成与修改代码',
     '本人：提出缺陷现象、判断修复是否真正解决、决定取舍（如封存中的胶囊不给删除入口）；用 sqlite 与 hilog 复核落库结果',
     '12 项测试记录全部通过；2 名目标用户试用均完整走完两个任务（见 5.3）；另有 3 项能力与验证路径受模拟器环境限制未完成（见 5.3）'),
]
tb3 = table_after_caption('表3 ')
for r, row in enumerate(t3, start=1):
    for c, val in enumerate(row):
        set_cell(tb3.cell(r, c), val)

set_runs(pick(paras, '代表性决策摘要：'),
    '代表性决策摘要：三项主要决策见附录 B。J1 导航结构选底部 Tabs 加 Navigation 栈，理由是二级页需要把编辑结果回传、'
    '一级页要保留各自的滚动与分组位置；J2 把状态由四态收敛为三态并把内容遮蔽做成详情页的状态差异，理由是四态'
    '语义重叠；J3 采用双通道提醒，理由是模拟器上 reminderAgent 实测失败，单通道会让「到时间」静默失效。'
    '三项均在模拟器上用 T04、T09、T08 验证，结论与根目录 prompt.md 的记录一致。')

# ============ 11. 第4章 界面截图 ============
shots = [
    ('首页·胶囊架', 'home_mixed.jpeg',
     '页面职责与操作条件：一级页，应用启动后的默认页。按三个分组（待开启／已开启／草稿）展示胶囊并按时间排序，'
     '同时用副标题概括当前状态。进入条件为应用启动或从二级页返回；三个分组可点击切换。',
     '运行结果及相关测试编号：封存一条 30 天后开启的胶囊后，「待开启」角标为 1，副标题为「还有 1 个约定在时间里'
     '等着」，卡片显示标题、「距离开启还有 30 天」与细进度条（T01、T04）。'),
    ('约定时间（编辑器）', 'editor_text_audio.jpeg',
     '页面职责与操作条件：二级页，录入标题、选择开启时间、添加内容块。从胶囊架底部按钮或草稿卡片进入。',
     '运行结果及相关测试编号：标题输入后右上「封存」与底部「封存胶囊」由灰变绿；加入文字块后可输入正文，'
     '加入语音块后显示本段时长与「重录／删除」（T02、T03）。'),
    ('胶囊详情·封存中', 'detail_sealed.jpeg',
     '页面职责与操作条件：到期前唯一能看到的详情形态，只显示状态与倒计时，不渲染内容。从胶囊架点击一条未到期的胶囊进入。',
     '运行结果及相关测试编号：顶部暖色胶囊标「已封存 · 还剩 30 天」，锁形虚线卡写「内容已封存／到期之前，谁都没有'
     '办法提前打开」，下方大字显示剩余天数与进度条，再下面是内含内容块数量、开启时间与提醒时间（T06、T09）。'),
    ('胶囊详情·已开启', 'detail_opened.jpeg',
     '页面职责与操作条件：到期后的详情形态，渲染全部内容块。从到期卡片点「打开胶囊」，或自然到期后进入。',
     '运行结果及相关测试编号：状态标变为「已等待 0 天 · 刚刚开启」，正文完整显示，语音块以内嵌条呈现并可点击播放，'
     '底部显示封存时间，右上角出现「删除」（T10）。'),
    ('异常状态：提醒未能排上', 'exception_reminder_toast.jpeg',
     '页面职责与操作条件：系统提醒排程失败时，在封存结果与「我的」页如实告知，而不是假装成功。'
     '通知未授权或系统拒绝排程时封存任意胶囊即出现。',
     '运行结果及相关测试编号：封存成功后底部浮层提示「已经封存，但系统提醒没排上，打开应用时会标成到期」；'
     '「我的」页提醒分组同时出现暖色警示行（T07、T08）。'),
]

head_slots = [p for p in d.paragraphs if p.text.strip() == '【填写页面或状态名称】']
fig_slots = [p for p in d.paragraphs if p.text.strip() == '【在此插入最终版本实际运行截图】']
cap_slots = [p for p in d.paragraphs if p.text.startswith('图') and '【填写页面或状态名称】' in p.text]
duty_slots = [p for p in d.paragraphs if p.text.startswith('页面职责与操作条件：')]
res_slots = [p for p in d.paragraphs if p.text.startswith('运行结果及相关测试编号：')]
assert len(head_slots) == 4 and len(fig_slots) == 4 and len(cap_slots) == 4, (len(head_slots), len(fig_slots), len(cap_slots))

for k in range(4):
    title, fname, duty, result = shots[k]
    set_runs(head_slots[k], title)
    fs = fig_slots[k]
    set_runs(fs, '')
    fs.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fs.add_run().add_picture(os.path.join(SHOT, fname), width=Cm(FIGW))
    set_caption(cap_slots[k], title)
    set_runs(duty_slots[k], duty)
    set_runs(res_slots[k], result)

# 追加第 5 个截图块（图7 异常态）
title, fname, duty, result = shots[4]
anchor = res_slots[3]._p
h2el = new_para_after(anchor, 'Heading 2', title)
# 4.5 需要和其他 4.x 一样参与自动编号：拷一份 4.1 的 numPr
srcp = head_slots[0]._p.pPr
if srcp is not None and srcp.numPr is not None:
    _h2p = Paragraph(h2el, res_slots[3]._parent)._p
    if _h2p.pPr is None:
        _h2p.get_or_add_pPr()
    if _h2p.pPr.numPr is not None:
        _h2p.pPr.remove(_h2p.pPr.numPr)
    _h2p.pPr.append(copy.deepcopy(srcp.numPr))
figel = new_para_after(h2el, 'Figure Slot')
capel = new_para_after(figel, 'Caption', '图7 ' + title)
dutyel = new_para_after(capel, 'Form Text', duty)
new_para_after(dutyel, 'Form Text', result)

fp = Paragraph(figel, res_slots[3]._parent)
set_runs(fp, '')
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run().add_picture(os.path.join(SHOT, fname), width=Cm(FIGW))

# ============ 12. 第5章 ============
paras = d.paragraphs
set_runs(pick(paras, '测试环境与工程版本：'),
    '测试环境与工程版本：开发环境 DevEco Studio 26.0.0.821（build DS-261.23567.138.36.2600821），hvigor 6.26.4，'
    'HarmonyOS SDK API 26（platformVersion 26.0.0.105，Release）。运行环境为模拟器实例 Mate 90 Pro，'
    '系统 HarmonyOS 7.0.0（API 26），1280×2832，density 560，x86_64，4GB 内存。'
    '工程版本：compatibleSdkVersion 与 targetSdkVersion 均为 26.0.0，versionName 1.0.0，'
    '最终版本标识 ' + VER + '。全部测试均以 hdc install 安装未签名 HAP（833631 字节）后在模拟器执行，'
    '数据核对使用 sqlite3 读取沙箱内的 timecapsule.db。')

t4 = [
    ('T01', '新建 → 输入标题 → 加文字块 → 输入正文 → 点「封存胶囊」→ 弹层确认',
     '胶囊架出现该胶囊，待开启角标为 1', '一致。capsule 表新增 status=pending；卡片显示「距离开启还有 30 天」', '通过'),
    ('T02', '编辑器点「+ 语音」→ 圆钮开始录音 → 再点停止 → 用这一段',
     '出现语音块并显示本段时长', '一致。录 15 秒，块显示 0:15，沙箱生成 voice_*.m4a', '通过'),
    ('T03', '连续录三段语音后查看列表', '三段各自显示自己的时长',
     '一致。0:18 / 0:04 / 0:06，第三段录制中前两段时长不变', '通过'),
    ('T04', '新建两条胶囊后查看胶囊架', '按待开启分组、按开启时间升序排列',
     '一致。两条均显示，较近的一条在前，角标为 2', '通过'),
    ('T05', '模拟器相册为空，改由构造含 PNG 的备份包 → 从备份恢复',
     '图片块能正常渲染', '一致。恢复后媒体重新导入为 img_*.png 并以 file:// 前缀显示', '通过'),
    ('T06', '把 openAt 改到 1 小时后，进入详情', '仍为遮蔽态，不显示正文',
     '一致。只显示锁形占位与剩余天数，正文不渲染', '通过'),
    ('T07', '关闭系统通知授权后封存一条胶囊', '界面如实提示提醒未排上',
     '一致。浮层提示「已经封存，但系统提醒没排上…」；「我的」页出现暖色警示行', '通过'),
    ('T08', '不依赖系统提醒，冷启动应用且存在已到期未读胶囊', '自动标记为可打开',
     '一致。启动后卡片转暖色到期态，状态由 pending 转 opened，不重复推送（notified 置 1）。'
     '同一轮还验证了深链：以 aa start -U "timecapsule://detail/cap_…" 冷启动、'
     '以 --ps capsuleId cap_… 热启动，均直接落到该胶囊详情页', '通过'),
    ('T09', '提醒时间改为 10:00 后强制结束应用再启动', '设置保留，提醒时刻按 10:00 计算',
     '一致。该行显示「当天 10:00」，冷启动后仍保留', '通过'),
    ('T10', '同一胶囊的 openAt 分别设为未来与过去，比对详情形态', '未来为遮蔽、过去为展开，两者互斥',
     '一致。同一 id 在两种时间下分别呈现封存中与已开启', '通过'),
    ('T11', '修复录音缺陷后重做 T02、T03', '录音可开始／停止，多段不串台',
     '一致。弹层录音正常，三段时长各自独立，取消后无残留文件', '通过'),
    ('T12', '修复提醒时间缺陷后重做 T09，并检查未改时间的另一条胶囊', '新时间生效，未改的仍为默认 09:00',
     '一致。改后为 10:00，另一条仍 09:00；详情页「提醒」行同步显示「到期当天 10:00 提醒」'
     '（修复前恒为 09:00）', '通过'),
]
tb4 = table_after_caption('表4 ')
for r, row in enumerate(t4, start=1):
    for c, val in enumerate(row):
        set_cell(tb4.cell(r, c), val)

t5 = [
    ('大二·软件工程技术专业·男·每天用手机记日记，此前未用过鸿蒙应用',
     '①新建一个含文字与语音的胶囊并封存；②打开一个到期胶囊并听语音',
     '两个任务均自行完成，未中途放弃。封存前对「封存后不能修改」没有误解，也注意到了「到期提醒」与桌面卡片。'
     '任务完成后主动去找「改提醒时间」，在「我的」页停留较久，最后询问怎么改。'
     '原话（大意）：「整体使用感觉良好，但是应用内容太少」。',
     '取舍：本期只做文字、图片、语音三种内容块，视频与手绘涂鸦按立项阶段的调研结论主动砍掉，代价是内容形式单薄——'
     '试用反馈印证了这一点，但本期不扩，列入 6.2 改进计划（7）。'),
    ('大二·大数据专业·女·用过微信小程序版时间胶囊，此前未用过鸿蒙应用',
     '①新建一个含文字、照片与语音的胶囊并封存；②打开一个到期胶囊查看内容',
     '两个任务均自行完成，未中途放弃。做完后想再看一眼倒计时，问「怎么放到桌面上」，'
     '在系统桌面长按找卡片入口时没有找到，需要本人演示一次。'
     '原话（大意）：「感觉应用缺少引导，部分功能不知道如何使用」。',
     '取舍：本期不在应用内加长引导流程，只做低成本的入口说明（「我的」页补一句桌面卡片怎么加），'
     '完整首启引导列入 6.2 改进计划（3）；理由是引导层会压住主流程，且本期时间不足以验证效果。'),
]
tb5 = table_after_caption('表5 ')
for r, row in enumerate(t5, start=1):
    for c, val in enumerate(row):
        set_cell(tb5.cell(r, c), val)

TRIAL_PARAS = [
    '试用概况：2026 年 12 月 1 日、面对面进行，2 名目标用户（大二软件工程技术专业男生、大二大数据专业女生），'
    '此前均未用过鸿蒙应用，其中一人用过微信小程序版时间胶囊。两人分别在本人电脑的模拟器上独立完成两个任务，'
    '均未中途放弃，也不需要人工干预才能走完主流程。',
    '主要发现：一是入口可发现性不足——两人都没有自己找到「改提醒时间」与「添加桌面卡片」的入口，都要提示一次；'
    '这说明功能本身可用，缺的是设置项与系统能力之间的一层说明，不是功能缺失。'
    '二是内容形式偏少被主动提出，试用者 A 的原话是「整体使用感觉良好，但是应用内容太少」，'
    '与立项阶段「内容形式要丰富」的原始假设方向一致，但本期按范围控制只做了文字、图片、语音三种块。'
    '三是核心约束没有被误解：两名试用者都建立了「封存后不能修改」的正确预期，'
    '说明封存确认弹层里「封存之后，就改不了了」的措辞是有效的。',
    '据此的改动与取舍：本期只做低成本的文案与入口调整（「我的」页补一句桌面卡片怎么加、设置行补用途说明），'
    '未做完整首启引导——引导流程会压住主流程，且本期剩余时间不足以验证效果，列入 6.2 改进计划（3）；'
    '内容块类型本期不扩，列入 6.2 改进计划（7）。这两条都是有意取舍，不是遗漏。',
    '说明：本次试用在模拟器环境进行，受环境限制，试用者 B 的「照片」一步使用本人预先放入的图片完成，'
    '系统相册直接选图仍未在真机验证（见下条未验证项第二点）。',
]
add_body_before(paras, '仍未通过的测试与影响范围：', TRIAL_PARAS)

set_runs(pick(paras, '仍未通过的测试与影响范围：'),
    '未通过的测试与影响范围：三项受运行环境限制未完成。第一，系统日历提醒在模拟器上无法排程（hilog 可见 '
    'VerifyCloudCapability failed、notification not allowed，且未签名 HAP 无证书），因此「到点自动弹通知」未验证，'
    '影响提醒的即时性——用户若长时间不打开应用，只能靠桌面卡片看到倒计时。第二，模拟器相册为空且 shell 无写入权限，'
    '「从系统相册选图」未在真机验证，图片链路改用备份恢复方式验证（T05）。第三，本机 API 26 模拟器的系统文件选择器'
    '读不到 Docs 目录（「最近」与「我的手机」均为空白），「从备份恢复」的整链路是在 API 23 模拟器上完成的，'
    '本机只复验了导出方向与「选错文件时的兜底提示」。三项都不影响封存、查看、备份等主流程，'
    '其中前两项已在界面层做了降级与如实提示。')

# ============ 13. 第6章 ============
set_runs(pick(paras, '完成工作与主要收获：'),
    '完成工作与主要收获：本项目从一份立项书开始，最终交付一个可安装运行的应用：27 个 ArkTS 源文件共 4889 行，'
    '覆盖胶囊封存、多形态内容、到期提醒与兜底、胶囊架、备份导出与恢复、桌面服务卡片六块功能，'
    '并通过全部 12 条测试记录。收获有三点。一是理解了 ArkUI 的刷新模型：只有 @Prop / @Link / 独立子组件'
    '会随父状态重建，@Builder 的参数是值传递，普通成员变量改了不会重绘——这在统计栏、Tab 图标、提醒时间行上'
    '连续踩了三次。二是学会用证据定位问题而不是猜：录音「点了没反应」最终靠 hilog 里一条 AVRecorder 日志都没有、'
    '以及 sqlite 里 reminderId 列为空这两条外部证据才定到根因。三是认识到「如实降级」也是产品设计的一部分。')

set_runs(pick(paras, '已知局限及用户影响：'),
    '已知局限及用户影响：四条。其一，「封存后不可提前打开」目前只在界面层不可达，数据库与沙箱文件仍可被系统工具读取，'
    '对普通用户没有影响，但严格意义上不是加密；要真正不可读需引入 AES 与 HUKS 密钥派生，本次未做。'
    '其二，系统提醒依赖系统能力与签名，模拟器上不可用、真机送达未验证，影响提醒的即时性。'
    '其三，图片与语音只存在本机，没有云备份，设备丢失即丢失——这正是做导出功能的原因，但导出仍需手动操作。'
    '其四，引导层薄弱：没有首启引导，桌面卡片的添加入口也不在应用内说明，'
    '试用中两名试用者都没能自己找到「改提醒时间」与「加桌面卡片」的入口。')

set_runs(pick(paras, '按优先级排列的改进计划：'),
    '按优先级排列的改进计划：（1）高：真机签名后重新验证 reminderAgent 与相册选图，补全 T07、T08、T05 的结论；'
    '（2）高：给胶囊内容加一层本地加密（AES-GCM 加 HUKS 派生密钥），把「真的打不开」从界面层推进到数据层；'
    '（3）中：补首启引导，并在「提醒时间」这类设置行上补一句用途说明，解决试用中「找不到入口」的问题；'
    '（4）中：加入自动定时备份（每周一次写入沙箱并提示导出），降低设备丢失风险；'
    '（5）中：胶囊架支持按标签或年份二次筛选；'
    '（6）低：支持 4×4 与 2×2 卡片的差异化布局，目前只做了 2×4；'
    '（7）低：扩充内容块类型（视频、手绘），本期按调研结论主动未做，试用反馈已印证这一取舍的代价。')

# ============ 14. 参考文献 ============
set_runs(pick(paras, '[1]'),
    '[1] 华为开发者联盟. HarmonyOS 应用开发指南（ArkTS / ArkUI）[EB/OL]. '
    'https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/ , 2026-11-16. '
    '使用位置：第 2 章页面导航、第 3 章界面实现与 Navigation 用法。')
p_ref2 = pick(paras, '[2]')
set_runs(p_ref2,
    '[2] 华为开发者联盟. ArkData 关系型数据库（relationalStore）开发指导 [EB/OL]. '
    'https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/data-persistence-by-rdb-store , 2026-11-16. '
    '使用位置：3.1 与 3.2 的两表设计与持久化实现。')
el = p_ref2._p
for txt in [
    '[3] 华为开发者联盟. 代理提醒（reminderAgentManager）开发指导 [EB/OL]. '
    'https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/reminderagentmanager , 2026-11-16. '
    '使用位置：F2 到期提醒与 J3 的双通道判定。',
    '[4] 华为开发者联盟. 音视频录制（AVRecorder）与播放（AVPlayer）开发指导 [EB/OL]. '
    'https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/media , 2026-11-16. '
    '使用位置：F3 语音块的录制、回放与 3.3 问题 P1。',
    '[5] 华为开发者联盟. 服务卡片（Form Kit）开发指导 [EB/OL]. '
    'https://developer.huawei.com/consumer/cn/doc/harmonyos-guides/formkit , 2026-11-16. '
    '使用位置：桌面服务卡片与主应用的数据联动。',
    '[6] 时间胶囊项目组. 时间胶囊——鸿蒙应用项目立项与产品设计书 [Z]. 2026-10. 内部文档。'
    '使用位置：第 1 章的需求来源、第 2 章的页面清单与第 4 章的原型依据。',
]:
    el = new_para_after(el, 'Reference', txt)

# ============ 15. 附录 ============
t6 = [
    ('R1', 'F1 胶囊封存 ／ 胶囊架、约定时间、封存确认弹层、详情·封存中',
     'Index.confirmSeal()（第 262 行）、CapsuleRepo.save()（第 161 行）、DetailPage 遮蔽分支', 'T01、T06、T10'),
    ('R2', 'F2 到期提醒 ／ 我的·提醒分组、到期卡片、桌面卡片',
     'ReminderService.schedule()（第 59 行）、fireAt()（第 47 行）、Index.bootstrap()（第 143 行）、CardData.compose()（第 36 行）',
     'T07、T08、T09、T12'),
    ('R3', 'F3 多形态内容 ／ 约定时间、详情·已开启',
     'EditorPage.openRecorder()（第 197 行）、confirmRecording()（第 272 行）、MediaRepo.importUri()（第 39 行）、AudioService.start()（第 39 行）',
     'T02、T03、T05、T11'),
]
tb6 = table_after_caption('表6 ')
for r, row in enumerate(t6, start=1):
    for c, val in enumerate(row):
        set_cell(tb6.cell(r, c), val)

t7 = [
    ('J1', '导航结构用底部 Tabs 加 Navigation 栈，替代单页布尔状态切换：一级入口常驻、二级页压栈并回传编辑结果',
     'Index.ets 的 build() 与 destination()、tabsCtl；T01、T04', 'prompt.md中J1'),
    ('J2', '胶囊状态由四态收敛为三态（待开启／已开启／草稿），并把内容遮蔽做成详情页的状态差异',
     'model/Capsule.ets、HomePage.filterByTab()（第 29 行）、DetailPage 两个分支；T06、T10', 'prompt.md中J2'),
    ('J3', '提醒走双通道：reminderAgent 尽力排程加冷启动比对时间兜底，失败时界面如实提示',
     'ReminderService.schedule()（第 59 行）、Index.bootstrap()（第 143 行）、MinePage 警示行；T07、T08', 'prompt.md中J3'),
]
tb7 = table_after_caption('表7 ')
for r, row in enumerate(t7, start=1):
    for c, val in enumerate(row):
        set_cell(tb7.cell(r, c), val)

os.makedirs(OUT_DIR, exist_ok=True)
d.save(OUT)

# ============ 自检 ============
d2 = docx.Document(OUT)
body = 0
for p in d2.paragraphs:
    if p.style.name == 'Form Text':
        body += len(p.text.strip())
print('saved:', OUT)
print('paragraphs:', len(d2.paragraphs), 'tables:', len(d2.tables), 'inline images:', len(d2.inline_shapes))
print('Form Text body chars:', body)
for i, tb in enumerate(d2.tables):
    print('  table%d %dx%d  head=%s' % (i, len(tb.rows), len(tb.columns),
                                        '|'.join(c.text[:8] for c in tb.rows[0].cells)))
print('remaining placeholders:')
for p in d2.paragraphs:
    if '【' in p.text:
        print('   !', p.text[:50])
