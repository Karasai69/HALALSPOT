from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import HalalPlace
from .models import Review

class HalalPlaceForm(forms.ModelForm):
    class Meta:
        model = HalalPlace
        fields = ['title', 'category', 'address','phone', 'description', 'cert_number', 'map_link']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Например: Ресторан Rumi'}),
            'address': forms.TextInput(attrs={'placeholder': 'Например: пр. Абылай хана, 92А'}),
            'phone': forms.TextInput(attrs={'placeholder': 'Например: +7 (727) 272-55-55'}),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Опишите меню, наличие намазханы, режим работы...'}),
            'cert_number': forms.TextInput(attrs={'placeholder': 'Например: Сертификат №1234 (Действителен)'}),
            'map_link': forms.URLInput(attrs={'placeholder': 'Например: https://2gis.kz/almaty/firm/...'}),
        }
        labels = {
            'title': 'Название',
            'category': 'Категория',
            'address': 'Адрес',
            'phone': 'Телефон / Контакты',
            'description': 'Описание',
            'cert_number': 'Статус сертификата ДУМК',
            'map_link': 'Ссылка на карту (2GIS / Яндекс)',
        }

# Форма регистрации с русскими подписями
class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        label="Электронная почта",
        required=False,
        widget=forms.EmailInput(attrs={'placeholder': 'example@mail.com'})
    )

    class Meta:
        model = User
        fields = ['username', 'email']
        labels = {
            'username': 'Логин',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'placeholder': 'Придумайте логин'})
        self.fields['username'].help_text = 'Обязательное поле. До 150 символов (буквы, цифры и знаки @/./+/-/_).'

        # Перевод подписей полей паролей
        if 'password1' in self.fields:
            self.fields['password1'].label = "Пароль"
        if 'password2' in self.fields:
            self.fields['password2'].label = "Подтверждение пароля"
            self.fields['password2'].help_text = "Введите пароль повторно для проверки."

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(choices=[(i, f"⭐ {i}") for i in range(5, 0, -1)]),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Поделитесь впечатлениями (кухня, сервис, чистая намазхана...)'}),
        }
        labels = {
            'rating': 'Ваша оценка',
            'comment': 'Комментарий',
        }