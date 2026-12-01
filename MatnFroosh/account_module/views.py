from django.shortcuts import render, redirect
from django.http import Http404, HttpResponseServerError, HttpRequest, HttpResponse, JsonResponse
from django.urls import reverse_lazy, reverse
from django.views import View
from django.views.generic import FormView
from django.db.models import Q, Prefetch
from django.contrib.auth import login, logout
from django.utils.crypto import get_random_string
from . import forms, models
from utils import my_send_mail

# Create your views here.

class Register_view(FormView):
    template_name = 'account_module/register.html'
    form_class = forms.Register_form
    success_url = reverse_lazy('login_page')

    def form_valid(self, form: forms.Register_form):
        if form.cleaned_data.get('password') != form.cleaned_data.get('confirm_password'):
            form.add_error('confirm_password', error='کلمه عبور و تایید کلمه عبور باهم نابرابر هستند! لطفا دوباره امتحان کنید.')
            return self.form_invalid(form)
        if models.User.objects.filter(Q(username__exact=form.cleaned_data.get('username')) | Q(email__iexact=form.cleaned_data.get('email'))):
            form.add_error(None, error='نام کاربری یا نشانی ایمیل وارد شده قبلا در این سایت ثبت شده و تکراری هستند. نمیتوانید برای ثبت نام از نام کاربری یا نشانی ایمیل تکراری استفاده کنید. چنانچه کلمه عبور خود را فراموش کرده اید، از بخش "فراموشی کلمه عبور" اقدام نمایید.')
            return self.form_invalid(form)
        user = models.User(username=form.cleaned_data.get('username'), email=form.cleaned_data.get('email'))
        user.set_password(form.cleaned_data.get('password'))
        flag = False
        for i in range(5):
            email_active_code = get_random_string(75)
            user.email_active_code = email_active_code
            try:
                user.save()
                flag = True
                break
            except:
                pass
        if not flag:
            form.add_error(None, error='در روند ثبت نام مشکلی پیش آمد! لطفا بعدا دوباره امتحان کنید.')
            return self.form_invalid(form)
        my_send_mail.send_one_test_templateMail(user.email, 'فعال کردن حساب کاربری', 'account_module/email_templates/account_activation.html', {'user' : user,})
        return super().form_valid(form)

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard_page')
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('dashboard_page')
        return super().post(request, *args, **kwargs)

class Login_view(FormView):
    template_name = 'account_module/login.html'
    form_class = forms.Login_form
    success_url = reverse_lazy('dashboard_page')

    def form_valid(self, form: forms.Login_form):
        user = models.User.objects.filter(email__iexact=form.cleaned_data.get('email')).last()
        if not user or not user.check_password(form.cleaned_data.get('password')):
            form.add_error(None, 'نام کاربری یا کلمه عبور اشتباه میباشد! چنانچه کلمه عبور خود را فراموش نموده اید، میتوانید از قسمت فراموشی کلمه عبور اقدام کنید.')
            return self.form_invalid(form)
        if not user.is_active:
            form.add_error(None, 'حساب کاربری هنوز فعال نشده است. لطفا به ایمیل خود مراجعه کنید و یا از قسمت فراموشی کلمه عبور اقدام کنید.')
            return self.form_invalid(form)
        login(self.request, user)
        return super().form_valid(form)

    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().get(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.success_url)
        return super().post(request, *args, **kwargs)

def logout_view(request: HttpRequest):
    logout(request)
    return redirect('login_page')

def account_activation(request: HttpRequest, email_active_code):
    if request.user.is_authenticated:
        raise Http404()
    user = models.User.objects.filter(email_active_code__exact=email_active_code).last()
    if not user:
        raise Http404()
    flag = False
    for i in range(5):
        user.email_active_code = get_random_string(75)
        user.is_active = True
        try:
            user.save()
            flag = True
            break
        except:
            pass
    if not flag:
        return HttpResponseServerError()
    return redirect('login_page')

