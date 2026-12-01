import json
from decimal import Decimal
from django.conf import settings
from django.http import Http404
from django import forms
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Exists, F, OuterRef
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from crm.templatetags.interface import label
from labs.ai_service import local_ollama
from .models import SupplyProduct, SupplyOffer, SupplyNeed, SharedDeal, DealHistory


class SupplyForm(forms.Form):
    name = forms.CharField(max_length=120)
    package = forms.CharField(max_length=60)
    quantity = forms.IntegerField(min_value=1, max_value=1000000)
    city = forms.CharField(max_length=100)
    date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, supplier=False, **kwargs):
        super().__init__(*args, **kwargs)
        labels = dict(name="Товар", package="Фасовка", quantity="Количество упаковок",
                      city="Город доставки", date="Первая дата доставки" if supplier else "Получить до")
        if supplier:
            self.fields["price"] = forms.DecimalField(min_value=Decimal("0.01"), max_digits=10, decimal_places=2)
            labels["price"] = "Цена упаковки, ₸"
        self.fields["name"].widget.attrs["list"] = "product-names"
        self.fields["package"].widget.attrs["list"] = "pack-sizes"
        for key, text in labels.items():
            self.fields[key].label = label(text)

    def clean_date(self):
        value = self.cleaned_data["date"]
        if value < timezone.localdate():
            raise forms.ValidationError(label("Выберите сегодняшнюю или будущую дату."))
        return value


def matches(need):
    return SupplyOffer.objects.filter(product__name=need.product.name, product__package_key=need.product.package_key, city=need.city,
        quantity__gte=need.quantity, available__lte=need.deadline).exclude(supplier=need.buyer)


@login_required
def market(request, supplier=False):
    form = SupplyForm(supplier=supplier)
    notice = ""
    if request.method == "POST":
        if not supplier and request.POST.get("action") == "draft":
            if not settings.MODEL_AI_ENABLED:
                raise Http404
            prompt = request.POST.get("description", "").strip()[:800]
            answer = local_ollama("Извлеки из текста JSON с полями name (товар), package (фасовка), quantity (число упаковок), city (город). Пропусти неизвестные поля. Только JSON. Текст: " + prompt, timeout=90) if prompt else None
            try:
                draft = json.loads((answer or "").strip().removeprefix("```json").removesuffix("```").strip())
            except ValueError:
                draft = None
            if isinstance(draft, dict):
                form = SupplyForm(initial={k: draft[k] for k in ("name","package","quantity","city") if isinstance(draft.get(k), (str,int))})
                notice = label("Проверьте черновик перед отправкой.")
            else:
                notice = label("Черновик недоступен. Заполните форму вручную.")
        else:
            form = SupplyForm(request.POST, supplier=supplier)
            if form.is_valid():
                data = form.cleaned_data
                product, _ = SupplyProduct.objects.get_or_create(name=data["name"].casefold(), package=data["package"].casefold())
                common = dict(product=product, quantity=data["quantity"], city=data["city"].casefold())
                if supplier:
                    SupplyOffer.objects.create(supplier=request.user, available=data["date"], unit_price=data["price"], **common)
                    return redirect("supplier_desk")
                SupplyNeed.objects.create(buyer=request.user, deadline=data["date"], **common)
                return redirect("supply_market")
    needs = SupplyNeed.objects.filter(buyer=request.user).select_related("product","deal","selected").order_by("-pk")
    offers = SupplyOffer.objects.filter(supplier=request.user).select_related("product").order_by("-pk")
    matching_needs = SupplyNeed.objects.filter(
        selected=None, deadline__gte=timezone.localdate()
    ).exclude(buyer=request.user).filter(Exists(offers.filter(
        product__name=OuterRef("product__name"), product__package_key=OuterRef("product__package_key"), city=OuterRef("city"),
        available__lte=OuterRef("deadline"), quantity__gte=OuterRef("quantity"),
    ))).select_related("product")
    incoming = SupplyNeed.objects.filter(selected__supplier=request.user).select_related("product","deal").order_by("-pk")
    return render(request, "collaboration/supplies.html", dict(supplier=supplier, form=form, notice=notice,
        products=SupplyProduct.objects.order_by("name").values_list("name", flat=True).distinct(),
        packages=SupplyProduct.objects.order_by("package").values_list("package", flat=True).distinct(),
        offers=offers, matching_needs=matching_needs, incoming=incoming, rows=[(n, [(o, o.unit_price * n.quantity) for o in matches(n).select_related("supplier").order_by("unit_price", "available", "pk")] if not n.selected_id else []) for n in needs] if not supplier else []))


@login_required
@require_POST
def select_offer(request, pk, offer_id):
    need = get_object_or_404(SupplyNeed, pk=pk, buyer=request.user, deal=None, deadline__gte=timezone.localdate())
    offer = get_object_or_404(matches(need), pk=offer_id)
    SupplyNeed.objects.filter(pk=pk, selected=None, deal=None).update(selected=offer)
    return redirect("supply_market")


@login_required
@require_POST
@transaction.atomic
def confirm(request, pk):
    need = get_object_or_404(SupplyNeed.objects.select_for_update(), pk=pk, selected__supplier=request.user)
    expected_offer = request.POST.get("offer_id")
    if expected_offer and expected_offer != str(need.selected_id):
        return redirect("supplier_desk")
    if need.deal_id:
        return redirect("collab_deal", pk=need.deal_id)
    offer = SupplyOffer.objects.select_for_update().get(pk=need.selected_id)
    if need.deadline < timezone.localdate() or not matches(need).filter(pk=offer.pk).exists():
        need.selected = None
        need.save(update_fields=["selected"])
        return redirect("supplier_desk")
    amount = offer.unit_price * need.quantity
    if amount > Decimal("9999999999.99"):
        return HttpResponseBadRequest(label("Сумма превышает лимит сделки."))
    if not SupplyOffer.objects.filter(pk=offer.pk, quantity__gte=need.quantity).update(quantity=F("quantity")-need.quantity):
        return redirect("supplier_desk")
    deal = SharedDeal.objects.create(title=str(need.product)[:180], description=f"{need.quantity} × {offer.unit_price} ₸ · {need.city}",
        amount=amount, deadline=need.deadline, side_a_user=need.buyer, side_b_user=request.user, created_by=need.buyer,
        a_approved=True, b_approved=True, status=SharedDeal.Status.ACTIVE)
    need.deal = deal
    need.save(update_fields=["deal"])
    DealHistory.objects.create(deal=deal, actor=request.user, event="supply_confirmed")
    return redirect("collab_deal", pk=deal.pk)


@login_required
@require_POST
def release(request, pk, offer_id, supplier=False):
    needs = SupplyNeed.objects.filter(pk=pk, selected_id=offer_id, deal_id=None)
    if supplier:
        needs = needs.filter(selected__supplier=request.user)
    else:
        needs = needs.filter(buyer=request.user)
    if not needs.update(selected=None):
        from django.http import Http404
        raise Http404
    return redirect("supplier_desk" if supplier else "supply_market")
