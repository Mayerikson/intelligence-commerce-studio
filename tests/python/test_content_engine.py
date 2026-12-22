"""Contract tests for the evidence-first content engine."""
import unittest

from affiliate_automation.content_engine import ClaimEvidence, ContentBrief, ContentEngine, evaluate_content_package


def evidence():
    return ClaimEvidence(
        evidence_id="EV-001",
        fact="O organizador possui três compartimentos.",
        source_url="https://seller.example.org/item/123",
        observed_at="2026-12-15T12:00:00Z",
        limitation="Informação declarada pelo vendedor; não houve teste independente.",
    )


def brief(**changes):
    data = dict(
        product_id="P-001",
        product_name="Organizador doméstico",
        audience="Pessoas que desejam organizar espaços pequenos",
        problem="Falta de espaço para guardar pequenos objetos",
        objective="Ajudar a comparar características antes da compra",
        channel="Instagram",
        evidence=(evidence(),),
        affiliate_url="https://shop.example.org/affiliate/123",
    )
    data.update(changes)
    return ContentBrief(**data)


class ContentEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = ContentEngine()

    def test_generates_deterministic_reviewable_package(self):
        first = self.engine.generate(brief())
        second = self.engine.generate(brief())
        self.assertEqual(first.content_hash, second.content_hash)
        self.assertEqual(first.status, "draft")
        self.assertTrue(first.requires_human_review)
        self.assertEqual(len(first.hooks), 3)
        self.assertEqual([scene.order for scene in first.scenes], [1, 2, 3, 4, 5])
        self.assertIn("EV-001", first.scenes[2].evidence_ids)
        self.assertIn("HUMAN_FACT_CHECK_REQUIRED", first.quality_gates)
        self.assertIn(first.affiliate_disclosure, first.caption)
        self.assertIn(first.affiliate_disclosure, first.scenes[-1].voice_over)

    def test_missing_evidence_never_creates_product_claims(self):
        package = self.engine.generate(brief(evidence=()))
        self.assertIn("BLOCKED_NO_PRODUCT_EVIDENCE", package.quality_gates)
        self.assertIn("não apresenta alegações", package.script)
        self.assertNotIn("três compartimentos", package.script)

    def test_missing_affiliate_url_is_a_blocking_gate(self):
        package = self.engine.generate(brief(affiliate_url=None))
        self.assertIn("BLOCKED_AFFILIATE_URL_MISSING", package.quality_gates)
        self.assertNotIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", package.quality_gates)

    def test_present_affiliate_url_is_not_mistaken_for_verified_destination(self):
        package = self.engine.generate(brief())
        evaluation = evaluate_content_package(package)
        self.assertEqual(evaluation.status, "BLOCKED")
        self.assertIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluation.blockers)
        self.assertIn(("affiliate_destination", "NOT_VERIFIED"), evaluation.checks)

    def test_verified_destination_can_pass_structural_release_gate(self):
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        evaluation = evaluate_content_package(package)
        self.assertEqual(evaluation.status, "REVIEWABLE")
        self.assertEqual(evaluation.schema_version, "ics.content-evaluation.v2")
        self.assertNotIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluation.blockers)
        self.assertIn(("affiliate_destination", "PASS"), evaluation.checks)

    def test_evaluator_detects_missing_evidence_traceability(self):
        from dataclasses import replace
        package = self.engine.generate(brief())
        broken = replace(package, script=package.script.replace("O organizador possui três compartimentos.", ""))
        evaluation = evaluate_content_package(broken)
        self.assertIn("BLOCKED_EVIDENCE_NOT_RENDERED:EV-001", evaluation.blockers)

    def test_evaluator_detects_missing_affiliate_disclosure(self):
        from dataclasses import replace
        package = self.engine.generate(brief())
        broken_scene = replace(package.scenes[-1], voice_over="Confira os detalhes.")
        broken = replace(package, scenes=package.scenes[:-1] + (broken_scene,), caption="Legenda sem divulgação.")
        evaluation = evaluate_content_package(broken)
        self.assertIn("BLOCKED_AFFILIATE_DISCLOSURE_MISSING", evaluation.blockers)

    def test_evaluator_rejects_noncontiguous_scene_order(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        broken_scenes = (replace(package.scenes[0], order=2),) + package.scenes[1:]
        evaluation = evaluate_content_package(replace(package, scenes=broken_scenes))
        self.assertEqual(evaluation.status, "BLOCKED")
        self.assertIn("BLOCKED_SCENE_ORDER_INVALID", evaluation.blockers)
        self.assertIn(("scene_order", "FAIL"), evaluation.checks)

    def test_evaluator_rejects_incomplete_storyboard_scene(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        broken_scene = replace(package.scenes[1], visual_direction=" ")
        scenes = package.scenes[:1] + (broken_scene,) + package.scenes[2:]
        evaluation = evaluate_content_package(replace(package, scenes=scenes))
        self.assertIn("BLOCKED_SCENE_CONTENT_INCOMPLETE:2", evaluation.blockers)
        self.assertIn(("scene_content", "FAIL"), evaluation.checks)

    def test_evaluator_requires_each_evidence_item_to_be_assigned_to_a_scene(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        evidence_scene = replace(package.scenes[2], evidence_ids=())
        scenes = package.scenes[:2] + (evidence_scene,) + package.scenes[3:]
        evaluation = evaluate_content_package(replace(package, scenes=scenes))
        self.assertIn("BLOCKED_EVIDENCE_NOT_ASSIGNED_TO_SCENE:EV-001", evaluation.blockers)
        self.assertIn(("scene_evidence_references", "FAIL"), evaluation.checks)

    def test_evaluator_requires_evidence_fact_and_source_in_linked_scene(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        evidence_scene = replace(package.scenes[2], voice_over="Informação sem referência verificável.")
        scenes = package.scenes[:2] + (evidence_scene,) + package.scenes[3:]
        evaluation = evaluate_content_package(replace(package, scenes=scenes))
        self.assertIn("BLOCKED_EVIDENCE_NOT_RENDERED_IN_SCENE:EV-001", evaluation.blockers)

    def test_evaluator_requires_evidence_limitations_to_remain_in_script(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        limitation = "Limitação da fonte: Informação declarada pelo vendedor; não houve teste independente."
        broken = replace(package, script=package.script.replace(limitation, ""))
        evaluation = evaluate_content_package(broken)
        self.assertIn("BLOCKED_EVIDENCE_LIMITATION_NOT_RENDERED:EV-001", evaluation.blockers)
        self.assertIn(("evidence_limitations", "FAIL"), evaluation.checks)

        scene_without_limitation = replace(
            package.scenes[3],
            voice_over=package.scenes[3].voice_over.replace(
                "Limitação da fonte: Informação declarada pelo vendedor; não houve teste independente.",
                "",
            ),
        )
        scenes = package.scenes[:3] + (scene_without_limitation,) + package.scenes[4:]
        scene_evaluation = evaluate_content_package(replace(package, scenes=scenes))
        self.assertIn("BLOCKED_EVIDENCE_LIMITATION_NOT_RENDERED:EV-001", scene_evaluation.blockers)

    def test_evaluator_rejects_missing_required_copy_section(self):
        from dataclasses import replace
        package = self.engine.generate(brief(affiliate_destination_verified=True))
        evaluation = evaluate_content_package(replace(package, call_to_action=" "))
        self.assertIn("BLOCKED_COPY_SECTION_MISSING:call_to_action", evaluation.blockers)
        self.assertIn(("required_copy_sections", "FAIL"), evaluation.checks)

    def test_voiceover_duration_overrun_is_warning_not_automatic_quality_failure(self):
        package = self.engine.generate(
            brief(affiliate_destination_verified=True, duration_seconds=10)
        )
        evaluation = evaluate_content_package(package)
        self.assertEqual(evaluation.status, "REVIEWABLE")
        self.assertTrue(any(
            warning.startswith("WARNING_VOICEOVER_EXCEEDS_ESTIMATED_DURATION:")
            for warning in evaluation.warnings
        ))
        self.assertIn(("estimated_voiceover_length", "WARN"), evaluation.checks)

    def test_external_evidence_requires_https_and_timestamp(self):
        with self.assertRaises(ValueError):
            evidence_bad = ClaimEvidence(
                evidence_id="EV-BAD", fact="Fato", source_url="http://example.org",
                observed_at="2026-12-15T12:00:00Z", limitation="Limitação",
            )

    def test_rejects_duplicate_evidence_ids_and_unsupported_channel(self):
        item = evidence()
        with self.assertRaises(ValueError):
            brief(evidence=(item, item))
        with self.assertRaises(ValueError):
            brief(channel="Unknown")

    def test_new_version_changes_package_identity(self):
        one = self.engine.generate(brief(), version=1)
        two = self.engine.generate(brief(), version=2)
        self.assertNotEqual(one.content_id, two.content_id)
        self.assertNotEqual(one.content_hash, two.content_hash)



class NarrativeSelectorTests(unittest.TestCase):
    def test_supported_format_requires_matching_evidence(self):
        from affiliate_automation.content_engine import select_narrative
        self.assertEqual(select_narrative(brief(), "measured_fit", {"EV-001": ("dimensions",)}), "measured_fit")
        self.assertEqual(select_narrative(brief(), "spec_comparison", {"EV-001": ("comparison",)}), "source_only_guide")

    def test_unknown_evidence_and_missing_demo_fall_back(self):
        from affiliate_automation.content_engine import select_narrative
        self.assertEqual(select_narrative(brief(), "transformation", {"EV-999": ("authorized_demo",)}), "source_only_guide")
        self.assertEqual(select_narrative(brief(), "transformation", {}), "source_only_guide")
        self.assertEqual(select_narrative(brief(evidence=()), "label_literacy", {}), "source_only_guide")
        self.assertEqual(select_narrative(brief(), "unknown", {}), "source_only_guide")

    def test_planning_does_not_mutate_legacy_package(self):
        from affiliate_automation.content_engine import select_narrative
        b = brief()
        before = ContentEngine().generate(b).content_hash
        select_narrative(b, "label_literacy", {"EV-001": ("label",)})
        self.assertEqual(before, ContentEngine().generate(b).content_hash)


class NarrativeGenerationTests(unittest.TestCase):
    def test_all_angles_preserve_structural_gates(self):
        from affiliate_automation.content_engine import generate_narrative_package
        cases = {
            "measured_fit": ("dimensions",), "transformation": ("authorized_demo",),
            "practical_comparison": ("comparison",), "label_literacy": ("label",),
            "routine_compatibility": ("usage_instructions",), "format_comparison": ("comparison",),
            "model_compatibility": ("compatibility",), "spec_comparison": ("comparison", "specifications"),
            "setup_tutorial": ("usage_instructions",),
        }
        b = brief(affiliate_destination_verified=True)
        legacy = ContentEngine().generate(b)
        hooks = set()
        for angle, tags in cases.items():
            with self.subTest(angle=angle):
                package = generate_narrative_package(b, angle, {"EV-001": tags})
                hooks.add(package.hooks[0])
                self.assertNotEqual(package.content_hash, legacy.content_hash)
                self.assertEqual(package.scenes[0].voice_over, package.hooks[0])
                self.assertEqual(package.scenes[2:], legacy.scenes[2:])
                self.assertEqual(evaluate_content_package(package).status, "REVIEWABLE")
        self.assertEqual(len(hooks), 9)

    def test_fallback_is_identical_and_unverified_destination_stays_blocked(self):
        from affiliate_automation.content_engine import generate_narrative_package
        b = brief()
        self.assertEqual(generate_narrative_package(b, "measured_fit", {}), ContentEngine().generate(b))
        p = generate_narrative_package(b, "measured_fit", {"EV-001": ("dimensions",)})
        self.assertIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluate_content_package(p).blockers)


class NarrativeArcTests(unittest.TestCase):
    def test_nine_arcs_preserve_evidence_and_distinct_decisions(self):
        from dataclasses import replace
        from affiliate_automation.content_engine import generate_narrative_arc
        cases = {
            "measured_fit": (("dimensions",), "Dimensões declaradas: 20 x 30 cm."),
            "transformation": (("authorized_demo",), "Registro fictício de demonstração autorizada."),
            "practical_comparison": (("comparison",), "Modelo A tem duas divisórias; B tem três."),
            "label_literacy": (("label",), "Rótulo informa 250 ml."),
            "routine_compatibility": (("usage_instructions",), "Instrução: lavar após o uso."),
            "format_comparison": (("comparison",), "Formato A é redondo; B é quadrado."),
            "model_compatibility": (("compatibility",), "Fabricante declara compatibilidade com modelo X."),
            "spec_comparison": (("comparison", "specifications"), "Modelo A: 10 W; modelo B: 20 W."),
            "setup_tutorial": (("usage_instructions",), "Manual: encaixar a base antes do uso."),
        }
        decisions = set()
        for angle, (tags, fact) in cases.items():
            with self.subTest(angle=angle):
                b = brief(evidence=(replace(evidence(), fact=fact),), affiliate_destination_verified=True)
                p = generate_narrative_arc(b, angle, {"EV-001": tags})
                decisions.add(p.scenes[3].on_screen_text)
                self.assertEqual(evaluate_content_package(p).status, "REVIEWABLE")
                self.assertEqual(p.content_hash, generate_narrative_arc(b, angle, {"EV-001": tags}).content_hash)
                self.assertEqual(p.quality_gates, ContentEngine().generate(b).quality_gates)
                self.assertIn(p.call_to_action, p.scenes[-1].voice_over)
                self.assertIn(fact, p.script)
        self.assertEqual(len(decisions), 9)

    def test_fallback_and_destination_gate(self):
        from affiliate_automation.content_engine import generate_narrative_arc
        b = brief()
        self.assertEqual(generate_narrative_arc(b, "transformation", {}), ContentEngine().generate(b))
        p = generate_narrative_arc(b, "transformation", {"EV-001": ("authorized_demo",)})
        self.assertIn("BLOCKED_AFFILIATE_DESTINATION_NOT_VERIFIED", evaluate_content_package(p).blockers)

if __name__ == "__main__":
    unittest.main()
