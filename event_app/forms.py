from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import User, Event, Booking, EventReview, ContactInquiry
from datetime import date, datetime
from django.forms.widgets import  ClearableFileInput
import re

# Enhanced User Registration Form
class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email'
        })
    )
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'First Name'
        })
    )
    last_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Last Name'
        })
    )
    phone_number = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Phone Number'
        })
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'email', 'phone_number', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a username'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password'
        })

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("Email already exists")
        return email

    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number')
        if phone and not re.match(r'^\+?1?\d{9,15}$', phone):
            raise ValidationError("Enter a valid phone number")
        return phone

# Enhanced User Update Form
class UserUpdateForm(forms.ModelForm):
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'date_of_birth', 'address']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# Enhanced Event Form
class EventForm(forms.ModelForm):
    date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )
    end_date = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )

    class Meta:
        model = Event
        fields = [
            'name', 'short_description', 'description', 'main_image', 'event_type', 
            'venue_type', 'date', 'end_date', 'price', 'discounted_price', 
            'capacity', 'min_guests', 'max_guests', 'location', 'address',
            'features', 'inclusions', 'exclusions', 'terms_conditions',
            'is_active', 'is_featured'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'short_description': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'main_image': forms.FileInput(attrs={'class': 'form-control'}),
            'event_type': forms.Select(attrs={'class': 'form-control'}),
            'venue_type': forms.Select(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discounted_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'capacity': forms.NumberInput(attrs={'class': 'form-control'}),
            'min_guests': forms.NumberInput(attrs={'class': 'form-control'}),
            'max_guests': forms.NumberInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'features': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Feature 1, Feature 2, Feature 3'}),
            'inclusions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Inclusion 1, Inclusion 2, Inclusion 3'}),
            'exclusions': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'terms_conditions': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        date = cleaned_data.get('date')
        end_date = cleaned_data.get('end_date')
        price = cleaned_data.get('price')
        discounted_price = cleaned_data.get('discounted_price')
        min_guests = cleaned_data.get('min_guests')
        max_guests = cleaned_data.get('max_guests')

        # Validate dates
        if date and date <= datetime.now():
            raise ValidationError("Event date must be in the future")
        
        if end_date and date and end_date <= date:
            raise ValidationError("End date must be after start date")

        # Validate prices
        if discounted_price and price and discounted_price >= price:
            raise ValidationError("Discounted price must be less than regular price")

        # Validate guest limits
        if min_guests and max_guests and min_guests > max_guests:
            raise ValidationError("Minimum guests cannot be more than maximum guests")

        return cleaned_data

# Event Gallery Form
# class EventGalleryForm(forms.ModelForm):
#     class Meta:
#         model = EventGallery
#         fields = ['image', 'title', 'description', 'is_featured', 'order']
#         widgets = {
#             'image': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
#             'title': forms.TextInput(attrs={'class': 'form-control'}),
#             'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
#             'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
#             'order': forms.NumberInput(attrs={'class': 'form-control'}),
#         }

# Multiple Image Upload Form
# class MultipleImageUploadForm(forms.Form):
#     images = forms.FileField(
#         widget=forms.ClearableFileInput(attrs={
#             'class': 'form-control',
#             'accept': 'image/*'
#         }),
#         help_text='Upload one image at a time.'
     
#     )
#     event = forms.ModelChoiceField(
#         queryset=Event.objects.all(),
#         widget=forms.Select(attrs={'class': 'form-control'})
#     )
   
