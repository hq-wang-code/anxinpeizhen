# -*- coding: utf-8 -*-
"""common/permissions.py · 角色访问控制装饰器。"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def role_required(*roles):
    """限定角色访问；superuser 放行。"""

    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not (user.is_superuser or user.role in roles):
                raise PermissionDenied("无权访问该页面。")
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator