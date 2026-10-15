from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q
from .forms import HalalPlaceForm, ReviewForm, SignUpForm
from .models import Bookmark, Category, HalalPlace, Review

# READ (Все записи)
def index(request):
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')

    places = HalalPlace.objects.all().order_by('-id')

    # Поиск строго по названию и адресу
    if query:
        places = places.filter(
            Q(title__iregex=query) |
            Q(address__iregex=query)
        )

    # Фильтрация по категории
    if category_id:
        places = places.filter(category_id=category_id)

    # Пагинация
    paginator = Paginator(places, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all()

    context = {
        'places': page_obj,
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'selected_category': category_id,
    }
    return render(request, 'core/index.html', context)
# READ (Детали заведения)
def place_detail(request, pk):
    place = get_object_or_404(HalalPlace, pk=pk)
    reviews = place.reviews.all().order_by('-created_at')

    # Проверка, добавлено ли заведение в избранное текущим пользователем
    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = Bookmark.objects.filter(user=request.user, place=place).exists()

    # Обработка отправки нового отзыва
    if request.method == 'POST' and request.user.is_authenticated:
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        if rating and comment:
            Review.objects.create(
                user=request.user,
                place=place,
                rating=int(rating),
                comment=comment
            )
            return redirect('core:place_detail', pk=pk)

    return render(request, 'core/place_detail.html', {
        'place': place,
        'reviews': reviews,
        'is_bookmarked': is_bookmarked,
    })

# CREATE (Только для вошедших)
@login_required
def add_submission(request):
    if request.method == 'POST':
        form = HalalPlaceForm(request.POST)
        if form.is_valid():
            place = form.save()
            messages.success(request, f'Заведение "{place.title}" успешно добавлено!')
            return redirect('core:index')
    else:
        form = HalalPlaceForm()

    return render(request, 'core/add_submission.html', {'form': form})


# UPDATE (Только для вошедших)
@login_required
def edit_place(request, pk):
    place = get_object_or_404(HalalPlace, pk=pk)

    if request.method == 'POST':
        form = HalalPlaceForm(request.POST, instance=place)
        if form.is_valid():
            form.save()
            messages.success(request, f'Заведение "{place.title}" успешно обновлено!')
            return redirect('core:place_detail', pk=place.pk)
    else:
        form = HalalPlaceForm(instance=place)

    return render(request, 'core/edit_place.html', {'form': form, 'place': place})


# DELETE (Только для вошедших)
@login_required
def delete_place(request, pk):
    place = get_object_or_404(HalalPlace, pk=pk)

    if request.method == 'POST':
        title = place.title
        place.delete()
        messages.success(request, f'Заведение "{title}" успешно удалено.')
        return redirect('core:index')

    return render(request, 'core/delete_confirm.html', {'place': place})


# REGISTRATION
def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Автоматический вход после регистрации
            messages.success(request, 'Регистрация прошла успешно! Добро пожаловать.')
            return redirect('core:index')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})

# Переключение избранного (Добавить / Удалить)
@login_required
def toggle_bookmark(request, pk):
    place = get_object_or_404(HalalPlace, pk=pk)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, place=place)

    if not created:
        bookmark.delete()
        messages.info(request, f'Заведение "{place.title}" удалено из избранного.')
    else:
        messages.success(request, f'Заведение "{place.title}" добавлено в избранное!')

    return redirect('core:place_detail', pk=place.pk)


# Личный кабинет
@login_required
def profile_view(request):
    bookmarks = Bookmark.objects.filter(user=request.user).select_related('place', 'place__category')
    reviews = Review.objects.filter(user=request.user).select_related('place')

    context = {
        'bookmarks': bookmarks,
        'reviews': reviews,
    }
    return render(request, 'core/profile.html', context)


