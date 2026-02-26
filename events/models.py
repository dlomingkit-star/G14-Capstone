from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


# events/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Event(models.Model):
    CATEGORY_CHOICES = [
        ('Health and Wellness Programs', 'Health and Wellness Programs'),
        ('Youth Development and Education', 'Youth Development and Education'),
        ('Community Safety and Disaster Preparedness', 'Community Safety and Disaster Preparedness'),
        ('Environmental and Sustainability Initiatives', 'Environmental and Sustainability Initiatives'),
        ('Livelihood and Economic Empowerment', 'Livelihood and Economic Empowerment'),
        ('Cultural and Recreational Activities', 'Cultural and Recreational Activities'),
        ('Governance and Civic Engagement', 'Governance and Civic Engagement'),
        ('Other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('Upcoming', 'Upcoming'),
        ('Ongoing', 'Ongoing'),
        ('Completed', 'Completed'),
    ]

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    assigned_staff = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Upcoming')

    def update_status(self):
        today = timezone.now().date()

        if self.start_date > today:
            self.status = "Upcoming"
        elif self.start_date <= today <= self.end_date:
            self.status = "Ongoing"
        else:
            self.status = "Completed"


    def save(self, *args, **kwargs):
        self.update_status()  # ensures status always correct
        super().save(*args, **kwargs)
        
    def __str__(self):
        return self.title
   

    
    
    def update_status(self, new_status=None):
        """Manually update status if needed"""
        if new_status in dict(self.STATUS_CHOICES):
            self.status = new_status
            self.save(update_fields=['status'])


def proposal_upload_path(instance, filename):
    """Store proposal files in 'proposals/user_<id>/' with original or custom name"""
    user_id = instance.submitted_by.id if instance.submitted_by else 'anonymous'
    return f'proposals/user_{user_id}/{filename}'


from django.db import models
from django.contrib.auth.models import User

class Proposal(models.Model):
    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    CATEGORY_CHOICES = [
        ('Health and Wellness Programs', 'Health and Wellness Programs'),
        ('Youth Development and Education', 'Youth Development and Education'),
        ('Community Safety and Disaster Preparedness', 'Community Safety and Disaster Preparedness'),
        ('Environmental and Sustainability Initiatives', 'Environmental and Sustainability Initiatives'),
        ('Livelihood and Economic Empowerment', 'Livelihood and Economic Empowerment'),
        ('Cultural and Recreational Activities', 'Cultural and Recreational Activities'),
        ('Governance and Civic Engagement', 'Governance and Civic Engagement'),
        ('Other', 'Other'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES)

    submitted_by = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name="user_proposals"
    )
    date_submitted = models.DateTimeField(auto_now_add=True)
    approved_date = models.DateTimeField(blank=True, null=True)  # optional approved date
    attachment = models.FileField(upload_to='proposals/user_%Y_%m_%d/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Pending")
    admin_comments = models.TextField(blank=True, null=True)
    seen = models.BooleanField(default=False)

    def __str__(self):
        return self.title
    
    
    
def liquidation_upload_path(instance, filename):
    return f'liquidations/user_{instance.submitted_by.id}/{filename}'



def liquidation_upload_path(instance, filename):
    return f"liquidations/{instance.submitted_by.username}/{filename}"


class Liquidation(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )

    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    attachment = models.FileField(upload_to='liquidations/user_%Y/%m/%d/', blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=[('Pending', 'Pending'), ('Approved', 'Approved'), ('Rejected', 'Rejected')],
        default='Pending'
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)
    admin_comments = models.TextField(blank=True, null=True)  


CATEGORY_CHOICES = [
    ('Health and Wellness Programs', 'Health and Wellness Programs'),
    ('Youth Development and Education', 'Youth Development and Education'),
    ('Community Safety and Disaster Preparedness', 'Community Safety and Disaster Preparedness'),
    ('Environmental and Sustainability Initiatives', 'Environmental and Sustainability Initiatives'),
    ('Livelihood and Economic Empowerment', 'Livelihood and Economic Empowerment'),
    ('Cultural and Recreational Activities', 'Cultural and Recreational Activities'),
    ('Governance and Civic Engagement', 'Governance and Civic Engagement'),
    ('Other', 'Other'),
]

class BudgetAllocation(models.Model):
    event = models.ForeignKey(
        'Event',  # Reference to the Event model
        on_delete=models.CASCADE,
        related_name="allocations"
    )
    category = models.CharField(max_length=100, choices=CATEGORY_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    assigned_staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    date_allocated = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.event} - {self.category} - {self.amount}"
    


class BudgetTracking(models.Model):
    allocation = models.ForeignKey("BudgetAllocation", on_delete=models.CASCADE, related_name="trackings")
    description = models.CharField(max_length=255)
    amount_spent = models.DecimalField(max_digits=12, decimal_places=2)
    date_spent = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.allocation.event} - {self.description} ({self.amount_spent})"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    proposal = models.ForeignKey('Proposal', on_delete=models.CASCADE, blank=True, null=True)
    liquidation = models.ForeignKey('Liquidation', on_delete=models.CASCADE, blank=True, null=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.user.username}"