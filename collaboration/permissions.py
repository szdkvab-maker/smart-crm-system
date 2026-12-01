from .models import Company, CompanyMember


def can_represent(user, *, person=None, company=None, approval=False):
    if not user.is_authenticated or not user.is_active:
        return False
    if person is not None:
        return person.pk == user.pk
    if company is None:
        return False
    if company.owner_id == user.pk:
        return True
    return CompanyMember.objects.filter(
        company=company, user=user, is_active=True, role=CompanyMember.Role.MANAGER,
        **({"can_approve_changes": True} if approval else {}),
    ).exists()


def deal_side(user, deal, approval=False):
    if can_represent(user, person=deal.side_a_user, company=deal.side_a_company, approval=approval):
        return "a"
    if can_represent(user, person=deal.side_b_user, company=deal.side_b_company, approval=approval):
        return "b"
    return None


def can_view_deal(user, deal):
    if deal_side(user, deal):
        return True
    companies = [c.pk for c in (deal.side_a_company, deal.side_b_company) if c is not None]
    return False  # Employees do not see shared contracts by default; explicit project membership comes later.
