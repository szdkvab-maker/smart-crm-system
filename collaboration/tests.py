from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from .models import Company, CompanyMember, SharedDeal, SharedProject, ChangeRequest, TaskProposal


class CollaborationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.a = User.objects.create_user(username='party_a', password='ExamplePass459!')
        self.b = User.objects.create_user(username='party_b', password='ExamplePass459!')
        self.c = User.objects.create_user(username='outsider', password='ExamplePass459!')
        self.company = Company.objects.create(owner=self.a, name='Agency')
        self.deal = SharedDeal.objects.create(title='Website', side_a_company=self.company,
            side_b_user=self.b, created_by=self.a, a_approved=True, amount=Decimal('50000.00'))

    def test_company_unverified_by_default(self):
        self.assertFalse(self.company.is_verified)

    def test_no_foreign_deal_access(self):
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(reverse('collab_deal', args=[self.deal.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('collab_deal_approve', args=[self.deal.pk])).status_code, 404)

    def test_two_sided_deal_approval(self):
        self.client.force_login(self.b)
        self.client.post(reverse('collab_deal_approve', args=[self.deal.pk]))
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.status, SharedDeal.Status.ACTIVE)
        self.assertTrue(self.deal.a_approved and self.deal.b_approved)

    def test_change_requires_both_sides_and_tracks_version(self):
        self.deal.status = SharedDeal.Status.ACTIVE
        self.deal.b_approved = True
        self.deal.save()
        change = ChangeRequest.objects.create(deal=self.deal, author=self.b,
            explanation='Additional scope', proposed_amount=Decimal('55000.00'))
        self.client.force_login(self.b)
        self.client.post(reverse('collab_change_approve', args=[change.pk]))
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.amount, Decimal('50000.00'))
        self.client.force_login(self.a)
        self.client.post(reverse('collab_change_approve', args=[change.pk]))
        self.deal.refresh_from_db()
        change.refresh_from_db()
        self.assertEqual(self.deal.amount, Decimal('55000.00'))
        self.assertEqual(self.deal.version, 2)
        self.assertEqual(change.status, ChangeRequest.Status.APPROVED)

    def test_employee_cannot_approve_company_terms(self):
        CompanyMember.objects.create(company=self.company, user=self.c, role='employee')
        self.client.force_login(self.c)
        self.assertEqual(self.client.post(reverse('collab_deal_approve', args=[self.deal.pk])).status_code, 404)

    def test_pm_without_delegation_cannot_approve(self):
        CompanyMember.objects.create(company=self.company, user=self.c, role='manager', can_approve_changes=False)
        self.client.force_login(self.c)
        self.assertEqual(self.client.post(reverse('collab_deal_approve', args=[self.deal.pk])).status_code, 404)

    def test_only_pm_approves_task_request(self):
        self.deal.status = SharedDeal.Status.ACTIVE
        self.deal.b_approved = True
        self.deal.save()
        project = SharedProject.objects.create(deal=self.deal, manager=self.a)
        task = TaskProposal.objects.create(project=project, author=self.b, title='Add page')
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(reverse('collab_task_review', args=[task.pk, 'approve'])).status_code, 404)
        self.client.force_login(self.a)
        review = reverse('collab_task_review', args=[task.pk, 'approve'])
        self.client.post(review, {'assignee': self.c.username})
        task.refresh_from_db()
        self.assertEqual(task.status, TaskProposal.Status.PENDING)
        self.client.post(review, {'assignee': self.b.username})
        task.refresh_from_db()
        self.assertEqual(task.assignee, self.b)
        start = reverse('collab_task_advance', args=[task.pk, 'start'])
        finish = reverse('collab_task_advance', args=[task.pk, 'finish'])
        self.assertEqual(self.client.post(start).status_code, 404)
        self.client.force_login(self.b)
        self.client.post(finish)
        task.refresh_from_db()
        self.assertEqual(task.status, TaskProposal.Status.APPROVED)
        self.client.post(start)
        task.refresh_from_db()
        self.assertEqual(task.status, TaskProposal.Status.IN_PROGRESS)
        self.client.post(finish)
        self.client.force_login(self.a)
        self.assertContains(self.client.get(reverse('collab_materials', args=[task.pk])), 'Выполнена')

    def test_cannot_propose_deal_on_behalf_of_another_person(self):
        self.client.force_login(self.c)
        response = self.client.post(reverse('collab_deal_create'), {
            'title': 'Wrong', 'amount': '500', 'side_a_username': self.a.username,
            'side_b_username': self.b.username,
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(SharedDeal.objects.filter(title='Wrong').exists())

    def test_reject_change_preserves_terms(self):
        change = ChangeRequest.objects.create(deal=self.deal, author=self.a, proposed_amount=1, a_approved=True)
        url = reverse("collab_change_reject", args=[change.pk])
        self.client.force_login(self.c)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertEqual(self.client.post(reverse("collab_change_approve", args=[change.pk])).status_code, 404)
        self.deal.refresh_from_db()
        change.refresh_from_db()
        self.assertEqual(change.status, ChangeRequest.Status.REJECTED)
        self.assertEqual(self.deal.version, 1)
        self.assertEqual(self.deal.amount, Decimal("50000"))
        self.assertEqual(self.deal.history.get(event="change_rejected").actor, self.b)

    def test_materials_folder_and_access(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        project = SharedProject.objects.create(deal=self.deal, manager=self.a)
        task = TaskProposal.objects.create(project=project, author=self.a, title="QA")
        url = reverse("collab_materials", args=[task.pk])
        self.client.force_login(self.c)
        self.assertEqual(self.client.post(url).status_code, 404)
        membership = CompanyMember.objects.create(company=self.company, user=self.c, role="employee")
        self.assertContains(self.client.get(reverse("collab_home")), url)
        self.assertEqual(self.client.get(reverse("collab_deal", args=[self.deal.pk])).status_code, 404)
        self.client.post(url, {"folder": [SimpleUploadedFile("a.txt", b"a"), SimpleUploadedFile("b.txt", b"b")],
                               "relative_name": ["docs/a.txt", "docs/sub/b.txt"]})
        item = task.materials.get(name="docs/sub/b.txt")
        self.assertEqual(task.materials.count(), 2)
        download = reverse("collab_material_download", args=[item.pk])
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(download).content, b"b")
        self.client.post(url, {"files": SimpleUploadedFile("note.txt", b"note")})
        self.assertEqual(task.materials.count(), 3)
        membership.is_active = False
        membership.save()
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(download).status_code, 404)

class SupplyFlowTests(TestCase):
    def test_match_select_and_confirm_once(self):
        from .models import SupplyOffer, SupplyNeed
        from datetime import timedelta
        from django.utils import timezone
        buyer = get_user_model().objects.create_user("store")
        supplier = get_user_model().objects.create_user("supplier")
        fields = dict(name="Milk", package="1 L", quantity=50, city="Almaty",
                      date=(timezone.localdate()+timedelta(days=2)).isoformat())
        self.client.force_login(supplier)
        self.client.post(reverse("supplier_desk"), dict(fields, price="400"))
        offer = SupplyOffer.objects.get()
        self.client.force_login(buyer)
        self.client.post(reverse("supply_market"), dict(fields, quantity=20))
        need = SupplyNeed.objects.get()
        select = reverse("supply_select", args=[need.pk, offer.pk])
        self.assertContains(self.client.get(reverse("supply_market")), select)
        self.client.post(select)
        confirm = reverse("supply_confirm", args=[need.pk])
        self.assertEqual(self.client.post(confirm).status_code, 404)
        self.client.force_login(supplier)
        self.client.post(confirm)
        self.client.post(confirm)
        offer.refresh_from_db()
        self.assertEqual(offer.quantity, 30)
        self.assertEqual(SharedDeal.objects.get().amount, 8000)
        for code, heading in [("kk","Жеткізуші кабинеті"),("en","Supplier workspace"),("ru","Кабинет поставщика")]:
            self.client.post("/i18n/setlang/", {"language":code,"next":reverse("supplier_desk")})
            self.assertContains(self.client.get(reverse("supplier_desk")), heading)

    def test_pack_sizes_comparison_and_release(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import SupplyOffer, SupplyNeed
        from .packaging import package_key
        from .supplies import matches
        self.assertEqual(package_key("0,5 кг"), package_key("500 граммов"))
        self.assertEqual(package_key("1 литр"), package_key("1000 мл"))
        buyer = get_user_model().objects.create_user("buyer")
        supplier = get_user_model().objects.create_user("seller")
        outsider = get_user_model().objects.create_user("other-store")
        fields = dict(name="Milk", quantity=50, city="Almaty", date=(timezone.localdate()+timedelta(days=3)).isoformat())
        self.client.force_login(supplier)
        for pack in ("1 л","500 мл"):
            self.client.post(reverse("supplier_desk"), dict(fields, package=pack, price=400))
        offer = SupplyOffer.objects.get(product__package="1 л")
        self.client.force_login(buyer)
        self.client.post(reverse("supply_market"), dict(fields, package="1 литр", quantity=20))
        need = SupplyNeed.objects.get()
        self.assertEqual(list(matches(need)), [offer])
        response = self.client.get(reverse("supply_market"))
        self.assertEqual(response.context["rows"][0][1][0][1], Decimal("8000"))
        select = reverse("supply_select", args=[need.pk, offer.pk])
        cancel = reverse("supply_cancel", args=[need.pk, offer.pk])
        decline = reverse("supply_decline", args=[need.pk, offer.pk])
        self.client.post(select)
        self.client.force_login(outsider)
        self.assertEqual(self.client.post(cancel).status_code, 404)
        self.assertEqual(self.client.post(decline).status_code, 404)
        self.client.force_login(buyer)
        self.assertEqual(self.client.post(cancel).status_code, 302)
        self.client.post(select)
        self.client.force_login(supplier)
        self.assertEqual(self.client.post(decline).status_code, 302)
        need.refresh_from_db()
        offer.refresh_from_db()
        self.assertIsNone(need.selected_id)
        self.assertEqual(offer.quantity, 50)
        self.assertFalse(SharedDeal.objects.exists())

    def test_responsible_employee_can_read_supply_deal(self):
        from django.utils import timezone
        from crm.models import Client, ClientPortalProfile
        from .models import SupplyNeed, SupplyProduct
        User = get_user_model()
        buyer, seller, employee, other = [User.objects.create_user(n) for n in ("shop", "seller", "employee", "other")]
        card = Client.objects.create(owner=employee, name="Shop")
        ClientPortalProfile.objects.create(user=buyer, client=card)
        deal = SharedDeal.objects.create(title="Supply contract", side_a_user=buyer, side_b_user=seller, created_by=buyer)
        product = SupplyProduct.objects.create(name="Milk", package="1 L")
        SupplyNeed.objects.create(buyer=buyer, product=product, quantity=1, city="City", deadline=timezone.localdate(), deal=deal)
        detail = reverse("collab_deal", args=[deal.pk])
        for actor in (buyer, seller, employee):
            self.client.force_login(actor)
            self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertContains(self.client.get("/deals/?scope=shared"), detail)
        self.assertEqual(self.client.post(reverse("collab_deal_approve", args=[deal.pk])).status_code, 404)
        self.client.force_login(other)
        self.assertNotContains(self.client.get("/deals/?scope=shared"), detail)
        self.assertEqual(self.client.get(detail).status_code, 404)
        card.owner = other
        card.save()
        self.client.force_login(employee)
        self.assertEqual(self.client.get(detail).status_code, 404)

    @override_settings(MODEL_AI_ENABLED=False)
    def test_deployed_market_without_model(self):
        from unittest.mock import patch
        from .models import SupplyNeed
        self.client.force_login(get_user_model().objects.create_user("deployed-store"))
        self.assertNotContains(self.client.get(reverse("supply_market")), 'value="draft"')
        self.assertEqual(self.client.get(reverse("ai_copilot")).status_code, 404)
        self.assertEqual(self.client.get(reverse("lab13_pm")).status_code, 200)
        with patch("collaboration.supplies.local_ollama") as model:
            self.assertEqual(self.client.post(reverse("supply_market"), {"action":"draft"}).status_code, 404)
            self.client.post(reverse("supply_market"), dict(name="Milk",package="1 l",city="City",date="2099-01-01",quantity=2))
            self.assertTrue(SupplyNeed.objects.filter(buyer__username="deployed-store").exists())
            model.assert_not_called()
