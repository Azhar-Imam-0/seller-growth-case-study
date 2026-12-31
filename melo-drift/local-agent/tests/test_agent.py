import unittest

from agent import validate_plan


def valid_plan(durations):
    return {
        "title": "Test",
        "logline": "A host hears a warning.",
        "hook": "The radio speaks first.",
        "visual_style": "Original anime horror",
        "character_bible": [],
        "world_bible": [],
        "scenes": [
            {
                "scene_number": i,
                "duration_seconds": seconds,
                "visual_action": "A visible event happens.",
                "shot_and_camera": "Slow push-in.",
                "generation_prompt": "A coherent cinematic anime shot.",
                "sound_design": "Radio static and a low rumble."
            }
            for i, seconds in enumerate(durations, start=1)
        ]
    }


class PlanValidationTests(unittest.TestCase):
    def test_accepts_exact_duration(self):
        validate_plan(valid_plan([5, 10, 15]), 30)

    def test_rejects_wrong_total_duration(self):
        with self.assertRaisesRegex(ValueError, "total 29s"):
            validate_plan(valid_plan([5, 9, 15]), 30)

    def test_rejects_missing_generation_prompt(self):
        plan = valid_plan([30])
        plan["scenes"][0]["generation_prompt"] = ""
        with self.assertRaisesRegex(ValueError, "generation_prompt"):
            validate_plan(plan, 30)

    def test_rejects_empty_scenes(self):
        plan = valid_plan([30])
        plan["scenes"] = []
        with self.assertRaisesRegex(ValueError, "at least one scene"):
            validate_plan(plan, 30)


if __name__ == "__main__":
    unittest.main()
