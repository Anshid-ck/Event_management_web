from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.utils import timezone
from datetime import datetime, timedelta
from django.db import transaction
from django.contrib.auth.hashers import make_password
import secrets
import string
import json
import logging

from .forms import (
    UserRegistrationForm, UserUpdateForm, EventForm, BookingForm, 
    EventReviewForm,ContactForm, BookingManagementForm, NewsletterForm
)
from .models import (
    Event, Booking, User, EventReview, 
    ContactInquiry, NewsletterSubscription
)

logger = logging.getLogger(__name__)

def is_admin(user):
    return user.is_authenticated and user.is_admin

# Home and Basic Views
def first_page(request):
    if request.user.is_authenticated:
        return redirect('admin_panel' if request.user.is_admin else 'home')
    return redirect('login')

def home(request):
    events = Event.objects.filter(is_active=True).order_by('-created_at')
    featured_events = events.filter(is_featured=True)[:6]
    
    context = {
        'events': featured_events,
        'all_events': events[:8],
        'total_events': events.count(),
        'year': timezone.now().year,
    }
    return render(request, 'home.html', context)

# Authentication Views
def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user is None:
            try:
                user_obj = User.objects.get(email=username)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            next_url = request.GET.get('next', 'admin_panel' if user.is_admin else 'home')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid credentials. Please try again.')
    
    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('login')

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome to EventSphere, {user.get_full_name() or user.username}!')
            return redirect('admin_panel' if user.is_admin else 'home')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
    else:
        form = UserRegistrationForm()
    
    return render(request, 'register.html', {'form': form})

# Event Views
def service(request):
    events = Event.objects.filter(is_active=True)
    event_type = request.GET.get('event_type')
    search = request.GET.get('search')
    sort_by = request.GET.get('sort', '-created_at')
    
    if event_type:
        events = events.filter(event_type=event_type)
    
    if search:
        events = events.filter(
            Q(name__icontains=search) | 
            Q(description__icontains=search) |
            Q(location__icontains=search)
        )
    
    sort_options = {
        'name': 'name',
        '-name': '-name',
        'price': 'price',
        '-price': '-price',
        'date': 'date',
        '-date': '-date',
        '-created_at': '-created_at'
    }
    
    if sort_by in sort_options:
        events = events.order_by(sort_options[sort_by])
    
    paginator = Paginator(events, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'events': page_obj,
        'event_types': Event.EVENT_TYPES,
        'current_type': event_type,
        'current_search': search,
        'current_sort': sort_by,
    }
    return render(request, 'service.html', context)

def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id, is_active=True)
    
    event.views_count += 1
    event.save(update_fields=['views_count'])
    
    related_events = Event.objects.filter(
        event_type=event.event_type, 
        is_active=True
    ).exclude(id=event.id)[:4]
    
    reviews = event.reviews.filter(is_approved=True).order_by('-created_at')
    
    can_review = False
    if request.user.is_authenticated:
        has_booking = Booking.objects.filter(
            user=request.user, 
            event=event, 
            status='completed'
        ).exists()
        has_reviewed = EventReview.objects.filter(
            user=request.user, 
            event=event
        ).exists()
        can_review = has_booking and not has_reviewed
    
    context = {
        'event': event,
        'related_events': related_events,
        'reviews': reviews,
        'can_review': can_review,
        'gallery_images': event.gallery_images.all()[:8]
    }
    return render(request, 'event_detail.html', context)

