import random
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.views.decorators.cache import never_cache
from django.urls import reverse
from events.models import BudgetAllocation, Proposal
from events.forms import ProposalForm
from events.models import Event
from events.models import Proposal, Event, Liquidation 
from django.contrib.auth.models import User



# Temporary PIN storage
PIN_STORE = {}  # email -> {"pin":..., "expires":...}

# -----------------------------
# Home page
# -----------------------------
def home(request):
    return render(request, "authentication/index.html")

# -----------------------------
# Sign Up
# -----------------------------
def signup(request):
    if request.method == "POST":
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        username = request.POST.get("username")
        email = request.POST.get("email")
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 != password2:
            messages.error(request, "Passwords do not match!")
            return redirect("signup")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists!")
            return redirect("signup")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return redirect("signup")

        is_first_user = User.objects.count() == 0

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name
        )
        

        if is_first_user:
            user.is_staff = True
            user.is_superuser = True
            user.is_active = True  # Superadmin can log in immediately
        else:
            user.is_active = False  # New users must be approved by admin

        user.save()
        messages.success(request, "Account created! Wait for admin approval before logging in.")
        return redirect("signin_request")

    return render(request, "authentication/signup.html")

# -----------------------------
# Sign In (username + password)
# -----------------------------

@never_cache
def signin_request(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        
        # Try to get the user first
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            messages.error(request, "Invalid username or password.")
            return redirect("signin_request")
        
        # Check password
        if not user.check_password(password):
            messages.error(request, "Invalid username or password.")
            return redirect("signin_request")
        
        # Check if account is approved
        if not user.is_active:
            messages.warning(request, "Your account is waiting for admin approval. Please try again later.")
            return redirect("signin_request")
        
        # Generate PIN for approved user
        pin = str(random.randint(100000, 999999))
        PIN_STORE[user.email] = {
            "pin": pin,
            "expires": timezone.now() + timedelta(minutes=5)
        }

        # Send PIN via email
        subject = "Your Login PIN for Barangay System"
        message = f"Hello {user.first_name},\n\nYour login PIN is: {pin}\nIt expires in 5 minutes."
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email]

        try:
            send_mail(subject, message, from_email, recipient_list)
        except Exception as e:
            print(f"Email error: {e}")

        request.session["pending_email"] = user.email
        return redirect("signin_verify")

    return render(request, "authentication/signin_request.html")

# -----------------------------
# Verify PIN
# -----------------------------
@never_cache
def signin_verify(request):
    email = request.session.get("pending_email")
    if not email:
        messages.error(request, "No PIN request found. Please sign in again.")
        return redirect("signin_request")

    if request.method == "POST":
        pin_input = request.POST.get("pin")
        entry = PIN_STORE.get(email)
        if entry and entry["pin"] == pin_input:
            if timezone.now() <= entry["expires"]:
                user = User.objects.get(email=email)
                login(request, user)
                del PIN_STORE[email]

                if user.is_superuser or user.is_staff:
                    return redirect("admin_dashboard")
                else:
                    return redirect("user_dashboard")
            else:
                messages.error(request, "PIN has expired.")
        else:
            messages.error(request, "Invalid PIN.")

    return render(request, "authentication/signin_verify.html")



# -----------------------------
# User Dashboard
# -----------------------------
from events.models import Event, Proposal, Liquidation  # adjust if models are in other app
@never_cache
def user_dashboard(request):
    user_events = Event.objects.filter(assigned_staff=request.user)
    proposals = Proposal.objects.filter(submitted_by=request.user)
    liquidations = Liquidation.objects.filter(submitted_by=request.user)
    

    # Handle "Clear All" notifications
    if request.method == "POST" and "clear_all" in request.POST:
        proposals.filter(submitted_by=request.user).update(seen=True)
        liquidations.filter(submitted_by=request.user).update(seen=True)
        return redirect('user_dashboard')  # Redirect to refresh the page
    

    context = {
        "user_events": user_events,
        "proposals": proposals,
        "liquidations": liquidations,
        "proposal_notifications": proposals.filter(seen=False),  # only unseen
        "liquidation_notifications": liquidations.filter(seen=False),  # only unseen
        "events_count": user_events.count(),
        "proposal_count": proposals.count(),
        "liquidation_count": liquidations.count(),
        "approved_count": proposals.filter(status="Approved").count() + liquidations.filter(status="Approved").count(),
        "pending_count": proposals.filter(status="Pending").count() + liquidations.filter(status="Pending").count(),
        "rejected_count": proposals.filter(status="Rejected").count() + liquidations.filter(status="Rejected").count(),
    }
    return render(request, "authentication/user_dashboard.html", context)


