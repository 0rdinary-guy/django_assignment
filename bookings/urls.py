from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Movies
    path('movies/', views.MovieListView.as_view(), name='movie_list'),
    path('movies/<int:pk>/', views.MovieDetailView.as_view(), name='movie_detail'),
    path('movies/add/', views.MovieCreateView.as_view(), name='movie_create'),
    path('movies/<int:pk>/edit/', views.MovieUpdateView.as_view(), name='movie_update'),
    path('movies/<int:pk>/delete/', views.MovieDeleteView.as_view(), name='movie_delete'),
    
    # ShowTimes
    path('showtimes/', views.showtime_list, name='showtime_list'),
    path('showtimes/movie/<int:movie_id>/', views.showtime_list, name='movie_showtimes'),
    
    # Bookings
    path('book/<int:showtime_id>/', views.book_ticket, name='book_ticket'),
    path('booking-confirmation/<int:booking_id>/', views.booking_confirmation, name='booking_confirmation'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('cancel-booking/<int:booking_id>/', views.cancel_booking, name='cancel_booking'),
    
    # ========== CUSTOM ADMIN PANEL ==========
    # Use 'dashboard/' instead of 'admin/' to avoid conflict
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # Showtimes management
    # Dashboard
path('manage/', views.admin_dashboard, name='admin_dashboard'),

# Showtimes management
path('manage/showtimes/', views.manage_showtimes, name='manage_showtimes'),
path('manage/showtimes/add/', views.add_showtime, name='add_showtime'),
path('manage/showtimes/<int:pk>/edit/', views.edit_showtime, name='edit_showtime'),
path('manage/showtimes/<int:pk>/delete/', views.delete_showtime, name='delete_showtime'),

path('debug/showtime/', views.debug_showtime_form, name='debug_showtime'),
]