from django import forms
from django.contrib.auth import get_user_model
from .models import Company, CompanyMember, SharedDeal, TaskProposal, ChangeRequest


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ["name", "identifier"]


class DealForm(forms.ModelForm):
    side_a_username = forms.CharField(label="Ваш username (если лично)", required=False)
    side_b_username = forms.CharField(label="Username партнёра (если лично)", required=False)

    def __init__(self, *args, **kwargs):
        actor = kwargs.pop("actor")
        super().__init__(*args, **kwargs)
        from django.db.models import Q
        from .models import Company, CompanyMember
        self.fields["side_a_company"].queryset = Company.objects.filter(
            Q(owner=actor) | Q(members__user=actor, members__is_active=True,
                                   members__role=CompanyMember.Role.MANAGER)
        ).distinct()
        self.fields["side_b_company"].queryset = Company.objects.all()
        self.fields["side_a_user"].widget = forms.HiddenInput()
        self.fields["side_b_user"].widget = forms.HiddenInput()
        self.fields["side_a_user"].required = False
        self.fields["side_b_user"].required = False

    def clean(self):
        cleaned = super().clean()
        User = get_user_model()
        for side in ("a", "b"):
            name = (cleaned.get(f"side_{side}_username") or "").strip()
            company = cleaned.get(f"side_{side}_company")
            if bool(name) == bool(company):
                raise forms.ValidationError(f"Сторона {side.upper()}: заполните либо username, либо компанию.")
            if name:
                user = User.objects.filter(username=name, is_active=True).first()
                if user is None:
                    raise forms.ValidationError("Указанный пользователь не найден или не подтвердил email.")
                cleaned[f"side_{side}_user"] = user
        if cleaned.get("side_a_user") and cleaned.get("side_a_user") == cleaned.get("side_b_user"):
            raise forms.ValidationError("Нельзя заключать сделку с самим собой.")
        return cleaned

    def save(self, commit=True):
        deal = super().save(commit=False)
        deal.side_a_user = self.cleaned_data.get("side_a_user")
        deal.side_b_user = self.cleaned_data.get("side_b_user")
        if commit:
            deal.save()
        return deal

    class Meta:
        model = SharedDeal
        fields = ["title", "description", "amount", "deadline", "side_a_user", "side_a_company", "side_b_user", "side_b_company"]
        widgets = {"deadline": forms.DateInput(attrs={"type": "date"})}


class TaskProposalForm(forms.ModelForm):
    class Meta:
        model = TaskProposal
        fields = ["title", "description"]


class ChangeRequestForm(forms.ModelForm):
    class Meta:
        model = ChangeRequest
        fields = ["explanation", "proposed_amount", "proposed_deadline"]
        widgets = {"proposed_deadline": forms.DateInput(attrs={"type": "date"})}


class MemberAddForm(forms.Form):
    username = forms.CharField(label="Username зарегистрированного сотрудника", max_length=150)
    role = forms.ChoiceField(label="Роль", choices=CompanyMember.Role.choices)
    can_approve_changes = forms.BooleanField(label="Разрешить существенные согласования", required=False)


class ProjectManagerForm(forms.Form):
    manager_username = forms.CharField(label="Username нового PM", max_length=150)
    deputy_username = forms.CharField(label="Username заместителя (необязательно)", max_length=150, required=False)
