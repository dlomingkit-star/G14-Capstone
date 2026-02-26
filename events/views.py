from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Event
from .forms import EventForm
from datetime import datetime
from events.models import Proposal
from events.forms import ProposalForm
from django.utils import timezone
from .models import Liquidation
from .forms import LiquidationForm
from datetime import date


# Show all events table
@login_required
def all_events(request):
    events = Event.objects.all().order_by('start_date')
    return render(request, "events/all_events.html", {"events": events})

# Add Event
@login_required
def add_event(request):
    if request.method == "POST":
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.update_status()
            event.save()
            messages.success(request, "Event added successfully!")
            return redirect("admin_dashboard")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = EventForm()
    return render(request, "events/add_event.html", {"form": form})

# Edit Event via Modal
@login_required
def edit_event_modal(request):
    if request.method == "POST":
        event_id = request.POST.get("event_id")
        event = get_object_or_404(Event, id=event_id)

        event.title = request.POST.get("title")
        event.category = request.POST.get("category")

        # Convert string to date
        start_str = request.POST.get("start_date")
        end_str = request.POST.get("end_date")
        event.start_date = datetime.strptime(start_str, "%Y-%m-%d").date()
        event.end_date = datetime.strptime(end_str, "%Y-%m-%d").date()

        assigned_staff_id = request.POST.get("assigned_staff")
        if assigned_staff_id:
            event.assigned_staff_id = assigned_staff_id
        else:
            event.assigned_staff = None

        # Determine status automatically
        today = date.today()
        if event.end_date < today:
            event.status = "Completed"
        elif event.start_date <= today <= event.end_date:
            event.status = "Ongoing"
        elif event.start_date > today:
            event.status = "Upcoming"

        event.save()
        messages.success(request, "Event updated successfully.")
        return redirect("admin_dashboard")
    else:
        messages.error(request, "Invalid request method.")
        return redirect("admin_dashboard")
    

@login_required
def mark_completed(request, event_id):
    # Only allow staff or superuser
    if not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, "Access denied.")
        return redirect("signin_request")

    event = get_object_or_404(Event, id=event_id)

    if event.status != "Completed":
        # Keep assigned staff intact
        event.status = "Completed"
        event.save(update_fields=["status"])  # only update status, keep other fields
        messages.success(request, f"Event '{event.title}' has been marked as Completed.")
    else:
        messages.info(request, f"Event '{event.title}' is already Completed.")

    return redirect("admin_dashboard")
    
# Delete Event
@login_required
def delete_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == "POST":
        event.delete()
        messages.success(request, "Event deleted successfully!")
        return redirect("admin_dashboard")
    return render(request, "events/delete_event.html", {"event": event})


@login_required
def submit_proposal(request):
    if request.method == "POST":
        form = ProposalForm(request.POST, request.FILES)
        if form.is_valid():
            # Pass the logged-in user here!
            form.save(user=request.user)
            messages.success(request, "Proposal submitted successfully! Pending admin approval.")
            return redirect("user_dashboard")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ProposalForm()

    return render(request, "authentication/submit_proposal.html", {"form": form})



@login_required
def approve_proposal(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)
    proposal.status = "Approved"
    proposal.approved_date = timezone.now()  # set approval date
    proposal.save()
    messages.success(request, f"Proposal '{proposal.title}' has been approved.")
    return redirect("admin_dashboard")

@login_required
def reject_proposal(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)
    proposal.status = "Rejected"
    proposal.save()
    messages.success(request, f"Proposal '{proposal.title}' has been rejected.")
    return redirect("admin_dashboard")

@login_required
def delete_proposal(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)
    if request.method == "POST":
        proposal.delete()
        messages.success(request, f"Proposal '{proposal.title}' has been deleted.")
        return redirect("admin_dashboard")
    return render(request, "events/confirm_delete_proposal.html", {"proposal": proposal})



