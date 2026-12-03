# -*- coding: utf-8 -*-
"""图2 页面导航图（独立脚本，便于单图重绘）。

用法：python make_fig2.py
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
SKETCH = (196, 192, 176)

SS = 2
_cache = {}


def F(size, bold=False):
    key = (size, bold)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FONT_B if bold else FONT_R, int(size * SS))
    return _cache[key]


def txt(d, x, y, text, size, color, bold=False, anchor='lt'):
    d.text((x * SS, y * SS), text, font=F(size, bold), fill=color, anchor=anchor)


def rrect(d, box, r, fill=None, outline=None, width=1.0):
    x0, y0, x1, y1 = [v * SS for v in box]
    d.rounded_rectangle([x0, y0, x1, y1], radius=r * SS, fill=fill,
                        outline=outline, width=max(1, int(width * SS)))


def line(d, pts, color, width=1.3, dash=False):
    if dash:
        # 简单的等距虚线段，逐段插值；步长固定，不会死循环
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
            if L <= 0:
                continue
            n = max(1, int(L / 9))
            for k in range(n):
                t0 = k / n
                t1 = min(1.0, t0 + 0.6 / n)
                d.line([((x0 + (x1 - x0) * t0) * SS, (y0 + (y1 - y0) * t0) * SS),
                        ((x0 + (x1 - x0) * t1) * SS, (y0 + (y1 - y0) * t1) * SS)],
                       fill=color, width=max(1, int(width * SS)))
    else:
        d.line([(x * SS, y * SS) for x, y in pts], fill=color,
               width=max(1, int(width * SS)), joint='curve')


def arrow(d, x, y, direction, color, s=6.6):
    if direction == 'down':
        pts = [(x, y), (x - s * 0.5, y - s * 0.95), (x + s * 0.5, y - s * 0.95)]
    elif direction == 'up':
        pts = [(x, y), (x - s * 0.5, y + s * 0.95), (x + s * 0.5, y + s * 0.95)]
    elif direction == 'right':
        pts = [(x, y), (x - s * 0.95, y - s * 0.5), (x - s * 0.95, y + s * 0.5)]
    else:
        pts = [(x, y), (x + s * 0.95, y - s * 0.5), (x + s * 0.95, y + s * 0.5)]
    d.polygon([(px * SS, py * SS) for px, py in pts], fill=color)


def main():
    W, H = 1000, 690
    img = Image.new('RGB', (W * SS, H * SS), WHITE)
    d = ImageDraw.Draw(img)

    txt(d, W / 2, 16, '图2  时间胶囊 App 页面导航与状态流转', 15, INK, True, anchor='mt')

    def page(box, title, sub=None, tone='plain', fs=10.6, subfs=8.6):
        fill, outline, tcolor = CARD, LINE, INK
        if tone == 'main':
            fill, outline, tcolor = GREEN, GREEN, WHITE
        elif tone == 'soft':
            fill, outline, tcolor = GSOFT, GREEN, GREEN_D
        elif tone == 'warm':
            fill, outline, tcolor = WARM_BG, WARM_LN, WARM_INK
        elif tone == 'modal':
            fill, outline, tcolor = WHITE, SKETCH, INK2
        rrect(d, box, 8, fill=fill, outline=outline, width=1.2)
        x0, y0, x1, y1 = box
        cy = (y0 + y1) / 2
        if sub is None:
            txt(d, (x0 + x1) / 2, cy, title, fs, tcolor, True, anchor='mm')
        else:
            txt(d, (x0 + x1) / 2, cy - 8.5, title, fs, tcolor, True, anchor='mm')
            sub_color = MUTED
            if tone in ('main', 'soft', 'warm'):
                sub_color = tcolor
            txt(d, (x0 + x1) / 2, cy + 8.5, sub, subfs, sub_color, anchor='mm')

    # ---------- 顶部：入口 ----------
    page((380, 44, 620, 88), '应用启动', 'EntryAbility → loadContent(pages/Index)', 'main', fs=11.0, subfs=8.2)
    page((300, 108, 700, 146), '底部 Tab 栏', 'Tabs + TabContent + TabsController（两个一级入口）', 'soft', fs=11.0, subfs=8.4)
    line(d, [(500, 88), (500, 108)], GREEN, 1.4)
    arrow(d, 500, 106, 'down', GREEN)

    # ---------- 一级页 ----------
    page((200, 186, 400, 240), '首页 · 胶囊架', 'HomePage', 'soft', fs=11.0)
    page((500, 186, 700, 240), '我的', 'MinePage', 'soft', fs=11.0)
    line(d, [(300, 146), (300, 186)], GREEN, 1.4)
    arrow(d, 300, 184, 'down', GREEN)
    line(d, [(600, 146), (600, 186)], GREEN, 1.4)
    arrow(d, 600, 184, 'down', GREEN)

    # 首页三组标签（虚线容器）
    rrect(d, (190, 258, 410, 432), 10, outline=SKETCH, width=1.1)
    txt(d, 200, 266, '首页三组标签（CapsuleTab）', 8.4, MUTED)
    states = [
        ('待开启组', '倒计时 + 进度条，到期置顶为暖色卡', 288),
        ('已开启组', '正文 / 图片 / 语音，可删除', 340),
        ('草稿组', '点开回到「约定时间」继续写', 392),
    ]
    for name, sub, y in states:
        page((204, y, 396, y + 38), name, sub, 'plain', fs=9.8, subfs=7.8)
    line(d, [(300, 240), (300, 288)], GREEN, 1.4)
    arrow(d, 300, 286, 'down', GREEN)

    # 我的三组设置
    rrect(d, (490, 258, 710, 432), 10, outline=SKETCH, width=1.1)
    txt(d, 500, 266, '我的（三组设置行）', 8.4, MUTED)
    settings = [
        ('备份与导出', 'BackupPage · 导出 / 恢复 / 容量', 288),
        ('关于', 'AboutPage · 版本与本地存储说明', 340),
        ('提醒时间', '系统时间选择器，写入 preferences', 392),
    ]
    for name, sub, y in settings:
        page((504, y, 696, y + 38), name, sub, 'plain', fs=9.8, subfs=7.8)
    line(d, [(600, 240), (600, 288)], GREEN, 1.4)
    arrow(d, 600, 286, 'down', GREEN)

    # ---------- 二级页 ----------
    page((30, 486, 190, 540), '约定时间', 'EditorPage', 'plain', fs=10.2)
    page((30, 562, 190, 612), '封存确认', '底部弹层（自绘遮罩）', 'modal', fs=10.2, subfs=7.6)
    page((200, 486, 400, 540), '胶囊详情 · 封存中', 'DetailPage（内容遮蔽）', 'plain', fs=10.2, subfs=8.0)
    page((200, 562, 400, 612), '胶囊详情 · 已开启', 'DetailPage（内容展开）', 'warm', fs=10.2, subfs=8.0)
    page((820, 486, 980, 540), '到期通知', '系统通知 / 提醒弹窗', 'warm', fs=10.2, subfs=8.0)
    page((820, 562, 980, 612), '桌面服务卡片', '2×4 卡片点击直达', 'warm', fs=10.2, subfs=8.0)

    # 首页 → 约定时间（＋ 与时间约定）
    line(d, [(200, 214), (120, 214), (120, 486)], GREEN, 1.4)
    arrow(d, 120, 484, 'down', GREEN)
    txt(d, 114, 196, '点「＋ 与时间约定」', 8.2, GREEN_D, anchor='rt')

    # 约定时间 → 封存确认
    line(d, [(110, 540), (110, 562)], GREEN, 1.4)
    arrow(d, 110, 560, 'down', GREEN)
    txt(d, 118, 543, '点「封存胶囊」', 8.2, MUTED)

    # 封存确认 → 回到首页待开启组（虚线回边）
    line(d, [(30, 587), (14, 587), (14, 307), (190, 307)], GREEN, 1.3, dash=True)
    arrow(d, 188, 307, 'right', GREEN)

    # 待开启组 → 详情·封存中
    line(d, [(300, 430), (300, 486)], GREEN, 1.4)
    arrow(d, 300, 484, 'down', GREEN)
    txt(d, 308, 452, '点卡片', 8.2, MUTED)

    # 已开启组 → 详情·已开启（汇入底部水平线）
    line(d, [(396, 359), (452, 359), (452, 587)], GREEN, 1.4)
    txt(d, 458, 366, '点卡片', 8.2, MUTED)

    # 外部入口 → 详情·已开启
    line(d, [(820, 513), (700, 513), (700, 587)], GREEN, 1.3)
    line(d, [(820, 587), (700, 587)], GREEN, 1.3)
    line(d, [(700, 587), (402, 587)], GREEN, 1.3)
    arrow(d, 404, 587, 'left', GREEN)
    txt(d, 620, 492, '两处入口都落到同一条详情', 8.2, MUTED)

    # ---------- 底部说明 ----------
    rrect(d, (30, 626, 700, 676), 8, fill=WARM_BG, outline=WARM_LN, width=1.1)
    txt(d, 42, 634, '状态规则：', 9.0, WARM_INK, True)
    notes = [
        'pending：内容遮蔽，只剩倒计时与进度；',
        'opened：内容展开，第一次打开时写 openedAt；',
        'draft：只存在于草稿组，可继续编辑后封存。',
    ]
    txt(d, 104, 634, notes[0], 8.6, INK2)
    txt(d, 104, 648, notes[1] + notes[2], 8.6, INK2)
    txt(d, 104, 662, '到期判定：openAt ≤ 当前时间且 status = pending 时，列表置顶为暖色卡并显示「打开胶囊」。', 8.6, INK2)

    # 图例
    ly = 660
    rrect(d, (716, ly - 22, 984, ly + 20), 7, fill=(250, 248, 243), outline=LINE, width=1.0)
    txt(d, 726, ly - 14, '图例', 8.4, MUTED, True)
    items = [(GREEN, '一级入口'), (GSOFT, '页面'), (WARM_BG, '到期相关'), (WHITE, '弹层 / 选择器')]
    for i, (color, label) in enumerate(items):
        col = i % 2
        row = i // 2
        x = 726 + col * 126
        y = ly - 2 + row * 14
        rrect(d, (x, y - 4, x + 10, y + 4), 2.5, fill=color, outline=LINE, width=0.8)
        txt(d, x + 15, y, label, 8.0, INK2, anchor='lm')

    p = r'D:\time-capsule\deliver\figures\fig2_navigation.png'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.resize((W * 2, H * 2), Image.LANCZOS).save(p)
    print('fig2 ->', p, W * 2, H * 2)


if __name__ == '__main__':
    main()