class ForgotPassword_view(View):
    send_email_template_name = 'account_module/forgot_password_send_email.html'
    reset_password_template_name = 'account_module/forgot_password_reset_password.html'

    def get(self, request: HttpRequest, email_active_code: str | None = None):
        if email_active_code is not None:
            if request.user.is_authenticated or email_active_code == '':
                raise Http404()
            user = models.User.objects.filter(email_active_code__exact=email_active_code).last()
            if not user:
                raise Http404()
            form = forms.ResetPassword_form()
            return render(request, self.reset_password_template_name, context={'form' : form})
        
        # email active code didn't enter
        if request.user.is_authenticated:
            return redirect('dashboard_page')
        form = forms.ForgotPassword_form()
        return render(request, self.send_email_template_name, context={'form' : form})
        
    def post(self, request: HttpRequest, email_active_code: str | None = None):
        if email_active_code is not None:
            if request.user.is_authenticated or email_active_code == '':
                raise Http404()
            form = forms.ResetPassword_form(request.POST)
            if form.is_valid():
                if form.cleaned_data.get('password') != form.cleaned_data.get('confirm_password'):
                    form.add_error('confirm_password', 'کلمه عبور و تایید کلمه عبور باهم نابرابر هستند! لطفا دوباره امتحان کنید.')
                    return render(request, self.reset_password_template_name, context={'form' : form})
                user = models.User.objects.filter(email_active_code__exact=email_active_code).last()
                if user:
                    user.set_password(form.cleaned_data.get('password'))
                    for i in range(5):
                        try:
                            user.email_active_code = get_random_string(75)
                            user.is_active = True
                            user.save()
                        except:
                            user.is_active = False
                    if not user.is_active:
                        return render(request, self.reset_password_template_name)
                    return redirect('login_page')
                raise Http404()
            return render(request, self.reset_password_template_name, context={'form' : form})

        # email active code didn't enter
        if request.user.is_authenticated:
            return redirect('dashboard_page')
        form = forms.ForgotPassword_form(request.POST)
        if form.is_valid():
            user = models.User.objects.filter(email__iexact=form.cleaned_data.get('email')).last()
            if user:
                if user.email_active_code:
                    my_send_mail.send_one_test_templateMail(user.email, 'بازنشانی کلمه عبور حساب کاربری', 'account_module/email_templates/reset_password.html', {'user' : user,})
                else:
                    return render(request, self.send_email_template_name, context={'cant_active' : True})
            return render(request, self.send_email_template_name)
        return render(request, self.send_email_template_name, context={'form' : form})

def account_aside_section(request: HttpRequest, user: models.User):
    basket = user.baskets.filter(is_paid=False).prefetch_related(Prefetch(
        'connectors_toP',
        models.ProductConnectorToBasket.objects.select_related('product').filter(product__is_active=True, product__is_deleted=False),
        'cs_top'
    )).last()
    context = {
        'avatar' : user.avatar,
        'options' : [
            {'text' : 'داشبورد', 'icon' : 'pen', 'url' : reverse('dashboard_page'),},
            {'text' : 'تنظیمات حساب کاربری', 'icon' : 'gear', 'url' : reverse('settings_page'),},
            {'text' : 'اخبار', 'icon' : 'newspaper', 'badge_color' : 'warning', 'number' : 0, 'url' : reverse('news_page'),},
            {'text' : 'محصولات محبوب من', 'icon' : 'heart', 'url' : reverse('my_products_page') + '?target=lovely',},
            {'text' : 'محصولات من', 'icon' : 'check', 'url' : reverse('my_products_page') + '?target=purchased',},
            {'text' : 'محصولات رایگان من', 'icon' : 'face-grin', 'url' : reverse('my_products_page') + '?target=free',},
            {'text' : 'سبد خرید', 'icon' : 'basket-shopping', 'badge_color' : 'danger', 'number' : basket.cs_top.__len__(), 'url' : reverse('shopping_basket_page'), 'badge_id' : 'bp-num',},
            {'text' : 'خرید های قبلی', 'icon' : 'receipt', 'badge_color' : 'secondary', 'number' : 0, 'url' : reverse('previous_buys_page'),},
            {'text' : 'پشتیبانی', 'icon' : 'headset', 'badge_color' : 'success', 'number' : 0, 'url' : reverse('support_page'),},
        ],
        'page_location' : request.path,
    }
    return render(request, 'account_module/components/account_aside.html', context=context)

