from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout
from django.db.models import Q
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db import transaction

from .models import Movie, Theater, ShowTime, Booking
from .forms import MovieForm, ShowTimeForm, BookingForm

# =================== Helper Functions ===================
def is_admin_user(user):
    """Check if user is admin/staff"""
    return user.is_authenticated and user.is_staff

# =================== Authentication Views ===================
def home(request):
    """Home page with featured movies"""
    featured_movies = Movie.objects.all()[:6]
    return render(request, 'home.html', {'featured_movies': featured_movies})

def register(request):
    """User registration"""
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect('home')
        else:
            messages.error(request, "Registration failed. Please check your information.")
    else:
        form = UserCreationForm()
    return render(request, 'auth/register.html', {'form': form})

def login_view(request):
    """User login"""
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, "Login successful!")
            
            # Redirect to next parameter if exists
            next_url = request.POST.get('next') or request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    
    # Get next parameter for redirect
    next_param = request.GET.get('next', '')
    
    return render(request, 'auth/login.html', {
        'form': form,
        'next': next_param
    })

@login_required
def logout_view(request):
    """User logout"""
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')

# =================== Movie Views ===================
class MovieListView(ListView):
    model = Movie
    template_name = 'bookings/movie_list.html'
    context_object_name = 'movies'
    paginate_by = 8
    
    def get_queryset(self):
        queryset = super().get_queryset().order_by('-release_date')
        genre = self.request.GET.get('genre')
        search = self.request.GET.get('search')
        
        if genre and genre != 'all':
            queryset = queryset.filter(genre__icontains=genre)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | 
                Q(description__icontains=search) |
                Q(genre__icontains=search)
            )
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get unique genres for filter dropdown
        context['genres'] = Movie.objects.values_list('genre', flat=True).distinct()
        return context

class MovieDetailView(DetailView):
    model = Movie
    template_name = 'bookings/movie_detail.html'
    context_object_name = 'movie'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get upcoming showtimes only (today or future)
        today = timezone.now().date()
        context['showtimes'] = ShowTime.objects.filter(
            movie=self.object,
            date__gte=today
        ).select_related('theater').order_by('date', 'start_time')
        return context

class MovieCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
    model = Movie
    form_class = MovieForm
    template_name = 'bookings/movie_form.html'
    success_url = reverse_lazy('movie_list')
    login_url = 'login'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def handle_no_permission(self):
        messages.error(self.request, "Only admin users can add movies.")
        return redirect('movie_list')
    
    def form_valid(self, form):
        messages.success(self.request, "Movie added successfully!")
        return super().form_valid(form)
    
    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)

class MovieUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Movie
    form_class = MovieForm
    template_name = 'bookings/movie_form.html'
    success_url = reverse_lazy('movie_list')
    login_url = 'login'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def handle_no_permission(self):
        messages.error(self.request, "Only admin users can edit movies.")
        return redirect('movie_list')
    
    def form_valid(self, form):
        messages.success(self.request, "Movie updated successfully!")
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Edit Movie: {self.object.title}'
        return context

class MovieDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Movie
    template_name = 'bookings/movie_confirm_delete.html'
    success_url = reverse_lazy('movie_list')
    login_url = 'login'
    context_object_name = 'movie'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def handle_no_permission(self):
        messages.error(self.request, "Only admin users can delete movies.")
        return redirect('movie_list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, f"'{self.get_object().title}' has been deleted successfully!")
        return super().delete(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['confirm_message'] = f'Are you sure you want to delete "{self.object.title}"? This action cannot be undone.'
        return context

# =================== ShowTime Views ===================
@login_required
def showtime_list(request, movie_id=None):
    """List showtimes, optionally filtered by movie"""
    today = timezone.now().date()
    
    if movie_id:
        movie = get_object_or_404(Movie, id=movie_id)
        showtimes = ShowTime.objects.filter(movie=movie, date__gte=today)
    else:
        showtimes = ShowTime.objects.filter(date__gte=today)
        movie = None
    
    showtimes = showtimes.select_related('movie', 'theater').order_by('date', 'start_time')
    
    return render(request, 'bookings/showtime_list.html', {
        'showtimes': showtimes,
        'movie': movie,
    })

# =================== Booking Views ===================
@login_required
def book_ticket(request, showtime_id):
    """Book tickets for a showtime with Cash on Delivery"""
    showtime = get_object_or_404(ShowTime, id=showtime_id)
    
    # Check if showtime is in the past - FIX TIMEZONE ISSUE
    try:
        # Combine date and time, make it timezone-aware
        show_datetime = timezone.datetime.combine(
            showtime.date, 
            showtime.start_time,
            tzinfo=timezone.get_current_timezone()
        )
        
        if show_datetime < timezone.now():
            messages.error(request, "Cannot book tickets for past showtimes.")
            return redirect('movie_detail', pk=showtime.movie.id)
    except Exception as e:
        # If there's an error with datetime comparison, skip the check
        print(f"Datetime comparison error: {e}")
        pass
    
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            seats = form.cleaned_data['seats']
            
            # Validate seat availability
            if seats <= 0:
                messages.error(request, "Please select at least 1 seat.")
                return redirect('book_ticket', showtime_id=showtime_id)
                
            if seats > showtime.available_seats:
                messages.error(request, f"Only {showtime.available_seats} seat(s) available!")
                return redirect('book_ticket', showtime_id=showtime_id)
            
            if seats > 10:  # Limit per booking
                messages.error(request, "Maximum 10 seats per booking.")
                return redirect('book_ticket', showtime_id=showtime_id)
            
            # Use transaction to ensure data consistency
            with transaction.atomic():
                # Create booking
                booking = form.save(commit=False)
                booking.user = request.user
                booking.showtime = showtime
                booking.total_price = seats * showtime.price
                booking.status = 'confirmed'
                booking.payment_method = 'cash_on_delivery'
                booking.save()
                
                # Update available seats
                showtime.available_seats -= seats
                showtime.save()
            
            # Send email confirmation (optional)
            try:
                if request.user.email:
                    send_mail(
                        subject=f'🎬 Movie Booking Confirmation #{booking.id}',
                        message=f'''Dear {request.user.username},

Your booking has been confirmed!

📌 Booking Details:
• Booking ID: #{booking.id}
• Movie: {showtime.movie.title}
• Theater: {showtime.theater.name}
• Date: {showtime.date.strftime("%d %B %Y")}
• Time: {showtime.start_time.strftime("%I:%M %p")}
• Seats: {seats}
• Total Amount: ₹{booking.total_price}
• Payment Method: Cash on Delivery

📍 Theater Address:
{showtime.theater.location}

📋 Important Instructions:
1. Please arrive 30 minutes before showtime
2. Bring this booking ID (#{booking.id}) and your ID proof
3. Pay cash at the theater counter
4. Tickets are non-refundable but can be cancelled 3 hours before showtime

Thank you for choosing MovieBook!
Enjoy your movie! 🎥

Best regards,
MovieBook Team''',
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[request.user.email],
                        fail_silently=True,
                    )
            except Exception as e:
                print(f"Email error: {e}")  # For debugging
            
            messages.success(request, f"Booking confirmed! Booking ID: #{booking.id}")
            return redirect('booking_confirmation', booking_id=booking.id)
    else:
        form = BookingForm(initial={'showtime': showtime, 'seats': 1})
    
    return render(request, 'bookings/book_ticket.html', {
        'form': form,
        'showtime': showtime
    })
    
@login_required
def booking_confirmation(request, booking_id):
    """Display booking confirmation with Cash on Delivery details"""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    return render(request, 'bookings/booking_confirmation.html', {'booking': booking})

@login_required
def my_bookings(request):
    """View user's bookings"""
    bookings = Booking.objects.filter(
        user=request.user
    ).select_related(
        'showtime__movie', 'showtime__theater'
    ).order_by('-booking_date')
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})

@login_required
def cancel_booking(request, booking_id):
    """Cancel a booking"""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    
    # Check if booking can be cancelled (3 hours before showtime)
    show_datetime = timezone.datetime.combine(
        booking.showtime.date, 
        booking.showtime.start_time
    )
    time_difference = show_datetime - timezone.now()
    
    if time_difference.total_seconds() < 10800:  # 3 hours in seconds
        messages.error(request, "Bookings can only be cancelled up to 3 hours before showtime.")
        return redirect('my_bookings')
    
    if request.method == 'POST':
        with transaction.atomic():
            booking.status = 'cancelled'
            booking.save()
            
            # Return seats to available pool
            showtime = booking.showtime
            showtime.available_seats += booking.seats
            showtime.save()
        
        messages.success(request, "Booking cancelled successfully!")
        return redirect('my_bookings')
    
    return render(request, 'bookings/cancel_booking.html', {'booking': booking})