@login_required
def submit_liquidation(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == "POST":
        form = LiquidationForm(request.POST, request.FILES)
        if form.is_valid():
            liq = form.save(commit=False)
            liq.event = event
            liq.submitted_by = request.user
            liq.category = event.category
            liq.status = 'Pending'  # always pending on submission
            liq.save()
            messages.success(request, "Liquidation submitted successfully and awaiting admin approval.")
            return redirect("user_dashboard")
    else:
        form = LiquidationForm(initial={'category': event.category})

    return render(request, "authentication/submit_liquidation.html", {"form": form, "event": event})

@login_required
def review_liquidation(request, liq_id, action=None):
    liquidation = get_object_or_404(Liquidation, id=liq_id)

    if request.method == "POST":
        comments = request.POST.get("comments", "")
        action = request.POST.get("action")  # approve / reject

        if action == "approve":
            liquidation.status = "Approved"
            liquidation.admin_comments = comments
            liquidation.save()
            messages.success(request, f"Liquidation for '{liquidation.event.title}' approved successfully.")

        elif action == "reject":
            liquidation.status = "Rejected"
            liquidation.admin_comments = comments
            liquidation.save()
            messages.warning(request, f"Liquidation for '{liquidation.event.title}' rejected.")

        return redirect("admin_dashboard")

    # GET → show review form
    return render(request, "authentication/review_liquidation.html", {
        "liquidation": liquidation,
    })



@login_required
def pending_liquidations(request):
    liquidations = Liquidation.objects.all().order_by('-submitted_at')
    return render(request, 'events/pending_liquidations.html', {'liquidations': liquidations})

@login_required
def approve_liquidation(request, liquidation_id):
    liq = get_object_or_404(Liquidation, id=liquidation_id)
    liq.status = "Approved"
    liq.save()
    messages.success(request, f"Liquidation for '{liq.event.title}' approved.")
    return redirect('admin_dashboard')

@login_required
def reject_liquidation(request, liquidation_id):
    liq = get_object_or_404(Liquidation, id=liquidation_id)
    liq.status = "Rejected"
    liq.save()
    messages.success(request, f"Liquidation for '{liq.event.title}' rejected.")
    return redirect('admin_dashboard')

@login_required
def delete_liquidation(request, liq_id):
    liq = get_object_or_404(Liquidation, id=liq_id)
    liq.delete()
    messages.success(request, f"Liquidation for '{liq.event.title}' has been deleted.")
    return redirect('admin_dashboard')


@login_required
def user_dashboard(request):
    user_events = Event.objects.filter(assigned_staff=request.user)

    events_data = []
    for event in user_events:
        liquidation = Liquidation.objects.filter(event=event, submitted_by=request.user).first()
        events_data.append({
            "event": event,
            "liquidation": liquidation
        })

    return render(request, "authentication/user_dashboard.html", {"events_data": events_data})


from .forms import BudgetAllocationForm
from .models import BudgetAllocation

@login_required
def add_allocation(request):
    if request.method == "POST":
        form = BudgetAllocationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("admin_dashboard")
    else:
        form = BudgetAllocationForm()
        # Show only active users, order by last name, and display full name
        form.fields['assigned_staff'].queryset = User.objects.filter(is_active=True).order_by('last_name', 'first_name')
        form.fields['assigned_staff'].label_from_instance = lambda obj: f"{obj.first_name} {obj.last_name}"

    return render(request, "authentication/add_allocation.html", {"form": form})




@login_required
def edit_allocation(request, allocation_id):
    allocation = get_object_or_404(BudgetAllocation, id=allocation_id)

    if request.method == 'POST':
        form = BudgetAllocationForm(request.POST, instance=allocation)
        if form.is_valid():
            form.save()
            messages.success(request, "Budget allocation updated successfully!")
            return redirect('admin_dashboard')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = BudgetAllocationForm(instance=allocation)
        form.fields['assigned_staff'].queryset = User.objects.filter(is_active=True).order_by('last_name', 'first_name')
        form.fields['assigned_staff'].label_from_instance = lambda obj: f"{obj.first_name} {obj.last_name}"

    return render(request, 'authentication/edit_allocation.html', {
        'form': form,
        'allocation': allocation
    })


@login_required
def delete_allocation(request, pk):
    allocation = get_object_or_404(BudgetAllocation, pk=pk)
    allocation.delete()
    messages.success(request, "Allocation deleted successfully!")
    return redirect('admin_dashboard')




from .forms import BudgetAllocationForm, BudgetTrackingForm
from .models import BudgetAllocation, BudgetTracking
def add_budget_tracking(request):
    if request.method == "POST":
        form = BudgetTrackingForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Budget tracking added successfully.")
            return redirect("admin_dashboard")
    else:
        form = BudgetTrackingForm()
    return render(request, "authentication/add_budget_tracking.html", {"form": form})


def edit_budget_tracking(request, pk):
    tracking = get_object_or_404(BudgetTracking, pk=pk)
    if request.method == "POST":
        form = BudgetTrackingForm(request.POST, instance=tracking)
        if form.is_valid():
            form.save()
            messages.success(request, "Budget tracking updated successfully.")
            return redirect("admin_dashboard")
    else:
        form = BudgetTrackingForm(instance=tracking)
    return render(request, "authentication/edit_budget_tracking.html", {"form": form})


def delete_budget_tracking(request, pk):
    tracking = get_object_or_404(BudgetTracking, pk=pk)
    tracking.delete()
    messages.success(request, "Budget tracking deleted successfully.")
    return redirect("admin_dashboard")

from django.db.models import Sum

@login_required
def budget_utilization_report(request):
    selected_month = request.GET.get("month")
    selected_year = request.GET.get("year")

    # Generate months and years for dropdowns
    months = [{"value": i, "name": datetime(2000, i, 1).strftime("%B")} for i in range(1, 13)]
    current_year = datetime.now().year
    years = list(range(2020, current_year + 1))

    # Determine selected month name
    selected_month_name = None
    if selected_month:
        try:
            selected_month_int = int(selected_month)
            selected_month_name = datetime(2000, selected_month_int, 1).strftime("%B")
        except ValueError:
            selected_month_name = None

    # Prepare report_data
    report_data = []
    allocations = BudgetAllocation.objects.all()
    for alloc in allocations:
        trackings = alloc.trackings.all()
        if selected_month:
            trackings = trackings.filter(date_spent__month=int(selected_month))
        if selected_year:
            trackings = trackings.filter(date_spent__year=int(selected_year))
        if not trackings.exists():
            continue

        spent = trackings.aggregate(total=Sum("amount_spent"))["total"] or 0
        remaining = alloc.amount - spent
        utilization = (spent / alloc.amount * 100) if alloc.amount > 0 else 0
        dates = [t.date_spent for t in trackings]

        report_data.append({
            "event": alloc.event,
            "category": alloc.category,
            "allocated": alloc.amount,
            "spent": spent,
            "remaining": remaining,
            "utilization": round(utilization, 2),
            "dates": dates,
        })

    context = {
        "report_data": report_data,
        "selected_month": selected_month,
        "selected_month_name": selected_month_name,
        "selected_year": selected_year,
        "months": months,
        "years": years,
    }
    return render(request, "authentication/budget_utilization_report.html", context)

from django.http import HttpResponse
from xhtml2pdf import pisa
from django.db.models import Sum
from .models import BudgetAllocation  # adjust import as 
from django.template.loader import get_template

@login_required
def export_budget_utilization_pdf(request):
    selected_month = request.GET.get("month")
    selected_year = request.GET.get("year")

    allocations = BudgetAllocation.objects.all()
    report_data = []

    for alloc in allocations:
        trackings = alloc.trackings.all()

        # Apply filters safely
        if selected_month and selected_month.isdigit():
            trackings = trackings.filter(date_spent__month=int(selected_month))
        if selected_year and selected_year.isdigit():
            trackings = trackings.filter(date_spent__year=int(selected_year))

        # Skip allocation if no tracking data after filtering
        if not trackings.exists():
            continue

        spent = trackings.aggregate(total=Sum("amount_spent"))["total"] or 0
        remaining = alloc.amount - spent
        utilization = (spent / alloc.amount * 100) if alloc.amount > 0 else 0

        report_data.append({
            "event": alloc.event,
            "category": alloc.category,
            "allocated": alloc.amount,
            "spent": spent,
            "remaining": remaining,
            "utilization": round(utilization, 2),
        })

    # Render HTML template
    template_path = 'authentication/budget_utilization_pdf.html'
    context = {
        'report_data': report_data,
        'selected_month': selected_month,
        'selected_year': selected_year,
    }

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="budget_utilization_report.pdf"'

    template = get_template(template_path)
    html = template.render(context)

    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('Error generating PDF <pre>' + html + '</pre>')
    return response



# views.py
from django.shortcuts import render
from django.db.models import Sum, Count
from decimal import Decimal
from .models import BudgetAllocation

@login_required
def allocation_report_dashboard(request):
    allocations = BudgetAllocation.objects.all()

    # --- Overall KPIs ---
    overall_total_allocated = allocations.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    overall_total_spent = Decimal('0.00')
    for alloc in allocations:
        spent = alloc.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        overall_total_spent += spent

    overall_remaining_budget = overall_total_allocated - overall_total_spent
    avg_spent_per_event = (overall_total_spent / allocations.values('event').distinct().count()) if allocations.exists() else Decimal('0.00')

    overall = {
        "total_allocated": overall_total_allocated,
        "total_spent": overall_total_spent,
        "remaining_budget": overall_remaining_budget,
        "avg_spent_per_event": avg_spent_per_event,
    }

    # --- Detailed Allocation Table ---
    allocation_details = []
    for alloc in allocations:
        spent = alloc.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        allocation_details.append({
            "event": alloc.event.title if hasattr(alloc.event, 'title') else str(alloc.event),
            "category": alloc.category,
            "allocated": alloc.amount,
            "spent": spent,
            "remaining": alloc.amount - spent,
            "assigned_staff": f"{alloc.assigned_staff.first_name} {alloc.assigned_staff.last_name}" if alloc.assigned_staff else "N/A",
            "date_of_event": alloc.event.start_date if hasattr(alloc.event, 'start_date') else None,
        })

    # --- Event-Level Summary ---
    event_summary = []
    for event_alloc in allocations.values('event').distinct():
        event_id = event_alloc['event']
        event_allocs = allocations.filter(event__id=event_id)
        total_allocated = event_allocs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spent = Decimal('0.00')
        for a in event_allocs:
            total_spent += a.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        percent_spent = round(total_spent / total_allocated * 100, 2) if total_allocated > 0 else 0
        num_categories = event_allocs.values('category').distinct().count()
        event_title = event_allocs.first().event.title if event_allocs.first().event else str(event_id)
        event_summary.append({
            "event": event_title,
            "total_allocated": total_allocated,
            "total_spent": total_spent,
            "percent_spent": percent_spent,
            "num_categories": num_categories,
        })

    # --- Category-Level Summary ---
    category_summary = []
    categories = allocations.values('category').distinct()
    for cat in categories:
        cat_name = cat['category']
        cat_allocs = allocations.filter(category=cat_name)
        total_allocated = cat_allocs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spent = Decimal('0.00')
        for a in cat_allocs:
            total_spent += a.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        percent_spent = round(total_spent / total_allocated * 100, 2) if total_allocated > 0 else 0
        num_events = cat_allocs.values('event').distinct().count()
        category_summary.append({
            "category": cat_name,
            "total_allocated": total_allocated,
            "total_spent": total_spent,
            "percent_spent": percent_spent,
            "num_events": num_events,
        })

    context = {
        "overall": overall,
        "allocation_details": allocation_details,
        "event_summary": event_summary,
        "category_summary": category_summary,
    }

    return render(request, "events/allocation_report_dashboard.html", context)


@login_required
def export_allocation_report_pdf(request):
    allocations = BudgetAllocation.objects.all()

    # Allocation Details
    allocation_details = []
    for alloc in allocations:
        spent = alloc.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        allocation_details.append({
            "event": alloc.event.title if hasattr(alloc.event, 'title') else str(alloc.event),
            "category": alloc.category,
            "allocated": alloc.amount,
            "spent": spent,
            "remaining": alloc.amount - spent,
            "assigned_staff": f"{alloc.assigned_staff.first_name} {alloc.assigned_staff.last_name}" if alloc.assigned_staff else "N/A",
            "date_of_event": alloc.event.start_date if hasattr(alloc.event, 'start_date') else None,
        })

    # Event-Level Summary
    event_summary = []
    for event_alloc in allocations.values('event').distinct():
        event_id = event_alloc['event']
        event_allocs = allocations.filter(event__id=event_id)
        total_allocated = event_allocs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spent = Decimal('0.00')
        for a in event_allocs:
            total_spent += a.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        percent_spent = round(total_spent / total_allocated * 100, 2) if total_allocated > 0 else 0
        num_categories = event_allocs.values('category').distinct().count()
        event_title = event_allocs.first().event.title if event_allocs.first().event else str(event_id)
        event_summary.append({
            "event": event_title,
            "total_allocated": total_allocated,
            "total_spent": total_spent,
            "percent_spent": percent_spent,
            "num_categories": num_categories,
        })

    # Category-Level Summary
    category_summary = []
    categories = allocations.values('category').distinct()
    for cat in categories:
        cat_name = cat['category']
        cat_allocs = allocations.filter(category=cat_name)
        total_allocated = cat_allocs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spent = Decimal('0.00')
        for a in cat_allocs:
            total_spent += a.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        percent_spent = round(total_spent / total_allocated * 100, 2) if total_allocated > 0 else 0
        num_events = cat_allocs.values('event').distinct().count()
        category_summary.append({
            "category": cat_name,
            "total_allocated": total_allocated,
            "total_spent": total_spent,
            "percent_spent": percent_spent,
            "num_events": num_events,
        })

    context = {
        "allocation_details": allocation_details,
        "event_summary": event_summary,
        "category_summary": category_summary,
    }

    # Use the separate template
    template_path = 'authentication/allocation_report_pdf.html'
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="allocation_report.pdf"'

    template = get_template(template_path)
    html = template.render(context)
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
        return HttpResponse('Error generating PDF <pre>' + html + '</pre>')

    return response




from django.contrib.auth import update_session_auth_hash
@login_required
def edit_profile(request):
    user = request.user

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        # ✅ Update basic fields (even if empty, it overwrites properly)
        user.username = username or user.username
        user.first_name = first_name  # always update
        user.last_name = last_name    # always update
        user.email = email            # always update

        # ✅ Handle password update
        if password1 or password2:
            if password1 == password2:
                user.set_password(password1)
                user.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Profile and password updated successfully.")
            else:
                messages.error(request, "Passwords do not match.")
                return redirect('admin_dashboard')
        else:
            user.save()
            messages.success(request, "Profile updated successfully.")

        return redirect('admin_dashboard')

    return redirect('admin_dashboard')



from django.contrib.auth.models import User

@login_required
def create_admin(request):
    if not request.user.is_superuser:  # only superusers can create admins
        messages.error(request, "You are not allowed to create new admins.")
        return redirect('admin_dashboard')

    if request.method == "POST":
        username = request.POST.get("username")
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        # Password validation
        if password1 != password2:
            messages.error(request, "Passwords do not match.")
            return redirect("admin_dashboard")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect("admin_dashboard")

        # Create admin
        new_admin = User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=password1,
        )
        new_admin.is_staff = True
        new_admin.is_superuser = True
        new_admin.save()

        messages.success(request, f"Admin '{username}' created successfully.")
        return redirect("admin_dashboard")

    return redirect("admin_dashboard")

from .models import Notification

@login_required
def clear_all_notifications(request):
    Notification.objects.filter(user=request.user).delete()
    return redirect('notifications') 



