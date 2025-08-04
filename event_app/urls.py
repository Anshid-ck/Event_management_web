from django.urls import path
from . import views
from django.contrib.auth import views as auth_views


urlpatterns = [
  # Basic Routes
  path('', views.first_page, name='first_page'),
  path('home/', views.home, name='home'),
  
  # Authentication
  path('login', views.user_login, name='login'),
  path('logout/', views.user_logout, name='logout'),
  path('register/', views.register, name='register'),
  
  # User Profile
  path('profile/', views.profile, name='profile'),
  
  # Events
  path('events/', views.service, name='service'),
  path('event/<int:event_id>/', views.event_detail, name='event_detail'),
  path('events/search/', views.search_events, name='search_events'),
  
  # Event pages
  path('weddings/', views.wedding_page, name='wedding_page'),
  path('private-events/', views.private_event_page, name='private_event_page'),
  path('corporate-events/', views.corporate_event_page, name='corporate_event_page'),
  
  # Bookings 
  path('booking/<int:event_id>/', views.booking, name='booking'),
  path('my_bookings/', views.my_bookings, name='my_bookings'),
  path('wedding-inquiry/', views.wedding_inquiry, name='wedding_inquiry'),
  
  # Reviews
  path('event/<int:event_id>/review/', views.add_review, name='add_review'),
  
  # Contact
  path('contact/', views.contact, name='contact'),
  
  # Newsletter
  path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
  
  # Admin Routes
  path('admin_panel/', views.admin_panel, name='admin_panel'),
  
  # User Management URLs
  path('admin/approve-user/<int:user_id>/', views.approve_user, name='approve_user'),
  path('manage-user/<int:user_id>/', views.manage_user, name='manage_user'),
  path('admin/toggle-user-status/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
  
  # User Management
  path('manage_user/<int:user_id>', views.manage_user, name='manage_user'),
  path('send_email/', views.send_email_to_user, name='send_email'),
  
  # Admin quick actions
  path('admin/confirm-booking/<int:booking_id>/', views.quick_confirm_booking, name='quick_confirm_booking'),
    
  # Booking Management
  path('manage_booking/<int:booking_id>', views.manage_booking, name='manage_booking'),
  path('delete-booking/<int:booking_id>/', views.delete_booking, name='delete_booking'),
  
  # Password Reset
  path('password_reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset_form.html'), name='password_reset'),
  path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
  path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), name='password_reset_confirm'),
  path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),
  
  # AJAX refresh endpoint
  path('admin/refresh-data/', views.refresh_dashboard_data, name='refresh_dashboard_data'),
  
  # path('view_bookings/<int:event_id>/', views.view_bookings, name='view_bookings'),
  
  # Chatbot
  # path('chatbot/', views.chatbot, name='chatbot'),
  
  # Event Management
  # path('add_event/', views.add_event, name='add_event'),
  # path('delete_event/<int:event_id>/', views.delete_event, name='delete_event'),
  # path('update_event/<int:event_id>/', views.update_event, name='update_event'),
  
  # Gallery Management
  # path('upload_event_images/', views.upload_event_images, name='upload_event_images'),
  # path('admin/gallery/<int:image_id>/delete/', views.delete_gallery_image, name='delete_gallery_image'),
  
]


