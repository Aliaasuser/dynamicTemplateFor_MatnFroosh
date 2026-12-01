import math
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.utils.crypto import get_random_string
from django.utils import timezone
from product_module.models import Product_model

# Create your models here.
class User(AbstractUser):
    avatar = models.ImageField(verbose_name='تصویر پروفایل', null=True, blank=True)
    email_active_code = models.CharField(verbose_name='کد فعال سازی حساب کاربری', max_length=75, unique=True, null=True, blank=True)
    is_active = models.BooleanField(verbose_name='فعال بودن کاربر', default=False)
    level = models.CharField(verbose_name='سطح کاربری', max_length=50, null=True, blank=True)

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربرها'

class UserGroup_model(models.Model):
    title = models.CharField(verbose_name='نام گروه بندی', max_length=75, unique=True)

    def __str__(self):
        return f'گروه ({self.title})'

    class Meta:
        verbose_name = 'گروه کاربری'
        verbose_name_plural = 'گروه های کاربری'

class UserConnectorToUserGroup(models.Model):
    alias = models.CharField(verbose_name='نام مستعار', max_length=75, null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='کاربر', on_delete=models.CASCADE, related_name='group_connectors')
    user_group = models.ForeignKey(UserGroup_model, verbose_name='گروه کاربری', on_delete=models.CASCADE, related_name='user_connectors')

    def save(self, *args, **kwargs):
        if self.alias is None:
            self.alias = self.user.username
        if UserConnectorToUserGroup.objects.filter(models.Q(user=self.user) | models.Q(alias=self.alias), user_group=self.user_group):
            raise 'Duplicate user or alias in the user group! If you have already added this user to the group, you must use the existing connection. If you have not added them to the group, then you have chosen a duplicate alias; you must select a new one.'
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.alias} in ({self.user_group.title})'

    class Meta:
        verbose_name = 'رابط گروه کاربری'
        verbose_name_plural = 'رابط های گروه های کاربری'

class UserDiscount_model(models.Model):
    precent = models.IntegerField(verbose_name='درصد', default=0)
    users = models.ManyToManyField(settings.AUTH_USER_MODEL, verbose_name='کاربران', blank=True, related_name='user_discounts')
    code = models.CharField(verbose_name='کد تخفیف', max_length=25, default=get_random_string(14), unique=True)
    start_dt = models.DateTimeField(verbose_name='زمان شروع')
    end_dt = models.DateTimeField(verbose_name='زمان پایان')

    def is_active(self):
        now =  timezone.now()
        if now >= self.start_dt and now < self.end_dt:
            return True
        return False

    def __str__(self):
        return f'تخفیف : {self.precent}%'

    class Meta:
        verbose_name = 'تخفیف کاربر'
        verbose_name_plural = 'تخفیفات کاربران'

class Basket_model(models.Model):
    price = models.IntegerField(verbose_name='مبلغ', default=0)
    payable = models.IntegerField(verbose_name='مبلغ قابل پرداخت', default=0)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='کاربر', on_delete=models.PROTECT, related_name='baskets')
    is_paid = models.BooleanField(verbose_name='پرداخت شده', default=False)
    discount = models.ForeignKey(UserDiscount_model, verbose_name='تخفیف روی سبد', on_delete=models.PROTECT, null=True, blank=True, related_name='baskets')

    def pay(self):
        if self.is_paid:
            return RuntimeError({'message' : 'این کار قابل تکرار نیست.'})
        objs = self.connectors_toP.all()
        for item in objs:
            item.delete() if (lambda x: not x.is_active or x.is_deleted)(Product_model.objects.filter(pk=item.product_id).last()) else None
        self.price = objs.aggregate(models.Sum('payable')).get('payable__sum')
        if self.discount and self.discount.is_active():
            self.payable = math.floor(self.price - self.price * self.discount.precent / 100)
        else:
            self.payable = self.price
        # TODO : pay the basket
        self.is_paid = True
        return self.save()

    def save(self, *args, **kwargs):
        if self.is_paid:
            return super().save(*args, **kwargs)
        if not self.pk:
            super().save(*args, **kwargs)
        items = ProductConnectorToBasket.objects.select_related('basket').select_related('product').filter(basket__pk=self.pk, product__is_active=True, product__is_deleted=False)
        for item in items:
            item.save()
        if self.discount and (not self.discount.is_active() or not self.discount.users.filter(pk=self.user.pk).last()):
            self.discount = None
        self.price = (lambda x: x if x is not None else 0)(items.aggregate(models.Sum('payable')).get('payable__sum'))
        self.payable = math.floor(self.price - self.price * self.discount.precent / 100) if self.discount else self.price
        return super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'سبد خرید'
        verbose_name_plural = 'سبد های خرید'

class ProductConnectorToBasket(models.Model):
    product = models.ForeignKey(Product_model, verbose_name='محصول', on_delete=models.PROTECT, related_name='connectors_toB')
    price = models.IntegerField(verbose_name='قیمت', default=0, auto_created=True)
    payable = models.IntegerField(verbose_name='مبلغ قابل پرداخت', default=0, auto_created=True)
    basket = models.ForeignKey(Basket_model, verbose_name='سبد', on_delete=models.CASCADE, related_name='connectors_toP')

    def __str__(self):
        return f'{self.product.title} -> Basket({self.basket.pk})'

    def save(self, *args, **kwargs):
        self.price = self.product.price
        if self.product.discount and self.product.discount.is_active():
            self.payable = math.floor(self.price - self.product.discount.precent * self.price / 100)
        else:
            self.payable = self.price
        return super().save(*args, **kwargs)

    class Meta:
        verbose_name = 'رابط سبد و محصول'
        verbose_name_plural = 'رابط های سبد و محصول'