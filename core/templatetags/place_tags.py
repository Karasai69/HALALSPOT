from django import template
from core.models import HalalPlace

register = template.Library()

@register.inclusion_tag('core/_popular_places.html')
def popular_places(count=3):
    places = HalalPlace.objects.order_by('-created_at')[:count]
    return {'popular_places': places}