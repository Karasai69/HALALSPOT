from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from .forms import HalalPlaceForm, ImportPlacesForm, ReviewForm, SignUpForm
from .importers import FileParseError, parse_places_file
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
        'avg_rating': reviews.aggregate(avg=Avg('rating'))['avg'],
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


# ---------------------------------------------------------------------------
# ИМПОРТ ЗАВЕДЕНИЙ ИЗ WORD / PDF (для всех вошедших пользователей)
# ---------------------------------------------------------------------------

IMPORT_SESSION_KEY = 'import_preview'

# Ограничения длины полей — как в модели HalalPlace
FIELD_LIMITS = {'title': 200, 'address': 255, 'phone': 50, 'cert_number': 100}


def _find_category(name, categories):
    """Ищет категорию по названию: сначала точное совпадение, потом по корню слова
    («Кафе» -> «Рестораны и кафе», «Мечеть» -> «Мечети и намазханы»)."""
    name = (name or '').strip().lower()
    if not name:
        return None
    for category in categories:
        if category.name.lower() == name:
            return category
    best, best_score = None, 0
    for category in categories:
        cat_name = category.name.lower()
        score = sum(1 for word in name.split() if len(word) >= 4 and word[:5] in cat_name)
        if score > best_score:
            best, best_score = category, score
    return best


def _check_import_rows(rows, default_category):
    """Проверяет каждую строку файла и помечает её статусом ok / duplicate / error."""
    categories = list(Category.objects.all())
    existing = {
        (title.lower(), address.lower())
        for title, address in HalalPlace.objects.values_list('title', 'address')
    }
    url_validator = URLValidator()
    seen_in_file = set()
    checked = []

    for row in rows:
        item = {
            'line': row['line'],
            'title': row.get('title', ''),
            'address': row.get('address', ''),
            'category_name': row.get('category', ''),
            'phone': row.get('phone', ''),
            'description': row.get('description', ''),
            'cert_number': row.get('cert_number', ''),
            'map_link': row.get('map_link', ''),
            'category_id': None,
            'status': 'ok',
            'problem': '',
        }
        problems = []

        if not item['title']:
            problems.append('нет названия')
        if not item['address']:
            problems.append('нет адреса')

        for field, limit in FIELD_LIMITS.items():
            if len(item[field]) > limit:
                problems.append(f'поле «{field}» длиннее {limit} символов')

        category = _find_category(item['category_name'], categories) or default_category
        if category:
            item['category_id'] = category.id
            item['category_name'] = category.name
        else:
            text = f'категория «{item["category_name"]}» не найдена' if item['category_name'] else 'не указана категория'
            problems.append(text)

        if item['map_link']:
            try:
                url_validator(item['map_link'])
            except ValidationError:
                problems.append('ссылка на карту некорректна')

        key = (item['title'].lower(), item['address'].lower())
        if problems:
            item['status'] = 'error'
            item['problem'] = ', '.join(problems)
        elif key in existing:
            item['status'] = 'duplicate'
            item['problem'] = 'уже есть в каталоге'
        elif key in seen_in_file:
            item['status'] = 'duplicate'
            item['problem'] = 'повторяется в файле'
        seen_in_file.add(key)
        checked.append(item)

    return checked


# Шаг 1: загрузка файла и предпросмотр
@login_required
def import_places(request):
    preview = None
    if request.method == 'POST':
        form = ImportPlacesForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded = form.cleaned_data['file']
            try:
                rows = parse_places_file(uploaded, uploaded.name)
            except FileParseError as exc:
                form.add_error('file', str(exc))
            else:
                preview = _check_import_rows(rows, form.cleaned_data['default_category'])
                request.session[IMPORT_SESSION_KEY] = {
                    'filename': uploaded.name,
                    'rows': [item for item in preview if item['status'] == 'ok'],
                }
    else:
        form = ImportPlacesForm()
        request.session.pop(IMPORT_SESSION_KEY, None)

    context = {'form': form, 'preview': preview}
    if preview is not None:
        context.update({
            'filename': request.session[IMPORT_SESSION_KEY]['filename'],
            'count_ok': sum(1 for item in preview if item['status'] == 'ok'),
            'count_duplicate': sum(1 for item in preview if item['status'] == 'duplicate'),
            'count_error': sum(1 for item in preview if item['status'] == 'error'),
        })
    return render(request, 'core/import_places.html', context)


# Шаг 2: подтверждение и сохранение в базу
@login_required
def import_confirm(request):
    if request.method != 'POST':
        return redirect('core:import_places')

    data = request.session.pop(IMPORT_SESSION_KEY, None)
    if request.POST.get('action') == 'cancel' or not data:
        messages.info(request, 'Импорт отменён.')
        return redirect('core:import_places')

    created = 0
    with transaction.atomic():
        for item in data['rows']:
            # повторная проверка: вдруг место добавили, пока смотрели предпросмотр
            if HalalPlace.objects.filter(title__iexact=item['title'], address__iexact=item['address']).exists():
                continue
            category = Category.objects.filter(pk=item['category_id']).first()
            if category is None:
                continue
            place = HalalPlace(
                title=item['title'],
                category=category,
                address=item['address'],
                phone=item['phone'] or None,
                description=item['description'] or 'Добавлено импортом из файла.',
                map_link=item['map_link'] or None,
            )
            if item['cert_number']:
                place.cert_number = item['cert_number']
            place.save()
            created += 1

    messages.success(request, f'Импорт из файла «{data["filename"]}» завершён. Добавлено заведений: {created}.')
    return redirect('core:index')