from django import forms
from django.contrib.auth.models import User
from .models import Event, Liquidation
from events.models import Proposal


class EventForm(forms.ModelForm):
    assigned_staff = forms.ModelChoiceField(
        queryset=User.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Assigned Staff",
        empty_label="Select Staff",
        required=True
    )

    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=True
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        required=True
    )

    title = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        required=True
    )

    category = forms.ChoiceField(
        choices=Event.CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_staff'].label_from_instance = lambda obj: f"{obj.first_name} {obj.last_name}"

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_date')
        end = cleaned_data.get('end_date')
        if start and end and start > end:
            self.add_error('end_date', 'End date must be after start date.')

    class Meta:
        model = Event
        fields = ['title', 'category', 'assigned_staff', 'start_date', 'end_date']


class ProposalForm(forms.ModelForm):
    attachment_name = forms.CharField(
        max_length=255,
        required=False,
        help_text="You can rename the file before submission"
    )

    class Meta:
        model = Proposal
        fields = ['title', 'description', 'category', 'attachment']

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment:
            valid_extensions = ['.pdf', '.doc', '.docx', '.txt']
            import os
            ext = os.path.splitext(attachment.name)[1].lower()
            if ext not in valid_extensions:
                raise forms.ValidationError("Only PDF, Word (.doc, .docx), or text files are allowed.")
        return attachment

    def save(self, commit=True, user=None):
        if user is None:
            raise ValueError("You must pass the logged-in user when saving the proposal.")

        instance = super().save(commit=False)
        instance.submitted_by = user
        instance.status = "Pending"

        attachment_name = self.cleaned_data.get("attachment_name")
        if attachment_name and instance.attachment:
            ext = instance.attachment.name.split('.')[-1]
            instance.attachment.name = f"{attachment_name}.{ext}"

        if commit:
            instance.save()
        return instance


class LiquidationForm(forms.ModelForm):
    class Meta:
        model = Liquidation
        fields = ['category', 'amount', 'attachment', 'notes']  # removed 'event'
        widgets = {
            'amount': forms.NumberInput(attrs={'placeholder': 'Enter total amount spent'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Optional notes about expenses'}),
        }
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            # Show only events assigned to this user
            self.fields['event'].queryset = Event.objects.filter(assigned_staff=user)



from .models import BudgetAllocation, CATEGORY_CHOICES
# forms.py
from django import forms
from .models import BudgetAllocation, Event
from django.contrib.auth.models import User

class BudgetAllocationForm(forms.ModelForm):
    class Meta:
        model = BudgetAllocation
        fields = ['event', 'category', 'amount', 'assigned_staff']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Initially, assigned_staff is empty
        self.fields['assigned_staff'].queryset = User.objects.none()
        self.fields['assigned_staff'].required = False

        # If form has an event selected, populate assigned_staff accordingly
        if 'event' in self.data:
            try:
                event_id = int(self.data.get('event'))
                event = Event.objects.get(id=event_id)
                if event.assigned_staff:
                    self.fields['assigned_staff'].queryset = User.objects.filter(pk=event.assigned_staff.pk)
                else:
                    self.fields['assigned_staff'].queryset = User.objects.filter(is_active=True)
            except (ValueError, Event.DoesNotExist):
                pass
        elif self.instance.pk:
            # For edit form: pre-populate assigned_staff based on saved instance
            if self.instance.event and self.instance.event.assigned_staff:
                self.fields['assigned_staff'].queryset = User.objects.filter(pk=self.instance.event.assigned_staff.pk)
            else:
                self.fields['assigned_staff'].queryset = User.objects.filter(is_active=True)





from .models import BudgetTracking
class BudgetTrackingForm(forms.ModelForm):
    allocation = forms.ModelChoiceField(
        queryset=BudgetAllocation.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
        label="Allocation (Event – Category – Staff – Date)"
    )
    amount_spent = forms.DecimalField(
        max_digits=12, decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        required=True,
        label="Amount Spent"
    )

    class Meta:
        model = BudgetTracking
        fields = ["allocation", "amount_spent"]