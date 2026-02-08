from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Movie(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    duration = models.IntegerField(help_text="Duration in minutes")
    genre = models.CharField(max_length=100)
    release_date = models.DateField()
    poster = models.ImageField(upload_to='posters/', blank=True, null=True)
    trailer_url = models.URLField(blank=True, null=True)
    rating = models.DecimalField(
        max_digits=3, 
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-release_date']

class Theater(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    total_seats = models.IntegerField()
    seat_layout = models.JSONField(default=dict, blank=True, null=True)  # Store seat arrangement
    
    def __str__(self):
        return f"{self.name} - {self.location}"

class ShowTime(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='showtimes')
    theater = models.ForeignKey(Theater, on_delete=models.CASCADE, related_name='showtimes')
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    price = models.DecimalField(max_digits=6, decimal_places=2)
    available_seats = models.IntegerField()
    
    def __str__(self):
        return f"{self.movie.title} - {self.date} {self.start_time}"
    
    @property
    def is_past(self):
        """Check if showtime is in the past"""
        show_datetime = timezone.datetime.combine(self.date, self.start_time)
        return show_datetime < timezone.now()

class Booking(models.Model):
    STATUS_CHOICES = [
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('pending', 'Pending'),
    ]
    
    PAYMENT_METHODS = [
        ('cash_on_delivery', 'Cash on Delivery'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    showtime = models.ForeignKey(ShowTime, on_delete=models.CASCADE, related_name='bookings')
    seats = models.IntegerField()
    total_price = models.DecimalField(max_digits=8, decimal_places=2)
    booking_date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='confirmed')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash_on_delivery')
    payment_id = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return f"Booking #{self.id} - {self.user.username}"
    
    def can_cancel(self):
        """Check if booking can be cancelled (3 hours before showtime)"""
        show_datetime = timezone.datetime.combine(self.showtime.date, self.showtime.start_time)
        time_difference = show_datetime - timezone.now()
        return time_difference.total_seconds() >= 10800  # 3 hours in seconds
    
    class Meta:
        ordering = ['-booking_date']