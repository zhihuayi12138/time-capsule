# -*- coding: utf-8 -*-
"""
生成课程设计报告所需的图1（功能结构图）与图2（页面导航图）。

设计令牌沿用应用与原型：
    GREEN  #2C5F55   GREEN_D #1F4039   GSOFT #E6F0EC
    INK    #1E2420   INK2    #454B47   MUTED #8C8A82
    LINE   #E8E2D6   CARD    #FFFFFF   WARM_BG #FDF6E8  WARM_LN #EAD9B4
用法：python make_figures.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

FONT_R = r'C:\Windows\Fonts\msyh.ttc'
FONT_B = r'C:\Windows\Fonts\msyhbd.ttc'

GREEN = (44, 95, 85)
GREEN_D = (31, 64, 57)
GSOFT = (230, 240, 236)
INK = (30, 36, 32)
INK2 = (69, 75, 71)
MUTED = (140, 138, 130)
LINE = (232, 226, 214)
CARD = (255, 255, 255)
WARM_BG = (253, 246, 232)
WARM_LN = (234, 217, 180)
WARM_INK = (168, 116, 42)
WHITE = (255, 255, 255)

SS = 2

_cache = {}


def F(size, bold=False):
    key = (size, bold)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, int(size * SS))
    return _cache[key]


def tw(d, text, size, bold=False):
    b = d.textbbox((0, 0), text, font=F(size, bold))
    return (b[2] - b[0]) / SS


def txt(d, x, y, text, size, color, bold=False, anchor='lt'):
    d.text((x * SS, y * SS), text, font=F(size, bold), fill=color, anchor=anchor)


def rrect(d, box, r, fill=None, outline=None, width=1):
    x0, y0, x1, y1 = [v * SS for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=r * SS, fill=fill,
                        outline=outline, width=max(1, int(width * SS)))


def line(d, pts, color, width=1.4, joint='curve'):
    d.line([(x * SS, y * SS) for x, y in pts], fill=color,
           width=max(1, int(width * SS)), joint=joint)


def arrow_head(d, x, y, direction, color, size=7.0):
    """在 (x,y) 处画一个指向 direction 的实心三角。"""
    s = size
    if direction == 'down':
        pts = [(x, y), (x - s / 2, y - s * 0.9), (x + s / 2, y - s * 0.9)]
    elif direction == 'right':
        pts = [(x, y), (x - s * 0.9, y - s / 2), (x - s * 0.9, y + s / 2)]
    elif direction == 'left':
        pts = [(x, y), (x + s * 0.9, y - s / 2), (x + s * 0.9, y + s / 2)]
    else:
        pts = [(x, y), (x - s / 2, y + s * 0.9), (x + s / 2, y + s * 0.9)]
    d.polygon([(px * SS, py * SS) for px, py in pts], fill=color)


def dot(d, x, y, r, color):
    d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=color)


# ---------------------------------------------------------------- 图1 功能结构图
def figure_function():
    W, H = 900, 432
    img = Image.new('RGB', (W * SS, H * SS), WHITE)
    d = ImageDraw.Draw(img)

    # 标题
    txt(d, W / 2, 18, '图1  时间胶囊 App 功能结构', 15, INK, True, anchor='mt')

    root = (330, 54, 570, 88)
    rrect(d, root, 9, fill=GREEN)
    txt(d, 450, 71, '时间胶囊 TimeCapsule', 13, WHITE, True, anchor='mm')

    groups = [
        ('F1 胶囊封存', ['新建 / 编辑内容', '选择开启时间', '封存前确认', '存为草稿']),
        ('F3 多形态内容', ['文字块', '图片块', '语音块（录音/播放）']),
        ('F4 胶囊架', ['待开启 / 已开启 / 草稿', '倒计时与进度', '到期置顶提示', '打开与删除']),
        ('F2 到期提醒', ['系统提醒排程', '前台补发通知', '提醒时间设置', '降级如实提示']),
        ('F5 备份与迁移', ['导出备份包', '从备份恢复', '容量统计']),
        ('桌面卡片（F2 延伸）', ['最近到期倒计时', '卡片直达详情']),
    ]

    n = len(groups)
    left, right = 26, W - 26
    gap = 12
    cw = (right - left - gap * (n - 1)) / n
    centers = [left + cw / 2 + i * (cw + gap) for i in range(n)]

    # 根到横向总线
    bus_y = 108
    line(d, [(450, 88), (450, bus_y)], GREEN, 1.4)
    line(d, [(centers[0], bus_y), (centers[-1], bus_y)], GREEN, 1.4)
    # 胶囊与根之间的说明
    txt(d, 458, 96, '底部 Tab 一级入口 + Navigation 二级页', 8.6, MUTED, anchor='lm')

    top_y = 132
    for i, (title, items) in enumerate(groups):
        cx = centers[i]
        line(d, [(cx, bus_y), (cx, top_y)], GREEN, 1.4)
        box = (cx - cw / 2, top_y, cx + cw / 2, top_y + 34)
        rrect(d, box, 7, fill=GSOFT, outline=GREEN, width=1.1)
        txt(d, cx, top_y + 17, title, 10.2, GREEN_D, True, anchor='mm')

        y = top_y + 44
        for it in items:
            h = 26
            rrect(d, (cx - cw / 2 + 4, y, cx + cw / 2 - 4, y + h), 6,
                  fill=CARD, outline=LINE, width=1.0)
            txt(d, cx, y + h / 2, it, 8.8, INK2, anchor='mm')
            y += h + 7

    # 底部分层说明
    foot_y = 318
    rrect(d, (26, foot_y, W - 26, foot_y + 92), 9, fill=WARM_BG, outline=WARM_LN, width=1.1)
    txt(d, 40, foot_y + 14, '数据与支撑（不对应独立页面）', 10, WARM_INK, True)
    support = [
        ('本地存储', 'RDB 两张表 + 沙箱媒体目录', 'CapsuleRepo / MediaRepo'),
        ('提醒能力', 'reminderAgent + 通知降级', 'ReminderService'),
        ('备份格式', 'zip（JSON + 媒体文件）', 'BackupService'),
        ('桌面卡片', 'FormExtensionAbility', 'CapsuleCardAbility'),
    ]
    for i, (name, desc, code) in enumerate(support):
        col = i % 2
        row = i // 2
        x = 40 + col * 420
        y = foot_y + 38 + row * 26
        txt(d, x, y, name, 9.4, WARM_INK, True)
        txt(d, x + 58, y, desc, 9.0, INK2)
        txt(d, x + 228, y, '·' + code, 8.6, MUTED)

    p = r'D:\time-capsule\deliver\figures\fig1_function.png'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.resize((W * 2, H * 2), Image.LANCZOS).save(p)
    print('fig1 ->', p, W * 2, H * 2)


# ---------------------------------------------------------------- 图2 页面导航图
def figure_navigation():
    W, H = 900, 600
    img = Image.new('RGB', (W * SS, H * SS), WHITE)
    d = ImageDraw.Draw(img)

    txt(d, W / 2, 16, '图2  时间胶囊 App 页面导航与状态流转', 15, INK, True, anchor='mt')

    def page(box, title, sub=None, tone='plain', r=8, fs=10.4):
        fill, outline, tcolor = CARD, LINE, INK
        if tone == 'main':
            fill, outline, tcolor = GREEN, GREEN, WHITE
        elif tone == 'soft':
            fill, outline, tcolor = GSOFT, GREEN, GREEN_D
        elif tone == 'warm':
            fill, outline, tcolor = WARM_BG, WARM_LN, WARM_INK
        elif tone == 'modal':
            fill, outline, tcolor = WHITE, MUTED, INK2
        rrect(d, box, r, fill=fill, outline=outline, width=1.2)
        x0, y0, x1, y1 = box
        cy = (y0 + y1) / 2
        if sub is None:
            txt(d, (x0 + x1) / 2, cy, title, fs, tcolor, True, anchor='mm')
        else:
            txt(d, (x0 + x1) / 2, cy - 8, title, fs, tcolor, True, anchor='mm')
            txt(d, (x0 + x1) / 2, cy + 8, sub, 8.4,
                tcolor if tone in ('main', 'soft', 'warm') else MUTED, anchor='mm')

    # 左侧：Tab 根
    page((30, 70, 168, 116), '应用启动', 'EntryAbility', 'main')
    page((30, 132, 168, 178), '底部 Tab 栏', 'Tabs + TabsController', 'soft')

    # 两个一级页
    page((206, 60, 344, 126), '首页 · 胶囊架', 'HomePage', 'soft')
    page((206, 300, 344, 366), '我的', 'MinePage', 'soft')

    line(d, [(168, 93), (206, 93)], GREEN, 1.3)
    arrow_head(d, 204, 93, 'right', GREEN)
    line(d, [(99, 116), (99, 154), (168, 154)], GREEN, 1.3)
    line(d, [(99, 154), (99, 333), (206, 333)], GREEN, 1.3)
    arrow_head(d, 204, 333, 'right', GREEN)

    # 首页的三种列表状态
    states = [
        ('待开启组', '倒计时 / 到期置顶', 140),
        ('已开启组', '正文、图片、语音', 190),
        ('草稿组', '继续编辑后封存', 240),
    ]
    for name, sub, y in states:
        page((206, y, 344, y + 42), name, sub, 'plain', fs=9.8)
        line(d, [(178, 93), (192, 93)], MUTED, 1.0)
    line(d, [(192, 93), (192, 261)], MUTED, 1.0)
    for _, _, y in states:
        line(d, [(192, y + 21), (206, y + 21)], MUTED, 1.0)
        arrow_head(d, 204, y + 21, 'right', MUTED)

    # 二级页（右侧列）
    page((400, 56, 560, 112), '约定时间', 'EditorPage（新建 / 编辑）', 'plain', fs=10.2)
    page((400, 136, 560, 186), '封存确认', '底部弹层（自绘遮罩）', 'modal', fs=10.2)
    page((400, 214, 560, 268), '胶囊详情 · 封存中', 'DetailPage（内容遮蔽）', 'plain', fs=10.2)
    page((400, 292, 560, 346), '胶囊详情 · 已开启', 'DetailPage（内容展开）', 'warm', fs=10.2)

    line(d, [(344, 93), (372, 93), (372, 84), (400, 84)], GREEN, 1.3)
    arrow_head(d, 398, 84, 'right', GREEN)
    txt(d, 352, 76, '＋ 与时间约定', 8.2, GREEN_D, anchor='lt')

    line(d, [(480, 112), (480, 136)], GREEN, 1.3)
    arrow_head(d, 480, 134, 'right' if False else 'down', GREEN)
    txt(d, 487, 118, '点「封存胶囊」', 8.2, MUTED, anchor='lt')

    # 封存确认 → 回到首页待开启组
    line(d, [(400, 161), (372, 161), (372, 120), (345, 120)], GREEN, 1.3)
    arrow_head(d, 347, 120, 'left', GREEN)
    txt(d, 372, 168, '确认封存 → 落库 + 排提醒', 8.2, MUTED, anchor='lt')

    # 首页卡片 → 详情
    line(d, [(344, 211), (376, 211), (376, 241), (400, 241)], GREEN, 1.3)
    arrow_head(d, 398, 241, 'right', GREEN)
    txt(d, 382, 219, '点卡片', 8.2, MUTED, anchor='lt')

    line(d, [(344, 260), (366, 260), (366, 319), (400, 319)], GREEN, 1.3)
    arrow_head(d, 398, 319, 'right', GREEN)
    txt(d, 372, 288, '点「打开胶囊」', 8.2, MUTED, anchor='lt')

    # 我的 → 三个设置页
    page((400, 396, 560, 440), '备份与导出', 'BackupPage', 'plain', fs=10.0)
    page((400, 456, 560, 500), '关于', 'AboutPage', 'plain', fs=10.0)
    page((400, 516, 560, 560), '提醒时间', '系统时间选择器', 'modal', fs=10.0)
    for y in (418, 478, 538):
        line(d, [(344, 333), (368, 333), (368, y), (400, y)], GREEN, 1.3)
        arrow_head(d, 398, y, 'right', GREEN)

    # 外部入口 → 详情
    page((612, 214, 792, 268), '到期通知', '系统通知 / 提醒弹窗', 'warm', fs=10.0)
    page((612, 292, 792, 346), '桌面服务卡片', '2×4 卡片点击直达', 'warm', fs=10.0)
    line(d, [(660, 268), (660, 292)], MUTED, 1.1)

    page((612, 60, 792, 130), '外部入口说明', '两处入口都只是「拉起应用并定位到详情」，不另建页面', 'plain', fs=9.0)
    line(d, [(560, 241), (588, 241), (588, 155), (700, 155)], GREEN, 1.3)
    line(d, [(700, 155), (700, 132)], GREEN, 1.3)
    arrow_head(d, 700, 132, 'up', GREEN)

    line(d, [(560, 319), (588, 319), (588, 240)], GREEN, 1.3)
    line(d, [(588, 240), (612, 240)], GREEN, 1.3)
    arrow_head(d, 610, 240, 'right', GREEN)
    line(d, [(588, 319), (612, 319)], GREEN, 1.3)
    arrow_head(d, 610, 319, 'right', GREEN)

    # 图例
    ly = 570
    rrect(d, (30, ly - 13, 660, ly + 12), 7, fill=(250, 248, 243), outline=LINE, width=1.0)
    txt(d, 42, ly, '图例：', 8.8, MUTED, True, anchor='lm')
    for i, (color, label) in enumerate([(GREEN, '一级入口'), (GSOFT, '页面'), (WARM_BG, '到期相关'), (WHITE, '弹层 / 选择器')]):
        x = 92 + i * 132
        rrect(d, (x, ly - 6, x + 14, ly + 6), 3, fill=color, outline=LINE, width=0.9)
        txt(d, x + 20, ly, label, 8.6, INK2, anchor='lm')

    p = r'D:\time-capsule\deliver\figures\fig2_navigation.png'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.resize((W * 2, H * 2), Image.LANCZOS).save(p)
    print('fig2 ->', p, W * 2, H * 2)


if __name__ == '__main__':
    figure_function()
    figure_navigation()
