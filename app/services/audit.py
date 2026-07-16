from .rules import RULES
from ..schemas import AuditResult, DetectionSummary, Violation


def build_audit_result(
    summary: DetectionSummary,
    require_gloves: bool = False,
    require_mask: bool = False,
) -> AuditResult:
    violations: list[Violation] = []
    recommendations: list[str] = []
    score = 100.0

    _ = require_gloves, require_mask

    total_workers = summary.total_workers
    missing_helmet = max(total_workers - summary.helmet_compliant, 0)

    if missing_helmet:
        score -= min(40.0, 15.0 + missing_helmet * 7.0)
        violations.append(
            Violation(
                code="helmet_required",
                title="未佩戴安全帽",
                severity="high",
                count=missing_helmet,
                detail=f"识别到 {missing_helmet} 名人员可能未佩戴安全帽。",
            )
        )
        recommendations.append("请立即复核现场安全帽佩戴情况，并对未佩戴人员进行提醒。")
    elif total_workers > 0:
        recommendations.append("当前巡检未发现明显未佩戴安全帽风险。")
    else:
        recommendations.append("当前画面未识别到施工人员，可作为空场巡检记录保留。")

    score = max(round(score, 1), 0.0)
    if score >= 85:
        risk_level = "low"
    elif score >= 60:
        risk_level = "medium"
    else:
        risk_level = "high"

    return AuditResult(
        score=score,
        risk_level=risk_level,
        violations=violations,
        recommendations=recommendations,
        summary=summary,
    )


def list_rules() -> list[dict]:
    return RULES
