from django import forms
from .models import UATCase,Incident,PMReport
class UATForm(forms.ModelForm):
    class Meta:
        model=UATCase
        fields=['title','steps','expected','actual','status']
        widgets={'steps':forms.Textarea(attrs={'rows':3}),'expected':forms.Textarea(attrs={'rows':3}),'actual':forms.Textarea(attrs={'rows':3})}
class IncidentForm(forms.ModelForm):
    class Meta:
        model=Incident
        fields=['title','impact','timeline','contributing_factors','what_worked','actions','resolved']
        widgets={k:forms.Textarea(attrs={'rows':3}) for k in ['impact','timeline','contributing_factors','what_worked','actions']}
class ReportReviewForm(forms.ModelForm):
    class Meta:
        model=PMReport
        fields=['checked','corrections','review_minutes']
        widgets={'corrections':forms.Textarea(attrs={'rows':3})}