class Dashboard_view(View):
    def get(self, request: HttpRequest):
        if not request.user.is_authenticated:
            return redirect('login_page')
        if not request.user or not request.user.is_active:
            return redirect('logout_page')
        form = forms.Dashboard_form(initial={
            'first_name' : request.user.first_name,
            'last_name' : request.user.last_name,
        })
        return render(request, 'account_module/dashboard.html', context={'form' : form,})

    def post(self, request: HttpRequest):
        if not request.user.is_authenticated:
            return redirect('login_page')
        if not request.user or not request.user.is_active:
            return redirect('logout_page')
        form = forms.Dashboard_form(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, 'account_module/dashboard.html', context={'form' : form,})
        if form.cleaned_data.get('first_name') != request.user.first_name or form.cleaned_data.get('last_name') != request.user.last_name or form.cleaned_data.get('avatar'):
            request.user.first_name = form.cleaned_data.get('first_name')
            request.user.last_name = form.cleaned_data.get('last_name')
            try:
                request.user.avatar.delete(False)
            except:
                pass
            request.user.avatar = form.cleaned_data.get('avatar')
            try:
                request.user.save()
            except:
                form.add_error(None, 'متاسفانه تغییرات اعمال نشد! اما ممکن است تصویر پروفایل حذف شده باشد. در اینصورت از همینجا اقدام به بارگذاری تصویر جدید کنید.')
                return render(request, 'account_module/dashboard.html', context={'form' : form,})
            return render(request, 'account_module/dashboard.html')
        form.add_error(None, 'هیچ تغییری رویت نشد!')
        return render(request, 'account_module/dashboard.html', context={'form' : form,})

def remove_my_avatar(request: HttpRequest):
    if request.method != 'POST' or not request.user.is_authenticated:
        raise Http404()
    if not request.user or not request.user.is_active:
        raise Http404()
    if request.user.avatar:
        try:
            request.user.avatar.delete()
        except:
            raise Http404()
    return HttpResponse('removed your avatar!')

class ShoppingBasket_view(View):
    def get(self, request: HttpRequest):
        if not request.user.is_authenticated:
            return redirect('login_page')
        open_basket = request.user.baskets.filter(is_paid=False).prefetch_related(Prefetch(
            'connectors_toP',
            models.ProductConnectorToBasket.objects.select_related('product').select_related('product__discount').filter(product__is_active=True, product__is_deleted=False),
            'cs_top'
        )).last()
        if not open_basket:
            open_basket = models.Basket_model(user=request.user)
        open_basket.save()
        context = {'basket' : open_basket,}
        return render(request, 'account_module/shopping_basket.html', context=context)

    def post(self, request: HttpResponse):
        pass

def remove_from_basket(request: HttpRequest):
    if request.method != 'POST' or not request.user.is_authenticated:
        raise Http404()
    cid = int(request.POST.get('removeWithId'))
    if cid < 0:
        raise Http404()
    basket = request.user.baskets.filter(is_paid=False).prefetch_related(Prefetch(
        'connectors_toP',
        models.ProductConnectorToBasket.objects.select_related('product').filter(product__is_active=True, product__is_deleted=False),
        'cs_top'
    )).last()
    connector = basket.connectors_toP.filter(pk=cid).last()
    if not connector:
        raise Http404()
    connector.delete()
    basket.save()
    return JsonResponse({'price' : basket.price, 'payable' : basket.payable,})

def remove_basket_discount(request: HttpRequest):
    if request.method != 'POST' or not request.user.is_authenticated:
        raise Http404()
    basket = request.user.baskets.filter(is_paid=False).last()
    if not basket or not basket.discount:
        raise Http404()
    basket.discount = None
    basket.save()
    return HttpResponse(str(basket.payable))

