from django.urls import path
from . import views
from events import views as event_views 

urlpatterns = [
    path('', views.home, name='home'),
    path('signin/', views.signin_request, name='signin_request'),
    path('signin/verify/', views.signin_verify, name='signin_verify'),  # <- add this
    path('signup/', views.signup, name='signup'),
    path('signout/', views.signout, name='signout'),
    path('dashboard/', views.user_dashboard, name='user_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('events/edit/<int:event_id>/', views.edit_event, name='edit_event'),
    path('approve-user/<int:user_id>/', views.approve_user, name='approve_user'),
    path('reject-user/<int:user_id>/', views.reject_user, name='reject_user'),
     path("edit-user/<int:user_id>/", views.edit_user, name="edit_user"),
    path("delete-user/<int:user_id>/", views.delete_user, name="delete_user"),
     path("review-proposal/<int:proposal_id>/", views.review_proposal, name="review_proposal"),
     path("proposal-action/<int:proposal_id>/", views.handle_proposal_action, name="proposal_action"),
     path("submit-proposal/", views.submit_proposal, name="submit_proposal"),
     path('review-proposal/<int:proposal_id>/', views.review_proposal, name='review_proposal'),
     
     
     
     
]
