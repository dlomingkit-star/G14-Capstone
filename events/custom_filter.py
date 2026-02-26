from django import template
from decimal import Decimal

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get value from dict by key"""
    try:
        return dictionary.get(key, 0)
    except Exception:
        return 0

@register.filter
def divided_by(value, arg):
    """Divide two numbers safely and return percentage"""
    try:
        value = Decimal(value)
        arg = Decimal(arg)
        if arg == 0:
            return 0
        return value / arg * 100
    except Exception:
        return 0