def add_basket_discount(request: HttpRequest):
    if request.method != 'POST' or (lambda x: True if x is None or x == '' else False)(request.POST.get('discountCode')) or not request.user.is_authenticated:
        raise Http404()
    discount = models.UserDiscount_model.objects.filter(code=request.POST.get('discountCode')).last()
    if not discount or not discount.is_active() or not discount.users.filter(pk=request.user.pk).last():
        return JsonResponse({'success' : False, 'message' : 'تخفیف اعمال نشد! ممکن است تخفیف منقضی یا از دسترس شما خارج شده باشد.',})
    basket = request.user.baskets.filter(is_paid=False).last()
    if not basket:
        basket = models.Basket_model(user=request.user)
    if basket.discount:
        return JsonResponse({'success' : False, 'message' : 'نمیتوانید بیش از یک تخفیف اعمال کنید! برای اعمال کد تخفیف ابتدا تخفیف قبلی را حذف نمایید.',})
    basket.discount = discount
    basket.save()
    return JsonResponse({'success' : True, 'precent' : discount.precent, 'payable' : basket.payable,})

def emptying_basket(request: HttpRequest):
    if request.method != 'POST' or not request.user.is_authenticated:
        raise Http404()
    basket = request.user.baskets.filter(is_paid=False).prefetch_related(Prefetch(
        'connectors_toP',
        models.ProductConnectorToBasket.objects.all(),
        'cs_top'
    )).last()
    if basket:
        for c_top in basket.cs_top:
            c_top.delete()
        basket.discount = None
        basket.save()
    return HttpResponse()

def check_basket(request: HttpRequest):
    if request.method != 'GET' or not request.user.is_authenticated:
        raise Http404()
    pPrice = dict(request.GET).get('pPrice')
    pPayable = dict(request.GET).get('pPayable')
    if not pPrice and not pPayable:
        return JsonResponse({'success' : False, 'message' : 'سبد نمیتواند خالی باشد! شاید سبد شما محتوایی دارد که نمایش داده نشده. لطفا صفحه را بروزرسانی کنید.',})
    if pPrice and not pPayable or pPayable and not pPrice or pPrice.__len__() != pPayable.__len__():
        return JsonResponse({'success' : False, 'message' : 'اطلاعات ارسالی دچار مشکل شده اند! لطفا مجددا تلاش کنید.',})
    basket = request.user.baskets.filter(is_paid=False).select_related('discount').prefetch_related(Prefetch(
        'connectors_toP',
        models.ProductConnectorToBasket.objects.select_related('product').all(),
        'cs_top'
    )).last()
    if basket:
        basket.save()
    if not basket or basket.price == 0:
        return JsonResponse({'success' : False, 'message' : 'سبد نمیتواند خالی باشد! ابتدا با بروزرسانی صفحه از محتوای آن مطمئن شوید.',})
    for connector in basket.cs_top:
        if not connector.product.is_active or connector.product.is_deleted:
            connector.delete()
    if basket.discount and basket.discount.code != request.GET.get('discount') or not basket.discount and request.GET.get('discount') or pPayable.__len__() != basket.cs_top.__len__():
        return JsonResponse({'success' : False, 'message' : 'در اطلاعات نمایش داده شده و محتوای سبد واقعی شما تفاوت هایی مشاهده شد! لطفا ابتدا صفحه را بروزرسانی کنید تا سبد بروزرسانی شود.',})
    for i in range(pPrice.__len__()):
        if int(pPrice[i]) != basket.cs_top[i].price or int(pPayable[i]) != basket.cs_top[i].payable:
            return JsonResponse({'success' : False, 'message' : 'در اطلاعات نمایش داده شده و محتوای سبد واقعی شما تفاوت هایی مشاهده شد! لطفا ابتدا صفحه را بروزرسانی کنید تا سبد بروزرسانی شود.',})
    return JsonResponse({'success' : True,})

class Profile_view(View):
    pass
