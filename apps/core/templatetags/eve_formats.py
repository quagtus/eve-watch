from django import template

register = template.Library()


@register.filter
def isk(value):
    """Format a number as ISK with space-separated thousands.

    Example: 123456789.50 -> "123 456 789.50 ISK"
    """
    try:
        value = float(value)
    except (ValueError, TypeError):
        return "0.00 ISK"
    formatted = f"{value:,.2f}".replace(",", " ")
    return f"{formatted} ISK"


@register.filter
def sp(value):
    """Format a number as SP with space-separated thousands.

    Example: 12345678 -> "12 345 678 SP"
    """
    try:
        value = int(float(value))
    except (ValueError, TypeError):
        return "0 SP"
    formatted = f"{value:,}".replace(",", " ")
    return f"{formatted} SP"


@register.filter
def num_fmt(value):
    """Format a number with space-separated thousands (no suffix).

    Example: 12345678 -> "12 345 678"
    """
    try:
        value = float(value)
    except (ValueError, TypeError):
        return "0"
    if value == int(value):
        formatted = f"{int(value):,}".replace(",", " ")
    else:
        formatted = f"{value:,.2f}".replace(",", " ")
    return formatted
