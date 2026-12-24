from django import template

from consultations.utils import format_user_display

register = template.Library()


@register.filter
def user_display(user):
    return format_user_display(user)
