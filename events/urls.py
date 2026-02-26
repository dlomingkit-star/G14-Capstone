from django.urls import path
from . import views
from events import views as event_views
from django.conf.urls.static import static
from django.conf import settings
from events.views import delete_liquidation
from authentication import views as auth_views

urlpatterns = [
    path('add/', views.add_event, name='add_event'),
    path('edit_modal/', views.edit_event_modal, name='edit_event_modal'),
    path('delete/<int:event_id>/', views.delete_event, name='delete_event'),
    path('events/', views.all_events, name='all_events'),
    path('mark_completed/<int:event_id>/', views.mark_completed, name='mark_completed'),
    
    # Proposal actions
    path('submit-proposal/', views.submit_proposal, name='submit_proposal'),
    path('approve_proposal/<int:proposal_id>/', event_views.approve_proposal, name='approve_proposal'),
    path('reject_proposal/<int:proposal_id>/', event_views.reject_proposal, name='reject_proposal'),
    path('delete_proposal/<int:proposal_id>/', views.delete_proposal, name='delete_proposal'),
    path('approve-liquidation/<int:liquidation_id>/', views.approve_liquidation, name='approve_liquidation'),
    path('reject-liquidation/<int:liquidation_id>/', views.reject_liquidation, name='reject_liquidation'),
    path('submit-liquidation/<int:event_id>/', views.submit_liquidation, name='submit_liquidation'),
    path('delete-liquidation/<int:liq_id>/', views.delete_liquidation, name='delete_liquidation'),
    path('liquidation/<int:liq_id>/<str:action>/', views.review_liquidation, name='review_liquidation'),
    path("add-allocation/", views.add_allocation, name="add_allocation"),

    
    path('edit-allocation/<int:allocation_id>/', views.edit_allocation, name='edit_allocation'),
    path('delete-allocation/<int:pk>/', views.delete_allocation, name='delete_allocation'),


    path("add-tracking/", views.add_budget_tracking, name="add_budget_tracking"),
    path("edit-tracking/<int:pk>/", views.edit_budget_tracking, name="edit_budget_tracking"),
    path("delete-tracking/<int:pk>/", views.delete_budget_tracking, name="delete_budget_tracking"),
    path('budget-utilization/', views.budget_utilization_report, name='budget_utilization_report'),
    # urls.py
    path('events/budget-utilization/export/', views.export_budget_utilization_pdf, name='export_budget_utilization_pdf'),
     path('export-allocation-report-pdf/', views.export_allocation_report_pdf, name='export_allocation_report_pdf'),
     
    path('profile/update/', views.edit_profile, name='edit_profile'),
    path("profile/create-admin/", views.create_admin, name="create_admin"),
    path('dashboard/', views.user_dashboard, name='dashboard'),
    path('notifications/clear_all/', views.clear_all_notifications, name='clear_all_notifications'),
    path("liquidation/<int:liq_id>/<str:action>/", views.review_liquidation, name="review_liquidation"),
    
    
    
]
    

    

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)