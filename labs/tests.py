import io
import json
from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .ai_baseline import evaluate, classify
from .models import UATCase, PMReport


class LabFeaturesTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user(username="lab_user_a", password="test-pass-1234")
        self.b = U.objects.create_user(username="lab_user_b", password="test-pass-1234")

    def test_dataset_and_local_baseline(self):
        data = evaluate()
        self.assertEqual(data["total"], 30)
        self.assertEqual(
            data["correct"]
            + sum(r["expected"] != r["predicted"] for r in data["results"]),
            30,
        )
        self.assertEqual(classify("Ошибка при открытии"), "support")

    def test_login_required(self):
        for name in ["lab11_qa", "lab12_ai", "lab13_pm"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_isolation_uat(self):
        case = UATCase.objects.create(
            owner=self.a, title="Private", steps="a", expected="b"
        )
        self.client.force_login(self.b)
        self.assertEqual(
            self.client.get(reverse("lab11_case_edit", args=[case.pk])).status_code, 404
        )

    def test_pm_report_creation(self):
        self.client.force_login(self.a)
        res = self.client.post(reverse("lab13_generate"))
        self.assertEqual(res.status_code, 302)
        self.assertEqual(PMReport.objects.filter(owner=self.a).count(), 1)

    def test_uat_create(self):
        self.client.force_login(self.a)
        res = self.client.post(
            reverse("lab11_case_add"),
            {
                "title": "Сценарий",
                "steps": "Вход",
                "expected": "Открыть",
                "actual": "",
                "status": "planned",
            },
        )
        self.assertEqual(res.status_code, 302)
        self.assertEqual(UATCase.objects.filter(owner=self.a).count(), 1)


class AIEditionTests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user(username="ai_a", password="pass-123456")
        self.b = U.objects.create_user(username="ai_b", password="pass-123456")

    def test_ai_routes_require_login(self):
        for name in ["ai_workspace", "ai_customer", "ai_sales", "ai_copilot"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_customer_scoped_history(self):
        from .models import AIInteraction

        self.client.force_login(self.a)
        self.client.post(reverse("ai_customer"), {"message": "Срочно ошибка при входе"})
        self.assertEqual(
            AIInteraction.objects.filter(owner=self.a, mode="customer").count(), 1
        )
        self.client.force_login(self.b)
        self.assertNotContains(self.client.get(reverse("ai_customer")), "Срочно ошибка")

    def test_copilot_no_other_user_data(self):
        from crm.models import Client, Deal
        from .models import AIInteraction

        foreign_client = Client.objects.create(owner=self.a, name="Foreign client")
        Deal.objects.create(owner=self.a, client=foreign_client, title="Foreign deal")
        own_client = Client.objects.create(owner=self.b, name="Own client")
        Deal.objects.create(owner=self.b, client=own_client, title="Own deal")
        self.client.force_login(self.b)

        status = {
            "enabled": True,
            "available": True,
            "model": "test-model",
            "reason": "",
        }
        reply = {"message": {"content": "CRM answer from Qwen"}}
        with (
            patch("labs.ai_service.ollama_status", return_value=status),
            patch("labs.ai_views.ollama_status", return_value=status),
            patch(
                "labs.ai_service.urllib.request.urlopen",
                return_value=io.BytesIO(json.dumps(reply).encode()),
            ) as chat,
        ):
            result = self.client.post(
                reverse("ai_copilot"), {"question": "CRM deals", "mode": "crm"}
            )

        self.assertContains(result, "CRM answer from Qwen")
        prompt = json.loads(chat.call_args.args[0].data)["messages"][0]["content"]
        self.assertIn("Own deal", prompt)
        self.assertNotIn("Foreign deal", prompt)
        self.assertNotIn("Foreign client", prompt)
        self.assertEqual(AIInteraction.objects.get(owner=self.b).engine, "ollama")

    def test_copilot_general_question_uses_ollama(self):
        self.client.force_login(self.b)
        status = {
            "enabled": True,
            "available": True,
            "model": "test-model",
            "reason": "",
        }
        reply = {"message": {"content": "General answer from Qwen"}}
        question = "Why is the sky blue?"
        with (
            patch("labs.ai_service.ollama_status", return_value=status),
            patch("labs.ai_views.ollama_status", return_value=status),
            patch(
                "labs.ai_service.urllib.request.urlopen",
                return_value=io.BytesIO(json.dumps(reply).encode()),
            ) as chat,
            patch("labs.ai_service.copilot_context") as context,
        ):
            result = self.client.post(reverse("ai_copilot"), {"question": question})

        self.assertContains(result, "General answer from Qwen")
        request = chat.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(
            json.loads(request.data)["messages"][-1],
            {"role": "user", "content": question},
        )
        context.assert_not_called()

    def test_copilot_reports_unavailable_ollama(self):
        self.client.force_login(self.b)
        status = {
            "enabled": False,
            "available": False,
            "model": "test-model",
            "reason": "Ollama offline",
        }
        with (
            patch("labs.ai_service.ollama_status", return_value=status),
            patch("labs.ai_views.ollama_status", return_value=status),
            patch("labs.ai_service.urllib.request.urlopen") as chat,
        ):
            result = self.client.post(reverse("ai_copilot"), {"question": "CRM deals"})

        self.assertContains(result, "Ollama offline")
        chat.assert_not_called()

    def test_ai_history_delete_own_only(self):
        from .models import AIInteraction

        AIInteraction.objects.create(owner=self.a, mode="copilot", output_text="a")
        AIInteraction.objects.create(owner=self.b, mode="copilot", output_text="b")
        self.client.force_login(self.a)
        self.client.post(reverse("ai_history_clear"))
        self.assertEqual(AIInteraction.objects.filter(owner=self.a).count(), 0)
        self.assertEqual(AIInteraction.objects.filter(owner=self.b).count(), 1)

    def test_ai_pm_report(self):
        self.client.force_login(self.a)
        with patch("labs.ai_service.ollama_status", return_value={"enabled": False}):
            self.assertEqual(
                self.client.post(reverse("lab13_ai_generate")).status_code, 302
            )
        self.assertEqual(PMReport.objects.filter(owner=self.a).count(), 1)