# Booking Views
@login_required
def booking(request, event_id):
    event = get_object_or_404(Event, id=event_id, is_active=True)
    
    existing_booking = Booking.objects.filter(user=request.user, event=event).first()
    if existing_booking:
        messages.warning(request, 'You have already booked this event.')
        return redirect('event_detail', event_id=event.id)
    
    confirmed_bookings = Booking.objects.filter(
        event=event, 
        status__in=['pending', 'confirmed']
    ).aggregate(total_guests=Sum('guest_count'))['total_guests'] or 0
    
    if confirmed_bookings >= event.capacity:
        messages.error(request, 'Sorry, this event is fully booked.')
        return redirect('event_detail', event_id=event.id)
    
    if request.method == 'POST':
        form = BookingForm(request.POST, event=event)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.event = event
            booking.total_amount = event.current_price * booking.guest_count
            booking.save()
            
            try:
                send_mail(
                    subject=f'Booking Confirmation - {event.name}',
                    message=f'''
                    Dear {request.user.get_full_name() or request.user.username},
                    
                    Thank you for booking with EventSphere!
                    
                    Event: {event.name}
                    Date: {booking.event_date}
                    Time: {booking.event_time}
                    Guests: {booking.guest_count}
                    Total Amount: ${booking.total_amount}
                    
                    Your booking is currently pending review. We will contact you shortly to confirm the details.
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[request.user.email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send booking email: {str(e)}")
            
            messages.success(request, f'Booking request submitted successfully! We will contact you at {booking.contact_email} to confirm.')
            return redirect('my_bookings')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
    else:
        initial_data = {
            'contact_email': request.user.email,
            'contact_phone': request.user.phone_number,
        }
        form = BookingForm(initial=initial_data, event=event)
    
    available_capacity = event.capacity - confirmed_bookings
    
    context = {
        'event': event,
        'form': form,
        'available_capacity': available_capacity,
    }
    return render(request, 'booking.html', context)

@login_required
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-booked_at')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        booking_id = request.POST.get('booking_id')
        
        if action == 'cancel' and booking_id:
            booking = get_object_or_404(Booking, id=booking_id, user=request.user)
            if booking.status in ['pending', 'confirmed']:
                booking.status = 'cancelled'
                booking.cancelled_at = timezone.now()
                booking.save()
                
                try:
                    send_mail(
                        subject=f'Booking Cancelled - {booking.event.name}',
                        message=f'Your booking for {booking.event.name} has been cancelled successfully.',
                        from_email=settings.EMAIL_HOST_USER,
                        recipient_list=[booking.user.email],
                        fail_silently=True,
                    )
                except Exception as e:
                    logger.error(f"Failed to send cancellation email: {str(e)}")
                
                messages.success(request, 'Booking cancelled successfully.')
            else:
                messages.error(request, 'Cannot cancel this booking.')
        
        return redirect('my_bookings')
    
    paginator = Paginator(bookings, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'bookings': page_obj,
        'booking_stats': {
            'total': bookings.count(),
            'pending': bookings.filter(status='pending').count(),
            'confirmed': bookings.filter(status='confirmed').count(),
            'cancelled': bookings.filter(status='cancelled').count(),
        }
    }
    return render(request, 'my_bookings.html', context)

# Updated Admin Panel View
@login_required
@user_passes_test(is_admin)
def admin_panel(request):
    # Get all users except admin users
    users = User.objects.filter(is_admin=False).order_by('-date_joined')[:20]
    
     # Get bookings with special emphasis on wedding inquiries
    booking_qs = Booking.objects.all().select_related('user', 'event').order_by('-booked_at')
    bookings = booking_qs[:20]
    
    # Separate wedding bookings for highlighting
    wedding_bookings_qs = booking_qs.filter(event__event_type='wedding')
    recent_wedding_inquiries = wedding_bookings_qs.filter(
        booked_at__gte=timezone.now() - timedelta(days=7)
    )[:10]

    total_users = User.objects.filter(is_admin=False).count()
    total_bookings = Booking.objects.count()
    pending_users = User.objects.filter(is_admin=False, is_active=False).count()

    total_revenue = booking_qs.filter(status='confirmed').aggregate(total=Sum('total_amount'))['total'] or 0
    pending_bookings = booking_qs.filter(status='pending').count()
    confirmed_bookings = booking_qs.filter(status='confirmed').count()

    wedding_bookings = booking_qs.filter(event__event_type='wedding').count()
    corporate_bookings = booking_qs.filter(event__event_type='corporate').count()
    private_bookings = booking_qs.filter(event__event_type='private').count()
    
    # Wedding-specific statistics
    pending_wedding_bookings = wedding_bookings_qs.filter(status='pending').count()
    confirmed_wedding_bookings = wedding_bookings_qs.filter(status='confirmed').count()
    wedding_revenue = wedding_bookings_qs.filter(status='confirmed').aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    context = {
        'users': users,
        'bookings': bookings,
        'recent_wedding_inquiries': recent_wedding_inquiries,
        'total_users': total_users,
        'total_bookings': total_bookings,
        'pending_users': pending_users,
        'total_revenue': total_revenue,
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'wedding_bookings': wedding_bookings,
        'corporate_bookings': corporate_bookings,
        'private_bookings': private_bookings,
        'pending_wedding_bookings': pending_wedding_bookings,
        'confirmed_wedding_bookings': confirmed_wedding_bookings,
        'wedding_revenue': wedding_revenue,
        'last_backup': timezone.now() - timedelta(days=1),
    }
    return render(request, 'admin_panel.html', context)

# Also add this quick confirm booking view to your views.py:

@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
def quick_confirm_booking(request, booking_id):
    """Quick confirm booking from admin dashboard"""
    try:
        booking = get_object_or_404(Booking, id=booking_id)
        data = json.loads(request.body)
        new_status = data.get('status', 'confirmed')
        
        old_status = booking.status
        booking.status = new_status
        booking.save()
        
        # Send confirmation email to customer
        if new_status == 'confirmed' and old_status != 'confirmed':
            try:
                send_mail(
                    subject=f'Wedding Booking Confirmed - {booking.event.name}',
                    message=f'''
Dear {booking.user.get_full_name() or booking.user.username},

Great news! Your wedding booking has been confirmed.

Wedding Details:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Event: {booking.event.name}
Date: {booking.event_date}
Time: {booking.event_time}
Guests: {booking.guest_count}
Venue Preference: {booking.venue_preference}
Total Amount: ${booking.total_amount}

Our wedding planning team will contact you within 48 hours to:
• Schedule your detailed planning consultation
• Discuss your wedding vision and preferences
• Begin vendor coordination
• Create your personalized wedding timeline

We're excited to help make your dream wedding a reality!

Best regards,
EventSphere Wedding Team

📧 weddings@eventsphere.com
📞 +91 1234567890
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[booking.contact_email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send confirmation email: {str(e)}")
        
        return JsonResponse({
            'success': True, 
            'message': f'Booking {new_status} successfully',
            'new_status': booking.get_status_display()
        })
        
    except Exception as e:
        logger.error(f"Quick confirm booking error: {str(e)}")
        return JsonResponse({'success': False, 'error': str(e)})


# New User Management Views
@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
def approve_user(request, user_id):
    """Approve a user account"""
    try:
        user = get_object_or_404(User, id=user_id, is_admin=False)
        user.is_active = True
        user.save()
        
        # Send approval email
        try:
            send_mail(
                subject='Account Approved - EventSphere',
                message=f'''
                Dear {user.get_full_name() or user.username},
                
                Great news! Your EventSphere account has been approved and is now active.
                
                You can now:
                - Browse and book events
                - Manage your bookings
                - Update your profile
                - Access all EventSphere features
                
                Welcome to the EventSphere family!
                
                Best regards,
                EventSphere Team
                ''',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception as e:
            logger.error(f"Failed to send approval email: {str(e)}")
        
        return JsonResponse({'success': True, 'message': f'User {user.username} approved successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
@user_passes_test(is_admin)
@require_http_methods(["POST"])
def toggle_user_status(request, user_id):
    """Toggle user active status (approve/deactivate/reject)"""
    try:
        data = json.loads(request.body)
        action = data.get('action')
        
        user = get_object_or_404(User, id=user_id, is_admin=False)
        
        if action == 'approve':
            user.is_active = True
            user.save()
            message = f'User {user.username} approved successfully'
            
            # Send approval email
            try:
                send_mail(
                    subject='Account Approved - EventSphere',
                    message=f'''
                    Dear {user.get_full_name() or user.username},
                    
                    Your EventSphere account has been approved! You can now access all features.
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send approval email: {str(e)}")
                
        elif action == 'deactivate':
            user.is_active = False
            user.save()
            message = f'User {user.username} deactivated successfully'
            
            # Send deactivation email
            try:
                send_mail(
                    subject='Account Deactivated - EventSphere',
                    message=f'''
                    Dear {user.get_full_name() or user.username},
                    
                    Your EventSphere account has been temporarily deactivated.
                    If you believe this is an error, please contact our support team.
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send deactivation email: {str(e)}")
                
        elif action == 'reject':
            username = user.username
            email = user.email
            
            # Send rejection email before deleting
            try:
                send_mail(
                    subject='Account Registration - EventSphere',
                    message=f'''
                    Dear {user.get_full_name() or user.username},
                    
                    Thank you for your interest in EventSphere.
                    
                    Unfortunately, we were unable to approve your account registration at this time.
                    If you have any questions, please feel free to contact our support team.
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send rejection email: {str(e)}")
            
            user.delete()
            message = f'User {username} rejected and removed successfully'
        else:
            return JsonResponse({'success': False, 'error': 'Invalid action'})
        
        return JsonResponse({'success': True, 'message': message})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

# Updated manage_user view
@login_required
@user_passes_test(is_admin)
def manage_user(request, user_id):
    user_profile = get_object_or_404(User, id=user_id, is_admin=False)
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'approve':
            user_profile.is_active = True
            user_profile.save()
            
            # Send approval email
            try:
                send_mail(
                    subject='Account Approved - EventSphere',
                    message=f'''
                    Dear {user_profile.get_full_name() or user_profile.username},
                    
                    Your EventSphere account has been approved! You can now access all features.
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[user_profile.email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send approval email: {str(e)}")
            
            messages.success(request, f'User "{user_profile.username}" approved successfully.')
            return redirect('admin_panel')
            
        elif action == 'deactivate':
            user_profile.is_active = False
            user_profile.save()
            messages.success(request, f'User "{user_profile.username}" deactivated successfully.')
            return redirect('admin_panel')
            
        elif action == 'delete':
            username = user_profile.username
            user_profile.delete()
            messages.success(request, f'User "{username}" deleted successfully.')
            return redirect('admin_panel')
    
    user_bookings = Booking.objects.filter(user=user_profile).order_by('-booked_at')
    
    # Calculate user statistics
    total_bookings = user_bookings.count()
    confirmed_bookings = user_bookings.filter(status='confirmed').count()
    total_spent = user_bookings.filter(status='confirmed').aggregate(
        total=Sum('total_amount')
    )['total'] or 0
    
    context = {
        'user_profile': user_profile,
        'user_bookings': user_bookings,
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'total_spent': total_spent,
    }
    return render(request, 'manage_user.html', context)


@login_required
@user_passes_test(is_admin)
def manage_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    
    if request.method == 'POST':
        form = BookingManagementForm(request.POST, instance=booking)
        if form.is_valid():
            old_status = booking.status
            updated_booking = form.save()
            
            if old_status != updated_booking.status:
                status_messages = {
                    'confirmed': 'Your booking has been confirmed! We look forward to creating an amazing event for you.',
                    'cancelled': 'Unfortunately, your booking has been cancelled. Please contact us for more information.',
                    'completed': 'Thank you for choosing EventSphere! We hope you had a wonderful event.'
                }
                
                try:
                    send_mail(
                        subject=f'Booking Status Update - {booking.event.name}',
                        message=f'''
                        Dear {booking.user.get_full_name() or booking.user.username},
                        
                        Your booking status has been updated to: {updated_booking.get_status_display()}
                        
                        {status_messages.get(updated_booking.status, '')}
                        
                        Event: {booking.event.name}
                        Date: {booking.event_date}
                        Guests: {booking.guest_count}
                        
                        Best regards,
                        EventSphere Team
                        ''',
                        from_email=settings.EMAIL_HOST_USER,
                        recipient_list=[booking.user.email],
                        fail_silently=True,
                    )
                except Exception as e:
                    logger.error(f"Failed to send booking update email: {str(e)}")
            
            messages.success(request, 'Booking updated successfully!')
            return redirect('admin_panel')
    else:
        form = BookingManagementForm(instance=booking)
    
    context = {
        'form': form,
        'booking': booking,
    }
    return render(request, 'manage_booking.html', context)

@login_required
@user_passes_test(is_admin)
def delete_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    user_name = booking.user.get_full_name() or booking.user.username
    event_name = booking.event.name
    
    booking.delete()
    messages.success(request, f'Booking for "{event_name}" by {user_name} deleted successfully!')
    return redirect('admin_panel')

@login_required
@user_passes_test(is_admin)
def send_email_to_user(request):
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        if not all([user_id, subject, message]):
            messages.error(request, 'All fields are required.')
            return redirect('send_email')
        
        try:
            user = get_object_or_404(User, id=user_id)
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=False,
            )
            messages.success(request, f'Email sent to {user.get_full_name() or user.username} successfully!')
        except Exception as e:
            messages.error(request, f'Failed to send email: {str(e)}')
        
        return redirect('admin_panel')
    
    users = User.objects.filter(is_admin=False)
    return render(request, 'send_email.html', {'users': users})

def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            inquiry = form.save()
            
            # If inquiry_type is booking, create a booking record
            if inquiry.inquiry_type == 'booking':
                try:
                    # Determine event type from form data or inquiry
                    event_type = request.POST.get('event_type', 'wedding')
                    
                    # Find or create appropriate event
                    event_name_map = {
                        'wedding': 'Custom Wedding Event',
                        'corporate': 'Custom Corporate Event', 
                        'private': 'Custom Private Event',
                    }
                    
                    event, created = Event.objects.get_or_create(
                        name=event_name_map.get(event_type, 'Custom Wedding Event'),
                        event_type=event_type,
                        defaults={
                            'description': f'Custom {event_type} event created from contact form inquiry',
                            'short_description': f'Custom {event_type} event',
                            'price': 5000.00 if event_type == 'wedding' else 3000.00,
                            'capacity': 100,
                            'min_guests': 1,
                            'max_guests': 500,
                            'location': 'To be determined',
                            'address': 'To be determined',
                            'date': timezone.now() + timedelta(days=30),
                            'is_active': False  # Inactive until admin assigns details
                        }
                    )
                    
                    # Create or get user
                    user = None
                    if request.user.is_authenticated:
                        user = request.user
                    else:
                        user, user_created = User.objects.get_or_create(
                            email=inquiry.email,
                            defaults={
                                'username': inquiry.email.split('@')[0] + str(timezone.now().timestamp())[:5],
                                'first_name': inquiry.name.split()[0],
                                'last_name': ' '.join(inquiry.name.split()[1:]) if len(inquiry.name.split()) > 1 else '',
                                'phone_number': inquiry.phone,
                                'is_active': False  # Requires admin approval
                            }
                        )
                        if user_created:
                            user.set_unusable_password()
                            user.save()
                    
                    # Create Booking
                    guest_count = request.POST.get('guest_count', 50)
                    event_date = request.POST.get('event_date') or (timezone.now().date() + timedelta(days=30))
                    
                    booking = Booking.objects.create(
                        user=user,
                        event=event,
                        status='pending',
                        guest_count=int(guest_count) if guest_count else 50,
                        event_date=event_date,
                        venue_preference=request.POST.get('venue_preference', 'Not specified'),
                        contact_email=inquiry.email,
                        contact_phone=inquiry.phone,
                        special_requirements=inquiry.message,
                        total_amount=event.current_price
                    )
                    
                    # Send booking confirmation email
                    try:
                        send_mail(
                            subject=f'Booking Inquiry Received - {event.get_event_type_display()}',
                            message=f'''
                            Dear {inquiry.name},
                            
                            Thank you for your {event.get_event_type_display().lower()} booking inquiry with EventSphere!
                            
                            Event Type: {event.get_event_type_display()}
                            Expected Date: {booking.event_date}
                            Expected Guests: {booking.guest_count}
                            Venue Preference: {booking.venue_preference}
                            
                            Your inquiry is pending review. We will contact you within 24 hours to confirm details and discuss your requirements.
                            
                            Best regards,
                            EventSphere Team
                            ''',
                            from_email=settings.EMAIL_HOST_USER,
                            recipient_list=[inquiry.email],
                            fail_silently=True,
                        )
                    except Exception as e:
                        logger.error(f"Failed to send booking inquiry email: {str(e)}")
                
                except Exception as e:
                    logger.error(f"Failed to create booking from inquiry: {str(e)}")
                    messages.error(request, 'Failed to process booking inquiry. Please try again.')
            
            # Send general acknowledgment email
            try:
                send_mail(
                    subject='Thank you for contacting EventSphere',
                    message=f'''
                    Dear {inquiry.name},
                    
                    Thank you for reaching out to EventSphere. We have received your inquiry and will get back to you within 24 hours.
                    
                    Your inquiry type: {inquiry.get_inquiry_type_display()}
                    
                    Best regards,
                    EventSphere Team
                    ''',
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[inquiry.email],
                    fail_silently=True,
                )
            except Exception as e:
                logger.error(f"Failed to send contact acknowledgment: {str(e)}")
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Your message has been sent successfully!'})
            messages.success(request, 'Your message has been sent successfully! We will get back to you soon.')
            return redirect('contact')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                errors = {field: errors for field, errors in form.errors.items()}
                return JsonResponse({'success': False, 'error': errors}, status=400)
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
    else:
        form = ContactForm()
    
    return render(request, 'contact.html', {'form': form})

@login_required
def add_review(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    
    has_booking = Booking.objects.filter(
        user=request.user,
        event=event,
        status='completed'
    ).exists()
    
    if not has_booking:
        messages.error(request, 'You can only review events you have attended.')
        return redirect('event_detail', event_id=event.id)
    
    existing_review = EventReview.objects.filter(user=request.user, event=event).first()
    if existing_review:
        messages.warning(request, 'You have already reviewed this event.')
        return redirect('event_detail', event_id=event.id)
    
    if request.method == 'POST':
        form = EventReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.event = event
            review.save()
            
            messages.success(request, 'Thank you for your review! It will be published after approval.')
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventReviewForm()
    
    context = {
        'form': form,
        'event': event,
    }
    return render(request, 'add_review.html', context)

# Profile Management
@login_required
def profile(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Profile updated successfully!'})
            return redirect('profile')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                errors = {}
                for field, field_errors in form.errors.items():
                    errors[field] = field_errors
                return JsonResponse({'success': False, 'errors': errors}, status=400)
            
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
    else:
        form = UserUpdateForm(instance=request.user)
    
    bookings = None
    if not request.user.is_admin:
        bookings = Booking.objects.filter(user=request.user).order_by('-booked_at')[:5]
    
    context = {
        'form': form,
        'bookings': bookings,
    }
    return render(request, 'profile.html', context)

# Newsletter Subscription
@csrf_exempt
def newsletter_subscribe(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        if not email:
            return JsonResponse({'error': 'Email is required'}, status=400)
        
        subscription, created = NewsletterSubscription.objects.get_or_create(
            email=email,
            defaults={'is_active': True}
        )
        
        if created:
            return JsonResponse({'success': True, 'message': 'Successfully subscribed!'})
        elif subscription.is_active:
            return JsonResponse({'success': False, 'message': 'Email already subscribed'})
        else:
            subscription.is_active = True
            subscription.save()
            return JsonResponse({'success': True, 'message': 'Subscription reactivated!'})
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

# Event Type Specific Views
def wedding_page(request):
    events = Event.objects.filter(event_type='wedding', is_active=True)
    featured_event = events.filter(is_featured=True).first()
    
    context = {
        'events': events[:6],
        'featured_event': featured_event,
        'event_type': 'wedding',
    }
    return render(request, 'wedding.html', context)

def corporate_event_page(request):
    events = Event.objects.filter(event_type='corporate', is_active=True)
    featured_event = events.filter(is_featured=True).first()
    
    context = {
        'events': events[:6],
        'featured_event': featured_event,
        'event_type': 'corporate',
    }
    return render(request, 'corporate_event.html', context)

def private_event_page(request):
    events = Event.objects.filter(event_type='private', is_active=True)
    featured_event = events.filter(is_featured=True).first()
    
    context = {
        'events': events[:6],
        'featured_event': featured_event,
        'event_type': 'private',
    }
    return render(request, 'private_event.html', context)

@csrf_protect
def wedding_inquiry(request):
    if request.method == 'POST':
        try:
            with transaction.atomic():
                #Extract form data
                bride_name= request.POST.get('bride_name', '').strip()
                groom_name = request.POST.get('groom_name', '').strip()
                email=request.POST.get('email', '').strip()
                phone=request.POST.get('phone', '').strip()
                event_date = request.POST.get('event_date', '').strip()
                guest_count= request.POST.get('guest_count',100)
                venue_preference = request.POST.get('venue_preference', 'Not specified')
                budget_range=request.POST.get('budget_range','Not specified')
                wedding_style = request.POST.get('wedding_style', 'Not specified')
                services_needed = request.POST.get('services_needed', 'Full Wedding Planning')
                message = request.POST.get('message', '')
                newsletter_signup = request.POST.get('newsletter_signup') == 'on'
                
                # Validate required fields
                if not all([bride_name, groom_name,email,phone]):
                    return JsonResponse({
                        'success': False,
                        'error': {'general':['Please fill in all required fields.']}
                    }, status=400)
                
                # Create or get user
                full_name = f"{bride_name} & {groom_name}"
                user, user_created = User.objects.get_or_create(
                    email=email,
                    defaults={
                        'username': email.split('@')[0] + '_' + ''.join(secrets.choice(string.digits) for _ in range(4)),
                        'first_name': bride_name,
                        'last_name': groom_name,
                        'phone_number': phone,
                        'is_active': True,  # Auto-approve wedding inquiries
                    }
                )
                
                if user_created:
                    # Set a random password for new users
                    user.set_unusable_password()
                    user.save()
                    
                # Get or create wedding event template
                wedding_event, event_created = Event.objects.get_or_create(
                    name='Custom Wedding Planning',
                    event_type='wedding',
                    defaults={
                        'short_description': 'Personalized wedding planning service',
                        'description': 'Complete wedding planning service tailored to your unique vision and requirements.',
                        'price': 15000.00,  # Default premium package price
                        'capacity': 500,
                        'min_guests': 20,
                        'max_guests': 1000,
                        'location': 'Venue to be determined',
                        'address': 'Location based on client preference',
                        'date': timezone.now() + timedelta(days=90),  # Default 3 months from now
                        'venue_type': 'flexible',
                        'features': 'Full planning service, Vendor coordination, Design consultation, Day-of coordination',
                        'inclusions': 'Planning meetings, Vendor management, Timeline creation, Emergency kit',
                        'is_active': True,
                        'is_featured': True,
                    }
                )
                
                # Parse event date
                parsed_event_date = None
                if event_date:
                    try:
                        parsed_event_date = datetime.strptime(event_date, '%Y-%m-%d').date()
                    except ValueError:
                        parsed_event_date = timezone.now().date() + timedelta(days=180)  # Default 6 months
                else:
                    parsed_event_date = timezone.now().date() + timedelta(days=180)
                
                # Determine pricing based on budget range
                pricing_map = {
                    '$5,000 - $10,000': 7500.00,
                    '$10,000 - $25,000': 17500.00,
                    '$25,000 - $50,000': 37500.00,
                    '$50,000 - $100,000': 75000.00,
                    '$100,000+': 100000.00,
                }
                estimated_amount = pricing_map.get(budget_range, 15000.00)
                
                # Create booking
                booking = Booking.objects.create(
                    user=user,
                    event=wedding_event,
                    status='pending',
                    guest_count=int(guest_count) if guest_count else 100,
                    event_date=parsed_event_date,
                    event_time=timezone.now().time().replace(hour=18, minute=0),  # Default 6 PM
                    venue_preference=venue_preference,
                    contact_email=email,
                    contact_phone=phone,
                    special_requirements=f"""
Wedding Details:
- Bride: {bride_name}
- Groom: {groom_name}
- Style: {wedding_style}
- Services Needed: {services_needed}
- Budget Range: {budget_range}

Special Requirements:
{message}
                    """.strip(),
                    total_amount=estimated_amount,
                    booking_notes=f"Wedding inquiry from {full_name}. Budget: {budget_range}. Style: {wedding_style}."
                )
                
                # Create contact inquiry record
                ContactInquiry.objects.create(
                    name=full_name,
                    email=email,
                    phone=phone,
                    inquiry_type='booking',
                    subject=f'Wedding Planning Inquiry - {full_name}',
                    message=f"""
Wedding Planning Request:
Bride: {bride_name}
Groom: {groom_name}
Preferred Date: {event_date or 'Not specified'}
Expected Guests: {guest_count}
Venue Preference: {venue_preference}
Budget Range: {budget_range}
Wedding Style: {wedding_style}
Services Needed: {services_needed}

Message: {message}
                    """.strip()
                )
                
                # Newsletter signup
                if newsletter_signup:
                    NewsletterSubscription.objects.get_or_create(
                        email=email,
                        defaults={'is_active': True}
                    )
                
                # Send confirmation email
                try:
                    send_mail(
                        subject=f'Wedding Inquiry Received - {full_name}',
                        message=f'''
Dear {bride_name} and {groom_name},

Thank you for choosing EventSphere for your special day! We're thrilled to help you create the wedding of your dreams.

Your Wedding Inquiry Details:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Couple: {full_name}
Preferred Date: {event_date or 'To be discussed'}
Expected Guests: {guest_count}
Venue Preference: {venue_preference}
Budget Range: {budget_range}
Wedding Style: {wedding_style}
Services Needed: {services_needed}

What's Next?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Our wedding planning team will review your inquiry and contact you within 24 hours to:
• Schedule your complimentary consultation
• Discuss your vision in detail
• Present customized planning options
• Answer any questions you may have

Your inquiry reference: #{booking.id}

We can't wait to bring your wedding vision to life!

Warm regards,
The EventSphere Wedding Team

📧 weddings@eventsphere.com
📞 +91 1234567890
🌐 www.eventsphere.com
                        ''',
                        from_email=settings.EMAIL_HOST_USER,
                        recipient_list=[email],
                        fail_silently=True,
                    )
                    
                    # Send notification to admin
                    admin_emails = User.objects.filter(is_admin=True).values_list('email', flat=True)
                    if admin_emails:
                        send_mail(
                            subject=f'New Wedding Inquiry - {full_name}',
                            message=f'''
New Wedding Booking Inquiry Received!

Couple: {full_name}
Email: {email}
Phone: {phone}
Preferred Date: {event_date or 'Not specified'}
Guests: {guest_count}
Budget: {budget_range}
Style: {wedding_style}
Services: {services_needed}

Booking ID: #{booking.id}

Please log in to the admin panel to review and follow up.
                            ''',
                            from_email=settings.EMAIL_HOST_USER,
                            recipient_list=list(admin_emails),
                            fail_silently=True,
                        )
                except Exception as e:
                    logger.error(f"Failed to send wedding inquiry emails: {str(e)}")
                
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True, 
                        'message': 'Your wedding inquiry has been submitted successfully!',
                        'booking_id': booking.id
                    })
                
                messages.success(request, f'Thank you {full_name}! Your wedding inquiry has been submitted. We will contact you within 24 hours.')
                return redirect('wedding_page')
                
        except Exception as e:
            logger.error(f"Wedding inquiry error: {str(e)}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False, 
                    'errors': {'general': ['Something went wrong. Please try again.']}
                }, status=500)
            
            messages.error(request, 'Something went wrong. Please try again.')
            return redirect('wedding_page')
    
    return redirect('wedding_page')


# AJAX Views for Admin Dashboard
@login_required
@user_passes_test(is_admin)
def refresh_dashboard_data(request):
    try:
        recent_bookings = Booking.objects.filter(
            booked_at__gte=timezone.now() - timedelta(minutes=30)
        ).count()
        
        recent_users = User.objects.filter(
            date_joined__gte=timezone.now() - timedelta(hours=1)
        ).count()
        
        pending_bookings = Booking.objects.filter(status='pending').count()
        
        return JsonResponse({
            'success': True,
            'data': {
                'newBookings': recent_bookings,
                'newUsers': recent_users,
                'pendingBookings': pending_bookings,
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

# Search and Filter Views
def search_events(request):
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    events = Event.objects.filter(
        Q(name__icontains=query) | 
        Q(description__icontains=query) |
        Q(location__icontains=query),
        is_active=True
    )[:10]
    
    results = [{
        'id': event.id,
        'name': event.name,
        'type': event.get_event_type_display(),
        'location': event.location,
        'price': str(event.current_price),
        'image': event.main_image.url if event.main_image else None,
    } for event in events]
    
    return JsonResponse({'results': results})

# Error Handlers
def handler404(request, exception):
    return render(request, '404.html', status=404)

def handler500(request):
    return render(request, '500.html', status=500)

# @login_required
# @user_passes_test(is_admin)
# def add_event(request):
#     if request.method == 'POST':
#         form = EventForm(request.POST, request.FILES)
#         if form.is_valid():
#             event = form.save()
#             messages.success(request, f'Event "{event.name}" added successfully!')
#             return redirect('admin_panel')
#         else:
#             for field, errors in form.errors.items():
#                 for error in errors:
#                     messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
#     else:
#         form = EventForm()
    
#     return render(request, 'add_event.html', {'form': form})

# @login_required
# @user_passes_test(is_admin)
# def update_event(request, event_id):
#     event = get_object_or_404(Event, id=event_id)
    
#     if request.method == 'POST':
#         form = EventForm(request.POST, request.FILES, instance=event)
#         if form.is_valid():
#             form.save()
#             messages.success(request, f'Event "{event.name}" updated successfully!')
#             return redirect('admin_panel')
#         else:
#             for field, errors in form.errors.items():
#                 for error in errors:
#                     messages.error(request, f"{field.replace('_', ' ').title()}: {error}")
#     else:
#         form = EventForm(instance=event)
    
#     context = {
#         'form': form,
#         'event': event,
#         'gallery_images': event.gallery_images.all()
#     }
#     return render(request, 'update_event.html', context)

# Gallery Management Views
# @login_required
# @user_passes_test(is_admin)
# def upload_event_images(request):
#     if request.method == 'POST':
#         form = MultipleImageUploadForm(request.POST, request.FILES)
#         if form.is_valid():
#             event = form.cleaned_data['event']
#             images = request.FILES.getlist('images')
#             for i, image in enumerate(images):
#                 EventGallery.objects.create(
#                     event=event,
#                     image=image,
#                     title=f'{event.name} - Image {i+1}',
#                     order=i
#                 )
#             messages.success(request, f'{len(images)} images uploaded successfully!')
#             return redirect('update_event', event_id=event.id)
#         else:
#             for field, error_list in form.errors.items():
#                 for error in error_list:
#                     messages.error(request, f"{field}: {error}")
#             return redirect('update_event', event_id=request.POST.get('event'))
#     return redirect('admin_panel')

# @login_required
# @user_passes_test(is_admin)
# @require_http_methods(["DELETE"])
# def delete_gallery_image(request, image_id):
#     try:
#         image = get_object_or_404(EventGallery, id=image_id)
#         image.delete()
#         return JsonResponse({'success': True})
#     except Exception as e:
#         return JsonResponse({'error': str(e)}, status=500)


# Enhanced contact view to handle booking inquiries better