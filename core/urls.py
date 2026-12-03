from django.urls import path
from . import views

app_name = 'core'  # Обязательно должно быть указано!

urlpatterns = [
    path('', views.index, name='index'),
    path('place/<int:pk>/', views.place_detail, name='place_detail'),
    path('place/<int:pk>/bookmark/', views.toggle_bookmark, name='toggle_bookmark'),
    path('add/', views.add_submission, name='add_submission'),
    path('place/<int:pk>/edit/', views.edit_place, name='edit_place'),
    path('place/<int:pk>/delete/', views.delete_place, name='delete_place'),
    path('profile/', views.profile_view, name='profile'),
    path('signup/', views.signup, name='signup'),
    path('import/', views.import_places, name='import_places'),
    path('import/confirm/', views.import_confirm, name='import_confirm'),
]