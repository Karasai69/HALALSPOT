"""
Тесты HalalSpot: три вида тестов.

Запуск:  python manage.py test -v 2

1. Модульный      — проверяет одну функцию отдельно от сайта.
2. Интеграционный — проверяет страницу целиком: адрес + view + база + шаблон.
3. Сценарный      — проверяет путь пользователя: вход → добавление места → место в каталоге.

Каждый тест по схеме Arrange (подготовить) – Act (выполнить) – Assert (проверить).
Django создаёт для тестов отдельную пустую базу, настоящая db.sqlite3 не трогается.
"""

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .importers import _header_to_field
from .models import Category, HalalPlace


# 1. МОДУЛЬНЫЙ ТЕСТ — одна функция, без страниц и базы
class UnitTests(TestCase):

    def test_header_to_field(self):
        """Функция импорта понимает, какой столбец таблицы за что отвечает."""
        self.assertEqual(_header_to_field('Название'), 'title')
        self.assertEqual(_header_to_field('Адрес'), 'address')
        self.assertIsNone(_header_to_field('Непонятный столбец'))


# 2. ИНТЕГРАЦИОННЫЙ ТЕСТ — страница списка вместе с базой и шаблоном
class IntegrationTests(TestCase):

    def test_index_page_shows_place(self):
        """Главная страница открывается и показывает заведение из базы."""
        # Arrange: создаём заведение в тестовой базе
        cafe = Category.objects.create(name='Рестораны и кафе')
        HalalPlace.objects.create(title='Rumi', category=cafe,
                                  address='пр. Абылай хана, 92А', description='Плов')

        # Act: открываем главную
        response = self.client.get(reverse('core:index'))

        # Assert: страница открылась, заведение на ней есть
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Rumi')


# 3. СЦЕНАРНЫЙ ТЕСТ — путь пользователя по сайту
class ScenarioTests(TestCase):

    def test_user_adds_place(self):
        """Пользователь входит, добавляет место и видит его в каталоге."""
        # Arrange: есть категория и зарегистрированный пользователь
        cafe = Category.objects.create(name='Рестораны и кафе')
        User.objects.create_user(username='askar', password='test12345')

        # Act: вход → отправка формы «Добавить место» → открытие главной
        self.client.login(username='askar', password='test12345')
        response = self.client.post(reverse('core:add_submission'), {
            'title': 'Navat',
            'category': cafe.id,
            'address': 'г. Алматы, ул. Панфилова, 100',
            'description': 'Казахская кухня',
        })
        main_page = self.client.get(reverse('core:index'))

        # Assert: редирект на главную, место в базе и на странице
        self.assertRedirects(response, reverse('core:index'))
        self.assertTrue(HalalPlace.objects.filter(title='Navat').exists())
        self.assertContains(main_page, 'Navat')
