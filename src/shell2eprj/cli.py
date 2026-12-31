"""shell2eprj 命令行入口。

子命令：
    audit-3d         3D 审计（本地静态 + 客户端证据分级）
    import-shell     把外壳 STEP 的 PCB 约束写回 .epcb2
    build-enclosure  双档外壳（嘉立创原生 + 工业增强）并闭环复验
    resolve-conflict ECO 冲突消解（改壳 / 挪件）
    gate-check       无壳一键出厂门禁（单工程文件，自动补默认壳并出三件套报告）
    export-step      带四重自检的 3D STEP 安全导出（防漏件/防高危接口缺失/防撞壳隔离拦截）
    pareto           v4.0 WP11/WP14 四方案与 NSGA-II 混合变量机电热 Pareto 协同求解
    co-design        v4.0 WP13/WP16 整机指标正向生成 .eprj3 骨架（含导热过孔 VIA/铜皮 POUR）+ 3D FEM + 4 方案外壳
    sim-fem          v4.0 WP15 纯开源边界贴合 3D Hex8 有限元热-力联合求解 + ParaView .vtu 导出
    calibrate        v3.0 WP13 单点实测热标定（标定误差 <=10% 门禁）
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .workflow import (
    DEFAULT_EXE,
    audit_3d_project,
    build_dual_enclosure,
    export_step_with_self_check,
    gate_check_project,
    import_shell_to_eprj3,
    resolve_eco_conflict,
    write_report_pair,
)


def _pretty(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)


def default_gate_out_dir(project: Path) -> Path:
    """gate-check 未指定 --out-dir 时，默认落在工程同级的 <工程名>_gate_out。"""
    project = Path(project)
    return project.parent / f"{project.stem}_gate_out"


def _emit(report: dict, out_report: Path | None) -> int:
    if out_report is not None:
        out_report = Path(out_report)
        if out_report.suffix.lower() != ".json":
            out_report = out_report.with_suffix(".json")
        paths = write_report_pair(report, out_report)
        report = dict(report)
        report["reports_written"] = paths
    print(_pretty(report))
    print(f"\n【结论】{report.get('summary', '见上方 JSON')}", file=sys.stderr)
    return 0


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--out-report", type=Path, default=None,
                        help="同时写出 .json 与 .md 双报告（给 .json 路径即可）")
    parser.add_argument("--exe", type=Path, default=DEFAULT_EXE,
                        help=f"lceda-pro 可执行文件路径（默认 {DEFAULT_EXE}）")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shell2eprj",
        description="嘉立创 EDA 3D 工程审计 / 外壳约束回写 / 双档外壳生成 / ECO 冲突消解",
    )
    subs = parser.add_subparsers(dest="command", required=True)

    audit = subs.add_parser("audit-3d", help="审计板 3D 工程（导出 STEP、跑 DRC、查干涉）")
    audit.add_argument("--eprj3", type=Path, required=True, help=".eprj3 工程文件")
    audit.add_argument("--shell-step", type=Path, default=None, help="已有外壳 STEP（可选）")
    audit.add_argument("--board-step", type=Path, default=None, help="已有整板 STEP（可选，省一次导出）")
    audit.add_argument("--work-dir", type=Path, default=None, help="中间文件目录")
    audit.add_argument("--no-drc", action="store_true", help="跳过客户端原生 DRC")
    audit.add_argument("--height-override", type=Path, default=None,
                       help="缺失 3D 模型器件高度补充表 JSON（可选）")
    _add_common(audit)

    imp = subs.add_parser("import-shell", help="把外壳 STEP 的板框与高度约束写回 .epcb2")
    imp.add_argument("--shell-step", type=Path, required=True, help="外壳 STEP 文件")
    imp.add_argument("--eprj3", type=Path, required=True, help=".eprj3 工程文件")
    imp.add_argument("--wall-clearance", "--wall-clearance-mm", dest="wall_clearance", type=float, default=0.3, help="外壳壁到板边余量（mm）")
    imp.add_argument("--no-drc", action="store_true", help="不跑客户端原生 DRC")
    _add_common(imp)

    build = subs.add_parser("build-enclosure", help="生成嘉立创原生 + 工业增强双档外壳")
    build.add_argument("--eprj3", type=Path, required=True, help=".eprj3 工程文件")
    build.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    build.add_argument("--no-auto-notch", action="store_true", help="关闭沉板接口自动挖槽")
    build.add_argument("--no-snap-fit", action="store_true", help="工业档关闭卡扣")
    build.add_argument("--no-hex-vents", action="store_true", help="工业档关闭六角散热孔")
    build.add_argument("--wall-thickness", "--wall-thickness-mm", dest="wall_thickness", type=float, default=2.0, help="壁厚（mm）")
    build.add_argument("--bottom-clearance", type=float, default=3.0, help="板底净空（mm）")
    build.add_argument("--board-step", type=Path, default=None, help="复用已有整板 STEP（极速模式，跳过重复导出）")
    build.add_argument("--skip-client-export", action="store_true", help="跳过嘉立创客户端重复导出，直接生成双档外壳并复验")
    build.add_argument("--no-auto-fit", action="store_true", help="关闭外伸器件 XY/Z 自动包络扩展")
    build.add_argument("--height-override", type=Path, default=None,
                       help="缺失 3D 模型器件高度补充表 JSON（可选）")
    _add_common(build)

    eco = subs.add_parser("resolve-conflict", help="外壳压缩后器件撞壳的 ECO 消解")
    eco.add_argument("--eprj3", type=Path, required=True, help=".eprj3 工程文件")
    eco.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    eco.add_argument("--target-max-top-mm", type=float, required=True,
                     help="压缩后允许的板面以上最大净高（mm，如 6.0）")
    eco.add_argument("--strategy", choices=("modify-shell", "move-component"),
                     default="modify-shell", help="消解策略：改壳开窗 / 挪器件")
    eco.add_argument("--shell-step", type=Path, default=None,
                     help="外部阶梯外壳 STEP（可选；提供时按该外壳判定碰撞）")
    _add_common(eco)

    gate = subs.add_parser("gate-check", help="无壳一键出厂门禁（单工程文件，自动补默认壳并出三件套报告）")
    gate.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True,
                      help=".eprj3 或 .epro2 工程文件（--project 同义）")
    gate.add_argument("--out-dir", type=Path, default=None,
                      help="门禁报告与默认外壳输出目录（留空则放在工程同级的 <工程名>_gate_out）")
    gate.add_argument("--shell-step", type=Path, default=None,
                      help="已有外壳 STEP（可选；留空即无壳模式，自动生成保守默认外壳）")
    gate.add_argument("--min-coverage", "--min-coverage-ratio", dest="min_coverage",
                      type=float, default=0.95, help="3D 覆盖率红线，0-1（默认 0.95）")
    gate.add_argument("--height-overrides", "--height-override", dest="height_overrides",
                      type=Path, default=None, help="缺失 3D 模型器件高度补充表 JSON（可选）")
    gate.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    exp = subs.add_parser(
        "export-step",
        help="带四重自检的 3D STEP 安全导出（核对 STEP 健全性、覆盖率红线、高危接口零漏导与 0 干涉）",
    )
    exp.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True,
                     help=".eprj3 或 .epro2 工程文件（--project 同义）")
    exp.add_argument("--out", "--out-step", dest="out_step", type=Path, default=None,
                     help="放行后的目标 STEP 路径（留空则输出到 <out-dir>/<工程名>.step）")
    exp.add_argument("--out-dir", type=Path, default=None,
                     help="输出与导出自检凭证目录（留空则落在工程同级的 <工程名>_export_out）")
    exp.add_argument("--shell-step", type=Path, default=None, help="已有外部外壳 STEP（可选，附加查撞壳）")
    exp.add_argument("--board-step", type=Path, default=None,
                     help="已有手工导出的整板 STEP（可选，跳过重导直接原地补做导出自检）")
    exp.add_argument("--min-coverage", "--min-coverage-ratio", dest="min_coverage",
                     type=float, default=0.95, help="3D 模型覆盖率红线，0-1（默认 0.95）")
    exp.add_argument("--no-strict-critical", action="store_true",
                     help="关闭高危结构/接口件（USB/SW/J/CARD/ANT 等）零漏导专项拦截")
    exp.add_argument("--allow-incomplete", action="store_true",
                     help="显式强制放行残缺 STEP（仍会产出告警凭证，默认拦截并隔离为 .INCOMPLETE_DO_NOT_USE.step）")
    exp.add_argument("--height-overrides", "--height-override", dest="height_overrides",
                     type=Path, default=None, help="缺失 3D 模型器件高度补充表 JSON（可选）")
    exp.add_argument("--no-drc", action="store_true", help="跳过客户端原生 DRC")
    exp.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    conv = subs.add_parser("convert-epro2", help="把旧版 .epro2 工程无损转换为本地 .eprj3 文件夹")
    conv.add_argument("--epro2", type=Path, required=True, help=".epro2 归档文件")
    conv.add_argument("--out-dir", type=Path, required=True, help="输出文件夹")
    conv.add_argument("--pcb-name", default=None, help="多板工程时指定目标 PCB 名（如 PCB1_11）")
    conv.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    ui = subs.add_parser("ui", help="启动中文可视化插件工作台窗口（兼作嘉立创 .eext 插件本地后端）")
    ui.add_argument("--host", default="127.0.0.1", help="监听地址（默认 127.0.0.1）")
    ui.add_argument("--port", type=int, default=18765, help="监听端口（默认 18765）")
    ui.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")
    ui.add_argument("--no-open", action="store_true", help="不自动打开浏览器")

    card = subs.add_parser("preorder-card", help="从已有体检/导出/复验 JSON 生成红/黄/绿下单前体检卡 PNG+JSON")
    card.add_argument("--input", type=Path, required=True, help="输入报告 JSON 路径")
    card.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    card.add_argument("--project-name", default="", help="工程名称（默认自动提取）")

    ap = subs.add_parser(
        "autopilot",
        help="v1.0 一键总闭环：盘缓存体检 → 缺模三级推断 → 自动开窗贴形圆角双壳 → 原生写入 + 3MF + 紧固件BOM + 剖面3D HTML + <2KB国模回执",
    )
    ap.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True, help=".eprj3 工程路径")
    ap.add_argument("--out-dir", type=Path, default=None, help="输出目录（默认工程旁 shell2eprj_autopilot_<process>）")
    ap.add_argument("--process", choices=("fdm", "sla", "cnc"), default="fdm", help="制造工艺公差预设（真实作用于几何：fdm/sla/cnc）")
    ap.add_argument("--board-step", type=Path, default=None, help="已有整板 STEP（命中磁盘缓存秒级执行）")
    ap.add_argument(
        "--full",
        "--full-colored-step",
        dest="full_colored_step",
        action="store_true",
        help="大板输出含全部器件实模的完整彩色装配 STEP（默认 >15 MB 大板仅内嵌绿色板框厚板）",
    )
    ap.add_argument("--strict-models", action="store_true", help="关闭缺模语义推断，恢复旧版全量严格拦截")
    ap.add_argument("--no-conformal", action="store_true", help="禁用贴形圆角轮廓")
    ap.add_argument("--no-auto-ports", action="store_true", help="禁用板边接口与顶盖按键自动开窗")
    ap.add_argument("--wall-thickness", type=float, default=2.0, help="外壳壁厚 mm（默认 2.0）")
    ap.add_argument("--bottom-clearance", type=float, default=3.0, help="底面器件净空 mm（默认 3.0）")
    ap.add_argument("--height-override", type=Path, default=None, help="人工高度覆盖 JSON（可选）")
    ap.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    eco_u = subs.add_parser(
        "eco",
        help="v2.0 WP5 增量 ECO 双向差分与 MCAD 归属锁仲裁（复用 .brep 缓存加速重建）",
    )
    eco_u.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True, help=".eprj3 工程路径")
    eco_u.add_argument("--out-dir", type=Path, required=True, help="含 shell.lock.json 的输出目录")
    eco_u.add_argument("--process", choices=("fdm", "sla", "cnc"), default="fdm", help="制造工艺预设")
    eco_u.add_argument("--board-step", type=Path, default=None, help="可选已有整板 STEP")
    eco_u.add_argument("--lock-feature", action="append", default=[], help="锁定指定特征归属为 MCAD（可多次指定，如 port:USB1）")
    eco_u.add_argument("--unlock-feature", action="append", default=[], help="解锁指定特征回归 ECAD")
    eco_u.add_argument("--accept", action="append", default=[], help="审批接受指定锁定特征变更")
    eco_u.add_argument("--reject", action="append", default=[], help="审批拒绝指定锁定特征变更（保留原 MCAD 参数）")
    eco_u.add_argument("--full-export", action="store_true", help="强制同时重导完整彩色 STEP")
    eco_u.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    heal_p = subs.add_parser(
        "heal",
        help="v2.0 WP6 ECIP 三元组确定性自愈闭环（<=3 轮修复至 0 干涉，产出 <2KB 回执与 heal_trace.json）",
    )
    heal_p.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True, help=".eprj3 工程路径")
    heal_p.add_argument("--out-dir", type=Path, default=None, help="输出目录")
    heal_p.add_argument("--process", choices=("fdm", "sla", "cnc"), default="fdm", help="制造工艺预设")
    heal_p.add_argument("--board-step", type=Path, default=None, help="已有整板 STEP")
    heal_p.add_argument("--patch-id", action="append", default=None, help="显式指定要应用的 ECIP 补丁 ID")
    heal_p.add_argument("--allow-pcb-move", action="store_true", help="允许产出 PCB 挪件建议")
    heal_p.add_argument("--max-iters", type=int, default=3, help="最大自愈迭代轮数（默认 3）")
    heal_p.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    par_p = subs.add_parser(
        "pareto",
        help="v3.0 WP11 四方案机电热 Pareto 协同求解（硬约束超 HDT 门禁 + 缩体/功耗倍率动态压力测试 + <2KB 回执）",
    )
    par_p.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True, help=".eprj3 工程路径")
    par_p.add_argument("--out-dir", type=Path, default=None, help="输出目录（默认工程旁 <工程名>_pareto_out）")
    par_p.add_argument("--board-step", type=Path, default=None, help="已有整板 STEP 路径（可选）")
    par_p.add_argument("--shrink-pct", type=float, default=0.0, help="极限缩体目标百分比（0-60，默认 0.0）")
    par_p.add_argument("--power-mult", type=float, default=1.0, help="整板功耗倍率（如 2.0 功耗倍增，默认 1.0）")
    par_p.add_argument("--pcb-layers", type=int, default=4, help="PCB 层数（影响扩展热阻，默认 4）")
    par_p.add_argument("--build-geometry", action="store_true", help="生成 4 方案真实 build123d B-Rep STEP/STL/3MF")
    par_p.add_argument("--nsga2", action="store_true", help="启用 WP14 NSGA-II 混合变量真多目标进化寻优与 Hypervolume 收敛日志")
    par_p.add_argument("--pop-size", type=int, default=36, help="NSGA-II 种群大小（默认 36）")
    par_p.add_argument("--generations", type=int, default=24, help="NSGA-II 迭代代数（默认 24）")
    par_p.add_argument("--full-json", action="store_true", help="输出完整 JSON（默认输出 <2KB 紧凑回执）")

    cd_p = subs.add_parser(
        "co-design",
        help="v4.0 WP13/WP16 整机指标正向联合生成 .eprj3 骨架（板框/孔/PROHIBIT/限高/导热过孔VIA/铜皮POUR）+ 3D FEM + 4 方案外壳",
    )
    cd_p.add_argument("--input", type=Path, required=True, help="整机指标 JSON 路径（codesign_input.json）")
    cd_p.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    cd_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc"), default=None, help="覆盖主工艺预设（可选）")
    cd_p.add_argument("--auto-relocate", action="store_true", help="短边接口溢出时确定性重排至相邻长边")
    cd_p.add_argument("--build-geometry", action="store_true", help="联动生成 4 方案真实 B-Rep STEP/STL/3MF")
    cd_p.add_argument("--no-fem", action="store_true", help="跳过 WP15 3D FEM 热-力联合精算与过孔温降对比")
    cd_p.add_argument("--no-validate", action="store_true", help="跳过 lceda-pro format validate 校验")
    cd_p.add_argument("--exe", type=Path, default=DEFAULT_EXE, help="lceda-pro 可执行文件路径")

    fem_p = subs.add_parser(
        "sim-fem",
        help="v4.0 WP15 边界贴合 3D Hex8 有限元热-力联合求解（PDE 能量守恒 <1e-4 + Von Mises + ParaView .vtu 导出）",
    )
    fem_p.add_argument("--eprj3", "--project", dest="eprj3", type=Path, default=None, help="输入 .eprj3 工程（可选，缺省使用 --board-size）")
    fem_p.add_argument("--out-dir", type=Path, default=None, help="输出目录（写出 thermal_3d.vtu / structural_3d.vtu 与 JSON）")
    fem_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc"), default="mjf", help="壳体工艺材料（默认 mjf）")
    fem_p.add_argument("--wall-thickness", type=float, default=2.0, help="外壳壁厚 mm（默认 2.0）")
    fem_p.add_argument("--rib-height", type=float, default=1.6, help="顶盖内部加强筋高度 mm（默认 1.6）")
    fem_p.add_argument("--pcb-layers", type=int, default=4, help="PCB 层数（默认 4）")
    fem_p.add_argument("--vias", type=int, default=16, help="热源下方导热过孔数（耦合 PCB 法向导热率 kz，默认 16）")
    fem_p.add_argument("--tim", action="store_true", help="启用 CNC/金属顶壳一体 TIM 导热凸台")
    fem_p.add_argument("--check-convergence", action="store_true", help="同时执行粗/细网格加密收敛验证（<=5%% 门禁）")

    cal_p = subs.add_parser(
        "calibrate",
        help="v3.0 WP13 单点实测热标定（计算 k_cal = R_meas / R_model，校验标定后误差 <=10%% 门禁）",
    )
    cal_p.add_argument("--input", type=Path, required=True, help="热标定实测 JSON 路径（thermal_calibration.json）")
    cal_p.add_argument("--out-dir", type=Path, default=None, help="输出目录（写出 calibration_report.json）")
    cal_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc"), default="fdm", help="实测外壳工艺（默认 fdm）")
    cal_p.add_argument("--wall-thickness", type=float, default=2.0, help="实测外壳壁厚 mm（默认 2.0）")

    lite_p = subs.add_parser(
        "lite-shell",
        help="v4.1 WP18 零 build123d 依赖纯 NumPy 水密 2-流形外壳编译（导出 STL/OBJ/3MF + 零外链原生 WebGL 预览）",
    )
    lite_p.add_argument("--eprj3", "--project", dest="eprj3", type=Path, required=True, help=".eprj3 工程或离线 board_snapshot.json")
    lite_p.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    lite_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc", "injection"), default="fdm", help="工艺预设（默认 fdm）")
    lite_p.add_argument("--wall-mm", "--wall-thickness", dest="wall_mm", type=float, default=2.0, help="壁厚 mm（默认 2.0）")
    lite_p.add_argument("--clearance-mm", type=float, default=1.0, help="板边间隙 mm（默认 1.0）")

    cig_p = subs.add_parser(
        "ci-gate",
        help="v4.1 WP20 生态下游门禁（零 build123d 输出 OASIS SARIF 2.1.0 + 嘉立创制造下单包 jlc_order.zip + WebGL）",
    )
    cig_p.add_argument("--project", "--eprj3", dest="project", type=Path, required=True, help=".eprj3 工程或离线 board_snapshot.json")
    cig_p.add_argument("--out-dir", type=Path, required=True, help="产物输出目录")
    cig_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc", "injection"), default="fdm", help="工艺预设（默认 fdm）")
    cig_p.add_argument("--wall-mm", type=float, default=2.0, help="壁厚 mm（默认 2.0）")
    cig_p.add_argument("--batch-qty", type=int, default=1, help="BOM 批量数（默认 1）")
    cig_p.add_argument("--no-sarif", action="store_true", help="跳过 SARIF 2.1.0 报告生成")
    cig_p.add_argument("--no-bundle", action="store_true", help="跳过 jlc_order.zip 制造包生成")

    vv_p = subs.add_parser(
        "fem-vv",
        help="v4.1 WP19 运行 3D Hex8 FEM 六项经典解析解 V&V 基准 + 6 板 1D/3D 排序一致性并输出报告",
    )
    vv_p.add_argument("--report", type=Path, default=None, help="Markdown 报告输出路径（可选，如 docs/FEM_VV_REPORT.md）")

    eimp_p = subs.add_parser(
        "eco-impact",
        help="v4.1 WP21 对比两版 .eprj3/.epcb2 输出开孔位移、改模风险、参数化估价差与前后叠影 HTML",
    )
    eimp_p.add_argument("--old", type=Path, required=True, help="旧版 .eprj3 / .epcb2 / snapshot.json")
    eimp_p.add_argument("--new", type=Path, required=True, help="新版 .eprj3 / .epcb2 / snapshot.json")
    eimp_p.add_argument("--out-dir", type=Path, default=None, help="输出目录（写出 JSON 与前后叠影 HTML）")

    chk_p = subs.add_parser(
        "check",
        help="v5.0 WP24 一键三灯体检（单入口默认项，直接回答装得进吗/会发烫吗/能下单吗，支持 3 形态与裸板切换）",
    )
    chk_p.add_argument("--project", "--eprj3", dest="project", type=Path, required=True, help=".eprj3 / .epcb2 / snapshot.json")
    chk_p.add_argument("--shell-form", choices=("3d_print", "fr4_sandwich", "alu_extrusion"), default="3d_print", help="外壳形态（默认 3d_print）")
    chk_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc", "injection"), default="fdm", help="制造工艺（默认 fdm）")
    chk_p.add_argument("--bare-board", action="store_true", help="裸板自然散热模式（不装外壳）")
    chk_p.add_argument("--alu-profile", default=None, help="指定铝型材型号（如 ALU-88x38，留空自动匹配最小规格）")
    chk_p.add_argument("--wall-mm", type=float, default=2.0, help="外壳壁厚 mm（默认 2.0）")
    chk_p.add_argument("--vent-ratio", type=float, default=0.0, help="顶盖散热格栅开孔率 0–0.45（默认 0）")
    chk_p.add_argument("--copper-oz", type=float, default=1.0, help="铜厚 oz（默认 1.0）")
    chk_p.add_argument("--out-dir", type=Path, default=None, help="可选输出目录（导出对应形态文件）")
    chk_p.add_argument("--expert", action="store_true", help="附带详细工程数据字段")

    sf_p = subs.add_parser(
        "shell-form",
        help="v5.0 WP23 三形态统一编译（3D 打印壳 / 嘉立创 FR4 夹心板 .epcb2 / 铝型材卡槽 + PCB 面板 .epcb2）",
    )
    sf_p.add_argument("--project", "--eprj3", dest="project", type=Path, required=True, help=".eprj3 / .epcb2 / snapshot.json")
    sf_p.add_argument("--form", choices=("3d_print", "fr4_sandwich", "alu_extrusion"), default="fr4_sandwich", help="目标外壳形态")
    sf_p.add_argument("--process", choices=("fdm", "sla", "mjf", "cnc", "injection"), default="fdm", help="工艺预设")
    sf_p.add_argument("--out-dir", type=Path, required=True, help="输出目录")
    sf_p.add_argument("--vent-ratio", type=float, default=0.15, help="散热格栅开孔率（默认 0.15）")
    sf_p.add_argument("--fillet-mm", type=float, default=3.0, help="外轮廓大 R 圆角半径 mm（默认 3.0）")
    sf_p.add_argument("--alu-profile", default=None, help="可选指定铝型材规格")

    cu_p = subs.add_parser(
        "copper-check",
        help="v5.0 WP22 .epcb2 2.5D 铜皮直流压降与焦耳热分析 + 可选非破坏阻焊开窗加锡写回",
    )
    cu_p.add_argument("--project", "--eprj3", dest="project", type=Path, required=True, help=".eprj3 或 .epcb2 路径")
    cu_p.add_argument("--copper-oz", type=float, default=1.0, help="铜厚 oz（默认 1.0）")
    cu_p.add_argument("--enclosed", action="store_true", help="按装壳降额模式评估（默认裸板）")
    cu_p.add_argument("--apply-soldermask-fix", action="store_true", help="显式将表层热点阻焊开窗写回 .epcb2（不改铜线）")
    cu_p.add_argument("--out-epcb2", type=Path, default=None, help="写回输出 .epcb2 路径（默认原地更新）")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "pareto":
        from .workflow import pareto_coopt_project

        res = pareto_coopt_project(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            board_step_path=args.board_step,
            shrink_target_pct=float(args.shrink_pct),
            power_multiplier=float(args.power_mult),
            pcb_layers=int(args.pcb_layers),
            build_geometry=bool(args.build_geometry),
            run_nsga2=bool(args.nsga2),
            nsga2_pop_size=int(args.pop_size),
            nsga2_generations=int(args.generations),
            return_compact=not bool(args.full_json),
        )
        print(_pretty(res))
        frontier = res.get("pareto_frontier") if "pareto_frontier" in res else res.get("pareto_frontier_ids")
        return 0 if frontier else 2

    if args.command == "co-design":
        from .workflow import co_design_project

        res = co_design_project(
            input_json=args.input,
            out_dir=args.out_dir,
            process=args.process,
            validate=not bool(args.no_validate),
            build_geometry=bool(args.build_geometry),
            auto_relocate_overflow=bool(args.auto_relocate),
            run_fem=not bool(args.no_fem),
            exe_path=Path(args.exe),
        )
        print(_pretty(res))
        return 0 if res.get("ok") else 2

    if args.command == "sim-fem":
        from .workflow import sim_fem_project

        res = sim_fem_project(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            process=args.process,
            tim_pedestal_enabled=bool(args.tim),
            wall_thickness_mm=float(args.wall_thickness),
            rib_height_mm=float(args.rib_height),
            pcb_layers=int(args.pcb_layers),
            thermal_via_count=int(args.vias),
            check_convergence=bool(args.check_convergence),
        )
        print(_pretty(res))
        return 0 if res.get("passed_physics_gates") else 2

    if args.command == "calibrate":
        from .workflow import calibrate_thermal_project

        res = calibrate_thermal_project(
            calibration_json=args.input,
            out_dir=args.out_dir,
            process=args.process,
            wall_thickness_mm=float(args.wall_thickness),
        )
        print(_pretty(res))
        return 0 if res.get("status") == "CALIBRATED_PASS" else 2

    if args.command == "lite-shell":
        from .workflow import lite_shell_project

        res = lite_shell_project(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            process=args.process,
            wall_thickness_mm=float(args.wall_mm),
            clearance_mm=float(args.clearance_mm),
        )
        print(_pretty(res))
        return 0 if res.get("tray", {}).get("topology", {}).get("is_watertight_manifold") else 2

    if args.command == "ci-gate":
        from .workflow import ci_gate_project

        res = ci_gate_project(
            project_path=args.project,
            out_dir=args.out_dir,
            process=args.process,
            wall_thickness_mm=float(args.wall_mm),
            batch_qty=int(args.batch_qty),
            emit_sarif=not bool(args.no_sarif),
            emit_jlc_bundle=not bool(args.no_bundle),
        )
        print(_pretty(res))
        return int(res.get("exit_code", 2))

    if args.command == "fem-vv":
        from .workflow import fem_vv_project

        res = fem_vv_project(report_path=args.report)
        print(_pretty(res))
        return 0 if res.get("all_passed") else 2

    if args.command == "eco-impact":
        from .workflow import eco_impact_project

        res = eco_impact_project(old_project=args.old, new_project=args.new, out_dir=args.out_dir)
        print(_pretty(res))
        return 0

    if args.command == "check":
        from .workflow import check_project

        res = check_project(
            project_path=args.project,
            shell_form=args.shell_form,
            process=args.process,
            bare_board=bool(args.bare_board),
            alu_profile=args.alu_profile,
            wall_mm=float(args.wall_mm),
            vent_open_ratio=float(args.vent_ratio),
            copper_oz=float(args.copper_oz),
            out_dir=args.out_dir,
            include_expert=bool(args.expert),
        )
        print(_pretty(res))
        return 0 if res.get("overall_status") != "red" else 2

    if args.command == "shell-form":
        from .workflow import compile_shell_form_project

        res = compile_shell_form_project(
            project_path=args.project,
            out_dir=args.out_dir,
            shell_form=args.form,
            process=args.process,
            vent_open_ratio=float(args.vent_ratio),
            corner_fillet_mm=float(args.fillet_mm),
            alu_profile=args.alu_profile,
        )
        print(_pretty(res))
        has_red = any(i.get("severity") == "red" for i in (res.get("fit_issues") or []))
        return 0 if not has_red else 2

    if args.command == "copper-check":
        from .workflow import copper_check_project

        res = copper_check_project(
            project_path=args.project,
            copper_oz=float(args.copper_oz),
            bare_board=not bool(args.enclosed),
            apply_soldermask_fix=bool(args.apply_soldermask_fix),
            out_epcb2_path=args.out_epcb2,
        )
        print(_pretty(res))
        return 0

    if args.command == "eco":
        from .autopilot import run_eco_update
        decisions = {}
        for fid in args.accept or []:
            decisions[fid] = "accept"
        for fid in args.reject or []:
            decisions[fid] = "reject"
        res = run_eco_update(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            process=args.process,
            board_step_path=args.board_step,
            decisions=decisions or None,
            lock_features=args.lock_feature or None,
            unlock_features=args.unlock_feature or None,
            full_export=bool(args.full_export),
            exe_path=Path(args.exe),
        )
        print(_pretty(res))
        return 0 if res.get("status") in ("ECO_APPLIED", "INITIALIZED_LOCK") else 2

    if args.command == "heal":
        from .autopilot import heal_enclosure
        res = heal_enclosure(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            process=args.process,
            board_step_path=args.board_step,
            selected_patch_ids=args.patch_id,
            allow_pcb_move=bool(args.allow_pcb_move),
            max_iters=int(args.max_iters),
            exe_path=Path(args.exe),
        )
        print(_pretty(res))
        return 0 if res.get("healed") else 2

    if args.command == "autopilot":
        from .autopilot import run_autopilot
        res = run_autopilot(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            process=args.process,
            board_step_path=args.board_step,
            full_colored_step=bool(args.full_colored_step),
            strict_models=args.strict_models,
            conformal=not args.no_conformal,
            auto_ports=not args.no_auto_ports,
            wall_thickness_mm=args.wall_thickness,
            bottom_clearance_mm=args.bottom_clearance,
            height_override_path=args.height_override,
            exe_path=Path(args.exe),
        )
        print(_pretty(res))
        return 0 if str(res.get("status", "")).startswith("PASS") else 2

    if args.command == "preorder-card":
        from .preorder_card import render_preorder_card
        data = json.loads(Path(args.input).read_text(encoding="utf-8-sig"))
        res = render_preorder_card(data, out_dir=args.out_dir, project_name=args.project_name, source_kind="cli")
        print(_pretty({k: v for k, v in res.items() if k != "verdict"}))
        return 0 if res.get("traffic_light") != "RED" else 2

    if args.command == "ui":
        from .ui_server import run_studio_server
        run_studio_server(
            host=args.host,
            port=args.port,
            exe_path=Path(args.exe),
            open_browser=not args.no_open,
        )
        return 0
    if args.command == "convert-epro2":
        from .cli_bridge import JlcedaCliBridge
        bridge = JlcedaCliBridge(Path(args.exe))
        res = bridge.convert_epro2_to_eprj3(args.epro2, args.out_dir, target_pcb_name=args.pcb_name)
        print(_pretty(res))
        return 0 if res.get("ok") else 1

    if args.command == "gate-check":
        report = gate_check_project(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir or default_gate_out_dir(args.eprj3),
            shell_step_path=args.shell_step,
            min_coverage_ratio=args.min_coverage,
            height_overrides_path=args.height_overrides,
            exe_path=Path(args.exe),
        )
        print(_pretty(report))
        print(f"\n【结论】{report.get('summary', '见上方 JSON')}", file=sys.stderr)
        return 0 if report.get("gate_passed") else 2

    if args.command == "export-step":
        report = export_step_with_self_check(
            eprj3_path=args.eprj3,
            out_step_path=args.out_step,
            out_dir=args.out_dir,
            shell_step_path=args.shell_step,
            board_step_path=args.board_step,
            min_coverage_ratio=args.min_coverage,
            strict_critical=not args.no_strict_critical,
            allow_incomplete=args.allow_incomplete,
            height_overrides_path=args.height_overrides,
            run_client_drc=not args.no_drc,
            exe_path=Path(args.exe),
        )
        print(_pretty(report))
        print(f"\n【结论】{report.get('summary', '见上方 JSON')}", file=sys.stderr)
        return int(report.get("export_exit_code", 2))

    out_report = Path(args.out_report) if args.out_report else None
    exe_path = Path(args.exe)

    if args.command == "audit-3d":
        report = audit_3d_project(
            eprj3_path=args.eprj3,
            shell_step_path=args.shell_step,
            work_dir=args.work_dir,
            board_step_path=args.board_step,
            run_client_drc=not args.no_drc,
            exe_path=exe_path,
            height_override_path=args.height_override,
        )
    elif args.command == "import-shell":
        report = import_shell_to_eprj3(
            shell_step_path=args.shell_step,
            eprj3_path=args.eprj3,
            wall_clearance_mm=args.wall_clearance,
            run_client_drc=not args.no_drc,
            exe_path=exe_path,
        )
    elif args.command == "build-enclosure":
        report = build_dual_enclosure(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            auto_notch_sunken=not args.no_auto_notch,
            enable_snap_fit=not args.no_snap_fit,
            enable_hex_vents=not args.no_hex_vents,
            wall_thickness_mm=args.wall_thickness,
            bottom_clearance_mm=args.bottom_clearance,
            exe_path=exe_path,
            height_override_path=args.height_override,
            board_step_path=args.board_step,
            skip_client_export=args.skip_client_export,
            auto_fit_components=not args.no_auto_fit,
        )
    else:  # resolve-conflict
        report = resolve_eco_conflict(
            eprj3_path=args.eprj3,
            out_dir=args.out_dir,
            target_max_top_mm=args.target_max_top_mm,
            strategy=args.strategy,
            shell_step_path=args.shell_step,
            exe_path=exe_path,
        )
    return _emit(report, out_report)


if __name__ == "__main__":
    raise SystemExit(main())