# =================== ShowTime Management Views (Admin Only) ===================
@login_required
@user_passes_test(is_admin_user)
def add_showtime(request):
    """Add a new showtime (admin only)"""
    movies = Movie.objects.all()
    theaters = Theater.objects.all()
    
    if request.method == 'POST':
        form = ShowTimeForm(request.POST)
        if form.is_valid():
            showtime = form.save()
            messages.success(request, f"Showtime added successfully for {showtime.movie.title}")
            return redirect('manage_showtimes')
        else:
            # Print form errors to console for debugging
            print("Form errors:", form.errors)
            messages.error(request, "Please correct the errors below.")
    else:
        form = ShowTimeForm(initial={
            'date': timezone.now().date(),
            'start_time': '18:00',
            'price': 350,
            'available_seats': 100,
        })
    
    return render(request, 'bookings/showtime_form.html', {
        'form': form,
        'movies': movies,
        'theaters': theaters,
        'title': 'Add Showtime'
    })
    
@login_required
@user_passes_test(is_admin_user)
def edit_showtime(request, pk):
    """Edit a showtime (admin only)"""
    showtime = get_object_or_404(ShowTime, pk=pk)
    movies = Movie.objects.all()
    theaters = Theater.objects.all()
    
    if request.method == 'POST':
        form = ShowTimeForm(request.POST, instance=showtime)
        if form.is_valid():
            form.save()
            messages.success(request, "Showtime updated successfully!")
            return redirect('manage_showtimes')
    else:
        form = ShowTimeForm(instance=showtime)
    
    return render(request, 'bookings/showtime_form.html', {
        'form': form,
        'showtime': showtime,
        'movies': movies,
        'theaters': theaters,
        'title': f'Edit Showtime: {showtime.movie.title}'
    })

@login_required
@user_passes_test(is_admin_user)
def delete_showtime(request, pk):
    """Delete a showtime (admin only)"""
    showtime = get_object_or_404(ShowTime, pk=pk)
    
    # Check if showtime has bookings
    if showtime.bookings.exists():
        messages.error(request, "Cannot delete showtime because it has existing bookings.")
        return redirect('manage_showtimes')
    
    if request.method == 'POST':
        movie_title = showtime.movie.title
        showtime.delete()
        messages.success(request, f"Showtime for '{movie_title}' deleted successfully!")
        return redirect('manage_showtimes')
    
    return render(request, 'bookings/showtime_confirm_delete.html', {'showtime': showtime})

# =================== Admin Management Views ===================
@login_required
@user_passes_test(is_admin_user)
def admin_dashboard(request):
    """Admin dashboard for managing movies and bookings"""
    total_movies = Movie.objects.count()
    total_bookings = Booking.objects.count()
    total_theaters = Theater.objects.count()
    total_showtimes = ShowTime.objects.count()
    
    # Recent bookings
    recent_bookings = Booking.objects.select_related(
        'user', 'showtime__movie', 'showtime__theater'
    ).order_by('-booking_date')[:10]
    
    context = {
        'total_movies': total_movies,
        'total_bookings': total_bookings,
        'total_theaters': total_theaters,
        'total_showtimes': total_showtimes,
        'recent_bookings': recent_bookings,
    }
    return render(request, 'bookings/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin_user)
def manage_showtimes(request):
    """Manage showtimes (admin only)"""
    showtimes = ShowTime.objects.select_related('movie', 'theater').order_by('-date', 'start_time')
    
    # Filter options
    filter_date = request.GET.get('date')
    filter_movie = request.GET.get('movie')
    
    if filter_date:
        showtimes = showtimes.filter(date=filter_date)
    if filter_movie:
        showtimes = showtimes.filter(movie_id=filter_movie)
    
    # Statistics
    today = timezone.now().date()
    upcoming_count = showtimes.filter(date__gte=today).count()
    past_count = showtimes.filter(date__lt=today).count()
    low_availability_count = showtimes.filter(available_seats__lt=10, available_seats__gt=0).count()
    
    # Get filter options
    movies = Movie.objects.all()
    
    return render(request, 'bookings/manage_showtimes.html', {
        'showtimes': showtimes,
        'movies': movies,
        'upcoming_count': upcoming_count,
        'past_count': past_count,
        'low_availability_count': low_availability_count,
        'filter_date': filter_date,
        'filter_movie': filter_movie,
    })

@login_required
@user_passes_test(is_admin_user)
def debug_showtime_form(request):
    """Debug view to see form data"""
    if request.method == 'POST':
        print("POST data:", request.POST)
        form = ShowTimeForm(request.POST)
        print("Form is valid:", form.is_valid())
        print("Form errors:", form.errors)
        
    form = ShowTimeForm()
    return render(request, 'bookings/debug_form.html', {'form': form})