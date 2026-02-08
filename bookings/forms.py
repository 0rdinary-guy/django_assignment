from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import Movie, Theater, ShowTime, Booking

class MovieForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'description', 'duration', 'genre', 
                 'release_date', 'poster', 'trailer_url', 'rating']
        widgets = {
            'release_date': forms.DateInput(attrs={'type': 'date', 'format': '%Y-%m-%d'}),
            'description': forms.Textarea(attrs={'rows': 4}),
        }

class ShowTimeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to form fields
        for field_name, field in self.fields.items():
            if field_name in ['movie', 'theater']:
                field.widget.attrs.update({'class': 'form-select'})
            else:
                field.widget.attrs.update({'class': 'form-control'})
    
    class Meta:
        model = ShowTime
        fields = ['movie', 'theater', 'date', 'start_time', 'end_time', 'price', 'available_seats']
        widgets = {
            'date': forms.DateInput(
                attrs={
                    'type': 'date',
                    'class': 'form-control',
                },
                format='%Y-%m-%d'
            ),
            'start_time': forms.TimeInput(
                attrs={
                    'type': 'time',
                    'class': 'form-control'
                },
                format='%H:%M'
            ),
            'end_time': forms.TimeInput(
                attrs={
                    'type': 'time',
                    'class': 'form-control'
                },
                format='%H:%M'
            ),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '100',
                'max': '2000',
                'step': '50'
            }),
            'available_seats': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'max': '300'
            }),
        }

class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['seats']  # Remove 'showtime' from fields since we'll set it manually
        widgets = {
            'seats': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 10,
                'value': 1
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['seats'].widget.attrs.update({'class': 'form-control'})