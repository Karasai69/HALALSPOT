from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название категории")
    icon = models.CharField(max_length=50, default="bi-geo-alt", verbose_name="Иконка (Bootstrap)")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name


class HalalPlace(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="places", verbose_name="Категория")
    address = models.CharField(max_length=255, verbose_name="Адрес")
    description = models.TextField(verbose_name="Описание")
    phone = models.CharField(max_length=50, blank=True, null=True, verbose_name="Телефон")

    # Новые поля для сертификата и карт
    cert_number = models.CharField(
        max_length=100,
        blank=True,
        default="Сертификат ДУМК (ҚМДБ)",
        verbose_name="Сертификат / Статус"
    )
    map_link = models.URLField(
        blank=True,
        null=True,
        verbose_name="Ссылка на карту (2GIS / Яндекс.Карты)"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Халяль заведение"
        verbose_name_plural = "Халяль заведения"

    def __str__(self):
        return self.title

class Submission(models.Model):
    place_title = models.CharField(max_length=200, verbose_name="Название предлагаемого места")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True,
                                 verbose_name="Предполагаемая категория")
    address = models.CharField(max_length=255, verbose_name="Адрес")
    description = models.TextField(blank=True, verbose_name="Описание/Комментарий")
    contact = models.CharField(max_length=100, blank=True, verbose_name="Контакты отправителя")

    STATUS_CHOICES = [
        ('pending', 'На проверке'),
        ('approved', 'Одобрено'),
        ('rejected', 'Отклонено'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата подачи")

    class Meta:
        verbose_name = "Заявка на добавление"
        verbose_name_plural = "Заявки на добавление"

    def __str__(self):
        return f"{self.place_title} ({self.get_status_display()})"

# Модель отзыва
class Review(models.Model):
    place = models.ForeignKey(
        HalalPlace,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name="Заведение"
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Автор")
    rating = models.PositiveIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Оценка (1-5)"
    )
    comment = models.TextField(verbose_name="Текст отзыва")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата публикации")

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ['-created_at']

    def __str__(self):
        return f"Отзыв от {self.user.username} на {self.place.title}"

# Модель избранных мест
class Bookmark(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarks', verbose_name="Пользователь")
    place = models.ForeignKey(HalalPlace, on_delete=models.CASCADE, related_name='bookmarked_by', verbose_name="Заведение")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Избранное"
        verbose_name_plural = "Избранное"
        unique_together = ('user', 'place')

    def __str__(self):
        return f"{self.user.username} -> {self.place.title}"