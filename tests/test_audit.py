import unittest

from app.schemas import DetectionSummary
from app.services.audit import build_audit_result


class AuditServiceTests(unittest.TestCase):
    def test_high_risk_when_helmet_and_vest_missing(self) -> None:
        summary = DetectionSummary(
            total_workers=8,
            helmet_compliant=4,
            vest_compliant=5,
            gloves_compliant=8,
            mask_compliant=8,
            raw_labels={"person": 8, "helmet": 4, "vest": 5},
            detector_mode="mock",
            image_width=1280,
            image_height=720,
        )

        result = build_audit_result(summary)

        self.assertEqual(result.risk_level, "high")
        self.assertLess(result.score, 60)
        self.assertEqual(len(result.violations), 2)

    def test_low_risk_when_all_compliant(self) -> None:
        summary = DetectionSummary(
            total_workers=5,
            helmet_compliant=5,
            vest_compliant=5,
            gloves_compliant=5,
            mask_compliant=5,
            raw_labels={"person": 5, "helmet": 5, "vest": 5},
            detector_mode="mock",
            image_width=1280,
            image_height=720,
        )

        result = build_audit_result(summary)

        self.assertEqual(result.risk_level, "low")
        self.assertEqual(result.score, 100.0)
        self.assertEqual(len(result.violations), 0)


if __name__ == "__main__":
    unittest.main()
