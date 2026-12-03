"""
Чтение списка заведений из Word (.docx) и PDF файлов.

Ожидается таблица, у которой первая строка — заголовки столбцов, например:

    Название | Категория | Адрес | Телефон | Описание | Сертификат | Ссылка на карту

Обязательные столбцы: Название и Адрес. Порядок столбцов не важен.
Если в файле нет таблицы, строки текста вида
"Rumi | Рестораны и кафе | пр. Абылай хана, 92А" (разделитель | ; или Tab)
тоже распознаются.
"""

import re

import pdfplumber
from docx import Document


class FileParseError(Exception):
    """Файл не удалось прочитать или в нём нет подходящей таблицы."""


# Какие слова в заголовке столбца соответствуют какому полю модели HalalPlace
HEADER_ALIASES = {
    'title': ['название', 'наименование', 'заведение', 'title', 'name'],
    'category': ['категория', 'тип', 'category'],
    'address': ['адрес', 'address'],
    'phone': ['телефон', 'контакт', 'phone'],
    'description': ['описание', 'комментарий', 'description'],
    'cert_number': ['сертификат', 'статус', 'certificate', 'cert'],
    'map_link': ['карта', 'ссылка', '2gis', 'map', 'link'],
}

REQUIRED_FIELDS = ('title', 'address')
SEPARATORS = ('|', ';', '\t')


def _clean(value):
    """Убирает лишние пробелы и переносы строк внутри ячейки."""
    if value is None:
        return ''
    return re.sub(r'\s+', ' ', str(value)).strip()


def _header_to_field(text):
    """'Название заведения*' -> 'title'. Возвращает None, если столбец неизвестен."""
    text = _clean(text).lower().strip('*: ')
    if not text:
        return None
    for field, aliases in HEADER_ALIASES.items():
        if any(alias in text for alias in aliases):
            return field
    return None


def _detect_header(row):
    """Если строка похожа на заголовок таблицы — возвращает {номер_столбца: поле}."""
    mapping = {}
    for index, cell in enumerate(row):
        field = _header_to_field(cell)
        if field and field not in mapping.values():
            mapping[index] = field
    if all(field in mapping.values() for field in REQUIRED_FIELDS):
        return mapping
    return None


def _split_text_line(line):
    """Разбивает строку текста по разделителю | ; или Tab."""
    for sep in SEPARATORS:
        if sep in line:
            return [_clean(part) for part in line.split(sep)]
    return None


def _rows_from_text(text):
    rows = []
    for line in text.splitlines():
        parts = _split_text_line(line)
        if parts:
            # "| a | b |" даёт пустые крайние элементы — убираем их
            while parts and not parts[0]:
                parts.pop(0)
            while parts and not parts[-1]:
                parts.pop()
            rows.append(parts)
    return rows


def _read_docx(file_obj):
    try:
        document = Document(file_obj)
    except Exception as exc:
        raise FileParseError('Не удалось открыть Word-файл. Проверьте, что это .docx, а не старый .doc.') from exc

    rows = []
    for table in document.tables:
        for table_row in table.rows:
            rows.append([_clean(cell.text) for cell in table_row.cells])

    if not rows:
        text = '\n'.join(p.text for p in document.paragraphs)
        rows = _rows_from_text(text)
    return rows


def _read_pdf(file_obj):
    try:
        pdf = pdfplumber.open(file_obj)
    except Exception as exc:
        raise FileParseError('Не удалось открыть PDF-файл. Возможно, он повреждён или защищён паролем.') from exc

    rows = []
    all_text = []
    with pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for table_row in table:
                    rows.append([_clean(cell) for cell in table_row])
            all_text.append(page.extract_text() or '')

    if not rows:
        text = '\n'.join(all_text)
        if not text.strip():
            raise FileParseError('В PDF не найден текст. Скорее всего, это скан или картинка — такой файл прочитать нельзя.')
        rows = _rows_from_text(text)
    return rows


def parse_places_file(file_obj, filename):
    """
    Читает файл и возвращает список словарей:
        [{'line': 2, 'title': ..., 'address': ..., 'category': ..., ...}, ...]
    'line' — номер строки в таблице (для понятных сообщений об ошибках).
    """
    name = filename.lower()
    if name.endswith('.docx'):
        raw_rows = _read_docx(file_obj)
    elif name.endswith('.pdf'):
        raw_rows = _read_pdf(file_obj)
    else:
        raise FileParseError('Поддерживаются только файлы .docx и .pdf.')

    header = None
    places = []
    for line_number, row in enumerate(raw_rows, start=1):
        if not any(row):
            continue  # пустая строка

        row_header = _detect_header(row)
        if row_header:
            # первый заголовок или повтор заголовка на новой странице PDF
            header = row_header
            continue
        if header is None:
            continue  # текст до таблицы

        place = {'line': line_number}
        for index, field in header.items():
            place[field] = row[index] if index < len(row) else ''
        if any(place.get(field) for field in HEADER_ALIASES):
            places.append(place)

    if header is None:
        raise FileParseError(
            'В файле не найдена таблица с заголовками. '
            'Первая строка таблицы должна содержать как минимум столбцы «Название» и «Адрес».'
        )
    if not places:
        raise FileParseError('Таблица найдена, но в ней нет ни одной строки с заведениями.')
    return places