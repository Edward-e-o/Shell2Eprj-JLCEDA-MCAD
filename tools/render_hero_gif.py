"""Generate clean 4-frame hero GIF (interference -> zero) for README."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SHOWCASE = ROOT / "tests" / "cases" / "case05_smart_knee_brace" / "case05_knee_brace_showcase.png"
STUDIO = ROOT / "docs" / "screenshots" / "ui_after_deai.png"
OUT_GIF = ROOT / "docs" / "screenshots" / "interference_to_zero.gif"

W, H = 960, 560
TOP_H = 68
BOT_H = 54
BODY_H = H - TOP_H - BOT_H

BG = (248, 250, 252)
WHITE = (255, 255, 255)
INK = (31, 41, 55)
MUTED = (75, 85, 99)
BLUE = (29, 78, 216)
RED = (185, 28, 28)
GREEN = (21, 128, 61)
BORDER = (226, 232, 240)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_box(img: Image.Image, box_w: int, box_h: int) -> Image.Image:
    return ImageOps.contain(img.convert("RGB"), (box_w, box_h), Image.Resampling.LANCZOS)


def make_frame(
    step_tag: str,
    title: str,
    accent: tuple[int, int, int],
    body_img: Image.Image,
    footer: str,
    durations_ms: int,
) -> tuple[Image.Image, int]:
    canvas = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(canvas)

    # Flat header bar (white surface + 4px left accent bar + bottom hairline)
    draw.rectangle([0, 0, W, TOP_H], fill=WHITE)
    draw.rectangle([0, 0, 6, TOP_H], fill=accent)
    draw.line([(0, TOP_H - 1), (W, TOP_H - 1)], fill=BORDER, width=1)

    f_tag = load_font(15, bold=True)
    f_title = load_font(22, bold=True)
    f_foot = load_font(16, bold=False)

    # Tag pill
    tb = draw.textbbox((0, 0), step_tag, font=f_tag)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    px, py = 20, (TOP_H - (th + 10)) // 2
    draw.rectangle([px, py, px + tw + 18, py + th + 10], fill=accent)
    draw.text((px + 9, py + 4), step_tag, fill=WHITE, font=f_tag)

    # Title
    draw.text((px + tw + 32, (TOP_H - 26) // 2), title, fill=INK, font=f_title)

    # Centered body image with clean 1px border
    pad = 16
    fitted = fit_box(body_img, W - pad * 2, BODY_H - pad * 2)
    bx = (W - fitted.width) // 2
    by = TOP_H + (BODY_H - fitted.height) // 2
    draw.rectangle([bx - 1, by - 1, bx + fitted.width, by + fitted.height], outline=BORDER, width=1)
    canvas.paste(fitted, (bx, by))

    # Footer bar
    fy0 = H - BOT_H
    draw.rectangle([0, fy0, W, H], fill=WHITE)
    draw.line([(0, fy0), (W, fy0)], fill=BORDER, width=1)
    fb = draw.textbbox((0, 0), footer, font=f_foot)
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    draw.text(((W - fw) // 2, fy0 + (BOT_H - fh) // 2 - 1), footer, fill=MUTED, font=f_foot)

    return canvas.quantize(colors=128, method=Image.Quantize.MEDIANCUT), durations_ms


def main() -> None:
    showcase = Image.open(SHOWCASE).convert("RGB")
    studio = Image.open(STUDIO).convert("RGB")
    sw, sh = showcase.size

    # Crop real left (before collision) and right (after healing 0.000 mm3) panels from Case 05 showcase
    left_panel = showcase.crop((0, 0, sw // 2, sh))
    right_panel = showcase.crop((sw // 2, 0, sw, sh))

    frames_spec = [
        (
            "1/4 门禁红线",
            "无壳单文件出厂门禁：缺 3D 模型覆盖率 < 95% 强制阻断",
            RED,
            studio,
            "仅需丢入 .eprj3/.epro2，自动审计漏导/无模型器件并拒绝误报零干涉",
            2200,
        ),
        (
            "2/4 撞壳检出",
            "真实 63 器件智能护膝 V11：抓出 3 处撞壳（30.508 mm³）",
            RED,
            left_panel,
            "检出 U22 天线外伸 +7.28 mm、U19 拨动开关与 USBC3 侧壁碰撞",
            2600,
        ),
        (
            "3/4 干涉归零",
            "自动扩舱开窗 + 沉板自愈：63 器件全量复验 0.000 mm³",
            GREEN,
            right_panel,
            "1046 条原铜线零改动、原生 DRC 零回归错误，同步输出打印与原生双壳",
            2600,
        ),
        (
            "4/4 开箱闭环",
            "前后 3D 实测总览 · CLI / 中文工作台 / 嘉立创 .eext / MCP 门禁",
            BLUE,
            showcase,
            "支持 12 家全球大模型协同调用，也可脱离 AI 作为 CI 门禁独立运行",
            2200,
        ),
    ]

    imgs, durs = [], []
    for args in frames_spec:
        im, d = make_frame(*args)
        imgs.append(im)
        durs.append(d)

    OUT_GIF.parent.mkdir(parents=True, exist_ok=True)
    imgs[0].save(
        OUT_GIF,
        save_all=True,
        append_images=imgs[1:],
        duration=durs,
        loop=0,
        optimize=True,
    )
    size_kb = OUT_GIF.stat().st_size / 1024.0
    print(f"HERO_GIF_OK path={OUT_GIF} frames={len(imgs)} size_kb={size_kb:.1f}")


if __name__ == "__main__":
    main()
