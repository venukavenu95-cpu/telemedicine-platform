from django import template

from consultations.utils_additions import (
    format_dd_mm_yyyy,
    format_dd_mm_yyyy_time,
    get_payment_summary_for_appointment,
    get_payment_summary_map,
)

register = template.Library()


@register.filter
def dd_mm_yyyy(value):
    return format_dd_mm_yyyy(value)


@register.filter
def dd_mm_yyyy_time(value):
    return format_dd_mm_yyyy_time(value)


@register.filter
def dict_get(mapping, key):
    if not mapping:
        return None
    return mapping.get(key)


@register.simple_tag
def payment_summary_map(appointments):
    return get_payment_summary_map(appointments)


@register.simple_tag
def appointment_payment_summary(appointment):
    return get_payment_summary_for_appointment(appointment)
