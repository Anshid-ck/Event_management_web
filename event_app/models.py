from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from PIL import Image
from decimal import Decimal
import os

# Custom User Model
class User(AbstractUser):
    email = models.EmailField(unique=True)
    is_admin = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(blank=True, null=True)
    address = models.TextField(blank=True)

    REQUIRED_FIELDS = ['email']
    
    def __str__(self):
        return self.username

# Event Model with Enhanced Features
class Event(models.Model):
    EVENT_TYPES = [
        ('wedding', 'Wedding'),
        ('corporate', 'Corporate Event'),
        ('private', 'Private Event'),
        ('birthday', 'Birthday'),
        ('anniversary', 'Anniversary'),
        ('conference', 'Conference'),
        ('product_launch', 'Product Launch'),
        ('team_building', 'Team Building'),
    ]
    
    VENUE_TYPES = [
        ('indoor', 'Indoor'),
        ('outdoor', 'Outdoor'),
        ('hybrid', 'Hybrid'),
    ]
    
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    short_description = models.TextField(default='No short description provided')   # Brief description for cards
    main_image = models.ImageField(upload_to='image/', null=True, blank=True)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    venue_type = models.CharField(max_length=20, choices=VENUE_TYPES, default='indoor')
    date = models.DateTimeField()
    end_date = models.DateTimeField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discounted_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    capacity = models.PositiveIntegerField(default=50)
    min_guests = models.PositiveIntegerField(default=1)
    max_guests = models.PositiveIntegerField(default=500)
    location = models.CharField(max_length=255, default='Not specified')
    address = models.CharField(max_length=255, default='Not specified')
    features = models.TextField(null=True, blank=True)
    inclusions = models.TextField(null=True, blank=True)
    exclusions = models.TextField(null=True, blank=True)
    terms_conditions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    views_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
    
    @property
    def current_price(self):
        return self.discounted_price if self.discounted_price else self.price
    
    @property
    def discount_percentage(self):
        if self.discounted_price and self.discounted_price < self.price:
            return int(((self.price - self.discounted_price) / self.price) * 100)
        return 0
    
    @property
    def features_list(self):
        return [feature.strip() for feature in self.features.split(',') if feature.strip()]
    
    @property
    def inclusions_list(self):
        return [inclusion.strip() for inclusion in self.inclusions.split(',') if inclusion.strip()]

# Event Gallery Model for Multiple Photos
class EventGallery(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='event_gallery/')
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', '-uploaded_at']
        verbose_name_plural = "Event Galleries"
    
    def __str__(self):
        return f"{self.event.name} - Image {self.id}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        # Resize image if too large
        if self.image:
            img = Image.open(self.image.path)
            if img.height > 800 or img.width > 1200:
                img.thumbnail((1200, 800), Image.Resampling.LANCZOS)
                img.save(self.image.path, quality=85, optimize=True)

# Enhanced Booking Model
class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    
    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('partial', 'Partial'),
        ('completed', 'Completed'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='pending')
    guest_count = models.IntegerField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    advance_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    booked_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    canceled_at = models.DateTimeField(null=True, blank=True)
    event_date = models.DateField(null=True, blank=True)
    event_time = models.TimeField(null=True, blank=True)
    venue_preference = models.CharField(max_length=255, default='Not specified')
    special_requirements = models.TextField(blank=True)
    contact_phone = models.CharField(max_length=20, null=True, blank=True)
    contact_email = models.EmailField(null=True, blank=True)
    notes = models.TextField(blank=True, help_text="Admin notes")
    booking_notes = models.TextField(blank=True, help_text="Internal notes about this booking")
    venue_preference = models.CharField(max_length=200, blank=True)
    wedding_style = models.CharField(max_length=100, blank=True)
    services_needed = models.CharField(max_length=200, blank=True)
    budget_range = models.CharField(max_length=100, blank=True)
    
    class Meta:
        unique_together = ('user', 'event', 'event_date')
        ordering = ['-booked_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.event.name} ({self.status})"

# Event Reviews and Ratings
class EventReview(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, null=True, blank=True)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200)
    comment = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('event', 'user')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.event.name} - {self.rating}/5 by {self.user.username}"

# Contact Inquiries
class ContactInquiry(models.Model):
    INQUIRY_TYPES = [
        ('general', 'General Inquiry'),
        ('booking', 'Booking Inquiry'),
        ('complaint', 'Complaint'),
        ('suggestion', 'Suggestion'),
    ]
    
    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=15, blank=True)
    inquiry_type = models.CharField(max_length=20, choices=INQUIRY_TYPES, default='general')
    subject = models.CharField(max_length=300)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Contact Inquiries"
    
    def __str__(self):
        return f"{self.name} - {self.subject}"

# Newsletter Subscription
class NewsletterSubscription(models.Model):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.email