from events.models import Event, Proposal, Liquidation, BudgetAllocation, BudgetTracking
from events.forms import BudgetTrackingForm
from django.core.serializers.json import DjangoJSONEncoder
import json
from decimal import Decimal
from django.db.models import Sum

def home(request):
    events_qs = Event.objects.all()

    events = []
    for e in events_qs:
        event = {
            "title": e.title,
            "start": e.start_date.isoformat(),
            "status": e.status,
        }
        if getattr(e, "end_date", None):  # only add end if available
            event["end"] = e.end_date.isoformat()
        events.append(event)

    context = {
        "calendar_events_json": json.dumps(events, cls=DjangoJSONEncoder),
    }
    return render(request, "authentication/index.html", context)




@never_cache
def admin_dashboard(request):
    if not request.user.is_authenticated or not (request.user.is_staff or request.user.is_superuser):
        messages.error(request, "Access denied.")
        return redirect("signin_request")
    
    # --- Events Management ---
    events = Event.objects.all()
    upcoming_events = events.filter(status="Upcoming")
    ongoing_events = events.filter(status="Ongoing")
    completed_events = events.filter(status="Completed")
    staff_list = User.objects.filter(is_staff=True)

    # --- User Management ---
    pending_users = User.objects.filter(is_active=False, is_staff=False)
    approved_users = User.objects.filter(is_active=True, is_staff=False)
    rejected_users = User.objects.filter(is_active=False, is_staff=False)

    # --- Proposal Management ---
    proposals_pending = Proposal.objects.filter(status="Pending")
    proposals_approved = Proposal.objects.filter(status="Approved")
    proposals_rejected = Proposal.objects.filter(status="Rejected")

    # --- Liquidation Management ---
    pending_liquidations = Liquidation.objects.filter(status="Pending").order_by("-submitted_at")
    approved_liquidations = Liquidation.objects.filter(status="Approved").order_by("-submitted_at")
    all_liquidations = Liquidation.objects.all().order_by("-submitted_at")

    # --- Notification Counter ---
    pending_count = proposals_pending.count() + pending_liquidations.count() + pending_users.count()

    # --- Budget Allocations ---
    allocations = BudgetAllocation.objects.all().order_by('-date_allocated')
    budget_trackings = BudgetTracking.objects.all().order_by('-date_spent')

    # --- Calculate Overall KPIs ---
    total_allocated = allocations.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_spent = Decimal('0.00')
    for alloc in allocations:
        spent = alloc.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        total_spent += spent
    remaining_budget = total_allocated - total_spent
    avg_spent_per_event = (total_spent / allocations.count()) if allocations.exists() else Decimal('0.00')

    # --- Allocation Details for Template ---
    allocation_details = []
    for alloc in allocations:
        spent = alloc.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00')
        allocation_details.append({
            "event": alloc.event.title if alloc.event else "N/A",
            "category": alloc.category,
            "allocated": alloc.amount,
            "spent": spent,
            "remaining": alloc.amount - spent,
            "assigned_staff": f"{alloc.assigned_staff.first_name} {alloc.assigned_staff.last_name}" if alloc.assigned_staff else "N/A",
            "date_of_event": alloc.event.start_date if alloc.event else "N/A",
        })

    # --- Event-Level Summary ---
    event_summary = []
    chart_labels = []
    chart_allocated = []
    chart_spent = []

    for event_alloc in allocations.values('event').distinct():
        event_id = event_alloc['event']
        event_allocs = allocations.filter(event__id=event_id)
        total_alloc = event_allocs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        total_spent_event = sum(a.trackings.aggregate(total=Sum('amount_spent'))['total'] or Decimal('0.00') for a in event_allocs)
        percent_spent = round(total_spent_event / total_alloc * 100, 2) if total_alloc > 0 else 0
        num_categories = event_allocs.values('category').distinct().count()
        event_title = event_allocs.first().event.title if event_allocs.first().event else f"Event {event_id}"

        event_summary.append({
            "event": event_title,
            "total_allocated": total_alloc,
            "total_spent": total_spent_event,
            "percent_spent": percent_spent,
            "num_categories": num_categories,
        })

        # For Event-Level Chart
        chart_labels.append(event_title)
        chart_allocated.append(float(total_alloc))
        chart_spent.append(float(total_spent_event))

    from collections import defaultdict

    # --- Category-Level Summary ---
    category_summary = []
    category_labels = []
    category_allocated = []
    category_spent = []

    category_data = defaultdict(lambda: {"allocated": Decimal('0.00'), "spent": Decimal('0.00'), "events": set()})

    for alloc in allocations.prefetch_related('trackings', 'event'):
        cat_name = alloc.category.strip()
        category_data[cat_name]["allocated"] += alloc.amount
        category_data[cat_name]["spent"] += sum(t.amount_spent for t in alloc.trackings.all())
        if alloc.event:
            category_data[cat_name]["events"].add(alloc.event.id)

    for cat_name, data in category_data.items():
        total_alloc = data["allocated"]
        total_spent_cat = data["spent"]
        percent_spent = round(total_spent_cat / total_alloc * 100, 2) if total_alloc > 0 else 0
        num_events = len(data["events"])

        category_summary.append({
            "category": cat_name,
            "total_allocated": total_alloc,
            "total_spent": total_spent_cat,
            "percent_spent": percent_spent,
            "num_events": num_events,
        })

        category_labels.append(cat_name)
        category_allocated.append(float(total_alloc))
        category_spent.append(float(total_spent_cat))

    # --- Calendar Events JSON (FIXED indentation) ---
    calendar_events_list = []
    for event in Event.objects.filter(status__in=['Upcoming', 'Ongoing']):
        calendar_events_list.append({
            "title": event.title,
            "start": event.start_date.isoformat(),
            "end": event.end_date.isoformat(),
            "status": event.status,
            "category": event.category,
            "assigned_staff": event.assigned_staff.username if event.assigned_staff else ""
        })

    calendar_events_json = json.dumps(calendar_events_list, cls=DjangoJSONEncoder)

    # --- Sections ---
    sections = {
        "allEventsSection": events,
        "upcomingSection": upcoming_events,
        "ongoingSection": ongoing_events,
        "completedSection": completed_events,
        "pendingUsersSection": pending_users,
        "approvedUsersSection": approved_users,
        "rejectedUsersSection": rejected_users,
        "pendingProposalsSection": proposals_pending,
        "approvedProposalsSection": proposals_approved,
        "rejectedProposalsSection": proposals_rejected,
    }

    context = {
        # Events
        "events": events,
        "upcoming_events": upcoming_events,
        "ongoing_events": ongoing_events,
        "completed_events": completed_events,

        # Users
        "staff_list": staff_list,
        "pending_users": pending_users,
        "approved_users": approved_users,
        "rejected_users": rejected_users,

        # Proposals
        "proposals_pending": proposals_pending,
        "proposals_approved": proposals_approved,
        "proposals_rejected": proposals_rejected,

        # Liquidations
        "pending_liquidations": pending_liquidations,
        "approved_liquidations": approved_liquidations,
        "all_liquidations": all_liquidations,

        # Notifications
        "pending_count": pending_count,

        # Budget
        "allocations": allocations,
        "budget_trackings": budget_trackings,
        "overall": {
            'total_allocated': total_allocated,
            'total_spent': total_spent,
            'remaining_budget': remaining_budget,
            'avg_spent_per_event': avg_spent_per_event,
        },
        "allocation_details": allocation_details,
        "event_summary": event_summary,
        "category_summary": category_summary,

        # Charts
        "chart_labels": chart_labels,
        "chart_allocated": chart_allocated,
        "chart_spent": chart_spent,
        "category_labels": category_labels,
        "category_allocated": category_allocated,
        "category_spent": category_spent,
        "calendar_events_json": calendar_events_json,  # ✅ always defined now

        # Sections
        "sections": sections,
    }

    return render(request, "authentication/admin_dashboard.html", context)


    

@never_cache
def review_proposal(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)

    if request.method == "POST":
        action = request.POST.get("action")  # approve / reject
        comments = request.POST.get("comments", "")

        if action == "approve":
            proposal.status = "Approved"
            proposal.admin_comments = comments
            proposal.save()
            messages.success(request, f"Proposal '{proposal.title}' approved successfully.")

        elif action == "reject":
            proposal.status = "Rejected"
            proposal.admin_comments = comments
            proposal.save()
            messages.warning(request, f"Proposal '{proposal.title}' rejected.")

        return redirect("admin_dashboard")

    # GET request → show review form
    return render(request, "authentication/review_proposal.html", {
        "proposal": proposal,
    })

# ----------------------------- 
# Approve / Reject User Views
# -----------------------------
@never_cache
def approve_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = True
    user.save()
    messages.success(request, f"User '{user.get_full_name()}' has been approved.")
    return redirect("admin_dashboard")


@never_cache
def reject_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    # Optionally delete the account if rejected
    user.delete()
    messages.success(request, f"User '{user.get_full_name()}' has been rejected.")
    return redirect("admin_dashboard")



def edit_user(request, user_id):
    user = get_object_or_404(User, id=user_id)

    if request.method == "POST":
        user.username = request.POST.get("username")
        user.email = request.POST.get("email")
        user.first_name = request.POST.get("first_name")
        user.last_name = request.POST.get("last_name")

        new_password = request.POST.get("password")
        if new_password:
            user.set_password(new_password)

        user.save()
        messages.success(request, f"{user.username}'s account updated successfully!")
        return redirect("admin_dashboard")

    return render(request, "authentication/edit_user.html", {"user": user})


