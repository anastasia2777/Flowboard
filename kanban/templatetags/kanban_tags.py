from django import template

from ..utils import set_form_token


register = template.Library()


@register.inclusion_tag('kanban/hidden_token.html', takes_context=True)
def form_token(context, action):
    """Inject a new single-use form token into the template context."""
    request = context['request']
    return {'token': set_form_token(request, action)}
