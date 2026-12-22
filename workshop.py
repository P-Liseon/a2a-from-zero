"""你的练习本。每次修改后保存，再运行相应课号。建议一次只改一处。"""

# 第 1、2 课。分别改消息和名片，比较它们对回复的影响。
QUESTION = "7 + 5"
DISPLAY_NAME = "回声助手"


def reply(text):
    """第 3 课。直接返回一句话，试试把它改成带字数的回执。"""
    return f"收到「{text}」"


def bottles(boxes, per_box):
    """第 5 课。补全换算，目标是 8 箱得到 96 瓶，6 箱得到 72 瓶。"""
    return boxes  # 练习起点，故意只返回箱数。改成使用两个参数的算式。


def remaining(stock, boxes, per_box):
    """第 12 课挑战。保留此参考实现，或尝试独立重写并验证三组输入。"""
    needed = boxes * per_box
    if needed > stock:
        raise ValueError(f"库存不足，还差 {needed - stock} 瓶")
    return stock - needed