def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.delete()
    messages.success(request, "User account deleted successfully!")
    return redirect("admin_dashboard")
# -----------------------------
# Edit Event
# -----------------------------
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    if request.method == "POST":
        event.title = request.POST.get("title")
        event.category = request.POST.get("category")
        event.start_date = request.POST.get("start_date")
        event.end_date = request.POST.get("end_date")

        # Optional: update assigned staff
        assigned_staff_id = request.POST.get("assigned_staff")
        if assigned_staff_id:
            event.assigned_staff = User.objects.get(id=assigned_staff_id)
        else:
            event.assigned_staff = None

        event.save()
        messages.success(request, "Event updated successfully!")
        return redirect("admin_dashboard")

    # Pass list of staff for dropdown
    staff_list = User.objects.filter(is_staff=True)
    context = {
        "event": event,
        "staff_list": staff_list,
    }
    return render(request, "events/edit_event.html", context)

def submit_proposal(request):
    if not request.user.is_authenticated:
        messages.error(request, "You must be logged in to submit a proposal.")
        return redirect("signin_request")

    if request.method == "POST":
        form = ProposalForm(request.POST, request.FILES)
        if form.is_valid():
            form.save(user=request.user)  # pass the logged-in user
            messages.success(request, "Proposal submitted successfully!")
            return redirect("user_dashboard")
    else:
        form = ProposalForm()

    return render(request, "authentication/submit_proposal.html", {"form": form})



def handle_proposal_action(request, proposal_id):
    proposal = get_object_or_404(Proposal, id=proposal_id)

    if request.method == "POST":
        action = request.POST.get("action")
        comments = request.POST.get("comments", "")

        if action == "approve":
            proposal.status = "Approved"
            proposal.admin_comments = comments
            messages.success(request, "Proposal approved successfully.")
        elif action == "reject":
            proposal.status = "Rejected"
            proposal.admin_comments = comments
            messages.warning(request, "Proposal rejected.")
        
        proposal.save()
        return redirect(reverse("admin_dashboard"))

    # fallback
    return redirect(reverse("review_proposal", args=[proposal.id]))


# -----------------------------
# Sign Out
# -----------------------------
@never_cache
def signout(request):
    logout(request)
    return redirect("home")

