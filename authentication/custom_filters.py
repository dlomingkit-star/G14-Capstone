from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get an item from a dictionary by key"""
    if dictionary is None:
        return 0
    return dictionary.get(key, 0)

@register.filter
def divided_by(value, arg):
    """Divide two numbers safely"""
    try:
        return (value / arg) * 100
    except (ZeroDivisionError, TypeError):
        return 0
