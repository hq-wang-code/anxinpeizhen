# -*- coding: utf-8 -*-
"""
文件名: accounts/models.py
描述: 统一账号体系（就诊用户 / 陪诊师 / 平台管理员）与就诊人档案。
      就诊人特殊情况仅以「特殊情况备注」自由文本记录，不记录疾病诊断。
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """三类角色共用一张表，通过 role 区分数据范围与可执行动作。"""

    class Role(models.TextChoices):
        CUSTOMER = "customer", "就诊用户"
        COMPANION = "companion", "陪诊师"
        ADMIN = "admin", "平台管理员"

    role = models.CharField("角色", max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField("手机号", max_length=20, blank=True)
    realname_verified = models.BooleanField("实名已核验", default=False)
    identity_tags = models.JSONField("身份标签", default=list, blank=True)
    avatar_color = models.CharField("头像底色", max_length=16, default="#C65F38")

    class Meta:
        verbose_name = "账号"
        verbose_name_plural = "账号"
        ordering = ["-date_joined"]

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        return self.first_name or self.username

    @property
    def role_label(self):
        return dict(self.Role.choices).get(self.role, self.role)


class Patient(models.Model):
    """就诊人。一个用户可管理多个就诊人。"""

    user = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="patients", verbose_name="所属用户"
    )
    name = models.CharField("姓名", max_length=40)
    gender = models.CharField("性别", max_length=8, default="未填")
    age = models.PositiveIntegerField("年龄", default=0)
    id_type = models.CharField("证件类型", max_length=20, default="身份证")
    phone = models.CharField("联系电话", max_length=20, blank=True, default="")
    special_notes = models.TextField("特殊情况备注", blank=True, default="")
    tags = models.JSONField("身份标签", default=list, blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "就诊人"
        verbose_name_plural = "就诊人"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name