# Enhanced Booking Form
class BookingForm(forms.ModelForm):
    event_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    event_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'})
    )

    class Meta:
        model = Booking
        fields = [
            'guest_count', 'event_date', 'event_time', 'venue_preference',
            'special_requirements', 'contact_phone', 'contact_email'
        ]
        widgets = {
            'guest_count': forms.NumberInput(attrs={'class': 'form-control', 'min': '1'}),
            'venue_preference': forms.TextInput(attrs={'class': 'form-control'}),
            'special_requirements': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.event = kwargs.pop('event', None)
        super().__init__(*args, **kwargs)
        
        if self.event:
            self.fields['guest_count'].widget.attrs.update({
                'min': self.event.min_guests,
                'max': self.event.max_guests
            })

    def clean_event_date(self):
        event_date = self.cleaned_data.get('event_date')
        if event_date <= date.today():
            raise ValidationError("Event date must be in the future")
        return event_date

    def clean_guest_count(self):
        guest_count = self.cleaned_data.get('guest_count')
        if self.event:
            if guest_count < self.event.min_guests:
                raise ValidationError(f"Minimum {self.event.min_guests} guests required")
            if guest_count > self.event.max_guests:
                raise ValidationError(f"Maximum {self.event.max_guests} guests allowed")
        return guest_count

# Event Review Form
class EventReviewForm(forms.ModelForm):
    class Meta:
        model = EventReview
        fields = ['rating', 'title', 'comment']
        widgets = {
            'rating': forms.RadioSelect(choices=[(i, i) for i in range(1, 6)]),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

# Enhanced Contact Form with Wedding Inquiry Type
class ContactForm(forms.ModelForm):
    INQUIRY_TYPES = [
        ('general', 'General Inquiry'),
        ('booking', 'Wedding Booking Inquiry'),
        ('corporate', 'Corporate Event'),
        ('private', 'Private Event'),
        ('support', 'Customer Support'),
        ('partnership', 'Partnership Opportunity'),
    ]
    
    inquiry_type = forms.ChoiceField(
        choices=INQUIRY_TYPES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = ContactInquiry
        fields = ['name', 'email', 'phone', 'inquiry_type', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
        }

# Wedding Inquiry Form
class WeddingInquiryForm(forms.Form):
    # Couple Information
    bride_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': "Bride's First Name"
        })
    )
    groom_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': "Groom's First Name"
        })
    )
    
    # Contact Information
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email Address'
        })
    )
    phone = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Phone Number'
        })
    )
    
    # Event Details
    event_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )
    guest_count = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=1000,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '150'
        })
    )
    
    # Venue and Style Preferences
    VENUE_CHOICES = [
        ('', 'Select venue type'),
        ('garden', 'Garden/Outdoor'),
        ('ballroom', 'Ballroom'),
        ('beach', 'Beach'),
        ('church', 'Church'),
        ('destination', 'Destination'),
        ('other', 'Other'),
    ]
    
    venue_preference = forms.ChoiceField(
        choices=VENUE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    BUDGET_CHOICES = [
        ('', 'Select budget'),
        ('5000-10000', '$5,000 - $10,000'),
        ('10000-25000', '$10,000 - $25,000'),
        ('25000-50000', '$25,000 - $50,000'),
        ('50000-100000', '$50,000 - $100,000'),
        ('100000+', '$100,000+'),
    ]
    
    budget_range = forms.ChoiceField(
        choices=BUDGET_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    STYLE_CHOICES = [
        ('', 'Select style'),
        ('traditional', 'Traditional'),
        ('modern', 'Modern'),
        ('rustic', 'Rustic'),
        ('vintage', 'Vintage'),
        ('boho', 'Boho'),
        ('luxury', 'Luxury'),
        ('minimalist', 'Minimalist'),
    ]
    
    wedding_style = forms.ChoiceField(
        choices=STYLE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    SERVICE_CHOICES = [
        ('', 'Select primary service'),
        ('full_planning', 'Full Wedding Planning'),
        ('day_coordination', 'Day-of Coordination'),
        ('partial_planning', 'Partial Planning'),
        ('venue_finding', 'Venue Finding'),
        ('vendor_management', 'Vendor Management'),
        ('design_decor', 'Design & Decor'),
    ]
    
    services_needed = forms.ChoiceField(
        choices=SERVICE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    # Additional Information
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Share your wedding dreams, special requirements, cultural preferences, or any specific ideas you have in mind...'
        })
    )
    
    newsletter_signup = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    def clean_event_date(self):
        event_date = self.cleaned_data.get('event_date')
        if event_date and event_date <= date.today():
            raise ValidationError("Wedding date must be in the future")
        return event_date
    
    def clean_guest_count(self):
        guest_count = self.cleaned_data.get('guest_count')
        if guest_count and (guest_count < 1 or guest_count > 1000):
            raise ValidationError("Guest count must be between 1 and 1000")
        return guest_count
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and not re.match(r'^\+?1?\d{9,15}$', phone):
            raise ValidationError("Enter a valid phone number")
        return phone

# Admin Booking Management Form
class BookingManagementForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['status', 'payment_status', 'advance_amount', 'notes']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'payment_status': forms.Select(attrs={'class': 'form-control'}),
            'advance_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

# Quick Booking Confirmation Form for Admin
class QuickBookingConfirmForm(forms.Form):
    STATUS_CHOICES = [
        ('confirmed', 'Confirm Booking'),
        ('cancelled', 'Cancel Booking'),
        ('completed', 'Mark as Completed'),
    ]
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control', 
            'rows': 3,
            'placeholder': 'Add any notes about this booking...'
        })
    )
    
    
# Newsletter Subscription Form
class NewsletterForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )