from django.contrib import admin
from .models import Movie, Theater, ShowTime, Booking

@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ('title', 'genre', 'release_date', 'rating', 'duration')
    list_filter = ('genre', 'release_date')
    search_fields = ('title', 'description')
    ordering = ('-release_date',)

@admin.register(Theater)
class TheaterAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'total_seats')
    search_fields = ('name', 'location')
    ordering = ('name',)

@admin.register(ShowTime)
class ShowTimeAdmin(admin.ModelAdmin):
    list_display = ('movie', 'theater', 'date', 'start_time', 'price', 'available_seats')
    list_filter = ('date', 'theater', 'movie')
    search_fields = ('movie__title', 'theater__name')
    ordering = ('-date', 'start_time')
    date_hierarchy = 'date'
    
    # Make it easier to select movie and theater
    raw_id_fields = ('movie', 'theater')
    autocomplete_fields = ['movie', 'theater']

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'movie_title', 'theater_name', 'show_date', 'seats', 'total_price', 'status')
    list_filter = ('status', 'booking_date', 'showtime__date')
    search_fields = ('user__username', 'showtime__movie__title')
    readonly_fields = ('booking_date',)
    ordering = ('-booking_date',)
    
    def movie_title(self, obj):
        return obj.showtime.movie.title
    movie_title.short_description = 'Movie'
    
    def theater_name(self, obj):
        return obj.showtime.theater.name
    theater_name.short_description = 'Theater'
    
    def show_date(self, obj):
        return obj.showtime.date
    show_date.short_description = 'Show Date'