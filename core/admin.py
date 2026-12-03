from django.contrib import admin
from .models import Category, HalalPlace
from .models import Category, HalalPlace, Review


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(HalalPlace)
class HalalPlaceAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'category', 'address', 'cert_number', 'created_at')
    list_filter = ('category',)
    search_fields = ('title', 'address', 'description', 'cert_number')

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'place', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('place__title', 'user__username', 'comment')