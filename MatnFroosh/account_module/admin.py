from django.contrib import admin
from . import models

# Register your models here.
admin.site.register(models.User)
admin.site.register(models.UserGroup_model)
admin.site.register(models.UserConnectorToUserGroup)
admin.site.register(models.UserDiscount_model)
admin.site.register(models.Basket_model)
admin.site.register(models.ProductConnectorToBasket)