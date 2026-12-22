"""课程菜单只使用标准库。每次单独启动实验，保存代码后可立刻重试。"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROGRESS = ROOT / "progress.txt"
STAGES = ["一  观察一次通信", "二  编写有状态的智能体", "三  让智能体协作"]


def clean(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^```\w*\s*$", "", text, flags=re.M)
    return text.replace("`", "").replace("**", "").replace("## ", "").strip()


def read(n):
    raw = (ROOT / "lessons" / f"{n:02}.md").read_text(encoding="utf8")
    before, rest = raw.split("## 动手做\n")
    how, rest = rest.split("## 拆开看\n")
    notes, rest = rest.split("## 自测\n")
    quiz, solution = rest.split("<details>")
    answer = solution.split("</summary>")[1].split("</details>")[0]
    title, intro = before.split("\n", 1)
    return title.lstrip("# "), clean(intro), clean(how), clean(notes), clean(quiz), clean(answer)


def study(n):
    title, intro, how, notes, quiz, answer = read(n)
    print(f"\n{'─' * 56}\n{title}\n\n{intro}\n\n{how}")
    print("\n本机课程会自动执行上面的主实验，无需另开终端。")
    if input("先想好你的预测，按回车运行，输入 q 返回目录 > ").strip().lower() == "q":
        return False
    while True:
        cmd = [sys.executable, "-B", "-X", "utf8", str(ROOT / "lab.py"), str(n)]
        status = subprocess.run(cmd, cwd=ROOT).returncode
        if status == 0:
            break
        if n == 5 and status == 5:
            print("\n提示  用箱数乘以每箱瓶数。修改并保存", ROOT / "workshop.py")
        else:
            print("\n实验没有完成。请按上方提示检查，或查看 README.md 的排查说明。")
        if input("回车重试，输入 q 返回目录 > ").strip().lower() == "q":
            return False
    print(f"\n拆开看\n{notes}\n\n自测\n{quiz}")
    choice = input("选 A、B 或 C，直接回车先看解析 > ").strip().upper()
    print("\n参考答案", answer)
    if choice == answer[0]:
        print("答对了，已记录本课进度。")
        return True
    print("可以重做本课。答对后会记录进度。")
    return False


def main():
    done = set()
    if PROGRESS.exists():
        done = {int(s) for s in PROGRESS.read_text().split() if s.isdigit() and 1 <= int(s) <= 12}
    while True:
        print(f"\n从零学 A2A   /   Python 实验课                 已通过 {len(done)} / 12")
        for n in range(1, 13):
            if n in (1, 5, 9):
                print("\n" + STAGES[(n - 1) // 4])
            print("  " + ("[✓] " if n in done else "[ ] ") + read(n)[0])
        next_id = next((n for n in range(1, 13) if n not in done), 1)
        if len(done) == 12:
            print("\n全课通过！试试第 12 课的库存不足和资料缺失实验。")
        choice = input(f"\n输入课号 1～12，回车学习第 {next_id} 课，q 退出 > ").strip().lower()
        if choice == "q":
            break
        if not choice:
            n = next_id
        elif choice.isdigit() and choice.lstrip("0") in {str(k) for k in range(1, 13)}:
            n = int(choice)
        else:
            continue
        if study(n):
            done.add(n)
            PROGRESS.write_text(" ".join(map(str, sorted(done))), encoding="ascii")
        if input("\n回车返回目录，q 退出 > ").strip().lower() == "q":
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
